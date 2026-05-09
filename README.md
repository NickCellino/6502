# 6502 Breadboard Computer

Programs, notes, and validation experiments for a [Ben Eater-style](https://eater.net/6502) W65C02 breadboard computer with EEPROM, SRAM, W65C22 VIA LCD output, and W65C51/6551 serial I/O.

Start here:

- [Getting Started](getting-started.md): write, build, burn, and run small 6502 programs.
- [Hardware and Software Notes](docs.md): memory map, VIA/LCD behavior, ACIA serial details, WozMon notes, and emulator guidance.
- [WozMon RAM Validation Experiments](experiments/wozmon-ram-validation/README.md): host-side scripts and RAM programs used to validate the docs on the physical computer.

## Prerequisites

Install the EEPROM programmer CLI:

```sh
brew install minipro
```

Install Python dependencies into the local virtualenv when using the host-side serial scripts:

```sh
venv/bin/pip install -r requirements.txt
```

## Build And Burn

```sh
make hello
make load

make serial
make load_serial

make wozmon
make load_wozmon
```

`make load*` targets write to an AT28C256 EEPROM using `minipro`. After writing, move the EEPROM to the 6502 computer and reset or power-cycle it.

## Serial Console

WozMon uses 19200 baud on the documented USB serial adapter:

```sh
stty -f /dev/cu.usbserial-A9B566FX cs8 -parenb -cstopb -crtscts
screen /dev/cu.usbserial-A9B566FX 19200
```

Alternative with pyserial:

```sh
source venv/bin/activate
python -m serial.tools.miniterm /dev/cu.usbserial-A9B566FX 19200 --encoding ASCII --eol CR
```

## WozMon Basics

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
