import subprocess,os,time,pathlib,sys,plistlib
from pathlib import Path
assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('RUNNER_OS')=='macOS'
out=Path('out');out.mkdir(exist_ok=True)
def sh(*args):return subprocess.run([str(x) for x in args],capture_output=True,text=True,timeout=40)
def osa(s):
    r=sh('osascript','-e',s)
    return (r.stdout+r.stderr).strip()
def shot(name):
    sh('screencapture','-x',out/(name+'.png'))
    print('SCREEN:',name,osa('''tell application "System Events"
set found to ""
repeat with p in (every process whose visible is true)
set found to found & (name of p) & ":" & (count of windows of p) & " "
end repeat
return found
end tell'''))
def make(name):
    app=Path(name+'.app/Contents'); (app/'MacOS').mkdir(parents=True,exist_ok=True)
    (app/'Info.plist').write_bytes(plistlib.dumps(dict(CFBundleExecutable=name,CFBundleIdentifier='im.snapapp.fixture.'+name,CFBundleName=name,CFBundlePackageType='APPL',CFBundleVersion='1')))
    (app/'MacOS'/name).write_bytes(Path('Fixture').read_bytes());(app/'MacOS'/name).chmod(0o755)
    sh('codesign','-sf','-',app.parent)
    return app.parent
print('TEST: uptime',sh('uptime').stdout.strip())
t_boot = time.monotonic()
while os.getloadavg()[0] > 12 and time.monotonic() - t_boot < 45:
    time.sleep(3)
print('TEST: post-warmup uptime', sh('uptime').stdout.strip())
print('TEST:',sh('sw_vers','-productVersion').stdout)
subprocess.run(['swiftc','-target',sh('uname','-m').stdout.strip()+'-apple-macosx14.0','Fixture.swift','-o','Fixture'],check=True)
target=make('Receipt')
sh('open',target);time.sleep(2)
def rect(proc):
    return osa(f'tell application "System Events" to tell process "{proc}" to return {{position of window 1,size of window 1}}')
bounds=rect("Receipt");print('TARGET:',bounds)
x,y,w,h=[int(a) for a in bounds.split(', ')]
def click(x,y):print("TEST: click",x,y,osa(f'tell application "System Events" to click at {{{x},{y}}}'))
def key(n):print('TEST: key',n,osa(f'tell application "System Events" to key code {n}'))
def see(name):
    shot(name)
    data=sh('./Fixture','windows').stdout
    (out/(name+'.txt')).write_text(data)
    print('TEST: visible picker', 'SharedContentPicker' in data)
def ax(name):
    (out/(name+'-ax.txt')).write_text(osa('''tell application "System Events"
set found to ""
repeat with p in (every process)
try
if (count of windows of p) > 0 then
set found to found & name of p & " " & (count of windows of p) & linefeed
repeat with w in (windows of p)
set found to found & (name of w) & " " & (position of w) & " " & (size of w) & linefeed
if name of p is not "Finder" then
set found to found & (entire contents of w as list) & linefeed
end if
end repeat
end if
end try
end repeat
return found
end tell'''))
import shutil,hashlib
app=Path('/Applications/SnapApp.app')
bin=app/'Contents/MacOS/SnapApp'
pictures=Path.home()/'Pictures/SnapApp'
def check(desc,ok):
    print("CHECK",desc,"PASS" if ok else "FAIL")
    if not ok:
        print('TEST: procs', sh('pgrep', '-fl', 'SnapApp').stdout.strip())
        sh('/usr/bin/sample', 'SnapApp', '1', '-file', out/'failure-sample.txt')
        sh('/usr/bin/sample', 'ControlCenter', '1', '-file', out/'cc-sample.txt')
        rp_log = sh('/usr/bin/log','show','--last','2m','--style','compact','--predicate','process == "ControlCenter" OR process CONTAINS "Picker" OR process == "replayd" OR subsystem CONTAINS "ScreenCapture" OR subsystem CONTAINS "Sharing"').stdout
        (out/'macos-log.txt').write_text(rp_log[-120000:])
        interesting = [l for l in rp_log.splitlines() if any(k in l.lower() for k in ('picker','sharing','snapapp','replay','screen','present','reject','fail','error','deny','window','client','action='))]
        print('TEST: cc/rp lines:', len(interesting))
        print('\n'.join(interesting[-60:]))
        see('failure');ax('failure')
        raise AssertionError(desc)
def access():
    path=(out/('access-'+str(time.time_ns())+'.txt')).resolve()
    r=sh('open','-g','-n','-W','--stdout',path,app,'--args','--diagnostics')
    result=path.read_text() if path.exists() else r.stderr
    print('TEST:',result[:94])
    return 'screenCaptureAuthorized=false' in result
def press(n,mods='command down'):
    cmd=f'key code {n} using {{{mods}}}'
    print('TEST:',cmd,osa('tell application "System Events" to '+cmd))
def snaps():return list(pictures.glob('*.png'))
def activate():
    print('TEST: activate',osa('tell application "SnapApp" to activate'))
    time.sleep(.8)
def seePicker():
    start = time.monotonic()
    time.sleep(1)
    sh('./Fixture','hover',x+w//2,y+h//2)
    i = 0
    while time.monotonic()-start<88:
        i+=1
        if i in (3,10,20,35):
            see("picking-"+str(i))
            sh('./Fixture','hover',x+w//2+14,y+h//2)
            sh('./Fixture','hover',x+w//2,y+h//2)
        if 'SharedContentPickerDisplayControls' in sh('./Fixture','windows').stdout:
            print("TEST: system picker visible after",round(time.monotonic()-start,1),"s")
            time.sleep(1.0)
            return
        time.sleep(1.3)
    see('timeout')
    check('macOS presented picker',False)
def picker():
    activate();press(45,'command down, shift down, option down');seePicker()
def choose():
    sh('./Fixture','target',x+w//2,y+h//2)
def awaitEditor(name, expected=None):
    t = time.monotonic()
    sampled=False
    while time.monotonic()-t<65:
        has=any('.png' in line and line.startswith('SnapApp ') for line in sh('./Fixture','windows').stdout.splitlines()) and (expected is None or len(snaps())==expected)
        if has:
            print("TEST: "+name+" appeared after",round(time.monotonic()-t,1),"s")
            time.sleep(1.3);see(name);return
        if not sampled and time.monotonic()-t>9:
            sampled=True
            sh('/usr/bin/sample','SnapApp','1','-file',out/(name+'Process.txt'))
        time.sleep(1.1)
    see(name)
    check('editor',False)
def buttons():
    return osa('''tell application "System Events"
set found to ""
repeat with p in (every process)
try
repeat with w in (windows of p)
set found to found & name of p & " " & name of w & " "
repeat with b in (buttons of w)
set found to found & name of b & ","
end repeat
repeat with s in (sheets of w)
repeat with b in buttons of s
set found to found & name of b & ","
end repeat
end repeat
set found to found & linefeed
end repeat
end try
end repeat
return found
end tell''')
print('TEST: zip',hashlib.sha256(Path('SnapApp.zip').read_bytes()).hexdigest())
subprocess.run(['ditto','-x','-k','SnapApp.zip','/Applications'],check=True)
subprocess.run(['codesign','--verify','--deep','--strict',app],check=True)
check('clean',access() and len(snaps())==0)
sh('open','--stderr',str((out/'app.txt').resolve()),app)
time.sleep(5)
see('welcome')
desk=Path.home()/'Desktop'
prev=set(desk.glob('*.png'))
press(21,'shift down, command down')
time.sleep(2);key(49);time.sleep(1.7)
sh('./Fixture','hover',x+w//2,y+h//2)
sh('./Fixture','target',x+w//2,y+h//2)
end=time.monotonic()+14
files=set(desk.glob('*.png'))-prev
while not files and time.monotonic()<end:
    time.sleep(.8)
    files=set(desk.glob('*.png'))-prev
check('macOS Shift Command 4 then Space saved a file',len(files)==1)
file=files.pop()
shutil.copy(file,out/'receipt.png')
before=hashlib.sha256(file.read_bytes()).digest()
sh('open','-a','SnapApp',file)
awaitEditor('imported')
check('import with access off',len(snaps())==1)
press(13);time.sleep(2)
check('original unchanged',hashlib.sha256(file.read_bytes()).digest()==before)
picker()
see('chooser')
key(53)
time.sleep(4)
check('Escape produced no file',len(snaps())==1)
if 'Cancel' in buttons(): key(53);time.sleep(2)
picker();choose();awaitEditor('editor')
check('one file',len(snaps())==2)
f=max(snaps(),key=lambda i:i.stat().st_mtime_ns)
shutil.copy(f,out/'selected.png')
info=sh('./Fixture','sample',f).stdout.strip()
print('TEST: selected size and RGB',info)
W,H,r,g,b,a=map(float,info.split())
check('selected window only',W in (w,w*2) and H==h*(W/w) and g>.5 and r<.25 and b<.6 and a>.9)
check('editor', '.png' in (out/'editor.txt').read_text())
ex,ey,ew,eh=map(int,rect("SnapApp").split(', '))
key(11);time.sleep(1)
shot("before-drag")
drag=sh('./Fixture','drag',ex,ey,ew,eh)
print("TEST: target",drag.returncode,drag.stdout)
check("located receipt",drag.returncode==0)
time.sleep(1);see('redact')
press(8);time.sleep(2)
print('TEST: copied pixels', sh('./Fixture','paste').stdout)
tries=sh('defaults','read','co.founden.nativesnippingtool','pro.tries.redact').stdout.strip()
check('Pro redaction used and copied',tries=='1' and (out/'pasted.png').exists())
covered=sh('./Fixture','covered',out/'pasted.png')
print("TEST: masked digits and intact label, pixels",covered.stdout.strip())
check('clipboard has a solid cover over the amount',covered.returncode==0)
activate();press(45)
deny=''
t_perm=time.monotonic()
while time.monotonic()-t_perm<65:
    deny=osa('''tell application "System Events"
repeat with p in (every process whose bundle identifier is "com.apple.accessibility.universalAccessAuthWarn")
if exists button "Deny" of window 1 of p then
click button "Deny" of window 1 of p
return "denied"
end if
end repeat
end tell''')
    if deny=='denied':
        print('TEST: denied after',round(time.monotonic()-t_perm,1),'s')
        break
    time.sleep(1.0)
see('permission')
print('TEST: denial',deny)
check('denied wider permission',deny=='denied')
s=''
t_rec=time.monotonic()
while time.monotonic()-t_rec<25:
    s=osa('''tell application "System Events" to tell process "SnapApp"
repeat with w in windows
if exists button "Capture a window" of sheet 1 of w then
click button "Capture a window" of sheet 1 of w
return "sheet"
end if
if exists button "Capture a window" of w then
click button "Capture a window" of w
return "dialog"
end if
end repeat
end tell''')
    if s in ('sheet','dialog'):
        print('TEST: recovery after',round(time.monotonic()-t_rec,1),'s')
        break
    time.sleep(1.0)
see('after-denial')
print('TEST: recovery',s)
check('recovery button found',s in ('sheet','dialog'))
seePicker();see('second-picker')
choose();awaitEditor('recovered', 3)
check('recovered after refusing screen access',len(snaps())==3 and s in ('sheet','dialog'))
key(11);time.sleep(2);see('offer')
print("TEST: final", buttons()[:350])
check("another use opens Pro offer", "SnapApp SnapApp Pro" in (out/'offer.txt').read_text())
# Close Pro offer, copy and close the 2nd editor, then verify a 3rd consecutive single-window capture in the same process.
press(13);time.sleep(1.5)
if "SnapApp SnapApp Pro" in sh('./Fixture','windows').stdout:
    key(53);time.sleep(1.5)
press(8);time.sleep(2)
picker();see('third-picker')
choose();awaitEditor('third', 4)
f3=max(snaps(),key=lambda i:i.stat().st_mtime_ns)
shutil.copy(f3,out/'third.png')
info3=sh('./Fixture','sample',f3).stdout.strip()
print('TEST: third size and RGB',info3)
W3,H3,r3,g3,b3,a3=map(float,info3.split())
check('third consecutive window capture in same process',len(snaps())==4 and W3 in (w,w*2) and H3==h*(W3/w) and g3>.5 and r3<.25 and b3<.6 and a3>.9)
press(8);time.sleep(2)
osa('tell application "SnapApp" to quit');time.sleep(2)
check('Screen Recording stayed off throughout all 3 captures', access())
print('DONE')
