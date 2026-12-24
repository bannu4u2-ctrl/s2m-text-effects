"""One clock for picture and sound. The routine was made for 10 seconds: a shorter video plays it faster,
a longer one keeps its speed and repeats the letter moves and the lightning. All times below are routine times."""
import json, os
TITLE = json.load(open(os.environ["TITLE"], encoding="utf-8"))
FPS = 30
SECONDS = float(TITLE.get("seconds", 10))
FRAMES = int(round(SECONDS * FPS))
SPEED = max(float(TITLE.get("speed", 1)), 10.0 / SECONDS)   # chosen speed, but fast enough to finish the routine
END = SECONDS * SPEED                                   # length of the routine: never less than 10
STEP = 3 if TITLE.get("draft") else 1                   # a moving preview renders every third frame
REST, BACK, LAP = 9.7, 4.2, 5.5                         # everything stands still at REST and at BACK, LAP apart
LAPS = int((END - REST) / LAP + 0.35)
LAP_SPEED = LAP * LAPS / (END - REST) if LAPS else 1.0
STRIKE_LAP = 5.2
STRIKE_LAPS = int((END - 10) / STRIKE_LAP + 0.99)

ROWS = TITLE["lines"]
_order = TITLE.get("params", {}).get("effects") or [0, 1, 2]
LIGHTS = {"firefly": 0, "lightning": 1, "water": 2}
MOTIONS = {"cross": 0, "flip": 1, "turn": 2, "still": 3, "wave": 4}
KIND = [LIGHTS.get(r.get("effect"), _order[j % len(_order)]) for j, r in enumerate(ROWS)]
MOVE = [MOTIONS.get(r.get("motion"), k) for r, k in zip(ROWS, KIND)]

def move_time(t):
    return BACK + ((t - REST) * LAP_SPEED) % LAP if LAPS and REST <= t < END - 1e-6 else t

def late(kinds, j, step):
    """rows of the same kind follow each other a little later, but never so late that they miss the end"""
    same = kinds.count(kinds[j])
    return min(step, 2 * step / max(same - 1, 1)) * kinds[:j].count(kinds[j])
