; HA64 - Home-Assistant-Dashboard fuer C64 + WiC64
; Holt alle paar Sekunden 3027 Bytes: 1000 Zeichen, 1000 Farben,
; 1024 Bytes eigene Zeichen (128-255), Rahmen- und Hintergrundfarbe,
; Anzahl der Seiten. https://github.com/atomlabor/ha64
; per HTTP GET vom HA64-Server und kopiert sie in den Bildschirm.
; Tasten: 1-8 schalten, Leertaste/F1 naechste Seite, R neu laden, Q beenden.
; Protokoll: WiC64 Standard ("R", Kommando $01 = HTTP GET)

ptr = $fb
t0 = $fd
t1 = $fe
buf = $c000
chr = $3800
size = 3027
req = $cf00          ; Anfrage: "R", $01, Laenge, URL (hinter dem Empfangspuffer)
url = $cf04
scr = $0400
col = $d800

        .org $0801
        .byte $0b,$08,$0a,$00,$9e,$32,$30,$36,$31,$00,$00,$00   ; 10 SYS2061

start:  lda #0
        sta $d020
        sta $d021
        sei               ; ROM-Zeichensatz (klein) nach $3800
        lda $01
        and #$fb
        sta $01
        ldx #0
crom:   lda $d800,x
        sta chr,x
        lda $d900,x
        sta chr+$100,x
        lda $da00,x
        sta chr+$200,x
        lda $db00,x
        sta chr+$300,x
        inx
        bne crom
        lda $01
        ora #$04
        sta $01
        cli
        lda #6
        sta $d021
        lda #14
        sta $d020
        lda #$1e          ; Bildschirm $0400, Zeichensatz $3800
        sta $d018
        lda #$80          ; Shift+C= Umschaltung sperren
        sta $0291
        lda #$93          ; Bildschirm loeschen
        jsr $ffd2
        lda #$30          ; Taste "0" = nur aktualisieren
        sta key
        lda #$31          ; Seite 1
        sta page

main:   lda #0
        sta noau
        jsr fetch
        lda bad           ; mit %auth fehlgeschlagen (z. B. WiC64 nicht
        beq fok           ; eingeloggt)? Dann ohne Token nochmal, damit der
        lda key           ; Server sagen kann, warum nicht geschaltet wird.
        cmp #$31
        bcc fok
        cmp #$39
        bcs fok
        inc noau
        jsr fetch
fok:
        lda $a1
        sta last
        lda #0
        sta ticks
wait:   jsr $ffe4
        beq tick
        cmp #$31
        bcc nodig
        cmp #$3a
        bcs nodig
        sta key
        jmp main
nodig:  cmp #$20          ; Leertaste = Seite wechseln
        beq flip
        cmp #$85          ; F1 ebenso
        beq flip
        cmp #$52          ; R
        beq refr
        cmp #$51          ; Q
        beq quit
tick:   lda $a1           ; ca. alle 4,3 s
        cmp last
        beq wait
        sta last
        inc ticks
        lda ticks
        cmp #3            ; ca. 13 s
        bcc wait
refr:   lda #$30
        sta key
        jmp main
flip:   inc page          ; naechste Seite, nach der letzten wieder "1"
        lda page
        sec
        sbc #$30
        cmp pages
        bcc refr
        beq refr
        lda #$31
        sta page
        jmp refr
quit:   lda #$15
        sta $d018
        lda #14
        sta $d020
        lda #6
        sta $d021
        lda #0
        sta $0291
        lda #$93
        jmp $ffd2

; ---- eine Abfrage -------------------------------------------
; URL zusammensetzen: <prefix> [a=%auth&] p=<seite>&k=<taste>
; %auth nur bei den Tasten 1-8: das WiC64 (ab Firmware 2.2.0) setzt dort
; ein Token fuer den wic64.net-Login ein. Ohne Login bleibt die Anzeige so
; trotzdem nutzbar.
fetch:  ldx #0
        ldy #0
cpre:   lda prefix,y
        sta url,x
        inx
        iny
        cpy plen
        bne cpre
        lda noau
        bne noauth
        lda key
        cmp #$31
        bcc noauth
        cmp #$39
        bcs noauth
        ldy #0
cauth:  lda authq,y
        sta url,x
        inx
        iny
        cpy #8
        bne cauth
noauth: lda #$70          ; p
        sta url,x
        inx
        lda #$3d          ; =
        sta url,x
        inx
        lda page
        sta url,x
        inx
        lda #$26          ; &
        sta url,x
        inx
        lda #$6b          ; k
        sta url,x
        inx
        lda #$3d          ; =
        sta url,x
        inx
        lda key
        sta url,x
        inx
        stx req+2         ; Laenge der URL
        lda #0
        sta req+3
        lda #$52          ; R
        sta req
        lda #$01          ; HTTP GET
        sta req+1
        txa
        clc
        adc #4
        sta total
        lda #0
        sta bad
        lda #42           ; * oben rechts = laedt
        sta $0427
        lda #1
        sta $d827
        sei
        lda $dd0d         ; FLAG2 loeschen
        lda $dd02
        ora #$04
        sta $dd02         ; PA2 Ausgang
        lda $dd00
        ora #$04
        sta $dd00         ; PA2 high: ESP soll empfangen
        lda #$ff
        sta $dd03         ; Userport Ausgang
        ldx #0
send:   lda req,x
        sta $dd01
        jsr hs
        bcs fail
        inx
        cpx total
        bne send
        lda #0
        sta $dd03         ; Userport Eingang
        lda $dd00
        and #$fb
        sta $dd00         ; PA2 low: bereit zum Empfang
        lda #12           ; bis ca. 12 s auf HTTP-Antwort warten
        jsr hsn
        bcs fail
        lda $dd01         ; Quittung an ESP
        jsr hs
        bcs fail
        lda $dd01
        sta status
        jsr hs
        bcs fail
        lda $dd01
        sta remlo
        sta sizlo
        jsr hs
        bcs fail
        lda $dd01
        sta remhi
        sta sizhi
        lda #<buf
        sta ptr
        lda #>buf
        sta ptr+1
rcv:    lda remlo
        ora remhi
        beq done
        jsr hs
        bcs fail
        lda $dd01
        ldy ptr+1
        cpy #$d0          ; nie ueber $cfff hinaus schreiben
        bcs skip
        ldy #0
        sta (ptr),y
skip:   inc ptr
        bne dec16
        inc ptr+1
dec16:  lda remlo
        bne declo
        dec remhi
declo:  dec remlo
        jmp rcv

fail:   jsr fin
err:    lda #1
        sta bad
        lda #24           ; rotes x oben rechts = Fehler
        sta $0427
        lda #2
        sta $d827
        rts

fin:    lda #0
        sta $dd03
        lda $dd0d
        cli
        rts

done:   jsr fin
        lda status
        bne err
        lda sizlo
        cmp #<size
        bne err
        lda sizhi
        cmp #>size
        bne err
        ldx #0
copy:   lda buf,x
        sta scr,x
        lda buf+250,x
        sta scr+250,x
        lda buf+500,x
        sta scr+500,x
        lda buf+750,x
        sta scr+750,x
        lda buf+1000,x
        sta col,x
        lda buf+1250,x
        sta col+250,x
        lda buf+1500,x
        sta col+500,x
        lda buf+1750,x
        sta col+750,x
        inx
        cpx #250
        bne copy
        ldx #0            ; eigene Zeichen 128-255
cgly:   lda buf+2000,x
        sta chr+$400,x
        lda buf+2256,x
        sta chr+$500,x
        lda buf+2512,x
        sta chr+$600,x
        lda buf+2768,x
        sta chr+$700,x
        inx
        bne cgly
        lda buf+3024
        sta $d020
        lda buf+3025
        sta $d021
        lda buf+3026      ; Anzahl Seiten
        sta pages
        rts

; ---- Handshake abwarten (FLAG2 = Bit 4 in $dd0d) -------------
; hs: ca. 2 s Timeout, hsn: A = Timeout in Sekunden. C=1 Timeout
hs:     lda #2
hsn:    sta t2
        lda #0
        sta t0
        sta t1
hsl:    lda #$10
        bit $dd0d
        bne hsok
        dec t0
        bne hsl
        dec t1
        bne hsl
        dec t2
        bne hsl
        sec
        rts
hsok:   clc
        rts

; ---- Variablen ------------------------------------------------
key:    .byte 0
page:   .byte 0
pages:  .byte 1
last:   .byte 0
ticks:  .byte 0
status: .byte 0
remlo:  .byte 0
remhi:  .byte 0
sizlo:  .byte 0
sizhi:  .byte 0
t2:     .byte 0
bad:    .byte 0
noau:   .byte 0

; ---- Anfrage, wird vom Server beim Download eingetragen -------
authq:  .text "a=%auth&"
total:  .byte 0
; ---- Adresse des Servers, wird beim Download eingetragen -------
        .text "HA64"
plen:   .byte preend-prefix
prefix: .text "http://192.168.178.2:8064/s?"
preend: .fill 180-(preend-prefix), 0
