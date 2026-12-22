# C64-Client

`ha64.asm` ist das Programm für den C64 (6502-Assembler, WiC64-Protokoll „Standard“, Befehl `$01` HTTP GET).
Es holt alle 13 Sekunden 3027 Bytes vom HA64-Server: 1000 Zeichen, 1000 Farben, 1024 Bytes eigene
Zeichen (Bildschirmcodes 128–255), Rahmen- und Hintergrundfarbe und die Anzahl der Seiten.

Die Buchstaben (Codes 0–127) kopiert das Programm beim Start aus dem Zeichen-ROM des C64.

## Bauen

    pip install py65
    python3 asm6502.py ha64.asm ha64.prg
    cp ha64.prg ../ha64/app/ha64.prg

`asm6502.py` ist ein kleiner Zwei-Pass-Assembler, der nur die Opcode-Tabelle von py65 nutzt.

## Anfrage

Das Programm setzt die URL bei jeder Abfrage neu zusammen:
`<prefix>p=<seite>&k=<taste>`, bei den Tasten 1–8 zusätzlich `a=%auth&` davor. Das WiC64 (ab Firmware 2.2.0)
ersetzt `%auth` durch ein Login-Token, das der Server bei wic64.net prüfen kann.
Bricht das WiC64 die Anfrage selbst ab (Status 2, z. B. ohne Login), holt das Programm mit Befehl `$2A` den
Grund vom WiC64 und schickt die Anfrage einmal ohne Token, mit dem Grund als `&e=<text>` (höchstens 39 Zeichen).
Bei allen anderen Fehlern wiederholt es den Tastendruck nicht, sonst könnte er doppelt schalten.

    python3 asm6502.py ha64.asm ha64.prg > labels.txt
    python3 ../tools/sim_wic64.py ha64.prg labels.txt

## C64 Ultimate: ha64u.asm

`ha64u.asm` ist dieselbe Anzeige für C64 Ultimate, Ultimate 64 und Ultimate-II+ ohne WiC64. Es nutzt das
[Ultimate Command Interface](https://github.com/GideonZ/1541ultimate/tree/master/doc) (`$DF1C`–`$DF1F`),
Ziel 3 = Netzwerk:

1. `03 07 <port lo> <port hi> <host>` öffnet eine TCP-Verbindung, Antwort: Socket-Nummer
2. `03 11 <socket> GET /s?p=1&k=0&u=1 HTTP/1.0` (plus Leerzeile) schickt die Anfrage
3. `03 10 <socket> <800 lo> <800 hi>` liest in Stücken, bis der Status `01` meldet (Server hat geschlossen).
   Status `02` heißt „noch nichts da“, dann fragt das Programm kurz darauf nochmal.
4. Der HTTP-Kopf wird übersprungen, der Rest muss genau 3027 Bytes lang sein.

`u=1` sagt dem Server, dass die Anfrage von einem Ultimate kommt. Ein WiC64-Login ist damit nicht möglich.
Hinter der Kennung `HA6U` stehen Port (2 Bytes), Länge und Hostname (max. 48 Zeichen), die der Server beim Download
einträgt. Antwortet diese Adresse nach dem Start nicht, oder mit Taste A, lässt sie sich am C64 eingeben (nur im
RAM, `addr_menu`, Beitrag von Holger).

Test ohne Hardware:

    python3 asm6502.py ha64u.asm ha64u.prg > labels_u.txt
    python3 ../tools/sim_ultimate.py ha64u.prg labels_u.txt

## Sprachen

`ha64.asm` zeigt selbst keinen Text, alles kommt fertig vom Server. `ha64u.asm` hat eigene Texte (Adresseingabe und
Fehlermeldung beim Start), je Sprache in `ha64u_text_<code>.asm`. Der Server liefert beim Download die passende Datei,
ohne eigene Datei die englische.

    python3 asm6502.py ha64u.asm ha64u.prg          # Deutsch
    python3 asm6502.py ha64u.asm ha64u_en.prg en    # English
    cp ha64u.prg ha64u_en.prg ../ha64/app/

## Adresse

Am Ende des Programms steht hinter der Kennung `HA64` der Anfang der Abfrage-URL, z. B.
`http://192.168.1.10:8064/s?` (max. 180 Zeichen, davor ein Längenbyte).
Der Server trägt dort beim Download seine eigene Adresse ein, du musst nichts von Hand ändern.
