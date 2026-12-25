"""deaf.py <in.wav> <out.wav>: while the eyes are shut the world goes deaf: the street under water, a held high note, coins on coins, one breath; then all of it back at once."""
import sys, numpy as np; from scipy.io import wavfile; from scipy.signal import butter, sosfiltfilt, sosfilt
sr, x = wavfile.read(sys.argv[1]); x = x.astype('f8') / 32768; n = len(x); x = x if x.ndim == 2 else np.stack([x, x], 1); t = np.arange(n) / sr; r = np.random.default_rng(5); lp = lambda y, f: sosfiltfilt(butter(3, f, 'low', fs=sr, output='sos'), y, axis=0); under = lp(x, 210) * .55
SPANS = [(16.08, 16.62, .27, .27, .55), (16.70, 17.10, .20, .20, .75), (17.10, 18.96, .55, .16, 1), (49.00, 51.00, .60, .75, 1)]; w = np.zeros(n); add = np.zeros((n, 2))
# from, to, in, out, how deaf: nothing is cut, it closes over you
sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
for a, b, f, g, d in SPANS: w = np.maximum(w, sm((t - a) / f) * sm((b - t) / g) * d)
ring = np.sin(2 * np.pi * 3140 * t) * .022 + np.sin(2 * np.pi * 3147 * t) * .018; add += (ring * w)[:, None]
def coin(a, g, p):                                                                                  # a sovereign: five partials that do not agree
    i = int(a * sr); m = int(.55 * sr); m = min(m, n - i); k = np.arange(m) / sr; f0 = r.uniform(3600, 6200); y = sum(np.sin(2 * np.pi * f0 * q * k + r.uniform(0, 6)) * np.exp(-k * d) / (j + 1.3) for j, (q, d) in enumerate(((1, 11), (1.51, 15), (2.23, 22), (2.71, 30), (3.4, 42))) if f0 * q < sr * .46); add[i:i + m] += (y * g * np.minimum(1, k * 900))[:, None] * [1 - p, p]
for a, b, f, g, d in SPANS:
    c = a + .05
    while c < b - .02: coin(c, r.uniform(.03, .11) * 1.3 * w[int(c * sr)], r.uniform(.15, .85)); c += r.exponential(.045 if int((c - a) * 4.6) % 2 == 0 else .16)
i, m = int(17.98 * sr), int(.80 * sr); k = np.arange(m) / sr; br = sosfilt(butter(2, [500, 2600], 'band', fs=sr, output='sos'), r.normal(0, 1, m)) * np.sin(np.pi * np.clip(k / .8, 0, 1)) ** 2 * .10 * (1 + .7 * np.sin(2 * np.pi * 23 * k)); add[i:i + m] += np.stack([br, np.roll(br, 240)], 1)      # breathed in, close to the left ear
i, m = int(18.80 * sr), int(.7 * sr); k = np.arange(m) / sr; hit = (np.sin(2 * np.pi * (46 * k + 30 * (1 - np.exp(-k * 18)) / 18)) * np.exp(-k * 7) * .5 + sosfilt(butter(2, 1800, 'high', fs=sr, output='sos'), r.normal(0, 1, m)) * np.exp(-k * 16) * .12); add[i:i + m] += hit[:, None]
y = x * (1 - w)[:, None] + under * w[:, None] + add; print('peak', np.abs(y).max().round(3), 'rms in / before', np.sqrt((y[int(17.5 * sr):int(18.7 * sr)] ** 2).mean()).round(4), np.sqrt((y[int(15.5 * sr):int(16.2 * sr)] ** 2).mean()).round(4)); a = np.abs(y); y = np.where(a > .85, np.sign(y) * (.85 + .13 * np.tanh((a - .85) / .13)), y); wavfile.write(sys.argv[2], sr, (y * 32767).astype('i2'))
