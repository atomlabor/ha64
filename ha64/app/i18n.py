"""Texts in the language of Home Assistant: one JSON file per language in lang/.

A new language is just one more file with the keys of en.json; keys it does not
have are shown in English. C64 texts must survive glyphs.clean() (ASCII, German
umlauts and a few accents).
"""
import json
import os

FALLBACK = 'en'
_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lang')


def _load():
    out = {}
    for name in sorted(os.listdir(_DIR)):
        if name.endswith('.json'):
            with open(os.path.join(_DIR, name), encoding='utf-8') as f:
                out[name[:-5]] = json.load(f)
    return out


LANGS = _load()


def pick(code):
    """Language file for a Home Assistant language code ('de', 'de-CH', 'en-GB' ...)."""
    c = str(code or '').replace('_', '-').lower().split('-')[0]
    return c if c in LANGS else FALLBACK


def _merge(base, over):
    """`over` on top of `base`, section by section."""
    if isinstance(base, dict) and isinstance(over, dict):
        return {k: _merge(base.get(k), over.get(k)) for k in {**base, **over}}
    return base if over is None else over


class Lang:
    def __init__(self, code=FALLBACK):
        self.code = pick(code)
        self.data = _merge(LANGS[FALLBACK], LANGS[self.code])

    def __getitem__(self, key):
        return self.data[key]

    def t(self, key, **values):
        """Text by dotted key, e.g. t('c64.more', n=3)."""
        v = self.data
        for part in key.split('.'):
            v = v[part]
        return v.format(**values) if values else v

    def number(self, state, decimals=1):
        try:
            return f'{float(state):.{decimals}f}'.replace('.', self.data['decimal'])
        except (TypeError, ValueError):
            return '--'

    def date(self, d, kind):
        """kind: 'date_long' or 'date_short'."""
        return self.data[kind].format(day=d.day, month=d.month, weekday=self.data['days'][d.weekday()],
                                      month_name=self.data['months'][d.month - 1],
                                      month_short=self.data['months_short'][d.month - 1])

    def stamp(self, moment):
        return moment.strftime(self.data['stamp'])


_CACHE = {}


def get(code):
    """Shared Lang object (read only) for a language code."""
    code = pick(code)
    if code not in _CACHE:
        _CACHE[code] = Lang(code)
    return _CACHE[code]
