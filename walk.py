#!/usr/bin/env python3
"""SnapApp Draw over a real desktop: a window of another app stays in front, the sheets take the drawing, nothing is left behind.
walk.py <draw program inside the .app>   (pictures and log in out/)"""
import subprocess, sys, time, threading
from pathlib import Path
OUT = Path('out'); OUT.mkdir(exist_ok=True); checks = []
def sh(*a, t=30):
    try: r = subprocess.run([str(x) for x in a], capture_output=True, text=True, timeout=t); return (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired: return 'timed out'
def check(what, held, more=''): checks.append(bool(held)); print('PASS' if held else 'FAIL', what, more, flush=True)
print('macOS', sh('sw_vers', '-productVersion'), flush=True)
Path('notes.txt').write_text('Quarterly plan\n\n' + '\n'.join(f'{n}. A line of a page that is shown to others.' for n in range(1, 25)))
sh('open', '-a', 'TextEdit', 'notes.txt'); time.sleep(5)
sh('screencapture', '-x', OUT / '00-before.png')
p = subprocess.Popen([sys.argv[1], '--live-test'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
lines, n = [], 0
for line in p.stdout:
    line = line.strip(); lines.append(line); print(line, flush=True)
    word = line.split()[1] if line.startswith('LIVE ') and len(line.split()) == 2 else None
    if word and word != 'end':
        n += 1; name = OUT / f'{n:02}-{word}.png'
        threading.Timer(0.8, lambda name=name: sh('screencapture', '-x', name)).start()
p.wait(30); said = '\n'.join(lines); time.sleep(1.5)
check('it ran to its end', p.returncode == 0, str(p.returncode))
check('the drawing sheet takes the keys', 'key window: true' in said)
check('the app in front stays in front', 'front app: TextEdit' in said)
check('with the mouse free, clicks go through', 'lets clicks through: true' in said)
check('nothing is left on the screen after Done', 'left on screen: 0' in said)
check('the pointer has its sheet', 'pointer sheets: 0' not in said and 'pointer sheets:' in said)
sh('screencapture', '-x', OUT / '99-after.png')
# The one window, as it opens on the first start, in every language (and once on a low display's height).
langs = 'en cs da de es fi fr hu it ja ko nb nl pl pt-BR pt-PT ru sv tr uk zh-Hans zh-Hant'.split()
for code in langs:
    w = subprocess.Popen([sys.argv[1], '-welcomed', '0', '-AppleLanguages', f'({code})'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2.2); alive = w.poll() is None; sh('screencapture', '-x', OUT / f'window-{code}.png'); w.terminate(); w.wait(10)
    if not alive: check(f'the window opens in {code}', False)
r = subprocess.run([sys.argv[1], '--self-test'], capture_output=True, text=True, timeout=90); print('\n'.join((r.stdout + r.stderr).splitlines()[-6:])); check('its own checks', r.returncode == 0)
print(f'{sum(checks)} of {len(checks)}'); sys.exit(0 if all(checks) else 1)
