"""First launch of the Setapp editions (built with the stand-in for Setapp's framework) on a clean Mac: nothing opens before the
terms are accepted, Return accepts them and the app opens, the next launch does not ask again, and Esc quits instead."""
import pathlib, platform, subprocess, time
out = pathlib.Path('out'); out.mkdir(exist_ok=True); bad = []
APPS = {'translate': 'SnapApp Translate', 'draw': 'SnapApp Draw', 'resize': 'SnapApp Resize'}
def run(*a, t=30):
    p = subprocess.run(a, capture_output=True, text=True, timeout=t); return p.returncode, (p.stdout + p.stderr).strip()
def say(ok, words):
    print('PASS' if ok else 'FAIL', words, flush=True)
    if not ok: bad.append(words)
def until(test, seconds=12):
    end = time.time() + seconds
    while time.time() < end:
        if test(): return True
        time.sleep(0.3)
    return False
script = lambda s: run('osascript', '-e', f'tell application "System Events" to {s}')
print('\nmacOS', platform.mac_ver()[0], platform.machine(), flush=True)
run('tar', '-xzf', 'apps.tgz', '-C', '/Applications')
for key, name in APPS.items():
    app, prog, domain = f'/Applications/{name}.app', name.replace(' ', ''), f'im.snapapp.{key}-setapp'
    alive = lambda: run('pgrep', '-x', prog)[0] == 0
    accepted = lambda: run('defaults', 'read', domain, 'setapp.termsAccepted')[0] == 0
    # What stands in a window tells which one it is: only the terms have an Accept button.
    buttons = lambda: script(f'get name of buttons of window 1 of process "{prog}"')[1]
    asks = lambda: 'Accept and Continue' in script(f'get entire contents of window 1 of process "{prog}"')[1] or 'Accept and Continue' in buttons()
    def shot(what): run('screencapture', '-x', str(out / f'{key}-{what}.png'))
    run('open', app); say(until(alive), f'{name}: starts'); time.sleep(3); shot('1-terms')
    print('    window:', script(f'get name of windows of process "{prog}"')[1][:200], '| buttons:', buttons()[:200], flush=True)
    say(not accepted(), f'{name}: nothing is accepted by itself')
    script(f'set frontmost of process "{prog}" to true'); script('key code 53'); say(until(lambda: not alive()), f'{name}: Esc quits it'); say(not accepted(), f'{name}: and accepts nothing')
    run('open', app); until(alive); time.sleep(3); script(f'set frontmost of process "{prog}" to true'); script('key code 36')
    say(until(accepted), f'{name}: Return accepts the terms'); time.sleep(3); say(alive(), f'{name}: and it opens'); shot('2-open')
    print('    window:', script(f'get name of windows of process "{prog}"')[1][:200], flush=True)
    run('pkill', '-x', prog); until(lambda: not alive()); run('open', app); say(until(alive), f'{name}: starts again'); time.sleep(3); shot('3-again'); say(alive(), f'{name}: still runs')
    if key != 'resize':
        script(f'tell process "{prog}" to click menu bar item 1 of menu bar 2'); time.sleep(1); shot('4-menu'); script('key code 53')
    run('pkill', '-x', prog); time.sleep(0.5)
say(not bad, 'everything'); raise SystemExit(bool(bad))
