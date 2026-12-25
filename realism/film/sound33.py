"""sound33.py <out.wav>: the sound of the thirty-three shots, all of it synthesised. The street and its tune are plain at first; every shot takes one thing away or puts one too many. The coin is heard first and last.
The instruments come from sound.py."""
import os, sys, math, wave, numpy as np; from scipy.signal import butter, sosfilt, fftconvolve; import edit, shots, front, back; from edit import at
H = os.path.dirname(os.path.abspath(__file__)); SR = 48000; D = edit.LENGTH; n = int(D * SR); tt = u = np.arange(n) / SR; rng = np.random.default_rng(5); hz = lambda m: 440 * 2 ** ((m - 69) / 12)
src = open(H + '/sound.py').read(); exec(src[src.index('def filt'):src.index('B = 60 / 132')]); exec(src[src.index('def bell'):src.index("add(fx, bell(), ")]); exec(src[src.index('def voice'):src.index('for i in range(70)')]); exec(src[src.index('def step'):src.index('echo = ')]); exec(src[src.index('def bus'):src.index('b = bus()')]); sub = lambda l, f0, f1: np.sin(2 * np.pi * np.cumsum(np.geomspace(f0, f1, int(l * SR))) / SR) * env(l, .004, l * .4); wh = lambda l, up=1: filt(noise(l), [400, 5200], 'band') * (np.linspace(0, 1, int(l * SR)) ** 2 if up else np.linspace(1, 0, int(l * SR)) ** 2); hump = lambda l: np.sin(np.pi * ax(l) / l) ** 2
def curve(*k): k = sorted(k); return np.interp(u, [a for a, _ in k], [b for _, b in k])
# ---- the coin
RING = ((2350, 1, 2.2), (3870, .8, 3.0), (5610, .55, 4.2), (7480, .4, 6), (9900, .22, 9))
def tink(l=1.2, k=1., d=1.): x = ax(l); return sum(g * np.sin(2 * np.pi * f * k * x + i) * np.exp(-x * e * d) for i, (f, g, e) in enumerate(RING)) * .5 + filt(noise(l), 6000, 'high') * np.exp(-x * 400) * .6
def spin(l, r0=7., r1=46., stop=True):
    """a coin going round on stone: slower and lower it falls, faster and faster it chatters, then nothing"""
    x = ax(l); r = r0 * (r1 / r0) ** ((x / l) ** 2.2); ph = np.cumsum(r) / SR; am = np.exp(-((ph % 1) / .22) ** 2) + .25; y = sum(g * np.sin(2 * np.pi * f * (1 + .004 * np.sin(2 * np.pi * ph)) * x + i) for i, (f, g, _) in enumerate(RING)) * am * .35 + filt(noise(l), [2600, 9000], 'band') * am * .35; return y * np.minimum(1, x / .05) * (np.minimum(1, (l - x) / .02) if stop else np.minimum(1, (l - x) / .5)).clip(0) * np.interp(x / l, [0, .8, 1], [.7, 1, .8])
def roll(l): x = ax(l); return (filt(noise(l), [1500, 7000], 'band') * .5 + sum(g * np.sin(2 * np.pi * f * x) for f, g, _ in RING) * .10) * (.6 + .4 * np.sin(2 * np.pi * np.cumsum(np.linspace(9, 5, len(x))) / SR)) * np.minimum(1, x / .05) * np.minimum(1, (l - x) / .1).clip(0)
# ---- the tune
B = 60 / 132; CH = [(45, (57, 60, 64, 67, 71)), (50, (54, 60, 64, 66, 69)), (43, (55, 59, 62, 66, 69)), (41, (53, 57, 60, 64, 71))]; M = {k: np.zeros((2, n + SR * 4)) for k in ('bell', 'pad', 'band')}; seq = [0, 2, 4, 3, 1, 4, 2, 3, 0, 3, 4, 2, 1, 2, 4, 3]; o_ = at('hand', 98 / 24); L0 = o_ - math.ceil(o_ / (B * 4)) * B * 4
for b in range(int((D - L0) / (B * 4)) + 1):                                                         # its first beat falls where the city bursts
    t0 = L0 + b * B * 4; r, c = CH[b % 4]; add(M['pad'], pad(list(c[:4]), B * 4 + .5), t0, .030)
    for i in range(16): add(M['bell'], celesta(c[seq[(i + b * 3) % 16]] + 12 + (12 if (i * 7 + b) % 5 == 0 else 0)), t0 + (i + (.18 if i % 2 else 0)) * B / 4, .085 * (1.3 if i % 4 == 0 else .8), math.sin(i * 1.7 + b))
    if not o_ - 6 < t0 < at('toll', 0) + 3: continue
    for q, o in ((0, 0), (1.5, 12), (2, 7), (3, 10), (3.5, 11)): add(M['band'], bass(r + o - (12 if r + o > 55 else 0)), t0 + q * B, .22)
    for q in (0, 1.75, 2.5): add(M['band'], kick(), t0 + q * B, .62)
    for q in (1, 3): add(M['band'], snare(), t0 + q * B, .30)
    for q in range(8): add(M['band'], hat(.09 if q == 5 else .03), t0 + (q + (.2 if q % 2 else 0)) * B / 2, .10, .3)
    if b % 2 == 0: add(M['band'], brass(list(c[1:]), .20), t0, .34, -.2); add(M['band'], brass([m + 2 for m in c[1:]], .34), t0 + 2.5 * B, .30, .2)
ir = np.stack([filt(noise(2.2), [250, 5200], 'band') * np.exp(-ax(2.2) * 2.6) for _ in range(2)]); ir /= np.sqrt((ir ** 2).sum(1, keepdims=True)); wet = lambda x, g=.3, r=ir: x + g * np.stack([fftconvolve(x[c], r[c])[:x.shape[1]] for c in (0, 1)])
full = M['bell'] + M['pad'] + M['band']; wob = curve((0, 0), (at('s06', 1), 0), (at('s08', 1), .010), (at('s09', 3), .024), (at('s13', 0), .035), (at('s18', 0), .06), (at('s19', 0), .02), (at('hand', 90 / 24), 0), (D, 0)); ps = np.arange(n) + SR * wob * (np.sin(2 * np.pi * .53 * u) + .6 * np.sin(2 * np.pi * 1.27 * u)); street_tune = np.stack([np.interp(ps, np.arange(full.shape[1]), (M['bell'] + M['pad'])[c]) for c in (0, 1)])       # the record begins to warp
pos = np.cumsum(.5 * (1 + .022 * np.sin(2 * np.pi * .7 * u) + .012 * np.sin(2 * np.pi * 3.1 * u))); off = np.stack([np.interp(pos + SR * 40, np.arange(full.shape[1]), full[c]) for c in (0, 1)]); off = np.round(off * 28) / 28; off = filt(np.repeat(off[:, ::7], 7, 1)[:, :n], 2300); drone = np.tanh(2 * sum(np.sin(2 * np.pi * f * u + 2 * np.sin(2 * np.pi * .11 * u + i)) for i, f in enumerate((36.7, 38.9, 55, 58.3, 110.7))) * .05) * (1 + .4 * np.sin(2 * np.pi * .23 * u)); off = wet(np.tanh(off * 1.6), .5) * .8 + drone * .5
import types; FL = dict(gilt=[(2.72, 3.12), (3.62, 4.02), (4.50, 5.0)], crack=[(0, .38), (1.28, 1.72), (2.98, 3.62), (5.60, 6.40)]); sw = np.zeros(n); mark = lambda a, x, y, v=1.: sw.__setitem__(slice(int(at(a, x) * SR), int((at(a, x) + y - x) * SR)), v); [mark(a, x, y) for a in FL for x, y in FL[a]]; mark('crack', 4.35, 5.35, .85); mark('crack', 9.75, 10.55, .8); sw[int(at('rot') * SR):int(at('toll', 2.4) * SR)] = 1; sw = filt(sw, 60, o=1)
z0, z1 = at('hand', 98 / 24), at('toll', 2.45); loud = curve((z0 - .02, 0), (z0, 1), (at('roll'), 1), (at('roll', .1), .22), (at('crack', 6.5), .10), (at('crack', 9.7), .10), (at('crack', 9.8), 1), (z1 - .5, 1), (z1, 0)); loud = loud * ((u >= z0 - .02) & (u < z1))
quiet = curve((0, 0), (2.0, 0), (3.2, .34), (at('s03', .2), .34), (at('s04'), .12), (at('s05', 2), .22), (at('s06', .6), .25), (at('s06', .9), 0), (at('s06', 2.1), 0), (at('s07'), .26), (at('s08', 3), .34), (at('s09', 1), .16), (at('s09', 2.2), .02), (at('s10', 0), .02), (at('s10', .15), .42), (at('s10', 2.1), .30), (at('s11', 0), .0), (at('s11', 1), .10), (at('s12', 4), .05), (at('s13', 3), .0), (at('s17', 0), 0), (at('s17', 3), .26), (at('s18', 1), .10), (at('s18', 3), 0), (at('s30', .3), 0), (at('s30', 2.5), .30), (at('s31', 3), .38), (at('s32', .8), .34), (at('s32', 2.6), .10), (at('s33', .8), .04), (at('s33', 1.6), 0), (D, 0))
mid = filt(street_tune, [240, 2600], 'band'); mix = (mid * .9 + street_tune * .35) * quiet + full[:, :n] * loud * (1 - .92 * sw) + off * loud * sw * .95
# ---- the street
fx = np.zeros((2, n + SR * 6)); echo = np.zeros_like(fx); under = curve((at('s10', 2.3), 0), (at('s11', .3), 1), (at('s13', 1.5), 1), (at('s13', 3.6), 0)); live = curve((0, 0), (1.55, 0), (1.62, 1.1), (3, 1), (at('s03', 1), 1), (at('s04', .8), .35), (at('s05', 2.4), .5), (at('s05', 3.2), 1), (at('s06', .8), 1), (at('s06', .95), .03), (at('s06', 2.0), .03), (at('s06', 2.12), 1), (at('s09', .8), .9), (at('s09', 2.0), .08), (at('s10', 0), .05), (at('s10', .08), 1.7), (at('s10', 1), 1.35), (at('s10', 2.2), 1), (at('s10', 2.4), 0), (at('s13', 1.8), 0), (at('s13', 3.6), .8), (at('s14', .55), .9), (at('s14', .72), 0), (at('s17', .0), .0), (at('s17', 3.4), 1.5), (at('s18', .4), .8), (at('s18', 2.6), .12), (at('s19', 0), .03), (z0 - .05, .02), (z0, .5), (at('rot'), .15), (z1, 0), (at('s30', .5), .12), (at('s30', 2.4), .9), (at('s32', 1), 1), (at('s33', .7), .9), (at('s33', 1.3), .10), (at('s33', 2.9), 0), (D, 0))
city = filt(filt(rng.normal(0, 1, (2, n)), [70, 900], 'band', 1), 700) * (1 + .35 * np.sin(2 * np.pi * .17 * u)) * .13 + filt(rng.normal(0, 1, (2, n)), [2500, 8000], 'band', 1) * .010; fx[:, :n] += city * live; fx[:, :n] += filt(rng.normal(0, 1, (2, n)), [38, 130], 'band') * .5 * under
g_at = lambda t: live[min(n - 1, max(0, int(t * SR)))]
for i in range(95):
    t = rng.uniform(2, D - 4); l = rng.uniform(.4, 1.1); w = sw[int(t * SR)] > .5; g = g_at(t)
    if g > .25 or w: add(fx, voice(rng.uniform(95, 240) * (.45 if w else 1), l, (rng.uniform(450, 800), rng.uniform(1000, 1800), 2500)), t, (.10 if w else .055 * g), rng.uniform(-1, 1))
def drive(t, l, g, a=-1, b=1): v = bus(l); x = np.linspace(a, b, len(v)); add(fx, np.stack([v * np.cos((x + 1) * math.pi / 4), v * np.sin((x + 1) * math.pi / 4)]), t, g)
drive(at('s02', .6), 4.2, .24, 1, -.6); drive(at('s05', 3.0), 3.6, .16, -.4, .9); drive(at('s07', 1.6), 4, .15, .9, -.3); drive(at('s10', -0.0), 2.4, .62, .8, -.8); drive(at('s32', .2), 4, .15); drive(at('crack', .3), 2.6, .22)
# ---- feet: yours, and then everybody's in the same step
CL = {k: front.walk(k) for k in 'qce'}
def feet(a, P, off=0, g=.34, kind='stone', bus_=None):
    k = np.floor(P[:, 7] / .78); [add(echo if kind == 'tile' else fx, step(kind), at(a, (f + 1) / 24) + off, g * (1.5 if kind == 'tile' else 1), .22 if int(k[f]) % 2 else -.22) for f in np.where(np.diff(k) > 0)[0]]
for s in ('s02', 's03', 's04', 's05', 's06', 's07', 's08', 's09', 's10', 's11', 's12', 's13', 's14', 's16'):
    k, a, b = front.SHOT[s]; feet(s, CL[k][round(a * 24):round(b * 24)], g=.34, kind='tile' if s in ('s11', 's12') else 'stone')
    if s in ('s07', 's08'):                                                                         # one pair of heels, three times over; and the whole street keeps your pace
        for j, dl in enumerate((.0, .012, -.010, .021, .017)): feet(s, CL[k][round(a * 24):round(b * 24)], off=dl, g=.13)
for t in np.r_[np.arange(at('s02', 0), at('s03', 1.4), .56), np.arange(at('s06', 2.1), at('s07', .4), .56)]: add(fx, step('stone'), t, .16, .1)
for r_, base in enumerate((at('s07', .2), at('s08', .1), at('s08', 1.9))):
    for j in range(7): add(fx, np.sin(2 * np.pi * 1450 * ax(.05)) * env(.05, .001, .008) + filt(noise(.05), 2500, 'high') * env(.05, .001, .006) * .5, base + j * .30, .30 * math.exp(-((j - 4.6) / 2.4) ** 2), np.interp(j, [0, 6], [.1, .95]))
for a, p in (('gilt', shots.path('gilt')), ('crack', shots.path('crack')[:150])): k = np.floor(p[:, 7] / .78); [add(fx, step('stone'), at(a, (f + 1) / 24), .36) for f in np.where(np.diff(k) > 0)[0]]
p = shots.path('rot')[:300]; k = np.floor(p[:, 7] / .78); [add(fx, step('wet'), at('rot', (f + 1) / 24), .55) for f in np.where(np.diff(k) > 0)[0]]
# ---- one thing at a time
def thump(t, g=.5): add(fx, np.tanh(1.5 * (np.sin(2 * np.pi * np.cumsum(38 + 62 * np.exp(-ax(.34) * 26)) / SR) * env(.34, .005, .10) + filt(noise(.34), [60, 300], 'band') * env(.34, .004, .05) * .5)), t, g)
def heart(t, g=.5): thump(t, g); thump(t + .20, g * .7)
def breath(t, l, g=.12, hi=950): add(fx, filt(noise(l), [220, hi], 'band') * hump(l), t, g)
cloth = lambda t, l=.4, g=.14, p=0: add(fx, filt(noise(l), [900, 5200], 'band') * hump(l), t, g, p)
add(fx, spin(1.62), 0, .30); add(fx, tink(.5, .8, 6), 1.60, .10)
for t, g, k in ((.60, .34, 1), (.95, .24, 1.03), (1.15, .14, 1.05)): add(fx, wet(np.repeat(tink(1.4, k)[None], 2, 0), .25), at('s03', t), g, .1)
add(fx, roll(1.75), at('s03', 1.15), .16, .1); add(fx, spin(1.15, 9, 40), at('s03', 2.9), .22); add(fx, tink(.9, .5, 1.4), at('s04', 2.2), .06)
cloth(at('s05', .2), .5, .10, .3); add(fx, tink(.7, .9, 3), at('s05', .58), .13); cloth(at('s05', 2.3), .6, .16, .4); heart(at('s05', 2.95), .55)
add(fx, np.sin(2 * np.pi * 4310 * ax(1.5)) * hump(1.5), at('s06', .8), .035); add(fx, sub(1.4, 60, 34), at('s06', .85), .35); cloth(at('s06', 1.0), .7, .06)
x = ax(3.6); add(fx, (sum(np.sin(2 * np.pi * f * x + 1.5 * np.sin(2 * np.pi * .4 * x)) for f in (82, 123.5, 164, 247.5)) * .22 + np.sin(2 * np.pi * 1870 * x) * .03) * np.minimum(1, x / 1.6) * np.minimum(1, (3.6 - x) / .02).clip(0), at('s09', 1.9), .40); add(fx, celesta(83, 1.6), at('s09', 2.6), .10); add(fx, celesta(82, 2.0), at('s09', 3.25), .13); breath(at('s09', 4.3), .8, .12)
add(fx, wh(.35), at('s10', 0) - .22, .4); add(fx, wh(.4, 0), at('s10', .05), .3)
x = ax(2.6); add(fx, filt(noise(2.6), [90, 700], 'band') * hump(2.6) * 1.4 + filt(noise(2.6), [1500, 3000], 'band') * hump(2.6) * .25, at('s10', 2.2), .55); add(fx, sum(np.sin(2 * np.pi * np.cumsum(f * np.linspace(1.12, .8, len(x))) / SR) for f in (610, 915, 1230)) * hump(2.6) * .10, at('s10', 2.3), .25)      # a train that is not there
for i, t in enumerate((3.7, 4.45, 5.2, 5.95, 6.65, 7.35, 8.2, 8.95)):
    a = at('s12', t - 3) if t < 8 else at('s13', t - 8); add(echo, filt(noise(.05), [800, 5000], 'band') * env(.05, .0005, .006) * 1.5 + np.sin(2 * np.pi * 95 * ax(.05)) * env(.05, .001, .02), a, .50 + .05 * i); add(fx, sub(.5, 90, 45), a, .20 + .04 * i)
a0, a1 = at('s11', .4), at('s13', 1.6); fx[:, int(a0 * SR):int(a1 * SR)] += np.tanh(2 * np.sin(2 * np.pi * 100 * u[:int(a1 * SR) - int(a0 * SR)])) * .012 * np.interp(np.arange(int(a1 * SR) - int(a0 * SR)) / SR, [0, .3, 3.3, a1 - a0], [0, 1, 1, .05])
t = at('s12', .7); per = .92
while t < at('s14', .5): heart(t, float(np.interp(t, [at('s12', .7), at('s14', .5)], [.16, .5]))); t += per; per = max(.62, per - .025)
[breath(at('s13', q), .62, .17) for q in (.3, 1.25, 2.2, 3.1)]
add(fx, wh(.6), at('s14', .06), .4); add(fx, sub(1.6, 70, 26), at('s14', .62), .8); x = ax(10.8); add(fx, (np.sin(2 * np.pi * 6230 * x) + .7 * np.sin(2 * np.pi * 6241 * x) + .4 * np.sin(2 * np.pi * 4310 * x)) * np.interp(x, [0, 1.9, 5, 10.8], [0, 0, 1, 1.4]) * np.minimum(1, (10.8 - x) / .3).clip(0), at('s14', .7), .020); breath(at('s14', 2.9), .9, .13)
for i in range(7): cloth(at('s15', .75) + rng.uniform(0, .10), .5, .20, rng.uniform(-.9, .9))
heart(at('s15', .3), .4); heart(at('s15', 1.4), .5); [cloth(at('s15', 2.12) + rng.uniform(0, .06), .22, .22, q) for q in (-.8, 0, .8)]; add(fx, sub(.9, 110, 34), at('s15', 2.16), .9); breath(at('s15', 2.4), .5, .22, 1600); heart(at('s15', 3.1), .6)
kn = lambda: np.sin(2 * np.pi * np.cumsum(70 + 260 * np.exp(-ax(.6) * 60)) / SR) * env(.6, .001, .09) + filt(noise(.6), [500, 3200], 'band') * env(.6, .0005, .012) * 1.4; add(echo, kn(), at('s16', .16), 1.1); add(fx, sub(1.2, 80, 30), at('s16', .16), .6); add(fx, tink(1.6, .5, 1.), at('s16', 1.2), .07); heart(at('s16', 1.5), .6); heart(at('s16', 2.35), .65)
l_ = z0 - at('s17'); x = ax(l_); k = (x / l_) ** 1.6; q0 = at('s18', 2.4) - at('s17'); sh = np.interp(x, [0, 3.2, q0, l_], [0, 1, .25, .20]); rise = sum(np.sin(2 * np.pi * np.cumsum(f * (1 + .5 * np.clip(x / 6.5, 0, 1)) * (1 + .006 * np.sin(2 * np.pi * (3 + i * .7) * x))) / SR + i) for i, f in enumerate((220, 233, 277, 330, 349, 440, 466))) * .10; add(fx, filt(np.tanh(rise), 3000) * sh, at('s17'), .42); add(fx, filt(noise(l_), [800, 7000], 'band') * sh ** 2, at('s17'), .07)
[heart(at('s17', q), .45 + .05 * i) for i, q in enumerate((.3, 1.15, 1.95, 2.7, 3.35))]; [heart(at('s18', q), .8) for q in (.4, 1.15, 2.0, 2.85)]; cloth(at('s18', .5), .7, .16, .4); breath(at('s18', 1.0), 1.0, .22); cloth(at('s18', 2.3), .5, .18, -.2)
# behind the lids: water, a woman's breath, gold moving
v0 = at('s19'); x = ax(5.4); add(fx, wet(np.repeat((filt(noise(5.4), [60, 420], 'band') * (.8 + .5 * np.sin(2 * np.pi * .4 * x)))[None], 2, 0) * hump(5.4), .5), v0 - .2, .5); [add(echo, np.sin(2 * np.pi * np.cumsum(520 + rng.uniform(0, 500) + 1700 * ax(.2)) / SR) * env(.2, .002, .04), v0 + q, .30, rng.uniform(-.7, .7)) for q in (.35, .9, 1.25, 1.7, 2.3, 2.55, 3.2)]; [add(echo, celesta(rng.choice((88, 91, 95, 96, 100, 103)), .7), v0 + 1 + i * .10 + rng.uniform(0, .05), .035 * (.4 + i / 26), rng.uniform(-.8, .8)) for i in range(36)]
ah = lambda f, l: sum(np.sin(2 * np.pi * np.cumsum(f * k * (1 + .010 * np.sin(2 * np.pi * 5.1 * ax(l)) * np.clip(ax(l) - .5, 0, 1))) / SR) * g for k, g in ((1, 1), (2, .55), (3, .30), (4, .10))) * np.minimum(1, ax(l) / .9) * np.minimum(1, (l - ax(l)) / .7).clip(0); add(echo, ah(hz(69), 3.6), v0 + 1.0, .10, -.2); add(echo, ah(hz(70), 2.8), v0 + 2.0, .08, .3); [heart(v0 + q, .5) for q in (.1, 1.2, 2.3, 3.4)]; x = ax(.75); add(fx, filt(noise(.75), [1800, 6500], 'band') * (x / .75) ** 2 * 1.2, v0 + 4.25, .55)
# the turn, and the days of plenty
add(fx, brass((45, 57, 61, 64, 68, 71, 76), 1.6), z0, .8); add(fx, sub(1.6, 110, 26), z0, .9); add(fx, filt(noise(2.2), 5200, 'high') * np.exp(-ax(2.2) * 2.2), z0, .22); add(fx, wh(.9), z0 - .88, .5)
G = at('gilt'); x = ax(1.05); hn = np.tanh(1.5 * sum(np.sign(np.sin(2 * np.pi * f * (1 - .05 * np.clip(x - .55, 0, 1)) * x)) * .4 + np.sin(2 * np.pi * f * x) for f in (311, 392, 466))) * np.minimum(1, x / .02) * np.minimum(1, (1.05 - x) / .1); add(fx, filt(hn, [250, 3800], 'band') * np.interp(x, [0, .55, 1.05], [.35, 1, .3]), G + 1.10, .34); add(fx, filt(noise(1.3), [90, 2600], 'band') * np.exp(-((ax(1.3) - .45) / .22) ** 2), G + 1.28, .8); add(fx, sub(1.0, 130, 30), G + 1.68, .8); add(fx, wh(.55), G + 4.45, .45); add(fx, wh(.5, 0), at('crack'), .45)
gl = lambda: np.sign(np.sin(2 * np.pi * np.repeat(rng.uniform(80, 2400, 12), SR // 160) * ax(12 * (SR // 160) / SR)[:12 * (SR // 160)])) * .5
for a in FL:
    for x0, x1 in FL[a]: add(fx, gl(), at(a, x0), .22, rng.uniform(-.6, .6)); add(fx, sub(.6, 120, 36), at(a, x0), .6); add(fx, celesta(95, .8), at(a, x1), .08)
[(add(fx, gl(), at('crack', q), .26, p_), add(fx, sub(.5, 140, 40), at('crack', q), .4)) for q, p_ in ((4.35, -.6), (4.6, .6))]
r0 = at('roll'); [add(fx, wet(np.repeat(tink(1.4, k)[None], 2, 0), .3), r0 + t, g, .2) for t, g, k in ((.02, .5, 1), (.30, .38, 1.03), (.48, .24, 1.05))]; add(fx, roll(2.3), r0 + .45, .40, 0); add(fx, spin(2.3, 5, 9, False), r0 + .45, .14); drip = lambda f0: np.sin(2 * np.pi * np.cumsum(f0 + 1500 * ax(.22)) / SR) * env(.22, .002, .045); [add(echo, drip(480 + 60 * i), r0 + 2.72 + .13 * i, .7 - .2 * i) for i in range(3)]; add(fx, sub(.9, 160, 40), r0 + 2.72, .5)
[add(echo, drip(620 + 90 * i), at('crack', a), .55 + .15 * i, .3) for i, a in enumerate((6.6, 7.5, 8.35, 9.1))]; [heart(at('crack', q), .25 + .1 * i) for i, q in enumerate((6.9, 7.8, 8.7, 9.6))]; add(fx, tink(2.4, .45, .6), at('crack', 7.0), .10); add(fx, wh(.75), at('crack', 9.78), .5)
R = at('rot'); x = ax(1.8); add(fx, filt(noise(1.8), [180, 5200], 'band') * np.exp(-x * 4) + .8 * np.sin(2 * np.pi * np.cumsum(70 - 20 * x) / SR) * np.exp(-x * 3), R - .18, .75)
for i in range(26): l = rng.uniform(.05, .14); x = ax(l); add(fx, np.sin(2 * np.pi * np.cumsum(rng.uniform(180, 520) + 2600 * x) / SR) * np.sin(np.pi * x / l), R + rng.uniform(.05, 1.7), .12, rng.uniform(-1, 1))
for a, g in ((4.62, .8), (9.07, 1.1)): add(fx, sub(1.6, 120, 30), R + a, g); add(fx, wh(.7), R + a - .7, .45 * g); add(fx, filt(noise(1.6), [120, 3800], 'band') * np.exp(-ax(1.6) * 3.5), R + a, .5 * g); add(fx, brass((38, 45, 50, 51, 57, 58), 2.2, .01) * np.exp(-ax(2.2) * 1.4), R + a, .55 * g)
for i in range(16):
    a = i * 60 / 66
    if a > 13.3: break
    g = float(np.interp(a, [0, 1.5, 6, 10.5, 12.5, 14], [.25, .4, .7, 1.05, .9, .5])); thump(R + a + .053, g); thump(R + a + .253, g * .7)
for i in range(38): t = rng.uniform(5.0, 12.2); add(echo, tink(.5, rng.choice((.75, .84, 1., 1.12)), 4), R + t, .07 * np.interp(t, [5, 8, 12], [.6, 1, .7]), rng.uniform(-.9, .9))       # it is fed
x = ax(12.4); [add(fx, np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(f * (1 + .05 * np.sin(2 * np.pi * r * x + i) + .03 * np.sin(2 * np.pi * 9 * x))) / SR)) * np.clip(np.sin(2 * np.pi * r * .6 * x + i * 2), 0, 1) ** 2, R, .035, math.sin(i * 2.4)) for i, (f, r) in enumerate(((196, .31), (228, .23), (247, .41), (172, .19)))]
for i in range(15): l = rng.uniform(.8, 2.2); x = ax(l); add(fx, filt(np.sign(np.sin(2 * np.pi * np.cumsum(rng.uniform(38, 70) * (1 + .2 * np.sin(2 * np.pi * 3 * x))) / SR)) * noise(l) * .5, [120, 700], 'band') * np.sin(np.pi * x / l), R + rng.uniform(1, 10.8), .20, rng.uniform(-1, 1))
T = at('toll'); cloth(T + .3, .5, .2); add(fx, kn(), T + .72, .35); cloth(T + 1.4, .6, .2); add(echo, tink(2.0, .6, 1.), T + 2.30, .34)
ld = curve((0, 0), (at('gilt'), .03), (at('gilt', 3), .45), (at('gilt', 4.9), .95), (at('crack', 1), .45), (at('crack', 3), .7), (at('crack', 6.3), 1), (at('roll'), .4), (at('crack', 6.6), .02), (at('crack', 9.6), .08), (at('crack', 10.4), .9), (at('rot', 1.5), .35), (at('rot', 8), .5), (at('rot', 12), .95), (T + 2.3, .9), (T + 2.45, 0), (D, 0))
for i in range(190):
    t = rng.uniform(z0, z1 - 1); g = ld[int(t * SR)]
    if rng.random() > g * 1.2: continue
    l = rng.uniform(.5, 1.3); x = ax(l); add(fx, sum(filt(noise(l), [f, f * 1.25], 'band') for f in (rng.uniform(900, 1700), rng.uniform(2200, 3600), 5200)) * np.clip(np.sin(2 * np.pi * rng.uniform(3, 5.5) * x + rng.random() * 6) + .25, 0, 1) * np.sin(np.pi * x / l), t, .30 * (.4 + g), rng.choice((-.95, .95)) * rng.uniform(.6, 1))
ch = np.stack([sum(np.sin(2 * np.pi * hz(m) * (1 + .006 * np.sin(2 * np.pi * (.9 + .13 * j) * u + j + c)) * u + j) / (1 + j * .15) for j, m in enumerate((38, 45, 50, 51, 57, 58, 63))) for c in (0, 1)]); fx[:, :n] += filt(np.tanh(ch * .6), [140, 1500], 'band') * .20 * np.maximum(sw, .7 * ld ** 2) * (u < z1)
# ---- all clean
E = at('s30'); x = ax(3.0); add(fx, np.sin(2 * np.pi * 4310 * x) * np.exp(-x * 1.4), E, .05); [heart(E + a, .42 * k) for a, k in ((.15, 1), (1.15, .75), (2.25, .45), (3.4, .22))]; breath(E + .3, 1.3, .22); breath(E + 1.9, 1.6, .16, 700); add(fx, tink(1.4, .5, 1.2), E + 2.0, .06)
Y = at('s31', 1.1); add(fx, bell(), Y, .22); add(fx, brass((57, 60, 64, 67, 71, 76), .7), Y, .32); [add(echo, celesta(m, 2.), Y + .06 * i, .16) for i, m in enumerate((69, 72, 76, 79, 83, 88))]
for j in range(4): add(fx, step('stone'), at('s32', .02 + j * .40), .22, .7 - .15 * j)
cloth(at('s32', 1.55), .7, .16, .1); add(fx, tink(1.0, 1., 2.), at('s32', 2.72), .22); breath(at('s32', .5), .9, .10, 700); breath(at('s32', 2.9), .9, .13, 800); heart(at('s33', .55), .5); heart(at('s33', 1.45), .6); add(fx, bell(164.8 / 2), at('s33', 1.75), .34); add(fx, brass((38, 45, 50, 51, 57, 58), 1.5, .05) * np.exp(-ax(1.5) * 1.2), at('s33', 1.75), .30); heart(at('s33', 2.35), .7); add(fx, spin(1.0, 14, 22, False), D - 1.02, .30)
fx += wet(echo, .9); y = mix * .72 + wet(fx[:, :n], .10); y *= curve((0, 1), (at('rot') - .5, 1), (at('rot') - .2, .9), (at('rot'), .4), (at('rot') + .02, 1), (D, 1))
y = filt(y, 34, 'high'); lo = filt(y, 95); hi = filt(y, 2600, 'high', 1); th = lo / (np.percentile(np.abs(lo), 99) + 1e-9); y = y - .38 * lo + filt(np.tanh(th * 2.2) * np.percentile(np.abs(lo), 99), [95, 420], 'band') * .55 + .9 * hi
e = np.sqrt(filt((y ** 2).mean(0), 1.2, o=1).clip(1e-9)); y *= (np.maximum(e, .02 * e.max()) / e.max()) ** -.34; y *= np.interp(u, [0, .02, D - .03, D], [0, 1, 1, 0]); y = np.tanh(y / np.percentile(np.abs(y), 99.6) * .72) * .92
w = wave.open(sys.argv[1], 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y.T * 32767).astype('<i2').tobytes()); print(f'{D:.2f}s peak {np.abs(y).max():.2f}'); [print(f'{s:6.1f} {a:6} {20 * np.log10(np.sqrt((y[:, int(s * SR):int((s + (c - b) / 24) * SR)] ** 2).mean()) + 1e-6):6.1f} dB') for (a, b, c), s in zip(edit.CUT, edit.START)]
