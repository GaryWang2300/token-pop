"""Token Pop for Windows and Linux: a small pixel-art window that floats over everything and shows Claude Code token use."""
import json, locale, os, sys, threading, time
import tkinter as tk
from tkinter import colorchooser, ttk

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import draw, limits, reader, system

CLEAR = '#010203'                                    # on Windows, dots in this color are see-through
START = {'order': list(draw.ITEMS), 'shown': ['speed', 'chat', 'today', 'five', 'week'], 'size': 1.0, 'main': '#d97757', 'back': '#000000', 'solid': 1.0,
         'creature': True, 'reread': True, 'locked': False, 'spot': 2, 'place': None, 'login': True, 'claude_folder': None}
SPOTS = ['Top left', 'Top middle', 'Top right', 'Middle left', 'Center', 'Middle right', 'Bottom left', 'Bottom middle', 'Bottom right']


def load(path):
    c = json.loads(json.dumps(START))
    try:
        with open(path, encoding='utf-8') as f:
            saved = json.load(f)
        for k, v in saved.items():
            if k in ('spot', 'place', 'claude_folder') or k in START and type(v) in ((int, float) if isinstance(START[k], float) else (type(START[k]),)):
                c[k] = v
        draw.Look(c['main'], c['back'])
    except (OSError, ValueError, AttributeError, TypeError, IndexError):
        c = json.loads(json.dumps(START))
    c['order'] = [i for i in dict.fromkeys(c['order']) if i in draw.ITEMS]
    c['order'] += [i for i in draw.ITEMS if i not in c['order']]            # info added in a later version
    c['size'], c['solid'] = min(4, max(0.6, c['size'])), min(1, max(0.3, c['solid']))
    return c


class App:
    def __init__(self, one=None):
        self.one, self.path = one, os.path.join(system.HOME, 'choices.json')
        self.c, self.shot, self.shown, self.stop = load(self.path), reader.Shot(), None, False
        self.hover, self.frame, self.beat, self.drag, self.window, self.minute = False, 0, 0, None, None, 0
        limits.out = os.path.join(system.HOME, 'limits.json')
        folder = os.environ.get('CLAUDE_CONFIG_DIR') or self.c['claude_folder'] or os.path.join(os.path.expanduser('~'), '.claude')
        self.reader = reader.Reader(os.path.join(folder, 'projects'), limits.out)
        if self.c['claude_folder']: os.environ.setdefault('CLAUDE_CONFIG_DIR', self.c['claude_folder'])

        system.sharp()
        self.root = tk.Tk(className='Token-pop')
        self.root.withdraw(); self.root.title('Token Pop')
        self.dpi = min(4, max(1, self.root.winfo_fpixels('1i') / 96))
        icon = os.path.join(system.HERE, 'icon.png')
        if os.path.exists(icon):
            self.picture = tk.PhotoImage(file=icon); self.root.iconphoto(True, self.picture)
        p = self.pop = tk.Toplevel(self.root)
        p.withdraw(); p.overrideredirect(True); p.title('Token Pop')
        self.canvas = tk.Canvas(p, highlightthickness=0, bd=0, bg=CLEAR if system.WINDOWS else '#000000'); self.canvas.pack()
        self.base, self.critter = self.canvas.create_image(0, 0, anchor='nw'), self.canvas.create_image(0, 0, anchor='nw')
        p.attributes('-topmost', True)
        if system.WINDOWS: p.attributes('-transparentcolor', CLEAR)
        self.calm, self.area = system.calm(), system.screens(self.root)
        for event, do in (('<ButtonPress-1>', self.press), ('<B1-Motion>', self.pull), ('<ButtonRelease-1>', self.release), ('<Button-3>', self.menu),
                          ('<Enter>', lambda e: self.over(True)), ('<Leave>', lambda e: self.over(False)), ('<Visibility>', self.covered)):
            self.canvas.bind(event, do)
        self.right = tk.Menu(p, tearoff=0)
        self.right.add_command(label='Customize…', command=self.customize); self.right.add_separator(); self.right.add_command(label='Turn off Token Pop', command=self.turn_off)
        self.place(); p.deiconify(); p.lift()
        threading.Thread(target=self.read, daemon=True).start()
        threading.Thread(target=self.ask, daemon=True).start()
        if system.INSTALLED and self.c['login']: threading.Thread(target=system.shortcut, args=('Startup', True), daemon=True).start()
        self.tick()

    # Reading, away from the window so it never freezes
    def read(self):
        while not self.stop:
            began = time.time()
            try:
                self.shot = self.reader.read('days7' in self.c['shown'])
            except Exception as e:                                          # one odd log must not stop the counting
                print('Token Pop could not read the logs:', repr(e), file=sys.stderr or open(os.devnull, 'w'))
            time.sleep(max(0.1, 1 - (time.time() - began)))

    def ask(self):
        """Asks Claude Code for its own /usage report: once a minute while tokens are being used, every 5 minutes otherwise."""
        asked, first = 0, True
        while not self.stop:
            now, s = time.time(), self.shot
            over = any(w and asked < w[1] < now for w in (s.five, s.week))
            if {'five', 'week'} & set(self.c['shown']) and (now - asked > (60 if s.per_second else 300) or over or now < asked):
                asked, tool = now, system.claude()
                try:
                    if tool: limits.check(tool)
                except Exception as e:
                    print('Token Pop could not read the limits:', repr(e), file=sys.stderr or open(os.devnull, 'w'))
            time.sleep(1)

    # Drawing
    @property
    def u(self): return max(2, round(3 * self.c['size'] * self.dpi))        # screen dots in one block

    def tick(self):
        self.root.after(330, self.tick)
        self.beat += 1
        word = self.one.told() if self.one and self.beat % 3 == 0 else ''
        if word == 'open': self.customize()
        if word == 'quit': return self.quit()
        minute = int(time.time() / 60)
        if self.shot != self.shown or minute != self.minute:
            self.minute = minute
            self.paint()
        if not self.calm and (self.shot.per_second or self.beat % 4 == 0):
            self.frame += 1
            self.walk()
        if self.beat % 30 == 0: self.look_around()

    def look_around(self):
        """A screen was added, removed or resized."""
        if system.WINDOWS or (self.root.winfo_screenwidth(), self.root.winfo_screenheight()) != self.area[1][2:]:
            area = system.screens(self.root)
            if area != self.area: self.area = area; self.place()

    def paint(self):
        s = self.shown = self.shot
        self.art = tk.PhotoImage(data=draw.pop(self.c, s, self.u, time.time(), self.hover, bytes((1, 2, 3)) if system.WINDOWS else None).ppm(), format='PPM')
        self.canvas.itemconfigure(self.base, image=self.art)
        self.walk()

    def walk(self):
        at = draw.critter_at(self.c)
        self.walker = tk.PhotoImage(data=draw.critter_picture(self.c, self.u, self.frame, self.shot.per_second > 0).ppm(), format='PPM') if at else ''
        self.canvas.itemconfigure(self.critter, image=self.walker)
        if at: self.canvas.coords(self.critter, at[0] * self.u, at[1] * self.u)

    def size(self): return draw.WIDE * self.u, draw.tall(self.c) * self.u

    def place(self):
        """Sizes the window and puts it in its spot, always fully on a screen."""
        (w, h), (free, all_), gap, c = self.size(), self.area, round(12 * self.dpi), self.c
        if c['spot'] is None and c['place']:
            x, y, b = c['place'][0], c['place'][1], all_
        else:
            n, b = c['spot'] if isinstance(c['spot'], int) and 0 <= c['spot'] < 9 else 2, free
            x = b[0] + gap + (b[2] - b[0] - w - 2 * gap) * (n % 3) // 2
            y = b[1] + gap + (b[3] - b[1] - h - 2 * gap) * (n // 3) // 2
        x, y = max(b[0], min(x, b[2] - w)), max(b[1], min(y, b[3] - h))
        self.canvas.configure(width=w, height=h)
        self.pop.geometry(f'{w}x{h}+{x}+{y}'); self.pop.attributes('-alpha', c['solid'])
        self.at = (x, y)
        self.paint()

    def change(self, **k):
        self.c.update(k)
        self.save(); self.place()

    def save(self):
        os.makedirs(system.HOME, exist_ok=True)
        t = self.path + '.tmp'
        with open(t, 'w', encoding='utf-8') as f: json.dump(self.c, f)
        os.replace(t, self.path)

    # The mouse
    def key(self, e):
        x, y = e.x / self.u, e.y / self.u
        return 'gear' if 4 <= y < 11 and 56 <= x < 63 else 'cross' if 4 <= y < 11 and 64 <= x < 71 else None

    def press(self, e):
        k, (w, h) = self.key(e), self.size()
        if k: self.drag = (k,)
        elif self.c['locked']: self.drag = None
        elif e.x > w - 9 * self.u and e.y > h - 9 * self.u: self.drag = ('size', w - e.x)
        else: self.drag = ('move', e.x_root - self.at[0], e.y_root - self.at[1], self.at)

    def pull(self, e):
        if not self.drag: return
        if self.drag[0] == 'size':                                          # the top left corner stays put
            u = max(2, round((e.x_root - self.at[0] + self.drag[1]) / draw.WIDE))
            size = min(4, max(2 / 3, u / (3 * self.dpi)))
            if abs(size - self.c['size']) > 0.01: self.change(size=size, spot=None, place=list(self.at)); self.refresh()
        elif self.drag[0] == 'move':
            self.at = (e.x_root - self.drag[1], e.y_root - self.drag[2])
            self.pop.geometry('+%d+%d' % self.at)

    def release(self, e):
        d, self.drag = self.drag, None
        if not d: return
        if d[0] == 'move':
            if self.at != d[3]: self.change(spot=None, place=list(self.at)); self.refresh()
        elif d[0] == self.key(e): (self.customize if d[0] == 'gear' else self.turn_off)()

    def over(self, on):
        if on != self.hover: self.hover = on; self.paint()

    def covered(self, e):
        if str(e.state) != 'VisibilityUnobscured' and not self.right.winfo_ismapped() and not system.WINDOWS: self.root.after(200, self.pop.lift)

    def menu(self, e):
        try: self.right.tk_popup(e.x_root, e.y_root)
        finally: self.right.grab_release()

    # Turning off
    def quit(self):
        self.stop = True
        self.root.destroy()

    def turn_off(self):
        """Also stops it opening at login. Opening it again turns both back on."""
        self.pop.withdraw()
        if system.INSTALLED: system.shortcut('Startup', False)
        self.quit()

    def customize(self):
        if self.window and self.window.winfo_exists():
            self.window.deiconify(); self.window.lift(); self.window.focus_force(); return
        self.window = Customize(self)

    def refresh(self):
        if self.window and self.window.winfo_exists(): self.window.fill()


class Customize(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app.root)
        self.app, self.busy = app, True
        self.title('Customize Token Pop'); self.resizable(False, False)
        n = lambda x: round(x * app.dpi)
        box = ttk.Frame(self, padding=n(16)); box.pack()
        left, right = ttk.Frame(box), ttk.Frame(box)
        left.grid(row=0, column=0, sticky='n', padx=(0, n(20))); right.grid(row=0, column=1, sticky='n')
        head = ('TkDefaultFont', 10, 'bold')
        title = lambda f, t: ttk.Label(f, text=t, font=head).pack(anchor='w', pady=(n(12) if f.winfo_children()[:-1] else 0, n(4)))

        title(left, 'Info')
        self.list = ttk.Frame(left); self.list.pack(fill='x')
        self.reread = self.tick(left, 'Show re-read tokens under the totals', 'reread')
        self.hint = ttk.Label(left, wraplength=n(290), justify='left', foreground='#666666'); self.hint.pack(anchor='w', pady=(n(8), 0))
        self.lines = tk.Frame(left, height=n(70)); self.lines.pack()          # room for the longest explanation, so nothing jumps

        title(right, 'Size')
        row = ttk.Frame(right); row.pack(fill='x')
        self.size = ttk.Scale(row, from_=2 / 3, to=4, length=n(220), command=self.set_size); self.size.pack(side='left')
        self.percent = ttk.Label(row, width=6, anchor='e'); self.percent.pack(side='left')
        ttk.Label(right, text='You can also drag its bottom right corner.', foreground='#666666').pack(anchor='w')

        title(right, 'Color')
        row, self.themes = ttk.Frame(right), {}
        row.pack(fill='x')
        for name, (main, back) in draw.THEMES.items():
            f = ttk.Frame(row); f.pack(side='left', padx=(0, n(6)))
            b = tk.Button(f, bd=0, relief='flat', highlightthickness=0, image=self.dot(n(40), n(26), main, back, n(4)), command=lambda m=main, k=back: self.set(main=m, back=k)); b.pack()
            t = ttk.Label(f, text=name); t.pack(); self.themes[name] = t
        row = ttk.Frame(right); row.pack(fill='x', pady=(n(8), 0))
        self.colors = {}
        for k, t in (('main', 'Main color…'), ('back', 'Background…')):
            self.colors[k] = tk.Label(row, width=3, relief='solid', bd=1); self.colors[k].pack(side='left')
            ttk.Button(row, text=t, command=lambda k=k: self.pick(k)).pack(side='left', padx=(n(4), n(12)))
        row = ttk.Frame(right); row.pack(fill='x', pady=(n(8), 0))
        ttk.Label(row, text='See-through').pack(side='left')
        self.glass = ttk.Scale(row, from_=0, to=0.7, length=n(180), command=lambda v: self.busy or self.set(solid=round(1 - float(v), 2))); self.glass.pack(side='left', padx=n(8))
        self.creature = self.tick(right, 'Show the little creature', 'creature')

        title(right, 'Position')
        grid, self.spots = ttk.Frame(right), []
        grid.pack(anchor='w')
        for i in range(9):
            b = tk.Button(grid, bd=0, relief='flat', highlightthickness=0, image=self.dot(n(30), n(16), None), command=lambda i=i: self.set(spot=i, place=None))
            b.grid(row=i // 3, column=i % 3, padx=n(2), pady=n(2)); self.spots.append(b)
            b.bind('<Enter>', lambda e, i=i: self.hint.configure(text='Put it at: ' + SPOTS[i])); b.bind('<Leave>', lambda e: self.hint.configure(text=self.tip))
        ttk.Label(right, text='You can also drag it anywhere.', foreground='#666666').pack(anchor='w')
        self.locked = self.tick(right, 'Lock its place and size', 'locked')
        self.login = self.tick(right, 'Open when I log in', 'login') if system.INSTALLED else None

        row = ttk.Frame(box); row.grid(row=1, column=0, columnspan=2, sticky='ew', pady=(n(16), 0))
        ttk.Button(row, text='Reset everything', command=self.reset).pack(side='left')
        ttk.Button(row, text='Turn off Token Pop', command=app.turn_off).pack(side='right')
        self.tip = 'Tick what you want. The arrows change the order.'
        self.fill(); self.hint.configure(text=self.tip)
        self.update_idletasks()
        free, w, h, (px, _), pw, gap = app.area[0], self.winfo_reqwidth(), self.winfo_reqheight(), app.at, app.size()[0], n(20)
        x = free[0] + max(0, (free[2] - free[0] - w) // 2)
        if x + w + gap > px and x < px + pw + gap:                          # beside the pop-up, not under it, if there is room
            x = px - w - gap if px - w - gap >= free[0] else px + pw + gap if px + pw + gap + w <= free[2] else x
        self.geometry(f'+{x}+{free[1] + max(0, (free[3] - free[1] - h) // 3)}')
        self.lift(); self.focus_force()

    def dot(self, w, h, color, inside=None, edge=0):
        p = tk.PhotoImage(master=self, width=w, height=h)
        if color: p.put(color, to=(0, 0, w, h))
        if inside: p.put(inside, to=(edge, edge, w - edge, h - edge))
        self.kept = getattr(self, 'kept', []) + [p]
        return p

    def tick(self, where, text, key):
        v = tk.BooleanVar(self)
        ttk.Checkbutton(where, text=text, variable=v, command=lambda: self.set(**{key: v.get()})).pack(anchor='w', pady=(round(4 * self.app.dpi), 0))
        v.key = key
        return v

    def set(self, **k):
        if 'login' in k: system.shortcut('Startup', k['login'])
        self.app.change(**k); self.fill()

    def set_size(self, v):
        if self.busy: return
        u = max(2, round(3 * float(v) * self.app.dpi)); size = min(4, max(2 / 3, u / (3 * self.app.dpi)))
        self.percent.configure(text=f'{size * 100:.0f}%')
        if abs(size - self.app.c['size']) > 0.01: self.app.change(size=size)

    def pick(self, k):
        c = colorchooser.askcolor(self.app.c[k], parent=self, title='Main color' if k == 'main' else 'Background')[1]
        if c: self.set(**{k: c})

    def show(self, i):
        s = self.app.c['shown']
        self.set(shown=[x for x in s if x != i] if i in s else s + [i])

    def move(self, i, by):
        o = list(self.app.c['order']); a = o.index(i)
        o[a], o[a + by] = o[a + by], o[a]
        self.set(order=o)

    def reset(self):
        keep = {k: self.app.c[k] for k in ('login', 'claude_folder')}
        self.set(**{**json.loads(json.dumps(START)), **keep})

    def fill(self):
        """Shows the choices as they are now."""
        c, self.busy, n = self.app.c, True, lambda x: round(x * self.app.dpi)
        if getattr(self, 'order', None) != c['order']:
            self.order, self.ticks = list(c['order']), {}
            for w in self.list.winfo_children(): w.destroy()
            for a, i in enumerate(c['order']):
                row, v = ttk.Frame(self.list), tk.BooleanVar(self)
                row.pack(fill='x', pady=n(1)); self.ticks[i] = v
                ttk.Checkbutton(row, text=draw.ITEMS[i][0], variable=v, command=lambda i=i: self.show(i)).pack(side='left')
                up = ttk.Button(row, text='▲', width=3, command=lambda i=i: self.move(i, -1))
                down = ttk.Button(row, text='▼', width=3, command=lambda i=i: self.move(i, 1)); down.pack(side='right'); up.pack(side='right')
                if a == 0: up.state(['disabled'])
                if a == len(c['order']) - 1: down.state(['disabled'])
                row.bind('<Enter>', lambda e, i=i: self.hint.configure(text=draw.ITEMS[i][2])); row.bind('<Leave>', lambda e: self.hint.configure(text=self.tip))
        for i, v in self.ticks.items(): v.set(i in c['shown'])
        for v in (self.reread, self.creature, self.locked, self.login):
            if v: v.set(c[v.key])
        self.size.set(c['size']); self.percent.configure(text=f'{c["size"] * 100:.0f}%'); self.glass.set(1 - c['solid'])
        for name, t in self.themes.items(): t.configure(font=('TkDefaultFont', 9, 'bold' if draw.THEMES[name] == (c['main'], c['back']) else 'normal'))
        for k, w in self.colors.items(): w.configure(bg=c[k])
        for i, b in enumerate(self.spots): b.configure(bg=c['main'] if c['spot'] == i else '#b8b8b8', activebackground=c['main'])
        self.busy = False


def main():
    try: locale.setlocale(locale.LC_TIME, '')
    except locale.Error: pass
    one = system.OnlyOne()
    if not one.take():
        one.tell('open')                                                    # already running, so open Customize there
        return
    one.told()
    App(one).root.mainloop()


if __name__ == '__main__': main()
