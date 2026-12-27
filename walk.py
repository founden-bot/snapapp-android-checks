#!/usr/bin/env python3
"""The released app on a clean Mac: its first start, a language macOS downloads, a game translated live, words copied, then filmed.  walk.py <SnapApp Translate.app>"""
import os, plistlib, subprocess, sys, time, datetime
from pathlib import Path
OUT = Path('out'); OUT.mkdir(exist_ok=True); APP = Path(sys.argv[1]).resolve(); PROGRAM = APP / 'Contents/MacOS/SnapAppTranslate'; ID = 'im.snapapp.translate'; bad = 0
def sh(*a, t=60):
    try: r = subprocess.run([str(x) for x in a], capture_output=True, text=True, timeout=t); return (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired: return f'TIMEOUT {a[0]}'
def check(what, held, more=''):
    global bad; bad += not held; print('PASS' if held else 'FAIL', what, more, flush=True)
print('macOS', sh('sw_vers', '-productVersion'), sh('uname', '-m'), flush=True)
t = time.time(); r = subprocess.run(['swiftc', '-O', '-o', 'driver', 'driver.swift'], capture_output=True, text=True); print('driver built', r.returncode, round(time.time() - t), 's', r.stderr[-2500:], flush=True)
if r.returncode: sys.exit(1)
print(sh('./driver', '--display'), flush=True); time.sleep(2)
# What the person allows once in macOS's own window and System Settings, set here because no one is there to press it.
db = '/Library/Application Support/com.apple.TCC/TCC.db'
print('allow', sh('sudo', 'sqlite3', db, f"INSERT OR REPLACE INTO access (service,client,client_type,auth_value,auth_reason,auth_version,csreq,policy_id,indirect_object_identifier_type,indirect_object_identifier,indirect_object_code_identity,flags,last_modified) VALUES ('kTCCServiceScreenCapture','{ID}',0,2,4,1,NULL,NULL,0,'UNUSED',NULL,0,{int(time.time())});"), flush=True)
g = Path.home() / 'Library/Group Containers/group.com.apple.replayd'; g.mkdir(parents=True, exist_ok=True); f = g / 'ScreenCaptureApprovals.plist'
late = datetime.datetime(2099, 1, 1); held = plistlib.loads(f.read_bytes()) if f.exists() else {}
for name in (str(PROGRAM), ID, 'com.apple.screencapture', '/bin/bash'): held[name] = late if '26' not in sh('sw_vers', '-productVersion')[:2] else {'kScreenCaptureApprovalLastAlerted': late, 'kScreenCaptureApprovalLastUsed': late, 'kScreenCaptureAlertableUsageCount': 1, 'kScreenCapturePrivacyHintDate': late, 'kScreenCapturePrivacyHintPolicy': 315360000}
f.write_bytes(plistlib.dumps(held)); sh('sudo', 'killall', '-9', 'tccd', 'replayd')
def start(): p = subprocess.Popen([str(PROGRAM), '-AppleLanguages', '(en)', '-AppleLocale', 'en_US'], stdout=subprocess.DEVNULL, stderr=open(OUT / 'app.log', 'a')); time.sleep(5); return p
app = start(); sh('screencapture', '-x', OUT / '1-first-start.png'); print(sh('./driver', '--see')[:900], flush=True)
r = subprocess.run(['./driver', 'first', '1'], capture_output=True, text=True, timeout=330); print(r.stdout, r.stderr[-600:], flush=True); check('the first use', r.returncode == 0); app.terminate(); time.sleep(1.5)
app = start(); r = subprocess.run(['./driver', 'check', '1'], capture_output=True, text=True, timeout=240); print(r.stdout, r.stderr[-800:], flush=True); check('the walk', r.returncode == 0)
sh('screencapture', '-x', OUT / '10-after.png')
driver = subprocess.Popen(['./driver', 'film', '6'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); time.sleep(2.5)
film = subprocess.Popen(['screencapture', '-v', '-C', '-V', '56', '-x', str(OUT / 'film.mov')], stdin=subprocess.DEVNULL); began = time.time()
said = driver.stdout.read(); driver.wait(120); print(said, flush=True)
started = [float(l.split()[1]) for l in said.splitlines() if l.startswith('START ')]
if started: print(f'the first move is {started[0] - began:.2f} s after the camera was asked to run', flush=True)
try: film.wait(45)
except subprocess.TimeoutExpired: film.kill()
app.terminate(); m = OUT / 'film.mov'; print('film', m.stat().st_size if m.exists() else 'missing', flush=True)
r = subprocess.run([str(PROGRAM), '--self-test', '-AppleLanguages', '(en)'], capture_output=True, text=True, timeout=120); print('\n'.join((r.stdout + r.stderr).splitlines()[-6:])); check('its own checks', r.returncode == 0)
print('ALL GOOD' if not bad else f'{bad} NOT GOOD'); sys.exit(1 if bad else 0)
