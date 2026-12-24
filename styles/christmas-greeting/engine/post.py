"""The finish: glow round the lights, sparkles, the name line. Whole scene: also a gentle grade."""
import json, os
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
import alpha
from stars import glow, shine
E = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(min(1, max(0, (x - a) / (b - a))))


def prepare(title, src):
    global T, SRC, W, H, K, NAME, LINE, NY, SHADE, HALO, VIG
    T, SRC, (W, H), K = title, src, title["size"], title["seconds"] / 15
    NAME, LINE, NY = nameline(); SHADE = np.clip((np.arange(H) / H - (NY - .11)) / .13, 0, 1)[:, None, None] ** 1.3; HALO = cv2.GaussianBlur(NAME, (0, 0), 9 * min(W, H) / 1080)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); VIG = 1 - .26 * np.clip(np.hypot((xx / W - .5) * 1.0, (yy / H - .5) * 1.0) / .70, 0, 1)[..., None] ** 2.4


def nameline():
    """plain white letters with air between them, a thin line on both sides"""
    if not T["footer"]: return np.zeros((H, W), np.float32), np.zeros((H, W), np.float32), .95
    s = min(W, H) / 1080; f = ImageFont.truetype(T["font"], int(34 * s)); sp = 9 * s; t = T["footer"]; w = sum(f.getlength(c) + sp for c in t) - sp; im = Image.new("L", (W, H)); d = ImageDraw.Draw(im); x, y = (W - w) / 2, H - (58 if W > H else 150) * s
    for c in t: d.text((x, y), c, 255, f, anchor="ls"); x += f.getlength(c) + sp
    a = np.asarray(im, np.float32) / 255; ln = np.zeros_like(a); yy = int(y - 12 * s); L = int(min(90 * s, (W - w) / 2 - 60 * s))
    if L > 20: g = np.linspace(0, 1, L); q = int((W - w) / 2 - 26 * s); ln[yy:yy + max(2, int(2 * s)), q - L:q] = g; ln[yy:yy + max(2, int(2 * s)), W - q:W - q + L] = g[::-1]
    return a, ln, y / H


def bloom(x):
    lum = x.max(2, keepdims=True); b = x * np.clip((lum - .72) / .28, 0, 1) ** 1.4; s = min(W, H) / 1080; q = cv2.resize(b, (W // 4, H // 4), interpolation=cv2.INTER_AREA); g = sum(k * cv2.GaussianBlur(q, (0, 0), r * s / 4) for r, k in ((7, .42), (22, .34), (70, .36))); g = cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR)
    return g


def flashes(f):
    s_ = os.path.join(SRC, "stars_%04d.json" % f)
    return [[*o[:2], max(.15, o[2]), *o[3:]] for o in json.load(open(s_))] if os.path.exists(s_) else []


def one(f, source, target):
    if T.get("studio"): alpha.save(target, scene(alpha.load(source), f))
    else: alpha.write(target, *clear(*alpha.read(source), f))


def clear(c, a, f):
    """no background: colour already multiplied with its cover a"""
    t = f / 30 / K; s = flashes(f)
    if s: c, a = alpha.light(c, a, glow(c.shape, s))
    c, a = alpha.light(c, a, .95 * bloom(c)); n = E(10.3, 11.4, t)
    if n > 0:
        h = .45 * n * HALO[..., None]; c, a = c * (1 - h), a * (1 - h) + h                                  # a breath of dark behind the name, so it can be read on any picture
        m = np.clip(NAME + LINE * .8, 0, 1)[..., None] * n; c, a = c * (1 - m) + np.array([.90, .97, 1.0]) * m, a * (1 - m) + m
    k = E(-.02, .45, t); return c * k, a * k


def scene(im, f):
    t = f / 30 / K; im = shine(im, flashes(f))
    x = im.astype(np.float32) / 255
    g = bloom(x)
    x = 1 - (1 - x) * np.exp(-.95 * g); x = x * VIG; x = x + (x - x.mean(2, keepdims=True)) * .06; x = np.clip(x, 0, 1); x = x + .10 * (x - .5) * (1 - np.abs(2 * x - 1))
    a = E(10.3, 11.4, t)
    if a > 0: x = x * (1 - .55 * a * SHADE); m = np.clip(NAME + LINE * .8, 0, 1)[..., None] * a; x = x * (1 - .45 * a * HALO[..., None]); x = x * (1 - m) + np.array([.90, .97, 1.0]) * m
    x = x * (E(-.02, .45, t) * (1 - E(14.45, 14.98, t) * .0)); return (np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)
