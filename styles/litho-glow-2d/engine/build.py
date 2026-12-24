"""Cube Glow: big lettering or any picture as a flat grid of lithophane cubes that glow slowly like fireflies, each cube in its own time; the clip can be looped.
title.json: size, seconds 5-30, font, lines [{text, lights [one colour per word]}] or picture (file; best a cut-out PNG), settings {cube: size in pixels, glow: strength}, mask (picture: white = the subject).
Drawn by the processor alone: needs neither Blender nor a graphics card."""
import json, os, pathlib, shutil, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "core")); sys.dont_write_bytecode = True
import cv2, numpy as np
import alpha, engine, tools


def read_image(path, flags=cv2.IMREAD_UNCHANGED):
    img = cv2.imdecode(np.fromfile(path, np.uint8), flags)     # works with non-English paths
    if img is None: sys.exit("cannot read this picture: " + path)
    return img


def text_layer(lines, font, W, H):
    """Lettering drawn by the browser, so Telugu and other scripts are shaped right; every word in its own colour, a little darker towards its foot."""
    rows = [[(w, l["lights"][min(i, len(l["lights"]) - 1)]) for i, w in enumerate(l["text"].split())] for l in lines if l["text"].strip()]
    ext = os.path.splitext(font)[1]
    with tools.folder() as tmp:
        shutil.copyfile(font, os.path.join(tmp, "f" + ext)); page, png = pathlib.Path(tmp, "t.html"), os.path.join(tmp, "t.png")
        page.write_text("""<!doctype html><meta charset="utf-8"><style>@font-face{font-family:F;src:url("f%s")}html,body{margin:0;width:%dpx;height:%dpx;overflow:hidden;background:transparent}svg{display:block}</style><svg width="%d" height="%d"></svg><script>
const NS="http://www.w3.org/2000/svg",s=document.querySelector("svg"),R=%s,W=%d,H=%d;
document.fonts.load("800 400px F").then(()=>{const g=document.createElementNS(NS,"g");s.appendChild(g);let y=0;
for(const r of R){const t=document.createElementNS(NS,"text");t.setAttribute("style",'font:800 400px F,"Nirmala UI","Segoe UI",sans-serif;white-space:pre');t.setAttribute("text-anchor","middle");
r.forEach(([w,c],i)=>{const p=document.createElementNS(NS,"tspan");p.textContent=(i?" ":"")+w;p.setAttribute("fill",c);t.appendChild(p)});g.appendChild(t);const b=t.getBBox();y+=b.height*.92;t.setAttribute("y",y)}
const b=g.getBBox(),k=Math.min(W*.88/b.width,H*.80/b.height);g.setAttribute("transform",`translate(${W/2-k*(b.x+b.width/2)},${H/2-k*(b.y+b.height/2)}) scale(${k})`)});
</script>""" % (ext, W, H, W, H, json.dumps(rows).replace("</", "<\\/"), W, H), encoding="utf-8")
        subprocess.run([tools.need("browser"), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", "--force-device-scale-factor=1", "--default-background-color=00000000", "--user-data-dir=" + os.path.join(tmp, "p"),
                        "--window-size=%d,%d" % (W, H), "--virtual-time-budget=3000", "--screenshot=" + png, page.as_uri()], check=True, capture_output=True, timeout=180, creationflags=tools.HID)
        im = read_image(png)
    if im.shape[:2] != (H, W) or im.ndim != 3 or im.shape[2] != 4 or im[..., 3].max() == 0: sys.exit("the browser did not draw the lettering")
    a = im[..., 3].astype(np.float32) / 255; ys = np.where(a.any(1))[0]; shade = np.interp(np.arange(H), (ys[0], ys[-1]), (1.12, .72))[:, None, None]
    return np.clip(im[..., :3] * shade, 0, 255).astype(np.uint8), a


def cut_out(bgr):
    """the subject of a photo without transparency: rembg if it is installed, else a simple cut that may lose thin or pale parts"""
    try:
        from rembg import remove
        return remove(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))[..., 3].astype(np.float32) / 255, "rembg"
    except ImportError: pass
    h, w = bgr.shape[:2]; k = 800 / max(h, w); small = cv2.resize(bgr, None, fx=k, fy=k, interpolation=cv2.INTER_AREA); mask = np.zeros(small.shape[:2], np.uint8)
    rect = (int(small.shape[1] * .04), int(small.shape[0] * .03), int(small.shape[1] * .92), int(small.shape[0] * .94))
    cv2.grabCut(small, mask, rect, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_RECT)
    return cv2.resize(np.isin(mask, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.float32), (w, h)), "simple cut: look at the edges; a cut-out PNG or a mask is better"


def picture_layer(path, mask, W, H):
    img = read_image(path)
    if img.ndim == 2: img = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    bgr = img[..., :3]
    if mask: a, how = cv2.resize(read_image(mask, cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255, (bgr.shape[1], bgr.shape[0])), "the given mask"
    elif img.shape[2] == 4 and img[..., 3].min() < 250: a, how = img[..., 3].astype(np.float32) / 255, "the picture's own transparency"
    else: a, how = cut_out(bgr)
    print("cut-out:", how, flush=True); ys, xs = np.where(a > 0.5)
    if len(xs) == 0: sys.exit("no subject found; give a mask")
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1; k = min(W * 0.88 / (x1 - x0), H * 0.90 / (y1 - y0)); M = np.float32([[k, 0, W / 2 - k * (x0 + x1) / 2], [0, k, H / 2 - k * (y0 + y1) / 2]])
    return cv2.warpAffine(bgr, M, (W, H), flags=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_LINEAR)


def to_lin(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def to_srgb(c):
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 0), 1 / 2.4) - 0.055)


def aces(x):
    return np.clip((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0, 1)


def build_cubes(bgr, alpha, pitch, detail, glow):
    """Static maps at 2x resolution: one upright cube grid, a rounded bulge per cube, lithophane transmission."""
    H0, W0 = alpha.shape
    S = 2
    H, W = H0 * S, W0 * S
    im = cv2.resize(bgr, (W, H), interpolation=cv2.INTER_CUBIC)
    m = np.clip(cv2.resize(alpha, (W, H)), 0, 1)
    P = float(pitch * S)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    gy_, gx_ = np.floor(yy / P).astype(np.int32), np.floor(xx / P).astype(np.int32)
    ncols = int(gx_.max()) + 1
    cell = gy_ * ncols + gx_
    N = int(cell.max()) + 1
    au = np.abs(2 * np.mod(xx / P, 1) - 1)
    av = np.abs(2 * np.mod(yy / P, 1) - 1)
    rc = np.clip((au ** 4 + av ** 4) ** 0.25, 0, 1)
    z = np.sqrt(np.clip(1 - 0.85 * rc ** 2.5, 0.05, 1)).astype(np.float32)
    groove = np.clip((np.maximum(au, av) - 0.80) / 0.20, 0, 1)

    lin = to_lin(im.astype(np.float32) / 255)
    F = cell.ravel()
    w = m.ravel().astype(np.float64)
    wsum = np.maximum(np.bincount(F, w, N), 1e-3)
    mean = np.stack([np.bincount(F, lin[..., c].ravel() * w, N) / wsum for c in range(3)], 1).astype(np.float32)
    alb = (mean[cell] * (1 - detail) + cv2.GaussianBlur(lin, (0, 0), 1.5) * detail).astype(np.float32)
    jit = np.random.default_rng(5).uniform(0.86, 1.14, N).astype(np.float32)[cell]

    h = z * min(P * 0.5, 16) * 0.85
    gx = cv2.Sobel(h, cv2.CV_32F, 1, 0) / 8
    gy = cv2.Sobel(h, cv2.CV_32F, 0, 1) / 8
    nz = 1 / np.sqrt(1 + gx * gx + gy * gy)
    nx, ny = -gx * nz, -gy * nz
    d = np.clip((0.9 + 1.6 * (1 - z)) / np.sqrt(np.clip(nz, 0.3, 1)), 0.7, 3.6).astype(np.float32)
    lamp = np.array([0.90, 0.97, 1.00], np.float32)
    pig = np.clip(alb * 1.35, 0.015, 0.97)
    T = lamp * np.exp(-0.35 * d[..., None]) * np.power(pig, d[..., None])
    T *= ((0.52 + 1.05 * z ** 1.7) * (1 - 0.45 * groove) * jit).astype(np.float32)[..., None]
    light = np.array([-0.45, -0.60, 0.66], np.float32)
    light /= np.linalg.norm(light)
    half_v = light + np.array([0, 0, 1], np.float32)
    half_v /= np.linalg.norm(half_v)
    lam = np.clip(nx * light[0] + ny * light[1] + nz * light[2], 0, 1)
    spec = np.clip(nx * half_v[0] + ny * half_v[1] + nz * half_v[2], 0, 1) ** 36 * z
    E = 2.0 * glow * T
    X = alb * (0.045 * lam)[..., None] + (0.035 * spec)[..., None]

    def down(a):
        return cv2.resize(a.astype(np.float32), (W0, H0), interpolation=cv2.INTER_AREA)

    cellmap = cv2.resize(cell.astype(np.float32), (W0, H0), interpolation=cv2.INTER_NEAREST).astype(np.int32)
    cubes = int((np.bincount(F, w, N) > 0.5 * P * P).sum())
    return down(E * m[..., None]), down(X * m[..., None]), down(m)[..., None], cellmap, N, cubes


job = engine.Job(__file__); T, W, H = job.T, job.W, job.H
if T.get("picture"): bgr, cover = picture_layer(T["picture"], T.get("mask"), W, H)
else: bgr, cover = text_layer(T["lines"], job.font, W, H)
pitch = int(job.set.get("cube") or (max(8, round(min(W, H) / 60)) if not T.get("picture") else max(5, round(min(W, H) / 120))))
Em, Xm, m1, cell, N, cubes = build_cubes(bgr, cover, pitch, 0.75 if T.get("picture") else 0.15, float(job.set.get("glow", 1)))
print("cubes:", cubes, "size:", pitch, "pixels", flush=True)
# firefly timing: soft rise, short full glow, long fade, quiet pause; a cube fires about every 8 or 16 seconds
D = T["seconds"]; rng = np.random.default_rng(11); period = rng.choice([16.0, 8.0], N, p=[0.45, 0.55]); cycles = np.maximum(np.round(D / period), 1)           # whole cycles, so the clip can be looped
phase = rng.random(N); rise, hold, fall = rng.uniform(0.7, 1.2, N), rng.uniform(0.15, 0.5, N), rng.uniform(1.6, 2.8, N); peak = rng.uniform(1.45, 2.05, N); swing = 0.8
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); rr = np.sqrt(((xx - W * .5) / (W * .75)) ** 2 + ((yy - H * .46) / (H * .6)) ** 2)
ROOM = (0.0025 + 0.006 * np.clip(1 - rr, 0, 1) ** 1.4)[..., None] * np.array([1.15, 1, 0.95], np.float32)      # the dark room, only with "studio"


def tone(x):
    """film-like brightness that keeps the colour asked for: half per channel, half on the brightest channel"""
    m = np.maximum(x.max(2, keepdims=True), 1e-6); return np.clip(to_srgb(.4 * aces(x) + .6 * x / m * aces(m)), 0, 1).astype(np.float32)


def one(i):
    u = (i / engine.FPS + phase * D / cycles) % (D / cycles); up = np.clip(u / rise, 0, 1)
    v = up * up * (3 - 2 * up) * (1 - np.clip((u - rise - hold) / fall, 0, 1)) ** 2.2
    gain = ((1 - swing) * 0.85 + swing * (0.46 + (peak - 0.46) * v)).astype(np.float32)
    Eg = Em * cv2.GaussianBlur(gain[cell], (0, 0), 0.6)[..., None]; small = cv2.resize(Eg, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    bloom = 0.36 * cv2.resize(0.6 * cv2.GaussianBlur(small, (0, 0), 2.5) + 0.4 * cv2.GaussianBlur(small, (0, 0), 9), (W, H)); show = tone
    if job.studio: alpha.save(job.pic(i, job.done), (show(Eg + Xm + ROOM * (1 - m1) + bloom) * 255 + .5).astype(np.uint8)); return
    c = show((Eg + Xm) / np.maximum(m1, .05) + bloom) * m1                                # the cubes themselves
    alpha.write(job.pic(i, job.done), *alpha.light(c, m1, -np.log(1 - np.clip(show(bloom), 0, .98)) * (1 - m1)))      # and their glow around them


job.sound(None)
job.finish(one)
