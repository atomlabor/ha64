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

## Adresse

Am Ende des Programms steht hinter der Kennung `HA64` der Anfang der Abfrage-URL, z. B.
`http://192.168.1.10:8064/s?` (max. 180 Zeichen, davor ein Längenbyte).
Der Server trägt dort beim Download seine eigene Adresse ein, du musst nichts von Hand ändern.
