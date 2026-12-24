"""What every style's build.py shares: reading the job, running Blender until all pictures exist, sound, finishing.

A style's build.py is called like this:   python build.py --title title.json --out WORK [--test 40,130]
It reads title.json and leaves finished pictures in WORK/done/f_0000.png ... (with transparency, unless "studio" is asked) and WORK/audio.wav.
Pictures that already exist are kept, so the same command goes on after a stop."""
import argparse, json, os, shutil, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
import cv2
import tools

FPS = 30


def end_together():
    """s2m.py holds the other end of our input. When it is gone (window closed, Ctrl+C), Blender and the browser must not go on alone."""
    line, nothing = os.dup(0), os.open(os.devnull, os.O_RDONLY)
    os.dup2(nothing, 0)                                              # programs started from here do not get it

    def wait():
        while os.read(line, 64):
            pass
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(os.getpid())], capture_output=True, creationflags=tools.HID)
        else:
            os.killpg(0, 9)
    threading.Thread(target=wait, daemon=True).start()


class Job:
    def __init__(s, file, seconds=(5, 30), default=10):
        if os.environ.pop("S2M_TOGETHER", ""):
            end_together()
        ap = argparse.ArgumentParser()
        ap.add_argument("--title", required=True)
        ap.add_argument("--out", required=True)
        ap.add_argument("--test", help="picture numbers, for a quick look")
        a = ap.parse_args()
        s.here, s.out = os.path.dirname(os.path.abspath(file)), os.path.abspath(a.out)
        s.T = json.load(open(a.title, encoding="utf-8"))
        s.W, s.H = s.T.setdefault("size", [1920, 1080])
        s.T["seconds"] = float(s.T.get("seconds") or default)
        s.set = s.T.setdefault("settings", {})
        s.studio = bool(s.T.get("studio"))                          # True: the style's own room is seen; else no background
        s.font = s.T["font"] = os.path.abspath(s.T.get("font") or tools.FONT)
        if s.W % 2 or s.H % 2 or not (240 <= s.W <= 4096 and 240 <= s.H <= 4096):
            sys.exit("size: even numbers from 240 to 4096")
        if not seconds[0] <= s.T["seconds"] <= seconds[1]:
            sys.exit("this style takes %g to %g seconds" % tuple(seconds))
        if not os.path.isfile(s.font):
            sys.exit("font file not found: " + s.font)
        s.raw, s.done, s.wav = (os.path.join(s.out, n) for n in ("frames", "done", "audio.wav"))
        for d in (s.raw, s.done):
            os.makedirs(d, exist_ok=True)
        s.test = [int(v) for v in a.test.split(",")] if a.test else None
        s.frames = round(s.T["seconds"] * FPS)
        s.title = s.save("title.json", s.T)
        s.crashed = False

    @property
    def todo(s):
        return [n for n in s.test if 0 <= n < s.frames] if s.test else list(range(s.frames))

    def file(s, name):
        return os.path.join(s.here, name)

    def save(s, name, data):
        path = os.path.join(s.out, name)
        json.dump(data, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return path

    def pic(s, n, folder=None):
        return os.path.join(folder or s.raw, "f_%04d.png" % n)

    def missing(s, folder=None):
        return [n for n in s.todo if not os.path.exists(s.pic(n, folder))]

    def python(s, script, *args, env=None):
        subprocess.run([sys.executable, "-B", s.file(script), *map(str, args)], cwd=s.out, check=True, env=s.env(env), creationflags=tools.HID)

    def env(s, more=None):
        return dict(os.environ, PYTHONDONTWRITEBYTECODE="1", S2M_CORE=os.path.dirname(os.path.abspath(__file__)), **{k: str(v) for k, v in (more or {}).items()})

    def blender(s, script, *args, env=None, file=None, show=("frame ", "device ")):
        """one hidden Blender of our own, never an open one"""
        cmd = [tools.need("blender"), "-b", *([file] if file else ["--factory-startup"]), "--python-exit-code", "1", "-P", s.file(script), "--", *map(str, args)]
        log = open(os.path.join(s.out, "blender.log"), "a", encoding="utf-8")
        p = subprocess.Popen(cmd, cwd=s.out, env=s.env(env), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", creationflags=tools.HID)
        for line in p.stdout:
            log.write(line)
            s.crashed |= "EXCEPTION_" in line or "Segmentation fault" in line
            if line.startswith(show) or "Error" in line and "HIP" not in line:
                print(line.rstrip(), flush=True)
        log.close()
        return p.wait()

    def pictures(s, start, tries=5):
        """start(missing numbers) makes pictures; graphics cards stumble now and then, so go on from where it stopped"""
        print("stage: pictures", len(s.missing()), "of", len(s.todo), flush=True)
        for go in range(tries):
            left = s.missing()
            if not left:
                return
            if go:
                time.sleep(3)
            start(left)
            if len(s.missing()) == len(left) and go:
                break
        if s.missing():
            log = os.path.join(s.out, "blender.log")
            why = "\nBlender itself crashed. Most often the driver of the graphics card is missing or old: install the newest one from its maker and try again." if s.crashed else ""
            sys.exit("%d pictures could not be made%s%s" % (len(s.missing()), "; see " + log if os.path.exists(log) else "", why))

    def finish(s, one, workers=4):
        """one(n) writes the finished picture n into WORK/done"""
        print("stage: finish", flush=True)
        cv2.setNumThreads(1)
        with ThreadPoolExecutor(workers) as ex:
            for i, _ in enumerate(ex.map(one, s.missing(s.done))):
                if i % 30 == 29:
                    print("finished", i + 1, flush=True)

    def copy(s, n):
        """for styles that need no finishing"""
        shutil.copyfile(s.pic(n), s.pic(n, s.done) + ".new")
        os.replace(s.pic(n, s.done) + ".new", s.pic(n, s.done))

    def sound(s, own=None, gain="alimiter=limit=0.84:level=false"):
        """own: wave file of the style (or None). title "sound": {"mode": effects | music | both | silent, "file", "start", "volume" 0-100}"""
        if s.test:
            return
        q = s.T.get("sound") or {}
        mode, secs, vol = q.get("mode", "effects"), s.T["seconds"], float(q.get("volume", 80)) / 100
        first = ["-i", own] if own else ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        extra, graph = [], "[0:a]%s[a]" % gain
        if mode == "silent":
            graph = "[0:a]volume=0[a]"
        elif mode in ("music", "both"):
            extra = ["-stream_loop", "-1", "-ss", str(float(q.get("start", 0))), "-i", q["file"]]
            graph = f"[1:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{secs},asetpts=PTS-STARTPTS,volume={vol},afade=t=in:d=0.3,afade=t=out:st={secs - 1.2}:d=1.2[m];"
            graph += f"[0:a]{gain}[e];[e][m]amix=inputs=2:normalize=0,alimiter=limit=0.95:level=0[a]" if mode == "both" else "[m]alimiter=limit=0.95:level=0[a]"
        subprocess.run([tools.need("ffmpeg"), "-y", "-loglevel", "error", *first, *extra, "-filter_complex", graph, "-map", "[a]", "-t", str(secs), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", s.wav], check=True, creationflags=tools.HID)
