# HA64 – Home Assistant auf dem Commodore 64

[English](README.md) · **Deutsch**

[![Unterstütze mich auf Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/atomlabor)
&nbsp;[![Atomlabor Blog](https://img.shields.io/badge/Blog-blog.atomlabor.de-6c5eb5?style=flat)](https://blog.atomlabor.de)
&nbsp;[![Build](https://github.com/atomlabor/ha64/actions/workflows/build.yml/badge.svg)](https://github.com/atomlabor/ha64/actions/workflows/build.yml)

<p align="center">
  <a href="#vibe-coded-offen-deklariert"><img src="docs/seal-de.svg" width="260" alt="Vibe coded, offen deklariert: KI als Werkzeug, von Menschen erdacht und gestaltet, an echter Hardware erprobt"></a>
</p>

HA64 bringt dein Smart Home auf einen echten C64. Das WLAN-Modul [WiC64](https://github.com/WiC64-Team) holt alle paar
Sekunden einen fertig gezeichneten Bildschirm von deinem Home Assistant: Uhr, Wetter, Temperaturen, wer zu Hause
ist, Musik, Termine, Einkaufsliste, Verlauf und bis zu acht Schalter. Eingerichtet wird alles per Drag & Drop
in der Home-Assistant-Seitenleiste.

Wie es dazu kam: **[HA64 im Atomlabor Blog](https://blog.atomlabor.de/2026/12/ha64-home-assistant-dashboard-auf-dem.html)**.

| Seite 1 | Seite 2 |
|---|---|
| ![Seite 1](docs/seite1.png) | ![Seite 2](docs/seite2.png) |

*Vorschau mit Beispieldaten. Am C64 erscheinen die Buchstaben in der Original-Schrift des C64.*

So sieht es auf einem echten C64 aus (Termine unkenntlich gemacht):

![HA64 auf einem echten Commodore 64](docs/c64-echt.jpg)

## Was du brauchst

- einen Commodore 64 (oder C128 im C64-Modus) mit **WiC64** am Userport, **oder** einen **C64 Ultimate**
  (auch Ultimate 64 oder Ultimate-II+) ohne WiC64, siehe [C64 Ultimate](#c64-ultimate-ohne-wic64)
- **Home Assistant OS** oder **Supervised** (für Container/Core siehe [Ohne App-Store](#ohne-app-store))

## Installation

1. In Home Assistant: **Einstellungen › Apps › App-Store › ⋮ › Repositories** und diese Adresse hinzufügen:

   ```
   https://github.com/atomlabor/ha64
   ```

   Oder direkt: [![Repository hinzufügen](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fatomlabor%2Fha64)

2. **HA64** im Store suchen, installieren und starten. Der erste Start dauert ein paar Minuten, weil die App auf
   deinem Gerät gebaut wird.
3. Auf der Seite der App **In Seitenleiste anzeigen** einschalten. Dann erscheint **HA64** in der Seitenleiste.
   Alternativ öffnest du die Einrichtung mit **Web-UI öffnen**. Beim ersten Start hat HA64 schon eine Seite aus
   deinen Entitäten angelegt.

## Einrichten

![Einrichtungsseite](docs/einrichtung.png)

- **Bausteine** von rechts in die Seite ziehen oder mit „Hinzufügen“ anhängen
- **Entitäten** von links in die Plätze eines Bausteins ziehen. Auf dem Handy: Entität antippen, dann den Platz
  antippen.
- Reihenfolge mit ⠿ verschieben oder mit ↑ ↓
- Jeder Baustein außer dem ersten bekommt eine Überschrift, die du ändern kannst. Ist Platz, bekommt auch der erste eine
  (außer der Uhr)
- Lange Namen kürzt du mit dem Feld „Name am C64“ unter der Entität (bei Messwerten, Personen, Zuständen, Schaltern, Verlauf und Textzeile). Mit „ohne Namen“ zeigt der C64 nur den Wert
- Unter jedem Baustein stellst du „Abstand davor“ (bis 3 Leerzeilen) und „Trennlinie“ (mit Überschrift oder keine) ein
- Weitere Seiten mit **+ Seite** (bis zu 9). Mit **←** **→** verschiebst du die offene Seite, **Seite kopieren**
  verdoppelt sie
- Die Vorschau zeigt sofort, wie es am C64 aussieht. **Speichern** nicht vergessen.

Eine Seite hat 23 Zeilen. Zwischen zwei Bausteinen steht eine Zeile mit der Überschrift. Die Tabelle zeigt, was ein
Baustein mindestens braucht. Freie Zeilen verteilt HA64 selbst als Abstand. Schalter, Terminliste, Messwerte,
Einkaufsliste und Verlauf werden dann auch größer.

| Baustein | Zeilen | Inhalt |
|---|---|---|
| Uhr & Wetter | 4 | große Uhr, Datum, Wettersymbol, Außentemperatur |
| Drei Messwerte | 3 | drei Sensoren mit Symbol und Balken |
| Personen | 2 | bis zu vier Personen: da oder weg |
| Zwei Zustände | 2 | zwei beliebige Entitäten, z. B. Türschloss und Fenster |
| Musik | 2 | Titel und Interpret eines Media-Players |
| Nächster Termin | 2 | nächster Eintrag eines Kalenders, z. B. Müllabfuhr |
| Terminliste | 4 | die nächsten vier Termine aus bis zu drei Kalendern |
| Wettervorhersage | 3 | vier Tage mit Symbol, Höchst- und Tiefstwert, Regenwahrscheinlichkeit |
| Schalter | 4 | bis zu acht Lichter, Schalter, Rollos, Skripte oder Szenen |
| Verlauf 24 h | 4 | Balkendiagramm eines Messwerts über 24 Stunden |
| Einkaufsliste | 3 | offene Einträge einer To-do-Liste, sechs bis vierzehn je nach Platz |
| Textzeile | 1 | Name und Zustand einer beliebigen Entität |

## Sprache

HA64 spricht die Sprache deines Home Assistant (**Einstellungen › System › Allgemein**): Deutsch oder Englisch. Bei
jeder anderen Sprache nimmt es Englisch. Oben auf der Einrichtungsseite kannst du die Sprache auch selbst wählen.
Das gilt für den C64-Bildschirm, alle Meldungen, die Einrichtungsseite und `ha64u.prg`. Nach einem Wechsel lädst du
nur `ha64u.prg` neu, `ha64.prg` bleibt gleich. Vorhandene Überschriften bleiben, wie sie sind: Das sind deine eigenen
Texte.

Eine weitere Sprache ist eine Datei: `ha64/app/lang/en.json` kopieren und übersetzen.

## Am C64

Im WiC64-Menü das Programm per URL laden:

```
http://<IP-deines-Home-Assistant>:8064/ha64.prg
```

Die genaue Adresse steht unten rechts auf der Einrichtungsseite. Dort kannst du `ha64.prg` auch herunterladen,
um sie auf Diskette oder SD2IEC zu kopieren. Die Adresse deines Home Assistant ist im Programm schon eingetragen.

| Taste | Funktion |
|---|---|
| Leertaste oder F1 | nächste Seite |
| 1–8 | Schalter des Bausteins „Schalter“ auf der aktuellen Seite |
| R | sofort neu laden |
| A | Serveradresse ändern (nur `ha64u.prg` am Ultimate) |
| Q | beenden |

Oben rechts blinkt beim Laden kurz ein `*`. Ein rotes `x` heißt: keine Antwort. HA64 versucht es dann von selbst
weiter.

### C64 Ultimate ohne WiC64

Der C64 Ultimate hat Netzwerk eingebaut. Dafür gibt es eine eigene Variante des Programms, `ha64u.prg`. Sie geht über
das Command Interface des Ultimate ins Netz und braucht kein WiC64. Sie läuft auch auf dem Ultimate 64 und dem
Ultimate-II+ (mit Netzwerk).

1. Im Ultimate-Menü (F2) die Einstellung **Command Interface** einschalten.
2. `ha64u.prg` auf der Einrichtungsseite herunterladen und auf die SD-Karte oder den USB-Stick des Ultimate kopieren,
   oder direkt vom Server laden: `http://<IP-deines-Home-Assistant>:8064/ha64u.prg`
3. Im Dateibrowser des Ultimate starten.

Die Adresse deines Home Assistant trägt HA64 beim Download ein. Antwortet der Server nach dem Start nicht, fragt
das Programm nach der Adresse (`Host` oder `Host:Port`). Mit **A** änderst du sie jederzeit. Sie gilt, bis du das
Programm neu lädst.

Anzeige und Tasten sind sonst gleich. Fehlt das Command Interface, sagt das Programm beim Start Bescheid.
Den WiC64-Login gibt es am Ultimate nicht. Steht „Wer darf schalten?“ auf WiC64-Benutzer, zeigt der Ultimate nur an.
Wer am Ultimate schalten will, stellt „Jeder im Heimnetz“ ein.

Ein WiC64 am Userport des Ultimate funktioniert natürlich auch, dann einfach `ha64.prg` nehmen.

So sieht HA64 auf einem C64 Ultimate aus: **[Video von NewOldBits](https://www.youtube.com/watch?v=ntuidAPVnpY)** (YouTube, 4 Minuten).

## Sicherheit

Das WiC64 kann sich bei Home Assistant nicht anmelden. Deshalb beantwortet HA64 auf Port 8064 Anfragen ohne
Passwort. Daraus folgt:

- **Schalten vom C64 ist standardmäßig aus.** Du schaltest es oben auf der Einrichtungsseite ein.
- **Mit WiC64-Login (empfohlen):** Unter „Wer darf schalten?“ stellst du „Nur freigegebene WiC64-Benutzer“ ein.
  Dann schickt der C64 bei jedem Tastendruck 1–8 ein Login-Token seines WiC64 mit, und HA64 lässt es bei wic64.net
  prüfen. Schalten darf nur, wer in der Liste steht. Nach dem ersten Tastendruck erscheint der Benutzer auf der
  Einrichtungsseite und lässt sich mit einem Klick freigeben. Voraussetzung: WiC64-Firmware 2.2.0 oder neuer und
  im [WiC64-Portal](https://wic64.net) eingeloggt (nach dem Flashen einmal neu einloggen). Fürs reine Anzeigen braucht
  es keinen Login, das Token wird nur beim Schalten angehängt.
  Klappt der Login nicht, steht der Grund unten am C64 und auf der Einrichtungsseite.
- **Ohne Login** kann jeder in deinem Heimnetz die Schalter bedienen, die du auf deine Seiten gelegt hast, sonst nichts.
- Was auf deinen Seiten steht, kann jeder im Heimnetz abrufen.
- **Port 8064 nie ins Internet freigeben**, auch nicht über einen Tunnel.
- Die Einrichtungsseite ist nur über Home Assistant erreichbar und braucht deine HA-Anmeldung.

## Ohne App-Store

Für Home Assistant **Container** oder **Core** gibt es ein Docker-Image:

1. In Home Assistant ein langlebiges Zugriffstoken anlegen (Profil › Sicherheit).
2. `docker-compose.yml` öffnen, `HA_URL`, `HA_TOKEN` und `PUBLIC_HOST` (die IP dieses Rechners im Heimnetz)
   eintragen.
3. `docker compose up -d`
4. Einrichtung im Browser auf demselben Rechner: `http://localhost:8099`
   C64: `http://<IP-dieses-Rechners>:8064/ha64.prg`

Die Einrichtungsseite hat in diesem Fall kein Passwort. Deshalb ist sie in der `docker-compose.yml` nur auf dem
Rechner selbst erreichbar.

## So funktioniert es

```
C64 + WiC64     ──HTTP GET──▶  HA64 (Port 8064)  ──REST API──▶  Home Assistant
C64 Ultimate    ◀─ 3027 Bytes ─  zeichnet den Bildschirm
```

Der Server zeichnet den kompletten Bildschirm: 1000 Zeichen, 1000 Farben und 128 eigene Zeichen für Symbole,
Rahmen, Balken und die große Uhr. Der C64 kopiert das nur noch in den Speicher. Deshalb braucht das Programm auf
dem C64 weniger als 1,5 KB und muss für neue Bausteine nicht geändert werden.

- `ha64/` – die App für Home Assistant (Python ohne Zusatzpakete, Einrichtungsseite in `app/web/`)
- `client/` – das C64-Programm in 6502-Assembler, siehe [client/README.md](client/README.md)
- `tools/demo.py` – zeichnet die Vorschaubilder oben
- `tools/sim_ultimate.py` – testet `ha64u.prg` in einem 6502-Simulator gegen ein nachgebautes Command Interface

Eigene Bausteine: in `ha64/app/render.py` einen Eintrag in `BLOCKS` und eine Zeichenfunktion in `DRAW` anlegen,
Name und Hilfetexte in die Dateien unter `ha64/app/lang/` eintragen. Die Einrichtungsseite übernimmt ihn automatisch.

## Vibe coded, offen deklariert

HA64 ist gevibecoded: Der Code ist mit KI entstanden, und das sage ich offen. Die KI war das Werkzeug. Was gebaut
wird, wie es aussehen soll und ob es wirklich läuft, entscheiden Menschen, an der echten Maschine.

| Was | Wer |
|---|---|
| Idee, Konzept, Design | ein Mensch: Jens (Atomlabor) |
| Code | KI als Werkzeug, angeleitet von Jens |
| Beta-Test an echter Hardware | Menschen: Jens am C64 mit WiC64, Holger am C64 Ultimate |

Dazu laufen auf GitHub automatische Tests in einem 6502-Simulator. KI-Coding steckt noch in der Schmuddelecke. Ich
finde, da gehört es nicht hin, solange man sagt, wie etwas entstanden ist, und jemand für das Ergebnis geradesteht.

## Mitmachen

Fehler und Ideen gern als [Issue](https://github.com/atomlabor/ha64/issues). Fotos von HA64 auf echten C64 sind
besonders willkommen.

## Danke

- [Gideon Zweijtzer](https://github.com/GideonZ/1541ultimate) für die Ultimate-Firmware und die Beschreibung des
  Command Interface
- Holger für die Adresseingabe am C64 Ultimate
- [WiC64-Team](https://github.com/WiC64-Team/wic64-library) für das WiC64, die Protokollbeschreibung und die
  [Benutzer-Anmeldung](https://github.com/WiC64-Team/wic64-library#user-authentication) mit `%auth`
- [Cinzel](https://github.com/NDISCOVER/Cinzel) (SIL Open Font License) für die Schrift im Siegel
- [py65](https://github.com/mnaberez/py65) für die 6502-Opcode-Tabelle

Alle Symbole und Schriften auf dem C64-Bildschirm sind für HA64 neu gezeichnet. Die Buchstaben stammen zur Laufzeit
aus dem Zeichen-ROM deines eigenen C64.

## Unterstützen

HA64 ist ein Freizeitprojekt und bleibt kostenlos. Wenn es dir Freude macht, spendier mir gern einen Kaffee:

[![Unterstütze mich auf Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/atomlabor)

Mehr Projekte rund um Retro-Computer, Smart Home und Technik gibt es im
**[Atomlabor Blog](https://blog.atomlabor.de)**.

## Lizenz

MIT – siehe [LICENSE](LICENSE). Ein Projekt von [Atomlabor](https://github.com/atomlabor) ·
[blog.atomlabor.de](https://blog.atomlabor.de)
