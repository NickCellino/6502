# Getting Started Writing 6502 Programs

This guide is for writing and running new programs on this breadboard 6502 computer. For the hardware model and emulator notes, see `docs.md`.

## The Fastest Path

Start by copying one working program:

- Use `hello.s` if you want LCD output.
- Use `serial.s` if you want serial input/output plus LCD output.
- Use `wozmon.s` if you want a monitor that can inspect memory, load bytes into RAM, and run RAM programs.

The current build tools are in `Makefile`:

```sh
make hello
make load

make serial
make load_serial

make wozmon
make load_wozmon
```

`make load*` writes the assembled binary to an AT28C256 EEPROM using `minipro`.

## Minimal ROM Program Shape

A ROM program should start at `$8000`, initialize the stack, do its work, and put a reset vector at `$FFFC`.

```asm
  .org $8000

reset:
  ldx #$ff
  txs

main:
  ; your code here
  jmp main

  .org $fffc
  .word reset
  .word $eaea
```

The EEPROM is mapped at `$8000-$FFFF`, so the first byte in the ROM image appears at CPU address `$8000`. The reset vector at `$FFFC/$FFFD` tells the CPU where to begin after reset.

## Useful Addresses

```asm
; VIA, used by the LCD code
PORTB = $6000
PORTA = $6001
DDRB  = $6002
DDRA  = $6003

; ACIA, used by serial.s and wozmon.s
ACIA_DATA   = $5000
ACIA_STATUS = $5001
ACIA_CMD    = $5002
ACIA_CTRL   = $5003
```

RAM is at `$0000-$3FFF`. Zero page is `$0000-$00FF`; the stack is `$0100-$01FF`. If you use WozMon and want to preserve its state, avoid the zero-page locations listed in `docs.md`.

## LCD Output

The LCD routines in `hello.s` are the easiest way to get visible output.

At reset, configure the VIA:

```asm
  lda #%11111111
  sta DDRB        ; all PORTB pins output

  lda #%11100000
  sta DDRA        ; PA5-PA7 output for RS/RW/E
```

Then initialize the LCD:

```asm
  lda #%00111000
  jsr lcd_instruction
  lda #%00001110
  jsr lcd_instruction
  lda #%00000110
  jsr lcd_instruction
  lda #%00000001
  jsr lcd_instruction
```

To print a null-terminated string:

```asm
  ldx #0
print_message:
  lda message,x
  beq done
  jsr print_char
  inx
  jmp print_message

done:
  jmp done

message: .asciiz "Hello"
```

Keep `lcd_wait`, `lcd_instruction`, and `print_char` from `hello.s` unless you are intentionally changing the LCD wiring or switching to 4-bit mode.

## Serial I/O

Use `serial.s` as the starting point for terminal I/O. It initializes the ACIA, sends a startup string, then loops receiving bytes, printing them to the LCD, and echoing them back to the serial terminal.

ACIA setup from `serial.s`:

```asm
  lda #$00
  sta ACIA_STATUS ; soft reset

  ; lda #$1f      ; 8-N-1, 19200
  lda #$16        ; 8-N-1, 300
  sta ACIA_CTRL

  lda #$0b
  sta ACIA_CMD    ; no parity, no echo, no interrupts
```

Receive one byte:

```asm
rx_wait:
  lda ACIA_STATUS
  and #$08
  beq rx_wait

  lda ACIA_DATA
```

Send the byte in `A`:

```asm
send_char:
  pha
  sta ACIA_DATA
tx_wait:
  lda ACIA_STATUS
  and #$10
  beq tx_wait
  jsr tx_delay
  pla
  rts
```

The `tx_delay` matters for some W65C51 chips because transmit-ready can be reported too early.

## Connecting From The Laptop

For WozMon at 19200 baud:

```sh
stty -f /dev/cu.usbserial-A9B566FX cs8 -parenb -cstopb -crtscts
screen /dev/cu.usbserial-A9B566FX 19200
```

Alternative:

```sh
source venv/bin/activate
python -m serial.tools.miniterm /dev/cu.usbserial-A9B566FX 19200 --encoding ASCII --eol CR
```

Make sure the baud rate in your program matches the terminal. `wozmon.s` uses `$1F` for 19200 baud. `serial.s` currently uses `$16` for 300 baud unless you switch it back to `$1F`.

## Loading Small Programs With WozMon

WozMon is useful when you want to try short RAM programs without burning a new EEPROM for every change.

Basic commands:

```text
FF00          examine one address
FF00.FFFF    examine a range
0300: A9 00  store bytes starting at $0300
0300R         run code at $0300
```

To turn a binary into WozMon input:

```sh
hexdump -e '"1%03_ax: " 16/1 "%02X " "\n"' a.out | awk '{print toupper($0)}'
```

For RAM-loaded experiments, assemble code for the RAM address where you plan to load it, for example `$0300`, then paste or send the hexdump into WozMon.

When sending commands from a host script, do not stream bytes as fast as the laptop can write them. On this hardware, WozMon loading was reliable with roughly 50 ms between characters and 1 second between store lines. If a RAM program loops forever, or if a bad `R` command jumps to the wrong address, reset the 6502 to return to WozMon.

## Docs Validation Through WozMon

The `experiments/wozmon-ram-validation/` folder includes a small host-side validation script that loads a RAM program at `$0300` through WozMon and checks that the 6502 prints `DOCS OK` over serial.

Full hardware workflow:

```sh
make wozmon
make load_wozmon
```

After `make load_wozmon` finishes, move the EEPROM from the programmer to the 6502 computer, reset or power-cycle the 6502, and confirm the serial cable is connected.

Once WozMon is running on the 6502:

```sh
make docs_validation
```

The Makefile target uses `venv/bin/python` by default. Override it with `PYTHON=python3` if you installed `pyserial` somewhere else.

The script defaults to `/dev/cu.usbserial-A9B566FX` at 19200 baud. Override the serial settings if needed:

```sh
venv/bin/python experiments/wozmon-ram-validation/wozmon_docs_validation.py --port /dev/cu.usbserial-A9B566FX --baud 19200 --timeout 8
```

To inspect the WozMon store commands without touching hardware:

```sh
venv/bin/python experiments/wozmon-ram-validation/wozmon_docs_validation.py --dry-run
```

## A Practical New-Program Loop

1. Copy `hello.s` or `serial.s` to a new `.s` file.
2. Keep the address constants and reset-vector boilerplate.
3. Change the code under `reset`.
4. Assemble with `vasm6502_oldstyle -c02 -dotdir -Fbin your-file.s -o your-file.out`.
5. Burn with `minipro -p AT28C256 -w your-file.out`.
6. Put the EEPROM back in the computer and reset it.
7. If using serial, open the terminal before or right after reset.

## Common Mistakes

- Forgetting `ldx #$ff` / `txs` before using subroutines or stack operations.
- Writing to `PORTB` before setting `DDRB`.
- Using serial terminal baud that does not match `ACIA_CTRL`.
- Putting code at `$8000` but forgetting the reset vector at `$FFFC`.
- Accidentally using ROM as writable memory. Runtime variables need to live in RAM.
- Clobbering registers in subroutines without saving/restoring them when the caller expects them preserved.

## Next Good Experiments

- Change the LCD message in `hello.s`.
- Add a second line on the LCD by sending the HD44780 cursor-position command before printing more text.
- Modify `serial.s` to parse simple one-character commands.
- Use WozMon to load a small RAM program at `$0300` and run it with `0300R`.
- Write a subroutine that prints a byte as two hexadecimal characters.
