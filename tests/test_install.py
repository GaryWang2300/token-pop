"""Installs Token Pop on this computer the way the README says, uses it, and takes it off again. Only for test computers: it uses the real home folder."""
import json, os, shutil, subprocess, sys, time, datetime as D
if not os.environ.get('CI'): sys.exit('This is only for test computers.')
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(root, 'windows-linux'), root]; sys.dont_write_bytecode = True
import install, limits, system
home, bad, WIN = os.path.expanduser('~'), 0, os.name == 'nt'
sett, script, saved = os.path.join(home, '.claude', 'settings.json'), os.path.join(root, 'windows-linux', 'install.py'), os.path.join(system.HOME, 'limits.json')
def ok(name, c, more=''):
    global bad; bad += not c; print('ok  ' if c else 'FAIL', name, '' if c else more, flush=True)
def wait(f, seconds=15):
    end = time.time() + seconds
    while time.time() < end:
        if f(): return True
        time.sleep(0.1)
    return False
def go(*a): r = subprocess.run([sys.executable, script, *a], stdout=subprocess.PIPE, stderr=subprocess.STDOUT); t = r.stdout.decode(errors='replace'); print('    ' + t.strip().replace('\n', '\n    ')); return r.returncode
def running():
    one = system.OnlyOne(); free = one.take(); one.file.close(); return not free
def read(p):
    with open(p, encoding='utf-8') as f: return json.load(f)
def link(place):
    if WIN:
        r = subprocess.run(['powershell', '-NoProfile', '-Command', f"Test-Path (Join-Path ([Environment]::GetFolderPath('{place}')) 'Token Pop.lnk')"], stdout=subprocess.PIPE); return b'True' in r.stdout
    return os.path.exists(os.path.join(*((system.CONFIG, 'autostart') if place == 'Startup' else (system.DATA, 'applications')), 'token-pop.desktop'))

ok('Claude Code has no settings yet, like a new computer', not os.path.exists(sett))
ok('installs', go() == 0)
ok('opens by itself', wait(running)); ok('is in the list of apps', link('Programs')); ok('will open at login', wait(lambda: link('Startup'), 20))
line = read(sett)['statusLine']; print('    ' + line['command']); before = read(sett)

class Spaces:                                               # a Python in a folder with a space in its name
    WINDOWS = True
    @staticmethod
    def python(): return 'C:\\Users\\Two Words\\python.exe'
shells = [['bash', '-c'] if not WIN else [r'C:\Program Files\Git\bin\bash.exe', '-c']] + ([['powershell', '-NoProfile', '-Command']] if WIN else [])
soon = time.time() + 9000
for n, (sh, cmd) in enumerate((s, c) for s in shells for c in ([line['command']] + ([install.status_line(Spaces, os.path.join(system.HOME, 'limits.py'))] if WIN else []))):
    r = subprocess.run(sh + [cmd], input=json.dumps({'session_id': 'x', 'context_window': {'used_percentage': 40}, 'rate_limits': {'five_hour': {'used_percentage': 20 + n, 'resets_at': soon}}}).encode(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    ok(f'the status line command works in {os.path.basename(sh[0])}: {cmd[:28]}...', r.returncode == 0 and not r.stdout.strip() and os.path.exists(saved) and read(saved)['five_hour']['used'] == 20 + n, r.stdout[-400:])

os.makedirs(os.path.join(home, '.claude', 'projects', 'test'), exist_ok=True)
with open(os.path.join(home, '.claude', 'projects', 'test', 'x.jsonl'), 'w') as f:
    at = D.datetime.now(D.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')
    f.write(json.dumps({'type': 'user', 'origin': {'kind': 'human'}, 'timestamp': at, 'message': {}}) + '\n' + json.dumps({'type': 'assistant', 'timestamp': at, 'message': {'id': 'q', 'model': 'claude-opus-5-6', 'usage': {'output_tokens': 4321, 'cache_read_input_tokens': 98765}}}) + '\n')
exe = system.python(True); app = os.path.join(system.HOME, 'token_pop.py')
r = subprocess.run([exe, app], timeout=20); ok('opening it twice keeps one copy, which gets the message', r.returncode == 0 and wait(lambda: not os.path.exists(os.path.join(system.HOME, 'note'))) and running())
time.sleep(2)
try:
    from PIL import ImageGrab
    if len(sys.argv) > 1: os.makedirs(sys.argv[1], exist_ok=True); ImageGrab.grab().save(os.path.join(sys.argv[1], 'installed.png'))
except ImportError: pass

with open(os.path.join(system.HOME, 'choices.json'), 'w') as f: json.dump({'main': '#3fbf8f', 'spot': 6}, f)
ok('installs over a running copy', go() == 0 and wait(running)); ok('and keeps the choices', read(os.path.join(system.HOME, 'choices.json'))['spot'] == 6); ok("and Claude Code's settings stay the same", read(sett) == before)

tool = system.claude()
if tool:
    t = time.time(); says = limits.ask(tool); print('    the real Claude Code, signed out, says:', ' / '.join(says.split('\n'))[:160]); ok(f'the real Claude Code, signed out, does no harm ({time.time() - t:.1f} s)', limits.report(says, time.time()) == {})
else: print('skip the real Claude Code')

ok('removes', go('--remove') == 0); ok('it closed', not running()); shutil.rmtree(system.HOME, ignore_errors=True)
ok('nothing is left', not link('Startup') and not link('Programs') and 'statusLine' not in read(sett))
sys.exit(bad > 0)
