#!/usr/bin/env python3
"""Draws the "vibe coded" seal: docs/seal-en.svg and docs/seal-de.svg.

All lettering is turned into paths, so the seal looks the same everywhere.
Needs fontTools and brotli (pip) and the Cinzel font (SIL Open Font License):

    npm pack @fontsource/cinzel && tar -xzf fontsource-cinzel-*.tgz
    python3 tools/seal.py package/files
"""
import math
import os
import sys

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

W, H, CX, CY = 420, 440, 210, 205
NAVY, IVORY, GOLD, DARK_GOLD = '#14213f', '#f7efd8', '#d9b451', '#8d6a17'

TEXTS = {
    'en': {'top': 'CONCEIVED & DESIGNED BY HUMANS', 'bottom': 'HUMAN-TESTED ON REAL HARDWARE',
           'tool': 'AI AS A TOOL', 'ribbon': 'OPENLY DECLARED',
           'label': 'Vibe coded, openly declared: conceived and designed by humans, written with AI as a tool, '
                    'tested by humans on real hardware'},
    'de': {'top': 'VON MENSCHEN ERDACHT & GESTALTET', 'bottom': 'AN ECHTER HARDWARE ERPROBT',
           'tool': 'KI ALS WERKZEUG', 'ribbon': 'OFFEN DEKLARIERT',
           'label': 'Vibe coded, offen deklariert: von Menschen erdacht und gestaltet, mit KI als Werkzeug '
                    'programmiert, von Menschen an echter Hardware erprobt'},
}


class Face:
    def __init__(self, path):
        self.font = TTFont(path)
        self.glyphs = self.font.getGlyphSet()
        self.cmap = self.font.getBestCmap()
        self.upm = self.font['head'].unitsPerEm

    def glyph(self, ch):
        name = self.cmap[ord(ch)]
        pen = SVGPathPen(self.glyphs)
        self.glyphs[name].draw(pen)
        return pen.getCommands(), self.glyphs[name].width

    def width(self, text, size, gap):
        return sum(self.glyph(c)[1] * size / self.upm for c in text) + gap * (len(text) - 1)

    def put(self, ch, x, y, size, turn=0):
        """One glyph, its baseline centre at (x, y)."""
        d, adv = self.glyph(ch)
        if not d:
            return ''
        k = size / self.upm
        return (f'<path transform="translate({x:.2f} {y:.2f}) rotate({turn:.2f}) scale({k:.5f} {-k:.5f}) '
                f'translate({-adv / 2:.0f} 0)" d="{d}"/>')

    def line(self, text, x, y, size, gap, fill, most=999):
        """Centred straight line, made smaller if wider than `most`."""
        while self.width(text, size, gap) > most:
            size -= 0.25
        at = x - self.width(text, size, gap) / 2
        out = []
        for c in text:
            adv = self.glyph(c)[1] * size / self.upm
            out.append(self.put(c, at + adv / 2, y, size))
            at += adv + gap
        return f'<g fill="{fill}">{"".join(out)}</g>'

    def arc(self, text, radius, size, gap, fill, span, below=False):
        """Text around the centre: over the top, or (below) under the bottom, always readable."""
        while self.width(text, size, gap) / radius > math.radians(span):
            size -= 0.25
        cap = size * 0.70
        r = radius + cap / 2 if below else radius - cap / 2
        total = self.width(text, size, gap) / radius
        way = -1 if below else 1
        a = (math.pi / 2 + total / 2) if below else (-math.pi / 2 - total / 2)
        out = []
        for c in text:
            adv = self.glyph(c)[1] * size / self.upm
            mid = a + way * adv / 2 / radius
            turn = math.degrees(mid) + (-90 if below else 90)
            out.append(self.put(c, CX + r * math.cos(mid), CY + r * math.sin(mid), size, turn))
            a += way * (adv + gap) / radius
        return f'<g fill="{fill}">{"".join(out)}</g>'


def pt(r, deg, cx=CX, cy=CY):
    a = math.radians(deg)
    return cx + r * math.cos(a), cy + r * math.sin(a)


def scallops(outer, inner, n):
    x, y = pt(inner, 0)
    d = [f'M{x:.2f} {y:.2f}']
    step = 360 / n
    for i in range(n):
        qx, qy = pt(outer + (outer - inner), (i + 0.5) * step)
        x, y = pt(inner, (i + 1) * step)
        d.append(f'Q{qx:.2f} {qy:.2f} {x:.2f} {y:.2f}')
    return ''.join(d) + 'Z'


def guilloche(base, amp, waves, phases, opacity):
    out = []
    for p in range(phases):
        pts = []
        for i in range(361):
            t = math.radians(i)
            r = base + amp * math.sin(waves * t + 2 * math.pi * p / phases)
            pts.append(f'{CX + r * math.cos(t):.1f} {CY + r * math.sin(t):.1f}')
        out.append(f'<path d="M{"L".join(pts)}Z"/>')
    return f'<g fill="none" stroke="{DARK_GOLD}" stroke-width=".45" opacity="{opacity}">{"".join(out)}</g>'


def star(x, y, r, fill):
    pts = []
    for i in range(10):
        px, py = pt(r if i % 2 == 0 else r * 0.42, -90 + i * 36, x, y)
        pts.append(f'{px:.2f} {py:.2f}')
    return f'<path fill="{fill}" d="M{"L".join(pts)}Z"/>'


def laurel():
    """Two branches rising from the bottom of the inner disc."""
    r = 107
    leaf = 'M0 0C4 -5.4 12 -5.4 17 0C12 5.4 4 5.4 0 0Z'
    out = []
    for side in (1, -1):
        angle = lambda t: 90 + side * (9 + t)
        stem = ' '.join(f'{"M" if t == 0 else "L"}{pt(r, angle(t))[0]:.2f} {pt(r, angle(t))[1]:.2f}'
                        for t in range(0, 96, 3))
        out.append(f'<path fill="none" stroke="{DARK_GOLD}" stroke-width="1.4" d="{stem}"/>')
        for i in range(9):
            a = angle(4 + i * 10.5)
            x, y = pt(r, a)
            along = a + side * 90
            size = 1 - i * 0.04
            for tilt in (-38, 38):
                out.append(f'<path fill="url(#gold)" stroke="{DARK_GOLD}" stroke-width=".5" d="{leaf}" '
                           f'transform="translate({x:.2f} {y:.2f}) rotate({along + tilt:.2f}) scale({size:.2f})"/>')
        x, y = pt(r, angle(96))
        out.append(f'<path fill="url(#gold)" stroke="{DARK_GOLD}" stroke-width=".5" d="{leaf}" '
                   f'transform="translate({x:.2f} {y:.2f}) rotate({angle(96) + side * 90:.2f}) scale(.6)"/>')
    return ''.join(out)


def ribbon(face, text):
    red, deep = '#8f1f33', '#5f1222'
    y = 379
    return ''.join((
        f'<path fill="{deep}" d="M92 {y + 14}H38l16 18-16 18h66Z"/>',
        f'<path fill="{deep}" d="M328 {y + 14}h54l-16 18 16 18h-66Z"/>',
        f'<path fill="#3c0a15" d="M74 {y + 40}l30 10v-10Z"/><path fill="#3c0a15" d="M346 {y + 40}l-30 10v-10Z"/>',
        f'<rect x="74" y="{y}" width="272" height="40" rx="2" fill="{red}"/>',
        f'<path fill="none" stroke="{GOLD}" stroke-width=".9" d="M79 {y + 4.5}H341M79 {y + 35.5}H341"/>',
        face.line(text, CX, y + 26, 17, 2.2, IVORY, 244),
    ))


def seal(lang, heavy, bold):
    t = TEXTS[lang]
    beads = ''.join(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="1.5"/>' for x, y in (pt(128.6, i * 4) for i in range(90)))
    body = [
        f'<path fill="url(#gold)" stroke="{DARK_GOLD}" stroke-width=".8" d="{scallops(200, 192, 72)}"/>',
        f'<circle cx="{CX}" cy="{CY}" r="187" fill="url(#navy)"/>',
        f'<g fill="none" stroke="url(#gold)"><circle cx="{CX}" cy="{CY}" r="181" stroke-width="2.4"/>'
        f'<circle cx="{CX}" cy="{CY}" r="176.5" stroke-width=".8"/></g>',
        bold.arc(t['top'], 154, 19.5, 1.6, IVORY, 160),
        bold.arc(t['bottom'], 154, 17.5, 1.6, IVORY, 142, below=True),
        star(*pt(154, 180), 9, GOLD), star(*pt(154, 0), 9, GOLD),
        f'<circle cx="{CX}" cy="{CY}" r="133.5" fill="url(#gold)"/>',
        f'<circle cx="{CX}" cy="{CY}" r="124" fill="url(#paper)"/>',
        f'<g fill="{NAVY}">{beads}</g>',
        guilloche(116, 6.5, 30, 6, .5), guilloche(70, 14, 12, 8, .16),
        laurel(),
        star(CX, CY - 82, 8, DARK_GOLD), star(CX - 23, CY - 76, 5.5, DARK_GOLD), star(CX + 23, CY - 76, 5.5, DARK_GOLD),
        heavy.line('VIBE', CX, CY - 22, 50, 3, NAVY, 180),
        heavy.line('CODED', CX, CY + 24, 46, 1.5, NAVY, 188),
        f'<path stroke="{DARK_GOLD}" stroke-width="1" d="M{CX - 70} {CY + 39}h58M{CX + 12} {CY + 39}h58"/>',
        f'<path fill="{DARK_GOLD}" d="M{CX} {CY + 33}l6 6-6 6-6-6Z"/>',
        bold.line(t['tool'], CX, CY + 63, 14.5, 1.2, NAVY, 156),
        bold.line('MMXXVI', CX, CY + 86, 11, 2.5, DARK_GOLD),
        ribbon(bold, t['ribbon']),
    ]
    label = t['label'].replace('&', '&amp;')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
            f'role="img" aria-label="{label}"><title>{label}</title><defs>'
            '<linearGradient id="gold" gradientUnits="userSpaceOnUse" x1="40" y1="20" x2="380" y2="400">'
            '<stop offset="0" stop-color="#fbeeb4"/><stop offset=".25" stop-color="#cfa53a"/>'
            '<stop offset=".5" stop-color="#f4dd8c"/><stop offset=".75" stop-color="#b48a24"/>'
            '<stop offset="1" stop-color="#ecd27a"/></linearGradient>'
            f'<radialGradient id="navy" cx="{CX}" cy="{CY - 60}" r="260" gradientUnits="userSpaceOnUse">'
            '<stop offset="0" stop-color="#24376a"/><stop offset="1" stop-color="#0c1430"/></radialGradient>'
            f'<radialGradient id="paper" cx="{CX}" cy="{CY - 30}" r="160" gradientUnits="userSpaceOnUse">'
            '<stop offset="0" stop-color="#fffdf5"/><stop offset="1" stop-color="#eee0b6"/></radialGradient>'
            f'</defs>{"".join(body)}</svg>\n')


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    face = lambda weight: Face(os.path.join(sys.argv[1], f'cinzel-latin-{weight}-normal.woff2'))
    heavy, bold = face(900), face(700)
    docs = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs')
    for lang in TEXTS:
        path = os.path.join(docs, f'seal-{lang}.svg')
        with open(path, 'w', encoding='utf-8') as f:
            f.write(seal(lang, heavy, bold))
        print(os.path.normpath(path))


if __name__ == '__main__':
    main()
