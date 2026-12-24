"""Decide, for every word, which colour is the cube body and which is the light inside it.
A cell only looks lit when it is clearly brighter than the unlit cell beside it, so:
  body = the deeper colour, glow = a near-white tinted toward that colour.
If the asked colour is too pale to give contrast, it is deepened (same hue) until it does.
usage: python glow_plan.py title.json      (writes "body" and "glow" into each line)"""
import json, sys, colorsys

WHITE = (1.00, 0.955, 0.90)          # warm white, about 5000 K
NEED = 4.0                           # lit : unlit contrast wanted

rgb = lambda h: tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
hexc = lambda c: "#%02x%02x%02x" % tuple(round(255 * v) for v in c)
lin = lambda v: v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
lum = lambda c: 0.2126 * lin(c[0]) + 0.7152 * lin(c[1]) + 0.0722 * lin(c[2])
ratio = lambda a, b: (max(lum(a), lum(b)) + 0.05) / (min(lum(a), lum(b)) + 0.05)

def plan(asked):
    body = rgb(asked)
    h, l, s = colorsys.rgb_to_hls(*body)
    glow = tuple(0.92 * w + 0.08 * b for w, b in zip(WHITE, body))
    while ratio(glow, body) < NEED and l > 0.05:
        l -= 0.01
        body = colorsys.hls_to_rgb(h, l, max(s, 0.85))
    return hexc(body), hexc(glow), ratio(glow, rgb(asked)), ratio(glow, body)

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    d = json.load(open(sys.argv[1], encoding="utf-8"))
    print("word            asked     contrast   body      glow      contrast")
    for line in d["lines"]:
        res = [plan(c) for c in line["lights"]]
        for i, keep in enumerate(line.get("keep_body", [])[:len(res)]):     # colour already checked against the rendered look
            if keep:
                c = line["lights"][i]
                res[i] = (c, res[i][1], res[i][2], ratio(rgb(res[i][1]), rgb(c)))
        line["body"], line["glow"] = [r[0] for r in res], [r[1] for r in res]
        for i, g in enumerate(line.get("glow_asked", [])[:len(res)]):
            c = ratio(rgb(g), rgb(res[i][0]))
            if c >= NEED or (line.get("keep_body") or [False] * 9)[i]:
                line["glow"][i] = g
                res[i] = (res[i][0], g, res[i][2], c)
        for w, asked, r in zip(line["text"].split(), line["lights"], res):
            print("%-14s  %s   %4.1f:1     %s   %s   %4.1f:1" % (w, asked, r[2], r[0], r[1], r[3]))
    json.dump(d, open(sys.argv[1], "w", encoding="utf-8"), indent=2, ensure_ascii=False)
