"""What differs between Windows and Linux: folders, shortcuts, opening at login, and the edges of the screen."""
import os, re, shutil, subprocess, sys, time

WINDOWS = os.name == 'nt'
HOME = os.environ.get('TOKEN_POP_HOME') or os.path.join(os.path.expanduser('~'), '.token-pop')     # the app, its settings and the limits
HERE = os.path.dirname(os.path.abspath(__file__))
INSTALLED = os.path.normcase(os.path.realpath(HERE)) == os.path.normcase(os.path.realpath(HOME))
CONFIG = os.environ.get('XDG_CONFIG_HOME') or os.path.join(os.path.expanduser('~'), '.config')
DATA = os.environ.get('XDG_DATA_HOME') or os.path.join(os.path.expanduser('~'), '.local', 'share')


def python(windowed=False):
    """The Python that runs this, without a virtual environment that might be deleted later."""
    p = getattr(sys, '_base_executable', None) or sys.executable
    if WINDOWS:
        w = os.path.join(os.path.dirname(p), 'pythonw.exe' if windowed else 'python.exe')
        return w if os.path.exists(w) else p
    return p


def shortcut(place, on):
    """A way to open Token Pop. place: 'Startup' (at login) or 'Programs' (the menu of apps). Returns whether it is there now."""
    app = os.path.join(HOME, 'token_pop.py')
    if WINDOWS:
        script = ("$f = Join-Path ([Environment]::GetFolderPath($env:TP_PLACE)) 'Token Pop.lnk'\n"
                  "if ($env:TP_ON) { $s = (New-Object -ComObject WScript.Shell).CreateShortcut($f); $s.TargetPath = $env:TP_EXE; $s.Arguments = '\"' + $env:TP_APP + '\"'\n"
                  "$s.WorkingDirectory = $env:TP_DIR; $s.IconLocation = $env:TP_ICON; $s.Description = 'Shows Claude Code token use'; $s.Save() }\n"
                  "elseif (Test-Path -LiteralPath $f) { Remove-Item -LiteralPath $f }\nif (Test-Path -LiteralPath $f) { 'there' }")
        env = {**os.environ, 'TP_PLACE': place, 'TP_ON': '1' if on else '', 'TP_EXE': python(True), 'TP_APP': app, 'TP_DIR': HOME, 'TP_ICON': os.path.join(HOME, 'icon.ico')}
        r = subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command', script], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW, timeout=60)
        return b'there' in r.stdout
    f = os.path.join(*((CONFIG, 'autostart') if place == 'Startup' else (DATA, 'applications')), 'token-pop.desktop')
    if on:
        os.makedirs(os.path.dirname(f), exist_ok=True)
        quote = lambda s: '"' + re.sub(r'(["`$\\])', r'\\\1', s).replace('\\', '\\\\').replace('%', '%%') + '"'
        with open(f, 'w', encoding='utf-8') as h:
            h.write(f'[Desktop Entry]\nType=Application\nName=Token Pop\nComment=Shows Claude Code token use\nExec={quote(python())} {quote(app)}\nIcon={os.path.join(HOME, "icon.png")}\nTerminal=false\nCategories=Utility;\n')
    elif os.path.exists(f):
        os.remove(f)
    return os.path.exists(f)


def claude():
    """Where Claude Code is."""
    home = os.path.expanduser('~')
    names = ['claude.exe', 'claude.cmd'] if WINDOWS else ['claude']
    folders = [os.path.join(home, '.local', 'bin'), os.path.join(os.environ.get('APPDATA', home), 'npm'), '/usr/local/bin', os.path.join(home, '.npm-global', 'bin'), os.path.join(home, '.claude', 'local'), '/home/linuxbrew/.linuxbrew/bin', '/usr/bin']
    return next((p for p in [shutil.which(n) for n in names] + [os.path.join(d, n) for d in folders for n in names] if p and os.path.isfile(p)), None)


def sharp():
    """Asks Windows for real screen dots, so nothing gets blurry on scaled screens. Call it before the first window."""
    if WINDOWS:
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass


def calm():
    """Whether the computer is set to show fewer animations."""
    if WINDOWS:
        import ctypes
        on = ctypes.c_int(1)
        ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(on), 0)
        return not on.value
    try:
        r = subprocess.run(['gsettings', 'get', 'org.gnome.desktop.interface', 'enable-animations'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=3)
        return r.stdout.strip() == b'false'
    except (OSError, subprocess.SubprocessError):
        return False


def screens(root):
    """(the free part of the main screen, everything on all screens), each as left, top, right, bottom."""
    if WINDOWS:
        import ctypes
        from ctypes import wintypes
        r, m = wintypes.RECT(), ctypes.windll.user32.GetSystemMetrics
        ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(r), 0)
        return (r.left, r.top, r.right, r.bottom), (m(76), m(77), m(76) + m(78), m(77) + m(79))
    all_ = (0, 0, root.winfo_screenwidth(), root.winfo_screenheight())
    free = all_
    try:                                                          # leaves out panels and docks, and picks the main screen
        run = lambda *a: subprocess.run(a, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=3).stdout.decode('utf-8', 'replace')
        main = re.search(r' connected primary (\d+)x(\d+)\+(\d+)\+(\d+)', run('xrandr', '--query'))
        if main:
            w, h, x, y = map(int, main.groups())
            free = (x, y, x + w, y + h)
        area = re.search(r'= (\d+), (\d+), (\d+), (\d+)', run('xprop', '-root', '_NET_WORKAREA'))
        if area:
            x, y, w, h = map(int, area.groups())
            f = (max(free[0], x), max(free[1], y), min(free[2], x + w), min(free[3], y + h))
            if f[2] - f[0] > 300 and f[3] - f[1] > 300:
                free = f
    except (OSError, subprocess.SubprocessError):
        pass
    return free, all_


class OnlyOne:
    """Makes sure one copy runs. A second copy leaves a note for the first and stops."""

    def __init__(self):
        os.makedirs(HOME, exist_ok=True)
        self.note, self.file = os.path.join(HOME, 'note'), open(os.path.join(HOME, 'running'), 'a+b')

    def take(self):
        try:
            if WINDOWS:
                import msvcrt
                self.file.seek(0)
                msvcrt.locking(self.file.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError:
            return False

    def tell(self, word):
        with open(self.note, 'w') as f:
            f.write(word)

    def told(self):
        try:
            with open(self.note) as f:
                word = f.read()
            os.remove(self.note)
            return word
        except OSError:
            return ''

    def stop_other(self):
        """Asks a running copy to close. True once none is running."""
        for n in range(60):
            if self.take():
                self.told()
                return True
            if n % 10 == 0:
                self.tell('quit')
            time.sleep(0.1)
        return False
