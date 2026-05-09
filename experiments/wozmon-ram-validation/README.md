# WozMon RAM Validation Experiments

This folder contains the small hardware experiments used to validate the docs against the physical 6502 computer.

## Files

- `wozmon_docs_validation.py`: loads a tiny `$0300` RAM program through WozMon and verifies that it prints `DOCS OK` over serial.
- `wozmon_load.py`: generic WozMon binary loader for small RAM programs.
- `lcd_message.s`: RAM program that initializes the LCD through the VIA and displays `WOZMON LCD`.
- `notes.md`: observations from the validation run.

## Workflow

Build and burn WozMon first:

```sh
make wozmon
make load_wozmon
```

Move the EEPROM to the 6502 computer and reset or power-cycle it.

Run the serial validation:

```sh
make docs_validation
```

Run the LCD RAM demo:

```sh
make lcd_message
make load_lcd_message_ram
```

Both host-side loaders default to `/dev/cu.usbserial-A9B566FX` at 19200 baud and use conservative WozMon pacing.
