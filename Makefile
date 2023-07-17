hello:
	vasm6502_oldstyle -c02 -dotdir -Fbin hello.s

load:
	minipro -p AT28C256 -w a.out

serial:
	vasm6502_oldstyle -c02 -dotdir -Fbin serial.s -o serial.out

load_serial:
	minipro -p AT28C256 -w serial.out

wozmon:
	vasm6502_oldstyle -c02 -dotdir -Fbin wozmon.s -o wozmon.out

load_wozmon:
	minipro -p AT28C256 -w wozmon.out
