# Changelog

## 1.7.0

HA64 now speaks English and German. It follows the language of Home Assistant (any other language: English), and you
can pick one at the top of the setup page. This covers the C64 screen, all messages, the setup page and `ha64u.prg`
(download `ha64u.prg` again if you use it in English; `ha64.prg` is unchanged). Temperatures in °F get the right colours
and bars. Existing headings stay as you typed them.

HA64 spricht jetzt Deutsch und Englisch und richtet sich nach der Sprache von Home Assistant (jede andere Sprache:
Englisch). Oben auf der Einrichtungsseite lässt sie sich auch selbst wählen. Das gilt für den C64-Bildschirm, alle
Meldungen, die Einrichtungsseite und `ha64u.prg`. Temperaturen in °F bekommen die richtigen Farben und Balken.
Vorhandene Überschriften bleiben, wie sie sind.

## 1.6.1

- Lange Termine werden nicht mehr einfach abgeschnitten: Zusätze in Klammern fallen zuerst weg („Restmüll (schwarz), Bio
  (braun)“ wird zu „Restmüll, Bio“). Ist Platz, geht der Titel in der Terminliste in der nächsten Zeile weiter.

## 1.6.0

Mehr Platz auf dem C64-Bildschirm:

- Freie Zeilen verteilt HA64 jetzt selbst: Leerzeilen zwischen den Abschnitten und unter den Überschriften, Schalter,
  Terminliste und Balken stehen luftiger. Auch der erste Baustein bekommt eine Überschrift, wenn Platz ist.
- Die Einkaufsliste zeigt mehr Einträge (bis 14), das 24-h-Diagramm wird höher und der Name daneben passt ganz hin.
- „Abstand davor“ und „Trennlinie“ gelten weiter. Volle Seiten bleiben so kompakt wie bisher.
- Vorhersage: Regenwahrscheinlichkeit und Tiefstwert kleben nicht mehr zusammen.
- Behoben: „keine Termine …“ lief über den rechten Rahmen hinaus.

Nur die App aktualisieren, die C64-Programme bleiben gleich.

## 1.5.0

- `ha64u.prg` (C64 Ultimate): Die Serveradresse lässt sich jetzt am C64 eingeben. Die Eingabe erscheint, wenn der
  Server nach dem Start nicht antwortet, oder mit **A**. **Dafür `ha64u.prg` neu laden.** Danke an Holger!

## 1.4.0

Neu:

- Schlägt der WiC64-Login fehl, steht der Grund unten am C64 und auf der Einrichtungsseite, zum Beispiel
  „WiC64 ohne Auth-Key: neu einloggen“. **Dafür `ha64.prg` neu auf den C64 laden.**
- Seiten lassen sich mit **←** **→** verschieben und mit **Seite kopieren** verdoppeln.

Behoben:

- Ein angetippter Platz blieb beim Seitenwechsel ausgewählt, die nächste Entität landete dann im falschen Baustein.
- Ein Tastendruck konnte doppelt schalten (an und gleich wieder aus), wenn die Antwort verloren ging. **Dafür `ha64.prg` neu auf den C64 laden.**
- Zweiter Schalter-Baustein auf einer Seite: Er zeigte Nummern, die nichts schalteten. Jetzt gilt jede Taste 1–8 pro Seite einmal, z. B. 1–4 oben und 5–8 unten.
- Fehlgeschlagenes Schalten zeigt nicht mehr „Home Assistant nicht erreichbar“, sondern eine kurze Meldung unter der Seite.
- Nach einem Abruffehler blieben Vorhersage, Termine, Verlauf oder Einkaufsliste bis zu 30 Minuten leer. Jetzt neuer Versuch nach 30 Sekunden.
- Einkaufsliste: „+n mehr“ überschreibt den sechsten Eintrag nicht mehr.
- „offline“ statt abgeschnittenem „unavailable“ bei Messwerten und Personen.
- Laufende mehrtägige Termine stehen unter „heute“ statt unter ihrem Starttag.
- Verschobene erste Bausteine behalten eine Überschrift.
- Kaputte Anfragen werden sauber abgewiesen, gleichzeitiges Speichern schlägt nicht mehr fehl.

## 1.3.0
- Layout feiner einstellen: pro Baustein „Abstand davor“ (bis 3 Leerzeilen) und „Trennlinie“ (mit Überschrift
  oder keine). So rücken Bausteine weiter auseinander oder stehen ohne Linie direkt untereinander, etwa mehrere
  Textzeilen als Liste
- „ohne Namen“ neben dem Feld „Name am C64“: der C64 zeigt dann nur den Wert, zum Beispiel wenn alle
  drei Messwerte zu einem Gerät gehören und die Einheit schon im Wert steht
- Verschieben, das die Seite zu voll machen würde, wird zurückgenommen statt Bausteine abzuschneiden


## 1.2.1
- Ist das WiC64 nicht eingeloggt, fragt der C64 beim Schalten gleich nochmal ohne Token. So steht unten,
  warum nicht geschaltet wurde, statt nur ein rotes x.
- Alle Fehlergründe von wic64.net werden angezeigt (auch „zu viele Anfragen“, max. 60 pro Minute)


## 1.2.0
- Neue Variante `ha64u.prg` für den C64 Ultimate (auch Ultimate 64 und Ultimate-II+): geht über das eingebaute
  Netz des Ultimate, ganz ohne WiC64. Download auf der Einrichtungsseite.


## 1.1.0
- Schalten nur für freigegebene WiC64-Benutzer: der C64 schickt beim Tastendruck 1–8 ein `%auth`-Token mit,
  HA64 prüft es bei wic64.net (WiC64-Firmware 2.2.0). Anzeigen funktioniert weiter ohne Login.
- Einrichtungsseite zeigt, wer zuletzt am C64 schalten wollte, mit „Freigeben“-Knopf
- C64-Programm baut die Abfrage jetzt selbst zusammen (neues ha64.prg nötig, kleiner als vorher)


## 1.0.2
- Feld „Name am C64“: lange Entitätsnamen für den C64 kürzen
- Kleine Werte genauer (0,01 kW statt 0,0 kW), ganze Zahlen ohne Nachkomma
- Docker ohne App-Store: PUBLIC_HOST für die richtige Adresse im C64-Programm
- Ko-fi und Blog auf der Einrichtungsseite

## 1.0.1
- Einrichtungsseite zeigt den richtigen Port, wenn 8064 in den App-Einstellungen geändert wurde
- Bessere erste Belegung: Raumtemperaturen und echte Lampen werden bevorzugt

## 1.0.0
- Erste öffentliche Version
- Einrichtung per Drag & Drop in der Home-Assistant-Seitenleiste mit Live-Vorschau
- 12 Bausteine: Uhr & Wetter, Drei Messwerte, Personen, Zwei Zustände, Musik, Nächster Termin,
  Terminliste, Wettervorhersage, Schalter, Verlauf 24 h, Einkaufsliste, Textzeile
- Bis zu 9 Seiten, am C64 mit Leertaste oder F1 durchblättern
- Schalten vom C64 aus ist standardmäßig aus
