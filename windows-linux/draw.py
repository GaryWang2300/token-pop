"""Draws the pop-up as a picture, block by block, so it looks the same on every computer. Matches TokenPop.swift."""
import struct, time, zlib
from letters import LETTERS

WIDE, INNER = 75, 63                    # in blocks
ITEMS = {                               # name: (title, height in blocks, explanation)
    'speed': ('Tokens a second', 14, 'New tokens from every chat, averaged over the last minute. It jumps when Claude finishes a step.'),
    'graph': ('Last 20 minutes graph', 16, 'New tokens from every chat over the last 20 minutes. The newest are on the right.'),
    'chat': ('This chat', 10, 'The chat you typed in last, with its helpers. Claude re-reads the chat at every step, and those tokens count for much less.'),
    'full': ('How full this chat is', 16, 'How much of its memory this chat has used. Long chats cost more at every step. Only terminal chats show a percentage.'),
    'model': ('Model in use', 5, 'The model that answered last in this chat.'),
    'today': ('Today, all chats', 10, 'Every Claude Code chat on this computer since midnight, helpers and background chats too. It starts again at 00:00.'),
    'written': ('Written by Claude today', 5, 'Only what Claude wrote and thought since midnight, not what it read.'),
    'days7': ('Last 7 days', 10, 'Every Claude Code chat on this computer in the last 7 days.'),
    'running': ('Chats working now', 5, 'Chats that finished a step in the last minute.'),
    'five': ('5-hour limit', 16, "What is left of your plan's 5-hour limit, from Claude Code's own /usage report. That report shows what is used, so 11% used there is 89% left here."),
    'week': ('Weekly limit', 16, "What is left of your plan's weekly limit, from Claude Code's own /usage report. It covers your whole plan, not just this computer."),
}
THEMES = {'Claude': ('#d97757', '#000000'), 'Mint': ('#3fbf8f', '#06140f'), 'Ocean': ('#4a90e8', '#071226'), 'Grape': ('#9b72e0', '#130a22'), 'Candy': ('#ee6fa6', '#220a17'), 'Paper': ('#d97757', '#faf3ec')}
GEAR = [(3, 1), (3, 5), (1, 3), (5, 3), (2, 2), (4, 2), (2, 4), (4, 4), (3, 2), (2, 3), (4, 3), (3, 4)]
CROSS = [(2, 2), (4, 2), (3, 3), (2, 4), (4, 4), (1, 1), (5, 1), (1, 5), (5, 5)]
GRIP = [(4, 7), (5, 6), (6, 5), (7, 4), (6, 7), (7, 6)]
WHITE, BLACK = (255, 255, 255), (0, 0, 0)
half_up = lambda x: int(x + 0.5)


def rgb(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
def mix(a, b, t): return tuple(x + (y - x) * t for x, y in zip(a, b))
def whole(c): return bytes(min(255, max(0, half_up(x))) for x in c)


def short(n):
    if n >= 999_500_000: return f'{n / 1e9:.1f}B'
    if n >= 999_500: return f'{n / 1e6:.1f}M' if n / 1e6 < 99.95 else f'{n / 1e6:.0f}M'
    if n >= 1000: return f'{n / 1e3:.1f}K' if n / 1e3 < 9.95 else f'{n / 1e3:.0f}K'
    return str(n)


def model_name(s):
    """'claude-opus-5-6' becomes 'Opus 5.6'."""
    p = [x for x in s.replace('claude-', '').split('-') if x and (len(x) < 8 or any(c.isalpha() for c in x))]
    return (p[0].capitalize() + (' ' + '.'.join(p[1:]) if p[1:] else '')) if p else '-'


def clock(at, day=False):
    t = time.localtime(at)
    text = time.strftime('%H:%M', t) if time.strftime('%X', (2026, 1, 1, 15, 0, 0, 3, 1, 0)).startswith('15') else f'{t.tm_hour % 12 or 12}:{t.tm_min:02} {"PM" if t.tm_hour > 11 else "AM"}'
    return ('Mon Tue Wed Thu Fri Sat Sun'.split()[t.tm_wday] + ' ' if day else '') + text


class Look:
    """All colors, worked out from the two chosen ones."""

    def __init__(self, main, back):
        m, k = rgb(main), rgb(back)
        dark = (0.2126 * k[0] + 0.7152 * k[1] + 0.0722 * k[2]) / 255 < 0.45
        text = mix(WHITE, m, 0.07) if dark else mix(BLACK, m, 0.18)
        soft = mix(text, m if dark else k, 0.36 if dark else 0.26)
        self.shell, self.shine, self.shade, self.line = whole(m), whole(mix(m, WHITE, 0.36)), whole(mix(m, BLACK, 0.2)), whole(mix(m, BLACK, 0.58))
        self.screen, self.slot, self.text, self.soft, self.dim = whole(k), whole(mix(k, m, 0.24)), whole(text), whole(soft), whole(mix(k, soft, 0.6))
        bar = lambda b: (whole(b), whole(mix(b, WHITE, 0.5)), whole(mix(b, BLACK, 0.24)), whole(mix(b, WHITE, 0.42) if dark else mix(b, BLACK, 0.5)))
        self.fine, self.low, self.out = bar(mix(m, WHITE, 0.12)), bar(rgb('#ffcb4d')), bar(rgb('#ff5252'))


class Picture:
    """A picture w by h blocks big. One block is u by u screen dots."""
    words = {}

    def __init__(self, w, h, u, fill):
        self.w, self.h, self.u = w * u, h * u, u
        self.dots = bytearray(fill * (self.w * self.h))

    def block(self, x, y, w, h, c):
        x, y, w, h, u = x * self.u, y * self.u, w * self.u, h * self.u, self.u
        x1, y1, x, y = min(self.w, x + w), min(self.h, y + h), max(0, x), max(0, y)
        if x1 > x:
            row = c * (x1 - x)
            for r in range(y, y1):
                a = (r * self.w + x) * 3
                self.dots[a:a + len(row)] = row

    def stepped(self, x, y, w, h, r, c):
        """A box with stepped round corners."""
        for row in range(h):
            e = min(row, h - 1 - row)
            i = 0 if e >= r else r - half_up((r * r - (r - e - 0.5) ** 2) ** 0.5)
            self.block(x + i, y + row, w - 2 * i, 1, c)

    @staticmethod
    def shares(cells, d, size):
        """How much of each screen dot the lit cells cover, when one cell is d screen dots wide."""
        out = [0.0] * size
        for n, v in enumerate(cells):
            if v:
                a, b = n * d, (n + 1) * d
                for i in range(int(a), min(size, int(b) + 1)):
                    out[i] += v * max(0.0, min(b, i + 1) - max(a, i))
        return out

    def text(self, x, y, h, s, c, back, big=1, right=False):
        """Words in a row h blocks high, starting at block x (or ending there)."""
        d, key = big * self.u / 3, (s, self.u, big, c, back)
        rows = self.words.get(key)
        if rows is None:
            bits = [''.join(f'{int(LETTERS.get(ord(ch), LETTERS[63])[r * 2:r * 2 + 2], 16):07b}' for ch in s) for r in range(16)]
            size = int(7 * len(s) * d + 0.999)
            across = [self.shares([b == '1' for b in line], d, size) if '1' in line else None for line in bits]
            rows = []
            for dy in range(int(16 * d + 0.999)):
                total, lit = [0.0] * size, False
                for r in range(int(dy / d), min(16, int((dy + 1) / d) + 1)):
                    part = min((r + 1) * d, dy + 1) - max(r * d, dy)
                    if part > 1e-6 and across[r]:
                        lit, total = True, [t + part * v for t, v in zip(total, across[r])]
                rows.append(b''.join(whole(mix(back, c, min(1, v))) if v else back for v in total) if lit else None)
            if len(self.words) > 400:
                self.words.clear()
            self.words[key] = rows
        left = x * self.u - (half_up(7 * len(s) * d) if right else 0)
        top = y * self.u + int((h * self.u - 14 * d) / 2) - half_up(d)          # letters are 11 up and 3 down from the baseline
        for n, row in enumerate(rows):
            if row and 0 <= top + n < self.h:
                a = ((top + n) * self.w + left) * 3
                self.dots[a:a + len(row)] = row

    def ppm(self): return b'P6 %d %d 255\n' % (self.w, self.h) + bytes(self.dots)

    def png(self, clear=None):
        """clear: a color to save as see-through."""
        size, dots = 3, self.dots
        if clear:
            size = 4
            dots = b''.join(bytes(self.dots[i:i + 3]) + (b'\0' if self.dots[i:i + 3] == clear else b'\xff') for i in range(0, len(self.dots), 3))
        raw = b''.join(b'\0' + bytes(dots[r * self.w * size:(r + 1) * self.w * size]) for r in range(self.h))
        part = lambda k, d: struct.pack('>I', len(d)) + k + d + struct.pack('>I', zlib.crc32(k + d))
        return b'\x89PNG\r\n\x1a\n' + part(b'IHDR', struct.pack('>IIBBBBB', self.w, self.h, 8, 6 if clear else 2, 0, 0, 0)) + part(b'IDAT', zlib.compress(raw, 9)) + part(b'IEND', b'')


def items(c): return [i for i in c['order'] if i in c['shown']]
def tall_row(i, c): return 5 if i in ('chat', 'today', 'days7') and not c['reread'] else ITEMS[i][1]
def strip(c): return 0 if items(c)[:1] == ['speed'] else 8             # the buttons sit beside the speed, or get a strip of their own
def foot(c): return 3 if items(c) and not c['locked'] and tall_row(items(c)[-1], c) == 5 else 0      # room for the resize grip
def tall(c): n = items(c); return 12 + strip(c) + foot(c) + sum(tall_row(i, c) for i in n) + 3 * max(0, len(n) - 1) + (0 if n else 1)
def critter_at(c):
    """Where the creature stands, in blocks from the top left, or None."""
    y = 6 + strip(c)
    for i in items(c):
        if i == 'speed':
            return (6, y) if c['creature'] else None
        y += tall_row(i, c) + 3
    return None


def critter(p, l, frame, awake, x=0, y=0, floor=True):
    """It walks while tokens are being used, and naps when nothing is happening."""
    step, ox, oy, feet = awake and frame % 2 == 1, x, y, y + 12
    y = oy + (0 if step else 1)
    b = lambda bx, by, w, h, c: p.block(ox + bx, by, w, h, c)
    for n, x in enumerate((4, 6, 9, 11)):
        b(x, y + 8, 1, feet - (y + 8) - (1 if awake and (n + frame) % 2 == 0 else 0), l.shade)
    b(3, y, 10, 8, l.shell); b(3, y, 10, 1, l.shine); b(3, y, 1, 6, l.shine); b(12, y + 1, 1, 7, l.shade); b(3, y + 7, 10, 1, l.shade)
    a, z = y + (3 if step else 4), y + (5 if step else 4)
    b(1, a, 2, 2, l.shade); b(1, a, 2, 1, l.shell); b(13, z, 2, 2, l.shade); b(13, z, 2, 1, l.shell)
    if awake and frame % 9 != 7:
        b(5, y + 2, 1, 2, l.line); b(10, y + 2, 1, 2, l.line)          # eyes, with a blink now and then
    else:
        b(5, y + 3, 2, 1, l.line); b(9, y + 3, 2, 1, l.line)
    b(4, y + 5, 1, 1, l.fine[1]); b(11, y + 5, 1, 1, l.fine[1])
    if not awake and frame % 4 == 1:
        b(13, oy + 2, 1, 1, l.soft)
    elif not awake and frame % 4:
        b(13, oy, 3, 1, l.soft); b(15, oy + 1, 1, 1, l.soft); b(14, oy + 2, 1, 1, l.soft); b(13, oy + 3, 3, 1, l.soft)
    if floor:
        for x in range(16):
            if (x + (frame if awake else 0)) % 4:
                b(x, feet, 1, 1, l.slot)                               # the ground slides by


def critter_picture(c, u, frame, awake):
    l = Look(c['main'], c['back'])
    p = Picture(16, 13, u, l.screen)
    critter(p, l, frame, awake)
    return p


def pop(c, s, u, now, hover=False, clear=None):
    """The whole pop-up, without the creature. clear: the color for what lies outside its round corners."""
    l, h = Look(c['main'], c['back']), tall(c)
    p = Picture(WIDE, h, u, clear or l.line)
    p.stepped(0, 0, WIDE, h, 6, l.line); p.stepped(1, 1, WIDE - 2, h - 2, 5, l.shade); p.stepped(1, 1, WIDE - 2, h - 3, 5, l.shine)
    p.stepped(1, 2, WIDE - 2, h - 4, 5, l.shell); p.stepped(2, 2, WIDE - 4, h - 4, 4, l.screen)
    X = 6
    word = lambda x, y, t, color, **k: p.text(x, y, k.pop('high', 5), t, color, l.screen, **k)

    def line(y, a, b, color=None):
        word(X, y, a, l.text); word(X + INNER, y, b, color or l.text, right=True)

    def total(y, name, t, none=None):
        line(y, name, '-' if none else short(t[0]))
        if c['reread']: word(X, y + 5, none or f'plus {short(t[1])} re-read', l.soft)

    def gauge(y, name, value, percent, k, note):
        """16 cells, each 3 blocks wide with a gap of 1."""
        line(y, name, value or '-', k[3] if value else l.soft)
        full = max(1, half_up(min(100, percent) / 100 * 48)) if percent > 0 else 0
        for n in range(48):
            x = X + n + n // 3
            p.block(x, y + 6, 1, 4, l.slot)
            if n < full: p.block(x, y + 6, 1, 1, k[1]); p.block(x, y + 7, 1, 2, k[0]); p.block(x, y + 9, 1, 1, k[2])
        word(X, y + 11, note, l.soft)

    def limit(y, name, v, week):
        left = v[0] if v else 0
        note = 'Not known yet' if not v else 'Full again' if v[1] <= now else f'Last checked {clock(v[2])}' if now - v[2] > 900 else f'Resets {clock(v[1], week)}'
        gauge(y, name, f'{int(left)}% left' if v else None, left, l.fine if left > 40 else l.low if left > 15 else l.out, note)

    y = 6 + strip(c)
    for i in items(c):
        if i == 'speed':
            x = X + (20 if c['creature'] else 0)
            word(x, y, '<1' if 0 < s.per_second < 1 else short(half_up(s.per_second)), l.text, big=3, high=9); word(x, y + 9, 'tokens a second', l.soft)
        elif i == 'graph':
            line(y, 'Last 20 min', short(sum(s.bars))); top = max(1, max(s.bars))
            for n, v in enumerate(s.bars):
                x, b = X + n * 4, max(1, half_up(v / top * 9)) if v else 0
                p.block(x, y + 15, 3, 1, l.slot)
                if b: p.block(x, y + 15 - b, 3, b, l.fine[0]); p.block(x, y + 15 - b, 3, 1, l.fine[1]); p.block(x, y + 14, 3, 1, l.fine[2] if b > 1 else l.fine[0])
        elif i == 'chat': total(y, 'This chat', s.chat, None if s.has_chat else 'No chat yet')
        elif i == 'today': total(y, 'Today, all chats', s.today)
        elif i == 'days7': total(y, 'Last 7 days', s.days7)
        elif i == 'model': line(y, 'Model', model_name(s.model))
        elif i == 'written': line(y, 'Written today', short(s.today[2]))
        elif i == 'running': line(y, 'Working now', f'{s.running} chat{"" if s.running == 1 else "s"}')
        elif i == 'full':
            f = s.full or 0
            gauge(y, 'Chat fullness', None if s.full is None else f'{half_up(f)}% full', f, l.fine if f < 60 else l.low if f < 85 else l.out, f'Holds {short(s.holds)} now' if s.has_chat else 'No chat yet')
        elif i == 'five': limit(y, '5-hour limit', s.five, False)
        elif i == 'week': limit(y, 'Weekly limit', s.week, True)
        y += tall_row(i, c) + 3

    for x, dots in ((WIDE - 19, GEAR), (WIDE - 11, CROSS)):
        if hover: p.stepped(x, 4, 7, 7, 1, l.shell); p.block(x + 1, 4, 5, 1, l.shine); p.block(x + 1, 10, 5, 1, l.shade)
        for a, b in dots: p.block(x + a, 4 + b, 1, 1, l.line if hover else l.dim)
    if not c['locked']:
        for a, b in GRIP: p.block(WIDE - 12 + a, h - 12 + b, 1, 1, l.shine if hover else l.dim)
    return p


def icon(size=240):
    """The app's icon as a PNG, size by size dots (a multiple of 24)."""
    l, clear = Look(*THEMES['Claude']), b'\1\2\3'
    p = Picture(24, 24, size // 24, clear)
    p.stepped(1, 1, 22, 22, 5, l.shell); p.stepped(2, 2, 20, 20, 4, l.screen); critter(p, l, 0, True, 4, 5, False)
    return p.png(clear)
