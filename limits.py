#!/usr/bin/python3
"""Keeps the plan limits for Token Pop up to date, in one small file. It runs in two ways:
- limits.py --check CLAUDE   Token Pop does this about once a minute. It asks Claude Code for its own /usage report, which uses no tokens.
- limits.py                  Claude Code does this after each reply (its "status line"). It also tells how full the chat is."""
import datetime, json, os, re, subprocess, sys, tempfile, time

here = os.path.dirname(os.path.abspath(__file__))
out = os.environ.get('TOKEN_POP_FILE') or (os.path.expanduser('~/Library/Application Support/Token Pop/limits.json') if sys.platform == 'darwin' else os.path.join(here, 'limits.json'))
MONTHS = 'jan feb mar apr may jun jul aug sep oct nov dec'.split()


def when(text, now):
    """'Dec 24 at 10:30pm' or '10:30pm' as seconds since 1970. Claude Code writes it in this computer's own time zone."""
    m = re.search(r'resets (?:([A-Za-z]{3})[a-z]* (\d+)(?:,? (?:at )?|$))?(?:(\d+)(?::(\d+))?\s*([ap]m))?', text)
    if not m or not (m[1] or m[3]):
        return None
    t = datetime.datetime.fromtimestamp(now)
    hour = int(m[3]) % 12 + (12 if m[5] == 'pm' else 0) if m[3] else 0
    try:
        d = t.replace(hour=hour, minute=int(m[4] or 0), second=0, microsecond=0)
        if m[1]:
            d = d.replace(month=MONTHS.index(m[1].lower()) + 1, day=int(m[2]))
            if d < t - datetime.timedelta(days=60):
                d = d.replace(year=d.year + 1)              # asked in December, resets in January
        elif d < t - datetime.timedelta(minutes=2):
            d += datetime.timedelta(days=1)
    except ValueError:
        return None
    return d.timestamp()


def report(text, now):
    """Picks the two limits out of Claude Code's /usage report."""
    found = {}
    for key, name in (('five_hour', r'Current session'), ('seven_day', r'Current week(?: \(all models\))?')):
        m = re.search(r'^\s*' + name + r':\s*(\d+(?:\.\d+)?)% used(.*)$', text, re.M)
        if m:
            found[key] = {'used': float(m[1]), 'resets': when(m[2], now)}
    return found


def ask(claude):
    """Runs Claude Code's own /usage command. No chat is started, nothing is saved, and hooks and add-ons stay off."""
    env = {k: v for k, v in os.environ.items() if not k.startswith('CLAUDE') or k in ('CLAUDE_CONFIG_DIR', 'CLAUDE_CODE_OAUTH_TOKEN')}
    env['DISABLE_AUTOUPDATER'] = '1'
    r = subprocess.run([claude, '-p', '/usage', '--no-session-persistence', '--strict-mcp-config', '--setting-sources', ''], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                       timeout=30, env=env, cwd=os.path.dirname(out), creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    return r.stdout.decode('utf-8', 'replace')


def load():
    try:
        with open(out, encoding='utf-8') as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def save(d):
    os.makedirs(os.path.dirname(out), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(out))
    with os.fdopen(fd, 'w') as f:
        json.dump(d, f)
    for _ in range(25):                                     # Windows refuses for a moment while Token Pop is reading the file
        try:
            return os.replace(tmp, out)
        except PermissionError:
            time.sleep(0.02)
    os.remove(tmp)


def from_report(d, found, now):
    """The report is what Claude itself shows, so it always wins."""
    for k, w in found.items():
        o, resets = d.get(k) or {}, w['resets']
        if resets is None:                                  # nothing used yet, so no reset time either
            resets = o.get('resets', 0) if o.get('resets', 0) > now else 0
        elif abs(o.get('resets', 0) - resets) < 120:
            resets = o['resets']                            # the same moment, but known to the second
        d[k] = {'used': w['used'], 'resets': resets, 'seen': now, 'checked': now}


def from_status_line(d, sent, now):
    """Quicker than the report, but it can run a point behind, and another open chat may still hold older numbers. So it can only add."""
    for k in ('five_hour', 'seven_day'):
        w = (sent.get('rate_limits') or {}).get(k) or {}
        used, resets, o = w.get('used_percentage'), w.get('resets_at'), d.get(k) or {}
        if used is None or not resets or resets <= now or o.get('resets', 0) > resets + 300:
            continue
        same = abs(o.get('resets', 0) - resets) <= 300
        if same and o.get('used', 0) > used and now - max(o.get('seen', 0), o.get('checked', 0)) < 600:
            continue
        d[k] = {'used': float(used), 'resets': float(resets), 'seen': now, 'checked': o.get('checked', 0) if same else 0}
    full, chat = (sent.get('context_window') or {}).get('used_percentage'), sent.get('session_id')
    if chat and full is not None:
        chats = {**(d.get('chats') or {}), chat: {'full': float(full), 'seen': now}}
        d['chats'] = dict(sorted(chats.items(), key=lambda c: -c[1]['seen'])[:12])      # the 12 newest chats


def check(claude):
    os.makedirs(os.path.dirname(out), exist_ok=True)
    found = report(ask(claude), time.time())
    if found:
        d = load()
        from_report(d, found, time.time())
        save(d)
    return bool(found)


def main():
    if '--check' in sys.argv:
        return 0 if check(sys.argv[sys.argv.index('--check') + 1]) else 1
    try:
        sent = json.loads(sys.stdin.buffer.read().decode('utf-8-sig'))
    except ValueError:
        return 0
    if isinstance(sent, dict):
        old = load()
        d = dict(old)
        from_status_line(d, sent, time.time())
        if d != old:
            save(d)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, subprocess.SubprocessError):
        sys.exit(1)
