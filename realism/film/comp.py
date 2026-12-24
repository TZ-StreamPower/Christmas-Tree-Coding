"""Film, step 4: put every frame together at 24 a second. Usage: comp.py <act> <work dir> <out dir> [--shard i --shards n --from a --to b --every k]
The camera moves on ones, people and cars on twos: in-between frames are the last picture seen from the new eye point, by depth."""
import argparse, json, math, os, numpy as np, cv2; from numba import njit; from PIL import Image, ImageDraw, ImageFont
import ink, shots; from ink import hexc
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
def view(q, cam):
    """q seen from another camera."""
    P = q['cam'][:3] + rays(q['cam'], GX, GY) * np.minimum(q['z'], 5000)[..., None]; x, y, z = project(cam, P); t = splat(q['z'], x.astype('f4'), y.astype('f4'), z.astype('f4'), H, W); hole = t > 1e8; k = np.ones((5, 5), 'u1'); back = cv2.dilate(np.where(hole, 0, t), k); t = np.where(hole, np.where(back > 0, back, 5000), t).astype('f4')
    P = cam[:3] + rays(cam, GX, GY) * t[..., None]; x, y, z = project(q['cam'], P); x, y = x.astype('f4'), y.astype('f4'); lin = lambda im: cv2.remap(im, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); near = lambda im: cv2.remap(im, x, y, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
    return dict(rgb=lin(q['rgb'].astype('f4')), alb=lin(q['alb']), nrm=np.clip(lin(q['nrm'].astype('f4')), -127, 127).astype('i1'), E=lin(q['E']), z=np.where(near(q['z']) > 2500, 1e10, t), mat=near(q['mat']), obj=near(q['obj']), cam=cam)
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
    cam = q['cam']; box = np.array([26, 26, 9.]); two = math.floor(t * 12) / 12; p = PB[:n] * box + (np.array([.5, .2, -.42]) * t + .35 * np.sin(t * (1 + PS[:n, None]) + PV[:n]) if kind == 'gold' else .5 * np.sin(two * (5 + 4 * PS[:n, None]) + PV[:n] * 5) + .10 * np.sin(two * 41 + PV[:n] * 9)); c = cam[:3] - [box[0] / 2, box[1] / 2, 2.2]; P = c + (p - c) % box; x, y, z = project(cam, P); ok = (z > .35) & (x > 0) & (y > 0) & (x < W - 1) & (y < H - 1); f = cam[6] / 36 * W
    for i in np.argsort(-z):
        if not ok[i]: continue
        if q['z'][int(y[i]), int(x[i])] < z[i]: continue
        r = f / z[i] * (.020 if kind == 'gold' else .012) * (.6 + PS[i])
        if r < 1.0: continue
        r = min(r, 34); a = t * (2 + 3 * PS[i]) + i
        if kind == 'gold': w = abs(math.cos(t * (3 + 4 * PS[i]) + i)); pts = np.array([[-1, -.7 * w], [.8, -1 * w], [1, .6 * w], [-.7, 1 * w]]) * r; R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]); pts = ((pts @ R.T + [x[i], y[i]]) * 16).astype('i4'); cv2.fillPoly(im, [pts], (1., .95, .66) if w > .62 else (1., .70, .10) if w > .25 else (.75, .32, .06), cv2.LINE_AA, 4); (r > 5) and cv2.polylines(im, [pts], True, (.14, .04, .20), 1 + int(r > 14), cv2.LINE_AA, 4)
        else: X, Y = int(x[i]), int(y[i]); fl = .5 + .5 * (int(t * 24 + i) % 2); [cv2.ellipse(im, (int(X + sd * r * .8), int(Y - r * .5)), (max(1, int(r * .95)), max(1, int(r * .4 * fl))), sd * 35, 0, 360, (.80, .90, .62), -1, cv2.LINE_AA) for sd in (-1, 1)]; cv2.ellipse(im, (X, Y), (max(1, int(r)), max(1, int(r * .62))), math.degrees(a), 0, 360, (.03, .01, .04), -1, cv2.LINE_AA)
def speed(im, amt, seed, cx=W / 2, cy=H / 2, ang=None, col=(.04, .02, .13)):
    r = np.random.default_rng(seed); n = int(90 * amt)
    for i in range(n):
        w = r.uniform(2, 13) * amt; 
        if ang is None: a = r.uniform(0, 2 * math.pi); r0 = r.uniform(.42, .8) * W * (1.05 - .45 * amt); d = np.array([math.cos(a), math.sin(a)]); p = np.array([cx, cy]) + d * r0; e = np.array([cx, cy]) + d * W * 1.2; nn = np.array([-d[1], d[0]]) * w; pts = [p, e + nn, e - nn]
        else: d = np.array([math.cos(ang), math.sin(ang)]); nn = np.array([-d[1], d[0]]); p = np.array([W / 2, H / 2]) + nn * r.uniform(-1, 1) * H * .62 + d * r.uniform(-.9, .2) * W; pts = [p, p + d * r.uniform(.4, 1.3) * W + nn * w, p + d * r.uniform(.4, 1.3) * W - nn * w]
        cv2.fillPoly(im, [(np.array(pts) * 16).astype('i4')], col if i % 3 else (1., .95, .8), cv2.LINE_AA, 4)
def lids(im, open_, seed):
    if open_ >= 1: return
    u = (GX / W - .5) * 2; c = .02 + (1 - u ** 2) * open_ * 1.35 - (1 - open_) * .02 * u ** 2; v = (GY / H - .47) * 2; j = np.interp(GX[0], np.linspace(0, W, 90), np.random.default_rng(seed).uniform(-.02, .05, 90)).astype('f4') * min(1, open_ * 3); m = np.clip((np.abs(v) - c - j) * 90, 0, 1)[..., None]; e = np.clip(1 - np.abs(np.abs(v) - c - .03) * 34, 0, 1)[..., None] * min(1, open_ * 4); im[:] = im * (1 - m) + np.array([.035, .0, .03], 'f4') * m; im[:] = im * (1 - e * .7) + np.array([.62, .04, .12], 'f4') * e * .7
def smear(im, px, ang):
    if px < 6: return im
    n = int(px) | 1; k = np.zeros((n, n), 'f4'); c = n // 2; d = np.array([math.cos(ang), math.sin(ang)]) * c; cv2.line(k, (int(c - d[0]), int(c - d[1])), (int(c + d[0]), int(c + d[1])), 1, 1); return cv2.filter2D(im, -1, k / k.sum())
def panel(im, other, pts, age):
    k = min(1, age * 9); p = np.array(pts, float); c = p.mean(0); p = c + (p - c) * (.6 + .4 * k + .05 * math.sin(age * 30) * math.exp(-age * 9)); m = np.zeros((H, W), 'f4'); o = np.zeros((H, W), 'f4'); cv2.fillPoly(o, [((c + (p - c) * 1.0 + 12) * 16).astype('i4')], 1, cv2.LINE_AA, 4); im *= (1 - o * .8)[..., None]; q = (p * 16).astype('i4'); cv2.fillPoly(m, [q], 1, cv2.LINE_AA, 4); im[:] = im * (1 - m[..., None]) + other * m[..., None]; cv2.polylines(im, [q], True, (.98, .95, .86), 15, cv2.LINE_AA, 4); cv2.polylines(im, [q], True, (.04, .01, .08), 4, cv2.LINE_AA, 4)
# ---------------------------------------------------------------- the acts
TRUTH = {'gilt': [(10.15, 11.35, [(1010, 70), (1500, 30), (1430, 640), (930, 600)]), (10.40, 11.35, [(300, 330), (850, 280), (800, 930), (240, 890)]), (10.65, 11.35, [(1490, 420), (1880, 390), (1850, 1030), (1400, 1000)])], 'crack': [(4.35, 5.35, [(90, 110), (690, 60), (640, 930), (40, 880)]), (4.6, 5.35, [(1240, 90), (1840, 150), (1790, 560), (1180, 520)])]}
FLASH = {'gilt2': [(1.72, 1.80), (1.88, 1.96), (3.52, 3.60), (3.68, 3.84), (4.75, 9)]}
def make(act, f, P, PM, work, mats, cam_all, cache):
    t = f / 24; s = f - f % 2; src = lambda tag, n, mir=False: cache.setdefault((tag, n), ink.load(f'{work}/{act}{tag}/{n:04d}.npz', mir)); q = src('_f', s)
    if f != s: q = view(q, cam_all[f])
    hb = beat(t) if act == 'rot' else 0; look = dict(act='gilt', pal='gilt', expo=9, rot=0.); under = dict(act='rot', pal='rot', expo=9, rot=1., heart=.4)
    if act == 'crack': look['rot'] = float(np.interp(t, [0, 2.5, 5, 7, 9, 10.6], [.24, .33, .41, .43, .50, .95]))
    if act == 'rot': look = dict(under, heart=hb)
    fl = any(a <= t < b for a, b in FLASH.get(act, [])); 
    if fl: look = dict(under, heart=.8)
    if act == 'gilt': look['expo'] = float(np.interp(q['cam'][2], [-1.3, .9], [2.6, 9]))
    im, x = P(q, t, **look); bright = look['act'] == 'gilt'; two = int(t * 12)
    if act == 'crack' and f >= 150:                                                               # the puddle: another city, the right way down
        m = src('_fm', s, True); mc = cam_all[f] * [1, 1, -1, 1, -1, -1, 1, 1] - [0, 0, .22, 0, 0, 0, 0, 0]; m = view(m, mc) if f != s else m; mi, _ = PM(m, t, **dict(under, heart=beat(t))); mi = mi[::-1]
        w = x['P']; g = np.array(P.names + [''], object); ground = P.cls['ground'][q['mat'].astype('i4')] & (w[..., 2] < .05); dx, dy = w[..., 0] - shots.PUD[0] + .12, w[..., 1] - shots.PUD[1] - .42; an = np.arctan2(dy, dx); rr = np.hypot(dx / 1.25, dy / .92); wob = .13 * np.sin(an * 3 + 1) + .07 * np.sin(an * 5 + 2.2) + .04 * np.sin(an * 9 + t); grow = float(np.interp(t, [6.2, 7.3, 9.3, 10.2, 10.5], [.35, .74, .92, 1.6, 9])); d = rr - grow * (1 + wob); mask = np.clip(-d * 60, 0, 1) * ground; far = np.hypot(dx, dy); rip = sum(np.sin((far - (t - a) * 1.1) * 34) * np.exp(-((far - (t - a) * 1.1) / .13) ** 2) * math.exp(-(t - a) * 1.0) for a in (6.6, 7.5, 8.35, 9.1, 9.8) if t > a); rip = np.zeros_like(far) + rip; amp = 26 * np.clip(1.6 / np.maximum(q['z'], .3), .3, 3); r2 = cv2.remap(mi.copy(), (GX + rip * amp * dx / (far + .1)).astype('f4'), (GY + rip * amp * .8).astype('f4'), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        ring = np.clip((rip - .45) * 5, 0, 1)[..., None] * .75; r2 = r2 * (1 - ring) + np.array([.93, 1, .72], 'f4') * ring; im = im * (1 - mask[..., None]) + r2 * mask[..., None]; e = np.clip(1.15 - np.abs(d) * 30, 0, 1) * ground; im = im * (1 - e[..., None]) + np.array([.04, .02, .13], 'f4') * e[..., None]; e = np.clip(1.1 - np.abs(d + .055) * 55, 0, 1) * ground; im = im * (1 - e[..., None] * .9) + np.array([1, .95, .75], 'f4') * e[..., None] * .9
    im = np.ascontiguousarray(im.astype('f4'))
    pan = TRUTH.get(act, []); live = [(a, b, p) for a, b, p in pan if a <= t < b]
    if bright: glints(im, q, t, 1.0 if act != 'crack' else .8)
    if q['cam'][2] > .6: flakes(im, q, t, 'gold' if bright else 'fly', 620 if bright else 420)
    if live:
        o, _ = P(q, t, **under); o = np.ascontiguousarray(o); flakes(o, q, t, 'fly', 300); [panel(im, o, p, t - a) for a, b, p in live]
    if act != 'rot' or t > .3:                                                                     # quick turns: smear and speed lines
        i = min(f, len(cam_all) - 2); dv = np.abs(cam_all[i + 1, 3:6] - cam_all[i, 3:6]); w = float(dv[0] * 57.3); go = np.clip((w - 3.0) / 6, 0, 1)
        if go > 0: im = np.ascontiguousarray(smear(im, 90 * go, cam_all[i, 5])); speed(im, go * .8, two, ang=float(cam_all[i, 5]))
    T = lambda a, b: a <= t < b; j = np.random.default_rng(two); shake = j.uniform(-5, 5, 2); pop = lambda a: 1 + .5 * math.exp(-(t - a) * 14) * math.cos((t - a) * 30)
    if act == 'gilt':
        lids(im, min(1, t * 1.6) if t < .8 else 1, two)
        if T(1.0, 2.9): caption(im, 'LONDON. GOLDEN HOUR.', 70, 70, t - 1.0)
        for n, a in enumerate((3.5, 4.0, 4.5, 5.0)):
            if T(a, a + .42): stamp(im, letters('CLACK', 96, ('fff3b0', 'ff8a2a'), rot=14 if n % 2 else -12), 420 + 1060 * (n % 2) + shake[0], 800 - 60 * n + shake[1], pop(a))
        if T(8.0, 9.3): stamp(im, letters('VRRRROOOM', 190, ('ffe04a', 'e01022'), rot=7, shear=-.25, extrude=16), 760 + (t - 8.0) * 420, 330 + shake[1], pop(8.0))
        if T(8.9, 10.1): caption(im, 'EVERYTHING GLITTERS.', 70, 940, t - 8.9)
        if T(11.6, 13.4): caption(im, "DON'T LOOK TOO CLOSELY.", 1310, 70, t - 11.6)
    if act == 'crack':
        if T(2.0, 3.9): caption(im, 'SHE KEEPS HER FACE ON.', 70, 70, t - 2.0)
        for n, a in enumerate((6.6, 7.5, 8.35, 9.1)):
            if T(a, a + .55): stamp(im, letters('DRIP', 84 + 14 * n, ('c3f06a', '2d8f4a'), rot=-9 + 6 * n), 1450 + 60 * n + shake[0], 330 + 70 * n, pop(a))
        if T(7.7, 9.5): caption(im, 'AND UNDERNEATH?', 70, 70, t - 7.7)
        if t > 9.75: k = min(1, (t - 9.75) / .7); speed(im, .35 + .65 * k, two); 
        if t > 10.38: n = min(1, (t - 10.38) / .16); im = im * (1 - n) + np.array([.93, .98, .62], 'f4') * n
    if act == 'rot':
        if t < .30: n = 1 - t / .30; im = np.ascontiguousarray((im * (1 - n) + np.array([.93, .98, .62]) * n).astype('f4'))
        if t < 1.4: speed(im, .8 * (1 - t / 1.4), two)
        if T(2.2, 4.2): caption(im, 'THIS IS WHAT HOLDS IT UP.', 70, 70, t - 2.2, True)
        h = np.array([*shots.on3(46.5), 11.8]); u, v, d = project(q['cam'], h[None]); per = 60 / 66; n = math.floor(t / per); a = n * per + .05; age = t - a
        if 5.4 < t < 12.2 and d[0] > 1 and 0 <= age < .52: big = np.clip(26 / d[0], .75, 2.0); stamp(im, letters('BA-DUM' if n % 2 else 'THUMP', 150, ('ff4a5a', '8a0a2a'), rot=-10 if n % 2 else 9, extrude=14, edge='0b0309'), np.clip(u[0] + (-1 if n % 2 else 1) * 440 * big + shake[0], 330, W - 330), np.clip(v[0] + 40 + shake[1], 170, H - 200), big * .8 * (1 + .5 * math.exp(-age * 14) * math.cos(age * 30)), alpha=min(1, (.52 - age) * 7))
        if T(9.0, 10.9): caption(im, 'STILL BEATING. STILL HUNGRY.', 1190, 960, t - 9.0, True)
        lids(im, float(np.interp(t, [12.3, 12.45, 12.6, 13.0, 13.55, 14], [1, .45, .85, .8, .0, 0])), two)
    if act == 'gilt2':
        lids(im, float(np.interp(t, [0, .25, .75], [0, .02, 1])), two)
        if t > 1.2:
            L = letters('GUILT', 430, ('e8c35a', '8a1030'), rot=3, extrude=26, edge='0b0309', drip=.55, seed=5) if fl else letters('GILT', 430, ('fff0b0', 'ffab1a'), rot=3, extrude=26)
            stamp(im, L, W / 2 + (shake[0] * 2 if fl else 0), H * .44 + (60 if fl else 0), pop(1.2))
        if t > 5.80: im = im * max(0, 1 - (t - 5.80) / .10)
    v = 1 - .20 * np.clip(np.hypot((GX - W / 2) / W, (GY - H / 2) / H) * 2 - .75, 0, 1); return np.clip(im * v[..., None], 0, 1)
if __name__ == '__main__':
    p = argparse.ArgumentParser(); [p.add_argument(x) for x in ('act', 'work', 'out')]; [p.add_argument('--' + k, type=int, default=v) for k, v in dict(shard=0, shards=1, to=10 ** 9, every=1).items()]; p.add_argument('--from', type=int, default=0, dest='a'); a = p.parse_args(); cam = shots.path(a.act); m = lambda t: json.load(open(f'{a.work}/{a.act}{t}-mats.json')); P = ink.Press(W, H, m('_f')); PM = ink.Press(W, H, m('_fm')) if a.act == 'crack' and os.path.exists(f'{a.work}/crack_fm-mats.json') else None; os.makedirs(f'{a.out}/{a.act}', exist_ok=True); cache = {}
    L = list(range(a.a, min(a.to, len(cam)), a.every)); n = math.ceil(len(L) / a.shards)
    for f in L[a.shard * n:(a.shard + 1) * n]:
        o = f'{a.out}/{a.act}/{f:04d}.png'
        if os.path.exists(o) or not os.path.exists(f'{a.work}/{a.act}_f/{f - f % 2:04d}.npz'): continue
        cache = {k: v for k, v in cache.items() if k[1] >= f - 2}; im = make(a.act, f, P, PM, a.work, None, cam, cache); cv2.imwrite(o + '.part.png', (im[..., ::-1] * 255 + .5).astype('u1'), [cv2.IMWRITE_PNG_COMPRESSION, 1]); os.rename(o + '.part.png', o)
