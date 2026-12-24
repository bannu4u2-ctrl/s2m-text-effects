# Shared light events: lightning bolts (VISUAL) and water drops (CREATIONS). u = 0..1 across the word, w = 0..1 up it.
import numpy as np

def bolts(seed=5):
    """Separate strikes, 1-2 s apart, each a different shape in a different part of the word."""
    r = np.random.default_rng(seed)
    V = lambda u, w: np.array([u, w])

    def jag(p0, p1, n, du, dw):
        pts = [V(*p0)]
        for i in range(1, n):
            f, side = i / n, 1 if i % 2 else -1
            pts.append(V(*p0) * (1 - f) + V(*p1) * f + V(side * du + r.normal(0, du / 3), side * dw + r.normal(0, dw / 3)))
        return pts + [V(*p1)]

    def fork(main, at, du, dw):
        q = main[at]
        return (at, [q, q + V(du * 0.45, dw * 0.6), q + V(du * 0.6, dw * 0.45), q + V(du, dw)])

    plan = []
    m = jag((0.04, 0.95), (0.40, 0.05), 7, 0.035, 0.06)                 # diagonal strike, left, going down
    plan.append((4.7, m, [fork(m, 2, 0.14, 0.15), fork(m, 4, -0.10, -0.35)], 3.6))
    m = jag((0.98, 0.55), (0.52, 0.45), 9, 0.012, 0.36)                 # crack running right to left
    plan.append((6.0, m, [fork(m, 3, -0.08, 0.45), fork(m, 6, -0.07, -0.45)], 4.2))
    c = V(0.27, 0.5)                                                    # spark burst from one point
    m = [c, c + V(0.05, 0.2), c + V(0.09, 0.55)]
    arms = [(0, [c] + [c + V(du * f + r.normal(0, 0.008), dw * f + r.normal(0, 0.07)) for f in (0.5, 1.0)])
            for du, dw in ((-0.17, 0.45), (-0.19, -0.3), (0.02, -0.65), (0.18, -0.25), (-0.05, 0.6), (0.17, 0.12))]
    plan.append((7.5, m, arms, 2.4))
    m = jag((0.66, -0.08), (0.80, 1.08), 6, 0.06, 0.02)                 # one tall strike shooting upward
    plan.append((9.0, m, [fork(m, 2, -0.17, 0.3), fork(m, 3, 0.19, 0.25), fork(m, 4, -0.13, 0.2)], 3.0))
    m = jag((0.0, 0.25), (1.0, 0.75), 17, 0.01, 0.30)                   # long bolt across the whole word
    plan.append((10.15, m, [fork(m, 4, 0.05, 0.6), fork(m, 11, 0.06, -0.55)], 11.0))
    m = jag((0.93, 1.05), (0.62, 0.0), 7, 0.045, 0.04)                  # double strike, right side
    m2 = jag((0.55, 1.0), (0.42, 0.1), 5, 0.035, 0.03)
    plan.append((13.0, m, [fork(m, 3, -0.16, -0.2)], 3.8))
    plan.append((13.22, m2, [fork(m2, 2, 0.12, -0.25)], 3.8))
    return [dict(t=t, main=m, branches=br, speed=sp * 2.2, u=float(np.clip(np.mean([p[0] for p in m]), 0, 1)))
            for t, m, br, sp in plan]

def drops(seed=9, t0=4.2, t1=14.0):
    r = np.random.default_rng(seed); out = []; t = t0; k = 0
    while t < t1:
        u = [0.2, 0.75, 0.45, 0.93, 0.07, 0.6, 0.33][k % 7] + r.uniform(-0.04, 0.04)
        out.append(dict(t=float(t), u=float(u), w=float(r.uniform(0.15, 0.85)), speed=float(r.uniform(0.55, 1.0))))
        t += float(r.uniform(0.6, 1.3)); k += 1
    return out


def thin_bolts(seed=12, W=6.1, H=1.3):
    """Fine branching lightning that runs from one end of the word to the other.
    Each line: points (u, w), arrival fraction of every point, thickness, strength."""
    r = np.random.default_rng(seed)

    def wiggle(a, b, rough=0.14, depth=6):
        pts = [np.array(a, float), np.array(b, float)]
        for _ in range(depth):
            out = [pts[0]]
            for p, q in zip(pts, pts[1:]):
                d = q - p
                n = np.array([-d[1], d[0]])
                out += [(p + q) / 2 + n * r.normal(0, rough), q]
            pts = out
        return pts

    def length(pts):
        return np.concatenate([[0], np.cumsum([np.linalg.norm(q - p) for p, q in zip(pts, pts[1:])])])

    def strike(t, stops):
        S = np.array([W, H])
        main = []
        for a, b in zip(stops, stops[1:]):
            main += wiggle(np.array(a) * S, np.array(b) * S)[1 if main else 0:]
        run = length(main); total = run[-1]
        lines = [(main, run / total, 0.011, 1.0)]

        def grow(parent, frac, at, level):
            p = parent[at]
            heading = parent[min(at + 6, len(parent) - 1)] - parent[max(at - 6, 0)]
            ang = np.arctan2(heading[1], heading[0]) + r.choice([-1, 1]) * r.uniform(0.45, 1.15)
            L = r.uniform(0.45, 1.25) if level == 1 else r.uniform(0.15, 0.45)
            br = wiggle(p, p + L * np.array([np.cos(ang), np.sin(ang)]), 0.17, 5)
            f = frac[at] + length(br) / total
            lines.append((br, f, 0.0075 if level == 1 else 0.0055, 0.85 if level == 1 else 0.65))
            if level == 1:
                for k in r.choice(np.arange(6, len(br) - 4), 2, replace=False):
                    grow(br, f, int(k), 2)

        for k in np.linspace(0.08, 0.9, 8):
            grow(main, run / total, int(np.searchsorted(run / total, k + r.uniform(-0.04, 0.04))), 1)
        return dict(t=t, lines=lines, u=float(stops[0][0]))

    return [
        strike(4.7,   [(-0.02, 0.62), (0.45, 0.45), (1.02, 0.55)]),      # left to right
        strike(6.0,   [(1.02, 0.98), (0.55, 0.55), (-0.02, 0.22)]),      # top right down to left
        strike(7.5,   [(-0.02, 0.15), (0.40, 0.62), (1.02, 0.85)]),      # bottom left rising
        strike(9.0,   [(0.88, 1.08), (0.70, 0.52), (-0.02, 0.45)]),      # like the reference, from high right
        strike(10.15, [(1.02, 0.35), (0.50, 0.65), (-0.02, 0.60)]),      # right to left
        strike(13.0,  [(-0.02, 0.85), (0.52, 0.35), (1.02, 0.25)]),      # falling to the right
        strike(13.25, [(1.02, 0.70), (0.60, 0.80), (0.10, 0.30)]),       # answering strike
    ]


def thin_bolts_10(W=6.1, H=1.3):
    """Four of the strikes, timed for the 10 second cut."""
    S = thin_bolts(W=W, H=H)
    return [dict(S[i], t=t) for i, t in zip((0, 1, 3, 4), (4.5, 5.8, 7.2, 8.5))]


def thin_bolts_16(W=6.1, H=1.3):
    """Six strikes for the letter-rotation cut."""
    S = thin_bolts(W=W, H=H)
    return [dict(S[i], t=t) for i, t in zip((0, 1, 2, 3, 4), (4.6, 6.9, 8.6, 10.2, 13.45))]
