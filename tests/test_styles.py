"""One or two small pictures of every style, with a check that the background is empty.
python tests/test_styles.py            all styles (some minutes)
python tests/test_styles.py fur        only this one
The pictures are joined in out/test_styles.jpg, over a dark and a bright ground. Look at them."""
import os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
sys.path[:0] = [ROOT, os.path.join(ROOT, "core")]
import cv2
import numpy as np
import alpha, s2m

names = sys.argv[1:] or list(s2m.styles())
rows, bad = [], []
for k in names:
    s = s2m.styles()[k]
    late = (s["seconds"] or 11) * .93
    out = os.path.join(ROOT, "out", "test", k)
    print("==", k, flush=True)
    r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "s2m.py"), "make", "--style", k, "--draft", "--test", "%.2f,%.2f" % (late * .45, late), "--out", out], capture_output=True, text=True, encoding="utf-8", errors="replace")
    pics = [l.strip() for l in r.stdout.splitlines() if l.strip().endswith(".png")]
    if r.returncode or len(pics) != 2:
        bad.append(k)
        print(r.stdout[-1500:], r.stderr[-1500:])
        continue
    row = []
    for p in pics:
        c, a = alpha.read(p)
        if not .004 < float((a > .5).mean()) < .9 or float(a[:4, :4].max()) > .6 and float(a.min()) > .5:
            bad.append(k + ": background or letters are wrong in " + p)
        g = np.linspace(0, 1, c.shape[1])[None, :, None]
        ground = np.where(g < .5, .10, .85) * np.ones(3)
        row.append(cv2.resize(np.clip((c + ground * (1 - a)) * 255, 0, 255).astype(np.uint8), (640, 360)))
    cv2.putText(row[0], k, (10, 24), 0, .6, (255, 255, 255), 1, cv2.LINE_AA)
    rows.append(np.hstack(row))
if rows:
    sheet = os.path.join(ROOT, "out", "test_styles.jpg")
    cv2.imencode(".jpg", np.vstack(rows))[1].tofile(sheet)
    print("look at", sheet)
print("NOT GOOD: " + "; ".join(bad) if bad else "all good")
sys.exit(bool(bad))
