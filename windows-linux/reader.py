"""Reads token counts from Claude Code's own logs on this computer. Nothing here uses the internet. It counts exactly like Logs.swift."""
import datetime, json, os, sys, time

USAGE, HUMAN = b'"usage"', b'"human"'
SIDE_AGENT = b'The user is watching this terminal, so say in a few words'    # a helper started by a script, not by a person typing


def seconds(text):
    try:
        return datetime.datetime.fromisoformat(text.replace('Z', '+00:00')).timestamp()
    except (ValueError, AttributeError):
        return None


class Log:
    """One log file, read bit by bit as it grows."""

    def __init__(self, path):
        self.path = path
        self.start()

    def start(self):
        self.offset, self.rest, self.messages = 0, b'', {}
        self.typed = self.latest = self.answered = 0.0
        self.model, self.holds = '', 0

    def update(self):
        try:
            with open(self.path, 'rb') as f:
                end = f.seek(0, 2)
                if end < self.offset:
                    self.start()                                   # the file was rewritten
                if end == self.offset:
                    return
                f.seek(self.offset)
                while True:                                        # a piece at a time, so big logs don't fill up memory
                    d = f.read(1 << 20)
                    if not d:
                        return
                    self.offset += len(d)
                    lines = (self.rest + d).split(b'\n')
                    self.rest = lines.pop()
                    for x in lines:
                        if USAGE in x or HUMAN in x:
                            self.line(x)
        except OSError:
            return

    def line(self, x):
        try:
            j = json.loads(x)
        except ValueError:
            return
        at = seconds(j.get('timestamp')) if isinstance(j, dict) else None
        if at is None:
            return
        if j.get('type') == 'user' and SIDE_AGENT not in x and (j.get('origin') or {}).get('kind') == 'human' and not str(j.get('entrypoint') or '').startswith('sdk'):
            self.typed = max(self.typed, at)
        m = j.get('message')
        u = m.get('usage') if isinstance(m, dict) else None
        if j.get('type') == 'assistant' and isinstance(u, dict) and m.get('id'):
            fresh = (u.get('input_tokens') or 0) + (u.get('cache_creation_input_tokens') or 0)
            again, out = u.get('cache_read_input_tokens') or 0, u.get('output_tokens') or 0
            self.latest = max(self.latest, at)
            if fresh + again > 0 and at >= self.answered:
                self.answered, self.holds, self.model = at, fresh + again, m.get('model') or ''
            old = self.messages.get(m['id'])                       # one reply is logged in several pieces; the biggest count is the finished one
            if not old or out >= old[2]:
                self.messages[m['id']] = (fresh + out, again, out, at)


class Shot:
    """Everything the window can show."""

    def __init__(self):
        self.per_second, self.bars, self.running = 0.0, [0] * 16, 0
        self.has_chat, self.chat, self.model, self.holds, self.full = False, (0, 0, 0), '', 0, None
        self.today = self.days7 = (0, 0, 0)
        self.five = self.week = None                                # (percent left, resets, seen)

    def __eq__(self, other):
        return isinstance(other, Shot) and self.__dict__ == other.__dict__


class Reader:
    def __init__(self, root, limits):
        self.root, self.limits, self.logs = root, limits, {}

    def log(self, path):
        f = self.logs.get(path)
        if not f:
            f = self.logs[path] = Log(path)
        f.update()
        return f

    def look(self):
        found = []
        for folder, _, names in os.walk(self.root):
            for n in names:
                if n.endswith('.jsonl'):
                    p = os.path.join(folder, n)
                    try:
                        found.append((os.stat(p).st_mtime, p))
                    except OSError:
                        pass
        return found

    @staticmethod
    def all(logs, since, now):
        """Replies since a moment. A reply that appears in two logs counts once."""
        seen = {}
        for f in logs:
            if f.latest >= since:
                for k, u in f.messages.items():
                    if since <= u[3] <= now + 5 and (k not in seen or u[2] > seen[k][2]):
                        seen[k] = u
        return seen.values()

    @staticmethod
    def add(replies):
        a = b = c = 0
        for u in replies:
            a += u[0]
            b += u[1]
            c += u[2]
        return a, b, c

    def read(self, days7=False):
        s, now, found = Shot(), time.time(), self.look()
        t = time.localtime(now)
        midnight = time.mktime((t.tm_year, t.tm_mon, t.tm_mday, 0, 0, 0, 0, 0, -1))
        parts = lambda p: p[len(self.root):].replace('\\', '/').split('/')
        main = sorted((f for f in found if 'subagents' not in parts(f[1]) and 'workflows' not in parts(f[1])), reverse=True)
        recent = [self.log(p) for _, p in ([f for f in main if f[0] > now - 12 * 3600] or main[:3])]
        fresh = [self.log(p) for at, p in found if at >= min(midnight, now - 1500)]

        for u in self.all(fresh, now - 1200, now):
            age = max(0, now - u[3])
            if age < 60:
                s.per_second += u[0] / 60
            s.bars[15 - min(15, int(age / 75))] += u[0]             # 16 bars of 75 seconds
        s.running = sum(now - f.latest < 60 for f in recent)
        s.today = self.add(self.all(fresh, midnight, now))
        if days7:
            s.days7 = self.add(self.all([self.log(p) for at, p in found if at >= now - 7 * 86400], now - 7 * 86400, now))

        try:
            with open(self.limits, encoding='utf-8') as f:
                saved = json.load(f)
        except (OSError, ValueError):
            saved = {}

        def limit(k):
            w = saved.get(k)
            if not w:
                return None
            return (100 if w['resets'] <= now else min(100, max(0, 100 - w['used'])), w['resets'], w['seen'])
        s.five, s.week = limit('five_hour'), limit('seven_day')

        chats = [f for f in recent if f.typed]
        if chats:
            chat = max(chats, key=lambda f: f.typed)
            folder = chat.path[:-len('.jsonl')]
            helpers = [self.log(p) for _, p in found if p.startswith(folder + os.sep)]
            s.has_chat, s.chat = True, self.add(self.all([chat] + helpers, 0, now))
            s.model, s.holds = chat.model, chat.holds
            s.full = ((saved.get('chats') or {}).get(os.path.basename(folder)) or {}).get('full')
        return s


if __name__ == '__main__':                                          # for the tests
    arg = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    r = Reader(arg('--root', os.path.join(os.path.expanduser('~'), '.claude', 'projects')), arg('--status', 'none'))
    if '--print' in sys.argv:
        a = time.time(); s = r.read(True); b = time.time(); r.read(True); c = time.time()
        print(f'rate={s.per_second:.2f} running={s.running} inChat={s.holds} new={s.chat[0]} reread={s.chat[1]} today={s.today[0]} todayReread={s.today[1]} out={s.today[2]} days7={s.days7[0]} first={(b - a) * 1000:.0f}ms next={(c - b) * 1000:.0f}ms')
    else:
        for _ in sys.stdin:
            s = r.read()
            print(round(s.per_second * 60), s.chat[0], s.chat[1], *s.today[:2], s.running, s.holds, flush=True)
