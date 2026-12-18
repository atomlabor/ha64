"""HA64 glyphs, colours and the 40x25 screen model.

Screen codes 0-127: the C64's own lower-case character set (the client copies
it from ROM at start-up). Screen codes 128-255: the drawings in this file.
"""
import datetime

WEATHER_DE = {
    'clear-night': 'klar', 'cloudy': 'bewoelkt', 'exceptional': 'Unwetter',
    'fog': 'Nebel', 'hail': 'Hagel', 'lightning': 'Gewitter',
    'lightning-rainy': 'Gewitter, Regen', 'partlycloudy': 'teils bewoelkt',
    'pouring': 'Starkregen', 'rainy': 'Regen', 'snowy': 'Schnee',
    'snowy-rainy': 'Schneeregen', 'sunny': 'sonnig', 'windy': 'windig',
    'windy-variant': 'windig, bewoelkt',
}
DAYS = ['Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa', 'So']
TRANSLIT = {'ä': 'ae', 'ö': 'oe', 'ü': 'ue', 'Ä': 'Ae', 'Ö': 'Oe', 'Ü': 'Ue',
            'ß': 'ss', '–': '-', '—': '-', '’': "'", '‘': "'",
            '“': '"', '”': '"', '„': '"', '…': '...', 'é': 'e', 'è': 'e',
            'á': 'a', 'à': 'a', 'ó': 'o', 'ñ': 'n', 'ç': 'c'}



# ---------------------------------------------------------------- glyphs
# Own character designs for screen codes 128-255. Codes 0-127 stay the
# C64's built-in lower-case set (copied from ROM by the client).

def _art(rows, w, h):
    rows = [r.ljust(w, '.')[:w] for r in rows] + ['.' * w] * (h - len(rows))
    return rows[:h]


def _glyph(rows):
    return bytes(int(''.join('1' if c == '#' else '0' for c in r), 2) for r in rows)


def _split16(art):
    """16x16 art -> 4 glyphs TL, TR, BL, BR."""
    a = _art(art, 16, 16)
    return [_glyph([r[0:8] for r in a[0:8]]), _glyph([r[8:16] for r in a[0:8]]),
            _glyph([r[0:8] for r in a[8:16]]), _glyph([r[8:16] for r in a[8:16]])]


ICONS = {
    'sun': """
................
.......##.......
..#....##....#..
...#........#...
......####......
.....######.....
....########....
.##.########.##.
.##.########.##.
....########....
.....######.....
......####......
...#........#...
..#....##....#..
.......##.......
""",
    'cloud': """
................
................
................
......####......
....########....
...##########...
...###########..
.##############.
################
################
################
.##############.
""",
    'rain': """
......####......
....########....
...##########...
.##############.
################
################
.##############.
................
...#....#....#..
..#....#....#...
................
.....#....#.....
....#....#......
................
..#....#....#...
.#....#....#....
""",
    'snow': """
......####......
....########....
...##########...
.##############.
################
################
.##############.
................
..#.#...#.#.....
...#.....#...#..
..#.#...#.#.#.#.
.............#..
....#.#...#.#...
.....#.....#....
....#.#...#.#...
""",
    'thunder': """
......####......
....########....
...##########...
.##############.
################
################
.######..######.
.......##.......
......##........
.....######.....
.......##.......
......##........
.....##.........
....#...........
""",
    'fog': """
................
................
.############...
................
....###########.
................
.##############.
................
..###########...
................
.##############.
................
....#########...
""",
    'moon': """
................
......####......
....###.........
...###..........
..####..........
..###...........
.####...........
.####...........
.####...........
.#####..........
..#####.......#.
..########..##..
...#########....
.....######.....
""",
    'partly': """
....#...........
.#..#..#........
..#####.........
.#######........
########.####...
.#############..
..#############.
.##############.
################
################
################
.##############.
""",
    'person': """
................
......####......
.....######.....
.....######.....
.....######.....
......####......
................
....########....
...##########...
..############..
..############..
..############..
..############..
""",
    'locked': """
................
.....######.....
....##....##....
....#......#....
....#......#....
....#......#....
..############..
..############..
..#####..#####..
..#####..#####..
..######.#####..
..############..
..############..
""",
    'unlocked': """
.....######.....
....##....##....
....#......#....
....#...........
....#...........
....#...........
..############..
..############..
..#####..#####..
..#####..#####..
..######.#####..
..############..
..############..
""",
    'drop': """
.......#........
.......##.......
......####......
......####......
.....######.....
....########....
....########....
...##########...
...##########...
...##.#######...
...##.#######...
....##.#####....
.....######.....
""",
    'note': """
.......#######..
.......########.
.......##....##.
.......##.....#.
.......##.......
.......##.......
.......##.......
.......##.......
...######.......
..#######.......
..#######.......
...#####........
""",
    'trash': """
......####......
..############..
..############..
................
...##########...
...#.#.##.#.#...
...#.#.##.#.#...
...#.#.##.#.#...
...#.#.##.#.#...
...#.#.##.#.#...
...##########...
....########....
""",
    'thermo': """
.......##.......
......#..#......
......#..#......
......#..#......
......#..#......
......####......
......####......
......####......
.....######.....
....########....
....########....
....########....
.....######.....
......####......
""",
    'bus': """
..############..
.##############.
.#.....##.....#.
.#.....##.....#.
.#.....##.....#.
.##############.
.##############.
.##.########.##.
.##############.
.##############.
..##........##..
..##........##..
""",
    'cal': """
...#......#.....
..############..
..############..
..#..........#..
..#.##.##.##.#..
..#..........#..
..#.##.##.##.#..
..#..........#..
..#.##.##....#..
..############..
""",
    'cart': """
#...............
##..............
.#############..
.##.........#...
..##.......##...
..#########.....
..#.............
..###########...
................
...##.....##....
...##.....##....
""",
    'bolt': """
.........###....
........###.....
.......###......
......###.......
.....########...
.....#######....
.........###....
........###.....
.......###......
......##........
.....##.........
....#...........
""",
    'heat': """
.......#........
......##........
.....###...#....
.....####..##...
....#####.###...
...##########...
...###########..
..#####..#####..
..####....####..
..####....####..
...###....###...
....###..###....
......####......
""",
}

FRAME = {
    'tl': ['', '', '', '.....###', '....####', '...##...', '...##...', '...##...'],
    'tr': ['', '', '', '###.....', '####....', '...##...', '...##...', '...##...'],
    'bl': ['...##...', '...##...', '...##...', '....####', '.....###'],
    'br': ['...##...', '...##...', '...##...', '####....', '###.....'],
    'h': ['', '', '', '########', '########'],
    'v': ['...##...'] * 8,
    'lt': ['...##...', '...##...', '...##...', '...#####', '...#####', '...##...', '...##...', '...##...'],
    'rt': ['...##...', '...##...', '...##...', '#####...', '#####...', '...##...', '...##...', '...##...'],
}
DEGREE = ['.##.....', '#..#....', '#..#....', '.##.....']


def _pill(on):
    rows_l, rows_r = [], []
    for y in range(8):
        row = ''
        for x in range(16):
            cx = min(max(x + 0.5, 4.0), 12.0)
            d = ((x + 0.5 - cx) ** 2 + (y + 0.5 - 4.0) ** 2) ** 0.5
            inside = d <= 3.0
            kx = 12.0 if on else 4.0
            k = ((x + 0.5 - kx) ** 2 + (y + 0.5 - 4.0) ** 2) ** 0.5
            if on:
                px = inside and not (0.9 < k <= 2.0)
            else:
                px = (inside and d > 2.0) or k <= 1.6
            row += '#' if px else '.'
        rows_l.append(row[:8])
        rows_r.append(row[8:])
    return [_glyph(rows_l), _glyph(rows_r)]


class Glyphs:
    def __init__(self):
        self.data = []
        self.idx = {}
        # quarter blocks: bit0 TL, bit1 TR, bit2 BL, bit3 BR
        for q in range(16):
            rows = []
            for y in range(8):
                top = y < 4
                l = q & (1 if top else 4)
                r = q & (2 if top else 8)
                rows.append(('####' if l else '....') + ('####' if r else '....'))
            self.add(f'q{q}', _glyph(rows))
        for n in range(9):   # bar fill levels 0..8 px
            rows = [''] + ['#' * n + '.' * (8 - n)] * 5 + ['#' * n + '#' * (8 - n), '']
            rows[6] = '#' * 8 if n else '#' * 8
            self.add(f'bar{n}', _glyph(_art(rows, 8, 8)))
        for n in range(1, 9):  # vertical bars, n rows filled from the bottom
            self.add(f'vbar{n}', _glyph(['........'] * (8 - n) + ['.######.'] * n))
        for k, v in FRAME.items():
            self.add(k, _glyph(_art(v, 8, 8)))
        self.add('deg', _glyph(_art(DEGREE, 8, 8)))
        for state in (True, False):
            l, r = _pill(state)
            self.add(f'pill{"on" if state else "off"}0', l)
            self.add(f'pill{"on" if state else "off"}1', r)
        for name, art in ICONS.items():
            rows = art.strip('\n').split('\n')
            for i, g in enumerate(_split16(rows)):
                self.add(f'{name}{i}', g)
        assert len(self.data) <= 128, len(self.data)

    def add(self, name, g):
        self.idx[name] = 128 + len(self.data)
        self.data.append(g)

    def __getitem__(self, name):
        return self.idx[name]

    def bytes(self):
        b = b''.join(self.data)
        return b + bytes(1024 - len(b))


G = Glyphs()

# 5x7 digits for the big clock (each pixel = one quarter block)
DIGITS = {
    '0': ['.###.', '#...#', '#...#', '#...#', '#...#', '#...#', '.###.'],
    '1': ['..#..', '.##..', '..#..', '..#..', '..#..', '..#..', '.###.'],
    '2': ['.###.', '#...#', '....#', '...#.', '..#..', '.#...', '#####'],
    '3': ['####.', '....#', '....#', '.###.', '....#', '....#', '####.'],
    '4': ['...#.', '..##.', '.#.#.', '#..#.', '#####', '...#.', '...#.'],
    '5': ['#####', '#....', '####.', '....#', '....#', '#...#', '.###.'],
    '6': ['.###.', '#....', '#....', '####.', '#...#', '#...#', '.###.'],
    '7': ['#####', '....#', '...#.', '..#..', '.#...', '.#...', '.#...'],
    '8': ['.###.', '#...#', '#...#', '.###.', '#...#', '#...#', '.###.'],
    '9': ['.###.', '#...#', '#...#', '.####', '....#', '....#', '.###.'],
    ':': ['.', '.', '#', '.', '#', '.', '.'],
}

# C64 colours
BLACK, WHITE, RED, CYAN, PURPLE, GREEN, BLUE, YELLOW = range(8)
ORANGE, BROWN, LRED, DGREY, GREY, LGREEN, LBLUE, LGREY = range(8, 16)
BG, BORDER, FRAME_C = BLUE, LBLUE, LBLUE

WEATHER_ICON = {
    'clear-night': ('moon', LGREY), 'cloudy': ('cloud', LGREY), 'exceptional': ('thunder', LRED),
    'fog': ('fog', GREY), 'hail': ('snow', WHITE), 'lightning': ('thunder', YELLOW),
    'lightning-rainy': ('thunder', YELLOW), 'partlycloudy': ('partly', YELLOW),
    'pouring': ('rain', CYAN), 'rainy': ('rain', CYAN), 'snowy': ('snow', WHITE),
    'snowy-rainy': ('snow', CYAN), 'sunny': ('sun', YELLOW), 'windy': ('fog', LGREY),
    'windy-variant': ('cloud', GREY),
}
MONTHS = ['Januar', 'Februar', 'Maerz', 'April', 'Mai', 'Juni', 'Juli', 'August',
          'September', 'Oktober', 'November', 'Dezember']
DAYS_LONG = ['Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag', 'Samstag', 'Sonntag']


# ---------------------------------------------------------------- screen
class Screen:
    W, H = 40, 25

    def __init__(self):
        self.ch = [32] * 1000
        self.co = [WHITE] * 1000

    @staticmethod
    def code(c):
        o = ord(c)
        if c == '°':
            return G['deg']
        if 'a' <= c <= 'z':
            return o - 96
        if 'A' <= c <= 'Z':
            return o
        if c == '@':
            return 0
        if c in '[]':
            return 27 if c == '[' else 29
        if 32 <= o <= 63:
            return o
        return {'_': 45, '{': 40, '}': 41, '`': 39, '~': 45, '|': 33, '\\': 47}.get(c, 63)

    def put(self, row, col, code, color):
        if 0 <= row < self.H and 0 <= col < self.W:
            self.ch[row * 40 + col] = code
            self.co[row * 40 + col] = color

    def text(self, row, col, s, color=WHITE):
        for i, c in enumerate(clean(s)):
            self.put(row, col + i, self.code(c), color)

    def icon(self, row, col, name, color):
        for i in range(4):
            self.put(row + i // 2, col + i % 2, G[f'{name}{i}'], color)

    def hline(self, row, left='lt', right='rt', label='', color=FRAME_C, label_color=WHITE):
        self.put(row, 0, G[left], color)
        for x in range(1, 39):
            self.put(row, x, G['h'], color)
        self.put(row, 39, G[right], color)
        if label:
            lab = ' ' + clean(label) + ' '
            self.text(row, 2, lab, label_color)

    def frame(self, title, footer, footer_color=GREY):
        self.hline(0, 'tl', 'tr', title)
        self.hline(24, 'bl', 'br')
        f = ' ' + clean(footer) + ' '
        self.text(24, (40 - len(f)) // 2, f, footer_color)
        for y in range(1, 24):
            self.put(y, 0, G['v'], FRAME_C)
            self.put(y, 39, G['v'], FRAME_C)

    def big(self, row, col, s, color):
        """Big text from DIGITS, drawn with quarter blocks (2x2 px per char)."""
        x0 = 0
        px = set()
        for c in s:
            d = DIGITS.get(c)
            if not d:
                continue
            for y, line in enumerate(d):
                for x, p in enumerate(line):
                    if p == '#':
                        px.add((x0 + x, y))
            x0 += len(d[0]) + 1
        for cy in range(4):
            for cx in range((x0 + 1) // 2):
                q = 0
                if (cx * 2, cy * 2) in px: q |= 1
                if (cx * 2 + 1, cy * 2) in px: q |= 2
                if (cx * 2, cy * 2 + 1) in px: q |= 4
                if (cx * 2 + 1, cy * 2 + 1) in px: q |= 8
                if q:
                    self.put(row + cy, col + cx, G[f'q{q}'], color)

    def bar(self, row, col, width, frac, color):
        frac = max(0.0, min(1.0, frac))
        px = round(frac * width * 8)
        for i in range(width):
            n = max(0, min(8, px - i * 8))
            self.put(row, col + i, G[f'bar{n}'], color if n else DGREY)

    def pill(self, row, col, on):
        k = 'pillon' if on else 'pilloff'
        c = YELLOW if on else GREY
        self.put(row, col, G[k + '0'], c)
        self.put(row, col + 1, G[k + '1'], c)

    def bytes(self):
        return bytes(self.ch) + bytes(self.co) + G.bytes() + bytes([BORDER, BG])


def clean(s):
    s = ''.join(TRANSLIT.get(c, c) for c in str(s))
    return ''.join(c if (32 <= ord(c) < 127 or c == '°') else '?' for c in s)


def num(state, decimals=1):
    try:
        return f'{float(state):.{decimals}f}'.replace('.', ',')
    except (TypeError, ValueError):
        return '--'


def fnum(state):
    try:
        return float(state)
    except (TypeError, ValueError):
        return None


def fit(s, n):
    s = clean(s)
    return s if len(s) <= n else s[:n - 1] + '.'


def temp_color(t):
    if t is None:
        return GREY
    if t < 18:
        return LBLUE
    if t < 21:
        return CYAN
    if t <= 24:
        return LGREEN
    if t <= 26:
        return YELLOW
    return LRED


