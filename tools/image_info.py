#!/usr/bin/env python3
"""shadow-nx (2026-12-12): checks and summarises a loaded XEX image (out/renut_image.bin, tools/xex_unpack.py or the
code generator's dump): its PE sections, the .pdata function table (the start and length of every function the
compiler emitted), and how many function starts begin with a recognisable PowerPC prologue.

    python tools/image_info.py [out/renut_image.bin] [--base 0x82000000] [--functions out/pdata_functions.txt]
"""
import argparse
import os
import struct
import sys


def sections(img):
    pe = struct.unpack_from('<I', img, 0x3C)[0]
    if img[pe:pe + 4] != b'PE\0\0':
        raise ValueError('no PE header')
    nsec = struct.unpack_from('<H', img, pe + 6)[0]
    opt = struct.unpack_from('<H', img, pe + 20)[0]
    out = []
    for i in range(nsec):
        o = pe + 24 + opt + i * 40
        name = img[o:o + 8].rstrip(b'\0').decode('latin-1')
        vsize, va, rsize, raw = struct.unpack_from('<IIII', img, o + 8)
        flags = struct.unpack_from('<I', img, o + 36)[0]
        out.append((name, va, vsize, flags))
    return out


def pdata_functions(img, base, secs):
    """The .pdata records of a PowerPC image: begin address, then a word of prolog length (8 bits) and function
    length in words (22 bits) and two flags."""
    funcs = []
    for name, va, vsize, _ in secs:
        if name != '.pdata':
            continue
        for o in range(va, va + vsize, 8):
            begin, word = struct.unpack_from('>II', img, o)
            if begin == 0:
                continue
            length = ((word >> 8) & 0x3FFFFF) * 4
            funcs.append((begin, length))
    return sorted(funcs)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('image', nargs='?', default=os.path.join(os.path.dirname(__file__), '..', 'out', 'renut_image.bin'))
    ap.add_argument('--base', type=lambda s: int(s, 0), default=0x82000000)
    ap.add_argument('--functions', help='write the .pdata functions here (address length per line)')
    a = ap.parse_args()
    img = open(a.image, 'rb').read()
    secs = sections(img)
    for name, va, vsize, flags in secs:
        print('%-8s %#010x %#09x flags %#010x' % (name, a.base + va, vsize, flags))
    funcs = pdata_functions(img, a.base, secs)
    text = [(a.base + va, a.base + va + vsize) for n, va, vsize, f in secs if f & 0x20000000]
    inside = sum(1 for b, l in funcs if any(lo <= b < hi for lo, hi in text))
    mflr = 0
    for b, l in funcs:
        o = b - a.base
        if 0 <= o < len(img) - 4:
            w = struct.unpack_from('>I', img, o)[0]
            if w == 0x7D8802A6:  # mflr r12
                mflr += 1
    print('.pdata: %d functions, %d inside executable sections, %d begin with mflr r12, %d bytes of code' %
          (len(funcs), inside, mflr, sum(l for _, l in funcs)))
    if a.functions:
        with open(a.functions, 'w') as f:
            for b, l in funcs:
                f.write('%08X %X\n' % (b, l))
        print('wrote', a.functions)
    return 0


if __name__ == '__main__':
    sys.exit(main())
