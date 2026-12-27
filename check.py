"""Installs SnapApp Translate, Draw, Resize and Paint on a clean Mac through Homebrew, with the mark a browser leaves on a
download, and says what macOS asks at the first opening, whether each app then runs, and what is on the screen."""
import pathlib, platform, subprocess, time
out = pathlib.Path('out'); out.mkdir(exist_ok=True); bad = []
APPS = {'translate': 'SnapApp Translate', 'draw': 'SnapApp Draw', 'resize': 'SnapApp Resize', 'paint': 'SnapApp Paint'}


def run(*a, t=90):
    p = subprocess.run(a, capture_output=True, text=True, timeout=t); return p.returncode, (p.stdout + p.stderr).strip()


def say(ok, words):
    print('PASS' if ok else 'FAIL', words, flush=True)
    if not ok: bad.append(words)


print('\nmacOS', platform.mac_ver()[0], platform.machine(), flush=True)
run('brew', 'tap', 'founden-bot/tap', t=200)
for key, name in APPS.items():
    code, text = run('brew', 'install', '--cask', f'founden-bot/tap/snapapp-{key}', t=200)
    say(code == 0, f'{name}: installed by Homebrew' + ('' if code == 0 else ' ' + text[-300:]))
    app = f'/Applications/{name}.app'
    run('xattr', '-w', 'com.apple.quarantine', '0083;00000000;Safari;', app)
    code, text = run('spctl', '-a', '-vv', app); say(code == 0 and 'Notarized Developer ID' in text, f'{name}: macOS accepts it')
    run('xattr', '-d', 'com.apple.quarantine', app)
    print('    version', run('defaults', 'read', f'{app}/Contents/Info', 'CFBundleShortVersionString')[1], run('defaults', 'read', f'{app}/Contents/Info', 'CFBundleVersion')[1], flush=True)
    subprocess.Popen(['open', app]); time.sleep(9)
    program = f'{app}/Contents/MacOS/{name.replace(" ", "")}'
    alive = run('pgrep', '-f', program)[1]
    say(bool(alive), f'{name}: runs after opening')
    run('screencapture', '-x', str(out / f'{key}.png'))
    if alive: run('kill', *alive.split()); time.sleep(1)
# macOS asks once "are you sure you want to open it?"; left unanswered it blocks that app, so this picture comes last.
run('xattr', '-w', 'com.apple.quarantine', '0083;00000000;Safari;', app)
asked = subprocess.Popen(['open', app]); time.sleep(12); run('screencapture', '-x', str(out / 'first-open.png')); asked.kill()
say(not bad, 'everything')
raise SystemExit(bool(bad))
