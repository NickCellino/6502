# 6502 Breadboard Computer Notes

These notes describe the Ben Eater-style 6502 computer in this repo: a W65C02 CPU, 32 KB EEPROM, SRAM, W65C22 VIA for parallel I/O and LCD control, and a W65C51/6551 ACIA for RS-232 serial.

Source material used here:

- Ben Eater guide: https://eater.net/6502
- Schematics archived in `artifacts/schematics/ben-eater-6502/`
- Video transcripts archived in `artifacts/transcripts/ben-eater-6502/`
- Local programs: `hello.s`, `serial.s`, `wozmon.s`, `makerom.py`, `Makefile`

The only missing transcript is video 6, "RAM and bus timing"; YouTube did not expose a public caption track for that video. The RAM behavior below is still covered by the following video and the guide schematic.

## High-Level Machine Model

The 6502 has a 16-bit address bus and an 8-bit data bus. On each bus cycle, the CPU places an address on `A0..A15`, asserts read or write through `RWB`, and either reads a byte from the selected device or writes a byte to it.

There is no operating system unless you burn one into ROM. The program in EEPROM is the firmware. On reset, the CPU does not start at `$0000`; it reads a little-endian reset vector from `$FFFC/$FFFD`, loads that 16-bit value into the program counter, and begins executing there. The programs in this repo put code at `$8000` and set the reset vector to `$8000`.

Important CPU state:

- `A`: accumulator, used for most arithmetic and I/O byte transfers.
- `X`, `Y`: index registers, commonly used for loops, string indexing, and pointer offsets.
- `S`: stack pointer. The stack is always page 1, `$0100-$01FF`; `S=$FF` means the next push lands near `$01FF`.
- `P`: status flags. Branches like `BEQ`, `BNE`, `BCC`, and `BCS` depend on these flags.
- `PC`: program counter.

For reliable programs, reset code should initialize the stack:

```asm
ldx #$ff
txs
```

Subroutines use the stack. `JSR` pushes the return address to page 1, and `RTS` pulls it back. That means any program using `JSR`, interrupts, `PHA`, `PHX`, etc. needs working RAM at `$0100-$01FF`.

## Schematic Grounding

The archived schematics are the best reference for exact wiring:

- `artifacts/schematics/ben-eater-6502/6502.png`
- `artifacts/schematics/ben-eater-6502/6502-serial.png`

Connections that matter for software and emulation:

- The W65C02 `A0-A15` address lines form the address bus. ROM, RAM, VIA, and ACIA decode parts of this bus.
- The W65C02 `D0-D7` data lines form the shared data bus.
- `R/W` from the CPU connects to RAM, VIA, and ACIA read/write control.
- The 1 MHz oscillator drives the CPU clock path and the VIA `PHI2` input.
- CPU `RESET` is shared with VIA and ACIA reset.
- The VIA connects `PB0-PB7` to the LCD data pins and `PA5-PA7` to LCD `RS`, `R/W`, and `E`.
- The serial schematic adds a W65C51N ACIA, a 1.8432 MHz crystal circuit for ACIA timing, and a MAX232 that translates ACIA TTL serial to RS-232 voltage levels on the DB9 connector.

## Memory Map

The system uses simple address decoding, so several devices are mirrored across larger ranges. Use the canonical addresses below unless there is a deliberate reason not to.

| Address range | Device | Notes |
| --- | --- | --- |
| `$0000-$3FFF` | SRAM | RAM. Includes zero page `$0000-$00FF` and stack `$0100-$01FF`. |
| `$4000-$4FFF` | Unused / I/O space | Available in this decode scheme. |
| `$5000-$5003` | W65C51/6551 ACIA | Serial data/status/command/control registers. Mirrored in parts of `$5000-$5FFF`. |
| `$6000-$600F` | W65C22 VIA | Parallel I/O registers used for the LCD. Mirrored through much of `$6000-$6FFF`. |
| `$7000-$7FFF` | Hazard / do not use | With the serial decode, some addresses can enable both VIA and ACIA. Avoid this range. |
| `$8000-$FFFF` | 28C256 EEPROM | ROM. The reset vector lives at `$FFFC/$FFFD`. |

Why the ranges look like this:

- EEPROM is enabled when `A15=1`, so it appears at `$8000-$FFFF`.
- RAM is enabled when `A15=0` and `A14=0`, so it appears at `$0000-$3FFF`.
- VIA is selected when the upper address bits look like `$6000` range. Only `A0-A3` are used inside the VIA to choose one of its 16 registers, so many addresses mirror the same registers.
- ACIA is selected around `$5000`. Only `A0-A1` choose one of its four registers.

For an emulator, implement the canonical map first and optionally add mirrors once basic programs work.

## ROM Layout and Building Programs

The EEPROM is 32 KB. Because it is mapped at `$8000-$FFFF`, byte offset `0` in the ROM image appears to the CPU at address `$8000`.

The reset vector appears at CPU addresses `$FFFC/$FFFD`, which correspond to ROM image offsets `$7FFC/$7FFD`. It must be little-endian:

```asm
.org $fffc
.word reset
```

For a program starting at `$8000`, the vector bytes are:

```text
$FFFC = $00
$FFFD = $80
```

The repo currently builds with `vasm6502_oldstyle`:

```sh
make hello
make load
make serial
make load_serial
make wozmon
make load_wozmon
```

`makerom.py` shows the same idea manually: create a 32768-byte ROM image, place machine code at offset 0, fill unused bytes with `$EA` (`NOP`), then write the reset vector at offsets `$7FFC/$7FFD`.

## VIA and LCD

The W65C22 VIA is memory-mapped at `$6000`. In the local LCD programs:

```asm
PORTB = $6000
PORTA = $6001
DDRB  = $6002
DDRA  = $6003
```

`DDRB` and `DDRA` are data direction registers:

- bit `1` means output
- bit `0` means input

The LCD is an HD44780-style 16x2 character LCD. The local code uses 8-bit mode:

- VIA `PORTB` carries LCD data bits `D0-D7`.
- VIA `PORTA` carries control lines:
  - `E  = %10000000`
  - `RW = %01000000`
  - `RS = %00100000`

LCD commands in `hello.s`:

```asm
lda #%00111000  ; 8-bit mode, 2-line display, 5x8 font
jsr lcd_instruction
lda #%00001110  ; display on, cursor on, blink off
jsr lcd_instruction
lda #%00000110  ; entry mode
jsr lcd_instruction
lda #%00000001  ; clear display
jsr lcd_instruction
```

`lcd_instruction` writes a command with `RS=0`. `print_char` writes a character with `RS=1`. Both pulse `E` high and then low to latch the byte into the LCD.

`lcd_wait` polls the LCD busy flag:

1. Set `DDRB` to input.
2. Set `RW=1`, `RS=0`.
3. Pulse `E`.
4. Read `PORTB`.
5. If bit 7 is set, keep waiting.
6. Restore `DDRB` to output.

For an emulator, the minimal useful LCD model is:

- Track the last values written to `PORTA`, `PORTB`, `DDRA`, and `DDRB`.
- Detect a rising or falling `E` pulse while the CPU writes to `PORTA`.
- If `RS=0`, treat `PORTB` as an LCD command.
- If `RS=1`, append `PORTB` as a character to an LCD buffer.
- Either always report busy clear, or model a short busy delay after clear/home commands.

## Serial ACIA

The serial interface uses a W65C51/6551 ACIA at `$5000-$5003`:

```asm
ACIA_DATA   = $5000
ACIA_STATUS = $5001
ACIA_CMD    = $5002
ACIA_CTRL   = $5003
```

Register behavior used by this repo:

- Write `ACIA_STATUS` to soft-reset the ACIA.
- Write `ACIA_CTRL` to configure word format and baud rate.
- Write `ACIA_CMD` to configure parity, echo, and interrupts.
- Read `ACIA_STATUS` bit `$08` to test whether receive data is available.
- Read `ACIA_DATA` to consume a received byte.
- Write `ACIA_DATA` to transmit a byte.
- Read `ACIA_STATUS` bit `$10` to test transmit readiness.

`wozmon.s` configures `ACIA_CTRL=$1F`, which is 8-N-1 at 19200 baud for the WozMon setup. `serial.s` currently has `$16` selected for 300 baud and a commented `$1f` for 19200 baud.

There is a known W65C51 transmit-status issue in some chips: transmit-ready may be reported too early. Ben Eater's workaround is to add a software transmit delay after writing a byte. This repo does that in both `serial.s` and `wozmon.s`. Use the same workaround in RAM-loaded test programs that transmit several characters in a row.

For an emulator, a practical ACIA model is:

- `read($5001)` returns status with transmit-ready bit `$10` always set.
- If an input queue is non-empty, also set receive-ready bit `$08`.
- `read($5000)` pops one byte from the input queue.
- `write($5000, byte)` appends one byte to an output queue or terminal.
- `write($5001)`, `write($5002)`, and `write($5003)` update internal state but can initially be no-ops.

## WozMon

`wozmon.s` adapts Apple 1 WozMon to this machine by using the ACIA instead of Apple 1 display/keyboard hardware.

Important RAM locations:

```asm
XAML  = $24
XAMH  = $25
STL   = $26
STH   = $27
L     = $28
H     = $29
YSAV  = $2A
MODE  = $2B
IN    = $0200
```

Important ROM locations:

- Code is assembled near `$FEF9` so the monitor sits high in ROM.
- Vectors are at `$FFFA-$FFFF`.
- Reset vector points to `RESET`.

Useful commands:

```text
FF00          examine one address
FF00.FFFF    examine a range
0300: A9 00  store bytes starting at $0300
0300R         run code at $0300
```

For automated loading, pace WozMon input conservatively. On the physical machine validated here, 50 ms between characters and 1 second between store lines avoided dropped characters. After running a RAM program with `R`, reset the 6502 to get back to WozMon unless that program deliberately returns to the monitor.

The `README.md` hexdump pipeline formats a binary into WozMon input:

```sh
hexdump -e '"1%03_ax: " 16/1 "%02X " "\n"' a.out | awk '{print toupper($0)}'
```

## Writing New Programs

Use this checklist for new ROM programs:

1. Start code at `.org $8000` unless you have a reason to place it elsewhere.
2. Initialize the stack with `ldx #$ff` / `txs`.
3. Initialize every device you use. For VIA output, set the relevant `DDR` bits first.
4. Keep zero-page variables in `$0000-$00FF`, but avoid WozMon's zero-page variables if you want to return to WozMon.
5. Use RAM page 2 or higher for buffers (`$0200` is common in WozMon).
6. Keep code and constants in ROM, but remember ROM cannot be modified at runtime.
7. Put the reset vector at the end of the ROM image. The current `hello.s` and `serial.s` programs do this:

```asm
.org $fffc
.word reset
.word $eaea
```

`wozmon.s` uses `.org $fffa` because it fills the adjacent vector table too, but its useful startup path is still the reset vector pointing at `RESET`.

## Emulator Target

A first emulator does not need cycle accuracy to run the basic programs in this repo. It needs:

- W65C02 instruction behavior for the opcodes used by your programs.
- 64 KB address space with mapped RAM, ROM, VIA, and ACIA.
- Correct reset-vector behavior.
- Correct stack behavior on page 1.
- Enough VIA behavior to support LCD writes.
- Enough ACIA behavior to support WozMon and serial echo.

Suggested memory access skeleton:

```text
read(addr):
  if addr < $4000: return ram[addr]
  if addr in ACIA decoded range: return acia_read(addr & 3)
  if addr in VIA decoded range: return via_read(addr & 15)
  if addr >= $8000: return rom[addr - $8000]
  return open_bus

write(addr, value):
  if addr < $4000: ram[addr] = value
  else if addr in ACIA decoded range: acia_write(addr & 3, value)
  else if addr in VIA decoded range: via_write(addr & 15, value)
  else ignore ROM and unmapped writes
```

Use canonical decode first:

```text
ACIA: $5000-$5003
VIA:  $6000-$600F
```

Then add mirrors when needed:

```text
RAM:  A15=0 and A14=0
ROM:  A15=1
VIA:  upper bits select the $6000-style region; A0-A3 select register
ACIA: $5000-style region; A0-A1 select register
```

For test programs, start with:

1. Reset vector jumps to `$8000`.
2. A program writes bytes to `$6000` and `$6002`.
3. LCD hello world writes characters through VIA.
4. ACIA echo program receives a byte from emulator input and writes it back.
5. WozMon accepts `FF00` and prints memory contents.

## Serial Connection From Laptop

Current local setup notes from `README.md`:

```sh
stty -f /dev/cu.usbserial-A9B566FX cs8 -parenb -cstopb -crtscts
screen /dev/cu.usbserial-A9B566FX 19200
```

Alternative:

```sh
stty -f /dev/cu.usbserial-A9B566FX cs8 -parenb -cstopb -crtscts
source venv/bin/activate
python -m serial.tools.miniterm /dev/cu.usbserial-A9B566FX 19200 --encoding ASCII --eol CR
```
