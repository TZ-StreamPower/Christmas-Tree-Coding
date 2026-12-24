"""Film: the other London. Tentacles, eyes and a ritual circle, set into the depth buffer of the same picture, so that they stand behind the right roofs."""
import math, numpy as np, cv2; from numba import njit
import shots; from ink import hexc
W, H = 1920, 1080
@njit(cache=True, fastmath=True)
def balls(z, nrm, paint, alb, rgb, obj, mat, X, Y, Z, RP, RW, col, eye, oid, R, U, F, gz, L):
    h, w = z.shape
    for i in range(len(X)):
        r = RP[i]
        if Z[i] < RW[i] + .25 or r < .6 or r > 1500: continue
        for y in range(max(0, int(Y[i] - r)), min(h, int(Y[i] + r) + 2)):
            for x in range(max(0, int(X[i] - r)), min(w, int(X[i] + r) + 2)):
                a, b = (x - X[i]) / r, (y - Y[i]) / r; q = a * a + b * b
                if q >= 1: continue
                c = math.sqrt(1 - q); d = Z[i] - c * RW[i]
                if d >= z[y, x]: continue
                z[y, x] = d; n0 = a * R[0] - b * U[0] - c * F[0]; n1 = a * R[1] - b * U[1] - c * F[1]; n2 = a * R[2] - b * U[2] - c * F[2]; nrm[y, x, 0] = int(n0 * 127); nrm[y, x, 1] = int(n1 * 127); nrm[y, x, 2] = int(n2 * 127); s = max(0., n0 * L[0] + n1 * L[1] + n2 * L[2]); v = .020 + .13 * s + .025 * max(0., -n2); k0, k1, k2 = col[i, 0], col[i, 1], col[i, 2]
                if eye[i]:
                    u, t = a - gz[i, 0], b - gz[i, 1]; e = math.sqrt(u * u + t * t); v = max(v, .06)
                    if e < .52: k0, k1, k2 = (.95, .55, .05) if e < .42 else (.35, .05, .05)
                    if (u / .11) ** 2 + (t / .38) ** 2 < 1: k0, k1, k2 = .02, 0., .03
                for k in range(3): rgb[y, x, k] = v * .4; alb[y, x, k] = 160
                paint[y, x, 0] = k0; paint[y, x, 1] = k1; paint[y, x, 2] = k2; paint[y, x, 3] = 1; obj[y, x] = oid[i]; mat[y, x] = 0
def arm(base, az, L, r0, curl, seed, t, n=170, lean=.25):
    s = np.linspace(0, 1, n); g = np.random.default_rng(seed); p = g.random(4) * 6.28; th = lean + curl * s ** 2.6 + .55 * np.sin(s * 5.2 - t * 1.3 + p[0]) * s + .25 * np.sin(s * 11 - t * 2.1 + p[1]) * s; a = az + .7 * np.sin(s * 2.3 + t * .5 + p[2]) * s; d = np.stack([np.sin(th) * np.cos(a), np.sin(th) * np.sin(a), np.cos(th)], 1); q = np.asarray(base, float) + np.cumsum(d, 0) * L / n; inn = np.stack([np.cos(th) * np.cos(a), np.cos(th) * np.sin(a), -np.sin(th)], 1); return q, r0 * (1 - s) ** .85 + r0 * .03, inn, np.cross(d, inn)
A = lambda q, o: shots.on3(q, o)
SET = {  # x y z azimuth length radius curl
 'circus': [(-34, 40, 0, -.9, 66, 4.4, 3.6), (-30, -42, 0, 1.3, 64, 4.2, 3.9), (-46, 20, 0, -1.3, 54, 2.6, 5.4), (40, -46, 0, 2.2, 60, 3.4, 4.4), (66, 44, 0, 3.6, 56, 3.0, 5.0), (-90, -8, 0, .3, 70, 4.0, 3.9), (96, 24, 0, 3.0, 64, 3.6, 4.6), (-20, 62, 0, -1.6, 50, 2.6, 5.6)] + [(12.6 * math.cos(k * 2 * math.pi / 7 + .2), 12.6 * math.sin(k * 2 * math.pi / 7 + .2), -.4, k * 2 * math.pi / 7 + .2 + math.pi, 9.5, .42, 4.4) for k in range(7)],
 'quadrant': [(386, -566, 0, -1.6, 60, 3.8, 3.7), (372, -616, 0, 1.4, 62, 3.6, 4.0), (398, -625, 0, 1.6, 46, 2.4, 5.4), (300, -585, 0, .1, 66, 3.8, 4.2), (420, -560, 0, -1.7, 50, 2.6, 5.2)] + [(411 - 6 * k, -588.5 + 1.8 * k, -.5, .6 - k * .9, 7.5, .34, 4.6) for k in range(4)],
 'selfridges': [(*A(44, 15.5), 0, -1.2, 44, 2.0, 4.8), (*A(58, -15.5), 0, 1.4, 48, 2.2, 5.0), (*A(76, 16), 0, -1.0, 52, 2.4, 4.6), (*A(98, -16), 0, 1.1, 54, 2.6, 4.4)] + [(*A(q, o), -.5, a, 8.5, .36, 4.6) for q, o, a in ((27, 7.6, -1.6), (33, -7.8, 1.6), (41, 7.2, -1.2), (52, -7.0, 1.8))]}
SUN = {'calm': 176, 'wake': 40, 'gilt': 197, 'dusk': 197, 'hand': 197, 'gilt2': 40, 'crack': 176, 'rot': 191}
def summon(q, act, t, grow=1.):
    """Add the arms to a picture's buffers (a copy)."""
    z = {'calm': 'quadrant', 'wake': 'circus', 'gilt': 'circus', 'dusk': 'circus', 'hand': 'circus', 'gilt2': 'circus', 'crack': 'quadrant', 'rot': 'selfridges'}[act]; cam = q['cam']; R, U, F = shots.basis(*cam[3:6]); f = cam[6] / 36 * W; two = math.floor(t * 12) / 12; C, D, K, E, O, G = [], [], [], [], [], []; g = np.random.default_rng(2); b0, b1, pale = hexc('6a2a78'), hexc('3f6a4e'), hexc('d98a86')
    for i, (x, y, h, az, L, r, cu) in enumerate(SET[z]):
        p, rad, inn, bi = arm((x, y, h - (1 - grow) * L * .8), az, L, r, cu, i, two); n = len(p); w_ = np.linspace(0, 1, n)[:, None]; m = np.clip(.5 + .3 * np.sin(w_ * 23 + i) + .3 * np.sin(w_ * 57 + 2 * i) + g.normal(0, .10, (n, 1)), 0, 1) * (.35 + .65 * w_); C += [p]; D += [rad]; K += [(b0 * (1 - m) + b1 * m) * (.62 + .5 * w_)]; E += [np.zeros(n, bool)]; O += [np.full(n, 4000 + i)]; G += [np.zeros((n, 2))]
        k = np.arange(6, n - 8, 3)
        for sd in (-1, 1): e = (g.random(len(k)) < .10) & (rad[k] > .12); C += [p[k] + inn[k] * rad[k, None] * .84 + bi[k] * rad[k, None] * .42 * sd]; D += [rad[k] * np.where(e, .46, .27)]; K += [np.where(e[:, None], hexc('f3ecc8'), pale)]; E += [e]; O += [np.full(len(k), 4100 + i)]; G += [g.uniform(-.3, .3, (len(k), 2)) + .12 * math.sin(two * 3 + i)]
    P = np.concatenate(C); rad = np.concatenate(D); d = P - cam[:3]; zc = d @ F; ok = zc > .4; zc = np.where(ok, zc, 1); o = {k: q[k].copy() if k in ('z', 'nrm', 'alb', 'obj', 'mat') else q[k] for k in q if k != 'E'}; o['rgb'] = q['rgb'].astype('f4'); o['z'] = o['z'].astype('f4'); o['obj'] = o['obj'].astype('i4'); o['paint'] = np.zeros((H, W, 4), 'f4'); X, Y = d @ R / zc * f + W / 2, -(d @ U) / zc * f + H / 2; Lt = np.array([-.55, .25, .78])
    balls(o['z'], o['nrm'], o['paint'], o['alb'], o['rgb'], o['obj'], o['mat'], X[ok], Y[ok], zc[ok], (f * rad / zc)[ok], rad[ok], np.concatenate(K)[ok].astype('f4'), np.concatenate(E)[ok], np.concatenate(O)[ok], R, U, F, np.concatenate(G)[ok], Lt); return o
def almond(im, x, y, w, h, look, open_, mask=None, col=('f4e9b8', 'e8a010')):
    """One drawn eye."""
    if w < 5: return
    u = np.linspace(-1, 1, 15); up = np.c_[x + u * w, y - (1 - u ** 2) * h * open_]; lo = np.c_[x + u[::-1] * w, y + (1 - u ** 2) * h * open_]; q = (np.r_[up, lo] * 16).astype('i4'); x0, x1, y0, y1 = [int(v) for v in (max(0, x - w - 9), min(W, x + w + 9), max(0, y - h - 9), min(H, y + h + 9))]
    if x1 <= x0 or y1 <= y0: return
    sub = np.ascontiguousarray(im[y0:y1, x0:x1]); old = sub.copy(); of = np.array([x0 * 16, y0 * 16]); m = np.zeros(sub.shape[:2], 'u1'); cv2.fillPoly(m, [q - of], 255, cv2.LINE_AA, 4); k_ = int(x * 7 + y * 13); g = np.random.default_rng(int(w * 3) + int(h)); lay = np.full_like(sub, hexc(col[0])); hh, ww = lay.shape[:2]; gy, gx = np.mgrid[0:hh, 0:ww].astype('f4'); sh = np.clip(((y - y0) - gy) / (h * open_ + 1) * 1.1 + .15 + np.abs(gx + x0 - x) / w * .5, 0, 1); ds = .5 - .25 * (np.cos((gx + x0 + gy + y0) * .7) + np.cos((gx + x0 - gy - y0) * .7)); lay = np.where((ds < sh * .9)[..., None], hexc('b87a6a'), lay).astype('f4'); lay = np.ascontiguousarray(lay)
    for i in range(int(min(16, w / 4))):                                 # bloodshot
        a_ = g.uniform(0, 6.28); p_ = [np.array([x - x0 + math.cos(a_) * w, y - y0 + math.sin(a_) * h])]
        for _ in range(5): p_.append(p_[-1] + (np.array([x - x0, y - y0]) - p_[-1]) * .17 + g.normal(0, w * .035, 2))
        cv2.polylines(lay, [(np.array(p_) * 16).astype('i4')], False, (.72, .05, .10), max(1, int(w * .018)), cv2.LINE_AA, 4)
    r = min(h * .74, w * .5); cx, cy = int((x + look[0] * w * .3 - x0) * 16), int((y + look[1] * h * .25 - y0) * 16); cv2.circle(lay, (cx, cy), int(r * 16), (.25, .02, .05), -1, cv2.LINE_AA, 4); cv2.circle(lay, (cx, cy), int(r * 14), tuple(map(float, hexc(col[1]))), -1, cv2.LINE_AA, 4); cv2.ellipse(lay, (cx, cy), (int(r * 3.4), int(r * 13)), 0, 0, 360, (.02, 0, .03), -1, cv2.LINE_AA, 4); cv2.circle(lay, (cx - int(r * 5), cy - int(r * 5)), int(r * 2.4), (1., 1., .95), -1, cv2.LINE_AA, 4)
    a = m[..., None].astype('f4') / 255; sub[:] = sub * (1 - a) + lay * a; cv2.polylines(sub, [q - of], True, (.04, .01, .08), max(1, int(w * .07)), cv2.LINE_AA, 4)
    if w > 14: cv2.polylines(sub, [((np.c_[x + u * w * 1.12, y - (1 - u ** 2) * h * (open_ * 1.0 + .34) - h * .08]) * 16).astype('i4') - of], False, (.04, .01, .08), max(1, int(w * .05)), cv2.LINE_AA, 4)
    if mask is not None: k = mask[y0:y1, x0:x1, None]; sub[:] = np.where(k, sub, old)
    im[y0:y1, x0:x1] = sub
def windows(im, q, glaze, t, share, look=(0, 0)):
    """The panes look back. share: how many of them."""
    m = (glaze[q['mat'].astype('i4')] & (q['z'] < 75) & (q['z'] > 2.2)).astype('u1'); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), 'u1')); n, lab, st, ce = cv2.connectedComponentsWithStats(m, connectivity=4)
    P = q['cam'][:3]; R, U, F = shots.basis(*q['cam'][3:6]); f = q['cam'][6] / 36 * W
    for i in np.argsort(st[1:, 4])[::-1][:150] + 1:
        x, y, w, h, a = st[i]
        if a < 110 or w > 520 or h > 620 or a < .35 * w * h: continue
        cx, cy = ce[i]; d = float(np.median(q['z'][lab == i][::max(1, a // 50)])) if a < 40000 else float(q['z'][int(cy), int(cx)]); p = P + (F + R * (cx - W / 2) / f - U * (cy - H / 2) / f) * d; key = int(np.floor(p[0] / 1.6)) * 73856093 ^ int(np.floor(p[1] / 1.6)) * 19349663 ^ int(np.floor(p[2] / 2.2)) * 83492791; r = (key % 9973) / 9973
        if r > share: continue
        ph = (t * .9 + r * 37) % 2.6; op = 1 if ph > .22 else abs(ph - .11) / .11; g = ((W / 2 - cx) / W * 1.6 + look[0], (H / 2 - cy) / H * 1.6 + look[1]); almond(im, cx, cy, min(w * .56, h * 1.0), min(h * .34, w * .42), g, max(.06, op), q['z'] > d * .8)
def sigil(im, P, z, ground, act, t, amt):
    cx, cy, Rr = {'calm': (405.5, -588.8, 5.2), 'wake': (0, 0, 13.), 'gilt': (2, 3, 16.), 'dusk': (2, 3, 16.), 'hand': (2, 3, 16.), 'gilt2': (0, 0, 13.), 'crack': (405.5, -588.8, 5.2), 'rot': (*A(43, 0), 6.4)}[act]; m = ground & (z < 70); x, y = P[..., 0][m] - cx, P[..., 1][m] - cy; r = np.hypot(x, y) / Rr; an = np.arctan2(y, x) + t * .10; fw = np.maximum(.012, z[m] / 900 / Rr * 2.2) + .008; ln = lambda d, w=1.: np.clip(1.5 - np.abs(d) / (fw * w), 0, 1); v = np.maximum.reduce([ln(r - 1, 2.6), ln(r - .80), ln(r - .76), ln(r - .30, 1.2)]); c = np.stack([np.cos(an), np.sin(an)], -1) * r[:, None]
    for k in range(7): a, b = k * 2 * math.pi / 7, (k + 3) * 2 * math.pi / 7; p0, p1 = np.array([math.cos(a), math.sin(a)]) * .76, np.array([math.cos(b), math.sin(b)]) * .76; d = p1 - p0; l = math.hypot(*d); v = np.maximum(v, ln((c - p0) @ np.array([-d[1], d[0]]) / l) * (r < .765))
    u = an / (2 * math.pi) * 35; cell = np.floor(u).astype(int); uu, vv = (u - cell - .5) * 2, (r - .90) / .07; band = (np.abs(vv) < 1) & (np.abs(uu) < .7); h = (cell * 7919 % 97); gl = np.minimum(np.where(h % 2, np.abs(uu), np.abs(uu - vv * .6)), np.where(h % 3, np.abs(vv - .5 + (h % 5) * .25), np.abs(np.hypot(uu, vv) - .55))); v = np.maximum(v, band * np.clip(1.6 - gl * 7, 0, 1)); glow = np.exp(-np.abs(r - .9) * 7) * .45 + .25 * (r < .3); q = im[m]; a = np.clip(v * amt * 1.3, 0, 1)[:, None]; col = np.where((r > .7)[:, None], hexc('b8ff4a'), hexc('ff3a4a')); q = q + (col - q) * a + col * (glow * amt * .55)[:, None]; im[m] = np.clip(q, 0, 1)
def warp(im, t, amt):
    """The street stops being straight."""
    y, x = np.mgrid[0:H, 0:W].astype('f4'); u, v = (x - W / 2) / W, (y - H / 2) / W; r = np.hypot(u, v); a = amt * (.55 * np.sin(t * 1.9) + .35 * np.sin(r * 9 - t * 5)) * r * 1.1; s = 1 - amt * .22 * np.sin(r * 11 - t * 6.3) * r; c, d = np.cos(a), np.sin(a); X = (u * c - v * d) * s + amt * .022 * np.sin(v * 15 + t * 3.1); Y = (u * d + v * c) * s + amt * .022 * np.sin(u * 13 - t * 2.7); return cv2.remap(im, (X * W + W / 2).astype('f4'), (Y * W + H / 2).astype('f4'), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
