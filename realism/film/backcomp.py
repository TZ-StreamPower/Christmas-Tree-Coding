"""backcomp.py <act> <work> <out> [--from a --to b]: the other half, finished again. comp.py does the printing; here: fewer cuts between the two cities, each on the heartbeat and long enough to be seen; the coin on its way through all of it; and the two new shots, roll and toll."""
import json, math, os, sys, numpy as np, cv2; import comp, shots, ink, back, eldritch as X_; from comp import W, H, GX, GY, rays, project, letters, stamp, caption, lids, smooth
act, work, out = sys.argv[1:4]; a0, a1 = [int(x) for x in (sys.argv[4:6] + ['0', '100000'][len(sys.argv[4:6]):])]
shots.FLASH.update(gilt=[(2.72, 3.12, 'full'), (3.62, 4.02, 'full'), (4.50, 5.1, 'full')], crack=[(0, .38, 'full'), (1.28, 1.72, 'full'), (2.98, 3.62, 'full'), (5.60, 6.42, 'full')]); comp.SEEN = {}; comp.VIS = ''
GOLD, DARK, INK = (1., .80, .22), (.80, .42, .06), (.05, .015, .09)
def disc(im, z, cam, c, ax, r, turn=0., th=.16, a=1., glow=0.):
    """a coin, drawn: c centre, ax its axis, r radius, in metres; z: depth of the picture, to go behind things"""
    ax = np.array(ax, float); ax /= np.linalg.norm(ax); ax = ax if ax @ (np.array(cam[:3]) - c) > 0 else -ax; e1 = np.cross(ax, [0, 0, 1.] if abs(ax[2]) < .9 else [1., 0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1); e1, e2 = e1 * math.cos(turn) + e2 * math.sin(turn), e2 * math.cos(turn) - e1 * math.sin(turn); t = np.linspace(0, 2 * math.pi, 49)[:-1]; P = lambda k, h, x=None, y=None: np.array(c) + ax * h * r + (e1 * ((np.cos(t) if x is None else x) * k * r)[:, None] + e2 * ((np.sin(t) if y is None else y) * k * r)[:, None])
    def pr(Q): u, v, d = project(cam, Q); return np.c_[u, v], d
    q0, d0 = pr(P(1, -th)); q1, d1 = pr(P(1, th)); 
    if d1.min() < .06: return None
    ctr, d = pr(np.array(c)[None]); ctr = ctr[0]; R = float(np.abs(q1 - ctr).max())
    if R < 1.2 or ctr[0] < -R or ctr[1] < -R or ctr[0] > W + R or ctr[1] > H + R: return None
    x0, x1, y0, y1 = max(0, int(ctr[0] - 2.2 * R - 9)), min(W, int(ctr[0] + 2.2 * R + 9)), max(0, int(ctr[1] - 2.2 * R - 9)), min(H, int(ctr[1] + 2.2 * R + 9))
    if x1 <= x0 or y1 <= y0: return None
    sub = im[y0:y1, x0:x1].copy(); m = np.zeros(sub.shape[:2], 'f4'); I = lambda q: ((q - [x0, y0]) * 16).astype('i4'); hull = cv2.convexHull(np.r_[q0, q1].astype('f4'))[:, 0]; lw = max(1, int(R * .07))
    if glow: gy, gx = np.mgrid[y0:y1, x0:x1].astype('f4'); g = np.clip(1 - np.hypot(gx - ctr[0], gy - ctr[1]) / (2.1 * R), 0, 1)[..., None] ** 2 * glow; sub = (1 - (1 - np.clip(sub, 0, 1)) * (1 - g * np.array([1, .62, .18], 'f4'))).astype('f4')
    sub = np.ascontiguousarray(sub); m2 = np.zeros_like(m); cv2.fillPoly(m2, [I(hull)], 1, cv2.LINE_AA, 4); cv2.polylines(m2, [I(hull)], True, 1, lw * 2, cv2.LINE_AA, 4); lay = sub.copy(); cv2.polylines(lay, [I(hull)], True, INK, lw * 3, cv2.LINE_AA, 4); cv2.fillPoly(lay, [I(hull)], DARK, cv2.LINE_AA, 4); cv2.fillPoly(lay, [I(q1)], GOLD, cv2.LINE_AA, 4)
    if R > 5:
        f0, _ = pr(P(.80, th)); cv2.polylines(lay, [I(q1)], True, INK, lw, cv2.LINE_AA, 4); cv2.polylines(lay, [I(f0)], True, DARK, max(1, lw), cv2.LINE_AA, 4); u = np.linspace(-1, 1, 15); lid, _ = pr(P(1, th, np.r_[u, u[::-1]] * .60, np.r_[1 - u * u, u * u - 1] * .30)); cv2.fillPoly(lay, [I(lid)], (1, .93, .62), cv2.LINE_AA, 4); cv2.polylines(lay, [I(lid)], True, INK, lw, cv2.LINE_AA, 4); sl, _ = pr(P(1, th, np.cos(t) * .10, np.sin(t) * .27)); cv2.fillPoly(lay, [I(sl)], INK, cv2.LINE_AA, 4); hi, _ = pr(P(.90, th, np.cos(t[4:12]), np.sin(t[4:12]))); cv2.polylines(lay, [I(hi)], False, (1, 1, .9), lw, cv2.LINE_AA, 4)
    k = m2[..., None] * a if z is None else m2[..., None] * a * (z[y0:y1, x0:x1, None] > float(d[0]) - r * 1.5); im[y0:y1, x0:x1] = sub * (1 - k) + lay * k; return ctr, R
def pool(im, q, t, grow, hit):
    """the puddle seen from far off: dark, something green moving under it; rings when the coin goes in"""
    w = q['cam'][:3] + rays(q['cam'], GX, GY) * np.minimum(q['z'], 60)[..., None]; dx, dy = w[..., 0] - back.PUD[0], w[..., 1] - back.PUD[1]; an = np.arctan2(dy, dx); far = np.hypot(dx, dy); ok = (w[..., 2] < .06) & (w[..., 2] > -.3) & (q['z'] < 60); wob = .13 * np.sin(an * 3 + 1) + .07 * np.sin(an * 5 + 2.2) + .04 * np.sin(an * 9 + t); d = np.hypot(dx / 1.25, dy / .92) - grow * (1 + wob); m = np.clip(-d * 60, 0, 1) * ok; n = .5 + .5 * np.sin(dx * 9 + 2 * np.sin(dy * 7 + t * 1.3) + t); c = np.array([.05, .16, .13]) * (1 - n[..., None]) + np.array([.30, .05, .16]) * n[..., None] * (n > .72)[..., None] + np.array([.05, .12, .10]) * (n <= .72)[..., None] * n[..., None]
    rip = np.zeros_like(far)
    for a in hit:
        if t > a: r = far - (t - a) * 1.0; rip += np.sin(r * 34) * np.exp(-(r / .12) ** 2) * math.exp(-(t - a))
    c = c + np.clip((rip - .3) * 4, 0, 1)[..., None] * np.array([.9, 1, .7]); im = im * (1 - m[..., None]) + c * m[..., None]
    for o, k, col in ((0, 30, (.04, .02, .13)), (.055, 55, (1, .95, .75))): e = (np.clip(1.12 - np.abs(d + o) * k, 0, 1) * ok)[..., None]; im = im * (1 - e) + np.array(col) * e
    return np.ascontiguousarray(im.astype('f4'))
def arteries():
    C = lambda q, off=0: np.array(shots.on3(q, off)); r2 = np.random.default_rng(4); Hh = np.array([*C(46.5), 11.8]); u = C(47) - C(46); u /= np.hypot(*u); nn = np.array([-u[1], u[0], 0.]); A = []
    for i in range(11): r2.uniform(0, 6.28)
    for i in range(10): sd = 1 if i % 2 else -1; e = np.array([*C(46.5 + r2.uniform(-22, 20), sd * r2.uniform(13.5, 15.5)), r2.uniform(5, 17)]); a = Hh + nn * sd * .6 + np.array([0, 0, 2.2]); t = np.linspace(0, 1, 60)[:, None]; m = (a + e) / 2 + np.array([0, 0, r2.uniform(-3.5, 1)]); A.append(((1 - t) ** 2 * a + 2 * t * (1 - t) * m + t * t * e)[::-1])
    return A
VIRT = {'roll': ('crack', 62), 'toll': ('rot', 300)}; src, off = VIRT.get(act, (act, 0)); PATH = back.PATHS[act][1]() if act in back.PATHS else shots.path(act)
if act in VIRT:                                                                                     # the same press, other pictures: seen as one stretch of the act they belong to
    B = f'{work}/bc_{act}'; os.makedirs(f'{B}/{src}_f', exist_ok=True); T_ = os.environ.get('TAG', ''); [os.path.lexists(f'{B}/{src}_f/{int(f[:4]) + off:04d}.npz') or os.symlink(f'{work}/{src}_{act}{T_}/{f}', f'{B}/{src}_f/{int(f[:4]) + off:04d}.npz') for f in sorted(os.listdir(f'{work}/{src}_{act}{T_}')) if f[4:] == '.npz']; mats = f'{work}/{src}_{act}{T_}-mats.json'; work = B; shots.FLASH[src] = []; comp.TRUTH = {}; comp.LOAD[src] = ([0, 1], [.42, .42]) if act == 'roll' else ([12.5, 15.3], [.55, .95]); comp.caption = lambda *k, **v: None; comp.lids = lambda *k, **v: None
    cam = np.concatenate([np.repeat(PATH[:1], off, 0), PATH, np.repeat(PATH[-1:], 4, 0)])
else: cam = PATH; mats = f'{work}/{act}_f-mats.json'
P = ink.Press(W, H, json.load(open(mats))); PM = ink.Press(W, H, json.load(open(f'{work}/crack_fm-mats.json'))) if act == 'crack' else None; ART = arteries() if act == 'rot' else None; os.makedirs(f'{out}/{act}', exist_ok=True); cache = {}; sy = np.random.default_rng(3).uniform(0, 1, 10)
LAST = {'rot': 300, 'gilt': 120}.get(act, len(PATH)); per = 60 / 66
for f in range(max(a0, 86 if act == 'hand' else 0), min(a1, LAST)):
    o_ = f'{out}/{act}/{f:04d}.png'; g = f + off; t = f / 24
    if os.path.exists(o_) or not os.path.exists(f'{work}/{src}_f/{g - g % 2 + (shots.CUT if act == "gilt" else 0):04d}.npz'): continue
    cache = {k: v for k, v in cache.items() if k[1] >= g - 3}; im = np.ascontiguousarray(comp.make(src, g, P, None, PM, work, None, cam, cache).astype('f4')); q = [v for k, v in cache.items() if k[0] == '_f' and k[1] == g - g % 2]; q = q[0] if q else ink.load(f'{work}/{src}_f/{g - g % 2 + (shots.CUT if act == "gilt" else 0):04d}.npz'); C = cam[g]
    if act == 'roll':
        im = pool(im, dict(q, cam=q['cam']), t, .62, (2.72, 2.95)); (x, y), s = back.trail(t); (x1, y1), _ = back.trail(t + .05); r = .115; hd = math.atan2(y1 - y, x1 - x) if t < 2.6 else math.pi * .97; side = np.array([-math.sin(hd), math.cos(hd), 0])
        for k in range(5, 0, -1):                                                                  # where it was a moment ago
            (xk, yk), sk = back.trail(max(0, t - k * .035)); t < 2.7 and disc(im, None, C, (xk, yk, r), side, r, sk / r, .16, .16 * (1 - k / 7))
        dn = smooth(t, 2.70, 3.05); hop = .22 * math.sin(min(1, t / .30) * math.pi) + .06 * math.sin(min(1, max(0, t - .30) / .18) * math.pi)
        if dn < 1: disc(im, None, C, (x, y, r + hop - dn * .10), side + np.array([0, 0, .25 * math.sin(t * 9) * smooth(t, 1.4, 2.6) + 1.2 * dn]), r * (1 - .5 * dn), -s / r, .16, 1 - dn ** 3, .35)
        for a, b, w, x_, y_ in ((.02, .5, 'TINK', 620, 300), (1.0, 1.75, 'RRRRRRR', 1380, 330), (2.72, 3.45, 'PLIP', 1330, 420)):
            if a <= t < b: stamp(im, letters(w, 130, ('fff0b0', 'ffab1a'), rot=-7, shear=.2, extrude=14), x_, y_, 1 + .5 * math.exp(-(t - a) * 14) * math.cos((t - a) * 30))
    if act == 'crack' and 6.4 < t < 10.2:                                                           # it sinks into the pupil
        k = smooth(t, 6.4, 9.3); e = np.array([418.17, -593.45, 0.]); s = np.array([*back.PUD, 0.]) + [.25, -.18, 0]; c = s * (1 - k) + e * k; tl = t * 2.6; disc(im, None, C, c, (math.cos(tl) * .8, .3, math.sin(tl)), .085 * (1 - .72 * k), t * 3, .14, float(np.interp(t, [6.4, 6.6, 9.2, 9.5], [0, 1, 1, 0])), .5 * (1 - k))
    if act == 'rot' and t > 4.6:                                                                   # what it lives on
        amt = smooth(t, 4.6, 5.6)
        for i, A in enumerate(ART):
            for j in range(5):
                u = ((t * .23 + sy[i] + j / 5) % 1); n = u * 58; a = A[int(n)] * (1 - n % 1) + A[int(n) + 1] * (n % 1) + [0, 0, .42]; d = A[int(n) + 1] - A[int(n)]; dist = np.linalg.norm(a - C[:3]); r = .40; disc(im, q['z'], C, a, np.cross(d, [0, 0, 1.]) + d * .3, r, -t * 5 - j, .16, amt * min(1, (1 - u) * 14, u * 14), .45)
    if act == 'toll':
        if .30 < t < 2.2: caption(im, 'PAID IN FULL.', 1190, 960, t - .30, True)
        lids(im, float(np.interp(t, [0, 1.5, 2.0, 2.2, 2.62], [1, 1, .62, .70, 0])), g // 2)
    cv2.imwrite(o_ + '.part.png', (np.clip(im, 0, 1)[..., ::-1] * 255 + .5).astype('u1'), [cv2.IMWRITE_PNG_COMPRESSION, 1]); os.rename(o_ + '.part.png', o_)
print('DONE', act, len(os.listdir(f'{out}/{act}')))
