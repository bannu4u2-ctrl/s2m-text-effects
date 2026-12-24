"""Outlines for text Blender cannot set by itself (Telugu and other scripts, or letters missing from the font).
The installed browser shapes the text correctly, offline; its picture is then traced."""
import json, os, shutil, subprocess, pathlib
import cv2, numpy as np
from PIL import ImageFont
import tools

def needs(text, font):
    if not text.isascii():
        return True
    f = ImageFont.truetype(font, 60)
    missing = bytes(f.getmask("\uffff"))
    return any(bytes(f.getmask(c)) == missing for c in set(text) - {" "})

def trace(text, font, px=520):
    exe = tools.need("browser")
    W, H = min(int(px * (len(text) * 1.15 + 1.5)), 15000), px * 3
    with tools.folder() as tmp:
        shutil.copyfile(font, os.path.join(tmp, "f" + os.path.splitext(font)[1]))
        page, png = pathlib.Path(tmp, "t.html"), os.path.join(tmp, "t.png")
        page.write_text(f"""<!doctype html><meta charset=utf-8><style>@font-face{{font-family:F;src:url("f{os.path.splitext(font)[1]}")}}
body{{margin:0;background:#fff;color:#000}}div{{position:absolute;left:{px // 2}px;top:{px // 2}px;white-space:pre;line-height:2;
font:800 {px}px F,"Nirmala UI","Segoe UI",sans-serif}}</style><div></div><script>document.querySelector("div").textContent={json.dumps(text).replace("</", "<\\/")}</script>""", encoding="utf-8")
        subprocess.run([exe, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", "--force-device-scale-factor=1",
                        f"--user-data-dir={os.path.join(tmp, 'p')}", f"--window-size={W},{H}", "--virtual-time-budget=3000",
                        f"--screenshot={png}", page.as_uri()], check=True, capture_output=True, timeout=120)
        im = cv2.imdecode(np.fromfile(png, np.uint8), cv2.IMREAD_GRAYSCALE)
    if im is None or im.min() > 100:
        raise SystemExit("this text could not be drawn: " + text)
    big = cv2.GaussianBlur(cv2.resize(255 - im, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC), (0, 0), 2.0)
    found, _ = cv2.findContours((big > 127).astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    out = []
    for c in found:
        if cv2.contourArea(c) > 60:
            c = cv2.approxPolyDP(c, 0.9, True)[:, 0].astype(float)
            if len(c) > 2:
                out.append([[round(x / 2 / px, 5), round(-y / 2 / px, 5)] for x, y in c])
    pts = np.array([p for c in out for p in c])
    mid, low = (pts[:, 0].min() + pts[:, 0].max()) / 2, pts[:, 1].min()
    return [[[x - mid, y - low] for x, y in c] for c in out]

def collect(title, font):
    out = {}
    for l in title["lines"]:
        if needs(l["text"], font):
            for t in {l["text"], *l["text"].split()}:
                out[t] = trace(t, font)
    return out
