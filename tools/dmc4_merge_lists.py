#!/usr/bin/env python3
"""dmc4-nx: one Renut pipeline list out of several (the installer's release/pipeline_list.bin): every record once, the first list's order
first. The lists must have one version and key size.

    python tools/dmc4_merge_lists.py <out.bin> <list.bin> [<list.bin> ...]"""
import struct
import sys


def records(path):
    data = open(path, 'rb').read()
    head, at, out = data[:16], 16, []
    key_size = struct.unpack_from('<I', data, 8)[0]
    if data[:4] != b'RNPL':
        sys.exit(f'{path}: not a pipeline list')
    while at + 4 <= len(data):
        (size,) = struct.unpack_from('<I', data, at)
        if at + 4 + size > len(data) or size < key_size:
            break
        out.append(data[at + 4:at + 4 + size])
        at += 4 + size
    return head, out


head, seen = None, {}
for path in sys.argv[2:]:
    h, recs = records(path)
    if head is not None and h != head:
        print(f'{path}: another version ({h.hex()}), left out')
        continue
    head = h
    before = len(seen)
    for r in recs:
        seen.setdefault(r)
    print(f'{path}: {len(recs)} records, {len(seen) - before} new')
with open(sys.argv[1], 'wb') as f:
    f.write(head + b''.join(struct.pack('<I', len(r)) + r for r in seen))
print(f'{sys.argv[1]}: {len(seen)} records')
