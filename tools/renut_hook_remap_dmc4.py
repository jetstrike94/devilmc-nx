#!/usr/bin/env python3
"""dmc4-nx (2026-12-17; shadow-nx's tools/renut_hook_remap_shadow.py, credit it): moves Renut's hook table
(app/src/renut_engine/gpu/d3d/hooks/*.cpp, at Beautiful Katamari's addresses in the base) to Devil May Cry 4's
functions. docs/dmc4-notes.md, "The hook map", has the method and the evidence.

Sources, in this order:
  1. tools/renut_hook_map_dmc4.txt: `<D3D name> <this game's address or -> <evidence>` lines written by hand (`-` =
     leave unhooked: the game has no such function, or one whose arguments differ from the hook's);
  2. the state tables read from this game's image: render state N is the 12-byte record {getter, setter, default} at
     RENDER + 12 N, sampler state N the record at SAMPLER + 12 N (the hook's comment names its table index, as the
     base's remap left it: "render state N setter (state tables, this game index N)").
A bound hook none of them places becomes BANJO_RENUT_UNHOOKED_* ("not placed yet"): a Katamari address is an unrelated
function here. Lines already UNHOOKED in the base stay so unless the hand map names them. Two hooks may not take one
address: the second is reported and left unhooked.

  python tools/renut_hook_remap_dmc4.py [--apply]     (without --apply: the report only)
"""
import argparse
import os
import re
import struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOKS = os.path.join(ROOT, 'app', 'src', 'renut_engine', 'gpu', 'd3d', 'hooks')
IMAGE = os.path.join(ROOT, 'out', 'renut_image.bin')
BASE = 0x82000000
RENDER = 0x82987118   # 101 records {getter, setter, default} (docs/dmc4-notes.md section 3)
SAMPLER = 0x829875D8  # 20 records, after a 4-byte pad
LINE = re.compile(r'^(\s*)BANJO_RENUT_(UNHOOKED_)?(HOOK|HOOK_SHARED|HOOK_RAW|HOOK_RAW_SHARED)\((sub_[0-9A-F]{8})([,)])(.*)$')
NAME = re.compile(r'//\s*(D3D\w+|Direct3D\w+|XG\w+|XGRAPHICS\w*|D3D)')
STATE = re.compile(r'(render|sampler) state (\d+) (setter|getter)')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args()
    img = open(IMAGE, 'rb').read()

    def record(table, i):
        g, s, d = struct.unpack_from('>III', img, table + 12 * i - BASE)
        return g, s, d

    hand = {}
    path = os.path.join(ROOT, 'tools', 'renut_hook_map_dmc4.txt')
    for line in open(path, encoding='utf-8'):
        if not line.strip() or line.startswith('#'):
            continue
        name, game, why = line.split(None, 2)
        hand[name] = (None if game == '-' else 'sub_%08X' % int(game, 16), why.strip())

    used = {}
    report = []
    counts = {'hand': 0, 'state': 0, 'absent': 0, 'not placed': 0, 'base unhooked': 0, 'duplicate': 0}
    for fname in sorted(os.listdir(HOOKS)):
        if not fname.endswith('.cpp'):
            continue
        path = os.path.join(HOOKS, fname)
        text = open(path, encoding='utf-8', newline='').read()
        nl = '\r\n' if '\r\n' in text else '\n'
        lines = text.split(nl)
        changed = False
        for k, line in enumerate(lines):
            m = LINE.match(line)
            if not m:
                continue
            indent, unhooked, kind, kat, sep, rest = m.groups()
            code, _, comment = rest.partition('//')
            comment = '//' + comment if comment else ''
            nm = NAME.search(comment)
            name = nm.group(1) if nm else None
            st = STATE.search(comment)
            target, why, src = None, None, None
            if name and name in hand:
                target, why = hand[name]
                src = 'hand' if target else 'absent'
            elif kat in hand:
                target, why = hand[kat]
                src = 'hand' if target else 'absent'
            elif st and not unhooked:
                table, i, gs = st.group(1), int(st.group(2)), st.group(3)
                g, s, d = record(RENDER if table == 'render' else SAMPLER, i)
                target = 'sub_%08X' % (s if gs == 'setter' else g)
                why = '%s state %d %s (state table 0x%08X + 12 * %d, default 0x%X)' % (
                    table, i, gs, RENDER if table == 'render' else SAMPLER, i, d)
                src = 'state'
            elif unhooked:
                src = 'base unhooked'
                why = 'unhooked in the base too'
            else:
                src = 'not placed'
                why = 'not placed yet'
            if target and target in used:
                why = '%s already taken by %s' % (target, used[target])
                target, src = None, 'duplicate'
            counts[src] += 1
            # the base's own comment, without its katamari-nx / earlier shadow-nx tag
            keep = comment.split('// katamari-nx:')[0].split('// shadow-nx:')[0].split('// dmc4-nx:')[0].rstrip()
            if target:
                used[target] = name or kat
                kind2 = {'HOOK_SHARED': 'HOOK', 'HOOK_RAW_SHARED': 'HOOK_RAW'}.get(kind, kind)
                new = '%sBANJO_RENUT_%s(%s%s%s%s  // dmc4-nx: Katamari %s, %s' % (
                    indent, kind2, target, sep, code.rstrip(), (' ' + keep if keep else ''), kat, why)
            else:
                new = '%sBANJO_RENUT_UNHOOKED_%s(%s%s%s%s  // dmc4-nx: not hooked (%s)' % (
                    indent, kind, kat, sep, code.rstrip(), (' ' + keep if keep else ''), why)
            report.append('%-12s %-48s %s -> %-12s %s' % (fname, name or '?', kat, target or '-', why))
            if new != line:
                lines[k] = new
                changed = True
        if changed and a.apply:
            open(path, 'w', encoding='utf-8', newline='').write(nl.join(lines))
    os.makedirs(os.path.join(ROOT, 'out', 'renut_map'), exist_ok=True)
    out = os.path.join(ROOT, 'out', 'renut_map', 'remap_report_dmc4.txt')
    open(out, 'w').write('\n'.join(report) + '\n')
    print(counts, 'report:', out, '' if a.apply else '(dry run)')


if __name__ == '__main__':
    main()
