"""Finds the programs the styles need, on any computer. Own places can be given with S2M_BLENDER, S2M_FFMPEG, S2M_BROWSER."""
import contextlib, glob, os, shutil, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, "fonts", "Sora-ExtraBold.ttf")
HID = getattr(subprocess, "CREATE_NO_WINDOW", 0)                     # no black windows on Windows
_win = [os.environ.get(k, "") for k in ("ProgramFiles", "ProgramFiles(x86)", "LocalAppData")]


def _version(path):
    return [int(n) for n in "".join(c if c.isdigit() else " " for c in os.path.basename(os.path.dirname(path))).split()] or [0]


def _find(env, names, places):
    own = os.environ.get(env)
    if own:
        return own if os.path.isfile(own) else None
    for n in names:
        if shutil.which(n):
            return shutil.which(n)
    return next((p for p in places if p and os.path.isfile(p)), None)


def blender():
    places = [p for w in _win if w for p in glob.glob(os.path.join(w, "Blender Foundation", "Blender*", "blender.exe"))]
    places = sorted(places, key=_version, reverse=True)              # the newest one first
    places += ["/Applications/Blender.app/Contents/MacOS/Blender", "/snap/bin/blender", "/usr/bin/blender"]
    return _find("S2M_BLENDER", ["blender"], places)


def ffmpeg():
    return _find("S2M_FFMPEG", ["ffmpeg"], ["C:/ffmpeg/bin/ffmpeg.exe", "/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg"])


def ffprobe():
    f = ffmpeg()
    if f:
        near = os.path.join(os.path.dirname(f), os.path.basename(f).replace("ffmpeg", "ffprobe"))
        if os.path.isfile(near):
            return near
    return shutil.which("ffprobe")


def browser():
    places = [os.path.join(w, *p) for p in (("Google", "Chrome", "Application", "chrome.exe"), ("Microsoft", "Edge", "Application", "msedge.exe")) for w in _win if w]
    places += ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"]
    return _find("S2M_BROWSER", ["google-chrome", "chromium", "chromium-browser", "microsoft-edge"], places)


@contextlib.contextmanager
def folder(inside=None):
    """a folder for a short time. Python's own (tempfile) sets special rights on Windows, and what a browser writes there cannot always be deleted again"""
    path = os.path.join(inside or tempfile.gettempdir(), "s2m_%d_%d" % (os.getpid(), time.time_ns()))
    os.mkdir(path)
    try:
        yield path
    finally:
        for _ in range(12):
            shutil.rmtree(path, ignore_errors=True)
            if not os.path.exists(path):
                break
            time.sleep(.4)                                           # a closing browser holds its files a little longer


def need(name):
    """path of a program, or a clear message"""
    path = globals()[name]()
    if not path:
        where = dict(blender="https://www.blender.org/download/", ffmpeg="https://ffmpeg.org/download.html", ffprobe="https://ffmpeg.org/download.html", browser="Google Chrome or Microsoft Edge")
        sys.exit("%s was not found. Get it here: %s (or give its place in S2M_%s)" % (name, where[name], name.upper()))
    return path
