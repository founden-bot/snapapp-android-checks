"""Other makers' apps and pages, whose bars hide, shrink or stay while someone scrolls: the store build takes a long picture of
each, and every stop on the way has to be in it, pixel for pixel and in order. Pictures and stops come back in out/real."""
import os, re, sys, time
import numpy as np
from phone import *
# The test build is the same app, and keeps what the joining saw of every frame, to play a fault back.
ready('app.apk'); sh(f'run-as {P} mkdir -p files/record'); api = int(sh('getprop ro.build.version.sdk')); os.makedirs('out/real', exist_ok=True); Image.MAX_IMAGE_PIXELS = None
sh('echo "_ --disable-fre --no-first-run --no-default-browser-check --disable-notifications" > /data/local/tmp/chrome-command-line; am set-debug-app --persistent com.android.chrome; pm grant com.android.chrome android.permission.POST_NOTIFICATIONS')
web = lambda u: f'am start -f 0x10008000 -n com.android.chrome/com.google.android.apps.chrome.Main -a android.intent.action.VIEW -d "{u}"'
# Android's own Settings hide every other app's bar from Android 12 on.
CASES = ([('settings', 'am start -f 0x10008000 -a android.settings.SETTINGS', 4)] if api < 31 else []) + [('wikipedia', web('https://en.m.wikipedia.org/wiki/Amsterdam'), 12), ('github', web('https://github.com/torvalds/linux'), 12),
         ('news', web('https://news.ycombinator.com/'), 10), ('manual', web('https://developer.mozilla.org/en-US/docs/Web/HTML'), 12), ('chat', f'am start -f 0x10008000 -n {P}.test/im.snapapp.longscreenshot.page.PageActivity --ei messages 60', 3)]
w, h = map(int, re.findall(r'(\d+)x(\d+)', sh('wm size'))[-1]); edge, bad = 60, 0
def seen(im): a = np.asarray(im, dtype=np.int16)[:, :w - edge]; g = a.mean(2); return a, np.stack([c.mean(1) for c in np.array_split(g, 48, axis=1)], 1).astype(np.float32)
def place(part, whole):
    # Where the whole picture is most like this part of the screen.
    n = len(part); every = part[::4]; cost = np.array([np.abs(whole[y:y + n:4] - every).mean() for y in range(0, len(whole) - n)]); return int(cost.argmin())
for name, start, load in CASES:
    try:
        sh(f'am start -f 0x10008000 -n {P}/.MainActivity'); tap('Take a long screenshot'); tap('android:id/button1'); bar(); sh(start); time.sleep(load); tapbar(); time.sleep(1.2); stops = []
        for i in range(8):
            open(f'out/real/{name}-{i}.png', 'wb').write(screen()); stops.append(Image.open(f'out/real/{name}-{i}.png').convert('RGB'))
            if i < 7: sh(f'input swipe {w*3//4} {h*70//100} {w*3//4} {h*(40 - 4 * (i % 3))//100} 420'); time.sleep(1.6)
        tapbar(); find('Save', 40); tap('Save'); tap('Picture (PNG)'); time.sleep(5)
        file = sh('ls -t /sdcard/Pictures/SnapApp').split('\n')[0].strip(); adb('pull', f'/sdcard/Pictures/SnapApp/{file}', f'out/real/{name}.png')
        long, small = seen(Image.open(f'out/real/{name}.png').convert('RGB')); at, said = -1, []
        for i, one in enumerate(stops):
            a, b = h * 40 // 100, h * 66 // 100; stop, tiny = seen(one); y = place(tiny[a:b], small); off = int((np.abs(long[y:y + b - a] - stop[a:b]).max((1, 2)) > 12).sum())
            said.append(f'{y}:{off}' + ('!' if y < at - 2 or off > (b - a) // 20 else '')); at = max(at, y)
        fault = any('!' in x for x in said); bad += fault; print(f'REAL {name}: {long.shape[1]}x{long.shape[0]}', 'FAULT' if fault else 'right', ' '.join(said), flush=True)
    except SystemExit as e: bad += 1; print(f'REAL {name}: stopped, {e}', flush=True); sh(f'am force-stop {P}'); sh('input keyevent 3')
os.makedirs('out/record', exist_ok=True); adb('pull', f'/data/data/{P}/files/record/.', 'out/record'); print(os.listdir('out/record'))
crash = [l for l in adb('logcat', '-d').split('\n') if 'FATAL EXCEPTION' in l and P in l]; print('crashes', crash[:5]); sys.exit(1 if bad or crash else 0)
