# Each word's own kinetic routine (seconds). Every move starts and ends upright, in the word's own place.
# row 0 heavy and slow, row 1 medium, row 2 quick
import math

MOVES = {
    0: [("tilt", 7.1, 1)],
    1: [("tilt", 6.1, -1)],
    2: [("whip", 4.8, -1), ("pop", 7.7, 1)],
}
LENGTH = {"whip": (2.0, 1.8, 1.4), "tilt": (2.6, 2.2, 1.7), "flip": (2.8, 2.3, 1.7),
          "spin": (2.9, 2.4, 1.8), "pop": (1.8, 1.6, 1.3)}

def _clamp(a):
    return min(max(a, 0.0), 1.0)

def _smooth(a):
    a = _clamp(a)
    return a * a * (3 - 2 * a)

def _buzz(tau, hz=10.0, decay=6.5):
    return math.sin(2 * math.pi * hz * tau) * math.exp(-decay * tau) if tau > 0 else 0.0

def state(word, t, room=1.0):
    """offset x, y, z, rotation x (flip), y (tilt), z (spin), skew, scale. room (0..1): how much of the forward punch fits in the frame"""
    ox = oy = oz = rx = ry = rz = skew = 0.0
    scale = 1.0
    if word > 2:                            # still or wave: the row itself stays in place
        return ox, oy, oz, rx, ry, rz, skew, scale
    for kind, t0, sign in MOVES[word]:
        dur = LENGTH[kind][word]
        u = (t - t0) / dur
        if not 0.0 <= u <= 1.0:
            continue
        tau = t - t0
        if kind == "whip":                      # lean, shoot out, fly back in skewed, shake, stand up
            if u < 0.22:
                q = (u / 0.22) ** 3
                ox += -sign * 0.8 * q
                skew += sign * 0.55 * _smooth(u / 0.12)
            else:
                q = _clamp((u - 0.22) / 0.30)
                e = 1 - (1 - q) ** 4
                ox += sign * 0.8 * (1 - e)
                skew += sign * 0.55 * (1 - _smooth((u - 0.45) / 0.30))
                land = tau - 0.50 * dur
                ox += 0.20 * sign * _buzz(land)
                skew += 0.09 * _buzz(land, 8.0, 5.0)
        elif kind == "tilt":                    # come forward, rock, settle upright
            env = math.sin(math.pi * u)
            oy += -1.6 * env
            ry += sign * math.radians((9, 4, 7)[word]) * math.sin(2 * math.pi * 1.5 * u) * env
            skew += sign * 0.16 * math.sin(2 * math.pi * u) * env
        elif kind == "flip":                    # one full turn end over end
            rx += sign * 2 * math.pi * _smooth(u / 0.78)
            oy += -0.8 * math.sin(math.pi * u)
            ox += 0.08 * _buzz(tau - 0.78 * dur)
        elif kind == "spin":                    # one full turn about its own upright axis
            rz += sign * 2 * math.pi * _smooth(u / 0.80)
            ox += 0.08 * _buzz(tau - 0.80 * dur)
        elif kind == "pop":                     # punch toward the camera, shake, drop back
            env = math.sin(math.pi * _clamp(u / 0.85))
            scale *= 1 + 0.10 * env * room
            oy += -2.2 * env * room
            ox += 0.14 * _buzz(tau - 0.35 * dur, 12.0, 5.0)
            oz += 0.07 * _buzz(tau - 0.35 * dur, 9.0, 5.0)
    return ox, oy, oz, rx, ry, rz, skew, scale
