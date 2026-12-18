#!/usr/bin/env python3
"""dmc4-nx (2026-12-18): which library natives (natives/, found by tools/natives_find.py) can go in as they stand.

A native is self-contained when neither its own code nor any helper it uses, followed through the same header and the headers
beside it, names a guest address (0x82...... / 0x83......) or calls guest code. The others need their tables or callees changed
to this game's first.

  python tools/dmc4_library_natives.py [--csv out/natives_found.csv] [--out out/library_natives.txt]
Writes one hand.txt line for each self-contained native; prints the counts and why each other one is left out.
"""
import argparse, collections, csv, glob, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ADDR = re.compile(r'\b0x8[23][0-9A-Fa-f]{6}[uU]?\b')
CALL = re.compile(r'\bC::|\bREX_CALL\w*|\b\w*CALL_VIRTUAL\w*|\b__imp__\w+|\bsub_8[0-9A-F]{7}\b|\bREX_KERNEL\w*')
DEF = re.compile(r'^[ \t]*(?:template\s*<[^;{}]*>\s*)?(?:\[\[[^\]]*\]\]\s*)*(?:(?:static|inline|constexpr|const|extern|alignas\(\w+\))\s+)*'
                 r'[\w:<>,\*& ]+?[\s\*&](\w+)\s*(?:\([^;{}]*\)\s*(?:noexcept\s*)?\{|\[[^\]]*\]\s*=\s*\{|=\s*[^;]+;)', re.M)
MACRO = re.compile(r'^#define\s+(\w+)(?:\([^)]*\))?\s+((?:.*\\\n)*.*)$', re.M)


def strip(s):
    return re.sub(r'//[^\n]*|/\*.*?\*/', '', s, flags=re.S)


def block(s, i):
    d = 1
    while i < len(s) and d:
        d += (s[i] == '{') - (s[i] == '}')
        i += 1
    return i


def load(path):
    s = strip(open(path, encoding='utf-8', errors='ignore').read())
    natives, helpers = {}, collections.defaultdict(list)
    for m in re.finditer(r'namespace n_(\w+)\s*\{', s):
        natives[m[1]] = s[m.end():block(s, m.end()) - 1]
    for m in DEF.finditer(s):
        end = block(s, m.end()) if m[0].endswith('{') else m.end()
        helpers[m[1]].append(s[m.start():end])
    for m in MACRO.finditer(s):
        helpers[m[1]].append(m[2])
    return natives, helpers


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--csv', default=os.path.join(ROOT, 'out', 'natives_found.csv'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'out', 'library_natives.txt'))
    a = ap.parse_args()
    files = {p.replace('\\', '/'): load(p) for p in glob.glob(os.path.join(ROOT, 'natives', '**', '*.h'), recursive=True)}
    rows = [r for r in csv.DictReader(open(a.csv, encoding='utf-8')) if r['sure'] == 'yes']
    why, lines, by_file = collections.Counter(), [], collections.Counter()
    for r in rows:
        ident = r['id'][1:] if r['id'].startswith('S') else r['id']
        base = os.path.dirname(os.path.join(ROOT, r['code'].replace('/', os.sep))).replace('\\', '/')
        cands = sorted((p for p, (n, _) in files.items() if ident in n and n[ident].count('\n') + n[ident].count(';') > 3
                        and not p.endswith(('pgr4_sdk_natives.h', 'with_fast.h'))),
                       key=lambda p: (not p.startswith(base), p))
        if not cands:
            why['in the base header already, or no code in the library'] += 1
            continue
        p = cands[0]
        natives, helpers = files[p]
        seen, todo, reason = set(), [natives[ident]], None
        while todo and not reason:
            t = todo.pop()
            if CALL.search(t):
                reason = 'calls guest code'
            elif ADDR.search(t):
                reason = 'names a table'
            for w in set(re.findall(r'\b[A-Za-z_]\w{2,}\b', t)) - seen:
                seen.add(w)
                todo += helpers.get(w, [])
        if reason:
            why[reason] += 1
            continue
        by_file[os.path.relpath(p, ROOT).replace('\\', '/')] += 1
        lines.append((r['address'], ident, r['exact'], os.path.relpath(p, ROOT).replace('\\', '/'), r['from'], r['what'].split(';')[0][:70], r['words']))
    with open(a.out, 'w', encoding='utf-8', newline='\n') as f:
        for x in lines:
            f.write(f'{x[0]} id={x[1]}' + (f' exact={x[2]}' if x[2] else '') + f'  # {x[6]} words; {x[4]}; {x[3]}; {x[5]}\n')
    print(f'{len(rows)} sure matches: {len(lines)} self-contained')
    for k, v in why.most_common():
        print(f'  left out: {v} ({k})')
    for k, v in by_file.most_common():
        print(f'  {v:4} {k}')


if __name__ == '__main__':
    main()
