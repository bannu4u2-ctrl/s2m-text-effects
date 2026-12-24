"""The flashes, drawn on finished pictures. Their places come from the scene: only where a face truly mirrors the hard light."""
import numpy as np
enc = lambda c: np.where(c <= .0031308, 12.92 * c, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055)

def star(add, x, y, g, unit, col):
    """bright heart, four long thin rays, four short ones, a breath of glow; rays take the colour of the face towards their tips"""
    H, W = add.shape[:2]; z = min(H, W) / 1080; e = min(1, (g - .10) / .75) ** .8; big = unit * (1.2 + 1.5 * e) if unit > 45 * z else max(unit, 14 * z) * (1.7 + 2.3 * e); R = int(big * 1.5) + 3
    x0, y0 = int(x) - R, int(y) - R; a, b = max(0, x0), max(0, y0); c, d = min(W, x0 + 2 * R + 1), min(H, y0 + 2 * R + 1)
    if c <= a or d <= b: return
    X, Y = np.meshgrid(np.arange(a, c) + .5 - x, np.arange(b, d) + .5 - y); th = max(.95 * max(z, .7), unit * .022); r = np.hypot(X, Y)
    end = np.clip(1 - r / (R - 1), 0, 1) ** 1.5
    ray = lambda u, v, ln, k: k * np.exp(-np.abs(u) / (ln * .30)) * np.exp(-(v / (th * (1.25 - .9 * np.minimum(np.abs(u) / ln, 1)))) ** 2)
    q = 2 ** -.5; long_ = ray(X, Y, big * .85, 1) + ray(Y, X, big, 1); short = ray((X + Y) * q, (X - Y) * q, big * .42, .55) + ray((X - Y) * q, (X + Y) * q, big * .42, .55)
    heart = 1.3 * np.exp(-(r / (th * 2.6)) ** 2); glow = .20 * np.exp(-(r / (big * .24)) ** 2)
    tip = np.clip(r / (big * .55), 0, 1)[..., None]; tint = (1 - .55 * tip) + .55 * tip * (.25 + .75 * col / max(col.max(), .01))
    add[b:d, a:c] += ((long_ + short + heart + glow) * end * e)[..., None] * tint

def glow(shape, stars):
    """the light of all flashes, to be laid over a picture"""
    h, w = shape[:2]; add = np.zeros((h, w, 3), np.float32)
    crowd = min(1.0, (12 / max(sum(max(0, min(1, (o[2] - .1) / .75)) for o in stars), .01)) ** .7)      # many at once: each a little quieter, so it sparkles and never floods
    for x, y, g, k, *c in stars: star(add, x * w, y * h, .101 + max(0, g - .10) * crowd, k * w, enc(np.array(c))[::-1])
    return 1.7 * np.clip(add, 0, 1.6)

def shine(picture, stars):
    if not stars: return picture
    im = picture.astype(np.float32) / 255; return (np.clip(1 - (1 - im) * np.exp(-glow(im.shape, stars)), 0, 1) * 255 + .5).astype(np.uint8)      # light over light, never clipped hard
