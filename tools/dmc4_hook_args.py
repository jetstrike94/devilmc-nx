#!/usr/bin/env python3
"""dmc4-nx (2026-12-17): the argument registers each hooked Direct3D function of this game reads, against the
parameters its Renut handler takes.

tools/arg_regs_compare.py compares with the base's Katamari tree, which is not on this PC (the base keeps no
app/generated). This check needs only this game's image: for every registered BANJO_RENUT_HOOK(sub_X, handler) it
reads the handler's C++ parameter list (u32 / mapped_* / pointer-like: one integer register each from r3; f32 / float /
double: one float register each from f1) and the guest function's entry reads (tools/ppc_dis.py's decoding of r3-r10 and
f1-f13 read before written, in address order up to the first call (the prologue's register-save helpers aside), return or unconditional branch: a first
approximation, a read behind a skipped branch counts too). Reported:

  MORE  the function reads an argument register the handler does not take (an argument the hook drops);
  LESS  the handler takes a register the function never reads before its first call (an argument this XDK's function
        may not have: check the signature before the hook runs; often a pass-through read later, so only a lead).

Raw hooks (BANJO_RENUT_HOOK_RAW) read ctx themselves and are listed apart.

  python -I tools/dmc4_hook_args.py [--image out/renut_image.bin]
"""
import argparse
import os
import re
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOKS = os.path.join(ROOT, 'app', 'src', 'renut_engine', 'gpu', 'd3d', 'hooks')
B = 0x82000000

INT_T = re.compile(r'\b(u32|i32|u16|u8|bool|int|unsigned|uint32_t|int32_t|mapped_\w+|guest_ptr\w*|be_u32\s*\*|\w+\s*\*)\b')
FLT_T = re.compile(r'\b(f32|float|double|f64)\b')


def decode_reads(img, start, limit=400):
    """(int reads, float reads) of r3-r10 / f1-f13 before they are written."""
    W = lambda a: struct.unpack_from('>I', img, a - B)[0]
    wi = set(); wf = set(); ri = set(); rf = set()

    def rd_i(r):
        if 3 <= r <= 10 and r not in wi:
            ri.add(r)

    def rd_f(r):
        if 1 <= r <= 13 and r not in wf:
            rf.add(r)
    for k in range(limit):
        a = start + 4 * k
        w = W(a)
        op = w >> 26
        rt = (w >> 21) & 31; ra = (w >> 16) & 31; rb = (w >> 11) & 31
        if op == 18:  # b / bl
            li = w & 0x03FFFFFC
            if li & 0x02000000:
                li -= 0x04000000
            t = li if w & 2 else a + li
            # the prologue's register-save helpers (__savegprlr / __savefpr / __savevmx, 0x8227EB50-0x8227F5FF here)
            # read no argument register
            if (w & 1) and 0x8227EB50 <= t < 0x8227F600:
                continue
            break
        if op == 19:
            xo = (w >> 1) & 0x3FF
            if xo in (16, 528):  # bclr / bcctr
                if (w >> 21) & 0x14 == 0x14:  # unconditional
                    break
            continue
        if op == 16:
            continue
        if op in (14, 15):  # addi / addis
            if ra:
                rd_i(ra)
            wi.add(rt)
        elif op in (24, 25, 26, 27, 28, 29):  # ori oris xori xoris andi. andis.
            rd_i(rt); wi.add(ra)
        elif op in (20, 21, 23):  # rlwimi rlwinm rlwnm
            rd_i(rt)
            if op == 20:
                rd_i(ra)
            if op == 23:
                rd_i(rb)
            wi.add(ra)
        elif op == 30:
            rd_i(rt); wi.add(ra)
        elif op in (10, 11, 7, 8, 12, 13):  # cmpli cmpi mulli subfic addic addic.
            rd_i(ra)
            if op in (7, 8, 12, 13):
                wi.add(rt)
        elif op in (32, 33, 34, 35, 40, 41, 42, 43, 58):  # integer loads
            if ra:
                rd_i(ra)
            wi.add(rt)
        elif op in (36, 37, 38, 39, 44, 45, 62):  # integer stores
            rd_i(rt)
            if ra:
                rd_i(ra)
        elif op in (48, 49, 50, 51):  # float loads
            if ra:
                rd_i(ra)
            wf.add(rt)
        elif op in (52, 53, 54, 55):  # float stores
            rd_f(rt)
            if ra:
                rd_i(ra)
        elif op == 31:
            xo = (w >> 1) & 0x3FF
            if xo == 444 and rt == rb:  # mr ra,rs
                rd_i(rt); wi.add(ra)
            elif xo in (0, 32):  # cmp / cmpl
                rd_i(ra); rd_i(rb)
            elif xo in (151, 183, 215, 247, 407, 439, 150, 149, 181, 663, 695, 727, 759, 918, 662):  # stores
                rd_i(rt); rd_i(rb)
                if ra:
                    rd_i(ra)
            elif xo in (339, 371, 19, 83):  # mfspr mftb mfcr mfmsr
                wi.add(rt)
            elif xo in (467, 144, 146):  # mtspr mtcrf mtmsr
                rd_i(rt)
            elif xo in (24, 28, 60, 124, 284, 316, 412, 444, 476, 536, 792, 824, 26, 58, 922, 954, 986, 27, 539, 794):
                rd_i(rt)
                if xo not in (26, 58, 922, 954, 986, 824):
                    rd_i(rb)
                wi.add(ra)
            else:  # arithmetic and loads: rt = f(ra, rb)
                if ra:
                    rd_i(ra)
                rd_i(rb)
                wi.add(rt)
        elif op in (59, 63):
            xo = (w >> 1) & 0x1F
            frc = (w >> 6) & 31
            if op == 63 and ((w >> 1) & 0x3FF) in (0, 32):  # fcmpu / fcmpo
                rd_f(ra); rd_f(rb)
                continue
            if op == 63 and ((w >> 1) & 0x3FF) in (72, 40, 264, 136, 12, 14, 15, 846):  # fmr fneg fabs fnabs frsp fctiw..
                rd_f(rb); wf.add(rt)
                continue
            rd_f(ra); rd_f(rb)
            if xo in (25, 28, 29, 30, 31, 23):
                rd_f(frc)
            wf.add(rt)
    return ri, rf


def handler_params(texts, name):
    m = re.search(r'\b[\w:<>]+\s+' + re.escape(name) + r'\s*\(([^)]*)\)\s*\{', texts)
    if not m:
        return None
    params = [p.strip() for p in m.group(1).split(',') if p.strip() and p.strip() != 'void']
    ni = nf = 0
    for p in params:
        if FLT_T.search(p):
            nf += 1
        else:
            ni += 1
    return ni, nf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--image', default=os.path.join(ROOT, 'out', 'renut_image.bin'))
    a = ap.parse_args()
    img = open(a.image, 'rb').read()
    texts = ''
    for f in sorted(os.listdir(HOOKS)):
        if f.endswith('.cpp'):
            texts += open(os.path.join(HOOKS, f), encoding='utf-8').read() + '\n'
    hook = re.compile(r'^\s*BANJO_RENUT_HOOK\(sub_([0-9A-F]{8}),\s*([\w:<>]+)\);.*?//\s*(\S+)', re.M)
    raw = re.compile(r'^\s*BANJO_RENUT_HOOK_RAW\(sub_([0-9A-F]{8})\)', re.M)
    more = less = same = unknown = 0
    seen = set()
    for m in hook.finditer(texts):
        addr, handler, dname = int(m.group(1), 16), m.group(2), m.group(3)
        if addr in seen:
            continue
        seen.add(addr)
        base_name = re.sub(r'<.*', '', handler)
        hp = handler_params(texts, base_name)
        ri, rf = decode_reads(img, addr)
        if hp is None:
            unknown += 1
            print('?     %-44s sub_%08X %s: handler parameters not found (template or macro); reads %s' % (
                dname, addr, handler, ' '.join(['r%d' % r for r in sorted(ri)] + ['f%d' % r for r in sorted(rf)])))
            continue
        ni, nf = hp
        ni = min(ni, 8)  # r3-r10; the rest are on the stack
        nf = min(nf, 13)
        want_i = set(range(3, 3 + ni)); want_f = set(range(1, 1 + nf))
        extra = (ri - want_i) | {('f', r) for r in rf - want_f}
        missing = (want_i - ri) | {('f', r) for r in want_f - rf}
        fmt = lambda s: ' '.join(sorted(('f%d' % r[1]) if isinstance(r, tuple) else ('r%d' % r) for r in s))
        if extra:
            more += 1
            print('MORE  %-44s sub_%08X %s(%d int, %d float): also reads %s' % (dname, addr, base_name, ni, nf, fmt(extra)))
        elif missing:
            less += 1
            print('LESS  %-44s sub_%08X %s(%d int, %d float): never reads %s before its first call' % (
                dname, addr, base_name, ni, nf, fmt(missing)))
        else:
            same += 1
    nraw = len(set(raw.findall(texts)))
    print('# %d match, %d MORE, %d LESS, %d not parsed; %d raw hooks read ctx themselves' % (same, more, less, unknown, nraw),
          file=sys.stderr)


if __name__ == '__main__':
    main()
