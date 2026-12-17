#!/usr/bin/env python3
"""shadow-nx (2026-12-12): who calls an address, from the loaded image alone (no generated tree needed).

Scans every .pdata function (tools/image_info.py --functions) for `bl` (and `b` tail calls) to the targets and
prints each caller function with the call sites. Targets may be addresses or import names (out/imports.tsv from
tools/import_census.py). With --depth N it walks N levels of callers up.

    python tools/image_callers.py VdSwap MmAllocatePhysicalMemoryEx 0x8244ABCD [--depth 2]
"""
import argparse
import bisect
import collections
import os
import struct
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
BASE = 0x82000000


def load(image, funcs_path):
    img = open(image, 'rb').read()
    funcs = []
    for line in open(funcs_path):
        a, l = line.split()
        funcs.append((int(a, 16), int(l, 16)))
    funcs.sort()
    return img, funcs


def call_index(img, funcs):
    """{target: [(caller function, site, kind)]} for every bl / b with a 26-bit displacement."""
    idx = collections.defaultdict(list)
    for start, length in funcs:
        o = start - BASE
        words = struct.unpack_from('>%dI' % (length // 4), img, o)
        for i, w in enumerate(words):
            if (w >> 26) != 18 or (w & 2):
                continue
            disp = w & 0x03FFFFFC
            if disp & 0x02000000:
                disp -= 0x04000000
            site = start + i * 4
            target = (site + disp) & 0xFFFFFFFF
            kind = 'bl' if w & 1 else 'b'
            if kind == 'b' and start <= target < start + length:
                continue
            idx[target].append((start, site, kind))
    return idx


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('targets', nargs='+')
    ap.add_argument('--image', default=os.path.join(ROOT, 'out', 'renut_image.bin'))
    ap.add_argument('--functions', default=os.path.join(ROOT, 'out', 'pdata_functions.txt'))
    ap.add_argument('--imports', default=os.path.join(ROOT, 'out', 'imports.tsv'))
    ap.add_argument('--depth', type=int, default=1)
    a = ap.parse_args()
    img, funcs = load(a.image, a.functions)
    names = {}
    if os.path.exists(a.imports):
        for line in open(a.imports).read().splitlines()[1:]:
            p = line.split('\t')
            names[p[2]] = int(p[4], 16)
    rev = {v: k for k, v in names.items()}
    idx = call_index(img, funcs)
    for t in a.targets:
        addr = names[t] if t in names else int(t, 16)
        frontier = [addr]
        seen = {addr}
        print('== %s (%08X)' % (t, addr))
        for depth in range(a.depth):
            nxt = []
            for f in frontier:
                callers = collections.OrderedDict()
                for caller, site, kind in idx.get(f, []):
                    callers.setdefault(caller, []).append('%08X%s' % (site, '' if kind == 'bl' else ' (b)'))
                for caller, sites in callers.items():
                    size = dict(funcs).get(caller, 0)
                    print('%s%08X <- sub_%08X (%d insns) at %s' % ('  ' * depth, f, caller, size // 4,
                                                                   ', '.join(sites)))
                    if caller not in seen:
                        seen.add(caller)
                        nxt.append(caller)
            frontier = nxt
    return 0


if __name__ == '__main__':
    sys.exit(main())
