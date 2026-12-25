#!/usr/bin/env python3
"""The first minute with the SnapApp download on a fresh Mac, as a person has it: open the disk image, open the app in it,
answer its question, and look where it ended up.  walk.py <image.dmg> move|later   (pictures and log in out/)"""
import os, subprocess, sys, time, json
from pathlib import Path
DMG, ANSWER, MARK = Path(sys.argv[1]).resolve(), sys.argv[2], (sys.argv[3:] or ['0083'])[0]  # 0083: fresh from a browser; 00c3: approved already (a build Apple has not notarized yet)
OUT = Path('out'); OUT.mkdir(exist_ok=True); APP = Path('/Applications/SnapApp.app'); VOL = Path('/Volumes/SnapApp')
checks, shot = [], [0]
def sh(*a, t=40):
    try: r = subprocess.run([str(x) for x in a], capture_output=True, text=True, timeout=t); return r.returncode, (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired: return 124, 'timed out'
def osa(s, t=40): return sh('osascript', '-e', s, t=t)
def look(name): shot[0] += 1; sh('screencapture', '-x', OUT / f'{shot[0]:02}-{name}.png')
def check(what, held, more=''): checks.append(bool(held)); print('PASS' if held else 'FAIL', what, more, flush=True)
def wait(f, s=20, every=0.5):
    end = time.time() + s
    while time.time() < end:
        v = f()
        if v: return v
        time.sleep(every)
    return f()
def running(): return [l.split(None, 1) for l in sh('ps', '-axo', 'pid=,command=')[1].splitlines() if 'SnapApp.app/Contents/MacOS/SnapApp' in l]
def windows():
    c, o = osa('''tell application "System Events"
set found to ""
repeat with p in (every process whose name is "SnapApp")
repeat with w in windows of p
set found to found & (unix id of p) & "|" & (name of w) & "|" & (subrole of w) & "|"
repeat with b in (buttons of w)
set found to found & (name of b) & ","
end repeat
set found to found & linefeed
end repeat
end repeat
return found
end tell'''); return o
def press(name, at=None):
    """Presses a button of the app's window by its name, or, inside the welcome window (its content has no names a script can
    read), where the mouse would: at = right and down from the window's corner."""
    how = f'''set p to position of window 1
click at {{(item 1 of p) + {at[0]}, (item 2 of p) + {at[1]}}}''' if at else f'click button "{name}" of window 1'
    return osa(f'''tell application "System Events" to tell (first process whose name is "SnapApp")
set frontmost to true
{how}
end tell''')
def allow():
    """macOS's own 'downloaded from the internet' question, answered as a person does."""
    for p in ('CoreServicesUIAgent', 'UserNotificationCenter'):
        c, o = osa(f'''tell application "System Events" to tell process "{p}"
if (count of windows) is 0 then return "none"
set t to ""
repeat with s in (static texts of window 1)
set t to t & (value of s) & " "
end repeat
repeat with b in buttons of window 1
if name of b is "Open" then
click b
return "opened: " & t
end if
end repeat
return "other: " & t
end tell''')
        if c == 0 and o != 'none': return o
def open_from_image():
    osa('tell application "Finder" to open POSIX file "/Volumes/SnapApp/SnapApp.app"')
    for _ in range(25):
        said = allow()
        if said: print('macOS asked:', said, flush=True); time.sleep(2)
        if running() and windows().strip(): break
        time.sleep(1)
print('macOS', sh('sw_vers', '-productVersion')[1], '| Gatekeeper', sh('spctl', '--status')[1], flush=True)
sh('xattr', '-w', 'com.apple.quarantine', f'{MARK};{int(time.time()):x};Safari;11111111-2222-3333-4444-555555555555', DMG)
print(sh('open', DMG)); wait(VOL.exists); time.sleep(4); look('image')
check('the disk image shows the app and the Applications folder', (VOL / 'SnapApp.app').exists() and (VOL / 'Applications').is_symlink())
open_from_image(); r = wait(running, 25); print('running', r); check('the app opens from the disk image', r); time.sleep(5); look('question')
w = windows(); print('windows:', w)
if 'Move to Applications' not in w: check('it offers to move', False)
else:
    check('it offers to move', True)
    if ANSWER == 'later':
        print('Not now:', press('Not now')); time.sleep(5); look('welcome')
        check('it stays open where it is', running()); check('nothing was installed', not APP.exists())
    print('Move:', press('Move to Applications', (360, 345) if ANSWER == 'later' else None))
    check('the app is in Applications', wait(APP.exists, 25)); time.sleep(9); look('moved')
    if not APP.exists(): print(windows()); print('NOT ALL HELD'); sys.exit(1)
    r = running(); print('running', r)
    check('one copy runs, from Applications', len(r) == 1 and r[0][1].startswith(str(APP)))
    check('it is whole', sh('codesign', '--verify', '--deep', '--strict', APP)[0] == 0)
    check('macOS no longer treats it as a download', 'com.apple.quarantine' not in sh('xattr', '-r', APP)[1])
    check('the disk image is ejected', wait(lambda: not VOL.exists(), 15))
    w = windows(); print('windows:', w); check('it does not ask again', 'Not now' not in w and w.strip())
    check('nothing is left half done', sorted(x for x in os.listdir('/Applications') if 'SnapApp' in x) == ['SnapApp.app'], [x for x in os.listdir('/Applications') if 'SnapApp' in x])
    # The old download, opened once more a day later.
    first = r[0][0] if r else None
    sh('open', DMG); wait(VOL.exists); time.sleep(2); open_from_image(); time.sleep(8); look('again')
    r = running(); print('running', r); check('the old download only brings the installed one forward', len(r) == 1 and r[0][1].startswith(str(APP)))
    sh('pkill', '-x', 'SnapApp'); time.sleep(2); sh('open', APP); r = wait(running, 15); time.sleep(4); look('next-day')
    print('running', r); check('it opens from Applications the next time', r and r[0][1].startswith(str(APP)))
print(sh('log', 'show', '--last', '4m', '--style', 'compact', '--predicate', 'process == "SnapApp" AND (eventMessage CONTAINS "Applications" OR eventMessage CONTAINS "Ejecting")', t=60)[1][-1500:])
print('ALL HELD' if all(checks) else 'NOT ALL HELD', len(checks)); sys.exit(0 if all(checks) else 1)
