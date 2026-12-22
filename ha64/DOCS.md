# HA64

Home-Assistant-Dashboard für den Commodore 64 mit dem WLAN-Modul WiC64.

## Einrichten

1. App starten, **In Seitenleiste anzeigen** einschalten und in der Seitenleiste **HA64** öffnen
   (oder **Web-UI öffnen**).
2. Beim ersten Start legt HA64 schon eine Seite aus deinen Entitäten an.
3. Bausteine von rechts in die Seite ziehen, Entitäten von links in die Plätze ziehen.
   Auf dem Handy: Entität antippen, dann den Platz antippen. Weitere Seiten legst du mit **+ Seite** oder
   **Seite kopieren** an und sortierst sie mit **←** **→**.
4. **Speichern**. Die Vorschau zeigt, wie es am C64 aussieht.

## Am C64

Im WiC64-Menü das Programm per URL laden:

    http://<IP-deines-Home-Assistant>:8064/ha64.prg

Die Adresse steht auch unten rechts auf der Einrichtungsseite.

**C64 Ultimate ohne WiC64:** `ha64u.prg` nehmen (Download auf der Einrichtungsseite oder
`http://<IP>:8064/ha64u.prg`). Im Ultimate-Menü (F2) muss „Command Interface“ eingeschaltet sein.
Schalten mit WiC64-Login geht am Ultimate nicht.
Antwortet der Server nicht, fragt `ha64u.prg` nach der Adresse.

| Taste | Funktion |
|---|---|
| Leertaste / F1 | nächste Seite |
| 1–8 | Schalter des Bausteins „Schalter“ (wenn erlaubt) |
| R | sofort neu laden |
| A | Serveradresse ändern (nur `ha64u.prg`) |
| Q | beenden |

## Sicherheit

Das WiC64 kann sich nicht anmelden. Deshalb hat Port 8064 kein Passwort.
Schalten vom C64 ist darum standardmäßig aus.

Empfohlen: Stell unter „Wer darf schalten?“ **Nur freigegebene WiC64-Benutzer** ein. Dann prüft HA64 bei jedem
Tastendruck 1–8 das Login-Token des WiC64 bei wic64.net (Firmware 2.2.0, im WiC64-Portal eingeloggt).
Klappt der Login nicht, steht der Grund unten am C64 und auf der Einrichtungsseite. Bei „ohne Auth-Key“ im
WiC64-Portal ab- und wieder anmelden.
Ohne diese Einstellung kann jeder in deinem Heimnetz die Schalter auf den Seiten bedienen.
Gib Port 8064 nie ins Internet frei.

## Unterstützen

Gefällt dir HA64? [Ko-fi: Kaffee spendieren](https://ko-fi.com/atomlabor) ·
Mehr Projekte im [Atomlabor Blog](https://blog.atomlabor.de) ·
Quellcode auf [GitHub](https://github.com/atomlabor/ha64)
