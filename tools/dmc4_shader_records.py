#!/usr/bin/env python3
"""dmc4-nx (2026-12-18): where the web installer finds Devil May Cry 4's shaders in the player's own game files.

68 containers are in default.xex; the rest are in the effect files nativeXenon/system/xfshader/*.bfx, stored as they are,
each in two parts: the header and its microcode (tools/dmc4_arc.py has the layout). One record a file, coding "raw", each
container as at / length (the header) and phys_at / phys_length (the microcode), which the installer's lib/sources.js joins
(Blur's form). Numbers and hashes only, no game data.

  python tools/dmc4_shader_records.py --image out/renut_image.bin --game ../game --wanted out/renut_shader_dump \\
      --out out/dmc4_shader_records.json
Stops when a shader of --wanted is found in neither place.
"""
import argparse
import glob
import hashlib
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dmc4_arc import MAGIC, xfb_sections  # noqa: E402,F401


def containers(d):
    """(header at, header length, microcode at, microcode length) of every container of an XFB file."""
    for vstart, vsize, pstart, psize in xfb_sections(d):
        block = pstart
        at = vstart
        while at + 12 <= vstart + vsize:
            magic, virt, phys = struct.unpack_from('>III', d, at)
            if magic >> 8 == 0x102A11 and 12 <= virt <= vsize and 0 < phys <= psize and phys % 4 == 0:
                block = pstart + ((block - pstart + 31) & ~31)
                yield at, virt, block, phys
                block += phys
                at += virt
            else:
                at += 4


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--image', required=True)
    ap.add_argument('--game', required=True)
    ap.add_argument('--wanted', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    wanted = {hashlib.sha256(open(p, 'rb').read()).hexdigest() for p in glob.glob(os.path.join(a.wanted, '*.bin'))}
    image = open(a.image, 'rb').read()
    in_image = set()
    for at in range(0, len(image) - 12, 4):
        if image[at:at + 3] != b'\x10\x2a\x11':
            continue
        _, virt, phys = struct.unpack_from('>III', image, at)
        if 12 <= virt <= 1 << 16 and 0 < phys <= 1 << 20 and phys % 4 == 0 and at + virt + phys <= len(image):
            h = hashlib.sha256(image[at:at + virt + phys]).hexdigest()
            if h in wanted:
                in_image.add(h)
    records, have, total = [], set(in_image), 0
    for path in sorted(glob.glob(os.path.join(a.game, 'nativeXenon', 'system', 'xfshader', '*.bfx'))):
        d = open(path, 'rb').read()
        here = []
        for at, virt, pat, phys in containers(d):
            total += 1
            h = hashlib.sha256(d[at:at + virt] + d[pat:pat + phys]).hexdigest()
            if h not in wanted:
                sys.exit(f'{path}: the container at 0x{at:X} is not in {a.wanted}')
            if h in have:
                continue
            have.add(h)
            here.append({'at': at, 'length': virt, 'phys_at': pat, 'phys_length': phys, 'sha256': h})
        if here:
            records.append({'file': os.path.relpath(path, a.game).replace('\\', '/'), 'offset': 0, 'stored': len(d),
                            'codec': 'raw', 'size': len(d), 'containers': here})
    if wanted - have:
        sys.exit(f'{len(wanted - have)} of {len(wanted)} shaders are in neither place')
    with open(a.out, 'w', encoding='utf-8', newline='\n') as f:
        json.dump({'image_sha256': sorted(in_image), 'records': records}, f, indent=1)
    print(f'{len(wanted)} shaders: {len(in_image)} in default.xex, {sum(len(r["containers"]) for r in records)} first seen in '
          f'{len(records)} effect files ({total} containers there) -> {a.out}')


if __name__ == '__main__':
    main()
