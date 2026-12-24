"""Checks how Token Pop follows growing logs. "test_reader.py" checks the Mac app (after build.sh), "test_reader.py py" the Windows and Linux one."""
import json, os, subprocess, sys, tempfile, time, datetime as D
here = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R = tempfile.mkdtemp(); P = os.path.join(R, 'proj'); os.makedirs(P); bad = 0
app = subprocess.Popen(([sys.executable, os.path.join(here, 'windows-linux', 'reader.py')] if 'py' in sys.argv else [os.path.join(here, 'build/Token Pop.app/Contents/MacOS/TokenPop')]) + ['--watch', '--root', R, '--status', R + '/none'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
def look(): app.stdin.write('\n'); app.stdin.flush(); a = app.stdout.readline().split(); return [int(x) for x in a[:3]]
def ts(ago): return (D.datetime.now(D.timezone.utc) - D.timedelta(seconds=ago)).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'
def human(ago, entry='cli'): return json.dumps({'type': 'user', 'origin': {'kind': 'human'}, 'entrypoint': entry, 'timestamp': ts(ago), 'message': {'content': 'hi'}}) + '\n'
def reply(id, out, new, re, ago): return json.dumps({'type': 'assistant', 'timestamp': ts(ago), 'message': {'id': id, 'usage': {'input_tokens': 0, 'cache_creation_input_tokens': new, 'cache_read_input_tokens': re, 'output_tokens': out}}}) + '\n'
def add(name, text):
    f = os.path.join(P, name); os.makedirs(os.path.dirname(f), exist_ok=True); 
    with open(f, 'a', newline='') as h: h.write(text)
def ok(name, got, want):
    global bad; bad += got != want; print('ok  ' if got == want else 'FAIL', name, '' if got == want else f'got {got} want {want}')
ok('no chats', look(), [0, 0, 0])
add('a.jsonl', human(500) + reply('m1', 5, 100, 1000, 400)); time.sleep(1); ok('old reply counts, but not per second', look(), [0, 105, 1000])
add('a.jsonl', reply('m2', 1, 50, 2000, 3)); ok('first piece of a reply', look(), [51, 156, 3000])
add('a.jsonl', reply('m2', 40, 50, 2000, 2) * 2); ok('later pieces are not counted twice', look(), [90, 195, 3000])
x = reply('m3', 10, 0, 0, 1); add('a.jsonl', x[:60]); ok('half-written line waits', look(), [90, 195, 3000])
add('a.jsonl', x[60:]); ok('finished line counts', look(), [100, 205, 3000])
add('a/subagents/agent-1.jsonl', reply('h1', 7, 0, 5, 1)); time.sleep(1); ok('helper is included', look(), [107, 212, 3005])
add('g.jsonl', human(0, 'sdk-cli') + reply('g1', 999, 0, 0, 0)); time.sleep(1); ok('background chat adds to the speed, not to this chat', look(), [1106, 212, 3005])
add('b.jsonl', human(1) + reply('b1', 3, 0, 0, 1)); time.sleep(1); ok('switches to the chat typed in last', look(), [1109, 3, 0])
add('a.jsonl', human(0)); ok('and back again', look(), [1109, 212, 3005])
add('c.jsonl', human(0).replace('"hi"', '"Task. The user is watching this terminal, so say in a few words what"') + reply('c1', 1, 0, 0, 0)); time.sleep(1); ok('a side agent does not take over', look(), [1110, 212, 3005])
secs = (D.datetime.now() - D.datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)).total_seconds()
add('a.jsonl', reply('y1', 5000, 0, 5000, secs + 60)); look(); app.stdin.write('\n'); app.stdin.flush(); n = [int(x) for x in app.stdout.readline().split()]
ok('today: every chat, nothing from before midnight', n[3:5], [212 + 999 + 3 + 1, 3005])
app.stdin.close(); app.wait(5); sys.exit(bad > 0)
