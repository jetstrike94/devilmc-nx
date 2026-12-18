#!/usr/bin/env python3
"""dmc4-nx (2026-12-18): watches one console run that the owner starts, presses nothing. Waits for a new log of this port on
the card (so another game sets nothing off), then a screenshot and the title every minute, and the logs once it ended.
  python -u tools/console_watch.py <folder of switch_remote.py> <host> <run folder> [wait min] [run min]"""
import os, sys, time
TOOLS, HOST, OUT = sys.argv[1:4]
WAIT, RUN = [int(x) for x in (sys.argv[4:6] + ['25', '40'][len(sys.argv[4:6]):])]
sys.path.insert(0, TOOLS)
import switch_remote as sr
sr.SD_ROOT = '/switch/dmc4-nx'
os.makedirs(OUT, exist_ok=True)
say = lambda *a: print(time.strftime('%H:%M:%S'), *a)
def logs():
    try: return sr.ftp_sizes(HOST, sr.sd_path('logs'))
    except Exception: return {}
def bot(what):
    try:
        b = sr.Bot(HOST, timeout=8)
        try: return what(b)
        finally: b.close()
    except Exception as e: return e
before = logs(); say('logs before:', before)
end = time.time() + WAIT * 60; new = None
while time.time() < end and not new:
    time.sleep(10)
    t = bot(lambda b: b.ask('getTitleID'))
    if not isinstance(t, str) or not t.strip(): continue      # nothing runs: the card is left alone
    now = logs(); new = [n for n in now if now[n] != before.get(n)]
if not new: say('the game was not started in', WAIT, 'minutes'); sys.exit(3)
say('started: title', t, 'log', new); t0 = time.time(); gone = 0; n = 0
while time.time() - t0 < RUN * 60:
    n += 1; shot = bot(lambda b: b.shot(os.path.join(OUT, f'shot_{n:02d}_{int(time.time() - t0):04d}s.jpg')))
    title = bot(lambda b: b.ask('getTitleID'))
    say(f'{int(time.time() - t0)} s title {title!r} shot {shot}')
    gone = gone + 1 if not isinstance(title, str) or not title.strip() else 0
    if gone >= 2: say('the game is no longer running'); break
    time.sleep(10 if gone else 60)
else: say('still running after', RUN, 'minutes: the logs as they are now')
for sub in ('logs', 'logs/rex'):
    try: s = sr.ftp_sizes(HOST, sr.sd_path(sub))
    except Exception as e: say('no', sub, e); continue
    d = os.path.join(OUT, sub); os.makedirs(d, exist_ok=True)
    failed = sr.ftp_get_many(HOST, [(sr.sd_path(sub + '/' + f), os.path.join(d, f), z) for f, z in s.items()], log=say)
    say(sub, s, 'failed', failed)
