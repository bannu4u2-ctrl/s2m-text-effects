"""Quick checks without Blender (about a minute): python tests/test_tools.py
A drawn clip goes through the same steps as a real one; the result is compared with what it must be, picture by picture."""
import os, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
sys.path[:0] = [ROOT, os.path.join(ROOT, "core")]
import cv2
import numpy as np
import alpha, clip, letters, place, s2m, tools

W, H, N = 640, 360, 30
tmp = tempfile.mkdtemp(prefix="s2m test పరీక్ష ")          # a name with a space and another script, on purpose
at = lambda n: os.path.join(tmp, n)


def ok(name, good, more=""):
    print("%s %s %s" % ("ok  " if good else "FAIL", name, more))
    ok.bad += not good


ok.bad = 0


def one(path, second):
    """a picture of a film, with the colours an editing program shows"""
    r = subprocess.run([tools.need("ffmpeg"), "-loglevel", "error", "-ss", str(second), "-i", path, "-frames:v", "1", "-vf", "scale=in_color_matrix=bt709:in_range=tv:flags=accurate_rnd+full_chroma_int", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(H, W, 3).astype(np.float32)


# 1. words and colours
q = s2m.lines_of("HAPPY|NEW YEAR", "#112233|red,blue")
ok("colours by line and word", q == [dict(text="HAPPY", lights=["#112233"]), dict(text="NEW YEAR", lights=["#ff0000", "#0000ff"])])
q = s2m.lines_of("A B|C", "red,lime,blue")
ok("colours word after word", [l["lights"] for l in q] == [["#ff0000", "#00ff00"], ["#0000ff"]])
ok("Telugu text", s2m.lines_of("శుభ దీపావళి", "gold")[0]["text"] == "శుభ దీపావళి")
ok("letters no font has are named", letters.unknown("A\u0379 é", tools.FONT) == ["\u0379"] and letters.unknown("HAPPY 2027!", tools.FONT) == [])
ok("every style is described", all(os.path.isfile(os.path.normpath(os.path.join(s["folder"], s["engine"]))) for s in s2m.styles().values()), len(s2m.styles()))

# 2. a clip: a disc with a soft edge and a glow around it that moves to the right
os.makedirs(at("done"))
y, x = np.mgrid[0:H, 0:W].astype(np.float32)
truth = []
for n in range(N):
    r = np.hypot(x - 200 - 8 * n, y - 180)
    a = np.clip((90 - r) / 6 + .5, 0, 1)[..., None]
    c, a = alpha.light(a * np.array([.2, .5, .95], np.float32), a, (.8 * np.exp(-np.clip(r - 90, 0, 999) / 25) * (1 - a[..., 0]))[..., None] * np.array([.3, .6, 1], np.float32))
    alpha.write(at("done/f_%04d.png" % n), c, a)
    truth.append((c, a))
subprocess.run([tools.need("ffmpeg"), "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=f=440:d=1:r=48000", "-ac", "2", at("audio.wav")], check=True)
c = clip.check(at("done"), N, True)
ok("own check", c["passed"], c)
clip.make(at("done"), at("audio.wav"), tmp)
for f in ("clip.mov", "clip.webm"):
    q = clip.probe(at(f))
    ok(f, q["clear"] and q["sound"] and q["frames"] == N and (q["width"], q["height"]) == (W, H), "%.0f kB" % (os.path.getsize(at(f)) / 1e3))

# 3. laid into a film with another speed of pictures, and compared with the exact sum
B = np.array([60, 140, 90], np.float32)                                      # blue, green, red
subprocess.run([tools.need("ffmpeg"), "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=0x5a8c3c:s=%dx%d:r=25:d=3" % (W, H), "-f", "lavfi", "-i", "sine=f=220:d=3:r=44100", "-vf", clip.SCALE, *clip.H264, *clip.AAC, at("film.mp4")], check=True)
bare = one(at("film.mp4"), 0)
clip.over(at("done"), at("audio.wav"), tmp, "#5a8c3c", (W, H), "colour.mp4")
c, a = truth[12]
fault = np.abs(one(at("colour.mp4"), 12 / 30 - .01) - (c + B / 255 * (1 - a)) * 255)
ok("over a colour, as calculated", fault.mean() < 1.2, "mean difference %.2f of 255" % fault.mean())
for f in ("clip.mov", "clip.webm"):
    place.place(at("film.mp4"), at(f), at("out.mp4"), at=1.0)
    q = clip.probe(at("out.mp4"))
    ok("film with " + f, abs(q["seconds"] - 3) < .1 and q["sound"] and abs(q["fps"] - 25) < .01, q)
    ok("  nothing before its time", np.abs(one(at("out.mp4"), .8) - bare).max() < 6)
    ok("  nothing after its end", np.abs(one(at("out.mp4"), 2.4) - bare).max() < 6)
    im = one(at("out.mp4"), 1.4)
    fault = min(float(np.abs(im - ((c * 255 + bare * (1 - a)))).mean(2).mean()) for c, a in truth[10:15])
    ok("  edge and glow as calculated", fault < 1.2, "mean difference %.2f of 255" % fault)

# 4. behind an object, smaller and at another place
mask = np.zeros((H, W), np.uint8)
mask[:, 300:] = 255
cv2.imencode(".png", mask)[1].tofile(at("mask.png"))
place.place(at("film.mp4"), at("clip.mov"), at("behind.mp4"), at=1.0, behind=at("mask.png"))
im, front = one(at("behind.mp4"), 1.2), one(at("out.mp4"), 1.2)
ok("behind: hidden by the object", np.abs(im[:, 310:] - bare[:, 310:]).mean() < 2)
ok("behind: seen beside it", np.abs(im[:, :290] - front[:, :290]).mean() < 2 and np.abs(im[:, :290] - bare[:, :290]).mean() > 5)
place.place(at("film.mp4"), at("clip.mov"), at("small.mp4"), at=0, scale=.5, where="top-right", shadow=.5)
im = one(at("small.mp4"), .2)
ok("smaller, in a corner, with shadow", np.abs(im[:, :W // 3] - bare[:, :W // 3]).max() < 8 and np.abs(im[:H // 2, W // 2:] - bare[:H // 2, W // 2:]).mean() > 5)
place.place(at("film.mp4"), at("clip.mov"), at("one.jpg"), at=1.0, still=1.4)
ok("one picture for a quick look", np.abs(alpha.load(at("one.jpg")).astype(np.float32) - one(at("out.mp4"), 1.4)).mean() < 6)
try:
    place.place(at("film.mp4"), at("clip.mov"), at("film.mp4"))
    ok("your film is never overwritten", False)
except SystemExit:
    ok("your film is never overwritten", True)

print("\nall good" if not ok.bad else "\n%d checks failed; files in %s" % (ok.bad, tmp))
if not ok.bad:
    import shutil
    shutil.rmtree(tmp, ignore_errors=True)
sys.exit(ok.bad > 0)
