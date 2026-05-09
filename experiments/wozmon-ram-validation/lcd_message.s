PORTB = $6000
PORTA = $6001
DDRB = $6002
DDRA = $6003

E  = %10000000
RW = %01000000
RS = %00100000

  .org $0300

start:
  ldx #$ff
  txs

  lda #%11111111
  sta DDRB

  lda #%11100000
  sta DDRA

  lda #%00111000
  jsr lcd_instruction
  lda #%00001110
  jsr lcd_instruction
  lda #%00000110
  jsr lcd_instruction
  lda #%00000001
  jsr lcd_instruction

  ldx #0
print_message:
  lda message,x
  beq done
  jsr print_char
  inx
  jmp print_message

done:
  jmp done

message: .asciiz "WOZMON LCD"

lcd_wait:
  pha
  lda #%00000000
  sta DDRB
lcdbusy:
  lda #RW
  sta PORTA
  lda #(RW | E)
  sta PORTA
  lda PORTB
  and #%10000000
  bne lcdbusy

  lda #RW
  sta PORTA
  lda #%11111111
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
  jsr lcd_wait
  sta PORTB
  lda #RS
  sta PORTA
  lda #(RS | E)
  sta PORTA
  lda #RS
  sta PORTA
  rts
