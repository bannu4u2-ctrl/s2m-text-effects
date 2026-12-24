"""Fur: thick letters covered with real hair that swings, settles and bends in the wind.
title.json: size, seconds 5-20, font, lines [{text, lights [one colour per word]}], settings {palette: own | warm | cool | party, hair: length 0.4-1.4, tune: none | christmas, samples}."""
import colorsys, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "core")); sys.dont_write_bytecode = True
import cv2, numpy as np
from PIL import ImageFont
import engine, letters

job = engine.Job(__file__, seconds=(5, 20), default=8)
PAL = {"warm": [("#d4163c", "#ff8d92"), ("#ee4a34", "#ffb49c"), ("#e62f7c", "#ffa9cd"), ("#ee7412", "#ffd08c"), ("#c4229c", "#f6a0e4")], "cool": [("#0b9a92", "#a4f4ea"), ("#1d86e2", "#b4e2ff"), ("#17a862", "#b2f6cc"), ("#0fa3c4", "#aeeefb")]}
PAL["party"] = [c for q in zip(PAL["warm"], PAL["cool"]) for c in q]


def hair(colour):
    """the colour asked for at the root, a lighter one of the same hue at the tips"""
    h, l, s = colorsys.rgb_to_hls(*(int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    return colour, "#%02x%02x%02x" % tuple(round(255 * v) for v in colorsys.hls_to_rgb(h, min(.90, l + .30), s if s < .05 else max(s, .9)))


def trace(m, x, y, top, low):
    """a drawn syllable -> outlines; a word drawn by the browser is 1.12 high"""
    s = 1.12 / (low - top); big = cv2.GaussianBlur(cv2.copyMakeBorder(m.astype(np.uint8) * 255, 12, 12, 12, 12, cv2.BORDER_CONSTANT), (0, 0), 3)
    found, _ = cv2.findContours((big > 127).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    line = [cv2.approxPolyDP(c, 1.2, True)[:, 0].astype(float) for c in found if cv2.contourArea(c) > 60]
    return [[[round((px + x - 12) * s, 4), round(((top + low) / 2 - (py + y - 12)) * s, 4)] for px, py in c] for c in line if len(c) > 2], m.shape[1] * s


def word(w, c):
    """letters or syllables of a word, each with its width (capitals are .87 high)"""
    if letters.plain(w, job.font):
        f = ImageFont.truetype(job.font, 1000); cap = f.getbbox("H", anchor="ls"); cap = cap[3] - cap[1]
        return [dict(ch=ch, colour=c, wide=(f.getbbox(ch)[2] - f.getbbox(ch)[0]) / cap * .87) for ch in w]
    got = letters.draw_script(w, job.font); top, low = min(y for m, x, y in got), max(y + m.shape[0] for m, x, y in got)
    return [dict(shape=s, colour=c, wide=q) for s, q in (trace(*g, top, low) for g in got)]


GAP, SPACE = .40, .62                                                       # the same as in film.py
need = lambda g: sum(q["wide"] if q else SPACE for q in g) + GAP * (len(g) - 1)
lines = [l for l in job.T["lines"] if l["text"].strip()]
if not lines: sys.exit("no text")
WORDS = [[word(w, l["lights"][min(i, len(l["lights"]) - 1)]) for i, w in enumerate(l["text"].split())] for l in lines]
wide, high = 9.1 * min(1, job.W / job.H), 9.95 * .80 * min(1, job.H / job.W)          # what the camera sees, less a margin


def rows_of(limit):
    """lines broken between words, no row wider than limit where that can be"""
    out = []
    for line in WORDS:
        first = len(out)
        for w in line:
            if len(out) > first and need(out[-1] + [None] + w) <= limit: out[-1] += [None] + w
            else: out.append(list(w))
    return out


best = None
for limit in sorted({need(r) for k in (0, 3, 5, 7, 9, 12, 16, 22, 30, 99) for r in rows_of(k)}, reverse=True):
    rows = rows_of(limit); size = min(wide / max(map(need, rows)), high / (1.5 * len(rows)))
    if best is None or size > best[0] * (1.02 if job.W < job.H * 1.2 else 1.35): best = (size, rows)
rows, pal, by = best[1], PAL.get(job.set.get("palette", "own")), sorted(map(need, best[1])); script = any(q and "shape" in q for r in rows for q in r)
rows = [dict(glyphs=r, text="".join(q.get("ch", "*") if q else " " for q in r), small=not script and k == len(rows) - 1 > 0 and need(r) == by[-1] > 1.6 * by[-2]) for k, r in enumerate(rows)]              # a long last line is set small, over the whole width
n = [sum(g is not None for g in r["glyphs"]) for r in rows]; SEC = job.T["seconds"]; step = min(.115, .28 * SEC / max(sum(n[k] for k, r in enumerate(rows) if not r["small"]), 1)); t = .04
for k, r in enumerate(rows):
    if r["small"]: t += .06
    for i, g in enumerate(q for q in r["glyphs"] if q):
        g["go"] = round(t, 4); t += .05 if r["small"] else step
        g["hair"] = pal[(i + 2 * k) % len(pal)] if pal else hair(g["colour"])
gusts = [min(3.9, .49 * SEC)]
while gusts[-1] + 6 + 3.2 < SEC: gusts.append(gusts[-1] + 6)
spec = job.save("spec.json", dict(size=[job.W, job.H], seconds=SEC, font=job.font, studio=job.studio, wall=job.set.get("wall", "#8f7ad8"), wide=wide, high=high, rows=rows, gusts=gusts, tune=job.set.get("tune", "none"), hair=float(job.set.get("hair", 1)) * (.5 if script else 1)))
print("rows:", [r["text"] for r in rows], flush=True)
if not job.test:
    raw = os.path.join(job.out, "raw.wav"); job.python("sound.py", spec, raw); job.sound(raw, "anull")
job.pictures(lambda left: job.blender("film.py", spec, job.raw, ",".join(map(str, left)), env=dict(KEEP=1, SPP=job.set.get("samples", 18)), show=("frame ", "device ", "letters")))
if job.missing(job.done):
    if job.test: job.finish(job.copy)
    else: print("stage: finish", flush=True); job.python("calm.py", job.raw, job.done, job.frames)
