"""Test for client/ha64.prg: runs it in a 6502 simulator against a fake WiC64
and checks that a key press is only sent a second time if the WiC64 did not
send the first request at all, and that the retry carries the WiC64's reason.

  python3 tools/sim_wic64.py client/ha64.prg client/labels.txt
"""
import sys
from py65.devices.mpu6502 import MPU
from py65.memory import ObservableMemory

prg = open(sys.argv[1], 'rb').read()
labels = {l.split()[1]: int(l.split()[0], 16) for l in open(sys.argv[2])}
SCREEN = bytes([1]) * 3026 + bytes([2])  # any 3027 bytes, last one = page count
REASON = 'No auth key, please log in at wic64.net'  # status message of firmware 2.2.0


def petscii(text):
    """What command $2A returns with payload 1: lower case, then ASCII to PETSCII."""
    return bytes(c ^ 0x20 if 0x5b <= c <= 0x7e else c for c in text.lower().encode()) + b'\0'


class FakeWiC64:
    """Standard protocol: "R", command, length, URL in; status, size, data out.
    mode: 'ok', 'noauth' (%auth cannot be filled in) or 'lost' (no answer)."""
    def __init__(self, first):
        self.mode, self.urls, self.req, self.out, self.answer = first, [], [], [], True

    def write(self, byte):
        self.req.append(byte)
        if len(self.req) >= 4 and len(self.req) == 4 + self.req[2]:
            cmd, payload = self.req[1], bytes(self.req[4:])
            self.req = []
            if cmd == 0x2a:
                assert payload == b'\x01', payload
                self.urls.append('$2A')
                self.answer, status, data = True, 0, petscii(REASON)
            else:
                assert cmd == 0x01, cmd
                url = payload.decode('latin1')
                self.urls.append(url)
                mode, self.mode = self.mode, 'ok'
                self.answer = mode != 'lost'
                status, data = (2, b'') if mode == 'noauth' and '%auth' in url else (0, SCREEN)
            self.out = [0, status, len(data) & 255, len(data) >> 8, *data]


def run(first, key='1'):
    wic = FakeWiC64(first)
    mem = ObservableMemory()
    cpu = MPU(memory=mem)
    for i, b in enumerate(prg[2:]):
        mem[0x801 + i] = b
    sending = [False]
    mem.subscribe_to_write([0xdd03], lambda a, v: sending.__setitem__(0, v == 0xff))
    mem.subscribe_to_write([0xdd01], lambda a, v: wic.write(v))
    mem.subscribe_to_read([0xdd01], lambda a: wic.out.pop(0) if wic.out else 0)
    mem.subscribe_to_read([0xdd0d], lambda a: 0x10 if sending[0] or wic.answer else 0)
    mem[labels['key']], mem[labels['page']] = ord(key), ord('1')
    cpu.pc, cpu.sp, n = labels['main'], 0xf0, 0
    while cpu.pc != labels['fok'] and n < 60_000_000:
        cpu.step()
        n += 1
    assert cpu.pc == labels['fok'], 'client did not finish'
    return wic.urls, mem[0x0427], bytes(mem[0x0400 + i] for i in range(1000))


failed = 0


def check(ok, name, urls):
    global failed
    failed += not ok
    print('ok  ' if ok else 'FAIL', name, f'({len(urls)} Anfragen)')


urls, mark, scr = run('ok')
check(len(urls) == 1 and 'a=%auth&' in urls[0] and '&e=' not in urls[0] and scr == SCREEN[:1000], 'Antwort ok', urls)

urls, mark, scr = run('noauth')
sent = 'NO_AUTH_KEY__PLEASE_LOG_IN_AT_WIC64.NET'
check(len(urls) == 3 and urls[1] == '$2A' and '%auth' not in urls[2] and urls[2].endswith('p=1&k=1&e=' + sent)
      and scr == SCREEN[:1000], 'WiC64 ohne Login: Grund holen, zweiter Versuch ohne Token', urls)

urls, mark, scr = run('lost')
check(len(urls) == 1 and mark == 24, 'Antwort geht verloren: nicht nochmal schalten', urls)

urls, mark, scr = run('lost', '0')
check(len(urls) == 1 and mark == 24, 'Antwort geht verloren, nur Anzeige', urls)
sys.exit(1 if failed else 0)
