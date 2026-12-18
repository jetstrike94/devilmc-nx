#!/usr/bin/env python3
"""dmc4-nx (2026-12-18): the port's folder on the card against the PC's copy, read only. switch_remote.py's own functions and
path guard; the sizes asked one by one (SIZE) on one control connection: a LIST a folder runs sys-ftpd-light out of sockets.
  python -u tools/console_verify.py <folder of switch_remote.py> <host> <PC folder> <work folder>"""
import hashlib, json, os, sys, time
from ftplib import error_perm
TOOLS, HOST, PC, WORK = sys.argv[1:5]
sys.path.insert(0, TOOLS)
import switch_remote as sr
sr.SD_ROOT = '/switch/dmc4-nx'
os.makedirs(WORK, exist_ok=True)
state = os.path.join(WORK, 'listed.json')
seen = json.load(open(state)) if os.path.exists(state) else {}
sizes = {(d + '/' + f).lower(): s for d, h in seen.items() for f, s in h.items()}   # what an earlier check listed
want = {}
for d, _, fs in os.walk(PC):
    for f in fs: want[os.path.relpath(os.path.join(d, f), PC).replace('\\', '/')] = os.path.getsize(os.path.join(d, f))
key = lambda p: ((os.path.dirname(p) or '.') + '/' + os.path.basename(p)).lower()
todo = [p for p in want if key(p) not in sizes]
print(f'{len(want)} files, {len(want) - len(todo)} already listed, {len(todo)} to ask'); t0 = time.time()
def ask(f):
    f.voidcmd('TYPE I')
    while todo:
        p = todo[-1]
        try: got = f.size(sr.sd_path(p))
        except error_perm: got = None
        sizes[key(p)] = got; todo.pop()
sr.ftp_retry(HOST, ask)
bad = [(p, sizes.get(key(p)), w) for p, w in want.items() if sizes.get(key(p)) != w]
print(f'sizes asked in {time.time() - t0:.0f} s: {len(want) - len(bad)} of {len(want)} right, {len(bad)} wrong or missing')
for b in bad[:25]: print('  ', *b)
key4 = ['dmc4-nx.nro', 'deko3d_shaders.bin', 'dmc4.toml', 'game_root/default.xex']; t0 = time.time()
loc = {f: os.path.join(WORK, os.path.basename(f)) for f in key4}
for l in loc.values():
    if os.path.exists(l): os.remove(l)   # an earlier read-back
failed = sr.ftp_get_many(HOST, [(sr.sd_path(f), loc[f], want[f]) for f in key4])
md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
for f in key4: print(f, 'NOT READ' if sr.sd_path(f) in failed else 'identical' if md5(loc[f]) == md5(os.path.join(PC, f)) else 'DIFFERENT')
print(f'read back in {time.time() - t0:.0f} s')
