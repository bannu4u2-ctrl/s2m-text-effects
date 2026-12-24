"""Wave Fabric: letters of black cloth with thousands of sequins, moved by the wind.
title.json: size, seconds 5-30, speed 0.5-2, font, lines [{text, lights [one colour per word]}], settings {"wave.amplitude": 1, ...} (see style.json).
The pictures are drawn by the graphics card inside a hidden Chrome or Edge; the page is served to this computer only (127.0.0.1)."""
import json, mimetypes, os, subprocess, sys, threading, time, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "core")); sys.dont_write_bytecode = True
import cv2, numpy as np
import alpha, engine, tools
mimetypes.add_type("text/javascript", ".js"); mimetypes.add_type("font/ttf", ".ttf")
job = engine.Job(__file__, default=15); T, W, H, HERE = job.T, job.W, job.H, job.here
T["overlay"] = not job.studio                                          # the page's own word for: no background

class Take:
    """pictures from the page, saved whole or not at all"""
    def __init__(s, frames): s.job = dict(title=T, frames=frames, ss=1 if W * H > 4.2e6 else 2, blur=int(job.set.get("samples", 4))); s.done, s.fail, s.last, s.seen, s.room, s.pool, s.lock = threading.Event(), None, None, time.time(), threading.Semaphore(8), ThreadPoolExecutor(4), threading.Lock()
    def picture(s, n, data):
        if len(data) != W * H * 4: raise ValueError("picture has a wrong size")
        if n == s.last: return                                    # sent twice after a lost answer
        s.last = n; s.seen = time.time(); s.room.acquire(); s.pool.submit(s.keep, n, data)
    def keep(s, n, data):
        try:
            im = np.frombuffer(data, np.uint8).reshape(H, W, 4); im = cv2.cvtColor(im, cv2.COLOR_RGBA2BGR if job.studio else cv2.COLOR_RGBA2BGRA)
            if not job.studio: a = im[..., 3:].astype(np.float32) / 255; im = np.dstack([(alpha.bleed(im[..., :3].astype(np.float32) / 255, a) * 255 + .5).astype(np.uint8), im[..., 3]])
            ok, b = cv2.imencode(".png", im, [cv2.IMWRITE_PNG_COMPRESSION, 1])
            with open(job.pic(n, job.done) + ".new", "wb") as f: f.write(b)
            os.replace(job.pic(n, job.done) + ".new", job.pic(n, job.done))
            with s.lock: print("frame", n, flush=True)
        except Exception as e: s.fail = "a picture could not be saved: %s" % e
        finally: s.room.release()
    def end(s, why=None): s.fail = s.fail or why; s.done.set()

class Page(BaseHTTPRequestHandler):
    take = None
    def log_message(s, *a): pass
    def reply(s, c, b=b"", t="application/json"):
        s.send_response(c); s.send_header("Content-Type", t); s.send_header("Content-Length", str(len(b))); s.send_header("Cache-Control", "no-store"); s.end_headers(); s.wfile.write(b)
    def do_GET(s):
        p = urllib.parse.unquote(urllib.parse.urlparse(s.path).path)
        if p == "/x/job.json": return s.reply(200, json.dumps(s.take.job).encode())
        f = job.font if p == "/x/font" else os.path.normpath(os.path.join(HERE, p.lstrip("/")))
        if p != "/x/font" and os.path.commonpath([HERE, f]) != HERE or not os.path.isfile(f): return s.reply(404)
        s.reply(200, open(f, "rb").read(), mimetypes.guess_type(f)[0] or "application/octet-stream")
    def do_POST(s):
        u = urllib.parse.urlparse(s.path); b = s.rfile.read(int(s.headers.get("Content-Length") or 0)); o = s.headers.get("Origin", "")
        if o and urllib.parse.urlparse(o).hostname != "127.0.0.1": return s.reply(403)
        try:
            if u.path == "/x/frame": s.take.picture(int(urllib.parse.parse_qs(u.query)["n"][0]), b)
            elif u.path == "/x/log": print(b.decode("utf8", "replace"), flush=True)
            elif u.path == "/x/fail": print("fault:", b.decode("utf8", "replace"), flush=True); s.take.end(b.decode("utf8", "replace"))
            elif u.path == "/x/done": s.take.end()
            else: return s.reply(404)
            s.reply(200)
        except Exception as e: s.take.fail = str(e); s.reply(500, str(e).encode())


def browser(left):
    Page.take = t = Take(left); s = ThreadingHTTPServer(("127.0.0.1", 0), Page); threading.Thread(target=s.serve_forever, daemon=True).start();
    with tools.folder(job.out) as prof:
        flags = ["--use-angle=d3d11"] if sys.platform == "win32" else []       # swiftshader: without a graphics card the processor draws (slow); the page is our own
        p = subprocess.Popen([tools.need("browser"), "--headless=new", *flags, "--ignore-gpu-blocklist", "--enable-unsafe-swiftshader", "--no-first-run", "--no-default-browser-check", "--disable-extensions", "--disable-sync", "--disable-background-timer-throttling", "--disable-renderer-backgrounding", "--mute-audio", "--window-size=640,480", "--user-data-dir=" + prof, "http://127.0.0.1:%d/film.html" % s.server_port], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=tools.HID)
        while not t.done.wait(1):
            if p.poll() is not None or time.time() - t.seen > 180: t.end("the browser stopped")
        t.pool.shutdown(); p.terminate(); p.wait(); s.shutdown()
    if t.fail: print("stopped:", t.fail, flush=True)


if not job.test:
    raw = os.path.join(job.out, "raw.wav"); job.python("sound.py", T["seconds"], raw); job.sound(raw)
missing = job.missing; job.missing = lambda folder=None: missing(job.done)      # the page's pictures are finished pictures
job.pictures(browser)
