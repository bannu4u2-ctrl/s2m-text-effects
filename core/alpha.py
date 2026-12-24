"""Light on pictures without background. A glow or a flash adds light, so it must also be seen where the picture is empty."""
import os
import cv2
import numpy as np


def load(path, flags=cv2.IMREAD_COLOR):
    """a picture file; cv2.imread itself fails on Windows when a folder has a name in another script. None if it cannot be read"""
    try:
        return cv2.imdecode(np.fromfile(path, np.uint8), flags)
    except (OSError, cv2.error):
        return None


def read(path):
    """picture file -> colour already multiplied with its cover (premultiplied), cover; both 0..1"""
    im = load(path, cv2.IMREAD_UNCHANGED)
    if im is None or im.ndim != 3 or im.shape[2] != 4:
        raise SystemExit("damaged picture, or a picture without transparency: " + path)
    top = 65535 if im.dtype == np.uint16 else 255
    im = im.astype(np.float32) / top
    return im[..., :3] * im[..., 3:], im[..., 3:]


def light(colour, cover, g):
    """light over light, as it looks on film: result = 1 - (1 - picture) * exp(-g). Right over any background."""
    keep = np.exp(-g)
    c = 1 - keep * (1 - colour) if cover is None else (1 - keep) + keep * colour
    a = 1 - (1 - cover) * keep.mean(2, keepdims=True)
    return c, np.maximum(a, c.max(2, keepdims=True))


def bleed(c, a):
    """plain colour also just outside the edges: video formats store colour coarsely, and black there would give dark rims"""
    h, w = a.shape[:2]
    s = (max(w // 8, 1), max(h // 8, 1))
    small = cv2.GaussianBlur(cv2.resize(np.dstack([c * a, a]), s, interpolation=cv2.INTER_AREA), (0, 0), 1.2)
    near = cv2.resize(np.clip(small[..., :3] / np.maximum(small[..., 3:], 1e-3), 0, 1), (w, h), interpolation=cv2.INTER_LINEAR)
    return np.where(a < .02, near, c)


def write(path, colour, cover):
    """premultiplied colour and cover -> PNG with transparency (8 bit, plain colour)"""
    a = np.clip(cover, 0, 1)
    c = np.clip(colour / np.maximum(a, 1e-4), 0, 1)
    save(path, (np.dstack([bleed(c, a), a]) * 255 + .5).astype(np.uint8))


def save(path, im):
    """8 bit picture -> PNG; a half-written picture never carries the real name"""
    with open(path + ".new", "wb") as f:
        f.write(cv2.imencode(".png", im, [cv2.IMWRITE_PNG_COMPRESSION, 1])[1])
    os.replace(path + ".new", path)
