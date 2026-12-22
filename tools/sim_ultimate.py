"""Test for client/ha64u.prg: runs it in a 6502 simulator against a fake
Ultimate Command Interface (network target) and checks the screen and the
address input.

  python3 tools/sim_ultimate.py client/ha64u.prg client/labels_u.txt
  python3 tools/sim_ultimate.py client/ha64u_en.prg client/labels_u_en.txt en
"""
import random, sys
from py65.devices.mpu6502 import MPU
from py65.memory import ObservableMemory

prg = open(sys.argv[1], 'rb').read()
labels = {l.split()[1]: int(l.split()[0], 16) for l in open(sys.argv[2])}
BLOCK = 896  # response data queue of the command interface
NO_ANSWER, INVALID = {'de': (b'ANTWORTET NICHT', b'UNGUELTIG'),
                      'en': (b'DOES NOT ANSWER', b'INVALID')}[sys.argv[3] if len(sys.argv) > 3 else 'de']


class FakeUCI:
    """Network target 3: OPEN_TCP, WRITE_SOCKET, READ_SOCKET, CLOSE_SOCKET."""
    def __init__(self, response, chunk, nodata):
        self.cmd, self.state, self.data, self.stat = [], 0, [], []
        self.response, self.chunk, self.nodata = bytearray(response), chunk, nodata
        self.request, self.closed = b'', False

    def push(self):
        c, self.cmd = bytes(self.cmd), []
        assert c[0] == 3, c
        data, st = b'', b'00,OK'
        if c[1] == 0x07:
            data = b'\x05'
        elif c[1] == 0x11:
            self.request = c[3:]
            data = bytes([len(c) - 3, 0])
        elif c[1] == 0x10:
            want = min(c[3] | c[4] << 8, random.randint(1, self.chunk))
            if self.nodata and random.random() < 0.3:
                self.nodata -= 1
                data, st = b'\0\0', b'02,NO DATA: 11'
            elif not self.response:
                data, st = b'\0\0', b'01,CONNECTION CLOSED BY HOST'
            else:
                got = bytes(self.response[:want]); del self.response[:want]
                data = bytes([len(got) & 255, len(got) >> 8]) + got
        elif c[1] == 0x09:
            self.closed = True
        self.blocks = [data[i:i + BLOCK] for i in range(0, len(data), BLOCK)] or [b'']
        self.final = st
        self.load()

    def load(self):
        self.data = list(self.blocks.pop(0))
        self.stat = [] if self.blocks else list(self.final)
        self.state = 3 if self.blocks else 2

    def status(self):
        return (0x80 if self.data else 0) | (0x40 if self.stat else 0) | (self.state << 4)

    def ctl(self, v):
        if v & 1:
            self.push()
        if v & 2:
            if self.state == 3:
                self.load()
            elif self.state == 2:
                self.state, self.data, self.stat = 0, [], []
        if v & 4:
            self.state = 0


def run(uci, key='0', page='1'):
    mem = ObservableMemory()
    cpu = MPU(memory=mem)
    for i, b in enumerate(prg[2:]):
        mem[0x801 + i] = b
    mem.subscribe_to_write([0xdf1c, 0xdf1d], lambda a, v: uci.ctl(v) if a == 0xdf1c else uci.cmd.append(v))
    mem.subscribe_to_read([0xdf1c, 0xdf1d, 0xdf1e, 0xdf1f], lambda a: {
        0xdf1c: lambda: uci.status(), 0xdf1d: lambda: 0xc9,
        0xdf1e: lambda: uci.data.pop(0) if uci.data else 0,
        0xdf1f: lambda: uci.stat.pop(0) if uci.stat else 0}[a]())
    mem[labels['key']], mem[labels['page']] = ord(key), ord(page)
    mem[0x0340:0x0343] = [0x20, labels['fetch'] & 255, labels['fetch'] >> 8]
    cpu.pc, cpu.sp, n = 0x0340, 0xf0, 0
    while cpu.pc != 0x0343 and n < 20_000_000:
        cpu.step()
        n += 1
    return mem


random.seed(64)
ok = True
for chunk, nodata in ((800, 0), (300, 5), (37, 30)):
    body = bytes(random.randrange(256) for _ in range(3024)) + bytes([14, 6, 2])
    head = b'HTTP/1.0 200 OK\r\nServer: test\r\nContent-Length: 3027\r\n\r\n'
    uci = FakeUCI(head + body, chunk, nodata)
    mem = run(uci, '3', '2')
    scr = bytes(mem[0x400 + i] for i in range(1000))
    good = (scr[:39] + scr[40:] == body[:39] + body[40:1000]
            and bytes(mem[0xd800 + i] & 15 for i in range(1000)) == bytes(b & 15 for b in body[1000:2000])
            and bytes(mem[0x3c00 + i] for i in range(1024)) == body[2000:3024]
            and mem[labels['pages']] == 2 and uci.request.startswith(b'GET /s?p=2&k=3&u=1 HTTP/1.0'))
    print(f'chunk {chunk:3} nodata {nodata:2}:', 'ok' if good else 'FEHLER')
    ok &= good
uci = FakeUCI(b'HTTP/1.0 500 Error\r\n\r\nx', 800, 0)
mem = run(uci)
good = mem[0x427] == 24
print('Serverfehler:', 'ok' if good else 'FEHLER')
ok &= good


class Server(FakeUCI):
    """Answers every new connection; hosts in `dead` refuse it."""
    def __init__(self, dead=()):
        super().__init__(b'', 800, 0)
        self.dead, self.connections = dead, []

    def push(self):
        c = bytes(self.cmd)
        if c[1] == 0x07:
            host = c[4:].decode('ascii')
            self.connections.append((host, c[2] | c[3] << 8))
            if host in self.dead:
                self.cmd, self.blocks, self.final = [], [b''], b'85,ERROR OPENING SOCKET'
                return self.load()
            self.response = bytearray(b'HTTP/1.0 200 OK\r\n\r\n' + bytes(3026) + b'\x01')
        super().push()


def boot(keys, dead=(), limit=20_000_000):
    """Starts the program with KERNAL GETIN/CHROUT stubbed. Stops when all keys are
    used and it waits for the next one (dashboard or address prompt), or on exit."""
    uci, mem = Server(dead), ObservableMemory()
    cpu = MPU(memory=mem)
    for i, b in enumerate(prg[2:]):
        mem[0x801 + i] = b
    mem.subscribe_to_write([0xdf1c, 0xdf1d], lambda a, v: uci.ctl(v) if a == 0xdf1c else uci.cmd.append(v))
    mem.subscribe_to_read([0xdf1c, 0xdf1d, 0xdf1e, 0xdf1f], lambda a: {
        0xdf1c: lambda: uci.status(), 0xdf1d: lambda: 0xc9,
        0xdf1e: lambda: uci.data.pop(0) if uci.data else 0,
        0xdf1f: lambda: uci.stat.pop(0) if uci.stat else 0}[a]())
    keys, text, idle = list(keys), bytearray(), 0
    cpu.pc, cpu.sp = labels['start'], 0xf0
    mem[0x1f1], mem[0x1f2], cpu.sp = 0x3f, 0x03, 0xf0  # return address of SYS: $0340
    for _ in range(limit):
        if cpu.pc in (0x0340, 0x0341):
            return uci, mem, text, 'exit'
        if cpu.pc in (0xffd2, 0xffe4):
            if cpu.pc == 0xffd2:
                text.append(cpu.a)
                cpu.a, cpu.x, cpu.y = 0x55, 0x66, 0x77  # the KERNAL may clobber these
            else:
                if not keys:
                    idle += 1
                    if idle > 3:
                        return uci, mem, text, 'waiting'
                cpu.a = keys.pop(0) if keys else 0
                cpu.p = cpu.p | 2 if not cpu.a else cpu.p & ~2
            lo, hi = mem[0x100 + cpu.sp + 1], mem[0x100 + cpu.sp + 2]
            cpu.sp, cpu.pc = cpu.sp + 2, (hi << 8 | lo) + 1
            continue
        cpu.step()
    raise AssertionError('timeout')


def address(mem):
    n = mem[labels['hlen']]
    return (bytes(mem[labels['host'] + i] for i in range(n)).decode('ascii'),
            mem[labels['port']] | mem[labels['port'] + 1] << 8)


default = (prg[prg.rindex(b'HA6U') + 7:].rstrip(b'\0').decode(), 8064)


def check(name, good):
    global ok
    print(f'{name}:', 'ok' if good else 'FEHLER')
    ok &= bool(good)


uci, mem, text, end = boot(b'')
check('Start ohne Eingabe', uci.connections == [default] and b'SERVER' not in text)
uci, mem, text, end = boot(b'10.0.0.22:8088\r', dead=(default[0],))
check('Server stumm, neue Adresse', NO_ANSWER in text and address(mem) == ('10.0.0.22', 8088)
      and uci.connections == [default, ('10.0.0.22', 8088)])
uci, mem, text, end = boot(b'\r', dead=(default[0],))
check('Server stumm, Return = nochmal versuchen', uci.connections == [default, default])
uci, mem, text, end = boot(b'AHA.LOCAL\r')
check('Taste A', NO_ANSWER not in text and uci.connections == [default, ('ha.local', 8064)])
uci, mem, text, end = boot(b'\x03', dead=(default[0],))
check('RUN/STOP beendet', end == 'exit')
for typed, want in ((b'HTTP://HA.LOCAL:1234/HA64U.PRG', ('ha.local', 1234)), (b'1.2.3.5\x144', ('1.2.3.4', 8064)),
                    (bytes([0xc8, 0xc1]) + b':65535', ('ha', 65535)), (b'A' * 48, ('a' * 48, 8064)),
                    (b'A' * 49, default), (b'HA:0', default), (b'HA:65536', default), (b':80', default),
                    (b'HA:', default), (b'HTTP://HA/X', default)):
    uci, mem, text, end = boot(b'A' + typed + b'\r')
    check(f'Eingabe {typed[:30]!r}', address(mem) == want and (INVALID in text) == (want == default))
sys.exit(0 if ok else 1)
