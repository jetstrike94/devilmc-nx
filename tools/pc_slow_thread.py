#!/usr/bin/env python3
"""dmc4-nx (2026-12-18): a PC run in which one guest thread gets only part of the CPU time it wants, as a slower console core
would give it (console run 1: the movie decoder at 98 % of a core made 0.67 of the film's speed). The thread is found by its
name's start in the one process given; its free use is measured first, then it is held to SHARE of that by suspending it.
  python -u tools/pc_slow_thread.py <run name> <seconds> <share, 1 = free> <thread name start> <input script> [every] [--more=settings ...]"""
import ctypes as C, glob, os, shutil, subprocess, sys, threading, time
from ctypes import wintypes as W
NAME, SECS, SHARE, WHO, SCRIPT = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4], sys.argv[5]
EVERY = sys.argv[6] if len(sys.argv) > 6 else '5'
K = C.WinDLL('kernel32', use_last_error=True)
K.OpenThread.restype = K.CreateToolhelp32Snapshot.restype = W.HANDLE
K.CreateToolhelp32Snapshot.argtypes = [W.DWORD, W.DWORD]; K.OpenThread.argtypes = [W.DWORD, W.BOOL, W.DWORD]
for f in (K.SuspendThread, K.ResumeThread, K.CloseHandle): f.argtypes = [W.HANDLE]
K.GetThreadDescription.argtypes = [W.HANDLE, C.POINTER(C.c_wchar_p)]
K.GetThreadTimes.argtypes = [W.HANDLE] + [C.POINTER(W.FILETIME)] * 4
class TE(C.Structure):
    _fields_ = [('size', W.DWORD), ('u', W.DWORD), ('tid', W.DWORD), ('pid', W.DWORD), ('b', W.LONG), ('d', W.LONG), ('f', W.DWORD)]
K.Thread32First.argtypes = K.Thread32Next.argtypes = [W.HANDLE, C.POINTER(TE)]
def find(pid):
    s = K.CreateToolhelp32Snapshot(4, 0); e = TE(); e.size = C.sizeof(e); out = []
    ok = K.Thread32First(s, C.byref(e))
    while ok:
        if e.pid == pid:
            h = K.OpenThread(0x0002 | 0x0040 | 0x0800, False, e.tid); p = C.c_wchar_p()
            if h and K.GetThreadDescription(h, C.byref(p)) >= 0 and (p.value or '').startswith(WHO): out.append(h)
            elif h: K.CloseHandle(h)
        ok = K.Thread32Next(s, C.byref(e))
    K.CloseHandle(s); return out
def cpu(h):
    t = [W.FILETIME() for _ in range(4)]
    if not K.GetThreadTimes(h, *[C.byref(x) for x in t]): return None
    return sum((x.dwHighDateTime << 32 | x.dwLowDateTime) / 1e7 for x in t[2:])
# tools/run_pc.ps1's arguments (its -Visible form), the program started from here: this process stops only what it started
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace(os.sep, '/')
EXE, LOGS = ROOT + '/app/out/pc', ROOT + '/out/pc_runs/' + NAME
os.makedirs(LOGS, exist_ok=True)
started = time.time()
p = subprocess.Popen([EXE + '/renut.exe', f'--log_file={LOGS}/{NAME}.log', '--audio_mute=true', '--window_start_minimized=false',
                      '--fullscreen=false', f'--game_data_root={os.path.dirname(ROOT)}/game', f'--user_data_root={ROOT}/out/pc_user',
                      f'--nfsmw_captura_cada_s={EVERY}', '--nfsmw_captura_max=60', '--log_file_writer=false',
                      '--renut_gpu_backend=vulkan', f'--input_script={SCRIPT}', *sys.argv[7:]], cwd=EXE,
                     stdout=open(LOGS + '/stdout.txt', 'w'), stderr=open(LOGS + '/stderr.txt', 'w'))
t0 = time.time(); say = lambda *a: print(f'{time.time() - t0:6.1f} s', *a)
say('pid', p.pid); pid = p.pid
stop = threading.Timer(SECS, p.kill); stop.daemon = True; stop.start()
h = None
while p.poll() is None and not h: time.sleep(0.1); h = (find(pid) or [None])[0]
say('thread found' if h else 'thread not found')
if h:
    a, ta = cpu(h), time.time(); time.sleep(4); b, tb = cpu(h), time.time(); free = (b - a) / (tb - ta)
    say(f'free use {free:.3f} of a core'); C.WinDLL('winmm').timeBeginPeriod(1)
    budget, last, lt, mark, mt = 0.0, b, tb, b, tb
    while p.poll() is None:
        time.sleep(0.002); now = cpu(h); n = time.time()
        if now is None: break
        if SHARE < 1:
            budget = min(budget + (n - lt) * free * SHARE, 0.02) - (now - last); last, lt = now, n
            if budget < 0:
                K.SuspendThread(h); time.sleep(min(-budget / (free * SHARE), 0.2)); K.ResumeThread(h)
        if n - mt > 15: say(f'use {(now - mark) / (n - mt):.3f} of a core'); mark, mt = now, n
p.wait(); stop.cancel(); say('run over, code', p.returncode)
for f in glob.glob(EXE + '/*.png') + glob.glob(EXE + '/capturas/*.png'):
    if os.path.getmtime(f) > started: shutil.move(f, os.path.join(LOGS, os.path.basename(f)))
