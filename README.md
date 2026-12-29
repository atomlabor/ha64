# HA64 – Home Assistant on the Commodore 64

**English** · [Deutsch](README.de.md)

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/atomlabor)
&nbsp;[![Atomlabor Blog](https://img.shields.io/badge/Blog-blog.atomlabor.de-6c5eb5?style=flat)](https://blog.atomlabor.de)
&nbsp;[![Build](https://github.com/atomlabor/ha64/actions/workflows/build.yml/badge.svg)](https://github.com/atomlabor/ha64/actions/workflows/build.yml)

<p align="center">
  <a href="#vibe-coded-openly-declared"><img src="docs/seal-en.svg" width="260" alt="Vibe coded, openly declared: AI as a tool, conceived and designed by humans, tested on real hardware"></a>
</p>

HA64 brings your smart home to a real C64. Every few seconds the [WiC64](https://github.com/WiC64-Team) Wi-Fi module
fetches a ready-drawn screen from your Home Assistant: clock, weather, temperatures, who is home, music, events,
shopping list, history and up to eight switches. You set it all up by drag and drop in the Home Assistant sidebar.

How it came about: **[HA64 in the Atomlabor Blog](https://blog.atomlabor.de/2026/12/ha64-home-assistant-dashboard-auf-dem.html)** (German).

| Page 1 | Page 2 |
|---|---|
| ![Page 1](docs/page1.png) | ![Page 2](docs/page2.png) |

*Preview with sample data. On the C64 the letters appear in the C64's original font.*

This is what it looks like on a real C64 (German, event titles blurred):

![HA64 on a real Commodore 64](docs/c64-echt.jpg)

## What you need

- a Commodore 64 (or C128 in C64 mode) with a **WiC64** on the user port, **or** a **C64 Ultimate**
  (also Ultimate 64 or Ultimate-II+) without WiC64, see [C64 Ultimate](#c64-ultimate-without-wic64)
- **Home Assistant OS** or **Supervised** (for Container/Core see [Without the app store](#without-the-app-store))

## Installation

1. In Home Assistant: **Settings › Apps › App store › ⋮ › Repositories** and add this address:

   ```
   https://github.com/atomlabor/ha64
   ```

   Or directly: [![Add repository](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fatomlabor%2Fha64)

2. Find **HA64** in the store, install and start it. The first start takes a few minutes because the app is built on
   your device.
3. On the app's page turn on **Show in sidebar**. **HA64** then appears in the sidebar. You can also open the setup
   with **Open web UI**. On first start HA64 has already made a page from your entities.

## Setting up

![Setup page](docs/setup.png)

- Drag **blocks** from the right into the page, or append them with "Add"
- Drag **entities** from the left into the slots of a block. On a phone: tap the entity, then tap the slot.
- Change the order with ⠿ or with ↑ ↓
- Every block but the first gets a heading you can change. If there is room, the first one gets one too
  (except the clock)
- Shorten long names with the field "Name on the C64" below the entity (readings, people, states, switches, history and
  text line). With "no name" the C64 shows only the value
- Below each block you set "Space above" (up to 3 empty rows) and "Divider line" (with heading or none)
- Add pages with **+ Page** (up to 9). **←** **→** move the open page, **Copy page** duplicates it
- The preview shows right away what it looks like on the C64. Don't forget to **Save**.

A page has 23 rows. Between two blocks there is one row with the heading. The table shows what a block needs at least.
HA64 spreads free rows itself as spacing. Switches, event list, readings, shopping list and history then grow too.

| Block | Rows | Content |
|---|---|---|
| Clock & weather | 4 | big clock, date, weather icon, outdoor temperature |
| Three readings | 3 | three sensors with icon and bar |
| People | 2 | up to four people: home or away |
| Two states | 2 | any two entities, e.g. door lock and window |
| Music | 2 | title and artist of a media player |
| Next event | 2 | next entry of a calendar, e.g. waste collection |
| Event list | 4 | the next four events from up to three calendars |
| Weather forecast | 3 | four days with icon, high and low, chance of rain |
| Switches | 4 | up to eight lights, switches, covers, scripts or scenes |
| 24 h history | 4 | bar chart of one reading over 24 hours |
| Shopping list | 3 | open items of a to-do list, six to fourteen depending on room |
| Text line | 1 | name and state of any entity |

## Language

HA64 speaks the language of your Home Assistant (**Settings › System › General**): English or German. For any other
language it uses English. You can also pick the language at the top of the setup page. This applies to the C64 screen,
all messages, the setup page and `ha64u.prg`. After switching, only `ha64u.prg` needs downloading again, `ha64.prg`
stays the same. Existing headings stay as they are: they are your own texts.

Another language is one more file: copy `ha64/app/lang/en.json` and translate it.

## On the C64

Load the program by URL in the WiC64 menu:

```
http://<IP-of-your-Home-Assistant>:8064/ha64.prg
```

The exact address is shown at the bottom right of the setup page. There you can also download `ha64.prg` to copy it to
disk or SD2IEC. The address of your Home Assistant is already entered in the program.

| Key | Function |
|---|---|
| Space or F1 | next page |
| 1–8 | switches of the "Switches" block on the current page |
| R | reload now |
| A | change the server address (only `ha64u.prg` on the Ultimate) |
| Q | quit |

While loading, a `*` blinks briefly at the top right. A red `x` means: no answer. HA64 then keeps trying by itself.

### C64 Ultimate without WiC64

The C64 Ultimate has networking built in. There is a separate version of the program for it, `ha64u.prg`. It goes
online through the Ultimate's Command Interface and needs no WiC64. It also runs on the Ultimate 64 and the
Ultimate-II+ (with network).

1. Enable **Command Interface** in the Ultimate menu (F2).
2. Download `ha64u.prg` on the setup page and copy it to the Ultimate's SD card or USB stick, or load it straight from
   the server: `http://<IP-of-your-Home-Assistant>:8064/ha64u.prg`
3. Start it in the Ultimate's file browser.

HA64 enters the address of your Home Assistant at download time. If the server does not answer after the start, the
program asks for the address (`host` or `host:port`). Press **A** to change it at any time. It applies until you load
the program again.

Display and keys are otherwise the same. Without the Command Interface the program says so at start. There is no WiC64
login on the Ultimate. If "Who may switch?" is set to WiC64 users, the Ultimate only displays. To switch from an
Ultimate, choose "Anyone on the home network".

A WiC64 on the Ultimate's user port works too, of course; then simply use `ha64.prg`.

See HA64 running on a C64 Ultimate: **[video by NewOldBits](https://www.youtube.com/watch?v=ntuidAPVnpY)** (YouTube, German, 4 minutes).

## Security

The WiC64 cannot log in to Home Assistant. That is why HA64 answers requests on port 8064 without a password. It
follows that:

- **Switching from the C64 is off by default.** You turn it on at the top of the setup page.
- **With WiC64 login (recommended):** under "Who may switch?" choose "Only approved WiC64 users". The C64 then sends a
  login token of its WiC64 with every key press 1–8, and HA64 has wic64.net check it. Only people on the list may
  switch. After the first key press the user appears on the setup page and can be approved with one click. You need
  WiC64 firmware 2.2.0 or newer and to be logged in to the [WiC64 portal](https://wic64.net) (log in once again after
  flashing). Just displaying needs no login, the token is only attached when switching.
  If the login fails, the reason is shown at the bottom of the C64 screen and on the setup page.
- **Without login** anyone in your home network can use the switches you put on your pages, nothing else.
- Anyone in the home network can read what is on your pages.
- **Never expose port 8064 to the internet**, not even through a tunnel.
- The setup page is only reachable through Home Assistant and needs your HA login.

## Without the app store

For Home Assistant **Container** or **Core** there is a Docker image:

1. Create a long-lived access token in Home Assistant (Profile › Security).
2. Open `docker-compose.yml` and set `HA_URL`, `HA_TOKEN` and `PUBLIC_HOST` (the IP of this machine in your network).
3. `docker compose up -d`
4. Set up in a browser on the same machine: `http://localhost:8099`
   C64: `http://<IP-of-this-machine>:8064/ha64.prg`

In this case the setup page has no password. That is why `docker-compose.yml` makes it reachable on the machine itself
only.

## How it works

```
C64 + WiC64     ──HTTP GET──▶  HA64 (port 8064)  ──REST API──▶  Home Assistant
C64 Ultimate    ◀─ 3027 bytes ─  draws the screen
```

The server draws the whole screen: 1000 characters, 1000 colours and 128 own characters for icons, frame, bars and the
big clock. The C64 only copies it into memory. That is why the program on the C64 is smaller than 1.5 KB (the Ultimate
version about 2.5 KB) and does not need to change for new blocks.

- `ha64/` – the app for Home Assistant (Python without extra packages, setup page in `app/web/`, texts in `app/lang/`)
- `client/` – the C64 program in 6502 assembler, see [client/README.md](client/README.md) (German)
- `tools/demo.py` – draws the preview images above
- `tools/sim_ultimate.py` – tests `ha64u.prg` in a 6502 simulator against a rebuilt Command Interface

Own blocks: add an entry to `BLOCKS` and a drawing function to `DRAW` in `ha64/app/render.py`, and name and help texts
to the files in `ha64/app/lang/`. The setup page picks it up automatically.

## Vibe coded, openly declared

HA64 is vibe coded: its code was written with AI, and I say so openly. The AI was the tool. What to build, how it
should look and whether it really works is decided by people, at the real machine.

| What | Who |
|---|---|
| Idea, concept, design | a human: Jens (Atomlabor) |
| Code | AI as a tool, directed by Jens |
| Beta testing on real hardware | humans: Jens on a C64 with WiC64, Holger on a C64 Ultimate |

Automated tests in a 6502 simulator run on GitHub as well. AI coding still has a dodgy reputation. I think it deserves
better, as long as you say how something was made and someone stands behind the result.

## Contributing

Bugs and ideas are welcome as [issues](https://github.com/atomlabor/ha64/issues), and so are photos of HA64 on real
C64s and translations.

## Thanks

- [Gideon Zweijtzer](https://github.com/GideonZ/1541ultimate) for the Ultimate firmware and the description of the
  Command Interface
- Holger for the address input on the C64 Ultimate
- [WiC64 team](https://github.com/WiC64-Team/wic64-library) for the WiC64, the protocol description and the
  [user authentication](https://github.com/WiC64-Team/wic64-library#user-authentication) with `%auth`
- [py65](https://github.com/mnaberez/py65) for the 6502 opcode table
- [Cinzel](https://github.com/NDISCOVER/Cinzel) (SIL Open Font License) for the lettering on the seal

All icons and fonts on the C64 screen were drawn anew for HA64. The letters come from your own C64's character ROM at
run time.

## Support

HA64 is a spare-time project and stays free. If you enjoy it, buy me a coffee:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/atomlabor)

More projects around retro computers, smart home and tech in the **[Atomlabor Blog](https://blog.atomlabor.de)**
(German).

## License

MIT – see [LICENSE](LICENSE). A project by [Atomlabor](https://github.com/atomlabor) ·
[blog.atomlabor.de](https://blog.atomlabor.de)
