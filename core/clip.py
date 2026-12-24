"""Pictures -> clips. clip.mov (ProRes 4444) for editing programs, clip.webm (VP9) small, both without background; preview.mp4 to look at."""
import json, os, subprocess
import cv2
import numpy as np
import alpha, tools

TAGS = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
SCALE = "scale=out_color_matrix=bt709:out_range=tv"
H264 = ["-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", *TAGS, "-movflags", "+faststart"]
AAC = ["-c:a", "aac", "-b:a", "256k", "-ar", "48000"]


def run(*cmd):
    r = subprocess.run([tools.need("ffmpeg"), "-y", "-loglevel", "error", *map(str, cmd)], capture_output=True, text=True, errors="replace", creationflags=tools.HID)
    if r.returncode:
        raise SystemExit("ffmpeg stopped:\n" + r.stderr[-1500:])


def probe(path):
    r = subprocess.run([tools.need("ffprobe"), "-v", "error", "-count_packets", "-show_entries", "stream=codec_type,codec_name,width,height,pix_fmt,nb_read_packets,avg_frame_rate,color_transfer:stream_tags:stream_side_data=rotation:format=duration", "-of", "json", str(path)], capture_output=True, text=True, creationflags=tools.HID)
    d = json.loads(r.stdout or "{}")
    v = next((s for s in d.get("streams", []) if s["codec_type"] == "video"), None)
    if not v:
        raise SystemExit("this is not a video: %s" % path)
    turn = next((abs(int(x["rotation"])) for x in v.get("side_data_list", []) if "rotation" in x), 0)
    w, h = (v["height"], v["width"]) if turn in (90, 270) else (v["width"], v["height"])           # phones store tall films lying down
    clear = v.get("pix_fmt", "").startswith(("yuva", "rgba", "bgra", "argb", "gbrap", "ya")) or v.get("tags", {}).get("alpha_mode") == "1" or v.get("tags", {}).get("ALPHA_MODE") == "1"
    a, b = (int(x) for x in v["avg_frame_rate"].split("/"))
    return dict(width=w, height=h, fps=a / b if b else 30.0, seconds=float(d.get("format", {}).get("duration", 0) or 0), clear=clear, sound=any(s["codec_type"] == "audio" for s in d["streams"]), codec=v["codec_name"], frames=int(v.get("nb_read_packets", 0)), hdr=v.get("color_transfer") in ("arib-std-b67", "smpte2084"))


def open_clip(path):
    """how ffmpeg must open a clip so that it does not lose its transparency"""
    return (["-c:v", "libvpx-vp9"] if str(path).lower().endswith(".webm") else []) + ["-i", str(path)]


def pictures(done):
    return ["-framerate", "30", "-i", os.path.join(done, "f_%04d.png")]


def board(path, w, h):
    """a quiet grey chess board: shows what is empty"""
    y, x = np.mgrid[0:h, 0:w]
    s = max(16, min(w, h) // 27)
    cv2.imencode(".png", np.where((x // s + y // s) % 2, 96, 74).astype(np.uint8))[1].tofile(path)


def make(done, wav, out, formats=("mov", "webm")):
    sound = ["-i", wav]
    if "mov" in formats:
        run(*pictures(done), *sound, "-map", "0:v", "-map", "1:a", "-vf", SCALE, "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", "-alpha_bits", "8", "-qscale:v", "12", "-vendor", "apl0", *TAGS, "-c:a", "pcm_s16le", "-shortest", os.path.join(out, "clip.mov"))
    if "webm" in formats:
        run(*pictures(done), *sound, "-map", "0:v", "-map", "1:a", "-vf", SCALE, "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-crf", "22", "-b:v", "0", "-row-mt", "1", "-cpu-used", "4", *TAGS, "-c:a", "libopus", "-b:a", "160k", "-shortest", os.path.join(out, "clip.webm"))


def over(done, wav, out, back, size, name):
    """the pictures over a colour "#rrggbb", a picture file or a film"""
    w, h = size
    fit = "scale=%d:%d:force_original_aspect_ratio=increase:flags=lanczos,crop=%d:%d,setsar=1" % (w, h, w, h)
    if back.startswith("#"):
        b, fit = ["-f", "lavfi", "-i", "color=c=0x%s:s=%dx%d:r=30,format=gbrp" % (back[1:], w, h)], "null"
    elif back.lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".bmp")):
        b = ["-loop", "1", "-framerate", "30", "-i", back]
    else:
        b, fit = ["-stream_loop", "-1", "-i", back], fit + ",fps=30"
    run(*b, *pictures(done), "-i", wav, "-filter_complex", "[0:v]%s,format=gbrp[b];[1:v]format=gbrap[t];[b][t]overlay=format=gbrp:shortest=1,%s[v]" % (fit, SCALE), "-map", "[v]", "-map", "2:a", *H264, *AAC, "-shortest", os.path.join(out, name))


def plain(done, wav, out, name):
    run(*pictures(done), "-i", wav, "-map", "0:v", "-map", "1:a", "-vf", SCALE, *H264, *AAC, "-shortest", os.path.join(out, name))


def check(done, frames, clear):
    """looks at about forty pictures: is anything there, is the ground really empty, does something touch the edge at the end?"""
    notes, faults, cover, edge = [], [], [], []
    todo = sorted({round(i) for i in np.linspace(0, frames - 1, min(frames, 40))})
    for n in todo:
        im = alpha.load(os.path.join(done, "f_%04d.png" % n), cv2.IMREAD_UNCHANGED)
        if im is None:
            faults.append("picture %d is missing or damaged" % n)
            continue
        if not clear:
            cover.append(float(im.std()))
            continue
        if im.ndim != 3 or im.shape[2] != 4:
            faults.append("picture %d has no transparency" % n)
            continue
        a = im[..., 3]
        cover.append(float((a > 127).mean()))
        edge.append(max(float((q > 127).mean()) for q in (a[:2], a[-2:], a[:, :2], a[:, -2:])))
    if cover and max(cover) < (.004 if clear else 2):
        faults.append("the pictures are empty")
    if clear and cover and min(cover) > .97:
        faults.append("the background is not empty")
    if clear and edge and edge[-1] > .01:
        notes.append("at the end something touches the edge of the picture; a shorter text or another size may look better")
    if len(faults) > 4:
        faults = faults[:3] + ["and %d more" % (len(faults) - 3)]
    return dict(passed=not faults, faults=faults, notes=notes, covered="%.0f %% of the picture at most" % (100 * max(cover or [0])) if clear else None)
