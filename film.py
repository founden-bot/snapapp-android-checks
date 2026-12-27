#!/usr/bin/env python3
"""The released app worked by a real mouse and real keys over a full-screen show, filmed.  film.py <program inside the .app>"""
import subprocess, sys, time, os
from pathlib import Path
OUT = Path('out'); OUT.mkdir(exist_ok=True)
t = time.time(); r = subprocess.run(['swiftc', '-O', '-o', 'driver', 'driver.swift'], capture_output=True, text=True); print('driver built', r.returncode, round(time.time() - t), 's', r.stderr[-1500:], flush=True)
if r.returncode: sys.exit(1)
print(subprocess.run(['./driver', '--display'], capture_output=True, text=True).stdout, flush=True); time.sleep(3)
app = subprocess.Popen([sys.argv[1], '-welcomed', '1', '-pointer', 'laser', '-AppleLanguages', '(en)'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(3)
driver = subprocess.Popen(['./driver', '6'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); time.sleep(2.5)
film = subprocess.Popen(['screencapture', '-v', '-C', '-V', '42', '-x', str(OUT / 'film.mov')], stdin=subprocess.DEVNULL); began = time.time()
said = driver.stdout.read(); code = driver.wait(90); print(said, flush=True)
started = [float(l.split()[1]) for l in said.splitlines() if l.startswith('START ')]
if started: print(f'the first move is {started[0] - began:.2f} s after the camera was asked to run', flush=True)
try: film.wait(60)
except subprocess.TimeoutExpired: film.kill()
app.terminate(); f = OUT / 'film.mov'; print('film', f.stat().st_size if f.exists() else 'missing', flush=True)
sys.exit(code or (0 if f.exists() else 1))
