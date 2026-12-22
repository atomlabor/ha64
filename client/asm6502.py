"""Minimal two-pass 6502 assembler (enough for ha64.asm).

Syntax:
  label:            define label at current address
  name = expr       constant
  .org expr         set address
  .byte a,b,...     bytes (expressions)
  .word a,...       little-endian words
  .text "str"       raw ASCII bytes
  .fill n, val      n bytes of val
  .include "file"   insert a file (next to the source); {lang} in the name is
                    the language given as third argument (default de)
  mnem [operand]    #imm, zp/abs, ,x  ,y  (ind),y  (ind,x)  (ind)
Expressions are Python expressions; <expr = low byte, >expr = high byte.
"""
import os, re, sys
from py65.devices.mpu6502 import MPU

OPS = {}
for code, (mn, mode) in enumerate(MPU().disassemble):
    if mn != '???':
        OPS[(mn.lower(), mode)] = code
SIZE = {'imp': 1, 'acc': 1, 'imm': 2, 'zpg': 2, 'zpx': 2, 'zpy': 2, 'rel': 2,
        'inx': 2, 'iny': 2, 'abs': 3, 'abx': 3, 'aby': 3, 'ind': 3}
BRANCH = {'bcc', 'bcs', 'beq', 'bne', 'bmi', 'bpl', 'bvc', 'bvs'}


def ev(expr, syms, final):
    e = expr.strip()
    e = re.sub(r'\$([0-9a-fA-F]+)', r'0x\1', e)
    e = re.sub(r'%([01]+)', r'0b\1', e)
    lo = hi = False
    if e.startswith('<'):
        lo, e = True, e[1:]
    elif e.startswith('>'):
        hi, e = True, e[1:]
    try:
        v = eval(e, {'__builtins__': {}}, dict(syms))
    except NameError:
        if final:
            raise
        v = 0xFFFF
    if lo:
        v &= 0xFF
    if hi:
        v = (v >> 8) & 0xFF
    return v


def parse_operand(op):
    op = op.strip()
    if op == '':
        return 'imp', None
    if op.lower() == 'a':
        return 'acc', None
    if op.startswith('#'):
        return 'imm', op[1:]
    m = re.match(r'^\((.*),\s*x\)$', op, re.I)
    if m:
        return 'inx', m.group(1)
    m = re.match(r'^\((.*)\),\s*y$', op, re.I)
    if m:
        return 'iny', m.group(1)
    m = re.match(r'^\((.*)\)$', op)
    if m:
        return 'ind', m.group(1)
    m = re.match(r'^(.*),\s*([xy])$', op, re.I)
    if m:
        return 'ab' + m.group(2).lower(), m.group(1)
    return 'abs', op


def read_source(path, lang='de'):
    """The source file with its .include lines resolved."""
    def insert(m):
        name = m.group(1).replace('{lang}', lang)
        return read_source(os.path.join(os.path.dirname(os.path.abspath(path)), name), lang)
    with open(path) as f:
        return re.sub(r'(?m)^[ \t]*\.include[ \t]+"([^"]+)".*$', insert, f.read())


def assemble(src):
    lines = []
    for raw in src.splitlines():
        inq, cut = False, len(raw)
        for i, ch in enumerate(raw):
            if ch == '"':
                inq = not inq
            elif ch == ';' and not inq:
                cut = i
                break
        line = raw[:cut].rstrip()
        if line.strip():
            lines.append(line)
    consts = {}
    for final in (False, True):
        syms = dict(consts)
        if final:
            syms.update(labels)
        labels = {} if not final else labels
        pc = 0
        out = {}
        for line in lines:
            s = line.strip()
            m = re.match(r'^([A-Za-z_]\w*):\s*(.*)$', s)
            if m:
                labels[m.group(1)] = pc
                syms[m.group(1)] = pc
                s = m.group(2).strip()
                if not s:
                    continue
            m = re.match(r'^([A-Za-z_]\w*)\s*=\s*(.+)$', s)
            if m:
                v = ev(m.group(2), syms, final)
                consts[m.group(1)] = v
                syms[m.group(1)] = v
                continue
            parts = s.split(None, 1)
            mn = parts[0].lower()
            arg = parts[1] if len(parts) > 1 else ''
            if mn == '.org':
                pc = ev(arg, syms, True)
                continue
            if mn == '.byte':
                for a in arg.split(','):
                    out[pc] = ev(a, syms, final) & 0xFF
                    pc += 1
                continue
            if mn == '.word':
                for a in arg.split(','):
                    v = ev(a, syms, final)
                    out[pc] = v & 0xFF
                    out[pc + 1] = (v >> 8) & 0xFF
                    pc += 2
                continue
            if mn == '.text':
                t = re.match(r'^"(.*)"$', arg.strip()).group(1)
                for ch in t:
                    out[pc] = ord(ch)
                    pc += 1
                continue
            if mn == '.fill':
                n, v = arg.split(',')
                n = ev(n, syms, True)
                v = ev(v, syms, final)
                for _ in range(n):
                    out[pc] = v & 0xFF
                    pc += 1
                continue
            mode, opnd = parse_operand(arg)
            if mn in BRANCH:
                mode = 'rel'
            val = ev(opnd, syms, final) if opnd is not None else None
            if mode in ('abs', 'abx', 'aby') and val is not None and val < 0x100 \
                    and (mn, {'abs': 'zpg', 'abx': 'zpx', 'aby': 'zpy'}[mode]) in OPS \
                    and _is_const(opnd, consts):
                mode = {'abs': 'zpg', 'abx': 'zpx', 'aby': 'zpy'}[mode]
            key = (mn, mode)
            if key not in OPS:
                raise SystemExit(f'bad instruction: {line}')
            out[pc] = OPS[key]
            if mode == 'rel':
                off = val - (pc + 2)
                if final and not -128 <= off <= 127:
                    raise SystemExit(f'branch out of range: {line}')
                out[pc + 1] = off & 0xFF
            elif SIZE[mode] == 2:
                out[pc + 1] = val & 0xFF
            elif SIZE[mode] == 3:
                out[pc + 1] = val & 0xFF
                out[pc + 2] = (val >> 8) & 0xFF
            pc += SIZE[mode]
    lo, hi = min(out), max(out)
    data = bytes(out.get(a, 0) for a in range(lo, hi + 1))
    return lo, data, labels, consts


def _is_const(expr, consts):
    e = expr.strip()
    if re.match(r'^(\$[0-9a-fA-F]{1,2}|\d+)$', e):
        return True
    return e in consts


if __name__ == '__main__':
    src = read_source(sys.argv[1], sys.argv[3] if len(sys.argv) > 3 else 'de')
    start, data, labels, _ = assemble(src)
    with open(sys.argv[2], 'wb') as f:
        f.write(bytes([start & 0xFF, start >> 8]) + data)
    for k, v in sorted(labels.items(), key=lambda kv: kv[1]):
        print(f'{v:04x} {k}')
