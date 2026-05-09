#!/usr/bin/env python3
"""Load a binary into RAM through WozMon."""

from __future__ import annotations

import argparse
import time


DEFAULT_PORT = "/dev/cu.usbserial-A9B566FX"
DEFAULT_BAUD = 19200


def parse_int(value: str) -> int:
    return int(value.removeprefix("$"), 16 if value.startswith("$") else 0)


def store_lines(address: int, data: bytes, width: int) -> list[str]:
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


def main() -> int:
    parser = argparse.ArgumentParser(description="Load and optionally run a binary through WozMon.")
    parser.add_argument("binary", help="binary file to load")
    parser.add_argument("--port", default=DEFAULT_PORT, help=f"serial device, default {DEFAULT_PORT}")
    parser.add_argument("--baud", type=int, default=DEFAULT_BAUD, help=f"baud rate, default {DEFAULT_BAUD}")
    parser.add_argument("--address", type=parse_int, default=0x0300, help="RAM load address")
    parser.add_argument("--line-width", type=int, default=16, help="bytes per WozMon store line")
    parser.add_argument("--char-delay", type=float, default=0.05, help="delay between sent chars")
    parser.add_argument("--line-delay", type=float, default=1.0, help="delay after each store line")
    parser.add_argument("--settle-delay", type=float, default=1.0, help="delay after opening serial")
    parser.add_argument("--command-timeout", type=float, default=2.0, help="seconds to read command echo")
    parser.add_argument("--quiet-time", type=float, default=0.25, help="quiet period before command read stops")
    parser.add_argument("--verify-readback", action="store_true", help="examine the loaded RAM range before running")
    parser.add_argument("--run", action="store_true", help="run the loaded binary with ADDRR")
    parser.add_argument("--verbose", action="store_true", help="print WozMon echo")
    args = parser.parse_args()

    if args.line_width <= 0:
        parser.error("--line-width must be greater than zero")

    with open(args.binary, "rb") as f:
        data = f.read()

    if args.address < 0 or args.address + len(data) > 0x4000:
        parser.error("the binary must fit in documented SRAM range $0000-$3FFF")

    try:
        import serial
    except ImportError as exc:
        raise SystemExit(
            "pyserial is required. Install dependencies with: venv/bin/pip install -r requirements.txt"
        ) from exc

    print(f"Opening {args.port} at {args.baud} baud")
    with serial.Serial(args.port, args.baud, timeout=0.1) as serial_port:
        time.sleep(args.settle_delay)
        serial_port.reset_input_buffer()
        serial_port.reset_output_buffer()

        write_wozmon_line(serial_port, "\x1b", args.char_delay)
        time.sleep(0.25)
        read_available(serial_port)

        for line in store_lines(args.address, data, args.line_width):
            print(f"WozMon <- {line}", flush=True)
            write_wozmon_line(serial_port, line, args.char_delay)
            time.sleep(args.line_delay)
            if args.verbose:
                output = read_until_quiet(serial_port, args.quiet_time, args.command_timeout)
                print(output.decode("ascii", errors="replace"), end="", flush=True)
            else:
                read_available(serial_port)

        if args.verify_readback:
            examine_command = f"{args.address:04X}.{args.address + len(data) - 1:04X}"
            print(f"WozMon <- {examine_command}", flush=True)
            write_wozmon_line(serial_port, examine_command, args.char_delay)
            output = read_until_quiet(serial_port, args.quiet_time, args.command_timeout)
            print(output.decode("ascii", errors="replace"), end="", flush=True)

        if args.run:
            run_command = f"{args.address:04X}R"
            print(f"WozMon <- {run_command}", flush=True)
            write_wozmon_line(serial_port, run_command, args.char_delay)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
