# HA64

[Deutsch weiter unten](#deutsch)

Home Assistant dashboard for the Commodore 64 with the WiC64 Wi-Fi module.

## Setting up

1. Start the app, turn on **Show in sidebar** and open **HA64** in the sidebar (or **Open web UI**).
2. On first start HA64 already makes a page from your entities.
3. Drag blocks from the right into the page and entities from the left into the slots.
   On a phone: tap the entity, then tap the slot. Add more pages with **+ Page** or **Copy page** and sort them with
   **←** **→**.
4. **Save**. The preview shows what it looks like on the C64.

HA64 uses the language of Home Assistant (English or German, otherwise English). You can also pick it at the top of the
setup page.

## On the C64

Load the program by URL in the WiC64 menu:

    http://<IP-of-your-Home-Assistant>:8064/ha64.prg

The address is also shown at the bottom right of the setup page.

**C64 Ultimate without WiC64:** use `ha64u.prg` (download on the setup page or `http://<IP>:8064/ha64u.prg`).
"Command Interface" must be enabled in the Ultimate menu (F2). Switching with WiC64 login does not work on the
Ultimate. If the server does not answer, `ha64u.prg` asks for the address.

| Key | Function |
|---|---|
| Space / F1 | next page |
| 1–8 | switches of the "Switches" block (if allowed) |
| R | reload now |
| A | change the server address (only `ha64u.prg`) |
| Q | quit |

## Security

The WiC64 cannot log in, so port 8064 has no password. That is why switching from the C64 is off by default.

Recommended: under "Who may switch?" choose **Only approved WiC64 users**. HA64 then has wic64.net check the WiC64's
login token on every key press 1–8 (firmware 2.2.0, logged in to the WiC64 portal). If the login fails, the reason is
shown at the bottom of the C64 screen and on the setup page. With "no auth key", log out and in again in the WiC64
portal. Without this setting anyone in your home network can use the switches on your pages.
Never expose port 8064 to the internet.

## Support

Do you like HA64? [Ko-fi: buy me a coffee](https://ko-fi.com/atomlabor) ·
more projects in the [Atomlabor Blog](https://blog.atomlabor.de) ·
source code on [GitHub](https://github.com/atomlabor/ha64)

## Deutsch

Home-Assistant-Dashboard für den Commodore 64 mit dem WLAN-Modul WiC64.

### Einrichten

1. App starten, **In Seitenleiste anzeigen** einschalten und in der Seitenleiste **HA64** öffnen
   (oder **Web-UI öffnen**).
2. Beim ersten Start legt HA64 schon eine Seite aus deinen Entitäten an.
3. Bausteine von rechts in die Seite ziehen, Entitäten von links in die Plätze ziehen.
   Auf dem Handy: Entität antippen, dann den Platz antippen. Weitere Seiten legst du mit **+ Seite** oder
   **Seite kopieren** an und sortierst sie mit **←** **→**.
4. **Speichern**. Die Vorschau zeigt, wie es am C64 aussieht.

HA64 nimmt die Sprache von Home Assistant (Deutsch oder Englisch, sonst Englisch). Oben auf der Einrichtungsseite
lässt sie sich auch selbst wählen.

### Am C64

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

### Sicherheit

Das WiC64 kann sich nicht anmelden. Deshalb hat Port 8064 kein Passwort.
Schalten vom C64 ist darum standardmäßig aus.

Empfohlen: Stell unter „Wer darf schalten?“ **Nur freigegebene WiC64-Benutzer** ein. Dann prüft HA64 bei jedem
Tastendruck 1–8 das Login-Token des WiC64 bei wic64.net (Firmware 2.2.0, im WiC64-Portal eingeloggt).
Klappt der Login nicht, steht der Grund unten am C64 und auf der Einrichtungsseite. Bei „ohne Auth-Key“ im
WiC64-Portal ab- und wieder anmelden.
Ohne diese Einstellung kann jeder in deinem Heimnetz die Schalter auf den Seiten bedienen.
Gib Port 8064 nie ins Internet frei.

### Unterstützen

Gefällt dir HA64? [Ko-fi: Kaffee spendieren](https://ko-fi.com/atomlabor) ·
Mehr Projekte im [Atomlabor Blog](https://blog.atomlabor.de) ·
Quellcode auf [GitHub](https://github.com/atomlabor/ha64)
