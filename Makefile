PYTHON ?= venv/bin/python

hello:
	vasm6502_oldstyle -c02 -dotdir -Fbin hello.s

load:
	minipro -p AT28C256 -w a.out

serial:
	vasm6502_oldstyle -c02 -dotdir -Fbin serial.s -o serial.out

load_serial:
	minipro -p AT28C256 -w serial.out

lcd_message:
	vasm6502_oldstyle -c02 -dotdir -Fbin experiments/wozmon-ram-validation/lcd_message.s -o experiments/wozmon-ram-validation/lcd_message.out

wozmon:
	vasm6502_oldstyle -c02 -dotdir -Fbin wozmon.s -o wozmon.out

load_wozmon:
	minipro -p AT28C256 -w wozmon.out

docs_validation:
	$(PYTHON) experiments/wozmon-ram-validation/wozmon_docs_validation.py

load_lcd_message_ram:
	$(PYTHON) experiments/wozmon-ram-validation/wozmon_load.py experiments/wozmon-ram-validation/lcd_message.out --address 0x0300 --verify-readback --run --verbose
