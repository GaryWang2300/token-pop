"""Puts Token Pop on a Windows or Linux computer and opens it. "install.py --remove" takes everything off again."""
import os, shlex, shutil, struct, subprocess, sys

here = os.path.dirname(os.path.abspath(__file__))
FILES = ['token_pop.py', 'reader.py', 'draw.py', 'letters.py', 'system.py', 'install.py', 'limits.py', 'connect.py', 'LICENSE', 'FONT-LICENSE']
MADE = ['icon.png', 'icon.ico', 'limits.json', 'choices.json', 'choices.json.tmp', 'note', 'running']


def find(name):
    above = os.path.dirname(here)
    return next(p for p in [os.path.join(here, name), os.path.join(above, 'font', 'LICENSE') if name == 'FONT-LICENSE' else os.path.join(above, name)] if os.path.exists(p))


def status_line(system, script):
    """The command for Claude Code. On Windows it runs in Git Bash or PowerShell, and this form works in both."""
    if not system.WINDOWS:
        return f'{shlex.quote(system.python())} {shlex.quote(script)}'
    exe = system.python().replace('\\', '/')
    if any(ch in exe for ch in ' ()&\''):                       # PowerShell can't start a quoted program without extra signs that Git Bash rejects
        exe = 'py' if shutil.which('py') else 'python'
    return f'{exe} "{script}"'.replace('\\', '/')


def main():
    if sys.platform == 'darwin': sys.exit('This is the Windows and Linux version. On a Mac, run: zsh install.sh')
    if sys.version_info < (3, 9): sys.exit('Token Pop needs Python 3.9 or later.')
    try:
        import tkinter
    except ImportError:
        sys.exit('Python is missing its window part. On Ubuntu or Debian, run: sudo apt install python3-tk')
    sys.dont_write_bytecode = True
    sys.path[:0] = [here, os.path.dirname(here)]
    import connect, draw, system
    one, home = system.OnlyOne(), system.HOME
    if not one.stop_other(): sys.exit('Token Pop is still open and did not close. Turn it off with its X, then try again.')
    one.file.close()

    if '--remove' in sys.argv:
        for place in ('Startup', 'Programs'): system.shortcut(place, False)
        print(connect.change())
        os.chdir(os.path.expanduser('~'))
        for name in FILES + MADE:
            if os.path.exists(os.path.join(home, name)): os.remove(os.path.join(home, name))
        shutil.rmtree(os.path.join(home, '__pycache__'), ignore_errors=True)
        try: os.rmdir(home)
        except OSError: print('Left alone, because something else is in it:', home)
        print('Token Pop is gone.')
        return

    for name in FILES:
        a, b = find(name), os.path.join(home, name)
        if os.path.abspath(a) != os.path.abspath(b): shutil.copyfile(a, b)
    art = draw.icon(240)
    with open(os.path.join(home, 'icon.png'), 'wb') as f: f.write(art)
    with open(os.path.join(home, 'icon.ico'), 'wb') as f: f.write(struct.pack('<HHHBBBBHHII', 0, 1, 1, 240, 240, 0, 0, 1, 32, len(art), 22) + art)
    folder = os.environ.get('CLAUDE_CONFIG_DIR')
    if folder:                                                  # remembered, because it isn't set when the app opens at login
        import json
        path, c = os.path.join(home, 'choices.json'), {}
        try:
            with open(path, encoding='utf-8') as f: c = json.load(f)
        except (OSError, ValueError): pass
        with open(path, 'w', encoding='utf-8') as f: json.dump({**c, 'claude_folder': os.path.abspath(folder)}, f)
    print(connect.change(status_line(system, os.path.join(home, 'limits.py'))))
    if not system.claude(): print('Claude Code was not found. Token Pop shows numbers once you use it on this computer.')
    if not system.shortcut('Programs', True): print("The shortcut couldn't be made. You can still open it with:", system.python(True), os.path.join(home, 'token_pop.py'))
    if '--no-open' not in sys.argv:
        more = {'creationflags': subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP} if system.WINDOWS else {'start_new_session': True}
        subprocess.Popen([system.python(True), os.path.join(home, 'token_pop.py')], cwd=home, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, **more)
    print('Token Pop is installed. It opens by itself when you log in, and you can find it in your list of apps.')


if __name__ == '__main__': main()
