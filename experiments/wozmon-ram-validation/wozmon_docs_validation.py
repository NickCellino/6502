#!/usr/bin/env python3
"""Load a tiny RAM program through WozMon and verify serial output."""

from __future__ import annotations

import argparse
import sys
import time

DEFAULT_PORT = "/dev/cu.usbserial-A9B566FX"
DEFAULT_BAUD = 19200
DEFAULT_ADDRESS = 0x0300
EXPECTED_OUTPUT = b"DOCS OK"

# W65C02 RAM program template. Absolute operands are patched by
# build_ram_program() so the load address can stay configurable.
#
# ACIA_DATA   = $5000
# ACIA_STATUS = $5001
#
#   ldx #0
# next:
#   lda message,x
#   beq done
#   jsr send_char
#   inx
#   jmp next
# done:
#   lda #$0d
#   jsr send_char
# hang:
#   jmp hang
# send_char:
#   pha
# tx_wait:
#   lda ACIA_STATUS
#   and #$10
#   beq tx_wait
#   pla
#   sta ACIA_DATA
#   phx
#   ldx #$ff
# tx_delay:
#   dex
#   bne tx_delay
#   plx
#   rts
# message:
#   .byte "DOCS OK", 0
def word(address: int) -> list[int]:
    return [address & 0xFF, (address >> 8) & 0xFF]


def build_ram_program(address: int) -> bytes:
    next_addr = address + 0x0002
    done_addr = address + 0x000E
    hang_addr = address + 0x0013
    send_char_addr = address + 0x0016
    message_addr = address + 0x002A

    return bytes(
        [
            0xA2,
            0x00,
            0xBD,
            *word(message_addr),
            0xF0,
            0x07,
            0x20,
            *word(send_char_addr),
            0xE8,
            0x4C,
            *word(next_addr),
            0xA9,
            0x0D,
            0x20,
            *word(send_char_addr),
            0x4C,
            *word(hang_addr),
            0x48,
            0xAD,
            0x01,
            0x50,
            0x29,
            0x10,
            0xF0,
            0xF9,
            0x68,
            0x8D,
            0x00,
            0x50,
            0xDA,
            0xA2,
            0xFF,
            0xCA,
            0xD0,
            0xFD,
            0xFA,
            0x60,
            *b"DOCS OK",
            0x00,
        ]
    )


def parse_int(value: str) -> int:
    return int(value.removeprefix("$"), 16 if value.startswith("$") else 0)


def wozmon_store_lines(address: int, data: bytes, width: int) -> list[str]:
    lines = []
    for offset in range(0, len(data), width):
        chunk = data[offset : offset + width]
        bytes_text = " ".join(f"{byte:02X}" for byte in chunk)
        lines.append(f"{address + offset:04X}: {bytes_text}")
    return lines


def write_wozmon_line(serial_port, line: str, char_delay: float) -> None:
    for byte in (line + "\r").encode("ascii"):
        serial_port.write(bytes([byte]))
        if char_delay:
            time.sleep(char_delay)


def read_available(serial_port) -> bytes:
    waiting = getattr(serial_port, "in_waiting", 0)
    if not waiting:
        return b""
    return serial_port.read(waiting)


def read_until_quiet(serial_port, quiet_time: float, timeout: float) -> bytes:
    deadline = time.monotonic() + timeout
    quiet_deadline = time.monotonic() + quiet_time
    output = bytearray()

    while time.monotonic() < deadline:
        chunk = read_available(serial_port)
        if chunk:
            output.extend(chunk)
            quiet_deadline = time.monotonic() + quiet_time
        elif time.monotonic() >= quiet_deadline:
            break
        time.sleep(0.02)

    return bytes(output)


def load_and_run(args: argparse.Namespace, store_lines: list[str]) -> bytes:
    try:
        import serial
    except ImportError as exc:
        raise SystemExit(
            "pyserial is required. Install dependencies with: python3 -m pip install -r requirements.txt"
        ) from exc

    print(f"Opening {args.port} at {args.baud} baud", flush=True)
    with serial.Serial(args.port, args.baud, timeout=0.1) as serial_port:
        time.sleep(args.settle_delay)
        serial_port.reset_input_buffer()
        serial_port.reset_output_buffer()

        write_wozmon_line(serial_port, "\x1b", args.char_delay)
        time.sleep(0.25)
        read_available(serial_port)

        for line in store_lines:
            print(f"WozMon <- {line}", flush=True)
            write_wozmon_line(serial_port, line, args.char_delay)
            time.sleep(args.line_delay)
            if args.verbose:
                output = read_until_quiet(serial_port, args.quiet_time, args.command_timeout)
                print(output.decode("ascii", errors="replace"), end="", flush=True)
            else:
                read_available(serial_port)

        if args.verify_readback:
            examine_command = f"{args.address:04X}.{args.address + len(build_ram_program(args.address)) - 1:04X}"
            print(f"WozMon <- {examine_command}", flush=True)
            write_wozmon_line(serial_port, examine_command, args.char_delay)
            output = read_until_quiet(serial_port, args.quiet_time, args.command_timeout)
            print(output.decode("ascii", errors="replace"), end="", flush=True)

        run_command = f"{args.address:04X}R"
        print(f"WozMon <- {run_command}", flush=True)
        write_wozmon_line(serial_port, run_command, args.char_delay)

        deadline = time.monotonic() + args.timeout
        output = bytearray()
        while time.monotonic() < deadline:
            chunk = read_available(serial_port)
            if chunk:
                output.extend(chunk)
                if EXPECTED_OUTPUT in output:
                    return bytes(output)
            time.sleep(0.05)

    return bytes(output)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate docs by loading a DOCS OK RAM program through WozMon."
    )
    parser.add_argument("--port", default=DEFAULT_PORT, help=f"serial device, default {DEFAULT_PORT}")
    parser.add_argument("--baud", type=int, default=DEFAULT_BAUD, help=f"baud rate, default {DEFAULT_BAUD}")
    parser.add_argument(
        "--address",
        type=parse_int,
        default=DEFAULT_ADDRESS,
        help="RAM load address, default 0x0300",
    )
    parser.add_argument("--timeout", type=float, default=8.0, help="seconds to wait for DOCS OK")
    parser.add_argument("--line-width", type=int, default=16, help="bytes per WozMon store line")
    parser.add_argument("--char-delay", type=float, default=0.05, help="delay between sent chars")
    parser.add_argument("--line-delay", type=float, default=1.0, help="delay after each store line")
    parser.add_argument("--settle-delay", type=float, default=1.0, help="delay after opening serial")
    parser.add_argument("--command-timeout", type=float, default=2.0, help="seconds to read command echo")
    parser.add_argument("--quiet-time", type=float, default=0.25, help="quiet period before command read stops")
    parser.add_argument("--verify-readback", action="store_true", help="examine the loaded RAM range before running")
    parser.add_argument("--verbose", action="store_true", help="print WozMon echo while loading")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print WozMon commands without opening the serial device",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    ram_program = build_ram_program(args.address)

    if args.line_width <= 0:
        parser.error("--line-width must be greater than zero")
    if args.address < 0 or args.address + len(ram_program) > 0x4000:
        parser.error("the RAM program must fit in documented SRAM range $0000-$3FFF")

    store_lines = wozmon_store_lines(args.address, ram_program, args.line_width)

    if args.dry_run:
        print(f"Expected output: {EXPECTED_OUTPUT.decode('ascii')}")
        for line in store_lines:
            print(line)
        print(f"{args.address:04X}R")
        return 0

    output = load_and_run(args, store_lines)
    printable_output = output.decode("ascii", errors="replace")
    if EXPECTED_OUTPUT in output:
        print(f"Observed {EXPECTED_OUTPUT.decode('ascii')} in serial output.")
        return 0

    print(
        f"ERROR: did not observe {EXPECTED_OUTPUT.decode('ascii')!r} within {args.timeout} seconds.\n"
        f"Captured serial output:\n{printable_output}",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
