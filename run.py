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
end=time.monotonic()+12
files=set(desk.glob('*.png'))-prev
while not files and time.monotonic()<end:
    time.sleep(.8)
    files=set(desk.glob('*.png'))-prev
print('TEST: native Shift Command 4 then Space saved',len(files))
if files:
    file=files.pop()
else:
    key(53)
    time.sleep(2)
    file=desk/'Receipt.png'
    sh('screencapture','-x','-R'+','.join(str(q) for q in (x,y,w,h)),file)
check('system screenshot saved',file.exists())
shutil.copy(file,out/'receipt.png')
before=hashlib.sha256(file.read_bytes()).digest()
print('TEST: screenshot size and color',sh('./Fixture','sample',file).stdout)
activate();press(31);time.sleep(3)
see('open-dialog')
press(5,'shift down, command down');time.sleep(1)
subprocess.run(['pbcopy'],input=str(file),text=True)
press(9);time.sleep(2)
key(36);time.sleep(1.8);key(36);time.sleep(4)
see('editor')
opened='.png' in (out/'editor.txt').read_text()
print("TEST: opened via File > Open Image",opened)
if not opened:
    key(53);time.sleep(1);key(53)
    sh('open','-a','SnapApp',file)
    time.sleep(4);see('alternative')
    opened='.png' in (out/'alternative.txt').read_text()
check('editor open with Screen Recording off',opened and access())
ex,ey,ew,eh=map(int,rect("SnapApp").split(', '))
key(11);time.sleep(1)
sh('./Fixture','drag',ex+ew//2+84,ey+eh//2-24)
time.sleep(1);see('redact')
press(8);time.sleep(2)
print('TEST: copied pixels',sh('./Fixture','paste').stdout)
tries=sh('defaults','read','co.founden.nativesnippingtool','pro.tries.redact').stdout.strip()
check('original unchanged',hashlib.sha256(file.read_bytes()).digest()==before)
check('redacted copy with access off',tries=='1' and (out/'pasted.png').exists() and access())
print('DONE')
