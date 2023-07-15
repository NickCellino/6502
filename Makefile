hello:
	vasm6502_oldstyle -dotdir -Fbin hello.s

load:
	minipro -p AT28C256 -w a.out

serial:
	vasm6502_oldstyle -dotdir -Fbin serial.s -o serial.out

load_serial:
	minipro -p AT28C256 -w serial.out

