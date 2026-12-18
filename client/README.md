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

## Adresse

Am Ende des Programms steht hinter der Kennung `HA64` die Abfrage-URL (max. 200 Zeichen).
Der Server trägt dort beim Download seine eigene Adresse ein, du musst nichts von Hand ändern.
