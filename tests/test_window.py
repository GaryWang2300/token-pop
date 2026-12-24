"""Uses the real Windows and Linux window like a person would, with made-up chats. Run it with: python tests/test_window.py [folder for pictures]
Pictures need Pillow. Without it, the checks that look at the screen are skipped."""
import json, os, subprocess, sys, tempfile, time, datetime as D
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
T = tempfile.mkdtemp(); logs = os.path.join(T, 'claude', 'projects', 'p'); os.makedirs(logs); shots = sys.argv[1] if len(sys.argv) > 1 else os.path.join(T, 'shots'); os.makedirs(shots, exist_ok=True)
os.environ.update(TOKEN_POP_HOME=os.path.join(T, 'home'), CLAUDE_CONFIG_DIR=os.path.join(T, 'claude'))
sys.path[:0] = [os.path.join(root, 'windows-linux'), root]
import draw, reader, system, token_pop
system.claude = lambda: None                 # the made-up limits below must stay
try: from PIL import ImageGrab
except ImportError: ImageGrab = None
bad = 0
def ok(name, c, more=''):
    global bad; bad += not c; print('ok  ' if c else 'FAIL', name, '' if c else more, flush=True)
def add(name, id, out, new=0, again=0, human=False):
    at = D.datetime.now(D.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'
    rows = [{'type': 'user', 'origin': {'kind': 'human'}, 'entrypoint': 'cli', 'timestamp': at, 'message': {'content': 'hi'}}] if human else []
    rows.append({'type': 'assistant', 'timestamp': at, 'message': {'id': id, 'model': 'claude-opus-5-6', 'usage': {'input_tokens': 0, 'cache_creation_input_tokens': new, 'cache_read_input_tokens': again, 'output_tokens': out}}})
    with open(os.path.join(logs, name), 'a', newline='') as f: f.write(''.join(json.dumps(r) + '\n' for r in rows))

os.makedirs(system.HOME); n = time.time()
with open(os.path.join(system.HOME, 'limits.json'), 'w') as f: json.dump({'five_hour': {'used': 11, 'resets': n + 9000, 'seen': n}, 'seven_day': {'used': 10, 'resets': n + 400000, 'seen': n}, 'chats': {'a': {'full': 34, 'seen': n}}}, f)
add('a.jsonl', 'a1', 1000, 2000, 50000, True)
a = token_pop.App(); a.calm = True
def run(seconds=0.4, until=None):
    end = time.time() + seconds
    while time.time() < end:
        a.root.update(); time.sleep(0.01)
        if until and until(): return True
    return not until
def where(): a.root.update(); return a.pop.winfo_rootx(), a.pop.winfo_rooty(), a.pop.winfo_width(), a.pop.winfo_height()
def grab(name=None):
    run(0.7); p = ImageGrab.grab().convert('RGB')
    if name: p.save(os.path.join(shots, name + '.png'))
    return p
def mouse(kind, x, y, **k): a.canvas.event_generate(kind, x=x, y=y, rootx=a.at[0] + x, rooty=a.at[1] + y, **k); a.root.update()
def click(bx, by): mouse('<ButtonPress-1>', bx * a.u, by * a.u); mouse('<ButtonRelease-1>', bx * a.u, by * a.u)
def same(name, picture):
    """The window on the real screen must be the picture we meant to draw, dot for dot."""
    if not ImageGrab: return print('skip', name)
    a.hover = False; a.paint(); shot, want, (x, y, w, h) = grab(picture), draw.pop(a.c, a.shot, a.u, time.time()), where(); at = draw.critter_at(a.c)
    if at: draw.critter(want, draw.Look(a.c['main'], a.c['back']), a.frame, a.shot.per_second > 0, *at)
    odd = sum(shot.getpixel((x + i, y + j)) != tuple(want.dots[(j * want.w + i) * 3:(j * want.w + i) * 3 + 3]) for j in range(7 * a.u, h - 7 * a.u, 2) for i in range(0, w, 2))
    ok(name, odd == 0 and (w, h) == (want.w, want.h), f'{odd} dots differ, window {w}x{h}, meant {want.w}x{want.h}')

ok('counts what is there', run(5, lambda: a.shown and a.shown.today == (3000, 50000, 1000)), a.shown and a.shown.today)
s = a.shown; ok('limits, chat and model', (s.five[0], s.week[0], s.full, s.chat, s.holds, draw.model_name(s.model)) == (89, 90, 34, (3000, 50000, 1000), 52000, 'Opus 5.6'))
slow = 0
for i in range(5):
    run(0.23 * i); t = time.time(); add('a.jsonl' if i % 2 else f'new{i}.jsonl', f'r{i}', 10); run(5, lambda: a.shown.today[2] == 1010 + 10 * i); slow = max(slow, time.time() - t)
ok(f'five new replies each show within 1.6 seconds (slowest {slow:.2f})', slow < 1.6 and a.shown.today == (3050, 50000, 1050), a.shown.today)
free, _ = a.area; gap = round(12 * a.dpi); x, y, w, h = where()
ok('starts at the top right', (x + w, y) == (free[2] - gap, free[1] + gap), (x, y, w, h, free))
same('the screen shows exactly these numbers', 'popup')

if ImageGrab:
    other = subprocess.Popen([sys.executable, '-c', 'import tkinter as t;r=t.Tk();r.configure(bg="#00ff00");r.geometry("%dx%d+0+0"%(r.winfo_screenwidth(),r.winfo_screenheight()-80));r.lift();r.focus_force();r.mainloop()'])
    run(4); green = grab().getpixel((free[0] + 60, free[1] + 300)); same('stays on top of another big window', 'on-top'); ok('(the other window really was there)', green == (0, 255, 0), green); other.kill(); other.wait()

fits = []
for size in (2 / 3, 1, 1.5, 2):
    for spot in range(9):
        a.change(size=size, spot=spot, place=None); x, y, w, h = where()
        fits.append(x >= free[0] and x + w <= free[2] and y >= free[1] and (y + h <= free[3] or h > free[3] - free[1]) and w == 75 * a.u)
ok('all 9 spots in 4 sizes stay on the screen', all(fits), fits)

a.change(size=1.0, spot=0); x, y, w, h = where()
mouse('<ButtonPress-1>', 30 * a.u, 30 * a.u); mouse('<ButtonRelease-1>', 30 * a.u, 30 * a.u); ok('a click alone does not move it', a.c['spot'] == 0)
mouse('<ButtonPress-1>', 30 * a.u, 30 * a.u); mouse('<B1-Motion>', 30 * a.u + 140, 30 * a.u + 60); mouse('<ButtonRelease-1>', 30 * a.u, 30 * a.u); run()
ok('dragging moves it and is remembered', where()[:2] == (x + 140, y + 60) and a.c['place'] == [x + 140, y + 60] and a.c['spot'] is None, (where(), a.c['place']))
u, (x, y, w, h) = a.u, where()
mouse('<ButtonPress-1>', w - 5, h - 5); mouse('<B1-Motion>', w - 5 + 75 * 2, h); mouse('<ButtonRelease-1>', w, h); run()
ok('dragging the corner resizes it, top left stays put', a.u == u + 2 and where()[:3] == (x, y, 75 * (u + 2)), (a.u, u, where()))
a.change(locked=True); mouse('<ButtonPress-1>', 30 * a.u, 30 * a.u); mouse('<B1-Motion>', 300, 300); mouse('<ButtonRelease-1>', 300, 300); ok('locked means it stays', where()[:2] == (x, y)); a.change(locked=False, size=1.0)

click(59, 7); run(0.8); c = a.window; ok('the gear opens Customize', bool(c) and c.winfo_viewable())
if free[2] > 1000: x, _, w, _ = where(); ok('beside the pop-up, not under it', c.winfo_rootx() >= x + w or c.winfo_rootx() + c.winfo_width() <= x, (c.winfo_rootx(), c.winfo_width(), x, w))
def buttons(w, kind): return [x for k in w.winfo_children() for x in ([k] if k.winfo_class() == kind else []) + buttons(k, kind)]
for i, b in enumerate(buttons(c.list, 'TCheckbutton')):
    was, tall = (a.c['order'][i] in a.c['shown'], where()[3]); b.invoke(); now = a.c['order'][i] in a.c['shown']; run(0.05)
    if now == was or (where()[3] > tall) != now: ok('tick ' + a.c['order'][i], False, (tall, where()))
ok('every piece of info can be turned on and off', set(a.c['shown']) == set(draw.ITEMS) - set(token_pop.START['shown']), a.c['shown'])
a.change(shown=[]); run(0.1); ok('nothing at all is fine too', where()[3] == 21 * a.u, where()); c.reset(); run(0.1)
buttons(c.list, 'TButton')[2].invoke(); ok('the arrows change the order', a.c['order'][:3] == ['graph', 'speed', 'chat'], a.c['order'][:3])
c.size.set(2.0); run(0.1); ok('the size slider works', where()[2] == 75 * a.u and abs(a.c['size'] - 2) < 0.12, a.c['size'])
buttons(c, 'Button')[2].invoke(); ok('colors change', (a.c['main'], a.c['back']) == draw.THEMES['Ocean'], a.c['main'])
c.spots[6].invoke(); run(0.1); x, y, w, h = where(); ok('the position grid works', x == free[0] + gap and abs(y + h - free[3] + gap) <= 1, where())
c.creature.set(False); ok('choices are saved', token_pop.load(a.path) == a.c)
c.set(size=1.0, spot=2, shown=['speed', 'graph', 'full', 'five', 'model'], order=token_pop.START['order']); same('the screen shows the changed look', 'customize')
c.reset(); ok('reset brings back the start', {**a.c, 'login': True} == token_pop.START)
c.destroy(); run(0.2); ok('Customize closes, Token Pop stays', a.pop.winfo_viewable())
with open(a.path, 'w') as f: f.write('{"size": "big", "order": ["zzz", "week"], "main": "red"}')
odd = token_pop.load(a.path); ok('odd saved choices do no harm', odd['size'] == 1.0 and set(odd['order']) == set(draw.ITEMS) and odd['main'] == token_pop.START['main'])
click(67, 7); time.sleep(0.2)
try: a.root.winfo_exists(); ok('X turns it off', False)
except Exception: ok('X turns it off', True)
sys.exit(bad > 0)
