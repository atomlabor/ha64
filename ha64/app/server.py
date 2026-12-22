#!/usr/bin/env python3
"""HA64 - Home Assistant dashboard for the Commodore 64 with WiC64.

Two HTTP servers in one process:
  C64 port   (PORT, default 8064)       GET /ha64.prg, /ha64u.prg, GET /s?p=<page>&k=<key>
  setup port (SETUP_PORT, default 8099) drag & drop setup page (HA ingress)

As Home Assistant app it talks to HA through the Supervisor, no token needed.
Standalone: set HA_URL and HA_TOKEN (long-lived access token).
"""
import base64, copy, datetime, json, os, re, threading, time, urllib.error, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import i18n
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


# why the WiC64 could not create a login token: (part of its message, text key in lang/*.json)
WIC64_ERRORS = [
    ('auth key', 'noauthkey'),
    ('time not sync', 'notime'),
]


class Problem(ValueError):
    """An error the browser or C64 sees: carries the text key, translated when answering."""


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
        out, errors = [], []
        for cal in cals:
            try:
                out += self.call(f'/calendars/{cal}?{q}') or []
            except Exception as e:
                log('calendar', cal, e)
                errors.append(e)
        if cals and len(errors) == len(cals):
            raise errors[-1]  # nothing to show, but don't pretend there are no events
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
def as_dict(x):
    return x if isinstance(x, dict) else {}


def as_list(x):
    return x if isinstance(x, list) else []


def default_layout(states, lang=None):
    names = (lang or i18n.get('de'))['defaults']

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
    p1 = [{'type': 'uhr', 'label': names['uhr'], 'slots': {'weather': (weather or [None])[0], 'temp': (outdoor or [None])[0]}}]
    if rooms:
        p1.append({'type': 'sensoren', 'label': names['sensoren'],
                   'slots': {f's{i + 1}': e for i, e in enumerate(rooms[:3])}})
    if persons:
        p1.append({'type': 'personen', 'label': names['personen'],
                   'slots': {f'p{i + 1}': e for i, e in enumerate(persons)}})
    if players:
        p1.append({'type': 'medien', 'label': names['medien'], 'slots': {'player': players[0]}})
    if lights:
        p1.append({'type': 'schalter', 'label': names['schalter'],
                   'slots': {f't{i + 1}': e for i, e in enumerate(lights)}})
    while render.rows_used({'blocks': p1}) > render.CONTENT_ROWS:
        p1.pop(-2)
    p2 = []
    if weather:
        p2.append({'type': 'vorhersage', 'label': names['vorhersage'], 'slots': {'weather': weather[0]}})
    cals = [e for e in first('calendar.', prefer=('termin', 'famil', 'family', 'kalender', 'calendar'), n=20)
            if states[e].get('state') != 'unavailable'][:2]
    if cals:
        p2.append({'type': 'termine', 'label': names['termine'], 'slots': {f'c{i + 1}': c for i, c in enumerate(cals)}})
    todo = first('todo.', prefer=('einkauf', 'shopping'))
    if todo:
        p2.append({'type': 'einkauf', 'label': names['einkauf'], 'slots': {'todo': todo[0]}})
    pages = [{'blocks': p1}] + ([{'blocks': p2}] if p2 else [])
    return {'version': 1, 'title': names['title'], 'allow_toggle': False, 'pages': pages}


def clean_layout(lay):
    """Accept only known structure from the setup page."""
    lay = as_dict(lay)
    out = {'version': 1, 'title': str(lay.get('title', 'HA64'))[:24],
           'allow_toggle': bool(lay.get('allow_toggle')),
           'toggle_auth': 'wic64' if lay.get('toggle_auth') == 'wic64' else 'none',
           'auth_users': [str(u).strip()[:40] for u in as_list(lay.get('auth_users')) if str(u).strip()][:20],
           'auth_host': str(lay.get('auth_host') or '').strip()[:100],
           'language': lay.get('language') if str(lay.get('language')) in i18n.LANGS else 'auto',
           'pages': []}
    for p in as_list(lay.get('pages'))[:9]:
        blocks = []
        for b in as_list(as_dict(p).get('blocks')):
            b = as_dict(b)
            t = b.get('type')
            if not isinstance(t, str) or t not in render.BLOCKS:
                continue
            keys = [k for k, _ in render.BLOCKS[t]['slots']]
            blocks.append({'type': t, 'label': str(b.get('label') or '')[:20],
                           'slots': {k: str(v) for k, v in as_dict(b.get('slots')).items() if k in keys and v},
                           'options': {str(k): str(v)[:24] for k, v in as_dict(b.get('options')).items()}})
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
        self.wic_error = None  # last reason the WiC64 itself gave for a missing token
        self.lock = threading.Lock()
        self.save_lock = threading.Lock()
        self.tz = None
        try:
            from zoneinfo import ZoneInfo
            self.tz = ZoneInfo(self.ha_config().get('time_zone', 'UTC'))
        except Exception as e:
            log('time zone fallback:', e)
        with open(os.path.join(HERE, 'ha64.prg'), 'rb') as f:
            self.prg = f.read()
        # the Ultimate client has its own screen texts: one program per language
        self.prg_u = {}
        for code in i18n.LANGS:
            path = os.path.join(HERE, 'ha64u.prg' if code == 'de' else f'ha64u_{code}.prg')
            if os.path.exists(path):
                with open(path, 'rb') as f:
                    self.prg_u[code] = f.read()
        os.makedirs(DATA, exist_ok=True)
        self.layout = self.load_layout()
        self.ip = self.ha.lan_ip()
        self.port = self.ha.host_port()

    def ha_config(self):
        """Home Assistant's configuration (time zone, language), asked again every 5 minutes."""
        return self.cached(('config',), 300, lambda: self.ha.call('/config', timeout=4)) or {}

    def lang(self, layout=None):
        """Language chosen on the setup page, otherwise the one Home Assistant uses."""
        code = (layout or getattr(self, 'layout', None) or {}).get('language')
        return i18n.get(code if code in i18n.LANGS else self.ha_config().get('language'))

    def now(self):
        return datetime.datetime.now(self.tz) if self.tz else datetime.datetime.now().astimezone()

    def load_layout(self):
        try:
            with open(LAYOUT_FILE) as f:
                lay = json.load(f)
            if not isinstance(lay, dict):
                raise ValueError('no layout')
            return clean_layout(lay)
        except (OSError, ValueError):
            pass
        try:
            lay = self.save_layout(default_layout(self.ha.states(), self.lang()))
            log('created a first layout from your entities')
            return lay
        except Exception as e:
            log('no layout yet:', e)
            return {'version': 1, 'title': 'HA64', 'allow_toggle': False, 'pages': [{'blocks': []}]}

    def save_layout(self, lay):
        lay = clean_layout(lay)
        tmp = LAYOUT_FILE + '.tmp'
        with self.save_lock:
            with open(tmp, 'w') as f:
                json.dump(lay, f, indent=1, ensure_ascii=False)
            os.replace(tmp, LAYOUT_FILE)
            self.layout = lay
        return lay

    def cached(self, key, ttl, fn):
        with self.lock:
            t, v = self.cache.get(key, (0, None))
        if time.time() - t > ttl:
            stamp = None
            try:
                v = fn()
            except Exception as e:  # keep the old value and ask again in 30 s, not after the full ttl
                log(key, e)
                stamp = time.time() - max(ttl - 30, 0)
            with self.lock:
                self.cache[key] = (stamp or time.time(), v)
        return v

    def ctx(self, states, now, lang):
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

        return render.Ctx(states, now, forecast, events, todo, history, lang)

    def screen(self, page, key, layout=None, assertion=None, ultimate=False, wic_error=''):
        lay = layout or self.layout
        now = self.now()
        lang = self.lang(lay)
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
                            ok, who = False, lang.t('server.ultimate_no_login')
                        elif wic_error and not assertion:
                            ok, who = False, self.no_token(wic_error, lang)
                        else:
                            if assertion and '%' not in assertion:
                                self.wic_error = None
                            ok, who = self.check_wic64(assertion, lang)
                    if ok:
                        try:
                            self.ha.toggle(ents[idx])
                            st = self.ha.states().get(ents[idx], {})
                            msg = lang.t('server.toggled', name=st.get('attributes', {}).get('friendly_name', ents[idx]))
                            if who:
                                msg += f' ({who})'
                            time.sleep(0.6)
                        except Exception as e:  # keep the page, only say that switching failed
                            log('toggle', ents[idx], e)
                            msg = lang.t('server.toggle_failed')
                    else:
                        msg = who
            states = self.ha.states()
            return render.render_page(lay, page, self.ctx(states, now, lang), msg)
        except Exception as e:
            log('HA error:', e)
            return render.render_page(lay, page, render.Ctx({}, now, lang=lang), error=str(e))

    def client_prg(self, host):
        prefix = f'http://{host}/s?'.encode('ascii')
        if len(prefix) > 180:
            raise Problem('address_too_long')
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
            raise Problem('address_too_long')
        d = bytearray(self.prg_u.get(self.lang().code) or self.prg_u['en'])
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

    def no_token(self, reason, lang):
        """The C64 sends the WiC64's status message (lower case, '_' for space). Returns the footer text."""
        raw = ' '.join(reason.replace('_', ' ').lower().split())[:39]
        log('wic64: no token:', raw)
        key = next((k for part, k in WIC64_ERRORS if part in raw), None)
        if key:
            short = lang.t(f'server.{key}_short')
        else:
            short = lang.t('server.no_token_short', reason=raw[:27])
        self.wic_error = {'key': key, 'raw': raw, 'time': self.now()}
        return short

    def check_wic64(self, assertion, lang):
        """Verify a %auth assertion at wic64.net. Returns (ok, message)."""
        if not assertion or '%' in assertion:
            return False, lang.t('server.need_login')
        host = self.auth_host()
        if not host:
            return False, lang.t('server.no_auth_host')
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
                return False, lang.t('server.too_many') if e.code == 429 else lang.t('server.http_error', code=e.code)
        except Exception as e:
            log('wic64 verify:', e)
            return False, lang.t('server.unreachable')
        if not res.get('valid'):
            key = {'expired': 'expired', 'replayed': 'replayed', 'bad_signature': 'bad_signature',
                   'unknown_user': 'unknown_user', 'rate_limited': 'too_many',
                   'malformed': 'malformed'}.get(res.get('reason'), 'invalid_login')
            return False, lang.t(f'server.{key}')
        user, uid = str(res.get('username') or ''), str(res.get('userid') or '')
        allowed = [a.strip().lower() for a in (self.layout.get('auth_users') or []) if a.strip()]
        ok = user.lower() in allowed or uid in allowed
        with self.lock:
            self.seen = [x for x in self.seen if x['username'] != user][-9:]
            self.seen.append({'username': user, 'userid': uid, 'allowed': ok, 'time': self.now()})
        return ok, (user if ok else lang.t('server.not_allowed', user=user))

    def switch_log(self):
        """Who tried to switch and why the WiC64 gave no token, for the setup page."""
        lang = self.lang()
        err = None
        if self.wic_error:
            key, raw = self.wic_error['key'], self.wic_error['raw']
            text = lang.t(f'server.{key}_long') if key else lang.t('server.no_token_long', reason=raw)
            err = {'text': text, 'time': lang.stamp(self.wic_error['time'])}
        return {'seen': [dict(x, time=lang.stamp(x['time'])) for x in list(self.seen)],
                'auth_host': self.auth_host(), 'wic_error': err}

    def entities(self):
        out = []
        for e, s in sorted(self.ha.states().items()):
            a = s.get('attributes', {})
            out.append({'id': e, 'name': a.get('friendly_name', e), 'domain': e.split('.')[0],
                        'state': s.get('state'), 'unit': a.get('unit_of_measurement', ''),
                        'dc': a.get('device_class', '')})
        return out


APP = None
HOST_RE = re.compile(r'(\[[0-9a-fA-F:]+\]|[A-Za-z0-9._-]+)(:\d{1,5})?')


def good_host(h):
    """host[:port] as it may be written into the C64 program."""
    m = HOST_RE.fullmatch(h or '')
    return bool(m) and len(h) <= 170 and 0 < int((m.group(2) or ':80')[1:]) < 65536


def setup_page():
    """The setup page in the current language: {{key}} in the markup, I18N in the script."""
    lang = APP.lang()
    with open(os.path.join(HERE, 'web', 'index.html'), encoding='utf-8') as f:
        html = f.read()
    ui = lang['ui']
    html = html.replace('{{lang}}', lang.code)
    html = re.sub(r'\{\{(\w+)\}\}', lambda m: ui[m.group(1)], html)
    data = {'code': lang.code, 'ui': ui, 'domains': lang['domains'],
            'languages': {code: i18n.get(code)['name'] for code in i18n.LANGS}}
    return html.replace('/*I18N*/null', json.dumps(data, ensure_ascii=False).replace('</', '<\\/'))


def fallback_host():
    if not APP.ip:
        raise Problem('no_own_address')
    return f'{APP.ip}:{APP.port}'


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

    def guard(self, fn):
        """Broken requests get an answer instead of a dropped connection."""
        try:
            fn()
        except Problem as e:
            self.reply(APP.lang().t(f'server.{e}'), 'text/plain; charset=utf-8', 400)
        except ValueError as e:
            self.reply(str(e), 'text/plain; charset=utf-8', 400)

    def log_message(self, fmt, *args):
        log('%s %s' % (self.address_string(), fmt % args))


class C64Handler(Base):
    def do_GET(self):
        self.guard(self.get)

    def program_host(self):
        h = self.headers.get('Host')
        return h if good_host(h) else fallback_host()

    def get(self):
        u = urllib.parse.urlparse(self.path)
        if u.path == '/s':
            q = urllib.parse.parse_qs(u.query)
            page = q.get('p', ['1'])[0][:1]
            key = q.get('k', ['0'])[0][:1]
            assertion = q.get('a', [''])[0]
            self.reply(APP.screen(int(page) if page.isdigit() else 1, key, assertion=assertion,
                                  ultimate='u' in q, wic_error=q.get('e', [''])[0][:39]),
                       'application/octet-stream')
        elif u.path in ('/ha64.prg', '/ha64'):
            self.reply(APP.client_prg(self.program_host()), 'application/octet-stream',
                       extra={'Content-Disposition': 'attachment; filename="ha64.prg"'})
        elif u.path in ('/ha64u.prg', '/ha64u'):
            self.reply(APP.client_prg_u(self.program_host()), 'application/octet-stream',
                       extra={'Content-Disposition': 'attachment; filename="ha64u.prg"'})
        else:
            host = self.headers.get('Host')
            host = host if good_host(host) else f'IP:{PORT}'
            self.reply(APP.lang().t('server.root', host=host), 'text/plain; charset=utf-8')


class SetupHandler(Base):
    def allowed(self):
        if SUPERVISED and self.client_address[0] != INGRESS_IP:
            self.reply(APP.lang().t('server.ingress_only'), 'text/plain', 403)
            return False
        return True

    def do_GET(self):
        if self.allowed():
            self.guard(self.get)

    def do_POST(self):
        if self.allowed():
            self.guard(self.post)

    def get(self):
        u = urllib.parse.urlparse(self.path)
        if u.path in ('/', '/index.html'):
            self.reply(setup_page(), 'text/html; charset=utf-8')
        elif u.path == '/api/state':
            try:
                ents = APP.entities()
                err = None
            except Exception as e:
                ents, err = [], str(e)
            self.json({'layout': APP.layout, 'blocks': render.block_defs(APP.lang()), 'entities': ents,
                       'max_rows': render.CONTENT_ROWS, 'ip': APP.ip, 'port': APP.port, 'error': err,
                       **APP.switch_log()})
        elif u.path == '/api/seen':
            self.json(APP.switch_log())
        elif u.path in ('/api/prg', '/api/prgu'):
            q = urllib.parse.parse_qs(u.query)
            host = q.get('host', [''])[0] or fallback_host()
            if not good_host(host):
                raise Problem('invalid_address')
            if u.path == '/api/prgu':
                self.reply(APP.client_prg_u(host), 'application/octet-stream',
                           extra={'Content-Disposition': 'attachment; filename="ha64u.prg"'})
            else:
                self.reply(APP.client_prg(host), 'application/octet-stream',
                           extra={'Content-Disposition': 'attachment; filename="ha64.prg"'})
        else:
            self.reply('not found', 'text/plain', 404)

    def fail(self, key, code=400):
        self.json({'error': APP.lang().t(f'server.{key}')}, code)

    def post(self):
        n = int(self.headers.get('Content-Length') or 0)
        if not 0 <= n <= 512 * 1024:
            return self.fail('too_large')
        try:
            body = json.loads(self.rfile.read(n) or b'{}')
        except ValueError:
            return self.fail('no_json')
        if not isinstance(body, dict):
            return self.fail('no_object')
        u = urllib.parse.urlparse(self.path)
        if u.path == '/api/layout':
            if not isinstance(body.get('pages'), list):  # never overwrite the layout with garbage
                return self.fail('no_layout')
            lay = APP.save_layout(body)
            self.json({'ok': True, 'layout': lay})
        elif u.path == '/api/preview':
            lay = clean_layout(body.get('layout') or APP.layout)
            page = str(body.get('page') or 1)
            data = APP.screen(int(page) if page.isdigit() else 1, '0', layout=lay)
            self.json({'data': base64.b64encode(data).decode()})
        else:
            self.fail('unknown', 404)


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 64  # the default of 5 drops connections when several arrive at once


def serve(port, handler):
    Server(('0.0.0.0', port), handler).serve_forever()


if __name__ == '__main__':
    APP = App()
    log(f'HA64 for C64 on port {PORT}, setup page on port {SETUP_PORT}')
    threading.Thread(target=serve, args=(SETUP_PORT, SetupHandler), daemon=True).start()
    serve(PORT, C64Handler)
