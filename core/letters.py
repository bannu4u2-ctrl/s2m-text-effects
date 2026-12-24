"""Text -> one mask for every letter or syllable. Scripts such as Telugu and Hindi are set by the installed browser, offline, so they are shaped right."""
import base64, json, os, pathlib, re, shutil, subprocess, unicodedata
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
import tools
PX = 420

def plain(text, font):
    """can the font itself set this text?"""
    if not text.isascii(): return False
    f = ImageFont.truetype(font, 60); missing = bytes(f.getmask("\uffff"))
    return all(bytes(f.getmask(c)) != missing for c in set(text) - {" "})

def draw_plain(text, font):
    """one small mask per letter, with its place: (mask, left, top)"""
    big = 2000; f = ImageFont.truetype(font, big, layout_engine=ImageFont.Layout.BASIC); x, out = 0.0, []       # large, so that no edge is rounded away
    for c in text:
        if c != " ":
            a, b, w, h = f.getbbox(c, anchor="ls"); im = Image.new("L", (w - a + 4, h - b + 4), 0); ImageDraw.Draw(im).text((2 - a, 2 - b), c, font=f, fill=255, anchor="ls")
            m = np.array(im) > 127; ys, xs = np.where(m.any(1))[0], np.where(m.any(0))[0]
            if len(ys): out.append((m[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1], x + a - 2 + xs[0], b - 2 + ys[0]))
        x += f.getlength(c) * 1.04
    return out

def draw_script(text, font):
    """Telugu, Hindi and all other scripts: the installed browser sets the text, offline; whole syllables stay together"""
    exe = tools.need("browser")
    W, H = min(int(PX * (len(text) * 1.15 + 1.5)), 15000), PX * 3
    with tools.folder() as tmp:
        ext = os.path.splitext(font)[1]; shutil.copyfile(font, os.path.join(tmp, "f" + ext)); page, png = pathlib.Path(tmp, "t.html"), os.path.join(tmp, "t.png")
        said = json.dumps(text).replace("</", "<\\/")
        page.write_text(f"""<!doctype html><meta charset=utf-8><style>@font-face{{font-family:F;src:url("f{ext}")}}body{{margin:0;background:#fff;color:#000}}
div{{position:absolute;left:{PX // 2}px;top:{PX // 2}px;white-space:pre;line-height:2;font:800 {PX}px F,"Nirmala UI","Segoe UI",sans-serif}}</style><div></div><p id=o hidden></p>
<script>const d=document.querySelector("div"),t={said};d.textContent=t;document.fonts.ready.then(()=>{{const n=d.firstChild,o=[];for(const s of new Intl.Segmenter("te",{{granularity:"grapheme"}}).segment(t)){{const r=document.createRange();r.setStart(n,s.index);r.setEnd(n,s.index+s.segment.length);const b=r.getBoundingClientRect();o.push([s.segment,b.left,b.right])}}document.getElementById("o").textContent=btoa(unescape(encodeURIComponent(JSON.stringify(o))))}})</script>""", encoding="utf-8")
        base = [exe, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", "--force-device-scale-factor=1", f"--user-data-dir={os.path.join(tmp, 'p')}", f"--window-size={W},{H}", "--virtual-time-budget=3000"]
        subprocess.run(base + [f"--screenshot={png}", page.as_uri()], check=True, capture_output=True, timeout=120)
        dom = subprocess.run(base + ["--dump-dom", page.as_uri()], check=True, capture_output=True, timeout=120).stdout.decode("utf-8", "replace")
        im = cv2.imdecode(np.fromfile(png, np.uint8), cv2.IMREAD_GRAYSCALE)
    m = re.search(r'id="?o"?[^>]*>([A-Za-z0-9+/=]+)<', dom)
    if im is None or im.min() > 100 or not m: raise SystemExit("this text could not be drawn: " + text)
    ink, parts = im < 128, []
    for seg, a, b in json.loads(base64.b64decode(m[1])):
        joined = parts and "VIRAMA" in unicodedata.name(parts[-1][0][-1], "")      # a joined consonant belongs to the syllable before it
        if not seg.strip(): continue
        if joined: parts[-1] = [parts[-1][0] + seg, min(a, parts[-1][1]), max(b, parts[-1][2])]
        else: parts.append([seg, a, b])
    x, out = np.arange(ink.shape[1]) + .5, []; edge = [-1e9] + [(p[2] + q[1]) / 2 for p, q in zip(parts, parts[1:])] + [1e9]
    where = np.searchsorted(np.array(edge[1:-1]), x, side="right")                                # the syllable every column belongs to
    owner = np.where(ink, where[None], -1); count, piece, box, _ = cv2.connectedComponentsWithStats(ink.astype(np.uint8))
    for i in range(1, count):                                                                    # a stroke that hangs over a neighbour stays with its own syllable
        l, t, w, h, _ = box[i]; at = np.s_[t:t + h, l:l + w]; me = piece[at] == i; share = np.bincount(owner[at][me], minlength=len(parts))
        if share.max() > .7 * share.sum(): owner[at][me] = share.argmax()
    for k in range(len(parts)):
        m = owner == k; ys, xs = np.where(m.any(1))[0], np.where(m.any(0))[0]
        if len(ys): out.append((m[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1], float(xs[0]), float(ys[0])))
    return out
