PORTB = $6000
PORTA = $6001
DDRB = $6002
DDRA = $6003

ACIA_DATA   = $5000
ACIA_STATUS = $5001
ACIA_CMD    = $5002
ACIA_CTRL   = $5003

E  = %10000000
RW = %01000000
RS = %00100000

  .org $8000

reset:
  ; Initialize Stack Pointer to FF
  ldx #$ff
  txs

  lda #%11111111  ; Set all pins on port B to output
  sta DDRB

  lda #%11100000  ; Set top 3 pins on port A to output
  sta DDRA

lcd:
  ; Initialize LCD display
  lda #%00111000       ; Set 8-bit mode; 2-line display; 5x8 font
  jsr lcd_instruction
  lda #%00001110       ; Set display on; Cursor on; Blink off
  jsr lcd_instruction
  lda #%00000110       ; Set entry mode
  jsr lcd_instruction
  lda #%00000001       ; Clear display
  jsr lcd_instruction

	ldx #0

; Initialize UART
init_uart:
	lda #$00
	sta ACIA_STATUS ; soft reset (value not important)

;	lda #$1f ; N-8-1, 19200
	lda #$16 ; N-8-1, 300
	sta ACIA_CTRL

	lda #$0b
	sta ACIA_CMD ; no parity, no echo, no interrupts

send_the_message:
	jsr send_message

rx_wait:
	lda ACIA_STATUS
	and #$08 ; check if receive data register full
	beq rx_wait

	lda ACIA_DATA
	jsr print_char
	jsr send_char
	jmp rx_wait

send_message:
	pha
	ldx #0
send_message_1:
	lda uart_message,x
	beq send_message_done
	jsr send_char
	inx
	jmp send_message_1
send_message_done:
	pla
	rts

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

tx_delay:
	phx
	ldx #100
tx_delay_1:
	dex 
	bne tx_delay_1
	plx
	rts

loop:
  jmp loop

message: .asciiz "sup"
uart_message: .asciiz "hi, hello there"

lcd_wait:
	pha
	lda #%00000000   ; Set all pins on PortB as input
	sta DDRB
lcdbusy:
	lda #RW
	sta PORTA
	lda #(RW | E)
	sta PORTA
	lda PORTB
	and #%10000000
	bne lcdbusy

	lda #RW          ; Cleanup enable bit
	sta PORTA
	lda #%11111111   ; Set all pins on PortB as output
	sta DDRB
	pla
	rts

lcd_instruction:
  jsr lcd_wait
  sta PORTB
  lda #0
  sta PORTA
  lda #E
  sta PORTA
  lda #0
  sta PORTA
  rts

print_char:
	pha
  jsr lcd_wait
  sta PORTB
  lda #RS
  sta PORTA
  lda #(RS | E)
  sta PORTA
  lda #RS
  sta PORTA
	pla
  rts

  .org $fffc
  .word reset
  .word $eaea
