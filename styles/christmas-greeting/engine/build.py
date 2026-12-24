"""Christmas and New Year greeting: Santa, a snowman, the tree, falling gifts, two titles, fireworks and an own tune.
title.json: size (wide or tall), seconds 10-30 (15 is the timing it was made for), font, lines (the wish, 1 or 2), settings {year: "HAPPY NEW YEAR|2027", footer: "YOUR NAME", snow: true, samples}.
Without background the people, the tree, the gifts, the words, the snow and the fireworks stay; the village, the road and the sky go. "studio": true gives the whole scene."""
import hashlib, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "core")); sys.dont_write_bytecode = True
import engine, letters

job = engine.Job(__file__, seconds=(10, 30), default=15); T = job.T
T["wish"] = [l["text"].upper() for l in T["lines"] if l["text"].strip()]; T["year"] = [r.strip().upper() for r in str(job.set.get("year", "HAPPY NEW YEAR|2027")).split("|") if r.strip()]; T["footer"] = str(job.set.get("footer", ""))
if not 1 <= len(T["wish"]) <= 2: sys.exit("the wish has one or two lines")
if not 1 <= len(T["year"]) <= 3: sys.exit("settings year: one to three lines, joined with |")
if not all(r.isascii() for r in T["wish"] + T["year"]): sys.exit("this style sets English letters and digits only")
if not letters.simple(T["footer"], job.font): sys.exit("settings footer: this font cannot set these letters one by one; use English letters, or a font that has them")
def in_rows(rows, most):
    """tall pictures: a long line becomes two, split where both parts are about equally long"""
    while job.H > job.W and len(rows) < most and any(len(r) > 9 and " " in r for r in rows):
        k = max((i for i, r in enumerate(rows) if " " in r), key=lambda i: len(rows[i])); w = rows[k].split()
        n = min(range(1, len(w)), key=lambda n: max(len(" ".join(w[:n])), len(" ".join(w[n:])))); rows = rows[:k] + [" ".join(w[:n]), " ".join(w[n:])] + rows[k + 1:]
    return rows


T["wish"], T["year"] = in_rows(T["wish"], 2), in_rows(T["year"], 3)
title = job.save("title.json", T)
words, fall = (os.path.join(job.out, n) for n in ("words.json", "fall.npz"))
kit = os.path.join(os.path.dirname(engine.__file__), "kit.py")
key = hashlib.md5(b"".join(open(p, "rb").read() for p in (kit, *map(job.file, ("folk.py", "props.py", "assets.py"))))).hexdigest()[:8]
cache = os.path.join(os.path.expanduser("~"), ".cache", "s2m-text-effects"); os.makedirs(cache, exist_ok=True); models = os.path.join(cache, "models_%s.blend" % key)
if not os.path.exists(models): print("stage: models (about one minute, only once)", flush=True); job.blender("assets.py", models, show=("saved",))
if not os.path.exists(words): job.python("words.py", title, words)
if not os.path.exists(fall): print("stage: falling gifts", flush=True); job.blender("fall.py", title, fall, show=("end:",))
if not all(map(os.path.exists, (models, words, fall))): sys.exit("the parts could not be made; see blender.log")
if not job.test:
    raw = os.path.join(job.out, "raw.wav"); job.python("tune.py", title, fall, raw); job.sound(raw, "anull")
job.pictures(lambda left: job.blender("film.py", title, words, fall, job.raw, ",".join(map(str, left[:75])), env=dict(KEEP=1, SPP=job.set.get("samples", 14)), file=models), tries=40)      # small parts: if the graphics card stumbles, only a few pictures are made again
import post
post.prepare(T, job.raw)
job.finish(lambda n: post.one(n, job.pic(n), job.pic(n, job.done)))
