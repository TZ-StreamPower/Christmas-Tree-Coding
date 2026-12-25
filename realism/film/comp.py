"""Film, step 4: put every frame together at 24 a second. Usage: comp.py <act> <work dir> <out dir> [--shard i --shards n --from a --to b --every k]
The camera moves on ones, people and cars on twos: in-between frames are the last picture seen from the new eye point, by depth."""
import argparse, json, math, os, numpy as np, cv2; from numba import njit; from PIL import Image, ImageDraw, ImageFont
import ink, shots, dusk, steady, eldritch as X_; from ink import hexc
HERE = os.path.dirname(os.path.abspath(__file__)); FONT = HERE + '/fonts/Bangers-Regular.ttf'; W, H = 1920, 1080
def beat(t, rate=66): p = (t * rate / 60) % 1; return math.exp(-((p - .08) / .05) ** 2) + .6 * math.exp(-((p - .30) / .06) ** 2)
@njit(cache=True, fastmath=True)
def splat(z, X, Y, Z, H, W):
    o = np.full((H, W), 1e9, np.float32)
    for i in range(z.shape[0]):
        for j in range(z.shape[1]):
            d = Z[i, j]
            if d <= .02: continue
            x, y = X[i, j], Y[i, j]
            if x < -1 or y < -1 or x > W or y > H: continue
            for a in range(int(y), int(y) + 2):
                for b in range(int(x), int(x) + 2):
                    if 0 <= a < H and 0 <= b < W and d < o[a, b]: o[a, b] = d
    return o
def rays(cam, x, y): R, U, F = shots.basis(*cam[3:6]); f = cam[6] / 36 * W; return F.astype('f4') + ((x - W / 2 + .5) / f)[..., None] * R.astype('f4') - ((y - H / 2 + .5) / f)[..., None] * U.astype('f4')
def project(cam, P): R, U, F = shots.basis(*cam[3:6]); f = cam[6] / 36 * W; q = P - cam[:3]; z = q @ F; zz = np.where(np.abs(z) < 1e-3, 1e-3, z); return q @ R / zz * f + W / 2 - .5, -(q @ U) / zz * f + H / 2 - .5, z
GY, GX = np.mgrid[0:H, 0:W].astype('f4')
def bleed(im, t):
    """The body in three stages, each arriving on a heartbeat: every colour there is; then only blood, bone and gold; then blood and ink."""
    k1 = float(np.interp(t, [4.60, 4.72], [0, 1])); k2 = float(np.interp(t, [9.05, 9.17], [0, 1]))
    if k1 == 0: return im
    l = np.clip(im @ np.array([.42, .46, .12], 'f4'), 0, 1); r, g, b = im[..., 0], im[..., 1], im[..., 2]; red = np.clip((r - np.maximum(g, b) * 1.25 - .10) * 5, 0, 1); gold = np.clip((np.minimum(r, g * 1.25) - b * 1.7 - .22) * 4, 0, 1) * np.clip((r - g) * 9, 0, 1); keep = np.maximum(red, gold)[..., None]
    v = np.clip((l - .10) * 1.45, 0, 1)[..., None]; bone = hexc('0b0912') * (1 - v) + hexc('efe6cf') * v; one = bone * (1 - keep) + im * keep; im = im * (1 - k1) + one * k1
    if k2 == 0: return im.astype('f4')
    v = np.clip((l - .06) * 1.7, 0, 1); two = np.stack([np.interp(v, [0, .22, .5, .80, 1], [c[i] for c in map(hexc, ('08040a', '3c0410', 'b80e22', 'f0503a', 'fff0d8'))]) for i in range(3)], -1); return (im * (1 - k2) + two * k2).astype('f4')
def warp(q, cam):
    """q seen from another camera, and where it has nothing to show."""
    zq = np.minimum(q['z'], 5000).astype('f4'); m3 = cv2.medianBlur(zq, 3); mess = cv2.boxFilter((np.abs(zq - m3) > .05 * m3).astype('f4'), -1, (21, 21)) > .05; zq = np.where(mess, cv2.medianBlur(cv2.medianBlur(m3, 5), 5), zq)     # shop glass is half pane, half room: take the greater part
    P = q['cam'][:3] + rays(q['cam'], GX, GY) * zq[..., None]; x, y, z = project(cam, P); t = splat(np.where(zq >= 2500, q['z'], zq).astype('f4'), x.astype('f4'), y.astype('f4'), z.astype('f4'), H, W); hole = t > 1e8; k = np.ones((5, 5), 'u1'); back = cv2.dilate(np.where(hole, 0, t), k); bad = hole & (back <= 0); t = np.where(hole, np.where(bad, 5000, back), t).astype('f4')
    P = cam[:3] + rays(cam, GX, GY) * t[..., None]; x, y, z = project(q['cam'], P); x, y = x.astype('f4'), y.astype('f4'); out = (x < 0) | (y < 0) | (x > W - 1) | (y > H - 1) | (z <= 0); lin = lambda im: cv2.remap(im, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); near = lambda im: cv2.remap(im, x, y, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
    zs = near(zq); bad |= out | (zs < z * .93 - .05); bad = cv2.dilate(bad.astype('u1'), np.ones((3, 3), 'u1')) > 0                      # behind something there: not seen
    return dict(rgb=lin(q['rgb'].astype('f4')), alb=lin(q['alb']), nrm=np.clip(lin(q['nrm'].astype('f4')), -127, 127).astype('i1'), E=lin(q['E']), z=np.where(near(q['z']) > 2500, 1e10, t), mat=near(q['mat']), obj=near(q['obj']), cam=cam), bad
def view(q, cam, q2=None):
    """The picture between two: from the one before; what that one could not see, from the one after; what neither saw, from beside it."""
    o, bad = warp(q, cam); pick = lambda m, a, b: {k: v if k == 'cam' else np.where(m[..., None] if v.ndim == 3 else m, a[k], v) for k, v in b.items()}
    if q2 is not None and bad.mean() > .0002:
        b, bad2 = warp(q2(), cam); mv = (b['obj'] >= 900) & (b['obj'] < 4000) & (b['obj'] != 3500); use = bad & ~bad2 & ~mv; o = pick(use, b, o); bad &= ~use
    if bad.any() and not bad.all(): _, lab = cv2.distanceTransformWithLabels(bad.astype('u1'), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.where(~bad); lut = np.zeros(lab.max() + 1, 'i4'); lut[lab[ys, xs]] = np.arange(len(ys)); n = lut[lab]; o = pick(bad, {k: v[ys[n], xs[n]] for k, v in o.items() if k != 'cam'}, o)
    return o
# ---------------------------------------------------------------- things drawn on the page
def over(im, layer): a = layer[..., 3:].astype('f4') / 255; im[:] = im * (1 - a) + layer[..., :3].astype('f4') / 255 * a
def letters(txt, size, fill=('ffe04a', 'ff5a1a'), rot=0, shear=0, pop=1., extrude=10, edge='0a0522', drip=0, seed=1):
    f = ImageFont.truetype(FONT, int(size * pop)); b = f.getbbox(txt); p = int(size * .55); w, h = b[2] - b[0] + 2 * p, b[3] - b[1] + 2 * p + int(drip * size); M = Image.new('L', (w, h)); ImageDraw.Draw(M).text((p - b[0], p - b[1]), txt, 255, font=f); m = np.array(M).astype('f4') / 255
    if drip:
        r = np.random.default_rng(seed); low = np.where(m > .5, np.arange(h)[:, None], 0).max(0)
        for x in range(4, w - 4):
            if low[x] and r.random() < .055:
                l = int(r.random() ** 2 * drip * size); e = int(size * r.uniform(.012, .028)) + 1; m[low[x] - 6:low[x] + l, max(0, x - e):x + e] = 1; cv2.circle(m, (x, min(h - 2, low[x] + l)), int(e * 1.45), 1, -1)
    s = max(2, int(size * .055)); K = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * s + 1,) * 2); o = cv2.dilate(m, K); ex = o.copy()
    for i in range(1, extrude + 1): ex = np.maximum(ex, np.roll(np.roll(o, i, 1), i, 0))
    y, x = np.mgrid[0:h, 0:w].astype('f4'); g = np.clip((y - p) / (h - 2 * p - drip * size + 1), 0, 1); dot = .5 - .25 * (np.cos((x + y) * .62) + np.cos((x - y) * .62)); c = np.where((dot < g * 1.3 - .15)[..., None], hexc(fill[1]), hexc(fill[0])); inner = cv2.erode(m, np.ones((3, 3))); hl = np.clip(inner - np.roll(np.roll(inner, max(2, s // 2), 0), max(2, s // 2), 1), 0, 1)[..., None]; c = c * (1 - hl * .8) + hl * .8; L = np.zeros((h, w, 4), 'f4'); L[..., :3] = hexc(edge); L[..., :3] = L[..., :3] * (1 - m[..., None]) + c * m[..., None]; L[..., 3] = ex; return L, rot, shear
def stamp(im, L3, cx, cy, scale=1., alpha=1., behind=None):
    L, rot, sh = L3; h, w = L.shape[:2]; a = math.radians(rot); c, s = math.cos(a) * scale, math.sin(a) * scale; A = np.array([[c, s + sh * c, 0], [-s, c - sh * s, 0]]); A[:, 2] = np.array([cx, cy]) - A[:, :2] @ [w / 2, h / 2]; pm = L.copy(); pm[..., :3] *= pm[..., 3:]; T = cv2.warpAffine(pm, A, (W, H), flags=cv2.INTER_AREA if scale < .7 else cv2.INTER_LINEAR); 
    if behind is not None: T = T * behind[..., None]
    im[:] = im * (1 - T[..., 3:] * alpha) + T[..., :3] * alpha
def caption(im, txt, x, y, age, rotten=False):
    k = min(1, age * 7); f = ImageFont.truetype(FONT, 40); b = f.getbbox(txt); w, h = b[2] - b[0] + 44, 66; x0, y0 = int(x - (1 - k) * 60), int(y); q = np.array([[x0, y0], [x0 + w, y0 - 5], [x0 + w - 4, y0 + h], [x0 + 3, y0 + h + 4]]); c1 = np.ascontiguousarray(im); cv2.fillConvexPoly(c1, q + 9, (.04, .02, .13), cv2.LINE_AA); cv2.fillConvexPoly(c1, q, tuple(map(float, hexc('ffd84a' if not rotten else 'c9d48a'))), cv2.LINE_AA); cv2.polylines(c1, [q], True, (.04, .02, .13), 5, cv2.LINE_AA)
    P = Image.new('L', (w, h)); ImageDraw.Draw(P).text((22 - b[0], (h - (b[3] - b[1])) // 2 - b[1]), txt, 255, font=f); m = np.array(P).astype('f4')[..., None] / 255; X = max(0, x0); sub = c1[y0:y0 + h, X:X + w]; sub[:] = sub * (1 - m[:sub.shape[0], :sub.shape[1]]) + np.array([.04, .02, .13]) * m[:sub.shape[0], :sub.shape[1]]; im[:] = c1
def glints(im, q, t, amount):
    lum = q['rgb'].astype('f4').max(-1); s = 4; m = (cv2.resize(lum, (W // s, H // s), interpolation=cv2.INTER_AREA) * 9 > 5.5).astype('u1'); n, _, st, ce = cv2.connectedComponentsWithStats(m); o = np.argsort(-st[1:, 4])[:46] + 1
    for i in o:
        a = st[i, 4]
        if a < 2 or a > 2600: continue
        x, y = ce[i] * s; ph = math.sin(t * 8 + x * .013 + y * .021); r = (16 + 7.0 * math.sqrt(a)) * (.55 + .45 * ph) * amount; r = min(r, 105)
        if r < 9: continue
        for k, l in ((0, 1), (1, .72)):
            pts = np.array([[x + (r * l if j % 2 == 0 else r * .09) * math.cos(j * math.pi / 4 + .18), y + (r * l if j % 2 == 0 else r * .09) * math.sin(j * math.pi / 4 + .18)] for j in range(8)]); pts = (pts - [x, y]) * (1 if k == 0 else .55) + [x, y]; cv2.fillConvexPoly if 0 else cv2.fillPoly(im, [(pts * 16).astype('i4')], (1., .93, .55) if k == 0 else (1., 1., .95), cv2.LINE_AA, 4)
rngp = np.random.default_rng(12); PB = rngp.random((900, 3)); PV = rngp.normal(0, 1, (900, 3)); PS = rngp.random(900)
def flakes(im, q, t, kind, n):
    """Gold leaf in the air over the bright city; over the other one the same specks are flies."""
    cam = q['cam']; box = np.array([26, 26, 9.]); two = math.floor(t * 12) / 12; p = PB[:n] * box + (np.array([.5, .2, -.42]) * t + .35 * np.sin(t * (1 + PS[:n, None]) + PV[:n]) if kind == 'gold' else .5 * np.sin(two * (5 + 4 * PS[:n, None]) + PV[:n] * 5) + .10 * np.sin(two * 41 + PV[:n] * 9)); c = cam[:3] - [box[0] / 2, box[1] / 2, 2.2]; P = c + (p - c) % box; x, y, z = project(cam, P); ok = (z > (.35 if kind == 'gold' else 1.3)) & (x > 0) & (y > 0) & (x < W - 1) & (y < H - 1); f = cam[6] / 36 * W
    for i in np.argsort(-z):
        if not ok[i]: continue
        if q['z'][int(y[i]), int(x[i])] < z[i]: continue
        r = f / z[i] * (.020 if kind == 'gold' else .022) * (.6 + PS[i])
        if r < 1.0: continue
        r = min(r, 34 if kind == 'gold' else 15); a = t * (2 + 3 * PS[i]) + i
        if kind == 'gold': w = abs(math.cos(t * (3 + 4 * PS[i]) + i)); pts = np.array([[-1, -.7 * w], [.8, -1 * w], [1, .6 * w], [-.7, 1 * w]]) * r; R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]); pts = ((pts @ R.T + [x[i], y[i]]) * 16).astype('i4'); cv2.fillPoly(im, [pts], (1., .95, .66) if w > .62 else (1., .70, .10) if w > .25 else (.75, .32, .06), cv2.LINE_AA, 4); (r > 5) and cv2.polylines(im, [pts], True, (.14, .04, .20), 1 + int(r > 14), cv2.LINE_AA, 4)
        else: X, Y = int(x[i]), int(y[i]); fl = .5 + .5 * (int(t * 24 + i) % 2); [cv2.ellipse(im, (int(X + sd * r * .8), int(Y - r * .5)), (max(1, int(r * .95)), max(1, int(r * .4 * fl))), sd * 35, 0, 360, (.80, .90, .62), -1, cv2.LINE_AA) for sd in (-1, 1)]; cv2.ellipse(im, (X, Y), (max(1, int(r)), max(1, int(r * .62))), math.degrees(a), 0, 360, (.03, .01, .04), -1, cv2.LINE_AA)
def speed(im, amt, seed, cx=W / 2, cy=H / 2, ang=None, col=(.04, .02, .13)):
    r = np.random.default_rng(seed); n = int(90 * amt)
    for i in range(n):
        w = r.uniform(2, 13) * amt; 
        if ang is None: a = r.uniform(0, 2 * math.pi); r0 = r.uniform(.42, .8) * W * (1.05 - .45 * amt); d = np.array([math.cos(a), math.sin(a)]); p = np.array([cx, cy]) + d * r0; e = np.array([cx, cy]) + d * W * 1.2; nn = np.array([-d[1], d[0]]) * w; pts = [p, e + nn, e - nn]
        else: d = np.array([math.cos(ang), math.sin(ang)]); nn = np.array([-d[1], d[0]]); p = np.array([W / 2, H / 2]) + nn * r.uniform(-1, 1) * H * .62 + d * r.uniform(-.9, .2) * W; pts = [p, p + d * r.uniform(.4, 1.3) * W + nn * w, p + d * r.uniform(.4, 1.3) * W - nn * w]
        cv2.fillPoly(im, [(np.array(pts) * 16).astype('i4')], col if i % 3 else (1., .95, .8), cv2.LINE_AA, 4)
def lids(im, open_, seed, soft=False):
    if open_ >= 1: return
    if soft:                                                                                       # real eyelids: no line, only a dark edge out of focus
        u = (GX / W - .5) * 2; o = open_ ** .8; m = np.clip((np.abs((GY / H - .5) * 2) - (o * 1.75 * (1 - .42 * u * u) - .16 * (1 - open_) - .04)) / (.10 + .22 * open_) + .5, 0, 1); m = (m * m * (3 - 2 * m))[..., None]; im[:] = im * (1 - m) + np.array([.016, .007, .010], 'f4') * m; return m
    u = (GX / W - .5) * 2; c = .02 + (1 - u ** 2) * open_ * 1.35 - (1 - open_) * .02 * u ** 2; v = (GY / H - .47) * 2; j = np.interp(GX[0], np.linspace(0, W, 90), np.random.default_rng(seed).uniform(-.02, .05, 90)).astype('f4') * min(1, open_ * 3); m = np.clip((np.abs(v) - c - j) * 90, 0, 1)[..., None]; e = np.clip(1 - np.abs(np.abs(v) - c - .03) * 34, 0, 1)[..., None] * min(1, open_ * 4); im[:] = im * (1 - m) + np.array([.035, .0, .03], 'f4') * m; im[:] = im * (1 - e * .7) + np.array([.62, .04, .12], 'f4') * e * .7; return m
def smear(im, px, ang):
    if px < 6: return im
    n = int(px) | 1; k = np.zeros((n, n), 'f4'); c = n // 2; d = np.array([math.cos(ang), math.sin(ang)]) * c; cv2.line(k, (int(c - d[0]), int(c - d[1])), (int(c + d[0]), int(c + d[1])), 1, 1); return cv2.filter2D(im, -1, k / k.sum())
def panel(im, other, pts, age):
    k = min(1, age * 9); p = np.array(pts, float); c = p.mean(0); p = c + (p - c) * (.6 + .4 * k + .05 * math.sin(age * 30) * math.exp(-age * 9)); m = np.zeros((H, W), 'f4'); o = np.zeros((H, W), 'f4'); cv2.fillPoly(o, [((c + (p - c) * 1.0 + 12) * 16).astype('i4')], 1, cv2.LINE_AA, 4); im *= (1 - o * .8)[..., None]; q = (p * 16).astype('i4'); cv2.fillPoly(m, [q], 1, cv2.LINE_AA, 4); im[:] = im * (1 - m[..., None]) + other * m[..., None]; cv2.polylines(im, [q], True, (.98, .95, .86), 15, cv2.LINE_AA, 4); cv2.polylines(im, [q], True, (.04, .01, .08), 4, cv2.LINE_AA, 4)
# ---------------------------------------------------------------- the acts
TRUTH = {'crack': [(4.35, 5.35, [(90, 110), (690, 60), (640, 930), (40, 880)]), (4.6, 5.35, [(1240, 90), (1840, 150), (1790, 560), (1180, 520)])]}
# The slips. (from, to, how): full, torn strips, or an eye-shaped hole. Never more than three in a second: faster flicker can hurt people.
FLASH = shots.FLASH
LOAD = {'calm': ([0, 9], [0, 0]), 'wake': ([0, 1.5, 3.9], [.42, .14, .0]), 'dusk': ([0, 5.5, 7.5, 9.5], [0, 0, .12, .30]), 'hand': ([0, 1, 2.4, 3.5, 3.7, 5.5], [.30, .50, .75, .55, .05, .03]), 'gilt': ([0, 1.4, 3, 4, 5], [.03, .16, .45, .75, .95]), 'crack': ([0, 1, 3, 5, 6.35, 6.6, 9.6, 10.6], [.8, .45, .7, .9, 1, .0, .08, .9]), 'rot': ([0, 1.5, 4, 8, 10.5, 12.5, 14], [1, .35, .25, .4, .8, 1, 1]), 'gilt2': ([0, 1.0, 2.6, 4.7, 4.8, 6], [0, 0, .0, .15, .8, 1])}      # how much is coming in
PLAIN = {'calm': [(0, 99)], 'wake': [(0, 99)], 'dusk': [(0, 99)], 'hand': [(0, 86 / 24)], 'gilt2': [(0, 99)]}; RICH = {'calm': ([0, 9], [0, 0]), 'wake': ([0, 2.6], [.35, 0]), 'dusk': ([0, 4.5, 9.5], [0, .12, .80]), 'hand': ([0, 2, 9], [.80, 1, 1]), 'gilt2': ([0, 3.4, 4.7], [0, .1, .5])}      # when the city is itself; how rich its dusk has become
MURMUR = ['LOOK UP', 'IT SEES YOU', 'KEEP WALKING', 'SMILE', 'DO NOT BLINK', 'BUY SOMETHING', 'WHO IS UNDER HERE', 'IT IS AWAKE', 'NICE COAT', 'MIND THE GAP', 'DEEPER', 'YOU ARE LATE', 'WE NEVER LEFT', 'IT PAYS FOR EVERYTHING']
def murmurs(im, t, amt):
    two = int(t * 5); g = np.random.default_rng(two + 77); g0 = two * 5; put = []
    for i in range(int(amt * 11)):
        for _ in range(12):                                                                        # never one on top of another
            a = g.uniform(0, 6.28); x, y = W / 2 + math.cos(a) * W * g.uniform(.27, .44), H / 2 + math.sin(a) * H * g.uniform(.28, .44); sz = int(g.uniform(24, 74))
            if all(abs(x - p) > (sz + r) * 3.0 or abs(y - q) > (sz + r) * 1.15 for p, q, r in put): break
        else: continue
        put.append((x, y, sz)); stamp(im, letters(MURMUR[(i + int(g0)) % len(MURMUR)], sz, ('f6f0c0', 'c8ff5a') if i % 3 else ('ff5a6a', 'b0102a'), rot=g.uniform(-38, 38), extrude=2), x, y, 1, .88)
def torn(t, seed, kind):
    g = np.random.default_rng(seed)
    if kind == 'eye': u = (GX / W - .5) * 2; k = min(1, t * 9); return np.abs(GY / H - .5) * 2 < (1 - np.clip(np.abs(u) / .92, 0, 1) ** 2) * .86 * k
    m = np.zeros((H, W), bool); j = np.cumsum(g.normal(0, 5, W)); j -= np.linspace(0, j[-1], W)
    for _ in range(int(3 + 4 * g.random())): y = g.uniform(0, H); h = g.uniform(30, 190); s = g.uniform(-.22, .22); m |= np.abs(GY - y - (GX - W / 2) * s - j) < h * (.55 + .45 * np.sin(GX / 170 + y))
    return m
VIS = os.environ.get('VISION', '')
SEEN = {'hand': [(1.08, 1.62, [8, 9, 10, 11, 12, 13, 13]), (1.70, 2.10, [14, 15, 16, 17, 17]), (2.10, 4.10, [0, 1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 15, 16, 17, 19, 19, 20, 20, 21, 21, 22, 22])], 'rot': [(12.92, 14.1, [26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39])], 'wake': [(0, .92, [39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 48])], 'crack': [(.85, .98, [24]), (5.42, 5.62, [22, 25])], 'gilt': [(.80, 1.10, [12, 17, 18, 21])]}      # pictures from vision.py, each held for two frames
def no_lamp(im, pic):
    """a studio lamp in the water: any large flat white is painted out"""
    if 8 <= pic <= 25: return im
    n, lab, st, _ = cv2.connectedComponentsWithStats((im.min(-1) > 120).astype('u1')); big = [i for i in range(1, n) if st[i, 4] > 3500]
    if not big: return im
    m = np.isin(lab, big).astype('u1'); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((25, 25), 'u1')); m = cv2.GaussianBlur(cv2.dilate(m, np.ones((21, 21), 'u1')).astype('f4'), (0, 0), 5)[..., None]; return (im * (1 - m) + np.array([22, 8, 12]) * m).astype('u1')
def vision(act, t, two, grain=None):
    """the one behind the eyelids, printed: her light, our paper"""
    for a, b, L in SEEN.get(act, []):
        if a <= t < b and VIS:
            pic = L[min(len(L) - 1, int((t - a) * 12 + 1e-6))]; im = cv2.imread(f'{VIS}/{pic:04d}.png')
            if im is None: return None
            im = no_lamp(im, pic); u_ = ((t - a) * 12) % 1; q_ = L[max(0, min(len(L) - 1, int((t - a) * 12 + 1e-6)) - 1)]
            if u_ < .49 and q_ != pic and act != 'crack': im = cv2.addWeighted(im, .5, no_lamp(cv2.imread(f'{VIS}/{q_:04d}.png'), q_), .5, 0)      # they melt into one another, they do not flash
            im = im[..., ::-1].astype('f4') / 255; j = [math.sin(t * 17 + 1) + .5 * math.sin(t * 29), math.sin(t * 19 + 4) + .5 * math.sin(t * 31), math.sin(t * 13)]; im = cv2.warpAffine(im, cv2.getRotationMatrix2D((W / 2 + j[0] * 9, H / 2 + j[1] * 9), j[2] * .7, 1.05), (W, H), borderMode=cv2.BORDER_REPLICATE); y = im.max(-1)
            g = cv2.resize(cv2.GaussianBlur(cv2.resize(np.clip(im - .52, 0, 1), (W // 8, H // 8), interpolation=cv2.INTER_AREA), (0, 0), 12), (W, H)); im = im ** .92 * 1.12 + g * np.array([1.0, .62, .30]) * 1.3; yy, xx = np.mgrid[0:H, 0:W]; d = .5 - .25 * (np.cos((xx * .79 + yy * .61) * .74) + np.cos((yy * .79 - xx * .61) * .74)); k = np.clip(1 - np.abs(y - .42) * 3.2, 0, 1) * .30; im = im * (1 - k * (d > .55))[..., None] if False else im * (1 - k * np.clip((d - .5) * 4, 0, 1))[..., None]
            s_ = 5; return np.ascontiguousarray(np.clip(np.stack([np.pad(im[..., 0], ((0, 0), (s_, 0)), 'edge')[:, :W], im[..., 1], np.pad(im[..., 2], ((0, 0), (0, s_)), 'edge')[:, s_:]], -1), 0, 1).astype('f4'))
    return None
def smooth(t, a, b): x = min(1, max(0, (t - a) / (b - a))); return x * x * (3 - 2 * x)
def under_lids(im, vi):
    """No black behind the eyes: what the street leaves on the retina, violet, out of focus, and she stands in it"""
    s = cv2.GaussianBlur(cv2.resize(np.clip(im, 0, 1).astype('f4'), (W // 16, H // 16), interpolation=cv2.INTER_AREA), (0, 0), 9); s = cv2.resize(s, (W, H), interpolation=cv2.INTER_CUBIC); l = s.mean(-1, keepdims=True); bg = (l * .6 + s * .4) * np.array([.42, .20, .62], 'f4') + np.array([.045, .018, .075], 'f4'); v = cv2.GaussianBlur(vi.max(-1), (0, 0), 1.2); d = (1 - np.clip((v - .05) / .30, 0, 1))[..., None] ** 1.5; r = np.hypot((GX - W / 2) / W, (GY - H / 2) / H)[..., None]; return 1 - (1 - np.clip(vi, 0, 1)) * (1 - np.clip(bg, 0, .6) * d * (.92 - .75 * r))
def through(im, vi, k, t):
    """From one to the other by its lights: the brightest things turn to gold first, and the rest follows from there. k 0..1"""
    if k <= 0: return im
    if k >= 1: return vi
    l = cv2.GaussianBlur(cv2.resize(np.clip(im, 0, 1).astype('f4'), (W // 4, H // 4), interpolation=cv2.INTER_AREA) @ np.array([.4, .45, .15], 'f4'), (0, 0), 7); a, b = np.percentile(l, (3, 97)); l = np.clip((l - a) / (b - a + 1e-3), 0, 1); y, x = np.mgrid[0:H // 4, 0:W // 4].astype('f4'); n = ink.field(np.stack([x * .012, y * .012, np.full_like(x, t * .7)], -1), np.ones(l.shape, bool), 1., 4, 21., np.zeros(l.shape, 'f4')); key = .62 * l + .38 * np.clip((n - .3) * 2.4, 0, 1); m = np.clip((key - (1 - k * 1.42)) / .42, 0, 1); m = m * m * (3 - 2 * m); m = cv2.resize(cv2.GaussianBlur(m, (0, 0), 2), (W, H), interpolation=cv2.INTER_CUBIC)[..., None]
    rim = (4 * m * (1 - m)) ** 7 * math.sin(k * math.pi) * .8; o = im * (1 - m) + vi * m; hi = np.clip(vi - .35, 0, 1) * (1 - m) * k * .9; return np.ascontiguousarray((1 - (1 - np.clip(o, 0, 1)) * (1 - np.clip(rim * np.array([1, .66, .24], 'f4') + hi, 0, 1))).astype('f4'))
def make(act, f, P, PN, PM, work, mats, cam_all, cache):
    t = f / 24; own = any(a <= t < b for a, b in PLAIN.get(act, [])) and not any(a <= t < b and k == 'full' for a, b, k in FLASH.get(act, [])) and os.path.exists(f'{work}/{act}_n/{f:04d}.npz'); s = f if own else f - f % 2; O_ = shots.CUT if act == 'gilt' else 0; src = lambda tag, n, mir=False: cache.setdefault((tag, n), ink.load(f'{work}/{act}{tag}/{n + O_:04d}.npz', mir)); after = lambda tag, mir=False: (lambda: src(tag, s + 2, mir)) if os.path.exists(f'{work}/{act}{tag}/{s + 2 + O_:04d}.npz') else None; fetch = lambda tag: view(src(tag, s), cam_all[f], after(tag)) if f != s else src(tag, s)
    hb = beat(t) if act == 'rot' else 0; plain = any(a <= t < b for a, b in PLAIN.get(act, [])) and os.path.exists(f'{work}/{act}_n/{s + O_:04d}.npz'); off = shots.CUT if act == 'gilt' else 0; rich = float(np.interp(t, *RICH[act])) if act in RICH else 1.
    look = dict(act='gilt', pal='gilt', expo=9, rot=0.); under = dict(act='rot', pal='rot', expo=4.6, rot=1., heart=.4)
    if act == 'crack': look['rot'] = float(np.interp(t, [0, 2.5, 5, 7, 9, 10.6], [.24, .33, .41, .43, .50, .95]))
    if act == 'rot': look = dict(under, heart=hb)
    q = fetch('_n' if plain else '_f'); PG = P; P = PN if plain else P; under['expo'] = 8 if plain else 4.6
    hit = [(a, k) for a, b, k in FLASH.get(act, []) if a <= t < b]; fl = bool(hit) and hit[0][1] == 'full'; load = float(np.interp(t, *LOAD[act])); two = int(t * 12)
    def other(t, heart=.6):                                                               # the same view of the other city
        g = dict(X_.summon(q, act, t), gaze=(X_.SUN[act] + 1.5 * math.sin(t * 5), 17 if act in ('gilt', 'gilt2') else 27, 13 if act != 'crack' else 11, float(np.clip(abs(((t * .31 + .3) % 1) - .0) * 14, .1, 1)))); o, x = P(g, t, **dict(under, heart=heart, regi=1 + load)); o = np.ascontiguousarray(o); near = g['obj'] < 4000; dk = np.clip((g['z'] - 9) / 55, 0, 1) * np.clip(1.2 - x['P'][..., 2] / 22, .35, 1) * (g['z'] < 2500) * near; o = np.ascontiguousarray((o * (1 - (.62 if act != 'rot' else .18) * dk[..., None]) + np.array([.05, .0, .07]) * .62 * dk[..., None]).astype('f4')); X_.sigil(o, x['P'], g['z'], P.cls['ground'][q['mat'].astype('i4')] & near, act, t, .75 + .25 * math.sin(t * 9)); X_.windows(o, dict(g, z=np.where(near, g['z'], 0)), P.cls['glaze'], t, .62); flakes(o, g, t, 'fly', 420) if q['cam'][2] > .6 else None; return o, x
    
    def plainly(q, t=t, rich=rich):
        w = (q['cam'][:3] + rays(q['cam'], GX, GY) * np.minimum(q['z'], 5000)[..., None]).astype('f4'); im = dusk.look(P, q, t, rich, float(np.interp(q['cam'][2], [-1.3, .9], [3.4, 6.2])), taint=float(np.interp(t, [.6, 2.4], [1, 0])) if act == 'wake' else 0.); x = dict(P=w)
        if act == 'wake' and t < 1.75:                                                             # and one more thing, closing in each palm
            im = np.ascontiguousarray(im)
            for o_ in (951, 949):
                m = cv2.resize((q['obj'] == o_).astype('u1'), (W // 4, H // 4), interpolation=cv2.INTER_NEAREST); m[[0, -1]] = 0; m[:, [0, -1]] = 0
                if m.sum() < 400: continue
                dt = cv2.distanceTransform(m, cv2.DIST_L2, 5); _, r_, _, (px, py) = cv2.minMaxLoc(dt); X_.almond(im, px * 4, py * 4, r_ * 4 * .66, r_ * 4 * .40, (0, -.2), float(np.interp(t, [1.05, 1.2, 1.3, 1.7], [1, .25, .55, .02])), np.ones((H, W), bool))
        return im, x
    def calmly(q):                                                                             # and the pictures before and after it, laid over it
        if not own: return plainly(q)
        def seen(n):
            u = n / 24
            if n < 0 or n >= len(cam_all) or not any(a <= u < b for a, b in PLAIN[act]) or any(a <= u < b and k == 'full' for a, b, k in FLASH.get(act, [])) or not os.path.exists(f'{work}/{act}_n/{n:04d}.npz'): return None
            if ('look', n) not in cache: b = src('_n', n); cache[('look', n)] = (b, plainly(b, u, float(np.interp(u, *RICH[act])))[0].astype('f4'))
            return cache[('look', n)]
        me_ = seen(f); w = (q['cam'][:3] + rays(q['cam'], GX, GY) * np.minimum(q['z'], 5000)[..., None]).astype('f4'); return steady.steady(q, me_[1], [(*o, k) for n, k in ((f - 1, 1.), (f + 1, 1.), (f - 2, .8), (f + 2, .8)) for o in [seen(n)] if o], rays, project, GX, GY), dict(P=w)
    bright = act != 'rot' and not fl; im, x = other(t, heart=hb if act == 'rot' else .6) if act == 'rot' or fl else calmly(q) if plain else P(q, t, **dict(look, regi=1 + load * 1.6)); im = np.ascontiguousarray(im)
    if plain and act == 'dusk' and (5.02 < t < 5.2 or 6.92 < t < 7.08): X_.windows(im, q, P.cls['glaze'], t * .6, .03)
    if bright and not plain and load > .2 and not (act == 'crack' and t > 6.5): X_.windows(im, q, P.cls['glaze'], t, .06 + load * .34)
    if act == 'crack' and f >= 150:                                                               # the puddle: another city, the right way down
        m = src('_fm', s, True); mc = cam_all[f] * [1, 1, -1, 1, -1, -1, 1, 1] - [0, 0, .22, 0, 0, 0, 0, 0]; m = view(m, mc, after('_fm', True)) if f != s else m; m = dict(X_.summon(m, act, t), gaze=(math.degrees(math.atan2(-593.45 - mc[1], 418.17 - mc[0])), math.degrees(math.atan2(-mc[2], math.hypot(418.17 - mc[0], -593.45 - mc[1]))), 8.5, float(np.interp(t, [7.6, 8.3], [.05, 1])))); mi, _ = PM(m, t, **dict(under, heart=beat(t))); mi = np.ascontiguousarray(mi); X_.windows(mi, dict(m, z=np.where(m['obj'] < 4000, m['z'], 0)), PM.cls['glaze'], t, .7); mi = mi[::-1]
        w = x['P']; g = np.array(P.names + [''], object); ground = P.cls['ground'][q['mat'].astype('i4')] & (w[..., 2] < .05); dx, dy = w[..., 0] - shots.PUD[0] + .12, w[..., 1] - shots.PUD[1] - .42; an = np.arctan2(dy, dx); rr = np.hypot(dx / 1.25, dy / .92); wob = .13 * np.sin(an * 3 + 1) + .07 * np.sin(an * 5 + 2.2) + .04 * np.sin(an * 9 + t); grow = float(np.interp(t, [6.2, 7.3, 9.3, 10.2, 10.5], [.35, .74, .92, 1.6, 9])); d = rr - grow * (1 + wob); mask = np.clip(-d * 60, 0, 1) * ground; far = np.hypot(dx, dy); rip = sum(np.sin((far - (t - a) * 1.1) * 34) * np.exp(-((far - (t - a) * 1.1) / .13) ** 2) * math.exp(-(t - a) * 1.0) for a in (6.6, 7.5, 8.35, 9.1, 9.8) if t > a); rip = np.zeros_like(far) + rip; amp = 26 * np.clip(1.6 / np.maximum(q['z'], .3), .3, 3); r2 = cv2.remap(mi.copy(), (GX + rip * amp * dx / (far + .1)).astype('f4'), (GY + rip * amp * .8).astype('f4'), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        ring = np.clip((rip - .45) * 5, 0, 1)[..., None] * .75; r2 = r2 * (1 - ring) + np.array([.93, 1, .72], 'f4') * ring; im = im * (1 - mask[..., None]) + r2 * mask[..., None]; e = np.clip(1.15 - np.abs(d) * 30, 0, 1) * ground; im = im * (1 - e[..., None]) + np.array([.04, .02, .13], 'f4') * e[..., None]; e = np.clip(1.1 - np.abs(d + .055) * 55, 0, 1) * ground; im = im * (1 - e[..., None] * .9) + np.array([1, .95, .75], 'f4') * e[..., None] * .9
    im = np.ascontiguousarray(im.astype('f4'))
    pan = TRUTH.get(act, []); live = [(a, b, p) for a, b, p in pan if a <= t < b]
    if bright and not plain: glints(im, q, t, 1.0 if act != 'crack' else .8)
    if q['cam'][2] > .6: bright and not plain and flakes(im, q, t, 'gold', 620)
    if act == 'rot': im = np.ascontiguousarray(bleed(im, t))
    if live:
        o, _ = other(t); [panel(im, o, p, t - a) for a, b, p in live]
    if hit and not fl:                                                                             # a tear in the page
        o, _ = other(t); vi = vision(act, t, two); o = o if vi is None else under_lids(im, vi); m = torn(t - hit[0][0], two // 2 + 5, hit[0][1]).astype('f4'); m = cv2.GaussianBlur(m, (0, 0), .8); rim = np.clip(cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (23, 23))) - m, 0, 1)[..., None]; im = im * (1 - rim) + np.array([.98, .95, .86], 'f4') * rim; im = np.ascontiguousarray((im * (1 - m[..., None]) + o * m[..., None]).astype('f4'))
    if act in ('hand', 'gilt') and not plain and not fl:
        k = float(np.interp(t, [3.7, 4.3, 4.9, 5.5], [2.2, 1.6, 1.0, .5])) if act == 'hand' else float(np.interp(t, [0, 2.5, 5], [.5, .3, .6])); l = q['rgb'].astype('f4') * 9; m_ = l.max(-1, keepdims=True); G_ = dusk.glare(np.clip(l * np.clip(m_ - 1, 0, 3) / (m_ + 1e-4), 0, 3) * np.array([1, .78, .45], 'f4'), .30 * k, t); im = np.ascontiguousarray((1 - (1 - im) * np.exp(-G_)).astype('f4'))
    if plain and load > .05:
        f_ = load * (.5 + .5 * math.sin(t * 4.1)) * 9; im = cv2.GaussianBlur(im, (0, 0), f_) if f_ > .6 else im; z_ = 1 + .05 * load * (1 + math.sin(t * 2.7)); M = cv2.getRotationMatrix2D((W / 2, H / 2), 5.5 * load * math.sin(t * 2.1), z_ + .10 * load); im = cv2.warpAffine(im, M, (W, H), borderMode=cv2.BORDER_REFLECT); im = np.ascontiguousarray(im)
    if load > .02:                                                                                 # too much of everything
        im = X_.warp(im, t, .55 * load ** 1.3 * (1.5 if fl else 1)); e = 42 * load ** 1.5 * (.6 + .4 * math.sin(t * 7.3))
        if e > 3: g1, g2 = [cv2.warpAffine(im, np.float32([[1.0 + .03 * load, 0, s_ * e - .015 * load * W], [0, 1 + .03 * load, -.015 * load * H]]), (W, H), borderMode=cv2.BORDER_REFLECT) for s_ in (-1, 1)]; k = .34 * load; im = im * (1 - k) + k * np.stack([g1[..., 0], im[..., 1] * .5 + g1[..., 1] * .25 + g2[..., 1] * .25, g2[..., 2]], -1)
        im = np.ascontiguousarray(im.astype('f4')); load > .25 and not plain and murmurs(im, t, (load - .15) * (1.15 if act != 'rot' else .6)); r_ = np.hypot((GX - W / 2) / W, (GY - H / 2) / H) * 2; im = im * (1 - np.clip((r_ - .95 + .28 * load * (1 + .5 * beat(t))) * 1.3, 0, 1) * min(1, load * 1.1))[..., None]; im = np.ascontiguousarray(im.astype('f4'))
    if act != 'rot' or t > .3:                                                                     # quick turns: smear and speed lines
        i = min(f, len(cam_all) - 2); dv = np.abs(cam_all[i + 1, 3:6] - cam_all[i, 3:6]); w = float(dv[0] * 57.3); go = np.clip((w - 3.0) / 6, 0, 1)
        if go > 0: im = np.ascontiguousarray(smear(im, 90 * go, cam_all[i, 5])); plain or speed(im, go * .8, two, ang=float(cam_all[i, 5]))
    T = lambda a, b: a <= t < b; j = np.random.default_rng(two); shake = j.uniform(-5, 5, 2); pop = lambda a: 1 + .5 * math.exp(-(t - a) * 14) * math.cos((t - a) * 30)
    if act == 'dusk':
        lids(im, min(1, t * 1.6) if t < .8 else float(np.interp(t, [7.96, 8.15, 8.21, 8.48], [1, .04, .04, 1])), two, True)
        if T(1.5, 3.5): caption(im, 'HOW DID I GET DOWN HERE?', 70, 940, t - 1.5)
        if T(6.4, 8.0): caption(im, 'WHY IS EVERYONE LOOKING AT ME?', 70, 940, t - 6.4)
    if act == 'calm':
        if t < 1.3: im = np.ascontiguousarray((im * min(1, max(0, t - .1) / 1.2) ** 1.5).astype('f4'))
        lids(im, 1 - smooth(t, 5.05, 5.44), two, True)
        if T(1.5, 4.3): caption(im, 'LONDON. NEARLY NIGHT. EVERYTHING IS FINE.', 70, 70, t - 1.5)
    if act == 'wake':
        vi = vision(act, t, two)
        if vi is not None: im = through(im, under_lids(im, vi).astype('f4'), 1 - smooth(t, .12, .90), t)
        lids(im, float(np.interp(t, [.90, 1.02, 1.10, 1.32], [1, .42, .48, 1])), two, True)
        if T(2.0, 3.8): caption(im, 'THERE. ALL CLEAN.', 70, 940, t - 2.0)
    if act == 'hand':
        if T(.35, 1.9): caption(im, 'JUST TIRED. JUST THE LIGHTS.', 70, 940, t - .35)
        vi = vision(act, t, two)
        if vi is not None and t < 2.10:                                                            # twice she is there in the lamps, and is not
            e = max(math.sin(math.pi * min(1, max(0, (t - 1.08) / .54))) ** 2 * .72, math.sin(math.pi * min(1, max(0, (t - 1.70) / .46))) ** 2 * .9 if t > 1.70 else 0); im = np.ascontiguousarray((1 - (1 - np.clip(im, 0, 1) * (1 - .42 * e)) * (1 - np.clip(vi * 1.15 - .05, 0, 1) * e)).astype('f4'))
        elif vi is not None:
            c = np.stack([GX * .004, GY * .004, np.full((H, W), t * 1.4)], -1).astype('f4'); n = ink.field(c, np.ones((H, W), bool), 1., 4, 9., np.zeros((H, W), 'f4')); r = np.hypot((GX - W / 2) / H, (GY - H * .47) / H); w = np.clip(1 - np.abs(((r * 3.2 - t * 1.1 + n * 1.6) % 1) - .5) * 5, 0, 1) * np.clip(1.15 - r, 0, 1); col = np.where((n > .52)[..., None], hexc('7a2ab0'), np.where((n > .44)[..., None], hexc('d88a1a'), hexc('1f7a5a'))); ph = float(np.interp(t, [2.2, 2.6, 3.1, 3.5, 3.9], [0, .55, .10, .12, .4])); vi = under_lids(im, vi); vi = (1 - (1 - vi) * (1 - col * (w * ph)[..., None])).astype('f4')          # and colours that are only in the eye
            k = smooth(t, 2.10, 2.80) * (1 - smooth(t, 3.60, 4.08)); im = through(im, vi, k, t)
        if not plain and 3.9 < t < 4.7: speed(im, .8 * math.sin((t - 3.9) / .8 * math.pi), two)
    if act == 'gilt':
        if T(.10, 1.6): caption(im, 'I.  THE SHINE', 70, 70, t - .10)
        if T(.35, 1.1): stamp(im, letters('VRRRROOOM', 170, ('ffe04a', 'e01022'), rot=7, shear=-.25, extrude=16), 760 + (t - .35) * 420, 330 + shake[1], pop(.35))
        if T(1.12, 1.72): stamp(im, letters('HOOOONK', 230, ('fff6d0', 'ff2a1a'), rot=-6, shear=.2, extrude=18), 900 + shake[0] * 2, 640 + shake[1] * 2, pop(1.12) * (1 + (t - 1.12) * .9))      # the 390 goes straight through you
        if T(2.05, 3.7): caption(im, 'DID THAT WINDOW JUST BLINK?', 1230, 70, t - 2.05)
    if act == 'crack':
        if T(.5, 2.6): caption(im, 'II.  THE CRACK', 70, 70, t - .5)
        if T(2.0, 3.9): caption(im, 'SHE KEEPS HER FACE ON.', 70, 170, t - 2.0)
        for n, a in enumerate((6.6, 7.5, 8.35, 9.1)):
            if T(a, a + .55): stamp(im, letters('DRIP', 84 + 14 * n, ('c3f06a', '2d8f4a'), rot=-9 + 6 * n), 1450 + 60 * n + shake[0], 330 + 70 * n, pop(a))
        if T(7.7, 9.5): caption(im, 'AND UNDERNEATH?', 70, 70, t - 7.7)
        if t > 9.75: k = min(1, (t - 9.75) / .7); speed(im, .35 + .65 * k, two); 
        if t > 10.38: n = min(1, (t - 10.38) / .16); im = im * (1 - n) + np.array([.93, .98, .62], 'f4') * n
    if act == 'rot':
        if t < .30: n = 1 - t / .30; im = np.ascontiguousarray((im * (1 - n) + np.array([.93, .98, .62]) * n).astype('f4'))
        if t < 1.4: speed(im, .8 * (1 - t / 1.4), two)
        if T(1.5, 3.6): caption(im, 'III.  THE BODY', 70, 70, t - 1.5, True)
        if T(2.2, 4.2): caption(im, 'THIS IS WHAT HOLDS IT UP.', 70, 170, t - 2.2, True)
        h = np.array([*shots.on3(46.5), 11.8]); u, v, d = project(q['cam'], h[None]); per = 60 / 66; n = math.floor(t / per); a = n * per + .05; age = t - a
        if 5.4 < t < 12.2 and d[0] > 1 and 0 <= age < .52: big = np.clip(26 / d[0], .75, 2.0); stamp(im, letters('BA-DUM' if n % 2 else 'THUMP', 150, ('ff4a5a', '8a0a2a'), rot=-10 if n % 2 else 9, extrude=14, edge='0b0309'), np.clip(u[0] + (-1 if n % 2 else 1) * 440 * big + shake[0], 330, W - 330), np.clip(v[0] + 40 + shake[1], 170, H - 200), big * .8 * (1 + .5 * math.exp(-age * 14) * math.cos(age * 30)), alpha=min(1, (.52 - age) * 7))
        if T(9.0, 10.9): caption(im, 'STILL BEATING. STILL HUNGRY.', 1190, 960, t - 9.0, True)
        lids(im, float(np.interp(t, [12.3, 12.45, 12.6, 13.0, 13.55, 14], [1, .45, .85, .8, .62, .6])), two); vi = vision(act, t, two)
        if vi is not None: im = through(im, under_lids(im, vi).astype('f4'), smooth(t, 12.92, 13.62), t)
    if act == 'gilt2':
        if t > 1.2:
            L = letters('GUILT', 430, ('e8c35a', '8a1030'), rot=3, extrude=26, edge='0b0309', drip=.55, seed=5) if fl else letters('GILT', 430, ('fff0b0', 'ffab1a'), rot=3, extrude=26)
            stamp(im, L, W / 2 + (shake[0] * 2 if fl else 0), H * .44 + (60 if fl else 0), pop(1.2))
        if t > 5.80: im = im * max(0, 1 - (t - 5.80) / .10)
    v = 1 - .20 * np.clip(np.hypot((GX - W / 2) / W, (GY - H / 2) / H) * 2 - .75, 0, 1); return np.clip(im * v[..., None], 0, 1)
if __name__ == '__main__':
    p = argparse.ArgumentParser(); [p.add_argument(x) for x in ('act', 'work', 'out')]; [p.add_argument('--' + k, type=int, default=v) for k, v in dict(shard=0, shards=1, to=10 ** 9, every=1).items()]; p.add_argument('--from', type=int, default=0, dest='a'); a = p.parse_args(); cam = shots.path(a.act); m = lambda t: json.load(open(f'{a.work}/{a.act}{t}-mats.json')); P = ink.Press(W, H, m('_f' if os.path.exists(f'{a.work}/{a.act}_f-mats.json') else '_n')); PN = ink.Press(W, H, m('_n')) if os.path.exists(f'{a.work}/{a.act}_n-mats.json') else None; PM = ink.Press(W, H, m('_fm')) if a.act == 'crack' and os.path.exists(f'{a.work}/crack_fm-mats.json') else None; os.makedirs(f'{a.out}/{a.act}', exist_ok=True); cache = {}
    L = list(range(a.a, min(a.to, len(cam)), a.every)); n = math.ceil(len(L) / a.shards)
    for f in L[a.shard * n:(a.shard + 1) * n]:
        o = f'{a.out}/{a.act}/{f:04d}.png'
        if os.path.exists(o) or not any(os.path.exists(f'{a.work}/{a.act}{q}/{f - f % 2 + (shots.CUT if a.act == 'gilt' else 0):04d}.npz') for q in ('_f', '_n')): continue
        cache = {k: v for k, v in cache.items() if k[1] >= f - 3}; im = make(a.act, f, P, PN, PM, a.work, None, cam, cache); cv2.imwrite(o + '.part.png', (im[..., ::-1] * 255 + .5).astype('u1'), [cv2.IMWRITE_PNG_COMPRESSION, 1]); os.rename(o + '.part.png', o)
