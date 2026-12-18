#!/usr/bin/env python3
"""dmc4-nx (2026-12-18): names the guest stack of a Ryujinx crash and shows the code at its PC.
  python tools/emu_crash.py out/emu_runs/<name> [build folder: switch-emu]"""
import bisect, re, subprocess, sys
B = 'C:/devkitPro/devkitA64/bin/aarch64-none-elf-'
run = sys.argv[1]; elf = f'app/out/{sys.argv[2] if len(sys.argv) > 2 else "switch-emu"}/renut'
t = open(run + '/ryujinx_stdout.txt', encoding='utf-8', errors='replace').read()
i = t.rfind('Guest stack trace:')
if i < 0: sys.exit('no guest stack in the log')
t = t[i:]
A, N = [], []
for l in subprocess.run([B + 'nm.exe', '-nC', elf], capture_output=True, text=True, errors='replace').stdout.splitlines():
    p = l.split(' ', 2)
    if len(p) == 3 and p[0] and p[1] in 'tTwW': A.append(int(p[0], 16)); N.append(p[2])
def name(a):
    k = bisect.bisect_right(A, a) - 1
    return f'{N[k][:150]} + {a - A[k]:#x}'
stack = t[:t.find('Guest CPU registers')]
pc = int(re.search(r'PC:\s+0x\w+ \(renut:0x(\w+)\)', t).group(1), 16) if re.search(r'PC:\s+0x\w+ \(renut:', t) else None
lr = re.search(r'LR:\s+0x\w+ \(renut:0x(\w+)\)', t)
print('PC', hex(pc) if pc else '(outside the program)', name(pc) if pc else '')
if lr: print('LR', name(int(lr.group(1), 16)))
for m in re.finditer(r'\(?renut:0x(\w+)', stack): print('  ', m.group(1), name(int(m.group(1), 16)))
print(' '.join(f'{a}={int(b, 16):x}' for a, b in re.findall(r'(X\[\d+\]):\s+0x(\w+)', t)))
print(re.findall(r'Invalid memory access[^\n]*', t))
if pc:
    d = subprocess.run([B + 'objdump.exe', '-d', '--no-show-raw-insn', f'--start-address={pc - 0x60:#x}', f'--stop-address={pc + 0x30:#x}', elf], capture_output=True, text=True).stdout
    print('\n'.join(d.splitlines()[6:]))
