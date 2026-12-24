"""Own sound: a soft pop for every letter (a rising scale), a warm wind when the fur bends, a soft pad; tune "christmas" adds small sleigh bells. python sound.py spec.json OUT.wav"""
import json, sys, wave, numpy as np
T = json.load(open(sys.argv[1], encoding="utf8")); SEC = T["seconds"]; SR = 48000; n = int(SEC * SR); L = np.zeros((n, 2)); rng = np.random.default_rng(3); TAU = 2 * np.pi; hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def add(x, at, g, pan=0):
    i = int(at * SR); m = min(len(x), n - i)
    if m > 0: L[i:i + m, 0] += x[:m] * g * np.cos((pan + 1) * np.pi / 4); L[i:i + m, 1] += x[:m] * g * np.sin((pan + 1) * np.pi / 4)
def noise(d, lo, hi): m = int(d * SR); F = np.fft.rfftfreq(m, 1 / SR); s = np.exp(-((np.log2(np.maximum(F, 1)) - np.log2((lo * hi) ** .5)) / (np.log2(hi / lo) / 2)) ** 2); x = np.fft.irfft(np.fft.rfft(rng.normal(size=m)) * s, m); return x / x.std()
def pop(m, big): q = np.arange(int(.34 * SR)) / SR; f = hz(m) * (1 + .9 * np.exp(-q * 55)); x = np.sin(TAU * np.cumsum(f) / SR) * np.exp(-q * 15) * np.minimum(1, q * 700); p = noise(.10, 900, 5000); x[:len(p)] += .10 * p * np.exp(-np.arange(len(p)) / SR * 55); return x * (1 if big else .55)
def bell(m): q = np.arange(int(1.6 * SR)) / SR; f = hz(m); return (np.sin(TAU * f * q) * np.exp(-3.4 * q) + .4 * np.sin(TAU * 2.76 * f * q) * np.exp(-6 * q)) * np.minimum(1, q * 500)
SC = [0, 2, 4, 7, 9]; k = 0
for r in T["rows"]:
    g = [q for q in r["glyphs"] if q]
    for i, q in enumerate(g): pan = -.6 + 1.2 * i / max(len(g) - 1, 1); add(pop((72 if r["small"] else 55 + 12 * (k // 5 % 3)) + SC[k % 5], not r["small"]), q["go"], .26 if r["small"] else .36, pan); k += 1
for g0 in T["gusts"]:
    w = noise(3.6, 260, 1500); q = np.arange(len(w)) / SR; e = np.clip(q / .9, 0, 1) ** 2 * np.clip((3.6 - q) / 1.9, 0, 1) ** 2; pan = -.7 + 1.4 * q / 3.6; i = int((g0 - .2) * SR); m = min(len(w), n - i); L[i:i + m, 0] += (w * e * .050 * np.cos((pan + 1) * np.pi / 4))[:m]; L[i:i + m, 1] += (w * e * .050 * np.sin((pan + 1) * np.pi / 4))[:m]
BELLS = T["tune"] == "christmas"
for a, m in ((3.0, 76), (3.25, 76), (3.5, 76), (4.0, 76), (4.25, 76), (4.5, 76), (5.0, 76), (5.25, 79), (5.5, 72), (5.88, 74), (6.0, 76)) if BELLS else (): add(bell(m), a, .13, rng.uniform(-.3, .3))      # the old tune of Jingle Bells (1857, free for all)
for b in np.arange(3.0, 7.0, .25) if BELLS else (): x = noise(.09, 6500, 12000); add(x * np.exp(-np.arange(len(x)) / SR * 45), b, .020 if b % .5 else .034, .25)
q = np.arange(n) / SR
for c, a, b in (((48, 60, 64, 67), 0, 3), ((48, 60, 64, 67), 3, 5), ((53, 60, 65, 69), 5, 5.9), ((48, 60, 64, 67), 5.9, SEC)):
    e = np.clip((q - a) / .5 + .5, 0, 1) * np.clip((b - q) / .5 + .5, 0, 1); [add(np.sin(TAU * hz(v) * q + v) * e + .25 * np.sin(TAU * 2.004 * hz(v) * q) * e, 0, .022, p) for v in c for p in (-.5, .5)]
L *= np.minimum(1, (SEC - q) / .9)[:, None]; L = np.tanh(L * 1.5); L *= .60 / np.abs(L).max()
with wave.open(sys.argv[2], "wb") as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes((L * 32767).astype("<i2").tobytes())
print("sound", SEC, "s")
