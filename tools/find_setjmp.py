#!/usr/bin/env python3
"""shadow-nx (2026-12-12): setjmp / longjmp candidates in a loaded image, by shape, for renut_config.toml's
setjmp_address / longjmp_address before any code generation.

setjmp saves the non-volatile registers into the buffer r3 points at (stfd f14-f31 and std / stw r13-r31 with base
r3, mflr) and returns 0; longjmp loads them from r3 (lfd / ld / lwz with base r3), mtlr, and returns r4 (or 1).
Prints each .pdata function with at least --min such stores or loads through r3.

    python tools/find_setjmp.py [--image out/renut_image.bin] [--functions out/pdata_functions.txt]
"""
import argparse
import os
import struct
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
BASE = 0x82000000


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--image', default=os.path.join(ROOT, 'out', 'renut_image.bin'))
    ap.add_argument('--functions', default=os.path.join(ROOT, 'out', 'pdata_functions.txt'))
    ap.add_argument('--min', type=int, default=30)
    a = ap.parse_args()
    img = open(a.image, 'rb').read()
    # The strict form: a 64-instruction window of .text holding stfd (setjmp) or lfd (longjmp) of every one of
    # f14-f31 through r3, and the GPRs r14-r31 the same way. Hand-written CRT code may have no .pdata record.
    pe = struct.unpack_from('<I', img, 0x3C)[0]
    nsec = struct.unpack_from('<H', img, pe + 6)[0]
    opt = struct.unpack_from('<H', img, pe + 20)[0]
    for i in range(nsec):
        o = pe + 24 + opt + i * 40
        name = img[o:o + 8].rstrip(b'\0')
        vsize, va = struct.unpack_from('<II', img, o + 8)
        if name != b'.text':
            continue
        n = vsize // 4
        words = struct.unpack_from('>%dI' % n, img, va)
        last = -1000
        for k in range(n):
            w = words[k]
            if (w >> 26) not in (54, 50) or ((w >> 16) & 31) != 3 or ((w >> 21) & 31) != 14:
                continue
            if k - last < 64:
                continue
            win = words[max(0, k - 32):k + 64]
            for fop, gops, kind in ((54, (36, 62), 'setjmp'), (50, (32, 58), 'longjmp')):
                fr = {(x >> 21) & 31 for x in win if (x >> 26) == fop and ((x >> 16) & 31) == 3}
                gr = {(x >> 21) & 31 for x in win if (x >> 26) in gops and ((x >> 16) & 31) == 3}
                if set(range(14, 32)) <= fr and set(range(14, 32)) <= gr:
                    print('strict %-7s near %08X (f14 at %08X)' % (kind, va + BASE + max(0, k - 32) * 4,
                                                                   va + BASE + k * 4))
                    last = k
    if not a.min:
        return 0
    for line in open(a.functions):
        s, l = (int(x, 16) for x in line.split())
        words = struct.unpack_from('>%dI' % (l // 4), img, s - BASE)
        st = ld = 0
        mflr = mtlr = 0
        for w in words:
            op = w >> 26
            ra = (w >> 16) & 31
            if w & 0xFC1FFFFF == 0x7C0802A6:
                mflr += 1
            if w & 0xFC1FFFFF == 0x7C0803A6:
                mtlr += 1
            if ra != 3:
                continue
            if op in (54, 36, 62) and not (op == 62 and (w & 3) != 0):  # stfd, stw, std
                st += 1
            elif op in (50, 32, 58) and not (op == 58 and (w & 3) != 0):  # lfd, lwz, ld
                ld += 1
        if st >= a.min and mflr:
            print('setjmp-like  sub_%08X  %d insns, %d stores through r3' % (s, l // 4, st))
        if ld >= a.min and mtlr:
            print('longjmp-like sub_%08X  %d insns, %d loads through r3' % (s, l // 4, ld))
    return 0


if __name__ == '__main__':
    sys.exit(main())
