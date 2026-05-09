# Docs Validation Notes

## Current Validation Script

- Added `wozmon_docs_validation.py` to load a tiny RAM program at `$0300` through WozMon.
- The script uses the documented serial default `/dev/cu.usbserial-A9B566FX` at 19200 baud.
- The RAM program uses `ACIA_DATA=$5000`, `ACIA_STATUS=$5001`, and transmit-ready bit `$10`, then prints `DOCS OK` followed by carriage return.
- WozMon EEPROM build/burn remains explicit: run `make wozmon` and `make load_wozmon` before moving the EEPROM and running the validation script.

## Issues And Documentation Gaps To Watch During Hardware Run

- The documented USB serial device `/dev/cu.usbserial-A9B566FX` worked on the validation laptop.
- Initial WozMon input pacing was too fast: one run showed `0300R` arrive as `030R`, causing WozMon to use the wrong address. Conservative defaults were changed to 50 ms between characters and 1 second between store lines.
- Initial RAM-program transmit delay was too short: RAM readback was correct, but serial output from the program was corrupted. Increasing the delay loop from `$40` to `$FF` fixed the hardware run.
- Record the exact WozMon startup text or prompt behavior after reset; current docs give commands but not a ready-state check.
- Record whether `stty` setup is required before pyserial use or only before `screen`.

## Local Validation

- Ran `python3 -m py_compile experiments/wozmon-ram-validation/wozmon_docs_validation.py`.
- Ran `python3 experiments/wozmon-ram-validation/wozmon_docs_validation.py --dry-run` and confirmed the generated commands load at `$0300` and end with `0300R`.
- Ran `python3 experiments/wozmon-ram-validation/wozmon_docs_validation.py --dry-run --address 0x400` to confirm address relocation works.
- Ran `make wozmon` to confirm WozMon still assembles.
- System `python3` did not have `pyserial`; the repo `venv` had broken `pip`, so `venv/bin/python -m ensurepip --upgrade` was used and then `venv/bin/pip install -r requirements.txt` installed `pyserial==3.5`.
- Ran `make load_wozmon` with the TL866II+ programmer; minipro erased, wrote, read back, and reported `Verification OK`.
- Ran the hardware validation through WozMon after moving the EEPROM to the 6502 computer and resetting. Final command used `--char-delay 0.05 --line-delay 1.0 --timeout 15 --verify-readback --verbose` and observed `DOCS OK`.
