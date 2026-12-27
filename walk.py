#!/usr/bin/env python3
"""The released app worked by a real mouse, filmed, then opened again with a folder as Finder does it.  walk.py <SnapApp Resize.app>"""
import hashlib, subprocess, sys, time, os, shutil
from pathlib import Path
OUT = Path('out'); OUT.mkdir(exist_ok=True); APP = Path(sys.argv[1]).resolve(); PROGRAM = APP / 'Contents/MacOS/SnapAppResize'; bad = 0
def sh(*a, t=60): r = subprocess.run([str(x) for x in a], capture_output=True, text=True, timeout=t); return (r.stdout + r.stderr).strip()
def check(what, held, more=''):
    global bad; bad += not held; print('PASS' if held else 'FAIL', what, more, flush=True)
print('macOS', sh('sw_vers', '-productVersion'), flush=True)
t = time.time(); r = subprocess.run(['swiftc', '-O', '-o', 'driver', 'driver.swift'], capture_output=True, text=True); print('driver built', r.returncode, round(time.time() - t), 's', r.stderr[-2500:], flush=True)
if r.returncode: sys.exit(1)
print(sh('./driver', '--display'), flush=True); time.sleep(3)
desk = Path.home() / 'Pictures'; photos, out = desk / 'Photos', desk / 'For the web'; shutil.copytree('photos', photos); out.mkdir()
prints = lambda: {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(photos.iterdir())}; before = prints()
app = subprocess.Popen([str(PROGRAM), '-NSWindow Frame desk', '330 116 1370 804 0 0 1920 1080', '-AppleLanguages', '(en)', '-AppleLocale', 'en_US'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(4)
driver = subprocess.Popen(['./driver', '6', str(photos), str(out)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); time.sleep(2.5)
film = subprocess.Popen(['screencapture', '-v', '-C', '-V', '68', '-x', str(OUT / 'film.mov')], stdin=subprocess.DEVNULL); began = time.time()
said = driver.stdout.read(); code = driver.wait(120); print(said, flush=True); bad += code != 0
started = [float(l.split()[1]) for l in said.splitlines() if l.startswith('START ')]
if started: print(f'the first move is {started[0] - began:.2f} s after the camera was asked to run', flush=True)
try: film.wait(30)
except subprocess.TimeoutExpired: film.kill()
app.terminate(); f = OUT / 'film.mov'; print('film', f.stat().st_size if f.exists() else 'missing', flush=True)
check('the originals are untouched', prints() == before)
# Opened again with a folder, as Finder does it with Open With: the folder to save in is remembered over a restart.
sh('open', '-a', APP, photos); time.sleep(6); sh('screencapture', '-x', OUT / '6-opened.png')
print(sh('./driver', '--key-s'), flush=True)
for _ in range(90):
    if len([p for p in out.iterdir() if not p.name.startswith('.')]) >= 32: break
    time.sleep(.5)
time.sleep(2); n = len([p for p in out.iterdir() if not p.name.startswith('.')]); check('after a restart Command-S saves in the same folder without asking', n == 32, f'{n} files'); sh('screencapture', '-x', OUT / '7-again.png')
subprocess.run(['pkill', '-x', 'SnapAppResize'])
r = subprocess.run([str(PROGRAM), '--self-test', '-AppleLanguages', '(en)'], capture_output=True, text=True, timeout=120); print('\n'.join((r.stdout + r.stderr).splitlines()[-4:])); check('its own checks', r.returncode == 0)
print('ALL GOOD' if not bad else f'{bad} NOT GOOD'); sys.exit(1 if bad else 0)
