"""HA64 page renderer: a page is a list of blocks stacked inside the frame.

Each block type has a minimum height in screen rows and a set of slots that the
setup page fills with entities. Between two blocks sits a divider line that
carries the block's label. Rows 1-23 are available (row 0 and 24 are frame).
Rows a page leaves free are spread over it by arrange(): air between the
sections first, then more room inside the blocks.
"""
import datetime
import re

import i18n
from glyphs import (G, Screen, clean, fnum, fit, temp_color, WEATHER_ICON,
                    BLACK, WHITE, RED, CYAN, PURPLE, GREEN, BLUE, YELLOW, ORANGE,
                    BROWN, LRED, DGREY, GREY, LGREEN, LBLUE, LGREY)

CONTENT_ROWS = 23
LIST_EXTRA = 4    # most rows the shopping list grows by
CHART_EXTRA = 12  # most rows the 24 h chart grows by
TOGGLE_DOMAINS = ['light', 'switch', 'input_boolean', 'cover', 'fan', 'script', 'scene', 'automation']

# type -> definition. 'slots': (key, allowed domains or None for any). Texts: lang/*.json
_NUMBERS = ['sensor', 'input_number', 'number']
BLOCKS = {
    'uhr': {'height': 4, 'slots': [('weather', ['weather']), ('temp', ['sensor'])]},
    'sensoren': {'height': 3, 'slots': [(f's{i}', _NUMBERS) for i in range(1, 4)]},
    'personen': {'height': 2, 'slots': [(f'p{i}', ['person', 'device_tracker']) for i in range(1, 5)]},
    'status': {'height': 2, 'slots': [('a', None), ('b', None)]},
    'medien': {'height': 2, 'slots': [('player', ['media_player'])]},
    'termin': {'height': 2, 'slots': [('cal', ['calendar'])], 'options': {'icon': ['cal', 'trash']}},
    'termine': {'height': 4, 'slots': [(f'c{i}', ['calendar']) for i in range(1, 4)]},
    'vorhersage': {'height': 3, 'slots': [('weather', ['weather'])]},
    'schalter': {'height': 4, 'slots': [(f't{i}', TOGGLE_DOMAINS) for i in range(1, 9)]},
    'verlauf': {'height': 4, 'slots': [('sensor', ['sensor', 'input_number', 'counter'])]},
    'einkauf': {'height': 3, 'slots': [('todo', ['todo'])]},
    'zeile': {'height': 1, 'slots': [('entity', None)]},
}


# blocks whose slots can get a short display name (options['name_<slot>'])
NAMEABLE = {'sensoren', 'personen', 'status', 'schalter', 'verlauf', 'zeile'}


def block_defs(lang=None):
    """JSON-friendly block list for the setup page."""
    texts = (lang or i18n.get('de'))['blocks']
    return [{'type': t, 'name': texts[t]['name'], 'height': b['height'], 'help': texts[t]['help'],
             'slots': [{'key': k, 'label': texts[t]['slots'][k], 'domains': d} for k, d in b['slots']],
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


def arrange(blocks, c):
    """Spread the rows a page leaves free over its blocks.

    Returns (top, plan): empty rows under the title, and per block the empty
    rows before its line, whether it gets a line, the empty rows between line
    and content, and the extra rows of the block itself (None: compact).
    """
    free = CONTENT_ROWS - sum(block_rows(b, i) for i, b in enumerate(blocks))
    plan = [{'before': 0, 'line': has_line(b, i), 'after': 0, 'extra': None}
            for i, b in enumerate(blocks)]
    top = 0

    def lined():
        return [p for p in plan if p['line']]

    def air(key, parts, complete=False):
        nonlocal free
        if complete and len(parts) > free:
            return
        for p in parts[:max(free, 0)]:
            p[key] += 1
            free -= 1

    # 1. one empty row above every line: the sections stand apart
    air('before', lined())
    # 2. the first block gets a heading too (the clock needs none)
    if blocks and free >= 2:
        b = blocks[0]
        if b['type'] != 'uhr' and b.get('label') and b.get('slots') \
                and (b.get('options') or {}).get('line') != 'aus':
            plan[0]['line'] = True
            top, free = 1, free - 2
    # 3. show more of a shopping list that would be cut off
    for b, p in zip(blocks, plan):
        if b['type'] == 'einkauf' and b.get('slots', {}).get('todo'):
            items = c.todo(b['slots']['todo']) or []
            more = max(0, min((len(items) + 1) // 2 - 3, LIST_EXTRA, free))
            p['extra'] = more
            free -= more
    # 4. one empty row under the headings (all of them or none)
    air('after', lined(), complete=True)
    # 5. looser rows inside the blocks
    for b, p in zip(blocks, plan):
        need = None
        slots = b.get('slots', {})
        if b['type'] == 'schalter':
            last = max((i % 4 for i in range(8) if slots.get(f't{i + 1}')), default=0)
            need = max(0, 2 * last + 1 - BLOCKS['schalter']['height'])
        elif b['type'] == 'termine':
            cals = [slots[k] for k in ('c1', 'c2', 'c3') if slots.get(k)]
            evs = ((c.events(cals) if cals else None) or [])[:4]
            if evs:  # the last title may take a second line
                rows = 2 * len(evs) - 2 + max(1, len(_event_lines(evs[-1], True)))
                need = max(0, rows - BLOCKS['termine']['height'])
            else:
                need = 0
        elif b['type'] == 'sensoren':
            need = 1
        if need is not None and need <= free:
            p['extra'] = need
            free -= need
    # 6. the chart takes what is left
    for b, p in zip(blocks, plan):
        if b['type'] == 'verlauf':
            p['extra'] = max(0, min(CHART_EXTRA, free))
            free -= p['extra']
    # 7. air under the title, then a second row between the sections
    if free > 0 and not top:
        top, free = 1, free - 1
    air('before', [p for p in lined() if p['before']], complete=True)
    return top, plan


class Ctx:
    """Everything a block may need. Fetchers return cached data or None."""

    def __init__(self, states, now, forecast=None, events=None, todo=None, history=None, lang=None):
        self.states = states
        self.now = now
        self.lang = lang or i18n.get('de')
        self.t = self.lang.t
        self.forecast = forecast or (lambda e: None)
        self.events = events or (lambda cals: None)
        self.todo = todo or (lambda e: None)
        self.history = history or (lambda e: None)
        self.keys = [None] * 8  # entity behind key 1-8 on the page being drawn

    def s(self, eid):
        return self.states.get(eid or '', {})

    def state_word(self, state):
        """'on' -> 'an' / 'on'; anything unknown stays as Home Assistant says it."""
        return self.lang['states'].get(state, state)

    def vfmt(self, v):
        """Readable number: 0,01 / 1,25 / 23,4 / 412, with the language's decimal sign."""
        if v is None:
            return '--'
        if v % 1 == 0 or abs(v) >= 100:
            return str(int(round(v)))
        d = 1 if abs(v) >= 10 else 2
        out = self.lang.number(v, d)
        return out.rstrip('0').rstrip(self.lang['decimal']) if d == 2 else out

    def name(self, eid, fallback=''):
        st = self.s(eid)
        return st.get('attributes', {}).get('friendly_name') or fallback or (eid or '')

    def label(self, opts, key, eid):
        """Name shown at the C64: hidden ('hide_<slot>'), own short name, or HA's name."""
        if opts.get(f'hide_{key}'):
            return ''
        return opts.get(f'name_{key}') or self.name(eid)


# ------------------------------------------------------------ block drawers

def b_uhr(sc, y, slots, opts, c, extra=None):
    now = c.now
    sc.big(y, 2, now.strftime('%H:%M'), WHITE)
    w = c.s(slots.get('weather'))
    icon, icol = WEATHER_ICON.get(w.get('state'), ('cloud', GREY))
    if w:
        sc.icon(y, 17, icon, icol)
    t = fnum(c.s(slots.get('temp')).get('state'))
    if t is None:
        t = fnum(w.get('attributes', {}).get('temperature'))
    sc.text(y, 20, f'{c.lang.number(t)}°' if t is not None else '', YELLOW)
    sc.text(y + 1, 20, fit(c.lang['weather'].get(w.get('state'), w.get('state', '')), 19), LGREY)
    sc.text(y + 2, 17, c.lang['days_long'][now.weekday()], LBLUE)
    sc.text(y + 3, 17, c.lang.date(now, 'date_long'), WHITE)


def _sensor_look(st):
    a = st.get('attributes', {})
    dc = a.get('device_class', '')
    unit = a.get('unit_of_measurement', '') or ''
    v = fnum(st.get('state'))
    if dc == 'temperature' or unit in ('°C', '°F'):
        if unit == '°F':  # colours and bar are scaled in Celsius
            return 'thermo', temp_color(None if v is None else (v - 32) / 1.8), (59, 86), '°'
        return 'thermo', temp_color(v), (15, 30), '°'
    if dc in ('humidity', 'moisture'):
        return 'drop', CYAN, (0, 100), '%'
    if dc == 'battery':
        return 'bolt', LGREEN if (v or 0) > 20 else LRED, (0, 100), '%'
    if dc in ('power', 'energy', 'current', 'voltage') or unit in ('W', 'kW', 'kWh', 'A', 'V'):
        return 'bolt', YELLOW, None, ' ' + unit
    return 'thermo', LBLUE, None, (' ' + unit) if unit else ''


def b_sensoren(sc, y, slots, opts, c, extra=None):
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
        val = f'{c.lang.number(v) if unit == "°" else c.vfmt(v)}{unit}' if v is not None else c.state_word(raw)
        sc.text(y + 1, x + 3, fit(val, 9), WHITE)
        if rng and v is not None:
            sc.bar(y + 2 + (extra or 0), x, 10, (v - rng[0]) / (rng[1] - rng[0]), col)


def b_personen(sc, y, slots, opts, c, extra=None):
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
        where = c.t('c64.home') if home else c.state_word(state) if state else c.t('c64.away')
        sc.text(y + 1, x + 2, fit(where, 7), LGREEN if home else GREY)


def _state_text(st, c):
    s = st.get('state', '--')
    dc = st.get('attributes', {}).get('device_class')
    words = c.lang['binary']
    if dc in words and s in ('on', 'off'):
        return words[dc][0 if s == 'on' else 1]
    unit = st.get('attributes', {}).get('unit_of_measurement')
    v = fnum(s)
    if v is not None and unit is not None:
        return f'{c.vfmt(v)} {unit}'.replace('°C', '°').replace(' °', '°')
    return c.state_word(s)


def b_status(sc, y, slots, opts, c, extra=None):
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
        sc.text(y + 1, x + 3, fit(_state_text(st, c), 14), col if col not in (GREY, DGREY) else LGREY)


def b_medien(sc, y, slots, opts, c, extra=None):
    st = c.s(slots.get('player'))
    a = st.get('attributes', {})
    playing = st.get('state') == 'playing'
    sc.icon(y, 2, 'note', LGREEN if playing else GREY)
    if playing and a.get('media_title'):
        sc.text(y, 5, fit(a.get('media_title', ''), 33), WHITE)
        sc.text(y + 1, 5, fit(a.get('media_artist', '') or a.get('app_name', ''), 33), LGREY)
    else:
        sc.text(y, 5, fit(c.name(slots.get('player'), c.t('c64.music')), 33), LBLUE)
        sc.text(y + 1, 5, c.state_word(st.get('state', '--')), GREY)


def _ev_start(e):
    s = e.get('start', {})
    return s.get('dateTime') or s.get('date') or ''


def _ev_when(e, c):
    """(day, time or 'all day', days from today)."""
    now = c.now
    v = _ev_start(e)
    try:
        if 'T' in v:
            d = datetime.datetime.fromisoformat(v.replace('Z', '+00:00'))
            if now.tzinfo:
                d = d.astimezone(now.tzinfo)
            dd, tm = d.date(), d.strftime('%H:%M')
        else:
            dd, tm = datetime.date.fromisoformat(v), c.t('c64.allday')
        delta = (dd - now.date()).days
        if delta < 0:  # started on an earlier day and still running
            return c.t('c64.today'), tm if tm == c.t('c64.allday') else c.t('c64.running'), 0
        day = (c.t('c64.today') if delta == 0 else c.t('c64.tomorrow') if delta == 1
               else c.lang.date(dd, 'date_short'))
        return day, tm, delta
    except ValueError:
        return '?', '', 99


def _wrap(s, width, lines):
    """Word wrap into at most `lines` lines; the last one is cut with a dot."""
    out = []
    for word in clean(s).split():
        if out and (len(out[-1]) + 1 + len(word) <= width or len(out) == lines):
            out[-1] += ' ' + word
        else:
            out.append(word)
    return [fit(line, width) for line in out]


def _short(title, width):
    """Calendar title: bracketed additions go first when it does not fit."""
    title = clean(title)
    if len(title) <= width:
        return title
    return re.sub(r'\s*\([^)]*\)', '', title).strip() or title


def _event_lines(e, spaced):
    """Title of one row of the appointment list; spaced rows leave room for a second line."""
    title = _short(e.get('summary', ''), 16)
    return _wrap(title, 16, 2) if spaced else [fit(title, 16)]


def b_termin(sc, y, slots, opts, c, extra=None):
    ic = opts.get('icon', 'cal')
    evs = c.events([slots.get('cal')]) if slots.get('cal') else None
    e = evs[0] if evs else None
    col = GREY
    sc.text(y, 5, fit(c.name(slots.get('cal'), c.t('c64.appointment')), 33), LBLUE)
    if e:
        day, tm, delta = _ev_when(e, c)
        col = ORANGE if delta <= 1 else WHITE
        when = day if tm == c.t('c64.allday') else f'{day} {tm}'
        sc.text(y + 1, 5, when, col)
        sc.text(y + 1, 6 + len(when), fit(_short(e.get('summary', ''), 32 - len(when)), 32 - len(when)), WHITE)
    else:
        sc.text(y + 1, 5, c.t('c64.nothing_planned') if evs is not None else '--', GREY)
    sc.icon(y, 2, ic, col if e else GREY)


def b_termine(sc, y, slots, opts, c, extra=None):
    cals = [slots.get(k) for k in ('c1', 'c2', 'c3') if slots.get(k)]
    evs = c.events(cals) if cals else None
    sc.icon(y, 2, 'cal', LRED)
    if not evs:
        sc.text(y, 5, c.t('c64.no_events') if evs is not None else '--', GREY)
        return
    step = 1 if extra is None else 2
    for i, e in enumerate(evs[:4]):
        day, tm, delta = _ev_when(e, c)
        row = y + i * step
        sc.text(row, 5, day, ORANGE if delta == 0 else WHITE)
        sc.text(row, 15, tm, LBLUE)
        for j, line in enumerate(_event_lines(e, extra is not None)):
            sc.text(row + j, 22, line, LGREY)


def b_vorhersage(sc, y, slots, opts, c, extra=None):
    fc = c.forecast(slots.get('weather')) if slots.get('weather') else None
    if not fc:
        sc.text(y + 1, 2, c.t('c64.no_forecast') if fc is not None else '--', GREY)
        return
    for i, f in enumerate(fc[:4]):
        x = (2, 12, 21, 30)[i]  # the first is one wider: 'Heute' / 'Today'
        try:
            d = datetime.datetime.fromisoformat(f.get('datetime', '').replace('Z', '+00:00'))
            if c.now.tzinfo:
                d = d.astimezone(c.now.tzinfo)
            day = c.t('c64.today_column') if d.date() == c.now.date() else c.lang['days'][d.weekday()]
        except ValueError:
            day = '--'
        icon, icol = WEATHER_ICON.get(f.get('condition'), ('cloud', GREY))
        sc.icon(y, x, icon, icol)
        sc.text(y, x + 4, day, LBLUE)
        hi, lo = fnum(f.get('temperature')), fnum(f.get('templow'))
        sc.text(y + 1, x + 4, f'{round(hi)}°' if hi is not None else '--', YELLOW)
        if lo is not None:
            sc.text(y + 2, x + 4, f'{round(lo)}°', LBLUE)
        rain = fnum(f.get('precipitation_probability'))
        if rain is not None and rain >= 30:
            sc.text(y + 2, x, f'{min(round(rain), 99)}%', CYAN)


def toggle_entities(page):
    """Entities behind keys 1-8: per key the first switch block on the page that fills it."""
    ents = [None] * 8
    for b in page.get('blocks', []):
        if b.get('type') == 'schalter':
            for i in range(8):
                ents[i] = ents[i] or b.get('slots', {}).get(f't{i + 1}')
    return ents


def b_schalter(sc, y, slots, opts, c, extra=None):
    for i in range(8):
        eid = slots.get(f't{i + 1}')
        row, x = y + i % 4 * (1 if extra is None else 2), 2 if i < 4 else 21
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


def b_verlauf(sc, y, slots, opts, c, extra=None):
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
    rows = 3 + (extra or 0)  # height of the bars; the axis sits below
    for h, v in enumerate(vals):
        col = YELLOW if h == 23 else LBLUE
        if v is None:
            sc.put(y + rows - 1, 2 + h, 46, DGREY)
            continue
        units = max(1, round((v - lo) / span * rows * 8))
        for r in range(rows):
            lvl = max(0, min(8, units - (rows - 1 - r) * 8))
            if lvl:
                sc.put(y + r, 2 + h, G[f'vbar{lvl}'], col)
    for k, label in ((0, '-24h'), (11, '-12h'), (20, c.t('c64.now'))):
        sc.text(y + rows, 2 + k, label, GREY)
    st = c.s(eid)
    label = c.label(opts, 'sensor', eid)
    tall = rows >= 8  # room beside the bars: whole name, air between the values
    name = _wrap(label, 10, 3) if tall else [fit(label, 10)]
    for i, line in enumerate(name):
        sc.text(y + i, 28, line, LBLUE)
    at = y + len(name) + (1 if tall else 0)
    sc.text(at, 28, fit(_state_text(st, c), 10), WHITE)
    if nums:
        at += 2 if tall else 1
        sc.text(at, 28, fit(f'max {c.vfmt(max(nums))}', 10), GREY)
        sc.text(at + 1, 28, fit(f'min {c.vfmt(min(nums))}', 10), GREY)


def b_einkauf(sc, y, slots, opts, c, extra=None):
    items = c.todo(slots.get('todo')) if slots.get('todo') else None
    sc.icon(y, 2, 'cart', LGREEN)
    if items is None:
        sc.text(y, 5, '--', GREY)
    elif not items:
        sc.text(y, 5, c.t('c64.all_done'), LGREEN)
    else:
        rows = 3 + (extra or 0)
        room = rows * 2
        shown = items if len(items) <= room else items[:room - 1]  # last place: '+n more'
        for i, it in enumerate(shown):
            row, x = y + i % rows, 5 if i < rows else 22
            sc.put(row, x, 46, LGREEN)
            sc.text(row, x + 1, fit(it, 15), WHITE)
        if len(items) > len(shown):
            sc.text(y + rows - 1, 23, c.t('c64.more', n=len(items) - len(shown)), GREY)


def b_zeile(sc, y, slots, opts, c, extra=None):
    eid = slots.get('entity')
    if not eid:
        return
    st = c.s(eid)
    name = fit(c.label(opts, 'entity', eid), 22)
    sc.text(y, 2, name, LBLUE)
    val = fit(_state_text(st, c), 36 - len(name))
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
        sc.frame(title, ctx.t('c64.keys_error'))
        sc.big(2, 3, ctx.now.strftime('%H:%M'), WHITE)
        sc.text(8, 2, ctx.t('c64.ha_unreachable'), LRED)
        sc.text(10, 2, fit(error, 36), GREY)
        return sc.bytes() + bytes([count])
    ctx.keys = toggle_entities(page)
    toggles = any(ctx.keys) and layout.get('allow_toggle')
    hint = []
    if toggles:
        hint.append(ctx.t('c64.key_toggle'))
    if count > 1:
        hint.append(ctx.t('c64.key_next'))
    hint.append(ctx.t('c64.key_reload'))
    sc.frame(title, fit(message or '  '.join(hint), 34), LGREEN if message else GREY)
    blocks, used = [], 0
    for b in page.get('blocks', []):
        if b.get('type') not in BLOCKS:
            continue
        used += block_rows(b, len(blocks))
        if used > CONTENT_ROWS:
            break
        blocks.append(b)
    try:
        top, plan = arrange(blocks, ctx)
    except Exception:  # odd data: fall back to the compact layout
        top, plan = 0, [{'before': 0, 'line': has_line(b, i), 'after': 0, 'extra': None}
                        for i, b in enumerate(blocks)]
    y = 1 + top
    for b, p in zip(blocks, plan):
        y += gap_rows(b) + p['before']
        if p['line']:
            sc.hline(y, label=b.get('label') or '')
            y += 1 + p['after']
        try:
            DRAW[b['type']](sc, y, b.get('slots', {}), b.get('options', {}), ctx, p['extra'])
        except Exception as e:  # a broken block must not kill the page
            sc.text(y, 2, fit(ctx.t('c64.broken', error=e), 36), LRED)
        y += BLOCKS[b['type']]['height'] + (p['extra'] or 0)
    if not page.get('blocks'):
        sc.text(10, 3, ctx.t('c64.empty_1'), WHITE)
        sc.text(12, 3, ctx.t('c64.empty_2'), LGREY)
        sc.text(13, 3, ctx.t('c64.empty_3'), LBLUE)
    return sc.bytes() + bytes([count])
