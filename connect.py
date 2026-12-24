"""Connects limits.py to Claude Code's status line, or takes it out again. Never touches anyone else's status line."""
import json, os, shutil, sys, time

def folder(): return os.environ.get('CLAUDE_CONFIG_DIR') or os.path.join(os.path.expanduser('~'), '.claude')
def ours(line): c = str((line or {}).get('command', '')) if isinstance(line, dict) else ''; return 'limits.py' in c and ('Token Pop' in c or 'token-pop' in c)

def change(command=None, where=None):
    """With a command: connect. Without: take ours out. Returns what happened, in words."""
    p = os.path.join(where or folder(), 'settings.json')
    if os.path.exists(p):
        try:
            with open(p, encoding='utf-8-sig') as f: s = json.load(f)
            if not isinstance(s, dict): raise ValueError
        except (ValueError, OSError): return "Claude Code's settings file couldn't be read, so it was left alone. Plan limits will not show."
    elif command: s = {}
    else: return 'Nothing to take out.'
    now, want = s.get('statusLine'), {'type': 'command', 'command': command}
    if command:
        if now == want: return 'Plan limits already connected.'
        if now and not ours(now): return 'You already have a status line, so it was left alone. Plan limits will not show.'
        s['statusLine'] = want
    else:
        if not ours(now): return 'Nothing to take out.'
        del s['statusLine']
    p = os.path.realpath(p); os.makedirs(os.path.dirname(p), exist_ok=True); t = p + '.token-pop-tmp'
    if os.path.exists(p): shutil.copy2(p, p + time.strftime('.before-token-pop-%Y%m%d-%H%M%S'))
    with open(t, 'w', encoding='utf-8') as f: json.dump(s, f, indent=2, ensure_ascii=False)
    if os.path.exists(p): shutil.copymode(p, t)
    os.replace(t, p); return 'Plan limits connected.' if command else 'Plan limits disconnected.'

if __name__ == '__main__': print(change(sys.argv[1] if len(sys.argv) > 1 else None))
