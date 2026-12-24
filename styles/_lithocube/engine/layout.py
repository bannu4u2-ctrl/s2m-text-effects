"""Turn the asked lines into rows that suit the frame. All lengths are in scene units: the frame is 12.96 wide.
Wide frames keep the lines as typed; square and tall frames break lines between words so the letters stay large."""
import unicodedata
FRAME_W, FULL = 12.96, 10.6
CHAR = 0.85                                        # width of one letter compared with its height, bold capitals
FILL = 0.62                                        # part of the frame height the title may use

def _break(line, limit):
    rows, words = [], line["text"].split()
    for i, w in enumerate(words):
        if rows and len(rows[-1][0]) + 1 + len(w) <= limit:
            rows[-1][0] += " " + w
            rows[-1][1].append(i)
        else:
            rows.append([w, [i]])
    return rows

def _count(text):
    """letters that take up width: vowel signs and joined consonants of Indian scripts do not"""
    n, joined = 0, False
    for c in text:
        mark = unicodedata.category(c).startswith("M") and unicodedata.name(c, "").split()[-1] not in ("ANUSVARA", "VISARGA")
        n += not mark and not joined
        joined = "VIRAMA" in unicodedata.name(c, "")
    return max(n, 1)

def _measure(rows, aspect):
    n = len(rows)
    out = []
    for text, *_ in rows:
        c = _count(text)
        if aspect >= 1.5:
            w = min(FULL, (0.9 * c + max(0, c - 8) * 0.25) * min(max(3 / n, 1), 1.8))
        else:
            w = min(FULL, 2.1 * CHAR * c)
        out.append((w, w / (CHAR * c)))
    gap = 0.36 * max(1, sum(h for _, h in out) / n / 1.0)
    return out, sum(h for _, h in out) + gap * (n - 1)

def plan(lines, size):
    """rows: text, width, line number, word numbers, and the row's place as fractions of the frame height"""
    aspect = size[0] / size[1]
    asis = [[l["text"], list(range(len(l["text"].split()))), k] for k, l in enumerate(lines)]
    best = asis
    if aspect < 1.5 or max(len(l["text"]) for l in lines) > 18:
        score = -1
        for limit in range(40, 3, -1):
            rows = [[*r, k] for k, l in enumerate(lines) for r in _break(l, limit)]
            m, total = _measure(rows, aspect)
            s = min(1, FILL * FRAME_W / aspect / total) * min(h for _, h in m)
            if s > score * 1.02:
                score, best = s, rows
    m, total = _measure(best, aspect)
    zoom = max(1, total / (FILL * FRAME_W / aspect))
    frame_h = FRAME_W / aspect * zoom
    y = 0.5 - (total / 2 + 0.15) / frame_h
    gap = (total - sum(h for _, h in m)) / max(len(best) - 1, 1)
    out = []
    for (text, words, k), (w, h) in zip(best, m):
        out.append(dict(text=text, width=round(w, 2), line=k, words=words, top=y, bottom=y + h / frame_h, side=0.5 - w / zoom / FRAME_W / 2))
        y += (h + gap) / frame_h
    return out

def apply(title):
    """title.json as typed -> the same title with one entry per row. A title that already has widths and no size is kept."""
    size = title.get("size") or [1920, 1080]
    if not title.get("size") and all("width" in l for l in title["lines"]):
        return dict(title, size=size)
    rows = []
    for r in plan(title["lines"], size):
        l = title["lines"][r["line"]]
        row = dict(text=r["text"], width=r["width"])
        for key in ("effect", "motion"):
            if l.get(key):
                row[key] = l[key]
        for key in ("lights", "keep_body", "glow_asked"):
            if l.get(key):
                row[key] = [l[key][min(i, len(l[key]) - 1)] for i in r["words"]]
        rows.append(row)
    return dict(title, size=size, lines=rows)
