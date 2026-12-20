; HA64U - Home-Assistant-Dashboard fuer den C64 Ultimate (ohne WiC64)
; Holt alle paar Sekunden 3027 Bytes: 1000 Zeichen, 1000 Farben,
; 1024 Bytes eigene Zeichen (128-255), Rahmen- und Hintergrundfarbe,
; Anzahl der Seiten. https://github.com/atomlabor/ha64
; per HTTP GET vom HA64-Server und kopiert sie in den Bildschirm.
; Tasten: 1-8 schalten, Leertaste/F1 naechste Seite, R neu laden, Q beenden.
; Netz ueber das Ultimate Command Interface ($DF1C-$DF1F), Ziel 3 = Netzwerk:
; TCP-Verbindung oeffnen, "GET /s?..." senden, Antwort lesen, HTTP-Kopf
; ueberspringen. Laeuft auf C64 Ultimate, Ultimate 64 und Ultimate-II(+).
; Im Menue muss "Command Interface" eingeschaltet sein.

ptr = $fb
t0 = $fd
t1 = $fe
buf = $c000
chr = $3800
size = 3027
bend = $d0          ; Empfangspuffer $c000-$cfff (HTTP-Kopf + Daten)
sptr = $22
uctl = $df1c         ; schreiben: Steuerung, lesen: Status
ucmd = $df1d         ; schreiben: Kommando, lesen: Kennung $c9
udat = $df1e
usta = $df1f
scr = $0400
col = $d800

        .org $0801
        .byte $0b,$08,$0a,$00,$9e,$32,$30,$36,$31,$00,$00,$00   ; 10 SYS2061

start:  lda ucmd          ; Command Interface da? ($c9, mit IRQ $49)
        and #$7f
        cmp #$49
        beq ucok
        ldx #0
nomsg:  lda nouci,x
        beq nomend
        jsr $ffd2
        inx
        bne nomsg
nomend: rts
ucok:   lda #$0c          ; Fehler loeschen, laufendes Kommando abbrechen
        sta uctl
        lda #0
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

main:   jsr fetch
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
fetch:  lda #42           ; * oben rechts = laedt
        sta $0427
        lda #1
        sta $d827
        lda #0
        sta sock
        ldx #0            ; TCP oeffnen: 03 07 <port lo> <port hi> <host>
        lda #3
        sta cmdb,x
        inx
        lda #7
        sta cmdb,x
        inx
        lda port
        sta cmdb,x
        inx
        lda port+1
        sta cmdb,x
        inx
        ldy #0
chost:  lda host,y
        sta cmdb,x
        inx
        iny
        cpy hlen
        bne chost
        stx cmdl
        lda #<sock
        sta ptr
        lda #>sock
        sta ptr+1
        lda #0
        sta skipn
        lda #12           ; Verbindungsaufbau: bis ca. 12 s
        jsr ucall
        bcc fo1
        jmp ferr
fo1:
        jsr st00
        beq fo2
        jmp ferr
fo2:
        ldx #0            ; Anfrage senden: 03 11 <sock> "GET /s?p=1&k=0&u=1 HTTP/1.0" CR LF CR LF
        lda #3
        sta cmdb,x
        inx
        lda #$11
        sta cmdb,x
        inx
        lda sock
        sta cmdb,x
        inx
        ldy #0
cget:   lda getq,y
        beq cgend
        cmp #1            ; Platzhalter Seite
        bne cg2
        lda page
cg2:    cmp #2            ; Platzhalter Taste
        bne cg3
        lda key
cg3:    sta cmdb,x
        inx
        iny
        bne cget
cgend:  stx cmdl
        lda #<junk
        sta ptr
        lda #>junk
        sta ptr+1
        lda #2
        jsr ucall
        bcs fclose
        jsr st00
        bne fclose
        lda #<buf         ; Antwort lesen, bis der Server schliesst
        sta ptr
        lda #>buf
        sta ptr+1
        lda #0
        sta tries
        sta tries+1
rloop:  ldx #0            ; 03 10 <sock> <800 lo> <800 hi>
        lda #3
        sta cmdb
        lda #$10
        sta cmdb+1
        lda sock
        sta cmdb+2
        lda #<800
        sta cmdb+3
        lda #>800
        sta cmdb+4
        lda #5
        sta cmdl
        lda #2            ; die ersten 2 Bytes = Laenge, ueberspringen
        sta skipn
        lda #2
        jsr ucall
        bcs fclose
        lda stat
        cmp #$30
        bne fclose
        lda stat+1
        cmp #$30          ; "00" Daten
        beq rloop
        cmp #$31          ; "01" Server hat geschlossen = fertig
        beq rdone
        cmp #$32          ; "02" noch nichts da: kurz warten
        bne fclose
        inc tries
        bne rwait
        inc tries+1
        lda tries+1
        cmp #2            ; ca. 12 s ohne Daten = Fehler
        bcs fclose
rwait:  ldy #20
rw1:    dex
        bne rw1
        dey
        bne rw1
        jmp rloop

fclose: jsr sclose
ferr:   lda #24           ; rotes x oben rechts = Fehler
        sta $0427
        lda #2
        sta $d827
        rts

; Socket schliessen: 03 09 <sock>
sclose: lda sock
        beq scend
        sta cmdb+2
        lda #3
        sta cmdb
        lda #9
        sta cmdb+1
        lda #3
        sta cmdl
        lda #<junk
        sta ptr
        lda #>junk
        sta ptr+1
        lda #0
        sta skipn
        lda #2
        jsr ucall
scend:  rts

; HTTP-Kopf suchen (CR LF CR LF), "200" pruefen, Daten nach buf schieben
rdone:  lda ptr           ; Ende merken
        sta eptr
        lda ptr+1
        sta eptr+1
        lda buf+9
        cmp #$32
        bne ferr
        lda buf+10
        cmp #$30
        bne ferr
        lda buf+11
        cmp #$30
        bne ferr
        lda #<buf
        sta sptr
        lda #>buf
        sta sptr+1
hfind:  ldy #0
        lda (sptr),y
        cmp #13
        bne hnext
        iny
        lda (sptr),y
        cmp #10
        bne hnext
        iny
        lda (sptr),y
        cmp #13
        bne hnext
        iny
        lda (sptr),y
        cmp #10
        beq hfound
hnext:  inc sptr
        bne hn2
        inc sptr+1
hn2:    lda sptr+1
        cmp #>(buf+1024)  ; Kopf ist nie laenger als 1 KB
        bcc hfind
        jmp ferr
hfound: lda sptr          ; Datenanfang = sptr + 4
        clc
        adc #4
        sta sptr
        bcc hf2
        inc sptr+1
hf2:    lda eptr          ; Laenge = Ende - Anfang, muss 3027 sein
        sec
        sbc sptr
        tax
        lda eptr+1
        sbc sptr+1
        cmp #>size
        bne ferr2
        cpx #<size
        bne ferr2
        lda #<buf         ; nach vorne schieben
        sta ptr
        lda #>buf
        sta ptr+1
        ldx #>(size+255)
        ldy #0
mv:     lda (sptr),y
        sta (ptr),y
        iny
        bne mv
        inc sptr+1
        inc ptr+1
        dex
        bne mv
        jmp show
ferr2:  jmp ferr

; ---- Kommando an das Ultimate ---------------------------------
; cmdb/cmdl = Kommando, A = Timeout in s. Antwortdaten nach (ptr), die
; ersten skipn Bytes werden verworfen. Status: die ersten 2 Zeichen in stat.
; C=1 bei Timeout.
ucall:  sta t2
        lda #0
        sta stat
        sta stat+1
        sta statn
        ldx #0
upush:  lda cmdb,x
        sta ucmd
        inx
        cpx cmdl
        bne upush
        lda #1            ; PUSH_CMD
        sta uctl
uwait:  lda #0
        sta t0
        sta t1
uwl:    lda uctl
        and #$30
        cmp #$20          ; Data Last oder Data More?
        bcs uread
        dec t0
        bne uwl
        dec t1
        bne uwl
        dec t2
        bne uwl
        lda #$04          ; ABORT
        sta uctl
        sec
        rts
uread:  sta ustate
urd:    bit uctl          ; Bit 7: Daten da
        bpl ustat
        lda udat
        ldy skipn
        beq ust
        dec skipn
        jmp urd
ust:    ldy ptr+1
        cpy #bend         ; nie ueber $cfff hinaus schreiben
        bcs urd
        ldy #0
        sta (ptr),y
        inc ptr
        bne urd
        inc ptr+1
        jmp urd
ustat:  bvc uacc          ; Bit 6: Status da
        lda usta
        ldx statn
        cpx #2
        bcs ustat2
        sta stat,x
        inc statn
ustat2: bit uctl
        jmp ustat
uacc:   lda #2            ; DATA_ACC
        sta uctl
        lda ustate
        cmp #$30          ; Data More: es kommt noch ein Block
        bne uok
        lda #2
        sta t2
        jmp uwait
uok:    clc
        rts

; Z=1 wenn Status "00"
st00:   lda stat
        cmp #$30
        bne st0e
        lda stat+1
        cmp #$30
st0e:   rts

show:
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

; ---- Variablen ------------------------------------------------
key:    .byte 0
page:   .byte 0
pages:  .byte 1
last:   .byte 0
ticks:  .byte 0
t2:     .byte 0
sock:   .byte 0
junk:   .byte 0,0,0,0
skipn:  .byte 0
stat:   .byte 0,0
statn:  .byte 0
ustate: .byte 0
tries:  .byte 0,0
eptr:   .byte 0,0
cmdl:   .byte 0
cmdb:   .fill 64, 0
getq:   .text "GET /s?p="
        .byte 1
        .text "&k="
        .byte 2
        .text "&u=1 HTTP/1.0"
        .byte 13,10,13,10,0
nouci:  .byte 13
        .text "HA64: KEIN ULTIMATE COMMAND INTERFACE."
        .byte 13
        .text "BITTE IM ULTIMATE-MENUE (F2) DIE"
        .byte 13
        .text "EINSTELLUNG COMMAND INTERFACE"
        .byte 13
        .text "EINSCHALTEN."
        .byte 13,0
; ---- Adresse des Servers, wird beim Download eingetragen -------
        .text "HA6U"
port:   .word 8064
hlen:   .byte hend-host
host:   .text "192.168.178.2"
hend:   .fill 48-(hend-host), 0
