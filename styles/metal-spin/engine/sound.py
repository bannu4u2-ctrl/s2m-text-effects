"""Sound for the colour blocks, all made here with numpy (no samples, no licences): a whoosh on every arrival and leaving, a deep soft hit when a letter
stands before us, tiny metal clicks of the blocks, slowed down while close, and a glassy chord at the end. python sound.py SPEC.json OUT.wav"""
import json, sys, wave, numpy as np
spec = json.load(open(sys.argv[1], encoding="utf-8")); TM = spec["time"]; SR, END, K, E = 48000, spec["seconds"], TM["k"], TM["end"]      # E: end of the plan in its own seconds, K stretches it
n = int(round(SR * END)); L = np.zeros((n, 2)); rng = np.random.default_rng(3)
def put(s, t, pan=0.0, g=1.0):
    i = int(t * SR)
    if i < 0: s, i = s[-i:], 0
    s = s[:max(0, n - i)]
    a = (np.clip(pan, -1, 1) + 1) * np.pi / 4 if np.isscalar(pan) else (np.clip(pan[:len(s)], -1, 1) + 1) * np.pi / 4
    L[i:i + len(s), 0] += g * s * np.cos(a); L[i:i + len(s), 1] += g * s * np.sin(a)
def band(x, f, q):
    """noise through a moving band (state-variable filter)"""
    lo = bd = 0.0; out = np.empty(len(x)); k = 2 * np.sin(np.pi * np.minimum(f, SR / 7) / SR)
    for i in range(len(x)):
        hi = x[i] - lo - q * bd; bd += k[i] * hi; lo += k[i] * bd; out[i] = bd
    return out
def whoosh(ln, peak, f0, f1, f2):
    m = int(ln * SR); x = np.linspace(0, 1, m)
    env = np.where(x < peak, (x / peak) ** 2.4, ((1 - x) / (1 - peak)) ** 1.7)
    f = np.where(x < peak, f0 * (f1 / f0) ** (x / peak), f1 * (f2 / f1) ** ((x - peak) / (1 - peak)))
    s = band(rng.normal(0, 1, m), f, .55) + .5 * band(rng.normal(0, 1, m), f * .35, .5)
    s *= env; return s / np.abs(s).max()
def hit(f=52, ln=.7):
    t = np.arange(int(ln * SR)) / SR
    s = np.sin(2 * np.pi * (f * t + 26 * (1 - np.exp(-t * 22)) / 22)) * np.exp(-t * 6.5); return s * np.minimum(1, t * 400)
def click(f, slow):
    ln = .10 * slow; t = np.arange(int(ln * SR)) / SR
    s = sum(a * np.sin(2 * np.pi * f * r / slow ** .5 * t) * np.exp(-t * d / slow) for r, a, d in ((1, 1, 55), (2.76, .5, 80), (5.4, .28, 120)))
    return s * np.minimum(1, t * 3000)
F_ = TM["first"]; IN_ = [(*v, float(np.interp(i / max(len(F_) - 1, 1), (0, .25, .5, .75, 1), (-.45, -.25, 0, .25, .45)))) for i, v in enumerate(F_)]
for a, near, leave, home, pan in IN_:
    put(whoosh((near - a + .30) * K, .62, 180, 2600, 500), (a - .02) * K, 0, .50)
    put(hit(), (near - .06) * K, 0, .42)
    m = whoosh((home - leave + .25) * K, .45, 400, 1900, 160); put(m, leave * K, np.linspace(0, pan, len(m)), .36)
    put(hit(78, .3), (home - .05) * K, pan, .14)
for j, (a, near, leave, home) in enumerate(TM["rows"]):                                   # the other lines as a whole
    if j == 0: m = whoosh(1.05 * K, .6, 120, 2200, 300); put(m, (a - .08) * K, 0, .72); put(hit(44, 1.1), (near - .04) * K, 0, .62); put(whoosh(.95 * K, .45, 380, 1700, 130), (leave - .02) * K, 0, .38)
    else: put(whoosh(1.0 * K, .58, 130, 1500, 260), a * K, 0, .40)
for j, (t0, ln) in enumerate(TM["turns"]): put(whoosh(ln * K, .5, 160, 900, 160), t0 * K, 0, .30 if j % 2 == 0 else .26)
if spec["number"]:
    ND = sum(c != " " for c in spec["number"]["text"]); t0 = TM["number"]; m = whoosh(1.35 * K, .5, 300, 1700, 240); put(m, (t0 - .03) * K, np.linspace(.8, 0, len(m)), .30)      # the number flies from the side to its place under the title
    for k in range(ND): put(click(1500 + 130 * min(k, 14), 1.5), (t0 + .83 + .055 * 9 / max(ND - 1, 9) * k) * K, -.45 + .9 * k / max(ND - 1, 1), .085)     # its digits land
# blocks: many small metal clicks; slow and low while a letter is close
t, LASTROW = .15, (TM["rows"] or F_)[-1][3]
while t < E - 1.3:
    close = any(a + .3 < t < leave + .1 for a, _, leave, _, _ in IN_); slow = 2.3 if close else 1
    dens = 15 if close else 20 if t < LASTROW + .1 else 30
    put(click(rng.uniform(1500, 3900), slow), t * K, rng.uniform(-.7, .7), rng.uniform(.018, .055) * (1.5 if close else .8))
    t += rng.exponential(1 / dens / K)
# the word stands: glassy chord with a low floor
T = np.arange(int(2.6 * SR)) / SR
ch = sum(np.sin(2 * np.pi * f * T + p) * np.exp(-T * d) for f, p, d in ((293.7, 0, 1.3), (440, 1, 1.4), (587.3, 2, 1.7), (880, .5, 2.3), (1318.5, 1.5, 3))) * np.minimum(1, T * 14)
put(ch, (E - 1.5) * K, 0, .085); put(hit(40, 1.6), (E - 1.48) * K, 0, .5)
for i_, b_ in enumerate(spec["beats"]):                                                  # a quiet glint whenever the line of light passes again
    for q in range(5): put(click(2300 + 260 * q + 90 * (i_ % 3), 2.6), b_ + .25 + .16 * q, -.5 + .25 * q, .035)
    put(whoosh(1.2, .5, 500, 2100, 400), b_ + .05, 0, .06)
# soft room air under everything
air = np.cumsum(rng.normal(0, 1, (n, 2)), 0); air -= np.stack([np.convolve(air[:, c], np.ones(2400) / 2400, "same") for c in (0, 1)], 1); L += air / np.abs(air).max() * .018
# small room
wet = np.zeros_like(L)
for d, g in ((.031, .30), (.047, .24), (.071, .19), (.103, .14), (.149, .10), (.211, .07)):
    k = int(d * SR); wet[k:] += g * L[:-k, ::-1]
L += .55 * wet
L = np.tanh(L * 1.25); L *= 10 ** (-1.5 / 20) / np.abs(L).max()
f = int(.25 * SR); L[-f:] *= np.linspace(1, 0, f)[:, None]; L[:200] *= np.linspace(0, 1, 200)[:, None]
with wave.open(sys.argv[2], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((L * 32767).astype("<i2").tobytes())
print("sound ok", round(float(np.abs(L).max()), 3))
