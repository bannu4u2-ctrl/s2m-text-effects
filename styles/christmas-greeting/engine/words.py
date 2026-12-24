"""Letters -> little blocks, and the time plan's text layout. python words.py title.json words.json"""
import json, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
def letters(text, rows, font):
    """every letter as cells (column, row from the bottom); one cell = 1; the row starts at x=0"""
    f = ImageFont.truetype(font, 400); cap = -f.getbbox("H", anchor="ls")[1]; q = cap / rows; out = []; x = 0
    for i, ch in enumerate(text):
        if ch == " ": x += cap * .42; continue
        l, t, r, b = f.getbbox(ch, anchor="ls"); w = int(np.ceil((r - l) / q)); im = Image.new("L", (int(w * q) + 2, int(cap * 1.3) + 2)); ImageDraw.Draw(im).text(((w * q - (r - l)) / 2 - l, cap * 1.0), ch, 255, f, anchor="ls")
        a = np.asarray(im, float) / 255; cells = []
        for c in range(w):
            for k in range(-2, rows + 2):
                y1 = cap - k * q; y0 = y1 - q
                if y1 <= 0 or y0 >= a.shape[0]: continue
                if a[int(max(y0, 0)):int(y1), int(c * q):int((c + 1) * q)].mean() > .5: cells.append((c, k))
        x0 = round(x / q); out.append(dict(ch=ch, x=x0, w=w, cells=cells)); x = (x0 + w) * q + cap * .13
    return out, (out[-1]["x"] + out[-1]["w"]) if out else 0
if __name__ == "__main__":
    t = json.load(open(sys.argv[1], encoding="utf8")); font = t["font"]; o = {}
    for k in ("wish", "year"):
        o[k] = []
        for row in t[k]: L, w = letters(row, 12 if k == "wish" else 13 if len(row) < 6 else 11, font); o[k].append(dict(text=row, letters=L, width=w))
    json.dump(o, open(sys.argv[2], "w")); print({k: [(r["text"], r["width"], sum(len(l["cells"]) for l in r["letters"])) for r in v] for k, v in o.items()})
