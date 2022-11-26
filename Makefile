hello:
	vasm6502_oldstyle -dotdir -Fbin hello.s

load:
	minipro -p AT28C256 -w a.out
