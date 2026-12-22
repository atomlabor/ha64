"""HA64 page renderer: a page is a list of blocks stacked inside the frame.

Each block type has a fixed height in screen rows and a set of slots that the
setup page fills with entities. Between two blocks sits a divider line that
carries the block's label. Rows 1-23 are available (row 0 and 24 are frame).
"""
import datetime

from glyphs import (G, Screen, clean, num, fnum, fit, temp_color, WEATHER_DE,
                    WEATHER_ICON, DAYS, DAYS_LONG, MONTHS,
                    BLACK, WHITE, RED, CYAN, PURPLE, GREEN, BLUE, YELLOW, ORANGE,
                    BROWN, LRED, DGREY, GREY, LGREEN, LBLUE, LGREY)

CONTENT_ROWS = 23
TOGGLE_DOMAINS = ['light', 'switch', 'input_boolean', 'cover', 'fan', 'script', 'scene', 'automation']

# type -> definition. 'slots': (key, label, allowed domains or None for any)
BLOCKS = {
    'uhr': {
        'name': 'Uhr & Wetter', 'height': 4,
        'help': 'Große Uhr, Datum, Wettersymbol und Außentemperatur',
        'slots': [('weather', 'Wetter', ['weather']), ('temp', 'Außentemperatur', ['sensor'])],
    },
    'sensoren': {
        'name': 'Drei Messwerte', 'height': 3,
        'help': 'Bis zu drei Sensoren mit Symbol und Balken (Temperatur, Feuchte, Akku, Leistung ...)',
        'slots': [('s1', 'Messwert 1', ['sensor', 'input_number', 'number']),
                  ('s2', 'Messwert 2', ['sensor', 'input_number', 'number']),
                  ('s3', 'Messwert 3', ['sensor', 'input_number', 'number'])],
    },
    'personen': {
        'name': 'Personen', 'height': 2,
        'help': 'Bis zu vier Personen: da oder weg',
        'slots': [(f'p{i}', f'Person {i}', ['person', 'device_tracker']) for i in range(1, 5)],
    },
    'status': {
        'name': 'Zwei Zustände', 'height': 2,
        'help': 'Zwei beliebige Entitäten nebeneinander, z. B. Türschloss und Fenster',
        'slots': [('a', 'Links', None), ('b', 'Rechts', None)],
    },
    'medien': {
        'name': 'Musik', 'height': 2,
        'help': 'Titel und Interpret eines Media-Players',
        'slots': [('player', 'Media-Player', ['media_player'])],
    },
    'termin': {
        'name': 'Nächster Termin', 'height': 2,
        'help': 'Nächster Eintrag eines Kalenders, z. B. Müllabfuhr',
        'slots': [('cal', 'Kalender', ['calendar'])],
        'options': {'icon': ['cal', 'trash']},
    },
    'termine': {
        'name': 'Terminliste', 'height': 4,
        'help': 'Die nächsten vier Termine aus bis zu drei Kalendern',
        'slots': [('c1', 'Kalender 1', ['calendar']), ('c2', 'Kalender 2', ['calendar']),
                  ('c3', 'Kalender 3', ['calendar'])],
    },
    'vorhersage': {
        'name': 'Wettervorhersage', 'height': 3,
        'help': 'Vier Tage mit Symbol, Höchst- und Tiefstwert',
        'slots': [('weather', 'Wetter', ['weather'])],
    },
    'schalter': {
        'name': 'Schalter', 'height': 4,
        'help': 'Bis zu acht Schalter, am C64 mit den Tasten 1-8 bedienbar. Jede Taste gilt pro Seite nur einmal',
        'slots': [(f't{i}', f'Taste {i}', TOGGLE_DOMAINS) for i in range(1, 9)],
    },
    'verlauf': {
        'name': 'Verlauf 24 h', 'height': 4,
        'help': 'Balkendiagramm eines Messwerts über die letzten 24 Stunden',
        'slots': [('sensor', 'Messwert', ['sensor', 'input_number', 'counter'])],
    },
    'einkauf': {
        'name': 'Einkaufsliste', 'height': 3,
        'help': 'Bis zu sechs offene Einträge einer To-do-Liste',
        'slots': [('todo', 'Liste', ['todo'])],
    },
    'zeile': {
        'name': 'Textzeile', 'height': 1,
        'help': 'Name und Zustand einer beliebigen Entität in einer Zeile',
        'slots': [('entity', 'Entität', None)],
    },
}


# blocks whose slots can get a short display name (options['name_<slot>'])
NAMEABLE = {'sensoren', 'personen', 'status', 'schalter', 'verlauf', 'zeile'}


def block_defs():
    """JSON-friendly block list for the setup page."""
    return [{'type': t, 'name': b['name'], 'height': b['height'], 'help': b['help'],
             'slots': [{'key': k, 'label': l, 'domains': d} for k, l, d in b['slots']],
             'options': b.get('options', {}), 'names': t in NAMEABLE}
            for t, b in BLOCKS.items()]


def gap_rows(b):
    """Empty rows above a block (options['gap'], 0-3)."""
    g = str((b.get('options') or {}).get('gap', '0'))
    return int(g) if g in ('0', '1', '2', '3') else 0


def has_line(b, i):
    """Dividing line with heading above every block but the first, unless options['line'] == 'aus'."""
    return bool(i) and (b.get('options') or {}).get('line') != 'aus'


def block_rows(b, i):
    d = BLOCKS.get(b.get('type'))
    return d['height'] + gap_rows(b) + (1 if has_line(b, i) else 0) if d else 0


def rows_used(page):
    n, i = 0, 0
    for b in page.get('blocks', []):
        if BLOCKS.get(b.get('type')):
            n += block_rows(b, i)
            i += 1
    return n


class Ctx:
    """Everything a block may need. Fetchers return cached data or None."""

    def __init__(self, states, now, forecast=None, events=None, todo=None, history=None):
        self.states = states
        self.now = now
        self.forecast = forecast or (lambda e: None)
        self.events = events or (lambda cals: None)
        self.todo = todo or (lambda e: None)
        self.history = history or (lambda e: None)
        self.keys = [None] * 8  # entity behind key 1-8 on the page being drawn

    def s(self, eid):
        return self.states.get(eid or '', {})

    def name(self, eid, fallback=''):
        st = self.s(eid)
        return st.get('attributes', {}).get('friendly_name') or fallback or (eid or '')

    def label(self, opts, key, eid):
        """Name shown at the C64: hidden ('hide_<slot>'), own short name, or HA's name."""
        if opts.get(f'hide_{key}'):
            return ''
        return opts.get(f'name_{key}') or self.name(eid)


# ------------------------------------------------------------ block drawers

def b_uhr(sc, y, slots, opts, c):
    now = c.now
    sc.big(y, 2, now.strftime('%H:%M'), WHITE)
    w = c.s(slots.get('weather'))
    icon, icol = WEATHER_ICON.get(w.get('state'), ('cloud', GREY))
    if w:
        sc.icon(y, 17, icon, icol)
    t = fnum(c.s(slots.get('temp')).get('state'))
    if t is None:
        t = fnum(w.get('attributes', {}).get('temperature'))
    sc.text(y, 20, f'{num(t)}°' if t is not None else '', YELLOW)
    sc.text(y + 1, 20, fit(WEATHER_DE.get(w.get('state'), w.get('state', '')), 19), LGREY)
    sc.text(y + 2, 17, DAYS_LONG[now.weekday()], LBLUE)
    sc.text(y + 3, 17, f'{now.day}. {MONTHS[now.month - 1]}', WHITE)


def _sensor_look(st):
    a = st.get('attributes', {})
    dc = a.get('device_class', '')
    unit = a.get('unit_of_measurement', '') or ''
    v = fnum(st.get('state'))
    if dc == 'temperature' or unit in ('°C', '°F'):
        return 'thermo', temp_color(v), (15, 30), '°'
    if dc in ('humidity', 'moisture'):
        return 'drop', CYAN, (0, 100), '%'
    if dc == 'battery':
        return 'bolt', LGREEN if (v or 0) > 20 else LRED, (0, 100), '%'
    if dc in ('power', 'energy', 'current', 'voltage') or unit in ('W', 'kW', 'kWh', 'A', 'V'):
        return 'bolt', YELLOW, None, ' ' + unit
    return 'thermo', LBLUE, None, (' ' + unit) if unit else ''


def b_sensoren(sc, y, slots, opts, c):
    for i, key in enumerate(('s1', 's2', 's3')):
        eid = slots.get(key)
        if not eid:
            continue
        st = c.s(eid)
        icon, col, rng, unit = _sensor_look(st)
        x = 2 + i * 12
        v = fnum(st.get('state'))
        sc.icon(y, x, icon, col)
        sc.text(y, x + 3, fit(c.label(opts, key, eid), 9), LBLUE)
        raw = st.get('state', '--')
        val = f'{num(v) if unit == "°" else vfmt(v)}{unit}' if v is not None else STATE_DE.get(raw, raw)
        sc.text(y + 1, x + 3, fit(val, 9), WHITE)
        if rng and v is not None:
            sc.bar(y + 2, x, 10, (v - rng[0]) / (rng[1] - rng[0]), col)


def b_personen(sc, y, slots, opts, c):
    for i in range(4):
        eid = slots.get(f'p{i + 1}')
        if not eid:
            continue
        st = c.s(eid)
        home = st.get('state') == 'home'
        x = 2 + i * 9
        sc.icon(y, x, 'person', LGREEN if home else DGREY)
        sc.text(y, x + 2, fit(c.label(opts, f'p{i + 1}', eid), 7), WHITE if home else GREY)
        state = st.get('state')
        where = 'da' if home else STATE_DE.get(state, state) if state else 'weg'
        sc.text(y + 1, x + 2, fit(where, 7), LGREEN if home else GREY)


STATE_DE = {'on': 'an', 'off': 'aus', 'open': 'offen', 'closed': 'zu', 'locked': 'verriegelt',
            'unlocked': 'offen', 'jammed': 'blockiert', 'locking': 'schliesst',
            'unlocking': 'oeffnet', 'opening': 'oeffnet', 'closing': 'schliesst',
            'home': 'da', 'not_home': 'weg', 'unavailable': 'offline', 'unknown': '?',
            'playing': 'spielt', 'paused': 'pausiert', 'idle': 'bereit'}


BIN_DC = {'door': ('offen', 'zu'), 'window': ('offen', 'zu'), 'opening': ('offen', 'zu'),
          'garage_door': ('offen', 'zu'), 'motion': ('Bewegung', 'ruhig'), 'occupancy': ('belegt', 'frei'),
          'presence': ('da', 'weg'), 'moisture': ('nass', 'trocken'), 'smoke': ('RAUCH!', 'ok'),
          'lock': ('offen', 'zu'), 'battery': ('schwach', 'ok'), 'problem': ('Problem', 'ok')}


def vfmt(v):
    """Readable number: 0,01 / 1,25 / 23,4 / 412 (German comma)."""
    if v is None:
        return '--'
    if v % 1 == 0 or abs(v) >= 100:
        return str(int(round(v)))
    d = 1 if abs(v) >= 10 else 2
    return num(v, d).rstrip('0').rstrip(',') if d == 2 else num(v, d)


def _state_text(st):
    s = st.get('state', '--')
    dc = st.get('attributes', {}).get('device_class')
    if dc in BIN_DC and s in ('on', 'off'):
        return BIN_DC[dc][0 if s == 'on' else 1]
    unit = st.get('attributes', {}).get('unit_of_measurement')
    v = fnum(s)
    if v is not None and unit is not None:
        return f'{vfmt(v)} {unit}'.replace('°C', '°').replace(' °', '°')
    return STATE_DE.get(s, s)


def b_status(sc, y, slots, opts, c):
    for i, key in enumerate(('a', 'b')):
        eid = slots.get(key)
        if not eid:
            continue
        st = c.s(eid)
        dom = eid.split('.')[0]
        s = st.get('state')
        x = 2 + i * 18
        if dom == 'lock':
            ic, col = ('locked', LGREEN) if s == 'locked' else ('unlocked', YELLOW)
        elif dom == 'binary_sensor':
            ic, col = ('unlocked', YELLOW) if s == 'on' else ('locked', LGREEN)
        elif dom in ('sensor', 'input_number', 'number'):
            ic, col, _, _ = _sensor_look(st)
        elif dom == 'person':
            ic, col = 'person', LGREEN if s == 'home' else DGREY
        elif dom == 'media_player':
            ic, col = 'note', LGREEN if s == 'playing' else GREY
        else:
            ic, col = None, YELLOW if s in ('on', 'open', 'home') else GREY
        if ic:
            sc.icon(y, x, ic, col)
        else:
            for k in range(4):
                sc.put(y + k // 2, x + k % 2, G['q15'], col)
        sc.text(y, x + 3, fit(c.label(opts, key, eid), 14), LBLUE)
        sc.text(y + 1, x + 3, fit(_state_text(st), 14), col if col not in (GREY, DGREY) else LGREY)


def b_medien(sc, y, slots, opts, c):
    st = c.s(slots.get('player'))
    a = st.get('attributes', {})
    playing = st.get('state') == 'playing'
    sc.icon(y, 2, 'note', LGREEN if playing else GREY)
    if playing and a.get('media_title'):
        sc.text(y, 5, fit(a.get('media_title', ''), 33), WHITE)
        sc.text(y + 1, 5, fit(a.get('media_artist', '') or a.get('app_name', ''), 33), LGREY)
    else:
        sc.text(y, 5, fit(c.name(slots.get('player'), 'Musik'), 33), LBLUE)
        sc.text(y + 1, 5, STATE_DE.get(st.get('state'), st.get('state', '--')), GREY)


def _ev_start(e):
    s = e.get('start', {})
    return s.get('dateTime') or s.get('date') or ''


def _ev_when(e, now):
    v = _ev_start(e)
    try:
        if 'T' in v:
            d = datetime.datetime.fromisoformat(v.replace('Z', '+00:00'))
            if now.tzinfo:
                d = d.astimezone(now.tzinfo)
            dd, tm = d.date(), d.strftime('%H:%M')
        else:
            dd, tm = datetime.date.fromisoformat(v), 'ganzt.'
        delta = (dd - now.date()).days
        if delta < 0:  # started on an earlier day and still running
            return 'heute', tm if tm == 'ganzt.' else 'laeuft', 0
        day = 'heute' if delta == 0 else 'morgen' if delta == 1 else f'{DAYS[dd.weekday()]} {dd:%d.%m.}'
        return day, tm, delta
    except ValueError:
        return '?', '', 99


def b_termin(sc, y, slots, opts, c):
    ic = opts.get('icon', 'cal')
    evs = c.events([slots.get('cal')]) if slots.get('cal') else None
    e = evs[0] if evs else None
    col = GREY
    sc.text(y, 5, fit(c.name(slots.get('cal'), 'Termin'), 33), LBLUE)
    if e:
        day, tm, delta = _ev_when(e, c.now)
        col = ORANGE if delta <= 1 else WHITE
        when = day if tm == 'ganzt.' else f'{day} {tm}'
        sc.text(y + 1, 5, when, col)
        sc.text(y + 1, 6 + len(when), fit(e.get('summary', ''), 32 - len(when)), WHITE)
    else:
        sc.text(y + 1, 5, 'nichts geplant' if evs is not None else '--', GREY)
    sc.icon(y, 2, ic, col if e else GREY)


def b_termine(sc, y, slots, opts, c):
    cals = [slots.get(k) for k in ('c1', 'c2', 'c3') if slots.get(k)]
    evs = c.events(cals) if cals else None
    sc.icon(y, 2, 'cal', LRED)
    if not evs:
        sc.text(y, 5, 'keine Termine in den naechsten Tagen' if evs is not None else '--', GREY)
        return
    for i, e in enumerate(evs[:4]):
        day, tm, delta = _ev_when(e, c.now)
        sc.text(y + i, 5, day, ORANGE if delta == 0 else WHITE)
        sc.text(y + i, 15, tm, LBLUE)
        sc.text(y + i, 22, fit(e.get('summary', ''), 16), LGREY)


def b_vorhersage(sc, y, slots, opts, c):
    fc = c.forecast(slots.get('weather')) if slots.get('weather') else None
    if not fc:
        sc.text(y + 1, 2, 'keine Vorhersage' if fc is not None else '--', GREY)
        return
    for i, f in enumerate(fc[:4]):
        x = 2 + i * 9
        try:
            d = datetime.datetime.fromisoformat(f.get('datetime', '').replace('Z', '+00:00'))
            if c.now.tzinfo:
                d = d.astimezone(c.now.tzinfo)
            day = 'Heute' if d.date() == c.now.date() else DAYS[d.weekday()]
        except ValueError:
            day = '--'
        icon, icol = WEATHER_ICON.get(f.get('condition'), ('cloud', GREY))
        sc.icon(y, x, icon, icol)
        sc.text(y, x + 3, day, LBLUE)
        hi, lo = fnum(f.get('temperature')), fnum(f.get('templow'))
        sc.text(y + 1, x + 3, f'{round(hi)}°' if hi is not None else '--', YELLOW)
        if lo is not None:
            sc.text(y + 2, x + 3, f'{round(lo)}°', LBLUE)
        rain = fnum(f.get('precipitation_probability'))
        if rain is not None and rain >= 30:
            sc.text(y + 2, x, f'{round(rain)}%', CYAN)


def toggle_entities(page):
    """Entities behind keys 1-8: per key the first switch block on the page that fills it."""
    ents = [None] * 8
    for b in page.get('blocks', []):
        if b.get('type') == 'schalter':
            for i in range(8):
                ents[i] = ents[i] or b.get('slots', {}).get(f't{i + 1}')
    return ents


def b_schalter(sc, y, slots, opts, c):
    for i in range(8):
        eid = slots.get(f't{i + 1}')
        row, x = y + i % 4, 2 if i < 4 else 21
        if not eid:
            continue
        st = c.s(eid)
        dom = eid.split('.')[0]
        s = st.get('state', 'fehlt')
        on = s in ('on', 'open', 'opening', 'playing')
        dead = s in ('unavailable', 'unknown', 'fehlt')
        if c.keys[i] == eid:  # no digit if an earlier switch block already uses this key
            sc.text(row, x, str(i + 1), LBLUE)
        if dom in ('script', 'scene'):
            sc.text(row, x + 2, '>>', YELLOW)
        else:
            sc.pill(row, x + 2, on)
        sc.text(row, x + 5, fit(c.label(opts, f't{i + 1}', eid), 12),
                GREY if dead else WHITE if on else LGREY)


def b_verlauf(sc, y, slots, opts, c):
    eid = slots.get('sensor')
    vals = c.history(eid) if eid else None
    if vals is None:
        sc.text(y + 1, 2, '--', GREY)
        return
    vals = (list(vals) + [None] * 24)[:24]
    nums = [v for v in vals if v is not None]
    lo = min(nums + [0]) if nums else 0
    hi = max(nums) if nums else 1
    span = (hi - lo) or 1
    for h, v in enumerate(vals):
        col = YELLOW if h == 23 else LBLUE
        if v is None:
            sc.put(y + 2, 2 + h, 46, DGREY)
            continue
        units = max(1, round((v - lo) / span * 24))
        for r in range(3):
            lvl = max(0, min(8, units - (2 - r) * 8))
            if lvl:
                sc.put(y + r, 2 + h, G[f'vbar{lvl}'], col)
    for k, label in ((0, '-24h'), (11, '-12h'), (20, 'jetzt')):
        sc.text(y + 3, 2 + k, label, GREY)
    st = c.s(eid)
    unit = st.get('attributes', {}).get('unit_of_measurement', '') or ''
    sc.text(y, 28, fit(c.label(opts, 'sensor', eid), 10), LBLUE)
    sc.text(y + 1, 28, fit(f'{_state_text(st)}', 10), WHITE)
    if nums:
        mx, mn = max(nums), min(nums)
        sc.text(y + 2, 28, fit(f'max {vfmt(mx)}', 10), GREY)
        sc.text(y + 3, 28, fit(f'min {vfmt(mn)}', 10), GREY)


def b_einkauf(sc, y, slots, opts, c):
    items = c.todo(slots.get('todo')) if slots.get('todo') else None
    sc.icon(y, 2, 'cart', LGREEN)
    if items is None:
        sc.text(y, 5, '--', GREY)
    elif not items:
        sc.text(y, 5, 'alles erledigt', LGREEN)
    else:
        shown = items if len(items) <= 6 else items[:5]  # sixth place: '+n mehr'
        for i, it in enumerate(shown):
            row, x = y + i % 3, 5 if i < 3 else 22
            sc.put(row, x, 46, LGREEN)
            sc.text(row, x + 1, fit(it, 15), WHITE)
        if len(items) > len(shown):
            sc.text(y + 2, 23, f'+{len(items) - len(shown)} mehr', GREY)


def b_zeile(sc, y, slots, opts, c):
    eid = slots.get('entity')
    if not eid:
        return
    st = c.s(eid)
    name = fit(c.label(opts, 'entity', eid), 22)
    sc.text(y, 2, name, LBLUE)
    val = fit(_state_text(st), 36 - len(name))
    sc.text(y, 38 - len(val), val, WHITE)


DRAW = {'uhr': b_uhr, 'sensoren': b_sensoren, 'personen': b_personen, 'status': b_status,
        'medien': b_medien, 'termin': b_termin, 'termine': b_termine,
        'vorhersage': b_vorhersage, 'schalter': b_schalter, 'verlauf': b_verlauf,
        'einkauf': b_einkauf, 'zeile': b_zeile}


def render_page(layout, page_no, ctx, message='', error=None):
    """page_no counts from 1. Returns 3027 bytes for the C64 client."""
    pages = layout.get('pages') or [{'blocks': []}]
    count = len(pages)
    page_no = min(max(page_no, 1), count)
    page = pages[page_no - 1]
    sc = Screen()
    title = clean(layout.get('title') or 'HA64')[:24]
    if count > 1:
        title = f'{title}  {page_no}/{count}'
    if error:
        sc.frame(title, 'r neu   q ende')
        sc.big(2, 3, ctx.now.strftime('%H:%M'), WHITE)
        sc.text(8, 2, 'Home Assistant nicht erreichbar', LRED)
        sc.text(10, 2, fit(error, 36), GREY)
        return sc.bytes() + bytes([count])
    ctx.keys = toggle_entities(page)
    toggles = any(ctx.keys) and layout.get('allow_toggle')
    hint = []
    if toggles:
        hint.append('1-8 schalten')
    if count > 1:
        hint.append('space weiter')
    hint.append('r neu')
    sc.frame(title, fit(message or '  '.join(hint), 34), LGREEN if message else GREY)
    y, i = 1, 0
    for b in page.get('blocks', []):
        d = BLOCKS.get(b.get('type'))
        if not d:
            continue
        if y + block_rows(b, i) > 24:
            break
        y += gap_rows(b)
        if has_line(b, i):
            sc.hline(y, label=b.get('label') or '')
            y += 1
        i += 1
        try:
            DRAW[b['type']](sc, y, b.get('slots', {}), b.get('options', {}), ctx)
        except Exception as e:  # a broken block must not kill the page
            sc.text(y, 2, fit(f'Fehler: {e}', 36), LRED)
        y += d['height']
    if not page.get('blocks'):
        sc.text(10, 3, 'Diese Seite ist noch leer.', WHITE)
        sc.text(12, 3, 'Richte sie in Home Assistant ein:', LGREY)
        sc.text(13, 3, 'Seitenleiste > HA64', LBLUE)
    return sc.bytes() + bytes([count])
