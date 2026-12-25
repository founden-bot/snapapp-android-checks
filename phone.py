"""What the checks of the store build share: the phone, what is on its screen, and our bar on it."""
import atexit, io, re, subprocess, sys, time
from PIL import Image
P = 'im.snapapp.longscreenshot'
def adb(*a, raw=False):
    r = subprocess.run(['adb', *a], capture_output=True, timeout=90); return r.stdout if raw else r.stdout.decode(errors='replace')
sh = lambda c: adb('shell', c)
def find(what, wait=25):
    end = time.time() + wait
    while time.time() < end:
        sh('uiautomator dump /sdcard/w.xml'); x = sh('cat /sdcard/w.xml')
        for node in re.findall(r'<node [^>]*>', x):
            if f'text="{what}"' in node or f'resource-id="{what}"' in node or f'content-desc="{what}"' in node:
                a, b, c, d = map(int, re.search(r'bounds="\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]"', node).groups()); return (a + c) // 2, (b + d) // 2
        time.sleep(.4)
    shot('missing'); sys.exit(f'not on the screen: {what}')
def bar(wait=25):
    """The bar lies over other apps, where the screen reader of the test tools does not look: its blue button is found in the picture itself, from below."""
    end = time.time() + wait
    while time.time() < end:
        im = Image.open(io.BytesIO(screen())).convert('RGB'); px = im.load()
        for y in range(im.height - 1, im.height // 2, -6):
            run = 0
            for x in range(0, im.width, 4):
                r, g, b = px[x, y]; run = run + 4 if abs(r) < 6 and abs(g - 117) < 6 and abs(b - 222) < 6 else 0
                if run >= 90: return x - 45, y - 30
        time.sleep(.5)
    shot('missing'); sys.exit('the bar is not on the screen')
def tapbar(): x, y = bar(); sh(f'input tap {x} {y}')
def tap(what, wait=25): x, y = find(what, wait); sh(f'input tap {x} {y}')
def screen():
    """The picture of the screen. An older Android now and then answers with nothing or with a warning before the picture."""
    for _ in range(8):
        data = adb('exec-out', 'screencap', '-p', raw=True); at = data.find(b'\x89PNG')
        if at >= 0 and data.rstrip()[-8:-4] == b'IEND': return data[at:]
        time.sleep(.5)
    sys.exit('no picture of the screen')
def shot(name): open(f'out/release-{name}.png', 'wb').write(screen())
atexit.register(lambda: open('out/release-logcat.txt', 'wb').write(adb('logcat', '-d', raw=True)))
def ready(build='release.apk'):
    sh('logcat -c')
    print(adb('uninstall', P).strip(), adb('install', '-r', build).strip())
    sh('settings put system firebase.test.lab true'); sh(f'appops set {P} SYSTEM_ALERT_WINDOW allow'); sh('input keyevent 224'); sh('wm dismiss-keyguard')
