#!/usr/bin/env python3
"""HA64 - Home Assistant dashboard for the Commodore 64 with WiC64.

Two HTTP servers in one process:
  C64 port   (PORT, default 8064)       GET /ha64.prg, /ha64u.prg, GET /s?p=<page>&k=<key>
  setup port (SETUP_PORT, default 8099) drag & drop setup page (HA ingress)

As Home Assistant app it talks to HA through the Supervisor, no token needed.
Standalone: set HA_URL and HA_TOKEN (long-lived access token).
"""
import base64, copy, datetime, json, os, threading, time, urllib.error, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import render

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.environ.get('HA64_DATA', '/data' if os.path.isdir('/data') else os.path.join(HERE, 'data'))
LAYOUT_FILE = os.path.join(DATA, 'layout.json')
PORT = int(os.environ.get('PORT', '8064'))
SETUP_PORT = int(os.environ.get('SETUP_PORT', '8099'))
SUPERVISED = bool(os.environ.get('SUPERVISOR_TOKEN'))
INGRESS_IP = '172.30.32.2'
VERIFY_URL = os.environ.get('WIC64_VERIFY_URL', 'https://wic64.net/api/auth/v1/verify/')


def log(*a):
    print(*a, flush=True)


# ------------------------------------------------------------ HA API
class HA:
    def __init__(self):
        if SUPERVISED:
            self.base, self.token = 'http://supervisor/core/api', os.environ['SUPERVISOR_TOKEN']
        else:
            self.base = os.environ.get('HA_URL', 'http://homeassistant.local:8123').rstrip('/') + '/api'
            self.token = os.environ.get('HA_TOKEN', '')

    def call(self, path, data=None, timeout=8, base=None):
        req = urllib.request.Request(
            (base or self.base) + path,
            data=None if data is None else json.dumps(data).encode(),
            headers={'Authorization': 'Bearer ' + self.token, 'Content-Type': 'application/json'},
            method='GET' if data is None else 'POST')
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode() or 'null')

    def states(self):
        return {s['entity_id']: s for s in self.call('/states')}

    def service(self, domain, service, data, response=False):
        path = f'/services/{domain}/{service}' + ('?return_response' if response else '')
        r = self.call(path, data, timeout=15)
        return (r or {}).get('service_response', {}) if response else r

    def toggle(self, eid):
        dom = eid.split('.')[0]
        if dom in ('script', 'scene'):
            self.service(dom, 'turn_on', {'entity_id': eid})
        elif dom == 'cover':
            self.service('cover', 'toggle', {'entity_id': eid})
        else:
            self.service('homeassistant', 'toggle', {'entity_id': eid})

    def events(self, cals, now, days=14):
        q = urllib.parse.urlencode({
            'start': now.strftime('%Y-%m-%dT%H:%M:%S'),
            'end': (now + datetime.timedelta(days=days)).strftime('%Y-%m-%dT23:59:59')})
        out = []
        for cal in cals:
            try:
                out += self.call(f'/calendars/{cal}?{q}') or []
            except Exception as e:
                log('calendar', cal, e)
        out.sort(key=render._ev_start)
        seen, res = set(), []
        for e in out:
            k = (e.get('summary'), render._ev_start(e))
            if k not in seen:
                seen.add(k)
                res.append(e)
        return res

    def history24(self, eid, now):
        start = (now - datetime.timedelta(hours=24)).astimezone(datetime.timezone.utc)
        q = urllib.parse.urlencode({'filter_entity_id': eid, 'end_time': now.astimezone(datetime.timezone.utc).isoformat()})
        r = self.call(f'/history/period/{urllib.parse.quote(start.isoformat())}?{q}&minimal_response&no_attributes',
                      timeout=15) or [[]]
        pts = []
        for p in (r[0] if r else []):
            v = render.fnum(p.get('state'))
            t = p.get('last_changed') or p.get('last_updated')
            if v is not None and t:
                pts.append((datetime.datetime.fromisoformat(t.replace('Z', '+00:00')), v))
        vals = []
        for h in range(24):
            end = start + datetime.timedelta(hours=h + 1)
            last = [v for t, v in pts if t <= end]
            vals.append(last[-1] if last else None)
        return vals

    def lan_ip(self):
        if not SUPERVISED:
            return os.environ.get('PUBLIC_HOST') or None
        try:
            info = self.call('/network/info', base='http://supervisor')
            for itf in info.get('data', {}).get('interfaces', []):
                addrs = (itf.get('ipv4') or {}).get('address') or []
                if itf.get('primary') and addrs:
                    return addrs[0].split('/')[0]
        except Exception as e:
            log('network info:', e)
        return None

    def host_port(self):
        """Port the WiC64 must use (the user may remap 8064 in the app settings)."""
        if not SUPERVISED:
            return int(os.environ.get('PUBLIC_PORT', PORT))
        try:
            net = self.call('/addons/self/info', base='http://supervisor').get('data', {}).get('network') or {}
            p = net.get(f'{PORT}/tcp')
            if p:
                return int(p)
        except Exception as e:
            log('app info:', e)
        return PORT


# ------------------------------------------------------------ layout
def default_layout(states):
    def first(prefix, prefer=(), n=1):
        ids = sorted(e for e in states if e.startswith(prefix))
        pref = [e for e in ids if any(p in e for p in prefer)]
        rest = [e for e in ids if e not in pref]
        return (pref + rest)[:n]
    temps = [e for e, s in sorted(states.items()) if e.startswith('sensor.')
             and s.get('attributes', {}).get('device_class') == 'temperature'
             and render.fnum(s.get('state')) is not None]
    outdoor = [e for e in temps if any(w in e for w in ('outdoor', 'outd', 'aussen', 'outside', 'garten'))]
    rooms = [e for e in temps if e not in outdoor and 16 <= render.fnum(states[e]['state']) <= 30
             and not any(w in e for w in ('cpu', 'chip', 'board', 'brine', 'sole', 'flow', 'vorlauf',
                                          'supply', 'condenser', 'water', 'wasser', 'battery'))]
    weather = first('weather.')
    persons = [e for e in first('person.', n=9) if states[e].get('state') not in ('unknown', 'unavailable')][:4]
    lights = [e for e in sorted(states) if e.startswith('light.')
              and states[e].get('state') in ('on', 'off')
              and not any(w in e for w in ('indicator', 'matrix', 'status', 'led_', 'summer', 'buzzer'))][:8]
    players = first('media_player.', prefer=('spotify',))
    p1 = [{'type': 'uhr', 'slots': {'weather': (weather or [None])[0], 'temp': (outdoor or [None])[0]}}]
    if rooms:
        p1.append({'type': 'sensoren', 'label': 'Raumklima',
                   'slots': {f's{i + 1}': e for i, e in enumerate(rooms[:3])}})
    if persons:
        p1.append({'type': 'personen', 'label': 'Zuhause',
                   'slots': {f'p{i + 1}': e for i, e in enumerate(persons)}})
    if players:
        p1.append({'type': 'medien', 'label': 'Musik', 'slots': {'player': players[0]}})
    if lights:
        p1.append({'type': 'schalter', 'label': 'Licht',
                   'slots': {f't{i + 1}': e for i, e in enumerate(lights)}})
    while render.rows_used({'blocks': p1}) > render.CONTENT_ROWS:
        p1.pop(-2)
    p2 = []
    if weather:
        p2.append({'type': 'vorhersage', 'label': 'Vorhersage', 'slots': {'weather': weather[0]}})
    cals = [e for e in first('calendar.', prefer=('termin', 'famil', 'family', 'kalender', 'calendar'), n=20)
            if states[e].get('state') != 'unavailable'][:2]
    if cals:
        p2.append({'type': 'termine', 'label': 'Termine', 'slots': {f'c{i + 1}': c for i, c in enumerate(cals)}})
    todo = first('todo.', prefer=('einkauf', 'shopping'))
    if todo:
        p2.append({'type': 'einkauf', 'label': 'Einkaufsliste', 'slots': {'todo': todo[0]}})
    pages = [{'blocks': p1}] + ([{'blocks': p2}] if p2 else [])
    return {'version': 1, 'title': 'MEIN ZUHAUSE', 'allow_toggle': False, 'pages': pages}


def clean_layout(lay):
    """Accept only known structure from the setup page."""
    out = {'version': 1, 'title': str(lay.get('title', 'HA64'))[:24],
           'allow_toggle': bool(lay.get('allow_toggle')),
           'toggle_auth': 'wic64' if lay.get('toggle_auth') == 'wic64' else 'none',
           'auth_users': [str(u).strip()[:40] for u in (lay.get('auth_users') or []) if str(u).strip()][:20],
           'auth_host': str(lay.get('auth_host') or '').strip()[:100],
           'pages': []}
    for p in (lay.get('pages') or [])[:9]:
        blocks = []
        for b in (p.get('blocks') or []):
            t = b.get('type')
            if t not in render.BLOCKS:
                continue
            keys = [k for k, _, _ in render.BLOCKS[t]['slots']]
            blocks.append({'type': t, 'label': str(b.get('label') or '')[:20],
                           'slots': {k: str(v) for k, v in (b.get('slots') or {}).items() if k in keys and v},
                           'options': {str(k): str(v)[:24] for k, v in (b.get('options') or {}).items()}})
            if render.rows_used({'blocks': blocks}) > render.CONTENT_ROWS:
                blocks.pop()
                break
        out['pages'].append({'blocks': blocks})
    if not out['pages']:
        out['pages'] = [{'blocks': []}]
    return out


# ------------------------------------------------------------ app
class App:
    def __init__(self):
        self.ha = HA()
        self.cache = {}
        self.seen = []
        self.lock = threading.Lock()
        self.tz = None
        try:
            from zoneinfo import ZoneInfo
            self.tz = ZoneInfo(self.ha.call('/config').get('time_zone', 'UTC'))
        except Exception as e:
            log('time zone fallback:', e)
        with open(os.path.join(HERE, 'ha64.prg'), 'rb') as f:
            self.prg = f.read()
        with open(os.path.join(HERE, 'ha64u.prg'), 'rb') as f:
            self.prg_u = f.read()
        os.makedirs(DATA, exist_ok=True)
        self.layout = self.load_layout()
        self.ip = self.ha.lan_ip()
        self.port = self.ha.host_port()

    def now(self):
        return datetime.datetime.now(self.tz) if self.tz else datetime.datetime.now().astimezone()

    def load_layout(self):
        try:
            with open(LAYOUT_FILE) as f:
                return clean_layout(json.load(f))
        except (OSError, ValueError):
            pass
        try:
            lay = self.save_layout(default_layout(self.ha.states()))
            log('created a first layout from your entities')
            return lay
        except Exception as e:
            log('no layout yet:', e)
            return {'version': 1, 'title': 'HA64', 'allow_toggle': False, 'pages': [{'blocks': []}]}

    def save_layout(self, lay):
        lay = clean_layout(lay)
        tmp = LAYOUT_FILE + '.tmp'
        with open(tmp, 'w') as f:
            json.dump(lay, f, indent=1, ensure_ascii=False)
        os.replace(tmp, LAYOUT_FILE)
        self.layout = lay
        return lay

    def cached(self, key, ttl, fn):
        with self.lock:
            t, v = self.cache.get(key, (0, None))
        if time.time() - t > ttl:
            try:
                v = fn()
            except Exception as e:
                log(key, e)
            with self.lock:
                self.cache[key] = (time.time(), v)
        return v

    def ctx(self, states, now):
        def forecast(eid):
            def f():
                r = self.ha.service('weather', 'get_forecasts', {'entity_id': eid, 'type': 'daily'}, True)
                return (r.get(eid) or {}).get('forecast', [])
            return self.cached(('fc', eid), 1800, f)

        def events(cals):
            return self.cached(('ev', tuple(cals)), 300, lambda: self.ha.events(cals, now))

        def todo(eid):
            def f():
                r = self.ha.service('todo', 'get_items', {'entity_id': eid, 'status': 'needs_action'}, True)
                return [i.get('summary', '') for i in (r.get(eid) or {}).get('items', [])]
            return self.cached(('todo', eid), 120, f)

        def history(eid):
            return self.cached(('hist', eid), 600, lambda: self.ha.history24(eid, now))

        return render.Ctx(states, now, forecast, events, todo, history)

    def screen(self, page, key, layout=None, assertion=None, ultimate=False):
        lay = layout or self.layout
        now = self.now()
        msg = ''
        try:
            pages = lay.get('pages') or [{}]
            page = min(max(page, 1), len(pages))
            if key in '12345678' and key and lay.get('allow_toggle') and layout is None:
                ents = render.toggle_entities(pages[page - 1])
                idx = int(key) - 1
                if idx < len(ents) and ents[idx]:
                    who, ok = '', True
                    if lay.get('toggle_auth') == 'wic64':
                        if ultimate:
                            ok, who = False, 'Am Ultimate ohne WiC64 kein Login'
                        else:
                            ok, who = self.check_wic64(assertion)
                    if ok:
                        self.ha.toggle(ents[idx])
                        st = self.ha.states().get(ents[idx], {})
                        msg = f"{st.get('attributes', {}).get('friendly_name', ents[idx])} geschaltet"
                        if who:
                            msg += f' ({who})'
                        time.sleep(0.6)
                    else:
                        msg = who
            states = self.ha.states()
            return render.render_page(lay, page, self.ctx(states, now), msg)
        except Exception as e:
            log('HA error:', e)
            return render.render_page(lay, page, render.Ctx({}, now), error=str(e))

    def client_prg(self, host):
        prefix = f'http://{host}/s?'.encode('ascii')
        if len(prefix) > 180:
            raise ValueError('Adresse zu lang')
        d = bytearray(self.prg)
        m = d.rfind(b'HA64')
        d[m + 4] = len(prefix)
        d[m + 5:m + 5 + 180] = prefix + bytes(180 - len(prefix))
        return bytes(d)

    def client_prg_u(self, host):
        """Ultimate variant: host name and TCP port are patched in separately."""
        name, _, port = host.rpartition(':') if ':' in host else (host, '', str(self.port or PORT))
        name = name.encode('ascii')
        if not name or len(name) > 48:
            raise ValueError('Adresse zu lang')
        d = bytearray(self.prg_u)
        m = d.rfind(b'HA6U')
        p = int(port)
        d[m + 4] = p & 255
        d[m + 5] = p >> 8
        d[m + 6] = len(name)
        d[m + 7:m + 7 + 48] = name + bytes(48 - len(name))
        return bytes(d)

    def auth_host(self):
        """Host the WiC64 assertion is bound to: the address the C64 program connects to."""
        h = (self.layout.get('auth_host') or self.ip or '').strip().lower()
        return h.split(':')[0]

    def check_wic64(self, assertion):
        """Verify a %auth assertion at wic64.net. Returns (ok, message)."""
        if not assertion or '%' in assertion:
            return False, 'Nur mit WiC64-Login (ab FW 2.2.0)'
        host = self.auth_host()
        if not host:
            return False, 'HA64 kennt seine Adresse nicht'
        q = urllib.parse.urlencode({'assertion': assertion[:64], 'host': host})
        try:
            req = urllib.request.Request(f'{VERIFY_URL}?{q}',
                                         headers={'User-Agent': 'HA64 (github.com/atomlabor/ha64)'})
            with urllib.request.urlopen(req, timeout=6) as r:
                res = json.loads(r.read().decode() or '{}')
        except urllib.error.HTTPError as e:
            try:
                res = json.loads(e.read().decode() or '{}')
            except Exception:
                res = {}
            if not res.get('reason'):
                return False, 'wic64.net: zu viele Anfragen' if e.code == 429 else f'wic64.net: Fehler {e.code}'
        except Exception as e:
            log('wic64 verify:', e)
            return False, 'wic64.net nicht erreichbar'
        if not res.get('valid'):
            reason = {'expired': 'Login abgelaufen', 'replayed': 'Token schon benutzt',
                      'bad_signature': 'Token passt nicht zur Adresse',
                      'unknown_user': 'unbekannter WiC64-Benutzer',
                      'rate_limited': 'wic64.net: zu viele Anfragen',
                      'malformed': 'Token kaputt'}.get(res.get('reason'), 'Login ungueltig')
            return False, reason
        user, uid = str(res.get('username') or ''), str(res.get('userid') or '')
        allowed = [a.strip().lower() for a in (self.layout.get('auth_users') or []) if a.strip()]
        ok = user.lower() in allowed or uid in allowed
        with self.lock:
            self.seen = [x for x in self.seen if x['username'] != user][-9:]
            self.seen.append({'username': user, 'userid': uid, 'allowed': ok,
                              'time': self.now().strftime('%d.%m. %H:%M')})
        return ok, (user if ok else f'{user} ist nicht freigegeben')

    def entities(self):
        out = []
        for e, s in sorted(self.ha.states().items()):
            a = s.get('attributes', {})
            out.append({'id': e, 'name': a.get('friendly_name', e), 'domain': e.split('.')[0],
                        'state': s.get('state'), 'unit': a.get('unit_of_measurement', ''),
                        'dc': a.get('device_class', '')})
        return out


APP = None


class Base(BaseHTTPRequestHandler):
    def reply(self, body, ctype, code=200, extra=None):
        if isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def json(self, obj, code=200):
        self.reply(json.dumps(obj, ensure_ascii=False), 'application/json; charset=utf-8', code)

    def log_message(self, fmt, *args):
        log('%s %s' % (self.address_string(), fmt % args))


class C64Handler(Base):
    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path == '/s':
            q = urllib.parse.parse_qs(u.query)
            page = q.get('p', ['1'])[0][:1]
            key = q.get('k', ['0'])[0][:1]
            assertion = q.get('a', [''])[0]
            self.reply(APP.screen(int(page) if page.isdigit() else 1, key, assertion=assertion,
                                  ultimate='u' in q), 'application/octet-stream')
        elif u.path in ('/ha64.prg', '/ha64'):
            host = self.headers.get('Host') or f'{APP.ip}:{APP.port}'
            self.reply(APP.client_prg(host), 'application/octet-stream',
                       extra={'Content-Disposition': 'attachment; filename="ha64.prg"'})
        elif u.path in ('/ha64u.prg', '/ha64u'):
            host = self.headers.get('Host') or f'{APP.ip}:{APP.port}'
            self.reply(APP.client_prg_u(host), 'application/octet-stream',
                       extra={'Content-Disposition': 'attachment; filename="ha64u.prg"'})
        else:
            host = self.headers.get('Host', f'IP:{PORT}')
            self.reply(f'HA64 laeuft.\nC64-Programm: http://{host}/ha64.prg\n', 'text/plain; charset=utf-8')


class SetupHandler(Base):
    def allowed(self):
        if SUPERVISED and self.client_address[0] != INGRESS_IP:
            self.reply('nur ueber Home Assistant erreichbar', 'text/plain', 403)
            return False
        return True

    def do_GET(self):
        if not self.allowed():
            return
        u = urllib.parse.urlparse(self.path)
        if u.path in ('/', '/index.html'):
            with open(os.path.join(HERE, 'web', 'index.html'), 'rb') as f:
                self.reply(f.read(), 'text/html; charset=utf-8')
        elif u.path == '/api/state':
            try:
                ents = APP.entities()
                err = None
            except Exception as e:
                ents, err = [], str(e)
            self.json({'layout': APP.layout, 'blocks': render.block_defs(), 'entities': ents,
                       'max_rows': render.CONTENT_ROWS, 'ip': APP.ip, 'port': APP.port, 'error': err,
                       'seen': APP.seen, 'auth_host': APP.auth_host()})
        elif u.path == '/api/seen':
            self.json({'seen': APP.seen, 'auth_host': APP.auth_host()})
        elif u.path in ('/api/prg', '/api/prgu'):
            q = urllib.parse.parse_qs(u.query)
            host = q.get('host', [f'{APP.ip}:{APP.port}'])[0]
            if u.path == '/api/prgu':
                self.reply(APP.client_prg_u(host), 'application/octet-stream',
                           extra={'Content-Disposition': 'attachment; filename="ha64u.prg"'})
            else:
                self.reply(APP.client_prg(host), 'application/octet-stream',
                           extra={'Content-Disposition': 'attachment; filename="ha64.prg"'})
        else:
            self.reply('not found', 'text/plain', 404)

    def do_POST(self):
        if not self.allowed():
            return
        n = int(self.headers.get('Content-Length') or 0)
        try:
            body = json.loads(self.rfile.read(min(n, 512 * 1024)) or b'{}')
        except ValueError:
            return self.json({'error': 'kein JSON'}, 400)
        u = urllib.parse.urlparse(self.path)
        if u.path == '/api/layout':
            lay = APP.save_layout(body)
            self.json({'ok': True, 'layout': lay})
        elif u.path == '/api/preview':
            lay = clean_layout(body.get('layout') or APP.layout)
            data = APP.screen(int(body.get('page') or 1), '0', layout=lay)
            self.json({'data': base64.b64encode(data).decode()})
        else:
            self.json({'error': 'unbekannt'}, 404)


def serve(port, handler):
    srv = ThreadingHTTPServer(('0.0.0.0', port), handler)
    srv.daemon_threads = True
    srv.serve_forever()


if __name__ == '__main__':
    APP = App()
    log(f'HA64 for C64 on port {PORT}, setup page on port {SETUP_PORT}')
    threading.Thread(target=serve, args=(SETUP_PORT, SetupHandler), daemon=True).start()
    serve(PORT, C64Handler)
