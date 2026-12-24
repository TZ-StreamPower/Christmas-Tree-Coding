"""Film, step 5: the sound, all of it synthesised here. One tune in two states: the bright one, and the same tune gone off. The picture decides which is heard.
Usage: sound.py <out.wav>"""
import math, sys, wave, numpy as np; from scipy.signal import butter, sosfilt, fftconvolve
import shots; from comp import TRUTH, FLASH, LOAD
SR = 48000; ACT = ['calm', 'dusk', 'hand', 'gilt', 'crack', 'rot', 'wake', 'gilt2'] if '--short' not in sys.argv else ['dusk', 'hand', 'gilt', 'crack', 'rot', 'gilt2']; BACK = 'gilt2' if '--short' in sys.argv else 'wake'; N = {a: len(shots.path(a)) / 24 for a in ACT}; T0 = {}; t = 0
for a in ACT: T0[a] = t; t += N[a]
D = t; n = int((D + .0) * SR); tt = np.arange(n) / SR; rng = np.random.default_rng(5); hz = lambda m: 440 * 2 ** ((m - 69) / 12)
def filt(x, f, kind='low', o=2): return sosfilt(butter(o, np.array(f) / (SR / 2), kind, output='sos'), x, axis=-1)
def add(buf, x, at, g=1., pan=0.):
    i = int(at * SR); x = np.atleast_2d(x); x = np.repeat(x, 2, 0) if len(x) == 1 else x; j = min(x.shape[1], buf.shape[1] - i)
    if i < 0 or j <= 0: return
    buf[0, i:i + j] += x[0, :j] * g * math.cos((pan + 1) * math.pi / 4) * 1.414; buf[1, i:i + j] += x[1, :j] * g * math.sin((pan + 1) * math.pi / 4) * 1.414
env = lambda l, a, d: np.minimum(1, np.arange(int(l * SR)) / SR / a) * np.exp(-np.arange(int(l * SR)) / SR / d); ax = lambda l: np.arange(int(l * SR)) / SR; noise = lambda l: rng.normal(0, 1, int(l * SR))
def celesta(m, l=1.6): x = ax(l); f = hz(m); return (np.sin(2 * np.pi * f * x) + .45 * np.sin(2 * np.pi * f * 4.02 * x) * np.exp(-x * 9) + .2 * np.sin(2 * np.pi * f * 9.1 * x) * np.exp(-x * 24)) * env(l, .002, .5)
def bass(m, l=.5): x = ax(l); f = hz(m); return np.tanh(1.8 * (np.sin(2 * np.pi * f * x) + .4 * np.sin(4 * np.pi * f * x) * np.exp(-x * 8))) * env(l, .006, .28)
def brass(ms, l, a=.03):
    x = ax(l); o = np.zeros((2, len(x)))
    for i, m in enumerate(ms):
        for d, p in ((-.08, 0), (.07, 1), (.0, .5)): f = hz(m + d); v = sum(np.sin(2 * np.pi * f * k * x + .15 * np.sin(2 * np.pi * 5.2 * x) * k * .3) / k * np.minimum(1, x / (a * (1 + k * .35))) for k in range(1, 9)); o[0] += v * (1 - p * .6); o[1] += v * (.4 + p * .6)
    return np.tanh(o * .22) * np.minimum(1, (l - x) / .08).clip(0)
def pad(ms, l):
    x = ax(l); o = np.zeros((2, len(x)))
    for m in ms:
        for c in (0, 1):
            for d in (-.06, .05): o[c] += sum(np.sin(2 * np.pi * hz(m + d * (1 + c * .5)) * k * x + rng.random() * 6) / k ** 1.7 for k in (1, 2, 3, 4))
    return o * np.minimum(1, x / .5) * np.minimum(1, (l - x) / .5).clip(0)
kick = lambda: np.sin(2 * np.pi * np.cumsum(45 + 120 * np.exp(-ax(.4) * 32)) / SR) * env(.4, .001, .13); snare = lambda: (filt(noise(.28), [900, 7500], 'band') * .8 + np.sin(2 * np.pi * 185 * ax(.28)) * .5 * np.exp(-ax(.28) * 24)) * env(.28, .001, .075); hat = lambda l=.05: filt(noise(l + .05), 7000, 'high') * env(l + .05, .001, l)
B = 60 / 132; CH = [(45, (57, 60, 64, 67, 71)), (50, (54, 60, 64, 66, 69)), (43, (55, 59, 62, 66, 69)), (41, (53, 57, 60, 64, 71))]; music = np.zeros((2, n + SR * 4)); L = int(D / (B * 4)) + 2; seq = [0, 2, 4, 3, 1, 4, 2, 3, 0, 3, 4, 2, 1, 2, 4, 3]
for b in range(L):                                                                                    # four chords round, swung
    t0 = b * B * 4; r, c = CH[b % 4]; add(music, pad([m for m in c[:4]], B * 4 + .5), t0, .030)
    for i in range(16): t1 = t0 + (i + (.18 if i % 2 else 0)) * B / 4; add(music, celesta(c[seq[(i + b * 3) % 16]] + 12 + (12 if (i * 7 + b) % 5 == 0 else 0)), t1, .085 * (1.3 if i % 4 == 0 else .8), math.sin(i * 1.7 + b))
    for i, (q, o) in enumerate(((0, 0), (1.5, 12), (2, 7), (3, 10), (3.5, 11))): add(music, bass(r + o - (12 if r + o > 55 else 0)), t0 + q * B, .22)
    full = t0 > T0['gilt'] - 1.9
    for q in (0, 1.75, 2.5): add(music, kick(), t0 + q * B, .62 if full else .25)
    for q in (1, 3): add(music, snare(), t0 + q * B, .30 if full else .08)
    for q in range(8): add(music, hat(.09 if q == 5 else .03), t0 + (q + (.2 if q % 2 else 0)) * B / 2, .10 if full else .04, .3)
    if full and b % 2 == 0: add(music, brass([m for m in c[1:]], .20), t0 + 0 * B, .34, -.2); add(music, brass([m + 2 for m in c[1:]], .34), t0 + 2.5 * B, .30, .2)
ir = np.stack([filt(noise(2.2), [250, 5200], 'band') * np.exp(-ax(2.2) * 2.6) for _ in range(2)]); ir /= np.sqrt((ir ** 2).sum(1, keepdims=True)); wet = lambda x, g=.3, r=ir: x + g * np.stack([fftconvolve(x[c], r[c])[:x.shape[1]] for c in (0, 1)])
# the same music, spoiled: half speed, a warped record, too few bits
u = np.arange(n) / SR; pos = np.cumsum(.5 * (1 + .022 * np.sin(2 * np.pi * .7 * u) + .012 * np.sin(2 * np.pi * 3.1 * u))) ; off = np.stack([np.interp(pos, np.arange(music.shape[1]), music[c]) for c in (0, 1)]); off = np.round(off * 28) / 28; hold = np.repeat(off[:, ::7], 7, 1)[:, :n]; off = filt(hold, 2300); off = wet(np.tanh(off * 1.6), .5); drone = sum(np.sin(2 * np.pi * f * u + 2 * np.sin(2 * np.pi * .11 * u + i)) for i, f in enumerate((36.7, 38.9, 55, 58.3, 110.7))) * .05; drone = np.tanh(drone * 2) * (1 + .4 * np.sin(2 * np.pi * .23 * u)); off = off * .8 + drone * .5
sw = np.zeros(n); mark = lambda a, x, y, v=1.: sw.__setitem__(slice(int((T0[a] + x) * SR), int((T0[a] + y) * SR)), v)
for a, L_ in TRUTH.items(): mark(a, min(x[0] for x in L_), max(x[1] for x in L_), .85)
mark('rot', 0, N['rot']); [mark(a, x, min(y, N[a]), 1 if k == 'full' else .75) for a in FLASH for x, y, k in FLASH[a]]; mark('crack', 9.75, 10.6, .8); sw = filt(sw, 60, o=1); m = music[:, :n]
low = filt(m, 420); cz = np.concatenate([np.interp(np.arange(int(round(N[a] * SR))) / SR * 24, np.arange(len(shots.path(a))), shots.path(a)[:, 2]) for a in ACT])[:n]; cz = np.pad(cz, (0, n - len(cz)), 'edge'); air = np.clip((cz + 1.2) / 2.4, 0, 1); air[int(T0['hand'] * SR):] = 1; air[int(T0['dusk'] * SR)] = air[int(T0['dusk'] * SR)]; m = low * (1 - air) * 1.5 + m * air; calm = np.interp(u, [0, T0['dusk'] + 5, T0['hand'], T0['hand'] + 2.6, T0['hand'] + 3.64, T0['hand'] + 3.68, T0['crack'] + 6.35, T0['crack'] + 6.45, T0['crack'] + 9.7, T0['crack'] + 9.8, T0[BACK] + .2, T0['gilt2'] + 1.1, T0['gilt2'] + 1.2, D], [0, 0, .25, .06, .02, 1, 1, .10, .10, 1, .06, .10, .40, .5]); far_ = filt(music[:, :n], [320, 1500], 'band') * .45; m = m * calm + far_ * (1 - calm) * (.4 + .6 * air) * np.interp(u, [T0['crack'] + 6.3, T0['crack'] + 6.45, T0['crack'] + 9.7, T0['crack'] + 9.8], [1, .12, .12, 1]); mix = wet(m, .22) * (1 - sw) * .95 + off * sw * 1.05
# --- the street
fx = np.zeros((2, n + SR * 3)); pn = np.cumsum(rng.normal(0, 1, (2, n)), 1); city = filt(filt(rng.normal(0, 1, (2, n)), [70, 900], 'band', 1), 700) * (1 + .35 * np.sin(2 * np.pi * .17 * u)) * .10; fx[:, :n] += city * (.35 + .65 * air) * (1 - .8 * sw); tun = filt(rng.normal(0, 1, (2, n)), [38, 130], 'band'); fx[:, :n] += tun * .5 * (1 - air)
def voice(f0, l, va=(700, 1200, 2600)): x = ax(l); g = np.sign(np.sin(2 * np.pi * np.cumsum(f0 * (1 + .12 * np.sin(2 * np.pi * rng.uniform(1.5, 4) * x + rng.random() * 6))) / SR)) * .5 + .1 * noise(l); return sum(filt(g, [v * .9, v * 1.1], 'band') for v in va) * np.abs(np.sin(2 * np.pi * rng.uniform(1.4, 2.6) * x)) * env(l, .1, l)
for i in range(70): at = rng.uniform(1, D - 1.5); l = rng.uniform(.4, 1.1); rot = sw[min(n - 1, int(at * SR))] > .5; add(fx, voice(rng.uniform(95, 240) * (.45 if rot else 1), l, (rng.uniform(450, 800), rng.uniform(1000, 1800), 2500)), at, .05 if not rot else .10, rng.uniform(-1, 1))
def step(kind):
    if kind == 'tile': return np.r_[filt(noise(.03), [1200, 6000], 'band') * env(.03, .001, .008), np.zeros(10)] * 1.2
    if kind == 'wet': return filt(noise(.16), [300, 3200], 'band') * env(.16, .012, .05) + np.interp(ax(.16), ax(.16), np.sin(2 * np.pi * np.cumsum(210 - 700 * ax(.16)) / SR)) * env(.16, .02, .04) * .5
    return filt(noise(.09), [500, 4200], 'band') * env(.09, .001, .018) + np.sin(2 * np.pi * 95 * ax(.09)) * env(.09, .001, .02) * .6
echo = np.zeros((2, n + SR * 3))
for a in ACT:
    P = shots.path(a); k = np.floor(P[:, 7] / .78)
    for f in np.where(np.diff(k) > 0)[0]: q = 'wet' if a == 'rot' else 'tile' if P[f, 2] < .7 else 'stone'; add(echo if q == 'tile' else fx, step(q), T0[a] + f / 24, .40 if q != 'wet' else .55, .25 if int(k[f]) % 2 else -.25)
fx += wet(echo, .9)
def bus(l=3.2): x = ax(l); f = 62 + 24 * np.clip(x / l, 0, 1); w = np.tanh(2 * sum(np.sin(2 * np.pi * np.cumsum(f * k) / SR + k) / k for k in (1, 2, 3, 5, 6))) + filt(noise(l), [200, 2600], 'band') * .7; return filt(w, 1500) * np.exp(-((x - l * .45) / (l * .22)) ** 2)
b = bus(); x = np.linspace(-1, 1, len(b)); add(fx, np.stack([b * np.cos((x + 1) * math.pi / 4), b * np.sin((x + 1) * math.pi / 4)]), T0['dusk'] + 6.9, .42); add(fx, bus(2.6), T0['crack'] + .8, .22, .6)
sub = lambda l, f0, f1: np.sin(2 * np.pi * np.cumsum(np.geomspace(f0, f1, int(l * SR))) / SR) * env(l, .004, l * .4); add(fx, sub(1.2, 90, 28), T0['gilt'] + .45, .4)
wh = lambda l, up=1: filt(noise(l), [400, 5200], 'band') * (np.linspace(0, 1, int(l * SR)) ** 2 if up else np.linspace(1, 0, int(l * SR)) ** 2); add(fx, wh(.55), T0['gilt'] + 4.45, .45); add(fx, wh(.5, 0), T0['crack'], .45); glitch = lambda: np.sign(np.sin(2 * np.pi * np.repeat(rng.uniform(80, 2400, 12), SR // 160) * ax(12 * (SR // 160) / SR)[:12 * (SR // 160)])) * .5
for a, L_ in TRUTH.items():
    for q in L_: add(fx, glitch(), T0[a] + q[0], .30, rng.uniform(-.7, .7)); add(fx, sub(.5, 140, 40), T0[a] + q[0], .4)
    add(fx, glitch()[::-1], T0[a] + L_[0][1] - .05, .25)
for a in FLASH:
    for q in FLASH[a]: add(fx, glitch(), T0[a] + q[0], .30, rng.uniform(-.6, .6)); add(fx, sub(.5, 120, 36), T0[a] + q[0], .5)
# the turn: a ringing that swallows the street, the blood in the ears, sleeves, then the gilded city all at once
h0 = T0['hand']; x = ax(3.66 + 2.5); add(fx, (np.sin(2 * np.pi * 4310 * x) + .5 * np.sin(2 * np.pi * 4334 * x)) * np.clip(x / 5.8, 0, 1) ** 2, h0 - 2.5, .075); [add(fx, sub(.36, 78, 40), h0 + a, .28 + .10 * i) for i, a in enumerate((.1, .32, 1.0, 1.22, 1.85, 2.07, 2.62, 2.84, 3.3, 3.5))]; [add(fx, filt(noise(l), [900, 5200], 'band') * np.sin(np.pi * ax(l) / l) ** 2, h0 + a, g, p) for a, l, g, p in ((.3, .6, .10, .4), (1.3, .5, .08, .4), (2.1, .5, .12, 0), (2.6, .35, .14, -.3), (2.85, .35, .14, .3), (3.1, .3, .12, 0), (3.3, .5, .10, 0))]; add(fx, filt(noise(1.1), [200, 900], 'band') * np.sin(np.pi * ax(1.1) / 1.1) ** 2, h0 + 1.55, .20); add(fx, wh(1.0), h0 + 2.66, .6); add(fx, brass((45, 57, 61, 64, 68, 71, 76), 1.6), h0 + 3.68, .8); add(fx, sub(1.6, 110, 26), h0 + 3.68, .9); add(fx, filt(noise(2.2), 5200, 'high') * np.exp(-ax(2.2) * 2.2), h0 + 3.68, .22); [add(fx, celesta(m, 1.4), h0 + 3.7 + i * .045, .12, math.sin(i)) for i, m in enumerate((69, 73, 76, 80, 81, 85, 88, 92, 93, 97))]
x = ax(1.05); hn = np.tanh(1.5 * sum(np.sign(np.sin(2 * np.pi * f * (1 - .05 * np.clip(x - .55, 0, 1)) * x)) * .4 + np.sin(2 * np.pi * f * x) for f in (311, 392, 466))) * np.minimum(1, x / .02) * np.minimum(1, (1.05 - x) / .1); add(fx, filt(hn, [250, 3800], 'band') * np.interp(x, [0, .55, 1.05], [.35, 1, .3]), T0['gilt'] + 1.10, .34); add(fx, filt(noise(1.3), [90, 2600], 'band') * np.exp(-((ax(1.3) - .45) / .22) ** 2), T0['gilt'] + 1.28, .8); add(fx, sub(1.0, 130, 30), T0['gilt'] + 1.68, .8)      # the bus
if BACK == 'wake':
    w0 = T0['wake']; [add(fx, sub(.36, 74, 38), w0 + a, .42 * k) for a, k in ((.15, 1), (.40, .7), (1.15, .8), (1.42, .55), (2.25, .5), (2.54, .35), (3.35, .25))]; add(fx, filt(noise(1.3), [220, 950], 'band') * np.sin(np.pi * ax(1.3) / 1.3) ** 2, w0 + .3, .22); add(fx, filt(noise(1.6), [180, 700], 'band') * np.sin(np.pi * ax(1.6) / 1.6) ** 2, w0 + 1.9, .18); add(fx, filt(noise(.6), [900, 5200], 'band') * np.sin(np.pi * ax(.6) / .6) ** 2, w0 + 2.6, .10); x = ax(3.4); add(fx, np.sin(2 * np.pi * 4310 * x) * np.exp(-x * 1.4), w0 + .1, .07)
    c0 = T0['calm']; b = bus(3.4); x = np.linspace(1, -1, len(b)); add(fx, np.stack([b * np.cos((x + 1) * math.pi / 4), b * np.sin((x + 1) * math.pi / 4)]), c0 + 1.2, .26)      # and in the last second of the calm the whole street holds its breath
    i0, i1 = int((c0 + 4.2) * SR), int((c0 + 5.5) * SR); fx[:, i0:i1] *= np.interp(np.arange(i1 - i0) / SR, [0, .5, 1.28, 1.3], [1, .16, .10, 1]); mix[:, i0:i1] *= np.interp(np.arange(i1 - i0) / SR, [0, .6, 1.3], [1, .15, .15])
# too much of everything: whispers, a ringing in the ears, a choir that is not one
ld = np.interp(u, np.concatenate([T0[a] + np.minimum(LOAD[a][0], N[a] - .002) for a in ACT]), np.concatenate([LOAD[a][1] for a in ACT]))
for i in range(150):
    at = rng.uniform(8, D - 1); g = ld[int(at * SR)]
    if rng.random() > g * 1.2: continue
    l = rng.uniform(.5, 1.3); x = ax(l); w_ = sum(filt(noise(l), [f, f * 1.25], 'band') for f in (rng.uniform(900, 1700), rng.uniform(2200, 3600), 5200)) * np.clip(np.sin(2 * np.pi * rng.uniform(3, 5.5) * x + rng.random() * 6) + .25, 0, 1) * np.sin(np.pi * x / l); add(fx, w_, at, .30 * (.4 + g), rng.choice((-.95, .95)) * rng.uniform(.6, 1))
fx[:, :n] += (np.sin(2 * np.pi * 6230 * u) + .6 * np.sin(2 * np.pi * 6241 * u)) * .020 * ld ** 2.2
ch = np.stack([sum(np.sin(2 * np.pi * hz(m) * (1 + .006 * np.sin(2 * np.pi * (.9 + .13 * j) * u + j + c)) * u + j) / (1 + j * .15) for j, m in enumerate((38, 45, 50, 51, 57, 58, 63))) for c in (0, 1)]); fx[:, :n] += filt(np.tanh(ch * .6), [140, 1500], 'band') * .20 * np.maximum(sw, .7 * ld ** 2)
for i, a in enumerate((6.6, 7.5, 8.35, 9.1)): x = ax(.22); add(echo * 0 + fx if 0 else fx, wet(np.repeat((np.sin(2 * np.pi * np.cumsum(620 + 1500 * x + i * 90) / SR) * env(.22, .002, .045))[None], 2, 0), 0) , T0['crack'] + a, .5 + .08 * i, .3)
add(fx, wh(.75), T0['crack'] + 9.75, .5); x = ax(1.8); add(fx, filt(noise(1.8), [180, 5200], 'band') * np.exp(-x * 4) + .8 * np.sin(2 * np.pi * np.cumsum(70 - 20 * x) / SR) * np.exp(-x * 3), T0['rot'] - .18, .75)
for i in range(26): l = rng.uniform(.05, .14); x = ax(l); add(fx, np.sin(2 * np.pi * np.cumsum(rng.uniform(180, 520) + 2600 * x) / SR) * np.sin(np.pi * x / l), T0['rot'] + rng.uniform(.05, 1.7), .12, rng.uniform(-1, 1))
for a, g in ((4.62, .8), (9.07, 1.1)): add(fx, sub(1.6, 120, 30), T0['rot'] + a, g); add(fx, wh(.7), T0['rot'] + a - .7, .45 * g); add(fx, filt(noise(1.6), [120, 3800], 'band') * np.exp(-ax(1.6) * 3.5), T0['rot'] + a, .5 * g); add(fx, brass((38, 45, 50, 51, 57, 58), 2.2, .01) * np.exp(-ax(2.2) * 1.4), T0['rot'] + a, .55 * g)       # the colours leave: two blows
P = shots.path('rot')
for i in range(int(N['rot'] * 66 / 60) + 1):                                                          # the heart: nearer, louder
    a = i * 60 / 66; g = float(np.interp(a, [0, 1.5, 6, 10.5, 12.5, 14], [.25, .4, .7, 1.05, .9, .5]))
    for d, k in ((.0727, 1), (.273, .7)):
        x = ax(.34); th = np.sin(2 * np.pi * np.cumsum(38 + 62 * np.exp(-x * 26)) / SR) * env(.34, .005, .10) + filt(noise(.34), [60, 300], 'band') * env(.34, .004, .05) * .5; add(fx, np.tanh(th * 1.5), T0['rot'] + a + d - .02, g * k)
x = ax(N['rot']); [add(fx, np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(f * (1 + .05 * np.sin(2 * np.pi * r * x + i) + .03 * np.sin(2 * np.pi * 9 * x))) / SR)) * np.clip(np.sin(2 * np.pi * r * .6 * x + i * 2), 0, 1) ** 2, T0['rot'], .035, math.sin(i * 2.4)) for i, (f, r) in enumerate(((196, .31), (228, .23), (247, .41), (172, .19)))]                            # flies
for i in range(16): l = rng.uniform(.8, 2.2); x = ax(l); add(fx, filt(np.sign(np.sin(2 * np.pi * np.cumsum(rng.uniform(38, 70) * (1 + .2 * np.sin(2 * np.pi * 3 * x))) / SR)) * noise(l) * .5, [120, 700], 'band') * np.sin(np.pi * x / l), T0['rot'] + rng.uniform(1, 11.5), .20, rng.uniform(-1, 1))       # it groans
def bell(f=164.8, l=5): x = ax(l); return sum(g * np.sin(2 * np.pi * f * k * x) * np.exp(-x * d) for k, g, d in ((.5, .6, .5), (1, 1, .8), (1.19, .7, 1.1), (1.5, .5, 1.4), (2, .8, 1.6), (2.52, .4, 2.4), (3.01, .3, 3.5), (4.1, .2, 6)))
add(fx, bell(), T0['gilt2'] + 1.2, .20); add(fx, bell(164.8 / 2), T0['gilt2'] + 4.75, .30); add(fx, brass((57, 60, 64, 67, 71, 76), .7), T0['gilt2'] + 1.2, .5); add(fx, wh(.35), T0['gilt2'] + .45, .3)
y = mix[:, :n] * .72 + wet(fx[:, :n], .10); duck = 1 - np.interp(tt, [T0['rot'] - .5, T0['rot'] - .2, T0['rot'], T0['rot'] + .6], [0, .0, .6, 0]); y = y * duck
end = T0['gilt2'] + 5.88; y *= np.interp(tt, [0, .3, end - .04, end], [0, 1, 1, 0]); 
# mastering: no rumble no loudspeaker can play, its overtones instead so small ones still thump, some air on top, the quiet scenes lifted a little
y = filt(y, 34, 'high'); lo = filt(y, 95); hi = filt(y, 2600, 'high', 1); th = lo / (np.percentile(np.abs(lo), 99) + 1e-9); y = y - .38 * lo + filt(np.tanh(th * 2.2) * np.percentile(np.abs(lo), 99), [95, 420], 'band') * .55 + .9 * hi
e = np.sqrt(filt((y ** 2).mean(0), 1.2, o=1).clip(1e-9)); y *= (np.maximum(e, .02 * e.max()) / e.max()) ** -.38
y *= np.interp(tt, [0, .3, end - .04, end], [0, 1, 1, 0]); y = np.tanh(y / np.percentile(np.abs(y), 99.5) * .72) * .92
w = wave.open(sys.argv[1], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y.T * 32767).astype('<i2').tobytes()); print(f'{D:.2f}s', {k: round(v, 2) for k, v in T0.items()}, 'rms', [round(float(np.sqrt((y[:, int(i * SR):int((i + 3) * SR)] ** 2).mean())), 3) for i in range(0, int(D) - 2, 3)])
