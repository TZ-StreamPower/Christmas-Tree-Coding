"""Film: the ordinary city. The same picture before anything is wrong with it: a pale lilac and pink dusk, amber lamps on the walls, no ink. k is how far it has gone: 0 calm, 1 too rich, too bright.
Usage (test): dusk.py <npz> <mats> <out.png> <k>"""
import json, math, sys, numpy as np, cv2
import ink, shots; from ink import hexc
def film(x): return np.clip((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0, 1) ** (1 / 2.2)
L = lambda *h: np.stack([hexc(x) for x in h]) ** 2.2
PALE = (L('e6b0a8', 'dcaab8', 'c3a4c6', 'a69cc8', '8f92c0', '7f86b4'), L('cfa9bf', 'bfa5c6', 'aa9dc8', '9696c4', '868dba', '7a83b0')); RICH = (L('ff9a62', 'f2708a', 'b0609e', '75539c', '47407e', '2c2c5c'), L('a86a9c', '8a62a4', '68539a', '4a4284', '34346a', '22254c'))
def heavens(d, t, k):
    el = np.clip(d[..., 2], 0, 1); az = np.arctan2(d[..., 1], d[..., 0]); w = (np.cos(az - math.radians(197)) * .5 + .5) ** 2; e = np.array([0, .06, .17, .34, .60, 1.0]); A, B = [PALE[i] * .78 * (1 - k) + RICH[i] * k for i in (0, 1)]
    c = np.stack([np.interp(el, e, A[:, i]) * w + np.interp(el, e, B[:, i]) * (1 - w) for i in range(3)], -1); Q = np.stack([d[..., 0] / (el + .16) + t * .006, d[..., 1] / (el + .16) * 2.1, np.zeros_like(el)], -1).astype('f4'); n = ink.field(Q, np.ones(el.shape, bool), 1.1, 5, 13., np.zeros(el.shape, 'f4')); m = np.clip((n - .46) * 3.4, 0, 1)[..., None] * np.clip(el * 9, 0, 1)[..., None]; cl = (L('e8b2bc') * .85 * (1 - k) + L('8a4a90') * k); return c * (1 - m * .5) + cl * m * .5
def glare(hot, amt, t):
    """Light that gets in the eye: long rays off every lamp, a flat streak, ghosts across the lens, a veil. hot: linear, over one."""
    H, W = hot.shape[:2]; s = cv2.resize(hot.astype('f4'), (W // 4, H // 4), interpolation=cv2.INTER_AREA); s = s * np.minimum(1, 2.2 / (s.max(-1, keepdims=True) + 1e-4)); o = np.zeros_like(s)
    for i in range(4):
        n = int(130 * (1 if i else 1.9)) | 1; a = math.radians([2, 47, 92, 137][i] + 3 * math.sin(t * 1.7)); kn = np.zeros((n, n), 'f4'); y, x = np.mgrid[0:n, 0:n] - n // 2; u, v = x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a); kn = (np.exp(-np.abs(u) / (n * .13)) * np.clip(1.1 - np.abs(v), 0, 1)).astype('f4'); kn /= kn.sum(); o += cv2.filter2D(s, -1, kn, borderType=cv2.BORDER_CONSTANT) * ((5.2, 2.4, 3.2, 2.4)[i])
    g = cv2.GaussianBlur(s, (0, 0), 3)
    for sc, c in ((-.55, (1, .55, .75)), (-1.2, (.5, .7, 1)), (.42, (.6, 1, .7)), (-.28, (1, .8, .4))): M = np.float32([[sc, 0, W / 8 * (1 - sc)], [0, sc, H / 8 * (1 - sc)]]); o += cv2.GaussianBlur(cv2.warpAffine(g, M, (W // 4, H // 4)), (0, 0), 5) * np.array(c, 'f4') * .55
    o += cv2.GaussianBlur(s, (0, 0), 60) * 2.0; return cv2.resize(o, (W, H), interpolation=cv2.INTER_CUBIC) * amt
def look(P, q, t, k=0., expo=6.2, taint=0.):
    """P: the press of this act, for its tables. Linear light in, a photograph out."""
    H, W = q['z'].shape; cam = q['cam']; R, U, F = shots.basis(*cam[3:6]); f = cam[6] / 36 * W; D = F.astype('f4') + ((P.x - W / 2 + .5) / f)[..., None] * R.astype('f4') - ((P.y - H / 2 + .5) / f)[..., None] * U.astype('f4'); d = D / np.linalg.norm(D, axis=-1, keepdims=True); sky = q['z'] > 2500; mt = q['mat'].astype('i4'); ob = q['obj'].astype('i4'); c = q['rgb'].astype('f4').copy(); fig = P.cls['fig'][mt]; z = np.minimum(q['z'], 5000)
    if fig.any():                                                                                  # dark coats, pale faces with nothing on them
        r = (ob * 7919) % 997; pick = lambda C, i: np.stack([hexc(x) ** 2.2 for x in C])[i % len(C)]; b = np.where((mt == P.i['fig_head'])[..., None], hexc('d9b9a6') ** 2.2, np.where((mt == P.i['fig_hat'])[..., None], pick(('241c22', '3a2a26', '15151c'), r // 5), np.where(((mt == P.i['fig_leg']) | (mt == P.i['fig_shoe']))[..., None], pick(('1c1f2c', '2a2a30', '17171d', '3a3440'), r // 11), pick(('23283a', '5a4a42', '3a2f3a', '6a6258', '20242c', '4e2630', '2b3138', '1a1a22'), r)))); c = np.where(fig[..., None], c * b / .22, c)
    if fig.any() and 'fig_soft' not in P.i:                                                        # a scarf where neck meets coat, for those who come close
        hd = (mt == P.i['fig_head']) & (z < 7)
        for o_ in np.unique(ob[hd]) if hd.any() else ():
            m = hd & (ob == o_)
            if m.sum() > 1500: h_ = cam[2] + D[..., 2][m] * z[m]; lo, hi = np.percentile(h_, (1, 99)); e = np.zeros_like(m); e[m] = h_ < lo + .43 * (hi - lo); c = np.where(e[..., None], q['rgb'].astype('f4') * hexc(('4a1f28', '2c2a33', '51463a')[int(o_) % 3]) ** 2.2 / .22, c)
    for m, h in (('own_skin', 'a68672'), ('own_sleeve', '23283c'), ('own_leg', '232226'), ('own_shoe', '43201f')):
        if m in P.i: c = np.where((mt == P.i[m])[..., None], c * hexc(h) ** 2.2 / .22, c)
    if 'own_skin' in P.i:                                                                          # skin: blood under it at the edges, creases, a little shine from the wet street
        m = mt == P.i['own_skin']
        if m.any(): fr = np.clip(1 - np.abs((q['nrm'].astype('f4') / 127 * -d).sum(-1)), 0, 1); w = cam[:3] + D * z[..., None]; loc = np.stack([(w - cam[:3]) @ v.astype('f4') for v in (R, U, F)], -1).astype('f4'); n = ink.field(loc, m, 90., 4, 5., np.zeros((H, W), 'f4')); n2 = ink.field(loc, m, 420., 3, 8., np.zeros((H, W), 'f4')); sh = (.72 + .55 * n) * (.86 + .28 * n2); c = np.where(m[..., None], c * sh[..., None] * (np.array([1, .96, .92], 'f4') + (np.array([1.08, .78, .70], 'f4') - 1) * fr[..., None] ** 1.5 * .8) * .82, c)
        if m.any(): c = np.where(m[..., None], c * np.array([.97, 1 + .24 * k, 1 - .06 * k], 'f4') * (1 - .10 * k), c)      # the purple of the evening is for the street; hands stay flesh
        if m.any() and taint > 0:                                                                  # what it left under the skin: black veins that draw back as you look
            w_ = ink.field(loc, m, 26., 4, 31., np.zeros((H, W), 'f4')); v_ = np.abs(ink.field(loc + (w_[..., None] - .5) * .03, m, 38., 4, 47., np.zeros((H, W), 'f4')) * 2 - 1); ve = np.clip((.085 * taint - v_) * 26, 0, 1) * np.clip((taint * 1.35 - w_) * 7, 0, 1) * m; bl = np.clip((.30 * taint - v_) * 5, 0, 1) * np.clip((taint * 1.35 - w_) * 5, 0, 1) * m; c = c * (1 - bl[..., None] * np.array([.35, .62, .40], 'f4')) * (1 - .93 * ve[..., None])
    stone = np.array([n.startswith(('stone', 'brick', 'render', 'granite', 'terracotta', 'oxblood', 'concrete')) for n in P.names] + [False])[mt] & ~sky                     # lamps on the ledges wash the walls, as they do all over the West End
    if stone.any():
        N = q['nrm'].astype('f4') / 127; w = cam[:3] + D * z[..., None]; h = np.hypot(N[..., 0], N[..., 1]); az_ = np.round(np.arctan2(N[..., 1], N[..., 0]) / .0698) * .0698; o_ = np.round(cam[:2] / 40) * 40; u = -np.sin(az_) * (w[..., 0] - o_[0]) + np.cos(az_) * (w[..., 1] - o_[1]);      # coarse steps of direction, or the lamps turn to noise on a curved street
        a = np.zeros_like(u)
        for z0, gap, top in ((5.4, 3.5, 3.0), (13.2, 3.5, 2.6), (20.0, 5.2, 2.2)): y = w[..., 2] - z0; v = ((u / gap) % 1 - .5) * gap; a += np.where(y > 0, np.exp(-np.maximum(y, 0) / top * 1.5) * np.exp(-(v / (.30 + .22 * np.maximum(y, 0))) ** 2), 0)
        a = cv2.GaussianBlur((a * (h > .8)).astype('f4'), (0, 0), 2.2) * np.clip(1.5 - z / 110, .25, 1)
        a = a * stone * (h > .8) * np.clip((z - 3) / 5, 0, 1); alb = (q['alb'].astype('f4') / 255) ** 2; c = c + a[..., None].astype('f4') * alb * np.array([.40, .235, .055], 'f4') * (.62 + .9 * k)
    if cam[2] < 1.2 and 'tile' in P.i:                                                            # the passage is tiled, white, with one dark band, as they all are
        w = cam[:3] + D * z[..., None]; N = q['nrm'].astype('f4') / 127; m = ((mt == P.i['tile']) | (mt == P.i.get('white', -1))) & (np.abs(N[..., 2]) < .3) & (w[..., 2] < -.02) & (z < 22)
        if m.any(): h = w[..., 0] * shots.N0[0] + w[..., 1] * shots.N0[1]; r = np.floor(w[..., 2] / .10); hu = h / .20 + (r % 2) * .5; e = np.minimum(.5 - np.abs(hu % 1 - .5) if 0 else (.5 - np.abs(hu % 1 - .5)) * .20, (.5 - np.abs((w[..., 2] / .10) % 1 - .5)) * .10); fw = z / f; j = np.clip(1.3 - e / np.maximum(fw * .9, .0022), 0, 1) * np.clip(1.2 - z / 16, 0, 1); rr = np.modf(np.abs(np.sin(np.floor(hu) * 12.99 + r * 78.2) * 43758.5))[0]; band = np.abs(w[..., 2] + 1.95) < .10; k_ = (1 - .55 * j) * (.94 + .10 * rr); c = np.where(m[..., None], c * k_[..., None] * np.where(band[..., None], np.array([.10, .16, .12], 'f4'), np.array([1.0, .99, .93], 'f4')), c)
    c = c * expo; a = (1 - np.exp(-np.clip(z - 12, 0, 400) / 300))[..., None] * ~sky[..., None]; c = c * (1 - a) + (np.array([.30, .24, .33], 'f4') * (1 - k) + np.array([.20, .13, .30], 'f4') * k) * a; c = np.where(sky[..., None], heavens(d, t, k), c) if sky.any() else c
    lum = c.max(-1, keepdims=True); hot = np.clip(c * np.clip(lum - 1.0, 0, 3) / (lum + 1e-4), 0, 3) * ~sky[..., None] * np.array([1, .80, .50], 'f4'); s = cv2.resize(hot, (W // 8, H // 8), interpolation=cv2.INTER_AREA); g = cv2.GaussianBlur(s, (0, 0), 2) * .30 + cv2.GaussianBlur(s, (0, 0), 9) * .30 + cv2.GaussianBlur(s, (0, 0), 34) * .30; c = c * np.where(lum > 1, np.array([1, .90, .70], 'f4'), 1) + cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC) * (.7 + .6 * k)
    if k > .05: c = c + glare(hot, k ** 2.3 * .85, t)
    o = film(np.maximum(c, 0) * (np.array([1.06, 1.0, 1.05], 'f4') * (1 - k) + np.array([.92, .78, 1.0], 'f4') * k)); y = o.mean(-1, keepdims=True); o = y + (o - y) * (.92 + .42 * k); o = o + np.array([.040, .028, .050], 'f4') * (1 - y) * (1 - .3 * k); return np.clip(o + P.grain[..., None] * .014, 0, 1).astype('f4')
if __name__ == '__main__': q = ink.load(sys.argv[1]); H, W = q['z'].shape; P = ink.Press(W, H, json.load(open(sys.argv[2]))); cv2.imwrite(sys.argv[3], (look(P, q, 8., float(sys.argv[4]))[..., ::-1] * 255).astype('u1'))
