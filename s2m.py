"""S2M text effects: 3D words without background, made on your own computer.

  python s2m.py doctor                                       is everything here that is needed?
  python s2m.py styles [name]                                the styles, or all settings of one
  python s2m.py make  --style wave-fabric --text "HAPPY|NEW YEAR" --colors "#0fd96c|#ff8a0a" --out out/title
  python s2m.py place --video my.mp4 --clip out/title/clip.mov --at 3 --out my_with_title.mp4

"python s2m.py make --help" shows every option. If a render stops, the same command goes on where it was."""
import argparse, glob, json, os, re, shutil, subprocess, sys, time

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(ROOT, "core"))
import tools

SIZES = {"wide": (1920, 1080), "tall": (1080, 1920), "square": (1080, 1080), "portrait": (1080, 1350), "4k": (3840, 2160)}


def styles():
    out = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "styles", "*", "style.json"))):
        s = json.load(open(f, encoding="utf-8"))
        s["id"], s["folder"] = os.path.basename(os.path.dirname(f)), os.path.dirname(f)
        out[s["id"]] = s
    return out


def colour(c):
    from PIL import ImageColor
    try:
        return "#%02x%02x%02x" % ImageColor.getrgb(c.strip())[:3]
    except ValueError:
        sys.exit("unknown colour: %s (use names such as gold or red, or #rrggbb)" % c)


def lines_of(text, colors):
    """A|B C with colours: "x|y,z" = by line, then by word; "x,y" = by line if there are as many, else word after word"""
    rows = [" ".join(t.split()) for t in re.split(r"\||\n|\\n", text)]
    rows = [t for t in rows if t]
    if not rows:
        sys.exit("no text")
    if "|" in colors:
        by = [[colour(c) for c in q.split(",") if c.strip()] or ["#ffffff"] for q in colors.split("|")]
        return [dict(text=t, lights=[by[min(k, len(by) - 1)][min(i, len(by[min(k, len(by) - 1)]) - 1)] for i in range(len(t.split()))]) for k, t in enumerate(rows)]
    c, n, out = [colour(v) for v in colors.split(",") if v.strip()] or ["#ffffff"], 0, []
    for k, t in enumerate(rows):
        words = len(t.split())
        out.append(dict(text=t, lights=[c[k]] * words if len(c) == len(rows) else [c[(n + i) % len(c)] for i in range(words)]))
        n += words
    return out


def font_file(name):
    """a font file, or the name of an installed font ("Poppins", "Poppins Bold")"""
    if not name:
        return None
    if os.path.isfile(name):
        if not name.lower().endswith((".ttf", ".otf")):
            sys.exit("the font must be a .ttf or .otf file")
        return os.path.abspath(name)
    from PIL import ImageFont
    home, want, best = os.path.expanduser("~"), name.lower().split(), None
    places = [os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts"), os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts"), "/Library/Fonts", "/System/Library/Fonts", os.path.join(home, "Library", "Fonts"), "/usr/share/fonts", os.path.join(home, ".fonts"), os.path.join(home, ".local", "share", "fonts")]
    for f in (f for p in places if p and os.path.isdir(p) for e in ("ttf", "otf", "TTF", "OTF") for f in glob.glob(os.path.join(p, "**", "*." + e), recursive=True)):
        try:
            family, kind = ImageFont.truetype(f, 20).getname()
        except (OSError, TypeError):
            continue
        full = "%s %s" % (family, kind or "")
        if all(w in full.lower().split() for w in want):
            rank = (len(full.split()) - len(want) - 2 * any(w in full.lower() for w in ("extrabold", "bold")) - any(w in full.lower() for w in ("black", "heavy")) + 3 * ("italic" in full.lower() and "italic" not in want), len(f))
            if best is None or rank < best[0]:
                best = (rank, f, full)
    if not best:
        sys.exit("font not found: %s (give the .ttf or .otf file)" % name)
    print("font:", best[2], flush=True)
    return best[1]


def settings_of(style, given):
    known, out = {s["key"]: s for s in style.get("settings", [])}, {}
    for g in given or []:
        k, _, v = g.partition("=")
        if k not in known:
            sys.exit("%s has no setting %s. It has: %s" % (style["id"], k, ", ".join(known) or "none"))
        s, d = known[k], known[k]["default"]
        if isinstance(d, bool):
            if v.lower() not in ("true", "false", "yes", "no", "1", "0"):
                sys.exit("%s: true or false" % k)
            v = v.lower() in ("true", "yes", "1")
        elif isinstance(d, (int, float)):
            try:
                v = float(v)
            except ValueError:
                sys.exit("%s: a number" % k)
            if not s.get("min", -1e9) <= v <= s.get("max", 1e9):
                sys.exit("%s: %g to %g" % (k, s["min"], s["max"]))
            v = int(v) if v == int(v) else v
        elif "options" in s and v not in s["options"]:
            sys.exit("%s: %s" % (k, ", ".join(s["options"])))
        elif re.fullmatch("#?[0-9a-fA-F]{6}", str(d)) and d:
            v = colour(v)
        out[k] = v.replace("\\n", "\n") if isinstance(v, str) else v
    return out


def size_of(text, draft):
    if text in SIZES:
        w, h = SIZES[text]
    else:
        m = re.fullmatch(r"(\d+)[xX*](\d+)", text)
        if not m:
            sys.exit("size: %s, or WIDTHxHEIGHT" % ", ".join(SIZES))
        w, h = int(m[1]), int(m[2])
    if draft:
        k = max(1 / 3, 240 / min(w, h))
        w, h = (round(v * min(k, 1) / 2) * 2 for v in (w, h))
    if w % 2 or h % 2 or not (240 <= w <= 4096 and 240 <= h <= 4096):
        sys.exit("size: even numbers from 240 to 4096")
    return w, h


def say_time(s):
    return "%d seconds" % s if s < 90 else "%d minutes" % round(s / 60) if s < 5400 else "%.1f hours" % (s / 3600)


def empty(work):
    """takes away the work folder this program made itself; request.json goes last, so that the folder is known as ours until then"""
    for _ in range(20):
        for n in os.listdir(work):
            if n != "request.json":
                p = os.path.join(work, n)
                shutil.rmtree(p, ignore_errors=True)
                if os.path.isfile(p):
                    try:
                        os.remove(p)
                    except OSError:
                        pass
        if os.listdir(work) in ([], ["request.json"]):
            shutil.rmtree(work, ignore_errors=True)
            return True
        time.sleep(.5)                                            # a browser that is just closing still holds its files
    return False


def make(a):
    all_ = styles()
    if a.style not in all_:
        sys.exit("unknown style %s. There are: %s" % (a.style, ", ".join(all_)))
    S, out = all_[a.style], os.path.abspath(a.out)
    work = os.path.join(out, "work")
    size = size_of(a.size, a.draft)
    low, high = S.get("seconds_range", (0, 99))
    seconds = a.seconds or S["seconds"]
    if S["seconds"] and not low <= seconds <= high:
        sys.exit("%s takes %d to %d seconds" % (S["name"], low, high))
    job = dict(style=a.style, size=size, seconds=seconds, speed=a.speed, font=font_file(a.font), lines=lines_of(a.text or S["text"], a.colors or S["colors"]), settings=settings_of(S, a.set))
    if S.get("look"):
        job["look"] = S["look"]
    if a.picture:
        if not S.get("picture"):
            sys.exit("only these styles take a picture: " + ", ".join(k for k, s in all_.items() if s.get("picture")))
        job["picture"], job["mask"] = os.path.abspath(a.picture), os.path.abspath(a.mask) if a.mask else None
    back = a.background or "none"
    if back == "studio":
        if not S.get("studio"):
            sys.exit(S["name"] + " has no room of its own; give a colour, a picture or a film")
        job["studio"] = True
    elif back != "none":
        back = os.path.abspath(back) if os.path.isfile(back) else colour(back)
        if S.get("photo") and back.lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".bmp")):
            job["photo"] = back                                   # this style lays its light and shadow on the photo itself
    if a.sound in ("effects", "silent"):
        job["sound"] = dict(mode=a.sound)
    else:
        if not os.path.isfile(a.sound):
            sys.exit("sound: effects, silent, or a music file")
        job["sound"] = dict(mode="both" if a.keep_effects else "music", file=os.path.abspath(a.sound), start=a.sound_start, volume=a.volume)
    for f in filter(None, (job.get("picture"), job.get("mask"))):
        if not os.path.isfile(f):
            sys.exit("file not found: " + f)
    for n in ["ffmpeg", "ffprobe"] + [n for n in S["needs"] if n != "gpu"]:
        tools.need(n)
    if not job.get("picture"):
        import letters
        lost = letters.unknown("".join(l["text"] for l in job["lines"]), job["font"] or tools.FONT)
        if lost:
            sys.exit("no font on this computer has these letters: %s\nGive a font file that has them, for example --font NotoSansTelugu-ExtraBold.ttf (free: https://fonts.google.com/noto)%s" % (" ".join(lost), "\nor install fonts for all scripts, on Ubuntu and Debian: sudo apt install fonts-noto-core" if sys.platform.startswith("linux") else ""))
    request, old = os.path.join(work, "request.json"), None
    if os.path.exists(request):
        old = json.load(open(request, encoding="utf-8"))
    elif os.path.isdir(work) and os.listdir(work):
        sys.exit("%s holds files of something else; choose another --out" % work)
    job = json.loads(json.dumps(job))
    if old and old != job:
        print("another text or setting than last time: starting afresh", flush=True)
        if not empty(work):
            sys.exit("files in %s are in use. Is another render still running?" % work)
    os.makedirs(work, exist_ok=True)
    json.dump(job, open(request, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    test = a.test and ",".join(str(round(float(t) * 30)) for t in a.test.split(","))
    t0, first, n, total = time.time(), None, 0, 0
    if S["seconds"]:
        k = size[0] * size[1] / 2073600
        guess = S["time"]["start"] + S["time"]["picture"] * max(k, .06) * (len(test.split(",")) if test else seconds * 30)
        print("%s, %dx%d, %g seconds. About %s on a GTX 1650 Ti." % (S["name"], *size, seconds, say_time(guess)), flush=True)
    cmd = [sys.executable, "-B", os.path.normpath(os.path.join(S["folder"], S["engine"])), "--title", request, "--out", work, *(["--test", test] if test else [])]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1", S2M_TOGETHER="1"), stdin=subprocess.PIPE, start_new_session=os.name != "nt", creationflags=tools.HID)
    for l in p.stdout:
        l = l.rstrip()
        m = re.fullmatch(r"stage: pictures (\d+) of (\d+)", l)
        if m:
            total = int(m[1])
            print("%d pictures to make" % total, flush=True)
        elif re.match(r"frame \d+", l):
            n += 1
            first = first or time.time()
            if total and n > 1 and (n % max(total // 20, 1) == 0 or n == total):
                print("picture %d of %d, about %s left" % (n, total, say_time((time.time() - first) / (n - 1) * (total - n))), flush=True)
        elif l:
            print(l, flush=True)
    if p.wait():
        sys.exit("it stopped before the end. If no reason stands above, the same command goes on where it was.")
    import clip
    done, wav = os.path.join(work, "done"), os.path.join(work, "audio.wav")
    real = json.load(open(os.path.join(work, "title.json"), encoding="utf-8"))
    frames, clear = round(real["seconds"] * 30), not (job.get("studio") or job.get("photo"))
    if test:
        made = []
        for f in (int(v) for v in test.split(",")):
            src = os.path.join(done, "f_%04d.png" % f)
            if os.path.exists(src):
                made.append(os.path.join(out, "still_%04d.png" % f))
                shutil.copyfile(src, made[-1])
        print("stills:", *made, sep="\n  ")
        return
    c = clip.check(done, frames, clear)
    if not c["passed"]:
        sys.exit("NOT GOOD: " + "; ".join(c["faults"]))
    print("stage: clips", flush=True)
    kinds, files = [f for f in a.formats.split(",") if f], []
    if clear:
        clip.make(done, wav, out, kinds)
        files += ["clip." + k for k in kinds]
        ground = os.path.join(work, "board.png")
        clip.board(ground, *size)
        clip.over(done, wav, out, ground, size, "preview.mp4")
        files.append("preview.mp4")
        if back != "none":
            clip.over(done, wav, out, back, size, "video.mp4")
            files.append("video.mp4")
    else:
        clip.plain(done, wav, out, "video.mp4")
        files.append("video.mp4")
    for f in files:                                               # every file is opened again and measured
        q = clip.probe(os.path.join(out, f))
        if (q["width"], q["height"]) != tuple(size) or abs(q["frames"] - frames) > 1 or not q["sound"] or q["clear"] != f.startswith("clip."):
            sys.exit("NOT GOOD: %s is not as it should be: %s" % (f, q))
    best = max(range(0, frames, max(frames // 12, 1)), key=lambda i: os.path.getsize(os.path.join(done, "f_%04d.png" % i)))
    shutil.copyfile(os.path.join(done, "f_%04d.png" % best), os.path.join(out, "still.png"))
    json.dump(dict(job, check=c, frames=frames, minutes=round((time.time() - t0) / 60, 1)), open(os.path.join(out, "made.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if not a.keep:
        if not empty(work):
            print("note: the folder %s is no longer needed" % work)
    for x in c["notes"]:
        print("note:", x)
    print("ready after %s: %s" % (say_time(time.time() - t0), out))
    for f in files + ["still.png"]:
        print("  %-12s %.1f MB" % (f, os.path.getsize(os.path.join(out, f)) / 1e6))


def doctor(_):
    good = True
    line = lambda ok, name, more: print("%s %-12s %s" % ("ok  " if ok else "MISSING", name, more))
    line(sys.version_info >= (3, 9), "python", sys.version.split()[0])
    for m, pip in (("cv2", "opencv-python"), ("numpy", "numpy"), ("PIL", "Pillow")):
        try:
            line(True, pip, __import__(m).__version__)
        except ImportError:
            good = False
            line(False, pip, "run: python -m pip install -r requirements.txt")
    for n, use in (("ffmpeg", "every style"), ("ffprobe", "every style"), ("browser", "Wave Fabric, Cube Glow 2D, and scripts such as Telugu or Hindi"), ("blender", "all other styles")):
        p = getattr(tools, n)()
        good &= bool(p)
        line(bool(p), n, p or "not found; needed for " + use)
    b = tools.blender()
    if b:
        code = "import sys,bpy;sys.dont_write_bytecode=True;sys.path.insert(0,%r);print('VERSION',bpy.app.version_string);import in_blender;in_blender.use_gpu(bpy.context.scene)" % os.path.join(ROOT, "core")
        r = subprocess.run([b, "-b", "--factory-startup", "--python-expr", code], capture_output=True, text=True, errors="replace", creationflags=tools.HID).stdout
        for l in r.splitlines():
            if l.startswith("VERSION"):
                v = l.split()[1]
                line(True, "version", "Blender " + v + ("" if v.startswith(("5.2", "5.3")) else "  (tested with 5.2 and 5.3; other versions may not work)"))
            if l.startswith("device"):
                line("CPU" not in l, "graphics", l[7:])
    print("\n" + ("Everything is here." if good else "Some parts are missing; styles that do not need them still work."))


def show(a):
    all_ = styles()
    if not a.name:
        for k, s in all_.items():
            print("%-20s %s\n%20s for: %s\n%20s 10 seconds in Full HD: about %s on a GTX 1650 Ti\n" % (k, s["what"], "", s["good_for"], "", say_time(s["time"]["start"] + 300 * s["time"]["picture"])))
        print("python s2m.py styles NAME   shows all settings of a style")
        return
    if a.name not in all_:
        sys.exit("unknown style. There are: " + ", ".join(all_))
    s = all_[a.name]
    print("%s\n%s\n\nfor:       %s\nlanguages: %s\nneeds:     %s" % (s["name"], s["what"], s["good_for"], s["languages"], ", ".join(s["needs"])))
    if s.get("seconds_range"):
        print("length:    %d to %d seconds" % tuple(s["seconds_range"]))
    if s.get("limits"):
        print("limits:    " + s["limits"])
    if s.get("studio"):
        print("own room:  %s (--background studio)" % s["studio"])
    print("\nsettings, given as --set key=value")
    for q in s.get("settings", []):
        more = "%g to %g" % (q["min"], q["max"]) if "min" in q else " | ".join(str(o).lower() if isinstance(o, bool) else o for o in q["options"]) if "options" in q else ""
        print("  %-20s %-60s %s  [%s]" % (q["key"], q["what"], more, q["default"]))


def place(a):
    import place as p
    p.place(a.video, a.clip, os.path.abspath(a.out), a.at, a.start, a.seconds, a.scale, a.where, a.behind, a.opacity, a.shadow, a.sound, a.volume, a.still)
    print("ready:", os.path.abspath(a.out))


def main():
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="do", required=True)
    sub.add_parser("doctor", help="is everything here that is needed?").set_defaults(run=doctor)
    q = sub.add_parser("styles", help="list the styles, or all settings of one")
    q.add_argument("name", nargs="?")
    q.set_defaults(run=show)
    q = sub.add_parser("make", help="make a clip without background from your text")
    A = q.add_argument
    A("--style", required=True)
    A("--text", help='lines joined with |, for example "HAPPY|NEW YEAR"')
    A("--colors", help='by line and word: "gold|red,blue"; names or #rrggbb')
    A("--font", help="a .ttf/.otf file or the name of an installed font; default Sora ExtraBold")
    A("--size", default="wide", help="wide, tall, square, portrait, 4k or WIDTHxHEIGHT (default wide = 1920x1080)")
    A("--seconds", type=float, help="length")
    A("--speed", type=float, default=1, help="0.5 to 2, for the styles that have it")
    A("--out", required=True, help="folder for the finished files")
    A("--background", help="none (default), studio (the style's own room), a colour, a picture or a film; then video.mp4 is made as well")
    A("--sound", default="effects", help="effects (default), silent, or a music file")
    A("--sound-start", type=float, default=0, help="second of the music to start at")
    A("--volume", type=float, default=80, help="loudness of the music, 0 to 100")
    A("--keep-effects", action="store_true", help="music and effects together")
    A("--picture", help="Cube Glow 2D: a picture in place of text, best a cut-out PNG")
    A("--mask", help="black and white picture: white = the subject of --picture")
    A("--set", action="append", metavar="KEY=VALUE", help="a setting of the style, can be given many times")
    A("--test", metavar="SECONDS", help='only single pictures for a quick look, for example "1.5,4,9"')
    A("--draft", action="store_true", help="a third of the size: quick, to judge the movement")
    A("--formats", default="mov,webm", help="mov (ProRes 4444, for editing programs), webm (small)")
    A("--keep", action="store_true", help="keep the single pictures (folder work)")
    q.set_defaults(run=make)
    q = sub.add_parser("place", help="lay a clip into your own film")
    A = q.add_argument
    A("--video", required=True, help="your film; it is never changed")
    A("--clip", required=True, help="clip.mov or clip.webm")
    A("--out", required=True, help="name of the new film (.mp4)")
    A("--at", type=float, default=0, help="second of your film at which the clip starts")
    A("--start", type=float, default=0, help="leave out the first seconds of the clip")
    A("--seconds", type=float, help="show only so much of the clip")
    A("--scale", type=float, default=1, help="width of the clip as part of your film's width (0.5 = half)")
    A("--where", default="center", help="center, top, bottom, left, right, top-left ... or x,y from 0 to 1")
    A("--behind", help="to set the text behind something: a mask (picture or film, white = stays in front) or that object cut out with transparency")
    A("--opacity", type=float, default=1)
    A("--shadow", type=float, default=0, help="soft shadow under the text, 0 to 1")
    A("--sound", default="mix", choices=("mix", "video", "clip"), help="both sounds, only your film's, or only the clip's")
    A("--volume", type=float, default=100, help="loudness of the clip, 0 to 100")
    A("--still", type=float, help="only one picture at this second (give --out a .jpg name)")
    q.set_defaults(run=place)
    a = ap.parse_args()
    a.run(a)


if __name__ == "__main__":
    main()
