After a rising edge of the reset input, the processor reads from fffc (low byte) then fffd (high byte),
then it loads that 2 byte value into the program counter.

## EEPROM
28C256
Mapped to address space 8000 - FFFF. ~A15 is mapped to ~CS so when A15 is high, EEPROM is enabled.

<TODO>
Address lines A0-A14 of the 6502 are connected to the address lines of the EEPROM.

Address lines A0-A14 of the 6502 are also connected to the address lines of the Versitile Interface Adapter.

A15 decides which one is selected (via Chip Select input).
</TODO>
