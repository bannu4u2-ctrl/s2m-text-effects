"""Own music for the cloth: a warm soft pad, glass bells and the fine rustle of sequins that follows the wind. Made here from nothing, so it is free to use; the end runs into the start.
python sound.py SECONDS OUT.wav [seed]"""
import sys, wave, numpy as np
SEC = float(sys.argv[1]); SR = 48000; n = int(SEC * SR); rng = np.random.default_rng(int(sys.argv[3]) if len(sys.argv) > 3 else 7); t = np.arange(n) / SR; L = np.zeros((n, 2)); TAU = 2 * np.pi
hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def add(x, at, g, pan):                                                # everything runs round the end, so the loop has no seam
    i = (int(at * SR) + np.arange(len(x))) % n; np.add.at(L[:, 0], i, x * g * np.cos((pan + 1) * np.pi / 4)); np.add.at(L[:, 1], i, x * g * np.sin((pan + 1) * np.pi / 4))
CH = [[45, 57, 61, 64, 68, 71], [42, 54, 57, 61, 64, 69], [38, 50, 57, 62, 66, 73], [40, 52, 59, 64, 66, 71]]; bar = SEC / 4          # A maj9, F# m7, D maj9, E sus
for b, c in enumerate(CH):
    d = bar * 1.35; q = np.arange(int(d * SR)) / SR; env = np.minimum(1, q / (bar * .30)) * np.clip((d - q) / (bar * .38), 0, 1); env = env * env * (3 - 2 * env)
    for k, m in enumerate(c):
        for det, pan in ((-.0035, -.6), (.0031, .6), (0, 0)): f = hz(m) * (1 + det); x = np.sin(TAU * f * q + rng.uniform(0, 6)) + .28 * np.sin(TAU * 2 * f * q + rng.uniform(0, 6)) * (.6 + .4 * np.sin(TAU * .4 * q)) + .10 * np.sin(TAU * 3 * f * q); add(x * env, b * bar, .030 if k else .060, pan)
def bell(m, dur=2.2): q = np.arange(int(dur * SR)) / SR; f = hz(m); return (np.sin(TAU * f * q) * np.exp(-2.6 * q) + .45 * np.sin(TAU * 2.76 * f * q) * np.exp(-5 * q) + .22 * np.sin(TAU * 5.4 * f * q) * np.exp(-9 * q)) * np.minimum(1, q * 400)
step = bar / 8; mel = [0, 2, 4, 3, 5, 4, 2, 3]
for b, c in enumerate(CH):
    for s in range(8):
        if s in (1, 6) and rng.random() < .5: continue
        m = c[1:][mel[(s + b) % 8] % 5] + 24; p = rng.uniform(-.7, .7); x = bell(m); g = .055 * (1.25 if s % 4 == 0 else .8)
        for e in range(4): add(x, b * bar + s * step + e * step * .75, g * .42 ** e, p * (-1) ** e)
    q = np.arange(int(1.1 * SR)) / SR; add(np.sin(TAU * (hz(c[0] - 12) * q)) * np.exp(-2.2 * q) * np.minimum(1, q * 60), b * bar, .16, 0); add(np.sin(TAU * hz(c[0] - 12) * q) * np.exp(-3 * q) * np.minimum(1, q * 60), b * bar + bar / 2, .09, 0)
# thousands of tiny leaves: bright noise, louder where the wave passes
F = np.fft.rfftfreq(n, 1 / SR); shape = np.exp(-((np.log2(np.maximum(F, 1)) - np.log2(8200)) / .55) ** 2)
for ch in (0, 1): z = np.fft.irfft(np.fft.rfft(rng.normal(size=n)) * shape, n); z /= z.std(); w = .5 + .5 * np.sin(TAU * round(.70 * SEC) / SEC * t + ch * 1.2); L[:, ch] += z * (.0035 + .016 * w ** 3) * (.7 + .3 * np.sin(TAU * round(.21 * SEC) / SEC * t))
for _ in range(int(SEC * 9)): q = np.arange(int(.05 * SR)) / SR; f = rng.uniform(5200, 11000); add(np.sin(TAU * f * q) * np.exp(-90 * q), rng.uniform(0, SEC), rng.uniform(.004, .014), rng.uniform(-.9, .9))
L = np.tanh(L * 1.9) * .80
with wave.open(sys.argv[2], "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(L, -1, 1) * 32767).astype("<i2").tobytes())
print("sound", SEC, "s, peak %.2f" % np.abs(L).max())
