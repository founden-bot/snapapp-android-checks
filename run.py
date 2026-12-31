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
info=(out/'note.txt').resolve()
sh('open','--stderr',str(info),probe,'--args','trial',sys.argv[1])
time.sleep(2)
for n in [1,2,3]:
    start=time.monotonic()
    t=0
    while time.monotonic()-start<118:
        t+=1
        data=info.read_text()
        if 'TEST: problem' in data or 'TEST: cancelled' in data:break
        if 'SharedContentPickerDisplayControls' in sh('./Fixture','windows').stdout:
            time.sleep(1.5)
            sh('./Fixture','target',x+w//2,y+h//2)
            time.sleep(4)
            if 'finished '+str(n)+' ' in info.read_text():break
        if t in (1,5,11,30):
            sh('./Fixture','hover',x+w//2+t,y+h//2)
            shot('attempt-'+str(n)+'-'+str(t))
        time.sleep(1.5)
    result=info.read_text()
    print('\n'.join(l for l in result.splitlines() if 'TEST:' in l)[-680:])
    shot('final'+str(n))
    if f'finished {n} 400 332 authorized false' not in result:raise AssertionError(n)
    time.sleep(4)
print("DONE")
