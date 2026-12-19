#!/usr/bin/env python3
"""nro_label.py (dmc4-nx, 2026-12-19): an NRO's author and icon (its asset section: what the homebrew menu shows, and what
Sphaira puts in a forwarder) changed without a link. The program before the asset section stays byte for byte.
  python tools/nro_label.py <in.nro> <out.nro> <author> [<icon.jpg: 256x256, baseline>]"""
import struct
import sys

src, dst, author = sys.argv[1:4]
b = open(src, 'rb').read()
at = struct.unpack_from('<I', b, 0x18)[0]
magic, version, io, isz, no, nsz, ro, rsz = struct.unpack_from('<4sI6Q', b, at)
assert magic == b'ASET' and version == 0 and nsz == 0x4000 and rsz == 0 and len(author.encode()) < 0x100
icon = b[at + io:at + io + isz]
if len(sys.argv) > 4:
    icon = open(sys.argv[4], 'rb').read()
    assert icon[:2] == b'\xff\xd8' and len(icon) <= 0x20000
    p = 2
    while icon[p + 1] not in (0xC0, 0xC1, 0xC2):  # the frame header: baseline, 256 x 256
        p += 2 + struct.unpack_from('>H', icon, p + 2)[0]
    assert icon[p + 1] == 0xC0 and struct.unpack_from('>HH', icon, p + 5) == (256, 256), 'not a baseline 256x256 JPEG'
nacp = bytearray(b[at + no:at + no + nsz])
n = 0
for i in range(16):
    if any(nacp[i * 0x300 + 0x200:(i + 1) * 0x300]):
        nacp[i * 0x300 + 0x200:(i + 1) * 0x300] = author.encode().ljust(0x100, b'\0')
        n += 1
assert n
head = struct.pack('<4sI6Q', b'ASET', 0, 56, len(icon), 56 + len(icon), nsz, 56 + len(icon) + nsz, 0)
open(dst, 'wb').write(b[:at] + head + icon + nacp)
print(f'{n} labels: {author}; icon {len(icon)} bytes')
