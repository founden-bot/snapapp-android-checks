#!/usr/bin/env python3
"""The released app in its sandbox on a clean Mac: its own checks, then Publisher files opened as Finder opens them, searched and
saved with real keys.  walk.py <SnapApp PUB Opener.app>"""
import plistlib, subprocess, sys, time, urllib.request, zipfile
from pathlib import Path
OUT = Path('out'); OUT.mkdir(exist_ok=True); APP = Path(sys.argv[1]).resolve(); PROGRAM = APP / 'Contents/MacOS/SnapAppPub'; bad = 0
def sh(*a, t=60):
    try: r = subprocess.run([str(x) for x in a], capture_output=True, text=True, timeout=t); return (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired: return 'TOOK TOO LONG'
def check(what, held, more=''):
    global bad; bad += not held; print('PASS' if held else 'FAIL', what, more, flush=True)
print('macOS', sh('sw_vers', '-productVersion'), sh('uname', '-m'), flush=True)
rights = plistlib.loads(subprocess.run(['codesign', '-d', '--entitlements', '-', '--xml', str(APP)], capture_output=True).stdout); print(rights)
def own_checks(app, label):
    try: r = subprocess.run([str(app / 'Contents/MacOS/SnapAppPub'), '--self-test', '-AppleLanguages', '(en)'], capture_output=True, text=True, timeout=150, env={'PUB_DEBUG': '1', 'PATH': '/usr/bin:/bin'}); said, code = r.stdout + r.stderr, r.returncode
    except subprocess.TimeoutExpired as e: said, code = str(e.stdout)[-600:], -1
    print('\n'.join(said.splitlines()[-8:]), flush=True); return code == 0
check('its own checks in the sandbox', own_checks(APP, 'as built'))
# The same with one right less, to know whether the app needs it.
less = {k: v for k, v in rights.items() if 'network' not in k}
if less != rights:
    twin = Path('twin') / APP.name; sh('ditto', APP, twin); Path('less.plist').write_bytes(plistlib.dumps(less)); print(sh('codesign', '--force', '--sign', '-', '--options', 'runtime', '--entitlements', 'less.plist', twin))
    print('WITHOUT THE NETWORK RIGHT:', 'works' if own_checks(twin, 'less') else 'does not work', flush=True); sh('rm', '-rf', 'twin')
r = subprocess.run(['swiftc', '-O', '-o', 'keys', 'keys.swift'], capture_output=True, text=True); print('keys built', r.returncode, r.stderr[-900:], flush=True)
docs = Path.home() / 'Documents'; old = docs / 'Old newsletters'; old.mkdir(parents=True, exist_ok=True)
for n in ('SampleNewsletter', 'SampleBrochure', 'Sample4', 'Sample2_2010'):
    (old / f'{n}.pub').write_bytes(urllib.request.urlopen(f'https://raw.githubusercontent.com/apache/poi/trunk/test-data/publisher/{n}.pub', timeout=30).read())
print(sh('open', '-a', APP, old / 'SampleNewsletter.pub')); time.sleep(9)
sh('./keys', 'app', 'shot:1-one', 'cmd:=', 'cmd:=', 'wait:1', 'shot:2-zoomed', 'cmd:0', 'cmd:f', 'text:award', 'return', 'wait:1', 'shot:3-found')
print(sh('./keys', 'app', 'cmd:s', 'wait:2.5', 'shot:4-panel', 'cmd:G', 'wait:1.2', f'text:{docs}', 'wait:1', 'return', 'wait:1.5', 'return', 'wait:2.5', 'shot:5-saved'))
pdf = docs / 'SampleNewsletter.pdf'; check('Command-S saves the PDF where the person says', pdf.exists() and pdf.read_bytes()[:5] == b'%PDF-', f'{pdf.stat().st_size if pdf.exists() else [p.name for p in docs.iterdir()]}')
sh('./keys', 'cmd:e', 'wait:2.5', 'return', 'wait:3'); deck = docs / 'SampleNewsletter.pptx'; check('Command-E saves the PowerPoint file', deck.exists() and zipfile.is_zipfile(deck) and len([n for n in zipfile.ZipFile(deck).namelist() if n.startswith('ppt/slides/slide')]) == 4, f'{deck.stat().st_size if deck.exists() else [p.name for p in docs.iterdir()]}')
print(sh('open', '-a', APP, old)); time.sleep(8); sh('./keys', 'shot:6-folder')
sh('pkill', '-x', 'SnapAppPub')
print('ALL GOOD' if not bad else f'{bad} NOT GOOD'); sys.exit(1 if bad else 0)
