#!/usr/bin/env python3
"""dmc4-nx (2026-12-18): what holds each 10 s window, and each listed slow frame, of a console log: the GPU or the CPU.

  python tools/bottleneck_split.py LOG [LOG ...] [--list]

Game thread's own time = frame time - its waits for the renderer (Swap's frames-ahead limit, fences), the display and the limiter.
That own time still includes the game's waits for its own worker threads.
"""
import re, sys
logs = [a for a in sys.argv[1:] if not a.startswith('--')]
F = re.compile(r'\[(\d+-\d+-\d+ [\d:]+)[^\]]*\].*frame pacing .*?: (\d+) game frames, mean ([\d.]+) ms \(([\d.]+) fps\).*?render thread busy: mean ([\d.]+), 99th ([\d.]+).*?GPU: mean ([\d.]+), 99th ([\d.]+)')
W = re.compile(r"waits for the renderer per second.*?fences \d+ \(([\d.]+) ms\).*?limit \d+ \(([\d.]+) ms\).*?refresh \d+ \(([\d.]+) ms\).*?limiter \d+ \(([\d.]+) ms\)")
S = re.compile(r'([\d.]+) at [\d.]+ s \(waits ([\d.]+) / ([\d.]+) / ([\d.]+) / ([\d.]+); render ([\d.]+), GPU ([\d.]+)\)')
rows, slow = [], []
for p in logs:
    w = None
    for l in open(p, encoding='utf-8', errors='replace'):
        m = W.search(l)
        if m: w = sum(map(float, m.groups())); continue
        m = F.search(l)
        if m and w is not None:
            n, mean, fps, r, r99, g, g99 = int(m[2]), *map(float, m.groups()[2:])
            rows.append((m[1], n, mean, fps, r, r99, g, g99, mean - w / 1000 * mean)); w = None; continue
        if "frame pacing's slowest frames" in l:
            slow += [(rows[-1][0] if rows else '',) + tuple(map(float, x)) for x in S.findall(l)]
def show(name, q):
    n = sum(x[1] for x in q)
    if n:
        a = lambda i: sum(x[i] * x[1] for x in q) / n
        print(f'{name:34s} {len(q):4d} windows {n:6d} frames  frame {a(2):5.1f}  GPU {a(6):5.1f}  render thread {a(4):5.1f}  game thread own {a(8):5.1f} ms')
low = [x for x in rows if x[3] < 58]
show('all', rows); show('60 fps (58 and up)', [x for x in rows if x[3] >= 58]); show('below 58 fps', low)
gpu = [x for x in low if x[6] >= x[8] and x[6] >= x[4] and x[6] >= 0.85 * x[2]]
cpu = [x for x in low if x not in gpu]
show('  GPU the longest, 85 % of the frame', gpu); show('  the rest', cpu)
for x in sorted(cpu, key=lambda x: x[3])[:14] + (rows if '--list' in sys.argv else []):
    print('   ', x[0], f'fps {x[3]:5.1f}  frame {x[2]:5.1f}  GPU {x[6]:5.1f} (99th {x[7]:.1f})  render {x[4]:5.1f} ({x[5]:.1f})  game own {x[8]:5.1f}')
c = {}
for t, ms, a, b, d, e, r, g in slow:
    own = ms - a - b - d - e
    k = 'GPU' if g >= 0.8 * ms and g >= own else 'game thread' if own >= 0.6 * ms else 'render thread' if r >= 0.6 * ms else 'unclear'
    c.setdefault(k, []).append(ms)
print('the slowest frames of each window (ten seconds each):', ', '.join(f'{k} {len(v)} (median {sorted(v)[len(v)//2]:.0f} ms)' for k, v in sorted(c.items(), key=lambda q: -len(q[1]))))
