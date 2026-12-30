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
    while time.monotonic()-start<73:
        if 'SharedContentPickerDisplayControls' in sh('./Fixture','windows').stdout:
            print("TEST: system picker visible after",round(time.monotonic()-start,1),"s")
            time.sleep(1.0)
            return
        time.sleep(2)
        sh('./Fixture','hover',x+w//2+12,y+h//2)
        sh('./Fixture','hover',x+w//2,y+h//2)
    see('delayed')
    while time.monotonic()-start<96:
        if 'SharedContentPickerDisplayControls' in sh('./Fixture','windows').stdout:
            print("TEST: delayed picker visible after",round(time.monotonic()-start,1),"s")
            return
        time.sleep(1)
    see('timeout')
    print("TEST: timeout alert",buttons()[:260])
    key(53)
    time.sleep(2)
    sh('screencapture','-x',str((out/'window-example.png').resolve()))
    sh('open','-a','SnapApp',str((out/'window-example.png').resolve()));time.sleep(2);see('alternative')
    check("saved PNG opened",'.png' in buttons() and access())
    check("system picker displayed",False)
def picker():
    activate();press(45,'command down, shift down, option down');seePicker()
def choose():
    sh('./Fixture','target',x+w//2,y+h//2)
    time.sleep(3)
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
wx,wy,ww,wh=map(int,rect("SnapApp").split(', '))
sh('./Fixture','hover',wx+ww//2,wy+298)
sh('./Fixture','target',wx+ww//2,wy+298)
seePicker()
see('chooser')
key(53)
time.sleep(2)
check('Escape produced no file',len(snaps())==0 and access())
picker();choose();see('editor')
check('one file',len(snaps())==1)
f=snaps()[0]
shutil.copy(f,out/'selected.png')
info=sh('./Fixture','sample',f).stdout.strip()
print('TEST: selected size and RGB',info)
W,H,r,g,b,a=map(float,info.split())
check('selected window only',W in (w,w*2) and H==h*(W/w) and g>.5 and r<.25 and b<.6 and a>.9 and access())
check('editor', '.png' in buttons())
ex,ey,ew,eh=map(int,rect("SnapApp").split(', '))
key(11);time.sleep(1)
sh('./Fixture','drag',ex+ew//2+88,ey+eh//2-18)
time.sleep(1);see('redact')
press(8);time.sleep(2)
print('TEST: copied pixels', sh('./Fixture','paste').stdout)
tries=sh('defaults','read','co.founden.nativesnippingtool','pro.tries.redact').stdout.strip()
check('Pro redaction used and copied',tries=='1' and (out/'pasted.png').exists() and access())
activate();press(45);time.sleep(3);see('permission')
print('TEST: buttons',buttons()[:300])
deny=osa('''tell application "System Events"
repeat with p in (every process whose bundle identifier is "com.apple.accessibility.universalAccessAuthWarn")
if exists button "Deny" of window 1 of p then
click button "Deny" of window 1 of p
return "denied"
end if
end repeat
end tell''')
print('TEST: denial',deny)
time.sleep(3);see('after-denial')
print('TEST: buttons',buttons()[:300])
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
print('TEST: recovery',s);seePicker();see('second-picker')
choose();see('recovered')
check('recovered after refusing screen access',len(snaps())==2 and access() and s in ('sheet','dialog'))
key(11);time.sleep(2);see('offer')
print("TEST: final", buttons()[:350])
print('DONE')
