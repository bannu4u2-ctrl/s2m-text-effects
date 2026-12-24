# Per-letter moves for the 10 s cut. Five named patterns, one per letter, each repeating on the same clock.
# axis: h = turns sideways, v = top over bottom, d / e = the two diagonals. depth < 0 comes toward the camera.
import math
import clock

AXES = {"h": (0.0, 0.0, 1.0), "v": (1.0, 0.0, 0.0), "d": (0.7071, 0.0, 0.7071), "e": (-0.7071, 0.0, 0.7071)}
PATTERNS = {                                     # axis, turn direction, depth
    "sweep_near":  ("h", 1, -1.7),
    "tumble_away": ("v", -1, 1.3),
    "cross_near":  ("d", 1, -1.7),
    "sweep_away":  ("h", -1, 1.3),
    "cross_back":  ("e", -1, -1.2),
}
LETTERS = ["sweep_near", "tumble_away", "cross_near", "sweep_away", "cross_back"]      

# (word, letter, start, length, axis, direction, depth)
EVENTS = []

def configure(counts, kinds):
    """build the schedule for any number of rows; rows of the same kind follow each other a little later"""
    EVENTS.clear()
    for row, (n, kind) in enumerate(zip(counts, kinds)):
        late = clock.late(list(kinds), row, 0.3)
        if kind == 0:
            step = min(0.36, 1.44 / max(n - 1, 1))
            for cycle in range(2):
                for i in range(n):
                    ax, sign, depth = PATTERNS[LETTERS[i % len(LETTERS)]]
                    EVENTS.append((row, i, 4.7 + late + step * i + 1.85 * cycle, 1.1, ax, sign, depth))
        elif kind == 1:                              # top over bottom, neighbours opposite
            for i in range(n):
                EVENTS.append((row, i, 6.3 + late + min(0.16, 0.8 / max(n - 1, 1)) * i, 1.3, "v", 1 if i % 2 == 0 else -1, -0.5))
        elif kind == 4:                              # a wave runs through the line, twice
            for cycle in range(2):
                for i in range(n):
                    EVENTS.append((row, i, 4.9 + late + min(0.12, 1.1 / max(n - 1, 1)) * i + 1.9 * cycle, 1.2, None, 1, -0.5))
        elif kind == 2:                              # sideways, neighbours opposite
            for i in range(n):
                EVENTS.append((row, i, 5.2 + late + min(0.15, 1.2 / max(n - 1, 1)) * i, 1.5, "h", 1 if i % 2 == 0 else -1, -0.5))

def _s(a):
    a = min(max(a, 0.0), 1.0)
    return a * a * a * (a * (6 * a - 15) + 10)   # starts and stops with no jerk

def state(word, letter, t):
    """(axis, angle, (x, y, z) offset). A full turn ends where it began, so repeats never jump."""
    axis, ang, oy, oz = (0.0, 0.0, 1.0), 0.0, 0.0, 0.0
    for w, i, t0, dur, ax, sign, depth in EVENTS:
        if w != word or i != letter:
            continue
        u = (t - t0) / dur
        if 0.0 <= u <= 1.0 and ax is None:
            oy += depth * math.sin(math.pi * u) ** 2
            oz += 0.42 * math.sin(math.pi * u) ** 2
        elif 0.0 <= u <= 1.0:
            axis, ang = AXES[ax], sign * 2 * math.pi * _s(u)
            oy += depth * math.sin(math.pi * u) ** 2
    return axis, ang, (0.0, oy, oz)
