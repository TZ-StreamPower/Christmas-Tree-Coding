"""frontcomp.py <shot> <work> <out> [--from a --to b]: the pictures of front.py, finished. Graded, held still against their neighbours, the ones in between carried over by depth (tween.py), then what the eye itself adds: lids, rain that has stopped, too much light."""
import argparse, json, math, os, sys, numpy as np, cv2
p = argparse.ArgumentParser(); [p.add_argument(x) for x in ('shot', 'work', 'out')]; p.add_argument('--from', type=int, default=0, dest='a'); p.add_argument('--to', type=int, default=10 ** 6); a = p.parse_args(); ARGV = sys.argv; sys.argv = ['x', 'none']
import ink, dusk, steady, tween, comp, front, shots, eldritch as X_; from comp import W, H, GX, GY, rays, project, letters, stamp, caption, lids, smear, smooth, under_lids
name = a.shot; key, ta, tb = front.SHOT.get(name, ('q', 0, 3)); N = round((tb - ta) * 24); D = f'{a.work}/{name}_n'; have = sorted(int(f[:4]) for f in os.listdir(D) if f[4:] == '.npz'); PATH = front.cut(name) if name != 's01' else np.tile(front.walk('q')[round(10.9 * 24)], (73, 1)); os.makedirs(f'{a.out}/{name}', exist_ok=True)
P = ink.Press(W, H, json.load(open(f'{D}-mats.json'))); G0 = P.grain.copy(); P.grain = P.grain * 0; tween.PANE = [i for i, n in enumerate(P.names) if 'glass' in n]
K = {'s14': (.10, .16), 's15': (.18, .26), 's16': (.28, .34), 's17': (.36, .86), 's18': (.86, .95), 's30': (.30, .02)}; k_ = lambda f: float(np.interp(f / N, [0, 1], K.get(name, (0, 0)))); Q, L, S = {}, {}, {}
def q(n): Q.setdefault(n, None); Q[n] = Q[n] if Q[n] is not None else ink.load(f'{D}/{n:04d}.npz'); return Q[n]
def look(n):
    if n not in L: b = q(n); L[n] = dusk.look(P, b, ta + n / 24, k_(n), float(np.interp(b['cam'][2], [-1.3, .9], [3.4, 6.2])), taint=float(np.interp(n / 24, [.7, 2.8], [1, 0])) if name == 's30' else 0.).astype('f4')
    return L[n]
def held(n):                                                                                        # the picture against the two before and after it
    if n not in S: i = have.index(n); S[n] = steady.steady(q(n), look(n), [(q(have[i + j]), look(have[i + j]), w) for j, w in ((-1, 1.), (1, 1.), (-2, .7), (2, .7)) if 0 <= i + j < len(have)], rays, project, GX, GY)
    return S[n]
def clean(f):
    f0 = max([n for n in have if n <= f], default=have[0]); f1 = min([n for n in have if n >= f], default=have[-1]); [d.pop(n) for d in (Q, L, S) for n in list(d) if n < f0 - 9]
    if f0 == f1 or f0 == f: return held(f0), q(f0)
    return tween.tween((q(f0), held(f0)), (q(f1), held(f1)), PATH[f], GX, GY, (f - f0) / (f1 - f0)), q(f0 if f - f0 < f1 - f else f1)
def blink(t, c):                                                                                    # five pictures to close, three dark, eight to open; c: when the world may change
    d = (t - c) * 24; return 1 - smooth(d, -6.5, -1.5) if d < 0 else smooth(d, 1.5, 9.5)
BLINK = {'q': [18.05], 'c': [18.62, 20.62], 'e': []}
r_ = np.random.default_rng(8); RAIN = r_.random((5200, 3)) * [22, 22, 7.]
def rain(im, b, cam, t):
    """it was raining a little; then it is not falling any more"""
    if cam[2] < .2 or t < 10.6: return
    v = 7.5; s = v * min(t, front_HALT) ; P_ = RAIN.copy(); P_[:, 2] -= s; box = np.array([22, 22, 7.]); c = cam[:3] - [11, 11, 2.6]; P_ = c + (P_ - c) % box if t < front_HALT else (C0 + (P_ - C0) % box); l = .16 * (1 - smooth(t, front_HALT - .5, front_HALT)) + .006; a_ = smooth(t, 10.6, 11.6); x, y, z = project(cam, P_); x2, y2, z2 = project(cam, P_ + [0, 0, l]); f = cam[6] / 36 * W; o = np.zeros((H, W), 'f4')
    for i in np.where((z > .45) & (z < 14) & (x > 1) & (y > 1) & (x < W - 2) & (y < H - 2) & (z2 > .3))[0]:
        if b['z'][int(y[i]), int(x[i])] < z[i]: continue
        w = f / z[i] * .0042
        if l > .03: cv2.line(o, (int(x[i] * 16), int(y[i] * 16)), (int(x2[i] * 16), int(y2[i] * 16)), min(.55, .10 + w * .10), max(1, int(w * .7)), cv2.LINE_AA, 4)
        else: cv2.ellipse(o, (int(x[i]), int(y[i])), (max(1, int(w)), max(1, int(w * 1.5))), 0, 0, 360, min(.8, .16 + w * .09), -1 if w < 4 else max(1, int(w * .35)), cv2.LINE_AA); w >= 4 and cv2.circle(o, (int(x[i] - w * .3), int(y[i] - w * .6)), max(1, int(w * .25)), 1., -1, cv2.LINE_AA)
    im[:] = 1 - (1 - np.clip(im, 0, 1)) * (1 - (o * a_)[..., None] * np.array([.86, .80, .95], 'f4'))
front_HALT = 12.6; C0 = front.walk('c')[round(12.6 * 24)][:3] - [11, 11, 2.6] if key == 'c' else None
MIR = None
def glass(im, b, f):
    """the shop goes dark, and the pane shows the street behind you. Nobody in it is walking"""
    global MIR
    t = ta + f / 24; g = f - 12
    if MIR is None: m_ = f'{a.work}/s09m_n'; MIR = dict(P=ink.Press(W, H, json.load(open(f'{m_}-mats.json'))), have=sorted(int(x[:4]) for x in os.listdir(m_) if x[4:] == '.npz'), c={}, path=front.cut('s09m')); MIR['P'].grain *= 0
    dim = smooth(t, 28.0, 29.3); lit = smooth(t, 28.2, 29.6); w = b['cam'][:3] + rays(PATH[f], GX, GY) * 0; X = PATH[f][:3] + rays(PATH[f], GX, GY) * np.minimum(b['z'], 60)[..., None] if f in have else None
    if X is None: z = tween.carry(b, np.zeros((H, W, 3), 'f4'), PATH[f], GX, GY)[1]; X = PATH[f][:3] + rays(PATH[f], GX, GY) * np.minimum(z, 60)[..., None]
    d = (X[..., :2] - front.W0) @ front.NV; pane = cv2.GaussianBlur(cv2.medianBlur((np.clip((-.16 - d) * 14, 0, 1)).astype('f4'), 5), (0, 0), 1.0)[..., None]
    if g < 0 or lit <= 0: return im
    def ml(n):
        if n not in MIR['c']: e = ink.load(f'{a.work}/s09m_n/{n:04d}.npz'); MIR['c'][n] = (e, dusk.look(MIR['P'], e, t, .12, 6.2).astype('f4')); [MIR['c'].pop(i) for i in list(MIR['c']) if i < n - 5]
        return MIR['c'][n]
    n0 = max(n for n in MIR['have'] if n <= g); n1 = min([n for n in MIR['have'] if n >= g] or [n0]); r = ml(n0)[1] if n0 == n1 else tween.tween(ml(n0), ml(n1), MIR['path'][g], GX, GY, (g - n0) / (n1 - n0)); r = r[:, ::-1]; r = r * .9 + np.roll(r, 7, 1) * .1
    foc = 1 - lit; i_ = cv2.GaussianBlur(im, (0, 0), .6 + 7 * lit) if lit > .05 else im; i_ = i_ * (1 - .86 * dim); o = 1 - (1 - np.clip(i_, 0, 1)) * (1 - np.clip(cv2.GaussianBlur(r, (0, 0), .4 + 5 * foc) * np.array([.90, .93, 1.0], 'f4') * .98 * lit, 0, 1)); fr = im * (1 - .45 * dim * (d > -.16)[..., None]); return (fr * (1 - pane) + o * pane).astype('f4')
SAY = {'s02': (1.5, 4.3, 'LONDON. NEARLY NIGHT. EVERYTHING IS FINE.', 70, 70), 's05': (1.7, 3.2, 'FINDERS KEEPERS.', 70, 940), 's08': (1.2, 3.3, "DIDN'T I JUST PASS HER?", 70, 940), 's09': (3.3, 5.2, "THAT ISN'T ME.", 70, 940), 's11': (1.4, 3.0, 'HOW DID I GET DOWN HERE?', 70, 940), 's14': (2.3, 4.3, 'WHY IS EVERYONE LOOKING AT ME?', 70, 940), 's16': (1.0, 2.7, 'GIVE IT BACK.', 70, 940), 's18': (.3, 2.0, 'JUST TIRED. JUST THE LIGHTS.', 70, 940), 's30': (2.2, 4.1, 'THERE. ALL CLEAN.', 70, 940)}
def titles(im, u):
    pop = lambda a_: 1 + .35 * math.exp(-(u - a_) * 12) * math.cos((u - a_) * 26); g = letters('GILT', 430, ('fff0b0', 'ffab1a'), rot=3, extrude=26)
    if name == 's31' and u > 1.1: stamp(im, g, W / 2, H * .40, pop(1.1), smooth(u, 1.1, 1.22))
    if name == 's32' and u < .8: stamp(im, g, W / 2, H * .40, 1, 1 - smooth(u, 0, .8))
    if name == 's33' and u > .9:
        k = smooth(u, 1.6, 2.2); stamp(im, letters('GILT', 340, ('fff0b0', 'ffab1a'), rot=3, extrude=22), W / 2, H * .78, 1, smooth(u, .9, 1.2) * (1 - k)); k > 0 and stamp(im, letters('GUILT', 340, ('e8c35a', '8a1030'), rot=3, extrude=22, edge='0b0309', drip=.55, seed=5), W / 2, H * .78 + 24, 1 + .04 * (1 - k), k)
for f in range(a.a, min(a.to, N)):
    out = f'{a.out}/{name}/{f:04d}.png'; u = f / 24; t = ta + u
    if os.path.exists(out): continue
    if name == 's01' and f < have[0]: im = np.zeros((H, W, 3), 'f4') + np.array([.016, .007, .010], 'f4')
    else:
        im, b = clean(f); im = np.ascontiguousarray(im.copy())
        if name == 's09': im = np.ascontiguousarray(glass(im, b, f))
        if key == 'c': rain(im, b, PATH[f], t)
        if name in ('s01', 's04', 's05') and PATH[f][2] < 1.4 and t < 13:                           # looking hard at one small thing
            z = cv2.GaussianBlur(np.minimum(b['z'], 8).astype('f4'), (0, 0), 3); D_ = float(b['z'][H // 2 - 40:H // 2 + 40, W // 2 - 60:W // 2 + 60].mean()); c = np.clip((np.abs(z - D_) / D_ - .10) * 3.2, 0, 1)[..., None] * float(np.interp(PATH[f][2], [.62, 1.4], [1, 0])); im = im * (1 - c) + cv2.GaussianBlur(im, (0, 0), 7) * c
        load = float(np.interp(t, [23.5, 25, 27, 29.5, 30.5], [.06, .30, .55, .62, .45])) if name in ('s17', 's18') else float(np.interp(u, [0, 1.8, 4.2], [.34, .10, 0])) if name == 's30' else 0.
        if load > .02:                                                                              # the street swings, doubles, runs over
            s_ = load * (.5 + .5 * math.sin(t * 3.1)) * 7; im = cv2.GaussianBlur(im, (0, 0), s_) if s_ > .6 else im; M = cv2.getRotationMatrix2D((W / 2, H / 2), 6 * load * math.sin(t * 1.9), 1 + .05 * load * (1 + math.sin(t * 2.3)) + .11 * load); im = cv2.warpAffine(im, M, (W, H), borderMode=cv2.BORDER_REFLECT); im = X_.warp(np.ascontiguousarray(im), t, .5 * load ** 1.3); e = 46 * load ** 1.4 * (.6 + .4 * math.sin(t * 2.9))
            if e > 2: g1, g2 = [cv2.warpAffine(im, np.float32([[1, 0, s * e], [0, 1, 0]]), (W, H), borderMode=cv2.BORDER_REFLECT) for s in (-1, 1)]; k = .42 * load; im = im * (1 - k) + k * np.stack([g1[..., 0], im[..., 1] * .5 + g1[..., 1] * .25 + g2[..., 1] * .25, g2[..., 2]], -1)
            r2 = np.hypot((GX - W / 2) / W, (GY - H / 2) / H)[..., None] * 2; im = im * (1 - np.clip((r2 - .9) * 1.2, 0, 1) * load)
        im = np.ascontiguousarray(im.astype('f4')); i = min(f, len(PATH) - 2); dv = (PATH[i + 1, 3:5] - PATH[i, 3:5]) * 57.3; px = float(np.hypot(*dv)) * W / math.degrees(2 * math.atan(18 / PATH[f][6])) * .24      # half a picture's worth of open shutter
        if px > 10: im = np.ascontiguousarray(smear(im, min(px, 150), math.atan2(dv[1], dv[0]) + float(PATH[f][5])).astype('f4'))
    titles(im, u)
    if name in SAY and SAY[name][0] <= u < SAY[name][1]: caption(im, SAY[name][2], SAY[name][3], SAY[name][4], u - SAY[name][0])
    o = min([1.] + [blink(t, c) for c in BLINK[key]]) if name not in ('s01', 's30') else 1.
    if name == 's01': o = smooth(u, 1.3, 2.9)
    if name == 's02' and u < 0: o = 1
    if name == 's10': o = 1 - smooth(u, 2.16, 2.38)
    if name == 's11': o = smooth(u, .42, 1.25)
    if name == 's18': o = float(np.interp(u, [0, 2.2, 2.75, 3.0, 3.35], [1, 1, .55, .62, 0]))
    if name == 's30': o = float(np.interp(u, [0, .10, .8], [0, 0, 1]))
    if name == 's33': o = 1 - smooth(u, 2.95, 3.35)
    lids(im, o, 0, True); v = 1 - .16 * np.clip(np.hypot((GX - W / 2) / W, (GY - H / 2) / H) * 2 - .75, 0, 1); im = im * v[..., None] + np.roll(G0, ((f * 397) % H, (f * 733) % W), (0, 1))[..., None] * .010
    cv2.imwrite(out + '.part.png', (np.clip(im, 0, 1)[..., ::-1] * 255 + .5).astype('u1'), [cv2.IMWRITE_PNG_COMPRESSION, 1]); os.rename(out + '.part.png', out)
print('DONE', name, len(os.listdir(f'{a.out}/{name}')), 'of', N)
