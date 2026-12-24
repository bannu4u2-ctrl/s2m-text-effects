"""Music and sounds of the Christmas film, made here from nothing: "Jingle Bells" (1857, free for everyone) on music box and bells, sleigh bells, soft bass and strings,
a shimmer as the letters come, soft knocks as the gifts land, a whoosh and the fireworks. python tune.py title.json fall.npz OUT.wav"""
import json, sys, wave, numpy as np
T = json.load(open(sys.argv[1], encoding="utf8")); F = np.load(sys.argv[2]); SR = 48000; SEC = T["seconds"]; K = SEC / 15; n = int(SEC * SR); L = np.zeros((n + SR * 4, 2)); rng = np.random.default_rng(3)
def add(x, t, g=1.0, pan=0.0):
    i = int(t * SR)
    if i < 0 or i >= n: return
    x = x[:len(L) - i]; L[i:i + len(x), 0] += x * g * np.cos((pan + 1) * np.pi / 4); L[i:i + len(x), 1] += x * g * np.sin((pan + 1) * np.pi / 4)
f = lambda m: 440 * 2 ** ((m - 69) / 12); tt = lambda d: np.arange(int(d * SR)) / SR
def bell(m, d=1.8, bright=1.0): t = tt(d); h = f(m); return sum(a * np.sin(2 * np.pi * h * r * t + p) * np.exp(-t * k) for r, a, k, p in ((1, 1, 2.6, 0), (2, .35 * bright, 4, .4), (3.01, .22 * bright, 6.5, 1), (4.2, .12 * bright, 10, 2), (6.8, .05 * bright, 16, 0))) * np.minimum(1, t / .002)
def box(m, d=1.2): t = tt(d); h = f(m); return (np.sin(2 * np.pi * h * t) * np.exp(-t * 4) + .30 * np.sin(2 * np.pi * h * 3.93 * t) * np.exp(-t * 11) + .12 * np.sin(2 * np.pi * h * 9.2 * t) * np.exp(-t * 25)) * np.minimum(1, t / .0015)
def low(m, d): t = tt(d); h = f(m); return (np.sin(2 * np.pi * h * t) + .35 * np.sin(4 * np.pi * h * t) + .1 * np.sin(6 * np.pi * h * t)) * np.exp(-t * 2.2) * np.minimum(1, t / .008)
def strings(ms, d):
    t = tt(d + .5); o = 0
    for m in ms:
        for dt in (-.05, .04, .09): p = 2 * np.pi * f(m + dt) * t + .5 * np.sin(2 * np.pi * 5 * t + dt * 50); o = o + sum(np.sin(k * p) / k ** 1.7 for k in range(1, 7))
    return o / 9 * np.minimum(1, t / .30) * np.clip((d + .5 - t) / .5, 0, 1)
def hiss(d, lo, hi): N = int(d * SR); X = np.fft.rfft(rng.normal(size=N)); q = np.fft.rfftfreq(N, 1 / SR); X *= (q > lo) * (q < hi); x = np.fft.irfft(X, N); return x / (np.abs(x).max() + 1e-9)
def sleigh(g): t = tt(.16); x = sum(np.sin(2 * np.pi * h * t + rng.uniform(0, 6)) for h in rng.uniform(4300, 9500, 9)) / 9 + .5 * hiss(.16, 5000, 12000); add(x * np.exp(-t * 28) * np.minimum(1, t / .003), g[0], g[1], g[2])
# eight bars that fill the film; the last note rings out
G = 67; beat = (SEC - 1.35 * K) / 32; t0 = .30 * K; at = lambda b: t0 + b * beat
E_, D_, C_, F_, G_ = 76, 74, 72, 77, 79
song = [(0, E_, 1), (1, E_, 1), (2, E_, 2), (4, E_, 1), (5, E_, 1), (6, E_, 2), (8, E_, 1), (9, G_, 1), (10, C_, 1.5), (11.5, D_, .5), (12, E_, 4), (16, F_, 1), (17, F_, 1), (18, F_, 1.5), (19.5, F_, .5), (20, F_, 1), (21, E_, 1), (22, E_, 1), (23, E_, .5), (23.5, E_, .5), (24, G_, 1), (25, G_, 1), (26, F_, 1), (27, D_, 1), (28, C_, 4)]
for b, m, d in song:
    acc = 1.0 if b % 4 == 0 else .82; add(box(m + 12), at(b), .20 * acc, -.15); add(bell(m, 2.2), at(b), .17 * acc, .2)
    if b >= 16: add(bell(m - 12, 2.0, .6), at(b), .08, -.3)
    if b >= 24: add(box(m + 16 if m in (C_, F_) else m + 15, 1.0), at(b), .07, .4)
CH = [(0, 48, (60, 64, 67)), (4, 48, (60, 64, 67)), (8, 48, (60, 64, 67)), (12, 48, (60, 64, 67)), (16, 53, (60, 65, 69)), (20, 48, (60, 64, 67)), (24, 43, (59, 62, 67)), (28, 48, (60, 64, 67, 72))]
for b, m, ch in CH:
    add(strings(ch, 4 * beat), at(b), .050 + .025 * (b >= 16), .0); [add(low(m if q % 2 == 0 else m + 7 if m != 43 else 50, .7), at(b + q), .16, 0) for q in range(4 if b < 28 else 1)]
    if b < 28: [add(box(ch[(q) % 3] + 12, .6), at(b + q + .5), .045, .5 if q % 2 else -.5) for q in range(4)]
for b in np.arange(-0.0, 29.5, .5): sleigh((at(b), .085 if b % 1 == 0 else .05, .3 * np.sin(b)))
for q, m in enumerate((72, 76, 79, 84, 88, 91)): add(bell(m, 3.0), at(28) + q * .055, .07, -.5 + .2 * q)
# the letters: a rising shimmer; one small bell for every letter
let = [c for r in T["wish"] for c in r if c != " "]; W0 = [1.15 + .15 * i + 1.2 for i in range(len(let))]
for i, t in enumerate(W0): add(bell((84, 86, 88, 91, 93, 96)[i % 6], .9, .5), t * K, .035, -.6 + 1.2 * i / len(let))
d = 3.6 * K; x = hiss(d, 3500, 14000); u = np.linspace(0, 1, len(x)); add(x * np.sin(np.pi * u) ** 2 * (.5 + .5 * np.sin(2 * np.pi * 9 * tt(d)[:len(x)])), .8 * K, .035)
# the year: three soft whooshes and a deep, short landing
for t, g in ((7.5, .8), (8.3, .8), (9.2, 1.0)): d = 1.0 * K; x = hiss(d, 250, 2600); u = np.linspace(0, 1, len(x)); add(x * np.sin(np.pi * u ** 1.6) ** 2, t * K, .055 * g, -.3 + .3 * (t - 7.5))
ny = sum(len(r.replace(" ", "")) for r in T["year"][:-1]); hit = (7.75 + .09 * (ny + len(T["year"][-1]) - 1) + .25 + 1.15) * K; q = tt(.9); add(np.sin(2 * np.pi * (52 + 60 * np.exp(-q * 22)) * q) * np.exp(-q * 5.5), hit - .05, .34); add(hiss(1.6, 6000, 15000) * np.exp(-tt(1.6) * 3.2), hit - .02, .055); [add(bell(m, 1.6), hit + .04 * i, .04, -.4 + .2 * i) for i, m in enumerate((84, 88, 91, 96, 100))]
# gifts: a soft knock at every first touch of the ground
M = F["M"]; kd = [str(k) for k in F["kind"]]; z = M[:, :, 2, 3]; v = np.diff(z, axis=0) * 30
for i, k in enumerate(kd):
    h = np.where((v[1:, i] > -1.2) & (v[:-1, i] < -2.0))[0]
    if len(h):
        g = k.startswith("gift"); e = tt(.22 if g else .10); p = np.clip(M[h[0] + 1, i, 0, 3] / 2.5, -.8, .8); x = np.sin(2 * np.pi * (rng.uniform(120, 190) if g else rng.uniform(1500, 2600)) * e) * np.exp(-e * (26 if g else 60)) + (.35 if g else .25) * hiss(len(e) / SR, 200, 3000)[:len(e)] * np.exp(-e * 45); add(x, (h[0] + 1) / 30, .10 if g else .020, p)
# fireworks far away
for a, p in ((-.15, -.5), (.35, .6), (.95, -.8), (1.5, .2), (2.05, .8), (2.6, -.5), (3.2, .4)): t = hit + a * K + .10; e = tt(1.4); add(hiss(1.4, 60, 700) * np.exp(-e * 6), t, .16, p); add(hiss(1.4, 2500, 9000) * np.exp(-e * 2.8) * (rng.random(len(e)) > .985).astype(float).repeat(1), t + .12, .30, p)
# a small room, then even loudness
wet = np.zeros_like(L)
for d, g in ((.031, .30), (.047, .26), (.071, .22), (.103, .18), (.149, .14), (.211, .11), (.307, .08), (.433, .05)): k = int(d * SR); wet[k:, 0] += L[:-k, 1] * g; wet[k:, 1] += L[:-k, 0] * g
L = (L + .55 * wet)[:n]; e = np.linspace(0, 1, int(.9 * K * SR)); L[-len(e):] *= (np.cos(np.pi * e) * .5 + .5)[:, None]; L[:480] *= np.linspace(0, 1, 480)[:, None]
L = np.tanh(L / np.abs(L).max() * 1.25); L = L / np.abs(L).max() * .56
with wave.open(sys.argv[3], "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((L * 32767).astype("<i2").tobytes())
print("sound", SEC, "s, hit", round(hit, 2))
