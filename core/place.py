"""Lays a clip without background into a film: where, how large, when, in front of everything or behind an object."""
import os
import clip

SPOTS = {"center": (.5, .5), "top": (.5, .16), "bottom": (.5, .84), "left": (.27, .5), "right": (.73, .5), "top-left": (.27, .16), "top-right": (.73, .16), "bottom-left": (.27, .84), "bottom-right": (.73, .84)}


def spot(text):
    """a name, or "x,y" as parts of the picture (0.5,0.5 is the middle)"""
    if text in SPOTS:
        return SPOTS[text]
    try:
        x, y = (float(v) for v in text.split(","))
        return x, y
    except ValueError:
        raise SystemExit("place: %s, or x,y such as 0.5,0.3" % ", ".join(SPOTS))


def place(video, film, out, at=0.0, start=0.0, seconds=None, scale=1.0, where="center", behind=None, opacity=1.0, shadow=0.0, sound="mix", volume=100, still=None):
    """still: a time in seconds; then only one picture is written, for a quick look"""
    for p in filter(None, (video, film, behind)):
        if not os.path.isfile(p):
            raise SystemExit("file not found: " + p)
    if os.path.abspath(out) in map(os.path.abspath, filter(None, (video, film, behind))):
        raise SystemExit("the new film needs its own name; your files are never overwritten")
    V, C = clip.probe(video), clip.probe(film)
    if not C["clear"]:
        raise SystemExit("this clip has a background: %s. Use clip.mov or clip.webm" % film)
    if V["hdr"]:
        print("note: your film is HDR; the text may look duller or brighter than planned. A normal (SDR) copy of the film is safer.")
    W, H = V["width"], V["height"]
    w = max(2, round(W * scale / 2) * 2)
    h = max(2, round(w * C["height"] / C["width"] / 2) * 2)
    cx, cy = spot(where)
    x, y = round(W * cx - w / 2), round(H * cy - h / 2)
    length = min(seconds or 1e9, C["seconds"] - start)
    if length <= 0:
        raise SystemExit("nothing is left of the clip after --start")
    files = ["-i", video, *(["-ss", start] if start else []), "-t", length, *clip.open_clip(film)]
    g = "[1:v]format=yuva444p,scale=%d:%d:flags=lanczos,fps=%g,setpts=PTS-STARTPTS+%g/TB%s[t0];" % (w, h, V["fps"], at, ",colorchannelmixer=aa=%g" % opacity if opacity < 1 else "")
    top = "t0"
    if shadow > 0:                                               # a soft shadow helps the text to stand out from a busy film
        d, r = max(1, round(H * .008)), max(1, H * .010)
        g += "[t0]split[t1][s0];[s0]colorchannelmixer=rr=0:rg=0:rb=0:gr=0:gg=0:gb=0:br=0:bg=0:bb=0:aa=%g,gblur=sigma=%g:planes=8[s];" % (min(shadow, 1), r)
        top = "t1"
    g += "[0:v]setpts=PTS-STARTPTS,%s[b0];" % ("split[b1][b2]" if behind else "null[b1]")
    g = g.replace(",split[b1][b2][b0]", ",split[b1][b2]").replace(",null[b1][b0]", ",null[b1]")
    lay = lambda a, b, dx, dy, o: "[%s][%s]overlay=x=%d:y=%d:format=yuv444:eof_action=pass:enable='gte(t,%g)'[%s];" % (a, b, x + dx, y + dy, at, o)
    now = "b1"
    if shadow > 0:
        g += lay(now, "s", round(d * .6), d, "b3")
        now = "b3"
    g += lay(now, top, 0, 0, "c")
    last = "c"
    if behind:                                                   # the object, cut out of the film itself, goes over the text again
        picture = behind.lower().endswith((".png", ".jpg", ".jpeg", ".webp", ".bmp"))
        M = clip.probe(behind)
        files += [*(["-loop", "1", "-framerate", V["fps"]] if picture else []), *clip.open_clip(behind)]
        g += "[2:v]setpts=PTS-STARTPTS,%sscale=%d:%d,format=gray[m];" % ("format=yuva444p,alphaextract," if M["clear"] else "", W, H)
        g += "[b2][m]alphamerge%s[o];[c][o]overlay=format=yuv444:eof_action=%s[d];" % ("=shortest=1" if picture else "", "pass")
        last = "d"
    if still is not None:
        clip.run(*files, "-filter_complex", g + "[%s]trim=start=%g,setpts=PTS-STARTPTS,format=yuvj420p[v]" % (last, still), "-map", "[v]", "-frames:v", "1", "-q:v", "2", out)
        return out
    g += "[%s]format=yuv420p[v]" % last
    a = "[1:a]aresample=48000,volume=%g,adelay=%d:all=1[ca]" % (volume / 100, round(at * 1000)) if C["sound"] and sound != "video" else ""
    if a and V["sound"] and sound == "mix":
        g, maps = g + ";" + a + ";[0:a]aresample=48000[va];[va][ca]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95:level=0[a]", ["-map", "[a]"]
    elif a:
        g, maps = g + ";" + a + ";[ca]apad[a]", ["-map", "[a]"]
    else:
        maps = ["-map", "0:a?"]
    clip.run(*files, "-filter_complex", g, "-map", "[v]", *maps, "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", *clip.AAC, "-t", "%.4f" % V["seconds"], "-movflags", "+faststart", out)
    N = clip.probe(out)
    if (N["width"], N["height"]) != (W, H) or abs(N["seconds"] - V["seconds"]) > .2:
        raise SystemExit("the new film is not as long or as large as yours; please report this")
    return out
