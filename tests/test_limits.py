"""Checks limits.py and connect.py. Run it with: python3 tests/test_limits.py"""
import datetime as D, json, os, stat, subprocess, sys, tempfile, time
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, root); sys.dont_write_bytecode = True
import connect, limits
T = tempfile.mkdtemp(); F = os.path.join(T, 'deep down', 'limits.json'); now = time.time(); bad = 0
def run(text, *more):
    r = subprocess.run([sys.executable, os.path.join(root, 'limits.py'), *more], input=text.encode(), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env={**os.environ, 'TOKEN_POP_FILE': F, 'PYTHONDONTWRITEBYTECODE': '1'})
    return r.returncode, r.stdout.decode()
def feed(used, resets, k='five_hour'): return run(json.dumps({'cwd': '/secret/place', 'rate_limits': {k: {'used_percentage': used, 'resets_at': resets}}}))
def data():
    with open(F) as f: return json.load(f)
def put(d):
    with open(F, 'w') as f: json.dump(d, f)
def got(k='five_hour'): return data()[k]['used']
def ok(name, c):
    global bad; bad += not c; print('ok  ' if c else 'FAIL', name)

# From the status line
ok('nothing sent: quiet, no file', run('{}') == (0, '') and not os.path.exists(F))
ok('broken text: quiet', run('oops') == (0, '') and run('[1]') == (0, ''))
ok('saves, prints nothing', feed(40, now + 9000) == (0, '') and got() == 40)
feed(35, now + 9000); ok('older chat cannot lower it', got() == 40)
feed(41.5, now + 9010); ok('goes up', got() == 41.5)
feed(80, now - 5); ok('ignores a finished window', got() == 41.5)
feed(2, now + 18000); ok('new window starts low', got() == 2)
feed(90, now + 9000); ok('old window cannot come back', got() == 2)
feed(12, now + 500000, 'seven_day'); ok('weekly kept beside 5-hour', got() == 2 and got('seven_day') == 12)
run('{"rate_limits":null}'); ok('missing limits keep the last ones', got() == 2)
d = data(); d['five_hour']['seen'] -= 700; put(d); feed(1, now + 18000); ok('after 10 minutes a lower number is accepted', got() == 1)
run(json.dumps({'session_id': 'abc', 'context_window': {'used_percentage': 23}})); ok('keeps how full a chat is', data()['chats']['abc']['full'] == 23 and got() == 1)
for n in range(14): run(json.dumps({'session_id': f's{n}', 'context_window': {'used_percentage': n}}))
ok('only the 12 newest chats', len(data()['chats']) == 12 and 's13' in data()['chats'])

# From Claude Code's /usage report
at = D.datetime(2026, 12, 24, 18, 4).timestamp(); T1 = lambda *a: D.datetime(*a).timestamp()
real = 'You are currently using your subscription to power your Claude Code usage\n\nCurrent session: 11% used · 34m of 5h · resets Dec 24 at 10:30pm (America/New_York)\nCurrent week (all models): 10% used · day 1 of 7 · resets Dec 31 at 1am (America/New_York)\nCurrent week (Opus): 77% used · resets Dec 31 at 1am\n\nLast 24h · 771 requests\n  75%  Start fresh\n'
r = limits.report(real, at); ok('reads both limits and their reset times', r == {'five_hour': {'used': 11, 'resets': T1(2026, 12, 24, 22, 30)}, 'seven_day': {'used': 10, 'resets': T1(2026, 12, 31, 1, 0)}})
ok('across new year', limits.when('resets Jan 2 at 12am (X)', at) == T1(2027, 1, 2, 0, 0))
ok('time only: today, or tomorrow if it has passed', limits.when('resets 10:30pm', at) == T1(2026, 12, 24, 22, 30) and limits.when('resets 12:15am', at) == T1(2026, 12, 25, 0, 15) and limits.when('resets 12pm', at) == T1(2026, 12, 25, 12, 0))
ok('nothing used yet', limits.report('Current session: 0% used\n', at) == {'five_hour': {'used': 0, 'resets': None}})
ok('other words: finds nothing', limits.report('Please sign in with /login', at) == {} and limits.report('', at) == {})
soon = D.datetime.fromtimestamp(now + 9000).replace(second=0, microsecond=0)
say = lambda n: f'Current session: {n}% used · resets {soon.strftime("%b")} {soon.day} at {soon.strftime("%I:%M%p").lower().lstrip("0")} (Here)\n'
note = os.path.join(T, 'says.txt'); fake = os.path.join(T, 'fake claude.cmd' if os.name == 'nt' else 'fake claude'); arg = os.path.join(T, 'args.txt')
def claude(text):
    with open(note, 'w', encoding='utf-8') as f: f.write(text)
with open(fake, 'w') as f: f.write(f'@echo off\necho %* > "{arg}"\ntype "{note}"\n' if os.name == 'nt' else f'#!/bin/sh\necho "$@" > "{arg}"\ncat "{note}"\n')
os.chmod(fake, os.stat(fake).st_mode | stat.S_IEXEC)
os.remove(F); claude(say(11)); feed(10, soon.timestamp()); ok('the report wins over the status line', run('', '--check', fake) == (0, '') and got() == 11 and data()['five_hour']['resets'] == soon.timestamp())
feed(10, soon.timestamp()); ok('the lagging status line cannot lower it again', got() == 11)
feed(14, soon.timestamp()); ok('but it can add between reports', got() == 14)
claude(say(12)); run('', '--check', fake); ok('the next report is the truth again, also downward', got() == 12)
claude('Something went wrong'); ok('a failed report changes nothing', run('', '--check', fake) == (1, '') and got() == 12)
ok('no Claude Code there: quiet', run('', '--check', os.path.join(T, 'nowhere')) == (1, '') and got() == 12)
with open(arg) as f: a = f.read()
ok('asks for the report only, and saves no chat', '/usage' in a and '--no-session-persistence' in a)
ok('nothing private saved', 'secret' not in json.dumps(data()) and set(data()) <= {'five_hour', 'seven_day', 'chats'})

# Connecting to Claude Code's settings
C = os.path.join(T, 'claude settings'); P = os.path.join(C, 'settings.json'); mine = 'python "/x/token-pop/limits.py"'
def sett():
    with open(P, encoding='utf-8') as f: return json.load(f)
def write(t, enc='utf-8'):
    os.makedirs(C, exist_ok=True)
    with open(P, 'w', encoding=enc) as f: f.write(t)
connect.change(mine, C); ok('connects when there are no settings yet', sett() == {'statusLine': {'type': 'command', 'command': mine}})
ok('twice is fine', 'already' in connect.change(mine, C))
connect.change(None, C); ok('takes itself out', sett() == {})
write('{"theme": "dark ☀", "statusLine": {"type": "command", "command": "other.sh"}}'); connect.change(mine, C); connect.change(None, C); ok("leaves someone else's status line alone", sett()['statusLine']['command'] == 'other.sh')
write('{"theme": "dark ☀", "hooks": {"a": [1]}}', 'utf-8-sig'); connect.change(mine, C); connect.change(None, C); ok('keeps every other setting', sett() == {'theme': 'dark ☀', 'hooks': {'a': [1]}})
write('{ broken'); connect.change(mine, C)
with open(P) as f: ok('leaves broken settings alone', f.read() == '{ broken')
sys.exit(bad > 0)
