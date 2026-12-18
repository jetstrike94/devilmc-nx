#!/usr/bin/env python3
"""dmc4-nx (2026-12-18): copies the run's logs, profile and shader files from the port's folder on the card, read only.
  python -u tools/console_fetch.py <folder of switch_remote.py> <host> <out folder>"""
import os, sys
sys.path.insert(0, sys.argv[1]); HOST, OUT = sys.argv[2:4]
import switch_remote as sr
sr.SD_ROOT = '/switch/dmc4-nx'
for sub in ('.', 'logs', 'logs/rex', 'cache', 'renut'):
    try: s = sr.ftp_sizes(HOST, sr.sd_path(sub))
    except Exception as e: print('no', sub, str(e)[:80]); continue
    print(sub, s)
    d = os.path.join(OUT, sub); os.makedirs(d, exist_ok=True)
    want = {f: z for f, z in s.items() if z and not f.endswith('.nro') and 'vfs_index' not in f and f != 'renut_001.log'}
    # a file still being written grows: read to the size listed
    print('  failed:', sr.ftp_get_many(HOST, [(sr.sd_path(sub + '/' + f), os.path.join(d, f), z) for f, z in want.items()], log=lambda *a: None))
