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
probe=make('Chooser')
sh('open','--stderr',str((out/'info.txt').resolve()),probe,'--args','pick');time.sleep(3)
def see(name):
    shot(name)
    data=sh('./Fixture','windows').stdout
    (out/(name+'.txt')).write_text(data)
    print("TEST: windows", data.replace('\n',' ')[:620])
def pick():
    sh('./Fixture','target',x+w//2,y+h//2)
    time.sleep(1.1)
def log():return (out/'info.txt').read_text()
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
def syslog():
    (out/'os.txt').write_text(sh('log','show','--last','1m','--style','compact','--info','--predicate','process == "Chooser" OR (eventMessage CONTAINS[c] "picker" OR eventMessage CONTAINS[c] "SCContentSharing")').stdout[-120000:])
see('picker')
ax('picker')
key(53)
time.sleep(2)
print("TEST: cancel", log()[-350:])
if 'cancelled' not in log():key(53)
sh('pkill','-x','Chooser');time.sleep(1)
sh('open','--stderr',str((out/'info2.txt').resolve()),probe,'--args','pick');time.sleep(5)
pick()
see('picked')
ax('picked')
time.sleep(2)
print("TEST: second",(out/'info2.txt').read_text()[-600:])
syslog()
