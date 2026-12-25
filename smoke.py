"""The very build that goes to the store, used from outside like a person would: from its first page to the saved picture, whose
rows are then read back. Runs on the test machine next to a booted phone."""
import sys, time, re
from phone import *
ready()
w, h = map(int, re.findall(r'(\d+)x(\d+)', sh('wm size'))[-1]); dense = int(re.findall(r'(\d+)', sh('wm density'))[-1]) / 160
sh('settings put secure immersive_mode_confirmations confirmed')
# First a snip, as a stranger makes one: the round button over a page, a drag, Save. The saved picture is the page to the pixel.
def button(): sh(f'input tap {int(w - 30 * dense)} {int(h * .42 + 26 * dense)}')
def newest(to): file = sh('ls -t /sdcard/Pictures/SnapApp').split('\n')[0].strip(); adb('pull', f'/sdcard/Pictures/SnapApp/{file}', f'out/{to}.png'); return Image.open(f'out/{to}.png').convert('RGB')
sh(f'am start -n {P}/.MainActivity'); tap('Start snipping'); tap('android:id/button1'); time.sleep(2)
sh(f'am start -f 0x10008000 -n {P}.test/im.snapapp.longscreenshot.page.PageActivity --ei messages 60'); find('Weekend trip'); time.sleep(7); shot('button'); page = Image.open('out/release-button.png').convert('RGB')
button(); find(f'{P}:id/snip_rect'); time.sleep(.5); x0, y0, x1, y1 = 2, h * 3 // 10, w * 7 // 10, h // 2; sh(f'input swipe {x0} {y0} {x1} {y1} 700'); find(f'{P}:id/snip_save'); shot('snip'); tap(f'{P}:id/snip_save'); time.sleep(4)
snip = newest('release-snip'); near = [(dx, dy) for dx in range(-5, 6) for dy in range(-5, 6) if x0 + dx >= 0 and page.crop((x0 + dx, y0 + dy, x0 + dx + snip.width, y0 + dy + snip.height)).tobytes() == snip.tobytes()]
print('store build, snip', snip.size, 'the page to the pixel at', near[:1]); snipped = bool(near) and abs(snip.width - (x1 - x0)) < 12 and abs(snip.height - (y1 - y0)) < 12
# Its words, read by Google's reader as it is after the store build was made small, and then what the clipboard holds.
def copies(words, name):
    sh(f'am start -f 0x10008000 -n {P}.test/im.snapapp.longscreenshot.page.PageActivity --esa lines "{",".join(words)}"'); find('Weekend trip'); time.sleep(3)
    button(); find(f'{P}:id/snip_rect'); time.sleep(.5); sh(f'input swipe 4 {h * 9 // 100} {w - 6} {h // 2} 700'); find(f'{P}:id/snip_text'); shot(name); tap(f'{P}:id/snip_text'); time.sleep(9)
    sh(f'am start -f 0x10008000 -n {P}.test/im.snapapp.longscreenshot.page.ClipActivity'); time.sleep(3); sh('uiautomator dump /sdcard/w.xml'); held = re.findall(r'text="(Clipboard: [^"]*)"', sh('cat /sdcard/w.xml')); shot(name + '-copied')
    print('store build,', held); return bool(held) and all(line in held[0] for line in words)
copied = copies(['The train leaves at nine', 'Bring bread and cheese', 'See you at the station'], 'text')
# Another of the readers inside the app, on phones that can give one app a language of its own.
if int(sh('getprop ro.build.version.sdk')) >= 33:
    sh(f'cmd locale set-app-locales {P} --locales ja-JP'); time.sleep(3); copied = copies(['電車は九時に出ます', '駅で会いましょう'], 'text-ja') and copied; sh(f'cmd locale set-app-locales {P} --locales en-US'); time.sleep(3)
sh(f'am start -n {P}/.MainActivity'); tap('Stop snipping'); find('Start snipping'); shot('home')
sh(f'am start -n {P}/.MainActivity'); tap('Take a long screenshot'); tap('android:id/button1'); bar()
# A page of its own: an earlier test can leave one open that forbids screenshots.
sh(f'am start -f 0x10008000 -n {P}.test/im.snapapp.longscreenshot.page.PageActivity --ei messages 60'); find('Weekend trip'); time.sleep(1); tapbar(); time.sleep(1.5); shot('started')
for _ in range(18): sh(f'input swipe {w*3//4} {h*7//10} {w*3//4} {h*35//100} 450')
time.sleep(1); shot('scrolled'); tapbar(); time.sleep(2); shot('done'); find('Save', 40); shot('editor'); tap('Save'); tap('Picture (PNG)'); time.sleep(6); shot('saved')
file = sh('ls -t /sdcard/Pictures/SnapApp').split('\n')[0].strip(); adb('pull', f'/sdcard/Pictures/SnapApp/{file}', 'out/release-long.png')
Image.MAX_IMAGE_PIXELS = None
im = Image.open('out/release-long.png').convert('L'); px = im.load(); rows = []
for y in range(im.height):
    v = [px[24 + b * 12 + 6, y] for b in range(14)]
    if any(40 <= g <= 215 for g in v) or v[0] >= 40 or v[13] <= 215: rows.append(None)
    else: rows.append(sum(1 << (b - 1) for b in range(1, 13) if v[b] < 40))
coded = [r for r in rows if r is not None]; wrong = []; last, run = coded[0], 0
for r in coded:
    if r == last: run += 1
    else:
        if r != last + 1 or (run != 24 and last != coded[0]): wrong.append((last, run, r))
        last, run = r, 1
print(f'store build: {im.width}x{im.height}, page rows {coded[0]}..{coded[-1]}, wrong {wrong[:5]}')
crash = [l for l in adb('logcat', '-d').split('\n') if 'FATAL EXCEPTION' in l or 'UnsatisfiedLink' in l]; print('crashes', crash[:5])
sys.exit(0 if snipped and copied and not wrong and not crash and coded[0] == 0 else 1)
