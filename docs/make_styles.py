"""Writes docs/STYLES.md from the style.json of every style: python docs/make_styles.py"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
sys.path.insert(0, ROOT)
import s2m

out = ["# All styles and their settings", "", "This page is written by `python docs/make_styles.py` from the `style.json` files. Do not change it by hand.", ""]
for k, s in s2m.styles().items():
    pic = "examples/%s.jpg" % k
    out += ["## " + s["name"], "", s["what"], ""] + (["![%s](../%s)" % (s["name"], pic), ""] if os.path.isfile(os.path.join(ROOT, pic)) else []) + ["- **Name in commands:** `%s`" % k, "- **Good for:** " + s["good_for"], "- **Letters:** " + s["languages"], "- **Needs:** " + ", ".join(dict(blender="Blender", gpu="a graphics card (without one it is very slow)", browser="Chrome or Edge")[n] for n in s["needs"])]
    if s.get("seconds_range"):
        out.append("- **Length:** %d to %d seconds" % tuple(s["seconds_range"]))
    if s.get("limits"):
        out.append("- **Limits:** " + s["limits"])
    if s.get("studio"):
        out.append("- **Own room** (`--background studio`): " + s["studio"])
    if s.get("photo"):
        out.append("- **With `--background photo.jpg`** the title lays its light and shadow on the photo")
    out += ["", "```", 'python s2m.py make --style %s --text "%s" --colors "%s" --out out/%s' % (k, s["text"], s["colors"], k), "```", ""]
    if s.get("settings"):
        out += ["| Setting (`--set key=value`) | What it does | Values | Default |", "|---|---|---|---|"]
        for q in s["settings"]:
            v = "%g to %g" % (q["min"], q["max"]) if "min" in q else ", ".join(str(o).lower() if isinstance(o, bool) else o for o in q["options"]) if "options" in q else "colour" if str(q["default"]).startswith("#") else "true, false" if isinstance(q["default"], bool) else "text"
            d = str(q["default"]).lower() if isinstance(q["default"], bool) else q["default"]
            out.append("| `%s` | %s | %s | %s |" % (q["key"], q["what"].replace("|", "\\|"), v, str(d).replace("|", "\\|") if d != "" else "(empty)"))
        out.append("")
open(os.path.join(ROOT, "docs", "STYLES.md"), "w", encoding="utf-8", newline="\n").write("\n".join(out))
print("written", len(out), "lines")
