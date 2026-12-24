"""python calm.py FRAMES OUT NUMBER      quiets the fine sparkle of hairs thinner than a pixel: every picture is mixed with its two neighbours after they were moved onto it.
Where a neighbour does not fit (a letter popping up) nothing is mixed. The pictures in FRAMES stay as they are."""
import os, sys
from concurrent.futures import ProcessPoolExecutor
import cv2, numpy as np
sys.path.insert(0, os.environ["S2M_CORE"]); import alpha
SRC, OUT = sys.argv[1:3]


def read(i):
    """picture with premultiplied colour, 0..255: three channels, or four with its cover"""
    p = os.path.join(SRC, "f_%04d.png" % i); im = alpha.load(p, cv2.IMREAD_UNCHANGED)
    return im.astype(np.float32) if im.shape[2] == 3 else np.dstack(alpha.read(p)) * 255


def same(A, B):
    """0..1: do the hairs themselves lie on each other here? In strong wind they do not, and then the picture stays as sharp as it was."""
    u, v = [i.mean(2) for i in (A, B)]; u, v = [i - cv2.GaussianBlur(i, (0, 0), 3) for i in (u, v)]; q = lambda i: cv2.GaussianBlur(i, (0, 0), 9); return np.clip((q(u * v) / np.sqrt(q(u * u) * q(v * v) + 1) - .35) / .3, 0, 1)


def one(k, n):
    t = os.path.join(OUT, "f_%04d.png" % k)
    if os.path.exists(t): return
    cv2.setNumThreads(1); grey = lambda i: cv2.cvtColor(np.clip(i[..., :3], 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY); B = read(k); gb = grey(B); h, w = gb.shape; y, x = np.mgrid[0:h, 0:w].astype(np.float32); top, sm = B.copy(), np.ones((h, w, 1), np.float32); soft = lambda i: cv2.GaussianBlur(i, (0, 0), 2.5)
    for j in (k - 1, k + 1):
        if not 0 <= j < n: continue
        a = read(j); f = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(gb, grey(a), None); f = cv2.GaussianBlur(f, (0, 0), 3); A = cv2.remap(a, x + f[..., 0], y + f[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        d = np.abs(soft(A) - soft(B)).max(2); g = (.75 * np.clip(1 - (d - 5) / 9, 0, 1) * same(A[..., :3], B[..., :3]))[..., None]; top += A * g; sm += g
    r = np.clip(top / sm, 0, 255)
    if r.shape[2] == 4: alpha.write(t, r[..., :3] / 255, r[..., 3:] / 255)
    else: alpha.save(t, (r + .5).astype(np.uint8))


if __name__ == "__main__":
    n = int(sys.argv[3])
    with ProcessPoolExecutor(max(1, min(5, (os.cpu_count() or 2) - 1))) as ex: list(ex.map(one, range(n), [n] * n))
