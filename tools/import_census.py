#!/usr/bin/env python3
"""shadow-nx (2026-12-12): the kernel and XAM imports a game uses, against what the SDK implements.

Reads the XEX's import libraries (header 0x000103FF: each library's records, the guest addresses of its import
slots), the loaded image (out/renut_image.bin, tools/xex_unpack.py) for each slot's ordinal and kind (variable or
function thunk), names each from the SDK's export tables (sdk/src/kernel/<module>/export_table.inc) and marks it
implemented when the SDK has a REX_EXPORT(__imp__<name>, ...) for it. The thunk addresses are where the game's code
calls the import: tools/import_callers.py finds the game functions that call them.

    python tools/import_census.py <default.xex> [--image out/renut_image.bin] [--out out/imports.tsv]
"""
import argparse
import glob
import os
import re
import struct
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
EXPORT = re.compile(r'XE_EXPORT\((\w+),\s*0x([0-9A-Fa-f]+),\s*(\w+),\s*(\w+)\)')
# REX_EXPORT(__imp__X, ...), REX_HOOK_RAW(__imp__X) and the registrars all name __imp__X; stubs are REX_EXPORT_STUB.
IMPL = re.compile(r'__imp__(\w+)')
STUB = re.compile(r'REX_EXPORT_STUB\(\s*__imp__(\w+)')
VAR_NAME = re.compile(r'"(\w+)"')


def export_tables():
    tables = {}
    for path in glob.glob(os.path.join(ROOT, 'sdk', 'src', 'kernel', '*', 'export_table.inc')):
        for m in EXPORT.finditer(open(path, encoding='utf-8', errors='replace').read()):
            tables.setdefault(m.group(1), {})[int(m.group(2), 16)] = (m.group(3), m.group(4))
    return tables


def implemented():
    impl, stub = set(), set()
    for path in glob.glob(os.path.join(ROOT, 'sdk', 'src', '**', '*.cpp'), recursive=True):
        text = open(path, encoding='utf-8', errors='replace').read()
        stubs = set(STUB.findall(text))
        stub.update(stubs)
        for m in IMPL.finditer(text):
            if m.group(1) not in stubs:
                impl.add(m.group(1))
        if os.path.basename(path).endswith('_module.cpp') or 'video' in path or 'Register' in text:
            impl.update(n for n in VAR_NAME.findall(text))  # variable exports registered by name
    return impl - (stub - impl), stub - impl


_KTEXT = []


def kernel_text():
    if not _KTEXT:
        _KTEXT.append('\n'.join(open(p, encoding='utf-8', errors='replace').read()
                                for p in glob.glob(os.path.join(ROOT, 'sdk', 'src', 'kernel', '**', '*.cpp'),
                                                   recursive=True) if not p.endswith('.inc')))
    return _KTEXT[0]


def import_records(xex):
    d = open(xex, 'rb').read()
    nhdr = struct.unpack_from('>I', d, 0x14)[0]
    for i in range(nhdr):
        k, v = struct.unpack_from('>II', d, 0x18 + i * 8)
        if k == 0x000103FF:
            body = d[v + 4:v + struct.unpack_from('>I', d, v)[0]]
            break
    else:
        return []
    str_size, count = struct.unpack_from('>II', body, 0)
    names = [n.decode() for n in body[8:8 + str_size].split(b'\0') if n]
    o = 8 + str_size
    libs = []
    for _ in range(count):
        lsize = struct.unpack_from('>I', body, o)[0]
        name_idx, nrec = struct.unpack_from('>HH', body, o + 0x24)
        recs = struct.unpack_from('>%dI' % nrec, body, o + 0x28)
        libs.append((names[name_idx], recs))
        o += lsize
    return libs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('xex')
    ap.add_argument('--image', default=os.path.join(ROOT, 'out', 'renut_image.bin'))
    ap.add_argument('--base', type=lambda s: int(s, 0), default=0x82000000)
    ap.add_argument('--out', default=os.path.join(ROOT, 'out', 'imports.tsv'))
    a = ap.parse_args()
    img = open(a.image, 'rb').read()
    tables = export_tables()
    impl, stub = implemented()
    rows = []
    for lib, recs in import_records(a.xex):
        module = lib.split('.')[0]
        table = tables.get(module, {})
        for r in recs:
            v = struct.unpack_from('>I', img, r - a.base)[0]
            kind = (v >> 24) & 0xFF
            ordinal = v & 0xFFFF
            name, ekind = table.get(ordinal, ('ordinal_%X' % ordinal, '?'))
            if kind == 0:
                continue  # the variable slot of a function: its thunk record follows
            state = 'stub' if name in stub else ('implemented' if name in impl else 'MISSING')
            rows.append((lib, ordinal, name, 'thunk' if kind == 1 else 'variable', r, state))
    # variables (kind 0 records that are variables, not function slots): xboxkrnl's data exports
    seen = {(l, o) for l, o, *_ in rows}
    for lib, recs in import_records(a.xex):
        module = lib.split('.')[0]
        table = tables.get(module, {})
        for r in recs:
            v = struct.unpack_from('>I', img, r - a.base)[0]
            if (v >> 24) & 0xFF:
                continue
            ordinal = v & 0xFFFF
            if (lib, ordinal) in seen:
                continue
            name, ekind = table.get(ordinal, ('ordinal_%X' % ordinal, '?'))
            if ekind == 'kVariable':
                # variables are set up by the module code by ordinal (xboxkrnl_module.cpp, video.cpp), often named
                # only in a comment there: any mention in the kernel sources counts
                state = 'implemented' if (name in impl or name in kernel_text()) else 'MISSING'
                rows.append((lib, ordinal, name, 'variable', r, state))
    rows.sort()
    with open(a.out, 'w') as f:
        f.write('library\tordinal\tname\tkind\taddress\tsdk\n')
        for lib, o, n, k, r, s in rows:
            f.write('%s\t%#x\t%s\t%s\t%08X\t%s\n' % (lib, o, n, k, r, s))
    by = {}
    for lib, o, n, k, r, s in rows:
        by.setdefault((lib, s), []).append(n)
    for (lib, s), names in sorted(by.items()):
        print('%-14s %-11s %4d' % (lib, s, len(names)))
    missing = [(lib, n) for lib, o, n, k, r, s in rows if s != 'implemented']
    if missing:
        print('not implemented (stubs and missing):')
        for lib, n in missing:
            print('  %s %s' % (lib, n))
    print('wrote', a.out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
