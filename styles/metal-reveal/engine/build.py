"""Metal Reveal: exactly three words, wide pictures only. title.json: size, font, lines [{text, lights [the word's colour], sides [four more colours, optional]}].
The length follows the first word: five letters take 12 seconds, each letter more or less 1.15 seconds."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "core")); sys.dont_write_bytecode = True
import engine
from timeline import timeline

job = engine.Job(__file__, seconds=(0, 99))
words = [l for l in job.T["lines"] if l["text"].strip()]
if len(words) != 3: sys.exit("Metal Reveal needs exactly three lines of one word each")
if job.W / job.H < 1.5: sys.exit("Metal Reveal is made for wide pictures (16:9)")
if not all(w["text"].isascii() for w in words): sys.exit("Metal Reveal sets English letters only; Metal Spin also sets Telugu and Hindi")
SIDES = ["#0830e8", "#00a032", "#ffc400", "#e0040c", "#bfc3cb"]


def sides(colour):
    """four colours for the other sides, never one that is close to the word's own"""
    far = lambda a: sum(abs(int(a[i:i + 2], 16) - int(colour[i:i + 2], 16)) for i in (1, 3, 5))
    return sorted(sorted(SIDES, key=far)[1:], key=SIDES.index)


job.T["words"] = [dict(text=w["text"], colour=w["lights"][0], sides=w.get("sides") or sides(w["lights"][0])) for w in words]
job.T["seconds"] = timeline(len(words[0]["text"].replace(" ", "")))["end"]
job.frames = round(job.T["seconds"] * engine.FPS)
title = job.save("title.json", job.T)
if not job.test:
    raw = os.path.join(job.out, "raw.wav")
    job.python("sound.py", raw, title)
    job.sound(raw, "volume=2dB,alimiter=limit=0.84:level=false")
env = dict(TITLE=title, SPP=job.set.get("samples", 24), PRE="ACCURATE", ADAPT=".05", DPASS="RGB_ALBEDO")
job.pictures(lambda left: job.blender("scene.py", job.raw, job.W, job.H, 0, job.frames - 1, 1, env=dict(env, FRAMES=",".join(map(str, left))), show=("frame ", "device ", "nearest", "needs", "a letter")))
job.finish(job.copy)
