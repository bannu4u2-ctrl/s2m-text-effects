"""Before publishing: is anything in here that must not go out? python tests/check_clean.py
Looks for phone numbers, e-mail addresses, places on a private computer, passwords and keys, large files and forgotten renders."""
import os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIMIT, ALL = 1_000_000, 8_000_000                                       # bytes: one file, everything together
LARGE_OK = {"styles/wave-fabric/engine/vendor/three.core.js"}
OTHERS = ("styles/wave-fabric/engine/vendor/", "fonts/")                 # work of others: only the size is checked
KINDS = {".py", ".js", ".html", ".json", ".md", ".txt", ".ttf", ".png", ".jpg", ".cff", ".yml", ""}
LOOK = {
    "a phone number": r"(?<![\d.#])(?:\+?\d{1,3}[ -]?)?[6-9]\d{9}(?!\d)",
    "an e-mail address": r"[\w.+-]+@(?!v?\d)[\w-]+\.[a-z]{2,}",
    "a place on a private computer": r"(?i)\b[a-z]:[\\/]+(?!windows|program|ffmpeg|x\b)[\w-]+|/home/\w+|/Users/\w+",
    "a password or key": r"(?i)(?:api[_-]?key|passw(?:or)?d|secret|token)\s*[:=]\s*['\"][^'\"]{6,}|\b(?:sk|ghp|gho|github_pat|AKIA)[-_A-Za-z0-9]{16,}|-----BEGIN [A-Z ]*PRIVATE KEY",
}
found, total = [], 0
listed = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True) if os.path.isdir(os.path.join(ROOT, ".git")) else None
if listed and not listed.returncode:
    files = listed.stdout.splitlines()
else:
    files = [os.path.relpath(os.path.join(d, f), ROOT).replace("\\", "/") for d, _, fs in os.walk(ROOT) for f in fs]
    files = [f for f in files if not re.match(r"(out|\.git|\.venv)/|(.*/)?__pycache__/", f)]
for f in sorted(files):
    size = os.path.getsize(os.path.join(ROOT, f))
    total += size
    if size > LIMIT and f not in LARGE_OK:
        found.append("%s: large, %.1f MB" % (f, size / 1e6))
    name = os.path.basename(f)
    if os.path.splitext(f)[1].lower() not in KINDS and not name.startswith(".git") or re.search(r"(?i)backup|codes|\.env|credential", name):
        if not f.startswith("examples/"):
            found.append(f + ": this kind of file does not belong here")
    if f.startswith(OTHERS):
        continue
    try:
        text = open(os.path.join(ROOT, f), encoding="utf-8").read()
    except UnicodeDecodeError:
        continue
    for n, line in enumerate(text.splitlines(), 1):
        for what, how in LOOK.items():
            m = re.search(how, line)
            if m and f != "tests/check_clean.py":
                found.append("%s, line %d: %s: %s" % (f, n, what, m[0][:12] + "..."))
if total > ALL:
    found.append("everything together is %.1f MB; it should stay under %.0f" % (total / 1e6, ALL / 1e6))
for l in ("LICENSE", "THIRD_PARTY.md", "README.md", "fonts/Sora-OFL.txt", "styles/wave-fabric/engine/vendor/LICENSE-three.txt", "styles/wave-fabric/engine/vendor/LICENSE-tiny-sdf.txt"):
    if l not in files:
        found.append("missing: " + l)
print("%d files, %.1f MB" % (len(files), total / 1e6))
print("\n".join(["NOT CLEAN"] + ["  " + f for f in found]) if found else "clean")
sys.exit(bool(found))
