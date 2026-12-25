"""Film, step 3: turn a rendered picture into a printed page. Tone steps with halftone between them, hatching, ink from depth and normals, plates out of register,
and rot that grows over the world in world space. Everything here is drawn from the geometry behind the picture, not from its pixels."""
import json, math, numpy as np, cv2; from numba import njit, prange
import shots; cv2.setNumThreads(1)
hexc = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], 'f4')
@njit(cache=True, fastmath=True)
def h3(i, j, k):
    n = (i * 374761393 + j * 668265263 + k * 1274126177) & 0xffffffff; n = ((n ^ (n >> 13)) * 1103515245) & 0xffffffff; return ((n ^ (n >> 16)) & 0xffff) / 65535.
@njit(cache=True, fastmath=True)
def vn(x, y, z):
    i, j, k = math.floor(x), math.floor(y), math.floor(z); x -= i; y -= j; z -= k; i, j, k = int(i), int(j), int(k); u, v, w = x * x * (3 - 2 * x), y * y * (3 - 2 * y), z * z * (3 - 2 * z)
    a = h3(i, j, k) * (1 - u) + h3(i + 1, j, k) * u; b = h3(i, j + 1, k) * (1 - u) + h3(i + 1, j + 1, k) * u; c = h3(i, j, k + 1) * (1 - u) + h3(i + 1, j, k + 1) * u; d = h3(i, j + 1, k + 1) * (1 - u) + h3(i + 1, j + 1, k + 1) * u; return (a * (1 - v) + b * v) * (1 - w) + (c * (1 - v) + d * v) * w
@njit(cache=True, fastmath=True)
def fbm(x, y, z, o):
    s = 0.; a = .5; t = 0.
    for _ in range(o): s += a * vn(x, y, z); t += a; a *= .5; x, y, z = x * 2.03 + 11.7, y * 2.03 + 5.3, z * 2.03 + 7.9
    return s / t
@njit(cache=True, fastmath=True, parallel=False)
def field(P, m, f, o, off, out):                                      # noise at world points; m: where it is needed
    H, W = m.shape
    for y in range(H):
        for x in range(W):
            if m[y, x]: out[y, x] = fbm(P[y, x, 0] * f + off, P[y, x, 1] * f - off, P[y, x, 2] * f + off * 1.7, o)
    return out
@njit(cache=True, fastmath=True)
def edges(iz, N, ob, mt, th_n):
    """Silhouettes, creases and material borders. 1/z is linear over a flat face, so its second difference is zero there."""
    H, W = iz.shape; E = np.zeros((H, W, 3), np.float32)
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            c = iz[y, x]; d = max(abs(iz[y, x - 1] + iz[y, x + 1] - 2 * c), abs(iz[y - 1, x] + iz[y + 1, x] - 2 * c)) / max(c, 1e-6); E[y, x, 0] = min(1., max(0., (d - .02) * 14))
            n = 0.
            for a, b in ((0, 1), (1, 0)): n = max(n, 1 - (N[y, x, 0] * N[y + a, x + b, 0] + N[y, x, 1] * N[y + a, x + b, 1] + N[y, x, 2] * N[y + a, x + b, 2]))
            E[y, x, 1] = min(1., max(0., (n - th_n) * 3)); o = ob[y, x]
            if (o >= 900 or ob[y, x + 1] >= 900 or ob[y + 1, x] >= 900) and (o != ob[y, x + 1] or o != ob[y + 1, x]): E[y, x, 2] = 1.
            elif mt[y, x] != mt[y, x + 1] or mt[y, x] != mt[y + 1, x]: E[y, x, 1] = max(E[y, x, 1], .75)
    return E
PAL = {  # tone ramps, darkest to lightest
 'gilt': [hexc(x) for x in ('0b0824', '24125a', '7a1f7c', 'f0532d', 'ffb32a', 'fff0b8')], 'shade': [hexc(x) for x in ('070720', '141a55', '2b3f9c', '5a62d6', 'c58bff', 'ffe3f2')],
 'rot': [hexc(x) for x in ('0a0310', '2a0a2c', '5a1440', '6f7a2c', 'b9c94a', 'f1f3c0')], 'under': [hexc(x) for x in ('02120f', '06303a', '0f5a52', '4f9a4a', 'c3d957', 'f7f7d2')]}
FLESH = [hexc(x) for x in ('1a0418', '4d0b2a', '9c1230', 'd8443c', 'e8a35c', 'efe6b0')]; MOLD = [hexc(x) for x in ('07140f', '12312a', '2d5f3a', '6d8f3a', 'b8c65a', 'edf0b4')]; BRUISE = [hexc(x) for x in ('0c0418', '27104a', '4a2378', '7a4a9a', 'b08ab0', 'e8d8d0')]
GOLD = [hexc(x) for x in ('2a0a10', '7a2c08', 'd07a0c', 'ffb51c', 'ffe27a', 'fffbe0')]
def ramp(p, v):
    p = np.asarray(p); i = np.clip(v, 0, len(p) - 1.001); k = i.astype('i4'); return p[k], p[np.minimum(k + 1, len(p) - 1)], (i - k).astype('f4')
COATS = [hexc(x) for x in ('16163a', 'f0b429', 'c4163a', '0e7a68', 'f5efe0', '16163a', 'e0457b', '2a1a6a', '101028', 'e8761e')]; SKIN = [hexc(x) for x in ('f2b48c', 'c98258', '7a4630', 'ffd23f', 'f6c9a8')]; HATS = [hexc(x) for x in ('12122e', '3a1a12', 'c4163a', 'f0b429')]
NAMED = {'bus_red': 'e01022', 'paint_red': 'd01020', 'signred': 'ff2030', 'signblue': '1a35ff', 'cab_black': '15153a', 'gold': 'ffc21a', 'oxblood': 'a0102a', 'paint_yellow': 'ffc400', 'awning_green': '0a8a5a', 'awning_navy': '1c2a9a', 'heart': 'e30b2e', 'vein': '3a0a5a', 'sinew': 'a8142e', 'flesh': 'c0243a', 'bone': 'efe3b2', 'fig_eye': '05020a', 'own_leg': '1c1c4a', 'own_shoe': 'e01022', 'car_white': 'f4f0e6', 'car_blue': '2038b0', 'brick': 'b84a30'}
LAMPS = {'lamp', 'strip', 'opal', 'shoplamp', 'headlamp', 'tail', 'taxi', 'signwhite', 'blindtext', 'sig_red', 'sig_amber', 'sig_green', 'soffit', 'indicator'}; GLAZE = {'glass', 'shopglass', 'carglass', 'busglass', 'busglass_o'}; ROOMS = {'room', 'roomfloor', 'shopwall', 'shopwarm', 'shopdark', 'cloth1', 'cloth2', 'cloth3', 'cloth4', 'seat', 'timber', 'blind', 'bus_cream', 'bus_floor'}; GROUND = {'asphalt', 'asphalt_patch', 'paving', 'buslane', 'buff', 'kerb', 'setts', 'paint', 'paint_yellow', 'passage_floor'}; FIG = {'fig_head', 'fig_coat', 'fig_leg', 'fig_shirt', 'fig_hat', 'fig_bag', 'fig_shoe', 'fig_eye'}; CHR = {'chr_skin', 'chr_hair', 'chr_cloth', 'chr_gloss', 'chr_eye', 'chr_metal'}; FIG |= CHR
def screen(H, W, px, ang):
    y, x = np.mgrid[0:H, 0:W].astype('f4'); a = math.radians(ang); u, v = (x * math.cos(a) + y * math.sin(a)) / px, (-x * math.sin(a) + y * math.cos(a)) / px; return np.clip(.5 - .25 * (np.cos(2 * math.pi * u) + np.cos(2 * math.pi * v)), 0, 1)       # 0 at the dot centre, 1 between dots
class Press:
    def __init__(s, W, H, mats): s.W, s.H, s.k = W, H, H / 1080; s.dot = screen(H, W, 8.5 * s.k, 38); s.dot2 = screen(H, W, 13 * s.k, 15); y, x = np.mgrid[0:H, 0:W].astype('f4'); s.x, s.y = x, y; s.hat = np.abs(((x + y * .8) / (8.5 * s.k)) % 1 - .5) * 2; s.names = mats; s.cls = {n: np.array([m in q for m in mats]) for n, q in (('lamp', LAMPS), ('glaze', GLAZE), ('room', ROOMS), ('ground', GROUND), ('fig', FIG), ('chr', CHR))}; s.col = np.zeros((len(mats) + 1, 4), 'f4'); [s.col.__setitem__(i, (*hexc(NAMED[m]), 1)) for i, m in enumerate(mats) if m in NAMED]; s.i = {m: i for i, m in enumerate(mats)}; s.grain = cv2.GaussianBlur(np.random.default_rng(3).normal(0, 1, (H, W)).astype('f4'), (0, 0), .8)
    def wob(s, seed, amp, size):                                      # a slow warp field: lines boil on twos
        r = np.random.default_rng(seed); return [cv2.resize(r.normal(0, amp * s.k, (int(s.H / size / s.k) + 2, int(s.W / size / s.k) + 2)).astype('f4'), (s.W, s.H), interpolation=cv2.INTER_CUBIC) for _ in range(2)]
    def __call__(s, q, t, act, rot=0., expo=1., focus=14., heart=0., pal='gilt', rays=None, regi=1.):
        H, W, k = s.H, s.W, s.k; z = q['z']; mt = q['mat'].astype('i4'); ob = q['obj'].astype('i4'); cam = q['cam']; rgb = q['rgb'].astype('f4') * expo; alb = (q['alb'].astype('f4') / 255) ** 2; N = q['nrm'].astype('f4') / 127; sky = z > 2500; two = int(t * 12)
        R, U, F = shots.basis(*cam[3:6]); f = cam[6] / 36 * W; dx, dy = (s.x - W / 2 + .5) / f, -(s.y - H / 2 + .5) / f; D = F.astype('f4') + dx[..., None] * R.astype('f4') + dy[..., None] * U.astype('f4'); zz = np.where(sky, 1, z); P = (cam[:3] + D * zz[..., None]).astype('f4'); C = s.cls; fig = C['fig'][mt]; lamp = C['lamp'][mt]; ground = C['ground'][mt]; room = C['room'][mt]
        # --- tone: light, freed from most of the paint colour, in five steps
        w = w_l = np.array([.35, .5, .15], 'f4'); lum = rgb @ w; la = np.clip(alb @ w, .03, 1); v = lum / la ** .55; v = np.log2(v * 14 + 1e-4) * .62 + 1.55; v += (P[..., 2] / 30 - .1) * .25; v = np.where(room, v + .5, v); v = np.where((mt == s.i.get('heart', -1)) | (mt == s.i.get('sinew', -1)), v + .9 + heart, v); v = np.clip(v, 0, 4.99)
        chm = C['chr'][mt]; rim = None; au = mt == s.i.get('chr_metal', -1); vau = np.clip(np.log2(lum * 9 + 1e-3) * .72 + 2.5, .35, 4.95)
        if chm.any():                                                                              # people are lit like drawings: one key from above the left shoulder, a hard edge to the shade, a coloured light behind
            sd = 1 if (D @ R.astype('f4'))[chm].mean() < 0 else -1; Kd = (U * .62 - F * .50 + R * .60 * sd).astype('f4'); Kd /= np.linalg.norm(Kd); nl = N @ Kd; toon = 1.75 + 1.25 * np.clip((nl - .10) * 5 + .5, 0, 1) + .75 * np.clip((nl - .72) * 6 + .5, 0, 1) - .55 * np.clip((-nl - .35) * 4, 0, 1); toon = toon + np.clip(v - 2.2, -.6, 1.0) * .45 + (.25 if act == 'rot' else 0); v = np.where(chm, np.clip(toon, .9, 4.6), v)
            dn = D / np.linalg.norm(D, axis=-1, keepdims=True); fc = 1 + (N * dn).sum(-1); side = N @ R.astype('f4'); rim = np.clip((fc - (.42 if act == 'rot' else .50)) * 8, 0, 1) * np.clip(side * -sd * 4 + .1, 0, 1) * chm * np.clip(1.6 - z / 45, 0, 1)
        if au.any(): vau = np.clip(vau + np.clip((nl - .15) * 1.9, -1.1, .9) + .9 * (nl > .90), .2, 4.95)
        a = s.names; warm = np.clip((rgb[..., 0] - rgb[..., 2]) / (lum + 1e-4) * 1.1 - .1, 0, 1)
        A0, B0, fr = ramp(PAL[pal], v); A1, B1, _ = ramp(PAL['shade' if pal == 'gilt' else 'under'], v); th = np.clip((fr - .5) * 2.1 + .5, 0, 1); on = (s.dot < th).astype('f4'); on = cv2.GaussianBlur(on, (0, 0), .6 * k)[..., None]
        warm = cv2.GaussianBlur(warm, (0, 0), 2 * k); wm = np.clip((warm - .28) * 6 + (s.dot2 - .5) * .9, 0, 1)[..., None]; c = (A1 * (1 - on) + B1 * on) * (1 - wm) + (A0 * (1 - on) + B0 * on) * wm
        # --- local colour keeps its own hue: buses stay red, signs stay blue
        loc = s.col[mt]; pt = q.get('paint'); loc = loc if pt is None else np.where(pt[..., 3:] > 0, pt, loc); own = loc[..., 3:]; g = np.array([.16, .42, .72, 1.0, 1.18, 1.3], 'f4'); ga, gb, _ = ramp(g, v); gain = (ga * (1 - on[..., 0]) + gb * on[..., 0])[..., None]; base = loc[..., :3]
        if fig.any():
            b = np.clip(alb, 0, 1) ** .45; y_ = b @ w; b = np.clip(y_[..., None] + (b - y_[..., None]) * 1.55, .05, 1) * 1.08 + np.array([.03, .02, .07], 'f4'); own = np.where(fig[..., None], 1, own); base = np.where(fig[..., None], b, base)      # people are painted already; the press only makes the paint louder
        tint = np.where(gain < 1, base * gain + (1 - gain) * hexc('1a0f4a') * (.75 if act != 'rot' else .4), base + (gain - 1) * (hexc('fff2c0') - base * .4)); post = (mt[..., None] >= 0) & np.array([n.startswith('poster') for n in a] + [False])[mt][..., None]
        c = np.where(own > 0, c * .12 + tint * .88, c); pc = np.clip(rgb / (rgb.max(-1, keepdims=True) + 1e-4), 0, 1); c = np.where(post, pc ** 1.6 * .95 + .05, c)
        if rim is not None: rc_ = hexc('ff5a34') if act == 'rot' else hexc('ff3d8a') if pal == 'gilt' else hexc('5affd0'); c = c + (rc_ - c) * rim[..., None] * .85
        if au.any():                                                                               # gold is not a colour but what it reflects: a ladder of its own, the only warm thing left when the rest has rotted
            ga_, gb_, gf = ramp(GOLD, vau); gd = (s.dot < np.clip((gf - .5) * 2.2 + .5, 0, 1)).astype('f4')[..., None]; c = np.where(au[..., None], ga_ * (1 - gd) + gb_ * gd, c)
        # --- rot, in world space
        ink_extra = np.zeros((H, W), 'f4'); rm = None
        if rot > 0:
            m = ~sky & (z < 140) & ~fig & (ob < 4000) & (mt != s.i.get('bone', -1)) & (mt != s.i.get('heart', -1)) & (mt != s.i.get('sinew', -1)); O = lambda f_, o_, d_: field(P, m, f_, o_, d_, np.zeros((H, W), 'f4')); n0 = O(.28, 5, 3.1); edge = rot * 1.25 - n0 * 1.05 - np.clip(P[..., 2], 0, 25) * .004 * (1 - rot); r = np.clip(edge * 14, 0, 1) * m; rm = r
            hit = r > 0
            if hit.any():
                m = hit; n1 = O(.75, 5, 21.); wx = O(.5, 3, 41.); n2 = np.abs(field(P + (wx[..., None] - .5) * 1.4, m, 1.05, 4, 61., np.zeros((H, W), 'f4')) * 2 - 1); n3 = O(2.6, 3, 81.)
                hgt = cv2.GaussianBlur(n1 * 1.4 + n3 * .35 - np.clip(.10 - n2, 0, 1) * -2.2, (0, 0), 1.2 * k); sx = cv2.Sobel(hgt, cv2.CV_32F, 1, 0, ksize=3); sy = cv2.Sobel(hgt, cv2.CV_32F, 0, 1, ksize=3); bump = np.clip(-(sx * .8 + sy) * np.clip(z, 1.5, 9) * .75 / k * np.clip(1.25 - z / 70, .35, 1), -1.3, 1.5); vv = np.clip(v * .80 + bump + .35 + heart * .35, 0, 4.99)
                fa, fb, ff = ramp(FLESH, vv); ma, mb, _ = ramp(MOLD, vv); ba, bb, _ = ramp(BRUISE, vv); o2 = cv2.GaussianBlur((s.dot < np.clip((ff - .5) * 2.2 + .5, 0, 1)).astype('f4'), (0, 0), .6 * k)[..., None]; fl, mo, br = fa + (fb - fa) * o2, ma + (mb - ma) * o2, ba + (bb - ba) * o2; j = (s.dot2 - .5) * .10
                k1 = ((n0 + j) > .52)[..., None]; k2 = ((n1 + j * .7) > .56)[..., None]; rc = np.where(k1, np.where(k2, mo, br), np.where(k2, fl * .9 + hexc('f0d8a0') * .1, fl)); rc = np.where(C['glaze'][mt][..., None] | room[..., None], rc * .45 + c * .35 * np.array([.8, 1.1, .5], 'f4'), rc)
                vein = np.clip((.050 - n2) * 40, 0, 1); rc = rc * (1 - vein[..., None]) + (np.where(k1, hexc('2c0a52'), hexc('6a0420')) * (1 + 1.6 * heart)) * vein[..., None]; hole = np.clip((n3 * .5 + n1 * .5 - .625 + .03 * heart) * 30, 0, 1); rc *= (1 - hole * .93)[..., None]; ink_extra = np.maximum(ink_extra, np.clip(1 - np.abs(hole - .5) * 2.4, 0, 1) * np.clip(1.4 - z / 30, .1, 1)); mag = (hole > .9) & (field(P, hole > .9, 11., 1, 7. + int(t * 12) * .13, np.zeros((H, W), 'f4')) > .74); rc = np.where(mag[..., None], hexc('fbf3d0'), rc)
                peel = np.clip(1 - np.abs(edge - .02) * 26, 0, 1) * m * (rot < .97); c = c * (1 - r[..., None]) + rc * r[..., None]; c = c * (1 - peel[..., None]) + hexc('ffd84a') * peel[..., None]; ink_extra = np.maximum(ink_extra, np.clip(1 - np.abs(edge - .065) * 34, 0, 1) * m * (rot < .97))
        if 'tile' in s.i and cam[2] < 1.2:                                              # glazed station tiles
            m = (mt == s.i['tile']) | ((mt == s.i.get('white', -1)) & (P[..., 2] < -.02) & (np.abs(N[..., 2]) < .3) & (z < 14)); h_ = (P[..., 0] * shots.N0[0] + P[..., 1] * shots.N0[1]); jt = np.minimum(np.abs((h_ / .30 + (np.floor(P[..., 2] / .15) % 2) * .5) % 1 - .5) * .30, np.abs((P[..., 2] / .15) % 1 - .5) * .15) ; fw = zz / f; ink_extra = np.maximum(ink_extra, np.where(m, np.clip(1.4 - (jt if 0 else np.minimum(.15 - np.abs((h_ / .30 + (np.floor(P[..., 2] / .15) % 2) * .5) % 1 - .5) * .30, .075 - np.abs((P[..., 2] / .15) % 1 - .5) * .15)) / np.maximum(fw * 1.2, .002), 0, 1) * np.clip(1.3 - z / 9, .15, .8), 0)); band = m & (np.abs(P[..., 2] + 1.95) < .15); c = np.where(band[..., None], hexc('c4163a') * gain, c)
        # --- hatching in the second darkest step
        hz = np.maximum(np.clip(1.25 - np.abs(v - .95) * 2.0, 0, 1), chm * np.clip(.95 - np.abs(v - 1.45) * 3, 0, 1) * (z < 7)) * ~sky * ~lamp; ht = np.clip((hz * .62 - s.hat) * 5, 0, 1); c = c * (1 - ht[..., None] * .62) + (hexc('08041c') if act != 'rot' else hexc('0a0208')) * ht[..., None] * .62
        # --- air: far streets lose contrast into the ramp's middle colour
        air = np.clip((z - 25) / 190, 0, .62) * ~sky; ac = hexc('ff8a3a') if pal == 'gilt' else hexc('7d9a3a'); ac2 = hexc('8a2a9a') if pal == 'gilt' else hexc('3a1040'); hgt_ = np.clip(P[..., 2:] / 30, 0, 1); c = c + (ac * (1 - hgt_) + ac2 * hgt_ - c) * air[..., None]
        if act == 'rot' and cam[2] > .3:                                                           # the street in planes: near is wet and red, far sinks into cold mist, and each heartbeat rolls down it as light
            bone = np.isin(mt, [s.i.get(n, -1) for n in ('bone', 'heart', 'sinew')]); fq = 1 - np.exp(-np.clip(z - 11, 0, 400) / 40); st_ = np.floor(fq * 6 + (s.dot2 - .5) * .9 + .5) / 6; fo = np.clip(st_ * (.94 - .40 * bone), 0, .90) * ~sky * ~lamp; lo = np.clip(P[..., 2] / 26, 0, 1)[..., None]; mist = hexc('4f8f86') * (1 - lo) + hexc('14283c') * lo; c = c + (mist * (1 + .5 * heart) - c) * fo[..., None]
            if 'heart' in s.i:
                r_ = np.linalg.norm(P - np.array([*shots.on3(46.5), 11.8], 'f4'), axis=-1); ph = (t * 1.1) % 1 - .08; w = np.exp(-((r_ - ph * 95) / (5 + ph * 9)) ** 2) * (1 - ph) * ~sky * (ph > 0); w = np.maximum(w, np.exp(-r_ / 15) * heart * .8 * ~sky); w = np.where(s.dot2 < w * 1.4, w, w * .45)[..., None]; c = c + (hexc('ff5a3c') * (.45 + c) - c * .35) * w * .75
        if sky.any(): c = np.where(sky[..., None], s.sky(D, t, act, heart, q.get('gaze')), c)
        # --- lamps, windows and what they do to the air
        hot = np.clip(lum * 1.35 - .75, 0, 1.6) * ~sky; hot = np.where((loc[..., 3] > 0) & ~lamp, hot * .25, hot); hot = np.maximum(hot, lamp * np.clip(lum * 2, 0, 1.3)); lc = np.where((rgb[..., 0:1] > rgb[..., 2:] * 1.8), hexc('ffd060'), hexc('fff6d8')) if act != 'rot' else np.broadcast_to(hexc('dfff7a'), c.shape); lc = np.where((rgb[..., 0:1] > rgb[..., 1:2] * 3), hexc('ff3048'), lc); c = c + (lc - c) * np.clip(hot * 1.4, 0, 1)[..., None]
        sm = cv2.resize((np.clip(hot, 0, 1.2)[..., None] * lc), (W // 8, H // 8), interpolation=cv2.INTER_AREA); g1 = cv2.GaussianBlur(sm, (0, 0), 3.2 * k); g2 = cv2.GaussianBlur(sm, (0, 0), 13 * k); G = cv2.resize(g1 * .55 + g2 * 1.5, (W, H), interpolation=cv2.INTER_LINEAR); gl = G.max(-1); dots = cv2.GaussianBlur((s.dot2 < np.clip(gl * 1.5 - .04, 0, .95)).astype('f4'), (0, 0), .7 * k)[..., None]; hue = G / (gl[..., None] + 1e-4); c = c + (hue - c) * dots * .50 * np.clip(gl * 2.2, 0, 1)[..., None] + G * .22
        if act != 'rot': c = c * (1 - .10 * np.clip(s.dot * 2 - 1.2, 0, 1)[..., None])
        # --- plates out of register where the eye is not looking
        far = np.clip(np.abs(1 / np.clip(z, .3, 400) - 1 / focus) * focus * .55 - .22, 0, 1); far = np.where(sky, .8, far); rr = np.clip(np.hypot((s.x - W / 2) / W, (s.y - H / 2) / H) * 2 - .35, 0, 1); off = cv2.GaussianBlur(((far * 5.5 + rr * 3.5) * np.where(chm, .35, 1) + .8).astype('f4'), (0, 0), 5 * k) * k * regi; sh = lambda im, a_, b_: cv2.remap(im, s.x + off * a_, s.y + off * b_, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        c = np.clip(c, 0, 1.25).astype('f4'); c = np.stack([sh(c[..., 0], 1, .25), c[..., 1], sh(c[..., 2], -1, -.2)], -1)
        # --- ink
        iz = np.where(sky, 1e-4, 1 / np.clip(z, .05, 1e4)).astype('f4'); E = q['E'].astype('f4') / 255 if 'E' in q else edges(iz, N.astype('f4'), ob, mt, .16); nr = np.clip(1.5 - np.log2(np.clip(z, 1, 200)) / 5.2, .18, 1.15); nr = np.where(sky, .5, nr).astype('f4'); lw = E[..., 1] * nr * .8 * ~sky; lw = np.maximum(lw, E[..., 0] * nr); lw = np.maximum(lw, ink_extra * np.clip(nr * 1.1, 0, 1)); sil = np.maximum(E[..., 2], E[..., 0] * (z < 7)) * np.clip(nr * 1.15, 0, 1)
        kr = lambda r_: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r_ + 1,) * 2); rr_ = max(1, round(1.0 * k)); L1 = lw.astype('f4'); near = (cv2.dilate(L1 * (z < 11), kr(rr_))).astype('f4'); S1 = cv2.dilate((sil * (z < 26)).astype('f4'), kr(max(1, round(1.6 * k)))); S2 = cv2.dilate((sil * (z < 6)).astype('f4'), kr(max(2, round(3 * k)))); L = np.maximum(np.maximum(L1, near), np.maximum(np.maximum(sil, S1), S2)); wx_, wy_ = s.wob(two // 2 + 50, 1.1, 46); L = np.where(cv2.erode(chm.astype('u1'), kr(max(1, round(2 * k)))) > 0, np.maximum(L1 * np.clip(1.25 - z / 9, .22, .85) * np.where(au, .45, 1), paint_lines(alb @ w_l, chm & ~au & (z < 9)) * np.clip(1.3 - z / 9, 0, 1)), L) if chm.any() else L; L = cv2.remap(L.astype('f4'), s.x + wx_, s.y + wy_, cv2.INTER_LINEAR); L = np.clip(cv2.GaussianBlur(L, (0, 0), .62 * k) * 1.35, 0, 1)
        Lr, Lb = sh(L, .9, .2), sh(L, -.9, -.2); K = np.stack([np.maximum(L * .75, Lr), L, np.maximum(L * .75, Lb)], -1) * .93; ic = hexc('0a0522') if act != 'rot' else hexc('0b0309'); c = c * (1 - K) + ic * K
        lift = np.array([1.02, 1.0, .985], 'f4'); c = c * lift + s.grain[..., None] * .012; return np.clip(c, 0, 1).astype('f4'), dict(P=P, D=D, sky=sky, rot=rm, L=L, f=f)
    def sky(s, D, t, act, heart, gaze=None):
        d = D / np.linalg.norm(D, axis=-1, keepdims=True); el = np.clip(d[..., 2], 0, 1); az = np.arctan2(d[..., 1], d[..., 0]); m = np.ones(el.shape, bool); Q = np.stack([d[..., 0] / (el + .22) * 1.0 + t * .012, d[..., 1] / (el + .22) * 1.0, np.zeros_like(el) + (3. if act == 'rot' else 0)], -1).astype('f4'); n = field(Q, m, 1.5, 5, 9., np.zeros(el.shape, 'f4')); b = field(Q, m, .55, 3, 29., np.zeros(el.shape, 'f4'))
        if act == 'rot':
            v = np.clip(.45 + (1 - el) ** 3 * 2.4 + (n - .5) * 3.4 + heart * .5, 0, 4.99); a, b_, f = ramp(BRUISE, v); c = a + (b_ - a) * (s.dot2 < np.clip((f - .5) * 2 + .5, 0, 1))[..., None]; a, b_, f = ramp(MOLD, v); g = a + (b_ - a) * (s.dot2 < np.clip((f - .5) * 2 + .5, 0, 1))[..., None]; c = np.where((b + (s.dot2 - .5) * .12 > .52)[..., None], g, c); r = np.abs(field(Q + (n[..., None] - .5) * .5, m, 1.9, 4, 71., np.zeros(el.shape, 'f4')) * 2 - 1); ve = np.clip((.045 - r) * 42, 0, 1)[..., None]; c = c * (1 - ve) + hexc('b0122e') * (.55 + .7 * heart) * ve
            if gaze is not None:                                          # where the sun was, something is looking
                a0, e0, sz, op = gaze; x = ((az - math.radians(a0) + math.pi) % (2 * math.pi) - math.pi) * -57.3 * math.cos(math.radians(e0)) / sz; y = (np.degrees(np.arcsin(np.clip(d[..., 2], -1, 1))) - e0) / sz; lid = (1 - np.clip(np.abs(x) / 1.9, 0, 1) ** 2) * op; ins = np.abs(y) < lid; r = np.hypot(x, y); ang = np.arctan2(y, x); fib = .5 + .5 * np.sin(ang * 46 + 5 * np.sin(ang * 7)); e = np.where((r < .92)[..., None], (hexc('ffb020') * (1 - r[..., None]) * 1.5 + hexc('c01a10') * r[..., None]) * (.62 + .38 * fib[..., None]), hexc('efe6b4') * (1.05 - .3 * np.clip(np.abs(x) / 1.9, 0, 1))[..., None]); e = np.where(((x / .15) ** 2 + (y / .80) ** 2 < 1)[..., None] | (np.abs(r - .92) < .035)[..., None], hexc('08020c'), e); red = np.clip((.07 - np.abs(np.sin(ang * 9 + 3 * n))) * 14, 0, 1) * (r > .95); e = e * (1 - red[..., None] * .8) + hexc('b01020') * red[..., None] * .8; c = np.where(ins[..., None], e, c); edge = np.clip(1.4 - np.abs(np.abs(y) - lid) * 13, 0, 1) * (np.abs(x) < 1.95); c = c * (1 - edge[..., None]) + hexc('08020c') * edge[..., None]; ray = np.clip(1 - np.abs(np.abs(y) - lid - .25 - .12 * np.sin(x * 20)) * 9, 0, 1) * (np.abs(x) < 1.8) * (np.sin(x * 40) > .1); c = c * (1 - ray[..., None] * .8) + hexc('08020c') * ray[..., None] * .8
            return c
        cols = [hexc(x) for x in ('ffd45a', 'ff8a2a', 'f03a5a', 'a3208a', '4a1a8e', '1c1460')]; toward = np.cos(az - math.radians(197)) * .5 + .5; v = np.clip(el * 7.2 + 1.9 - 2.0 * toward + (b - .5) * 2.2, 0, 4.99); a, b_, f = ramp(cols, v); c = a + (b_ - a) * (s.dot2 < np.clip((f - .5) * 2 + .5, 0, 1))[..., None]
        cl = np.clip((n - .53) * 60, 0, 1); cs = np.clip((n - .60) * 14 + (s.dot2 - .5) * 1.6, 0, 1); cc = hexc('ff9a5a') * (1 - toward[..., None] * .3) + hexc('ffe6a0') * toward[..., None] * .5; c = c * (1 - cl[..., None]) + (cc * (1 - cs[..., None] * .55) + hexc('c02a7a') * cs[..., None] * .5) * cl[..., None]; ln = np.clip(1 - np.abs(n - .53) * 95, 0, 1)[..., None]; c = c * (1 - ln * .8) + hexc('1c0a4a') * ln * .8
        sd = np.array([math.cos(math.radians(197)) * math.cos(.16), math.sin(math.radians(197)) * math.cos(.16), math.sin(.16)]); an = np.degrees(np.arccos(np.clip(d @ sd.astype('f4'), -1, 1))); c = np.where((an < 9)[..., None], hexc('fff3b0'), c); ring = (np.abs(an - 10.5) < .5) | (np.abs(an - 13) < .35) | (np.abs(an - 16.5) < .25); return np.where(ring[..., None], hexc('fff3b0'), c)
def paint_lines(a, m):
    """a pen that follows the paint: eyes, brows, lips, lapels, seams"""
    a = np.log2(np.clip(a, .01, 1)).astype('f4'); a = cv2.GaussianBlur(a, (0, 0), .7); g = np.hypot(cv2.Sobel(a, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(a, cv2.CV_32F, 0, 1, ksize=3)) / 4; m = cv2.erode(m.astype('u1'), np.ones((3, 3), 'u1')); return np.clip((g - .34) * 2.6, 0, .9) * m
def load(f, mirror=False):
    q = np.load(f); q = {k: q[k] for k in q.files}
    if mirror: q['cam'] = q['cam'] * [1, 1, -1, 1, -1, -1, 1, 1] - [0, 0, .22, 0, 0, 0, 0, 0]
    sky = q['z'] > 2500; q['E'] = (edges(np.where(sky, 1e-4, 1 / np.clip(q['z'], .05, 1e4)).astype('f4'), q['nrm'].astype('f4') / 127, q['obj'].astype('i4'), q['mat'].astype('i4'), .16) * 255).astype('u1'); return q
if __name__ == '__main__':
    import sys, time; f, mats, out, act, rot, pal, expo, t = sys.argv[1:9]; q = load(f); H, W = q['z'].shape; pr = Press(W, H, json.load(open(mats))); pr(q, 0, act); a = time.time(); im, _ = pr(q, float(t), act, float(rot), float(expo), pal=pal); print(out, round(time.time() - a, 2), 's'); cv2.imwrite(out, (im[..., ::-1] * 255 + .5).astype('u1'))
