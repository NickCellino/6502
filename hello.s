PORTB = $6000
PORTA = $6001
DDRB = $6002
DDRA = $6003

E  = %10000000
RW = %01000000
RS = %00100000

  .org $8000

reset:
  lda #%11111111  ; Set all pins on port B to output
  sta DDRB

  lda #%11100000  ; Set top 3 pins on port A to output
  sta DDRA

lcd:
  ; Set 8-bit mode; 2-line display; 5x8 font
  lda #%00111000
  sta PORTB

  ; Start toggle enable
  lda #0
  sta PORTA

  lda #E
  sta PORTA

  lda #0
  sta PORTA
  ; END toggle enable


  ; Set display on; Cursor on; Blink off
  lda #%00001110
  sta PORTB

  ; Start toggle enable
  lda #0
  sta PORTA

  lda #E
  sta PORTA

  lda #0
  sta PORTA
  ; END toggle enable


  ; Set entry mode
  lda #%00000110
  sta PORTB

  ; Start toggle enable
  lda #0
  sta PORTA

  lda #E
  sta PORTA

  lda #0
  sta PORTA
  ; END toggle enable


  ; Write the letter H
  lda #"H"
  sta PORTB

  ; Start toggle enable
  lda #RS
  sta PORTA

  lda #(RS | E)
  sta PORTA

  lda #RS
  sta PORTA
  ; END toggle enable

  ; Write the letter i
  lda #"i"
  sta PORTB

  ; Start toggle enable
  lda #RS
  sta PORTA

  lda #(RS | E)
  sta PORTA

  lda #RS
  sta PORTA
  ; END toggle enable

loop:
  jmp loop

  .org $fffc
  .word reset
  .word $eaea
