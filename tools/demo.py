#!/usr/bin/env python3
"""Render the demo screens for the README (fake entities, no Home Assistant needed).

    pip install pillow
    python3 tools/demo.py       # docs/seite1.png, seite2.png (German) and page1.png, page2.png (English)
"""
import datetime, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'ha64', 'app'))
import render  # noqa: E402

PAL = [(0, 0, 0), (255, 255, 255), (104, 55, 43), (112, 164, 178), (111, 61, 134), (88, 141, 67),
       (53, 40, 121), (184, 199, 111), (111, 79, 37), (67, 57, 0), (154, 103, 89), (68, 68, 68),
       (108, 108, 108), (154, 210, 132), (108, 94, 181), (149, 149, 149)]


def st(state, name, **a):
    return {'state': state, 'attributes': dict(friendly_name=name, **a)}


STATES = {
    'weather.home': st('partlycloudy', 'Zuhause', temperature=7.5),
    'sensor.outdoor': st('7.4', 'Draussen', device_class='temperature', unit_of_measurement='°C'),
    'sensor.living': st('21.6', 'Wohnzimmer', device_class='temperature', unit_of_measurement='°C'),
    'sensor.bath': st('23.9', 'Bad', device_class='temperature', unit_of_measurement='°C'),
    'sensor.humidity': st('48', 'Luftfeuchte', device_class='humidity', unit_of_measurement='%'),
    'person.anna': st('home', 'Anna'), 'person.ben': st('not_home', 'Ben'),
    'person.clara': st('home', 'Clara'), 'person.david': st('home', 'David'),
    'media_player.kitchen': st('playing', 'Kueche', media_title='Lovely Day', media_artist='Bill Withers'),
    'lock.front': st('locked', 'Haustuer'), 'binary_sensor.window': st('off', 'Fenster Bad', device_class='window'),
    'light.living': st('on', 'Wohnzimmer'), 'light.kitchen': st('on', 'Kueche'), 'light.hall': st('off', 'Flur'),
    'light.office': st('off', 'Buero'), 'switch.coffee': st('on', 'Kaffee'), 'cover.terrace': st('open', 'Rollo'),
    'script.good_night': st('off', 'Gute Nacht'), 'light.garden': st('off', 'Garten'),
    'sensor.power': st('412', 'Strom', device_class='power', unit_of_measurement='W'),
}
LAYOUT = {'title': 'MEIN ZUHAUSE', 'allow_toggle': True, 'pages': [
    {'blocks': [
        {'type': 'uhr', 'slots': {'weather': 'weather.home', 'temp': 'sensor.outdoor'}},
        {'type': 'sensoren', 'label': 'Raumklima', 'slots': {'s1': 'sensor.living', 's2': 'sensor.bath', 's3': 'sensor.humidity'}},
        {'type': 'personen', 'label': 'Zuhause', 'slots': {'p1': 'person.anna', 'p2': 'person.ben', 'p3': 'person.clara', 'p4': 'person.david'}},
        {'type': 'medien', 'label': 'Musik', 'slots': {'player': 'media_player.kitchen'}},
        {'type': 'schalter', 'label': 'Schalten', 'slots': {
            't1': 'light.living', 't2': 'light.kitchen', 't3': 'light.hall', 't4': 'light.office',
            't5': 'switch.coffee', 't6': 'cover.terrace', 't7': 'light.garden', 't8': 'script.good_night'}},
    ]},
    {'blocks': [
        {'type': 'vorhersage', 'slots': {'weather': 'weather.home'}},
        {'type': 'status', 'label': 'Haus', 'slots': {'a': 'lock.front', 'b': 'binary_sensor.window'}},
        {'type': 'termine', 'label': 'Termine', 'slots': {'c1': 'calendar.family'}},
        {'type': 'einkauf', 'label': 'Einkaufsliste', 'slots': {'todo': 'todo.shopping'}},
        {'type': 'verlauf', 'label': 'Strom 24 h', 'slots': {'sensor': 'sensor.power'}},
    ]},
]}


# English version of the sample data: same entities, other names
EN = {'Zuhause': 'Home', 'Draussen': 'Outside', 'Wohnzimmer': 'Living room', 'Bad': 'Bathroom',
      'Luftfeuchte': 'Humidity', 'Kueche': 'Kitchen', 'Haustuer': 'Front door', 'Fenster Bad': 'Window',
      'Flur': 'Hall', 'Buero': 'Office', 'Kaffee': 'Coffee', 'Rollo': 'Blind', 'Gute Nacht': 'Good night',
      'Garten': 'Garden', 'Strom': 'Power', 'MEIN ZUHAUSE': 'MY HOME', 'Raumklima': 'Climate', 'Musik': 'Music',
      'Schalten': 'Switches', 'Haus': 'House', 'Termine': 'Events', 'Einkaufsliste': 'Shopping list',
      'Strom 24 h': 'Power 24 h', 'Gelbe Tonne': 'Recycling bin', 'Zahnarzt': 'Dentist',
      'Weihnachtsmarkt': 'Christmas market', 'Oma Geburtstag': "Grandma's birthday", 'Hafermilch': 'Oat milk',
      'Bananen': 'Bananas', 'Eier': 'Eggs', 'Brot': 'Bread'}


def translate(x, lang):
    if lang != 'en':
        return x
    if isinstance(x, dict):
        return {k: translate(v, lang) for k, v in x.items()}
    if isinstance(x, list):
        return [translate(v, lang) for v in x]
    return EN.get(x, x) if isinstance(x, str) else x


def ctx(now, lang='de'):
    day = lambda n: (now + datetime.timedelta(days=n)).strftime('%Y-%m-%d')
    fc = [{'datetime': day(n) + 'T12:00:00', 'condition': c, 'temperature': t, 'templow': l, 'precipitation_probability': p}
          for n, (c, t, l, p) in enumerate([('partlycloudy', 8, 3, 10), ('rainy', 9, 5, 80), ('cloudy', 7, 2, 20), ('snowy', 2, -1, 60)])]
    ev = [{'summary': 'Gelbe Tonne', 'start': {'date': day(1)}},
          {'summary': 'Zahnarzt', 'start': {'dateTime': day(2) + 'T15:30:00'}},
          {'summary': 'Weihnachtsmarkt', 'start': {'dateTime': day(3) + 'T18:00:00'}},
          {'summary': 'Oma Geburtstag', 'start': {'date': day(5)}}]
    hist = [300 + (h * 37) % 250 for h in range(24)]
    ev = translate(ev, lang)
    items = translate(['Hafermilch', 'Bananen', 'Kaffee', 'Eier', 'Brot'], lang)
    return render.Ctx(translate(STATES, lang), now, lambda e: fc, lambda c: ev, lambda e: items, lambda e: hist,
                      render.i18n.get(lang))


def png(data, path, scale=3):
    from PIL import Image, ImageDraw, ImageFont
    gl = data[2000:3024]
    im = Image.new('RGB', ((320 + 64) * scale, (200 + 48) * scale), PAL[data[3024]])
    d = ImageDraw.Draw(im)
    try:
        f = ImageFont.truetype('DejaVuSansMono-Bold.ttf', int(8.3 * scale))
    except OSError:
        f = ImageFont.load_default()
    ox, oy = 32 * scale, 24 * scale
    d.rectangle([ox, oy, ox + 320 * scale - 1, oy + 200 * scale - 1], fill=PAL[data[3025]])
    for i in range(1000):
        c, col = data[i], PAL[data[1000 + i] & 15]
        x, y = ox + (i % 40) * 8 * scale, oy + (i // 40) * 8 * scale
        if c >= 128:
            g = gl[(c - 128) * 8:(c - 128) * 8 + 8]
            for r in range(8):
                for k in range(8):
                    if g[r] >> (7 - k) & 1:
                        d.rectangle([x + k * scale, y + r * scale, x + k * scale + scale - 1, y + r * scale + scale - 1], fill=col)
        else:
            ch = chr(c + 96) if 1 <= c <= 26 else chr(c) if 32 <= c <= 63 or 65 <= c <= 90 else ' '
            d.text((x + 4 * scale, y + 4 * scale), ch, font=f, fill=col, anchor='mm')
    im.save(path)


if __name__ == '__main__':
    now = datetime.datetime(2026, 12, 18, 20, 15)
    out = os.path.join(HERE, '..', 'docs')
    for lang, name in (('de', 'seite'), ('en', 'page')):
        for p in (1, 2):
            png(render.render_page(translate(LAYOUT, lang), p, ctx(now, lang)), os.path.join(out, f'{name}{p}.png'))
        print(f'docs/{name}1.png, docs/{name}2.png')
