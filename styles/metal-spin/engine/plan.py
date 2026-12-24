"""Text -> blocks, places and times. Everything the scene and the sound need is written to spec.json.
Rule: the letters of the first line come one by one, every other line comes as a whole; a last line of digits is a phone number that stands at the side."""
import re
import numpy as np
from letters import draw_plain, draw_script, plain
D0 = 76 * 42 / 36 * 1.22 * 1.13                      # the camera's distance to the title: always the same, the blocks get smaller or larger instead

def is_number(t):
    return bool(re.fullmatch(r"\+?[0-9][0-9 -]*", t)) and sum(c in "0123456789" for c in t) >= 6

def letters_of(row, font):
    """masks of the letters, cut to the ink, and which word each belongs to"""
    text = row["text"]; masks = draw_plain(text, font) if plain(text, font) else draw_script(text, font)
    if not masks: raise SystemExit("this text could not be drawn: " + text)
    x0, y0 = min(m[1] for m in masks), min(m[2] for m in masks); masks = [(m, x - x0, y - y0) for m, x, y in masks]
    gaps = []                                                                                    # words: letters are counted per word
    for w, word in enumerate(text.split()): gaps += [w] * (len(word) if plain(text, font) else 0)
    if not gaps:                                                                                 # other scripts: the widest gaps between syllables are the spaces
        n = len(text.split()); d = [b[1] - a[1] - a[0].shape[1] for a, b in zip(masks, masks[1:])]; cut = sorted(sorted(range(len(d)), key=lambda i: -d[i])[:n - 1]); gaps = [sum(i > c for c in cut) for i in range(len(masks))]
    return masks, gaps

def cells(masks, high):
    """grid cells covered by the letters: 5 x 5 samples in each, at least 12 inside"""
    w, h = max(x + m.shape[1] for m, x, y in masks), max(y + m.shape[0] for m, x, y in masks); k = high / h; wide = w * k; n = np.linspace(-.4, .4, 5); got = []; cols = int(np.ceil(wide))
    X = (np.arange(cols)[:, None] + .5 + n) / k; Y = h - (np.arange(high)[:, None] + .5 + n) / k; cnt = np.zeros((len(masks), high, cols), int)
    for q, (m, x, y) in enumerate(masks):
        xi, yi = np.floor(X - x).astype(int), np.floor(Y - y).astype(int); a, b = (xi >= 0) & (xi < m.shape[1]), (yi >= 0) & (yi < m.shape[0])
        cnt[q] = (m[yi.clip(0, m.shape[0] - 1)[:, None, :, None], xi.clip(0, m.shape[1] - 1)[None, :, None, :]] & b[:, None, :, None] & a[None, :, None, :]).sum((2, 3))
    tot = cnt.sum(0)
    for y in range(high):
        for x in range(cols):
            if tot[y, x] >= 12: got.append([x, y, int(cnt[:, y, x].argmax())])
    return got, wide

def breaks(lines, limit):
    """lines broken between words, no row longer than limit letters where that can be"""
    out = []
    for k, l in enumerate(lines):
        rows = []
        for i, w in enumerate(l["text"].split()):
            if rows and len(rows[-1]["text"]) + 1 + len(w) <= limit: rows[-1]["text"] += " " + w; rows[-1]["words"].append(i)
            else: rows.append(dict(text=w, words=[i], line=k))
        out += rows
    return out

def fit(rows, ratio, kx, ky, has_number, script):
    """rows of nearly the same width -> heights in blocks, and the size of one block"""
    lo, top, other = (16, 20, 18) if script else (9, 13, 12); C = max(76, max(a * lo for a in ratio))
    high = [int(np.clip(np.floor(C / a), lo, top if r["line"] == 0 else other)) for a, r in zip(ratio, rows)]
    wide = max(a * h for a, h in zip(ratio, high)); tall = sum(high) + 2.6 * (len(high) - 1) + (7 if has_number else 0)
    B = min((float(np.interp(kx / ky, (1, 1.5), (.80, .7254))) if has_number else .80) * kx * D0 / wide, .79 * ky * D0 / tall, 1.3)
    return high, B

def times(n, letters_home, rows):
    """the plan in its own seconds: n arrivals of the first line, then the other rows"""
    first, t = [], 0.0
    for i in range(n):
        last = i == n - 1 and n > 1; near = t + (.40 if i % 2 and not last else .45); hold = 1.35 if i == 0 else .95 if last else .45 if i % 2 else 1.25
        first.append([t, near, near + hold, near + hold + (.5 if i == 0 else .45)]); t = near + hold - (.05 if i == 0 else 0)
    out, turns = [], []; a = first[-1][2] - .05
    for j in range(rows): out.append([a + j, a + j + .5, a + j + (.9 if j == 0 else 1.0), a + j + (1.5 if j == 0 else 1.6)]); turns.append([out[-1][3] + (.1 if j % 2 == 0 else .05), 1.55 if j % 2 == 0 else 1.2])
    anchor = (out or first)[-1][3]; r = lambda v: [[round(float(x), 4) for x in q] for q in v]
    return dict(first=r(first), rows=r(out), turns=r(turns), number=round(anchor + .05, 4), end=round(anchor + 2.9, 4))

def plan(title, font):
    W, H = title.get("size") or (1920, 1080); S = float(title.get("seconds") or 12); speed = float(title.get("speed") or 1); kx, ky = 36 / 42 * min(1, W / H), 36 / 42 * min(1, H / W)
    lines = [dict(text=" ".join(str(l["text"]).split()), lights=list(l.get("lights") or ["#ffbe2e"])) for l in title["lines"] if str(l["text"]).strip()]; number = None
    if len(lines) > 1 and is_number(lines[-1]["text"]): l = lines.pop(); number = dict(text=re.sub(r"[ ]+", " ", l["text"]), colour=l["lights"][0].lower())
    if not lines: raise SystemExit("no text")
    for l in lines: l["lights"] = [c.lower() for c in (l["lights"] + [l["lights"][-1]] * 40)[:len(l["text"].split())]]
    memo, best = {}, None; script = any(not l["text"].isascii() for l in lines)
    def ratio(r):
        if r["text"] not in memo: memo[r["text"]] = letters_of(r, font)
        m = memo[r["text"]][0]; return max(x + q.shape[1] for q, x, y in m) / max(y + q.shape[0] for q, x, y in m)
    longest = max(len(l["text"]) for l in lines); limits = sorted({longest, *(range(4, longest) if W / H < 1.5 or longest > 18 else [])}, reverse=True); seen = set()
    guess = lambda r: .98 * len(r["text"])                                                      # quick look at every way to break the lines, exact measure for the best
    for limit in limits:
        rows = breaks(lines, limit); key = tuple(r["text"] for r in rows)
        if key in seen: continue
        seen.add(key); high, B = fit(rows, [guess(r) for r in rows], kx, ky, number, script); score = B * min(high)
        if best is None or score > best[0] * 1.02: best = (score, rows)
    rows = best[1]; high, B = fit(rows, [ratio(r) for r in rows], kx, ky, number, script); B = 1.0 if abs(B - 1) < .012 else round(B, 4)
    out, units = [], []
    for k, (r, h) in enumerate(zip(rows, high)):
        masks, word = memo[r["text"]]
        got, wide = cells(masks, h)
        used = sorted({c[2] for c in got}); no = {q: i for i, q in enumerate(used)}
        out.append(dict(text=r["text"], line=r["line"], high=h, wide=wide, cells=[[c[0], c[1], no[c[2]]] for c in got], word=[word[q] for q in used], colours=[lines[r["line"]]["lights"][i] for i in r["words"]]))
    first = [k for k, r in enumerate(out) if r["line"] == 0]; later = [k for k, r in enumerate(out) if r["line"] > 0]
    def chunks(size):
        u = []
        for k in first:
            n = len(out[k]["word"])
            for w in sorted(set(out[k]["word"])):
                ls = [i for i in range(n) if out[k]["word"][i] == w]; parts = max(1, int(np.ceil(len(ls) / size)))
                u += [dict(row=k, letters=[int(v) for v in p]) for p in np.array_split(ls, parts)]
        return u
    longest_word = max(out[k]["word"].count(w) for k in first for w in set(out[k]["word"]))
    for size in range(1, longest_word + 1):                                                        # too many letters for the time: neighbours come together
        units = chunks(size); T = times(len(units), None, len(later))
        if T["end"] * .74 <= S: break
    k = S / T["end"]; k = min(k, max(1.15 / speed, .5)) if k > 1.15 / speed else k; T["k"] = round(max(min(k, S / T["end"]), .2), 5)
    beat, t = [], T["end"] * T["k"] + 1.6                                                          # a longer film: the line of light passes again now and then
    while t + 1.7 < S: beat.append(round(t, 3)); t += 3.6
    return dict(size=[W, H], seconds=S, frames=int(round(S * 30)), draft=bool(title.get("draft")), B=B, rows=out, units=units, later=later, number=number, time=T, beats=beat)

