"""The finish. Without background: the title and the light that blooms around its lit cells. In a photo: also a slow push-in, soft dimming, the title's light and shadow on the photo."""
import json, os
import cv2, numpy as np
import alpha

ss = lambda a: a * a * (3 - 2 * a)
flat = lambda m: cv2.merge([m, m, m])
peak = lambda x: cv2.max(cv2.max(x[..., 0], x[..., 1]), x[..., 2])
low = lambda x: cv2.min(cv2.min(x[..., 0], x[..., 1]), x[..., 2])
ROWS = 64                                                         # pictures are made in bands that fit the processor's own memory: many times faster


def prepare(title, out):
    global W, H, WHITE, U, SMALL, PHOTO, SOFT, DIMS, ROOM, DEEP, SPILL, SPEED, END
    W, H = title["size"]
    WHITE, P = title["look"] == "white", title["params"]
    U = min(W, H) / 1080                                          # blur and shadow sizes follow the frame
    SMALL = (max(round(W / 4 / U), 16), max(round(H / 4 / U), 16))
    SPEED = max(float(title.get("speed", 1)), 10.0 / title["seconds"])
    END = title["seconds"] * SPEED
    PHOTO = None
    if title.get("photo"):
        half = max(json.load(open(os.path.join(out, "block.json")))["half"] * H * 1.35, 420 * U if W >= H * 1.5 else 0)
        ROOM, DEEP, SPILL = P.get("room", 0.57 if WHITE else 0.55), 0.17 if WHITE else 0.22, P.get("spill", 1.5 if WHITE else 1.2)
        im = cv2.imdecode(np.fromfile(title["photo"], np.uint8), cv2.IMREAD_COLOR)
        if im is None: raise SystemExit("this photo cannot be read: " + title["photo"])
        h, w = im.shape[:2]; k = max(W / w, H / h); cw, ch = int(round(W / k)), int(round(H / k))       # cover the frame, crop the middle
        PHOTO = cv2.resize(im[(h - ch) // 2:(h - ch) // 2 + ch, (w - cw) // 2:(w - cw) // 2 + cw].astype(np.float32) / 255, (W, H), interpolation=cv2.INTER_AREA)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        behind = np.exp(-(((xx - W / 2) / (W * 900 / 1920)) ** 4 + ((yy - H / 2) / half) ** 4))         # darker where the title sits
        vig = 1 - 0.30 * np.clip(np.sqrt(((xx - W / 2) / (W * 1150 / 1920)) ** 2 + ((yy - H / 2) / (H * 760 / 1080)) ** 2) - 0.35, 0, 1)
        DIMS, SOFT = np.dstack([vig, behind * vig]).astype(np.float32), cv2.GaussianBlur(PHOTO, (0, 0), 3.5 * U)


def lights(im):
    """the title in its colours, and small pictures of the light it gives: all lit cells, and the brightest ones"""
    small = lambda x: cv2.resize(x, SMALL, interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    glow_, halo_, title = np.zeros((H, W, 3), np.uint8), None if WHITE else np.zeros((H, W, 3), np.uint8), {}
    for y in range(0, H, ROWS):
        a = im[y:y + ROWS, :, 3]
        if not a.any(): continue
        a = a.astype(np.float32) / 255
        fg = im[y:y + ROWS, :, :3].astype(np.float32) / 255
        title[y] = fg, flat(a)
        bottom = low(fg)
        glow_[y:y + ROWS] = fg * flat(np.clip((peak(fg) - bottom - 0.18) * 1.8, 0, 1) * a) * 255 + 0.5
        if not WHITE: halo_[y:y + ROWS] = fg * flat(np.clip((bottom - 0.55) * 2.2, 0, 1) * a) * 255 + 0.5      # only the lit cells bloom
    lit = small(glow_)
    glow = (0.45 if WHITE else 0.30) * cv2.GaussianBlur(lit, (0, 0), 4)
    if not WHITE: glow += 0.85 * cv2.GaussianBlur(small(halo_), (0, 0), 3)
    return title, lit, np.clip(glow, 0, 1)


def one(i, source, target):
    im = alpha.load(source, cv2.IMREAD_UNCHANGED)
    if im is None or im.shape[2] != 4: raise SystemExit("damaged picture: " + source)
    if PHOTO is not None: alpha.save(target, in_photo(i, im)); return
    g = cv2.resize(lights(im)[2], (W, H), interpolation=cv2.INTER_LINEAR)
    a = im[..., 3:].astype(np.float32) / 255
    alpha.write(target, *alpha.light(im[..., :3].astype(np.float32) / 255 * a, a, -np.log(1 - np.clip(g, 0, .98))))


def in_photo(i, im):
    t = i / 30 * SPEED
    z = 1.0 + 0.06 * ss(min(t / END, 1))
    d = ss(min(max(t / 2.2, 0), 1))                                                # the room dims and softens as the title arrives
    title, lit, glow = lights(im)
    kx, ky = SMALL[0] / W, SMALL[1] / H
    spill = np.clip(SPILL * cv2.GaussianBlur(lit, (0, 0), 28), 0, 1)               # the coloured light spills onto the room
    shade = cv2.resize(im[..., 3], SMALL, interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    shade = cv2.warpAffine(shade, np.float32([[1, 0, 30 * U * kx], [0, 1, 24 * U * ky]]), SMALL)
    shade = cv2.GaussianBlur(shade, (0, 0), 16 * U * kx)
    # 2. room, shadow, light, title
    out = np.empty((H, W, 3), np.uint8)
    for y in range(0, H, ROWS):
        n = min(ROWS, H - y)
        up = lambda x: cv2.warpAffine(x, np.float32([[kx, 0, 0.5 * kx - 0.5], [0, ky, (y + 0.5) * ky - 0.5]]), (W, n), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        M = np.float32([[z, 0, (1 - z) * W / 2], [0, z, (1 - z) * H / 2 - y]])
        room = lambda x: cv2.warpAffine(x, M, (W, n), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        bg = room(SOFT) if d >= 1 else cv2.addWeighted(room(PHOTO), 1 - d, room(SOFT), d, 0) if d > 0 else room(PHOTO)
        dim = (0.90 - d * (0.90 - ROOM)) * DIMS[y:y + n, :, 0] - d * DEEP * DIMS[y:y + n, :, 1]
        dim *= 1 - 0.55 * up(shade)
        bg *= cv2.merge([0.97 * dim, 0.98 * dim, dim])
        x = 1 - (1 - bg) * (1 - up(spill))
        if y in title:
            fg, a = title[y]
            x += (fg - x) * a
        x = 1 - (1 - x) * (1 - up(glow))
        out[y:y + n] = np.clip(x, 0, 1) * 255 + 0.5
    return out
