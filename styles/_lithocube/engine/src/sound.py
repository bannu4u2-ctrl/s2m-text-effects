# original synthesized intro sound, timed to the 10 s picture: change 2.3-4.5 s, turn 4.5-9.5 s
import numpy as np, wave
import clock
SR = 48000; D = clock.SECONDS; END = clock.END
t = np.arange(int(SR * D)) / SR
rng = np.random.default_rng(3)
L = np.zeros_like(t); R = np.zeros_like(t)

def add(sig, start, pan=0.0):
    i = int(start / clock.SPEED * SR); n = min(len(sig), len(t) - i)
    if n <= 0:
        return
    L[i:i+n] += sig[:n] * np.sqrt((1 - pan) / 2); R[i:i+n] += sig[:n] * np.sqrt((1 + pan) / 2)

def env(n, a, r):
    x = np.arange(n) / SR
    return np.clip(x / a, 0, 1) * np.clip((n / SR - x) / r, 0, 1)

def band_noise(n, lo, hi):
    f = np.fft.rfft(rng.standard_normal(n)); fr = np.fft.rfftfreq(n, 1 / SR)
    f[(fr < lo) | (fr > hi)] = 0
    y = np.fft.irfft(f, n); return y / (np.abs(y).max() + 1e-9)

# warm pad (D major add9)
for k, fq in enumerate((73.42, 146.83, 220.0, 293.66, 369.99, 329.63)):
    for det, pan in ((-0.25, -0.6), (0.25, 0.6)):
        add(0.045 / (1 + k * 0.35) * np.sin(2*np.pi*(fq+det)*t + k) * env(len(t), 1.8, 2.0), 0, pan)
# opening soft hit
x = np.arange(int(SR*1.6)) / SR
boom = np.sin(2*np.pi*(46*x + 30*(1-np.exp(-x*9))/9)) * np.exp(-x*2.8) * np.clip(x/0.006, 0, 1)
add(0.45 * boom, 0.05)
# riser into the change
n = int(SR*1.5); r = np.linspace(0, 1, n)
add(0.16 * (band_noise(n, 900, 7000) * r**3 + 0.35*np.sin(2*np.pi*np.cumsum(220 + 660*r**2)/SR) * r**2) * env(n, 0.05, 0.08), 0.85)
# glassy chimes as the letters turn into cubes, moving left to right
notes = (1174.7, 1318.5, 1480.0, 1760.0, 1975.5, 2349.3, 2637.0, 2960.0)
for j, st in enumerate(np.linspace(2.35, 4.25, 16)):
    fq = notes[(j * 3) % len(notes)]; x = np.arange(int(SR*1.4)) / SR
    bell = (np.sin(2*np.pi*fq*x) + 0.35*np.sin(2*np.pi*fq*2.76*x)*np.exp(-x*6)) * np.exp(-x*4.5) * np.clip(x/0.004, 0, 1)
    add(0.075 * bell, st + rng.uniform(-0.03, 0.03), -0.8 + 1.6*j/15)
import sys; sys.dont_write_bytecode = True
import sound_moves as moves
import fx
# a soft steady pulse under the middle section
x = np.arange(int(SR*0.5)) / SR
thump = np.sin(2*np.pi*(52*x + 20*(1-np.exp(-x*20))/20)) * np.exp(-x*9) * np.clip(x/0.004, 0, 1)
for st in np.arange(4.8, END - 1.2, 60/96):
    add(0.17 * thump, st)
# every word move gets its own sound, panned to its own side
for lap, word, pan in [(lap, w_, p_) for lap in range(clock.LAPS + 1) for w_, p_ in ((0, -0.45), (1, 0.45), (2, 0.0)) if w_ in clock.MOVE]:
    for kind, t0, sign in moves.MOVES[word]:
        if lap:
            t0 = clock.REST + (lap - 1) * clock.LAP / clock.LAP_SPEED + (t0 - clock.BACK) / clock.LAP_SPEED
        dur = moves.LENGTH[kind][word]
        length = 0.55 if kind == "whip" else dur * 0.8
        n = int(SR*length); r = np.linspace(0, 1, n)
        lo, hi = ((600, 6000) if kind == "whip" else (220, 1800) if kind in ("spin", "flip") else (300, 3000))
        add(0.09 * band_noise(n, lo, hi) * np.sin(np.pi*r)**3, t0, pan * sign)
        land = t0 + dur * {"whip": 0.5, "flip": 0.78, "spin": 0.8, "pop": 0.35, "tilt": 0.95}[kind]
        y = np.arange(int(SR*0.5)) / SR
        fq = (440.0, 587.33, 880.0)[word]
        add(0.06 * np.sin(2*np.pi*fq*y) * np.exp(-y*9) * np.clip(y/0.003, 0, 1), land, pan)
        add(0.14 * thump, land, pan)
# lightning: a short crackle and a low roll for every strike
rs = np.random.default_rng(3)
for bo in [dict(b_, t=b_["t"] + k_ * clock.STRIKE_LAP) for k_ in range(clock.STRIKE_LAPS + 1) for b_ in fx.thin_bolts_10()] if 1 in clock.KIND else []:
    n = int(SR*0.45); y = np.arange(n) / SR
    clicks = (rs.random(n) < 0.012) * rs.uniform(-1, 1, n)
    crack = (0.20 * clicks + 0.05 * band_noise(n, 1500, 7000)) * np.exp(-y*9) * np.clip(y/0.002, 0, 1)
    add(crack, bo["t"], (bo["u"] - 0.5) * 1.2)
    add(0.05 * band_noise(n, 50, 260) * np.exp(-y*5) * np.clip(y/0.02, 0, 1), bo["t"] + 0.08, (bo["u"] - 0.5) * 0.6)
# water: a soft drop for every stone
for d in fx.drops(t1=END - 1.2) if 2 in clock.KIND else []:
    y = np.arange(int(SR*0.3)) / SR
    plink = np.sin(2*np.pi*(520*y + 1500*y**2)) * np.exp(-y*16) * np.clip(y/0.004, 0, 1)
    add(0.09 * plink, d["t"], (d["u"] - 0.5) * 1.2)
    add(0.03 * plink, d["t"] + 0.16, (0.5 - d["u"]) * 1.2)
# closing hit and shimmer
add(0.5 * boom, END - 1.0)
for fq, pan in ((587.33, -0.4), (880.0, 0.4), (1174.7, 0.0)):
    y = np.arange(int(SR*1.2)) / SR
    add(0.08 * np.sin(2*np.pi*fq*y) * np.exp(-y*2.6) * env(len(y), 0.005, 0.3), END - 1.0, pan)
# simple room echo, fade, normalise
for d, g in ((0.11, 0.22), (0.23, 0.14), (0.37, 0.08)):
    k = int(d*SR)
    L2, R2 = L.copy(), R.copy(); L2[k:] += g*R[:-k]; R2[k:] += g*L[:-k]; L, R = L2, R2
fade = env(len(t), 0.02, 0.25)
s = np.stack([L*fade, R*fade], 1); s *= 0.84 / np.abs(s).max()
with wave.open("audio.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((s*32767).astype("<i2").tobytes())
print("sound ok", round(float(np.abs(s).max()), 2))
