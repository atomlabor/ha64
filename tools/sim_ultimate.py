"""Test for client/ha64u.prg: runs it in a 6502 simulator against a fake
Ultimate Command Interface (network target) and checks the screen.

  python3 tools/sim_ultimate.py client/ha64u.prg client/labels_u.txt
"""
import random, sys
from py65.devices.mpu6502 import MPU
from py65.memory import ObservableMemory

prg = open(sys.argv[1], 'rb').read()
labels = {l.split()[1]: int(l.split()[0], 16) for l in open(sys.argv[2])}
BLOCK = 896  # response data queue of the command interface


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
sys.exit(0 if ok else 1)
