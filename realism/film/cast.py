"""Film: who they are. One function a person: figure, face, clothes, what they carry."""
import math, numpy as np; from people import *
def macro(sex='male', age='young', mus='average', wei='average', hgt=None, race='caucasian', old=0.):
    d = {f'macrodetails/{race}-{sex}-{age}': 1 - old, f'macrodetails/universal-{sex}-{age}-{mus}muscle-{wei}weight': 1.}
    if old: d[f'macrodetails/{race}-{sex}-old'] = old
    if hgt: d[f'macrodetails/height/{sex}-{age}-{mus}muscle-{wei}weight-{hgt[0]}height'] = hgt[1]
    return d
def eyes_at(s):
    return [(P.min(0) + P.max(0)) / 2 for P in (s.P[np.unique([i for f in s.mh.faces(f'helper-{d}-eye') for i in f])] for d in 'lr')]
def face(lips='8a4a44', lipk=.75, blush='b0584a', blk=.45, shade='5a3040', shk=.55, lid=None, lidk=.8, stubble=None, stk=.5, age=0., freck=0., deco=None):
    """paint, laid on in planes the way a comic colourist would: warm cheeks and nose, cool jaw, dark sockets"""
    R_ = [lipk, blk, shk, stk, age]
    def f(s, Q, c, reg):
        lipk, blk, shk, stk, age = R_ if not s.pic else [q * w for q, w in zip(R_, (.62, .30, .42, .55, .22))]      # a real skin needs little paint
        N = None; el, er = eyes_at(s); m = s.P[np.unique([i for f in s.mh.faces('helper-upper-teeth', 'helper-lower-teeth') for i in f])]; mc = np.array([m[:, 0].max(), 0, s.seam()]); y, z = np.abs(Q[:, 1]), Q[:, 2]
        def mix(c, col, k): k = np.clip(k, 0, 1)[:, None]; return c * (1 - k) + hexc(col) * k
        if reg == 'hands':
            tip = np.min([np.linalg.norm(Q - s.J[f'finger{i}-3.{d}____tail'], axis=1) for i in range(1, 6) for d in 'LR'], 0); return mix(mix(c, blush, .5 * np.exp(-(tip / .016) ** 2)), shade, .25 * (np.sin(Q[:, 0] * 260) > .93))
        if reg != 'head': return c
        front = Q[:, 0] > s.hd[0]; r = np.linalg.norm((Q - [0, 0, 0])[:, 1:] * [1, 1] - np.c_[np.where(Q[:, 1] > 0, el[1], er[1]), np.full(len(Q), el[2])], axis=1) * 1.; ck = np.exp(-((y - .046) / .020) ** 2 - ((z - (el[2] - .040)) / .016) ** 2) * front; nose = np.exp(-(y / .013) ** 2 - ((z - (el[2] - .044)) / .015) ** 2) * (Q[:, 0] > el[0] + .012); ear = np.exp(-((y - np.percentile(y[z > el[2] - .06], 98)) / .010) ** 2) * (np.abs(z - el[2] + .02) < .04)
        c = mix(c, blush, blk * np.maximum.reduce([ck, nose * .9, ear * .8])); c = mix(c, shade, shk * np.exp(-(r / .017) ** 2) * front); hol = np.exp(-((y - .050) / .014) ** 2 - ((z - (el[2] - .068) - (y - .05) * .9) / .010) ** 2) * front; c = mix(c, shade, shk * (.5 + .5 * age) * hol); c = mix(c, shade, .55 * smoothstep(s.hd[2] - .012, s.hd[2] - .05, z - np.clip(Q[:, 0] - s.hd[0], 0, .1) * .10) * smoothstep(s.neck[2] - .035, s.neck[2] + .035, z))
        if lid: c = mix(c, lid, lidk * np.exp(-((z - el[2] - .008) / .009) ** 2 - ((y - abs(el[1]) - .004) / .020) ** 2) * front)
        if stubble: k = smoothstep(el[2] - .048, el[2] - .066, z) * smoothstep(s.hd[2] - .04, s.hd[2] - .01, z) * front; c = mix(c, stubble, stk * k)
        u = np.clip(y / .0255, 0, 1); up = .0095 * (1 - u ** 1.6) * (1 - .22 * np.exp(-(y / .0045) ** 2)); lo = .0105 * (1 - u ** 2.0); dz = z - mc[2]; lp = ((dz < up) & (dz > -lo) & (y < .0255)) * front; c = mix(c, lips, lipk * lp); c = mix(c, '2a0f14', (.85 if not s.pic else .5) * (np.abs(dz) < .0012 + .0006 * (1 - u)) * (y < (.027 if not s.pic else .0225)) * front)
        if age:
            for k, (y0, z0, dy, dz_) in enumerate(((.019, -.047, .014, -.028), (.014, -.017, .018, -.005), (.034, .002, .011, .009), (.035, -.004, .011, -.004))): t = np.clip(((y - y0) * dy + (z - el[2] - z0) * dz_) / (dy ** 2 + dz_ ** 2), 0, 1); d = np.hypot(y - y0 - t * dy, z - el[2] - z0 - t * dz_); c = mix(c, shade, age * .8 * np.exp(-(d / .0016) ** 2) * front)
            for k in (.030, .038, .046): c = mix(c, shade, age * .6 * np.exp(-((z - el[2] - k - .003 * np.cos(y * 60)) / .0013) ** 2) * (y < .036) * front)
        if freck: from scipy.spatial import cKDTree; r_ = np.random.default_rng(4); d, i = cKDTree(np.c_[r_.uniform(-.07, .07, 900), r_.uniform(el[2] - .075, el[2] + .02, 900)]).query(np.c_[Q[:, 1], z]); h = np.clip((r_.uniform(.0003, .0011, 900)[i] - d) / .0004, 0, 1); c = mix(c, 'a05a3c', freck * .7 * h * r_.uniform(.3, 1, 900)[i] * np.exp(-((y - .025) / .028) ** 2 - ((z - el[2] + .035) / .014) ** 2) * front)
        return deco(s, Q, c, mix, el, mc) if deco else c
    return f
def brows(s, col, ang=.0, h=.020, w=.0062, l=.024, rise=.004, out=.0012):
    ang, w = ang * .6, w * .70
    t = s.surf(*compact(s.P, s.mh.faces('body'))[:2]); e = eyes_at(s)[0]; u = np.linspace(-1, 1, 9); f = lambda u: (e[1] + .003 + u * l, e[2] + h + rise * (1 - (u - .3) ** 2) + ang * u * .012); th = w * (1 - .75 * smoothstep(-.2, 1, u)) * smoothstep(-1.25, -.8, u); L = [(f(x)[0], f(x)[1] + k * .16) for x, k in zip(u[:-2], th)] + [(f(x)[0], f(x)[1] - k * .16) for x, k in zip(u[-3::-1], th[-3::-1])]; s.patch(t, L, HAIR, hexc(col) * .7, out=out * .4, thick=.003, step=.004, bone='head', both=True); r = np.random.default_rng(6); hairs(s, t, [(g, *(np.array(f(x)) + [0, r.uniform(-.5, .5) * np.interp(x, u, th) * .8]), np.array([.55 + .5 * (x + 1) / 2, .75 - .85 * (x + 1) / 2 + r.normal(0, .12)]), r.uniform(.006, .012), .00036) for g in (1, -1) for x in r.uniform(-.98, .92, int(60 + w * 26000))], col, .0012)
def hairs(s, t, L, col, lift=.002, sag=0.):
    """short single hairs on the face, drawn from the front: (side, y, z, direction, length, radius)"""
    V, G, C, o = [], [], [], 0; r = np.random.default_rng(2)
    for g, y, z, d, l, w in L:
        d = np.array(d) / np.linalg.norm(d); pts = []
        for k in np.linspace(0, 1, 6):
            q = np.array([y, z]) + d * l * k + [0, -sag * k * k]; h = t.ray_cast((1, g * q[0], q[1]), (-1, 0, 0))
            if h[0] is None: break
            pts.append(np.array(h[0]) + [lift * (.3 + math.sin(math.pi * min(k * 1.1, 1))), 0, 0])
        if len(pts) < 4: continue
        u = np.linspace(0, 1, len(pts)); P, F = tube_(pts, w * np.clip(np.minimum(u * 6 + .5, (1 - u) * 2.5), .05, 1), 5); V.append(P); G += [tuple(i + o for i in q) for q in F]; o += len(P); C.append(np.tile(hexc(col) * r.uniform(.6, 1.7), (len(P), 1)))
    if V: s.add(np.concatenate(V), G, HAIR, np.concatenate(C), bone='head')
def lashes(s, col='0c0810', k=1.):
    """the upper lid as one dark stroke with a wing"""
    e = eyes_at(s)
    for c, g in zip(e, (1, -1)): a = np.linspace(-1, 1.25, 12); P = np.c_[c[0] + .0142 - .0060 * a ** 2, c[1] + g * a * .0152, c[2] + .0062 * (1 - np.clip(a, -1, 1) ** 2) + .0010 + .0035 * np.clip(a - .8, 0, 1) * k]; s.tube(P, .0013 * (.5 + .7 * smoothstep(-1, .6, a)) * (1 - .9 * smoothstep(1.0, 1.25, a)), GLOSS, col, 6, bone='head')
def crown(s): P = s.P[:13380]; P = P[P[:, 2] > s.top - .10]; c = (P.min(0) + P.max(0)) / 2; return np.array([c[0], 0, s.top]), (P[:, 0].max() - P[:, 0].min()) / 2, (P[:, 1].max() - P[:, 1].min()) / 2
def collar_up(s, col, r=.070, h=.115, lean=.35, gap=.55, th=.007, z0=-.035, mat=CLOTH, tall_back=.02, pts=.02):
    """a standing collar, open at the throat"""
    c = s.neck + np.array([.012, 0, z0]); a = np.linspace(gap, 2 * math.pi - gap, 34); v = np.linspace(0, 1, 7); P = []
    for t in v:
        for q in a: b = abs(q - math.pi) / math.pi; hh = h + tall_back * (1 - b * 1.6) + pts * smoothstep(.62, .82, b); rr = r * (1.05 + .10 * math.cos(q)) + lean * hh * t ** 1.3 * (.55 + .7 * b ** 2); P.append(c + [rr * 1.12 * math.cos(q), rr * 1.08 * math.sin(q), hh * t - .012 * math.cos(q)])
    n = len(a); F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(6) for j in range(n - 1)]; P, F = run(P, F, ('SOLIDIFY', dict(thickness=th, offset=0)), ('BEVEL', dict(width=.002, segments=1))); s.add(P, F, mat, col)
def coat(s, col, hem, flare=.35, pad=.03, off=.024, wave=.03, lapel=None, lap_col=None, shirt=None, tie=None, buttons=None, depth=.20, fold=.006, pattern=None, back=0., belt=None, double=False, waist=.0, mat=CLOTH, slit=True, pockets=True, wrist=.008, rear=None, trim=.012, cuffs=None):
    """an overcoat or jacket with everything that is sewn on to it"""
    pad, flare, wave, fold, waist, back = pad * .42, flare * .72, wave * .35, fold * .45, waist * .45, back * .6      # pressed
    zt = s.neck[2]; P, F = s.blob([s.top_piece(off, pad, wrist), s.skirt_piece(hem, flare, off + .006, back, wave)], vox=.0072, it=11, fold=fold); zw = s.J['spine04____head'][2] + .03
    if waist: ax = s.J['spine04____head'][0]; arm = np.abs(P[:, 1]) > .24; k = waist * np.exp(-((P[:, 2] - zw) / .09) ** 2) * ~arm; P[:, 0] = ax + (P[:, 0] - ax) * (1 - k); P[:, 1] *= 1 - k
    b_ = s.mh.bi; am = s.weights(P)[:, [i for n, i in b_.items() if n.startswith(('upperarm', 'lowerarm', 'wrist', 'finger', 'meta'))]].sum(1) > .35; z0, z1 = s.J['upperleg01.L____head'][2] - .02, s.J['upperarm01.L____head'][2] - .13; ax = s.J['spine04____head'][0]; zs = np.linspace(z0, z1, 25); hw = np.array([np.percentile(np.abs(P[(np.abs(P[:, 2] - q) < .016) & ~am, 1]), 98) for q in zs]); u_ = (zs - z0) / (z1 - z0); line = hw[0] + (hw[-1] - hw[0]) * u_ - np.sin(u_ * math.pi) * trim; k_ = np.maximum(1, line / hw)
    k_ = np.interp(P[:, 2], zs, np.convolve(np.pad(k_, 2, 'edge'), np.ones(5) / 5, 'valid')); k_ = np.where((P[:, 2] > z0) & (P[:, 2] < z1) & ~am, k_, 1); P[:, 1] *= k_; P[:, 0] = ax + (P[:, 0] - ax) * (1 + (k_ - 1) * .35)      # cut straight from the chest to the hip, not to the waist
    P, dark = tailor(s, P, F, hem); r_ = np.hypot(P[:, 0] - s.neck[0] - .01, P[:, 1]); cap = zt + .016 - (.046 if shirt else .012) * smoothstep(.005, .058, P[:, 0] - s.neck[0]); P[:, 2] = np.where(r_ < .125, np.minimum(P[:, 2], cap + .25 * np.maximum(r_ - .085, 0)), P[:, 2])      # the neck of the coat is open
    fr = P[:, 0] > s.J['root____head'][0] + .02; zv = zt - depth; g = np.exp(-((P[:, 1] - (.05 if double else 0)) / .006) ** 2) * fr * (P[:, 2] < zv); P[:, 0] -= .010 * g; c = np.tile(hexc(col), (len(P), 1)); c = c * ((1 - .8 * g) * dark)[:, None]
    if slit: b = np.exp(-(P[:, 1] / .008) ** 2) * ~fr * (P[:, 2] < s.J['root____head'][2] - .02); P[:, 0] += .02 * b; c *= (1 - .75 * b)[:, None]
    if pattern and not isinstance(pattern, int): c = pattern(P, c)
    s.add(P, F, mat, c); s.skirts = (*s.skirts, len(s.parts) - 1); t = s.surf(P, F); d = depth
    if isinstance(pattern, int): s.pat[len(s.parts) - 1] = chart(s, P, pattern)
    if cuffs: sleeve_ends(s, t, *cuffs)
    if shirt and tie: shirt_collar(s, shirt, tie, zt)
    if shirt: s.patch(t, [(-.046, zt - .006), (.046, zt - .006), (.030, zt - d * .5), (0, zv - .01), (-.030, zt - d * .5)], CLOTH, shirt, out=.003, thick=.004, lift=lambda y, z: .009 * smoothstep(zt - .090, zt - .045, z))
    if tie: s.patch(t, [(-.010, zt - .012), (.010, zt - .012), (.009, zt - .046), (.021, zv - .006), (0, zv - .02), (-.021, zv - .006), (-.009, zt - .046)], GLOSS, tie, out=.009, thick=.006, step=.007, lift=lambda y, z: .005 * (1 - np.clip(np.abs(y) / .02, 0, 1) ** 2))
    lc = lap_col or hexc(col) * 1.35
    if lapel: w = lapel; s.patch(t, [(.040, zt + .012), (.068, zt - .012), (.060 + w * .55, zt - .055), (.054 + w * .42, zt - .070), (.058 + w, zt - .066), (.040 + w * .62, zt - d * .62), (.004 if not double else .012, zv - .012), (.010, zt - d * .62), (.030, zt - .06)], mat if not lap_col else GLOSS, lc, out=.008, thick=.007, both=True, step=.010, lift=lambda y, z: .011 * smoothstep(zt - .105, zt - .050, z) if shirt else 0)
    if buttons:
        n, bc = buttons
        for i in range(n):
            for y in ((-.045, .045) if double else (.0,)): z = zv - .035 - i * .085; h = t.ray_cast((1, y, z), (-1, 0, 0)); h[0] and s.lathe([(.0, -.004), (.011, -.004), (.013, 0), (.011, .004), (.006, .0045), (.0, .003)], np.array(h[0]) + [.004, 0, 0], METAL, bc, 14, tilt=(90, 0))
    if pockets: z = s.J['root____head'][2] - .03; s.patch(t, [(.075, z + .012), (.165, z + .022), (.165, z - .006), (.075, z - .016)], mat, hexc(col) * .8, out=.004, thick=.007, both=True)
    if rear:                                                                                       # the half we follow him by: a yoke, a half belt on two brass buttons, a pleat with the lining showing
        zb = zw - .03; s.patch(t, [(-.105, zb - .026), (.105, zb - .026), (.118, zb), (.105, zb + .026), (-.105, zb + .026), (-.118, zb)], mat, hexc(col) * 1.9, out=.007, thick=.010, back=True, step=.014)
        for y in (-.090, .090): h = t.ray_cast((-1, y, zb), (1, 0, 0)); h[0] and s.lathe([(.0, -.004), (.013, -.004), (.015, 0), (.013, .005), (.006, .0055), (.0, .004)], np.array(h[0]) - [.016, 0, 0], METAL, 'd8ac52', 14, tilt=(-90, 0))
        s.patch(t, [(-.190, zt - .092), (0, zt - .156), (.190, zt - .092), (.190, zt - .086), (0, zt - .149), (-.190, zt - .086)], mat, hexc(col) * .7, out=.002, thick=.004, back=True, step=.007)
        s.patch(t, [(-.007, zb - .04), (.007, zb - .04), (.030, hem + .02), (-.030, hem + .02)], GLOSS, rear, out=.003, thick=.004, back=True, step=.012)
        s.patch(t, [(-.0035, zb + .04), (.0035, zb + .04), (.0035, zt - .15), (-.0035, zt - .15)], mat, hexc(col) * .6, out=.002, thick=.003, back=True, step=.008)
    if belt:
        an = np.arange(72) / 72 * 2 * math.pi; Q = []; ct = np.array([s.J['spine04____head'][0] + .01, 0, zw - .02])
        for dz in (-.022, .022):
            for a in an: D_ = np.array([math.cos(a), math.sin(a), 0]); h = t.ray_cast(tuple(ct + [0, 0, dz] + D_ * .26), tuple(-D_)); Q.append((np.array(h[0]) if h[0] is not None else ct + D_ * .15) + D_ * .006)
        n = 72; Fb = [(j, (j + 1) % n, n + (j + 1) % n, n + j) for j in range(n)]; Q, Fb = run(Q, Fb, ('SOLIDIFY', dict(thickness=.007, offset=0))); s.add(Q, Fb, GLOSS, belt); t2 = s.surf(Q, Fb); s.patch(t2, [(-.03, ct[2] - .03), (.03, ct[2] - .03), (.03, ct[2] + .03), (-.03, ct[2] + .03)], METAL, 'c89a3c', out=.004, thick=.006)
    return P, F, t
def tailor(s, P, F, hem):
    """what makes a coat a coat: a sleeve set into an armhole, creases inside the elbow, a skirt that hangs in folds"""
    b = s.mh.bi; A = s.weights(P)[:, [i for n, i in b.items() if n.startswith(('upperarm', 'lowerarm', 'wrist', 'finger', 'meta'))]].sum(1); N = normals(P, F); P = P.copy(); dark = np.ones(len(P))
    for d, g in (('L', 1), ('R', -1)):
        S_, E_, W_ = [s.J[f'{n}.{d}____head'] for n in ('upperarm01', 'lowerarm01', 'wrist')]; m = P[:, 1] * g > 0; a = unit(E_ - S_); v = (P - S_) @ a - .004; k = np.exp(-(v / .0055) ** 2) * m * (np.linalg.norm(P - S_, axis=1) < .16); rope = np.exp(-((v - .014) / .010) ** 2) * m * (np.linalg.norm(P - S_, axis=1) < .16) * smoothstep(-.02, .05, (P - S_)[:, 2]); P += N * (rope * .0018 - k * .0036)[:, None]; dark *= 1 - .45 * k
        f = unit(W_ - E_); x = np.where((P - E_) @ a < 0, (P - E_) @ a, (P - E_) @ f); w = np.exp(-(x / .085) ** 2) * m * smoothstep(.35, .7, A); inner = .45 + .55 * np.clip(N[:, 0], 0, 1); fo = 1 - 2 * np.abs(np.sin(x * 78 + 2.2 * N[:, 1] * g + 1.2 * np.sin(N[:, 0] * 3 + x * 30))); P += N * (w * inner * fo * .0062)[:, None]; dark *= 1 - .20 * w * inner * np.clip(-fo, 0, 1)
        w = np.exp(-(((P - W_) @ f + .035) / .040) ** 2) * m * smoothstep(.35, .7, A); fo = np.sin(((P - W_) @ f) * 150 + 3 * N[:, 0]); P += N * (w * fo * .0022)[:, None]
    zt = s.J['root____head'][2] + .02; k = np.clip((zt - P[:, 2]) / max(zt - hem, .05), 0, 1) ** 1.25 * (A < .3); an = np.arctan2(P[:, 1], P[:, 0] - s.J['root____head'][0]); r = np.random.default_rng(s.seed + 3); fo = sum(w * (1 - 2 * np.abs(np.sin(an * n * .5 + r.uniform(0, 6) + .5 * np.sin(P[:, 2] * 5)))) for n, w in ((9, .6), (15, .4))); P[:, 2] = np.maximum(P[:, 2], hem + .006); P += N * [1, 1, 0] * (k * fo * .021 * min(1, (zt - hem) / .35))[:, None]; return P, dark * (1 - .16 * k * np.clip(-fo, 0, 1))
def chart(s, P, kind):
    """how the cloth lies: distance round the body, height, and which weave (1 pin stripe, 2 tartan, 3 sequins, 4 window check)"""
    A = s.weights(P)[:, [i for n, i in s.mh.bi.items() if n.startswith(('upperarm', 'lowerarm', 'wrist', 'finger', 'meta'))]].sum(1) > .5; U = np.zeros((len(P), 3)); U[:, 2] = kind; U[:, 1] = P[:, 2]; ax = s.J['spine04____head'][0]; U[:, 0] = np.arctan2(P[:, 1], P[:, 0] - ax) * .165
    for d, g in (('L', 1), ('R', -1)):
        S_, E_, W_ = [s.J[f'{n}.{d}____head'] for n in ('upperarm01', 'lowerarm01', 'wrist')]; m = A & (P[:, 1] * g > 0); f = unit(W_ - S_); f1, f2 = unit(E_ - S_), unit(W_ - E_); L1 = (E_ - S_) @ f1; x = (P - S_) @ f; k1 = smoothstep(L1 - .10, L1 + .10, x)[:, None]; c1 = S_ + ((P - S_) @ f1)[:, None] * f1; c2 = E_ + ((P - E_) @ f2)[:, None] * f2; q = P - (c1 * (1 - k1) + c2 * k1); q = q - (q @ f)[:, None] * f; e = unit(np.cross(f, [1, 0, 0])); U[m, 0] = np.arctan2(q[m] @ e, q[m, 0]) * .060; U[m, 1] = (P[m] - S_) @ f
    return U
def sleeve_ends(s, t, shirt, btn, n=3):
    """a finger of shirt at the wrist, buttons up the seam"""
    for d, g in (('L', 1), ('R', -1)):
        E_, W_ = [s.J[f'{q}.{d}____head'] for q in ('lowerarm01', 'wrist')]; f = unit(W_ - E_); e1 = unit(np.cross(f, [1., 0, 0])); e2 = np.cross(f, e1); a = np.arange(28) / 28 * 2 * math.pi; R = []
        for o, k in ((-.05, .034), (.000, .0345), (.012, .035), (.015, .0335), (.010, .031)): R.append(W_ + f * o + (np.cos(a)[:, None] * e1 * 1.08 + np.sin(a)[:, None] * e2 * .92) * k)
        P = np.concatenate(R); F = [(i * 28 + j, i * 28 + (j + 1) % 28, (i + 1) * 28 + (j + 1) % 28, (i + 1) * 28 + j) for i in range(4) for j in range(28)]; shirt and s.add(P, F, CLOTH, shirt, bone=f'lowerarm02.{d}')
        for i in range(n):
            q = W_ - f * (.022 + .019 * i); D = unit(np.array([-.75, g * .55, .25])); h = t.ray_cast(tuple(q + D * .15), tuple(-D))
            if h[0] is None: continue
            c = np.array(h[0]); nn = np.array(h[1]); X = unit(np.cross(nn, f)); Y = np.cross(nn, X); th = np.arange(12) / 12 * 2 * math.pi; ring = lambda r, z: c + nn * z + (np.cos(th)[:, None] * X + np.sin(th)[:, None] * Y) * r; P = np.concatenate([ring(.0062, -.002), ring(.0068, .002), ring(.0050, .0036), ring(.0005, .0030)]); F = [(a_ * 12 + j, a_ * 12 + (j + 1) % 12, (a_ + 1) * 12 + (j + 1) % 12, (a_ + 1) * 12 + j) for a_ in range(3) for j in range(12)]; s.add(P, F, METAL if btn[0] in 'cd' else GLOSS, btn, bone=f'lowerarm02.{d}')
def shirt_collar(s, shirt, tie, zt):
    """a stand, two points folded over it, a knot pulled up between them"""
    c = s.neck + np.array([.010, 0, .004]); a = np.linspace(.03, 2 * math.pi - .03, 48); k = np.cos(a); fr = np.clip(k, 0, 1); P = []
    for r, h, dn in ((.0610, -.030, 0), (.0600, .012, 0), (.0605, .024, 0), (.0640, .026, 0), (.0690, .012, .010), (.0720, .004, .022)): P += [c + [r * 1.12 * math.cos(q), r * 1.04 * math.sin(q), h - .026 * math.cos(q) - dn * max(0, math.cos(q)) ** 6] for q in a]
    n = len(a); F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(5) for j in range(n - 1)]; P, F = run(P, F, ('SOLIDIFY', dict(thickness=.0028, offset=0)), SUB(1)); s.add(P, F, CLOTH, shirt, bone='neck01')
    x = c[0] + .061 * 1.12; z = c[2] - .027; K = [(x + .004, -.0135, z + .012), (x + .004, .0135, z + .012), (x + .010, .0088, z - .016), (x + .010, -.0088, z - .016), (x + .016, -.0105, z + .008), (x + .016, .0105, z + .008), (x + .0175, .0070, z - .016), (x + .0175, -.0070, z - .016)]; P, F = run(np.array(K), [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], ('BEVEL', dict(width=.003, segments=2)), SUB(1)); s.add(P, F, GLOSS, hexc(tie) * .85, bone='neck01')
def shoulder_straps(s, t, col, btn):
    for g in (1, -1):
        L = []; S_ = s.J['upperarm01.L____head']
        for y in np.linspace(.080, S_[1] - .050, 9): h = t.ray_cast((s.neck[0] - .008, g * y, 2.4), (0, 0, -1)); L.append(np.array(h[0]) + [0, 0, .005])
        s.tube(L, .019, CLOTH, col, 10, flat=.16); s.drop = (*s.drop, len(s.parts) - 1); h = L[1]; s.lathe([(.001, 0), (.0075, 0), (.008, .003), (.004, .005), (.0005, .0052)], h + [0, 0, .001], METAL, btn, 14)
def trousers(s, col, hem=.03, off=.012, wide=1.25, baggy=0., fold=.005, pattern=None, crease=True, zhi=None, cut=0.):
    P, F = s.blob([s.leg_piece(hem, off, wide, zhi, baggy, cut)], vox=.0078, fold=fold * (.5 if cut else 1), seed=40); c = np.tile(hexc(col), (len(P), 1))
    if cut:                                                                                        # pressed: an edge down the front of each leg, a break over the shoe, a little pull at the knee
        N = normals(P, F)
        for d, g in (('L', 1), ('R', -1)):
            h, k, a = [s.J[f'{n}.{d}____head'] for n in ('upperleg01', 'lowerleg01', 'foot')]; m = P[:, 1] * g > 0; y = np.interp(-P[:, 2], [-h[2], -k[2], -a[2]], [h[1], k[1], a[1]]); u = np.clip((h[2] - P[:, 2]) / (h[2] - a[2]), 0, 1.1); e = np.exp(-(np.abs(P[:, 1] - y) / .010) ** 1.3) * m * smoothstep(.12, .30, u); P = P + N * (e * .0085)[:, None]; w = np.exp(-((u - .93) / .05) ** 2) * m; P += N * (w * np.sin(u * 95 + 2 * N[:, 1]) * .0048)[:, None]; w = np.exp(-((u - .50) / .06) ** 2) * m * np.clip(-N[:, 0], 0, 1); P += N * (w * np.sin(u * 80 + 3 * N[:, 1]) * .004)[:, None]
    if pattern and not isinstance(pattern, int): c = pattern(P, c)
    s.add(P, F, CLOTH, c)
    if isinstance(pattern, int):
        U = np.zeros((len(P), 3)); U[:, 2] = pattern; U[:, 1] = P[:, 2]
        for d, g in (('L', 1), ('R', -1)): h, a = [s.J[f'{n}.{d}____head'] for n in ('upperleg01', 'foot')]; m = P[:, 1] * g > 0; u = np.clip((h[2] - P[:, 2]) / (h[2] - a[2]), 0, 1); U[m, 0] = np.arctan2(P[m, 1] - (h[1] + (a[1] - h[1]) * u[m]), P[m, 0] - (h[0] + (a[0] - h[0]) * u[m])) * .075
        s.pat[len(s.parts) - 1] = U
    return P, F
def scarf(s, col, r=.078, fat=.026, tails=(.34, .26), y=.05, tree=None, mat=CLOTH, stripe=None):
    c = s.neck + np.array([.012, 0, .012]); a = np.linspace(0, 2 * math.pi, 40); P, F = s.tube(np.c_[c[0] + r * 1.05 * np.cos(a), c[1] + r * np.sin(a), c[2] + .016 * np.sin(a * 2 + .5) - .022 * np.cos(a)], fat * (1 + .12 * np.sin(a * 7)), mat, col, 14)
    a = a + .4; s.tube(np.c_[c[0] + r * 1.12 * np.cos(a), c[1] + r * 1.05 * np.sin(a), c[2] - .028 + .012 * np.sin(a * 2) - .02 * np.cos(a)], fat * .85, mat, hexc(col) * .85, 12)
    for g, l in zip((1, -1), tails):
        if l and tree: z = c[2] - .02; s.patch(tree, [(g * y - .034, z), (g * y + .034, z), (g * y * 1.25 + .040, z - l), (g * y * 1.25 - .034, z - l - .015)], mat, col, out=.026, thick=.016, step=.016)
def tophat(s, col='120f14', band='5a1420', h=.165, tilt=(5, 3), brim=.055, flare=1.13):
    c, a, b = crown(s); r = max(a, b) * 1.0; o = (a / r * 1.03, b / r * 1.05); c = c - np.array([.004, 0, .058]); f = lambda t, u: .012 * math.sin(t) ** 2 * (1 if u > .82 or u < .25 else 0)
    s.lathe([(r * .9, .010), (r * 1.02, -.003), (r + brim * .6, -.002), (r + brim, .008), (r + brim + .003, .013), (r + brim * .98, .016), (r + brim * .6, .008), (r * 1.04, .008)], c, GLOSS, col, 64, o, tilt, 'head', False, lambda t, u: .020 * math.sin(t) ** 2 - .010 * math.cos(t) ** 2, fine=4); s.lathe([(r * 1.035, .004), (r * 1.0, .05), (r * .985, h * .55), (r * 1.03 * flare * .97, h * .95), (r * 1.03 * flare, h), (r * 1.03 * flare * .96, h + .004), (r * .5, h + .001), (.001, h)], c, GLOSS, col, 72, o, tilt, 'head', False, fine=5); s.lathe([(r * 1.047, .008), (r * 1.018, .046)], c, CLOTH, band, 64, o, tilt, 'head', False)
def glasses(s, col='15121a', r=.021, w=.0016, lens=None, square=0.):
    e = eyes_at(s)
    for c, g in zip(e, (1, -1)):
        a = np.linspace(0, 2 * math.pi, 33); k = 1 / np.maximum(np.abs(np.cos(a)), np.abs(np.sin(a))) if square else 1; k = 1 + (np.minimum(k, 1.25) - 1) * square; x = c[0] + .024; s.tube(np.c_[np.full(33, x), c[1] + g * .003 + r * 1.08 * k * np.cos(a), c[2] - .002 + r * k * np.sin(a)], w, METAL if lens is None else GLOSS, col, 8, bone='head'); s.tube([(x, c[1] + g * (r * 1.1 + .003), c[2] + .004), (x - .03, c[1] + g * .046, c[2] + .004), (x - .11, c[1] + g * .050, c[2] - .002)], w, METAL if lens is None else GLOSS, col, 6, bone='head')
        if lens: s.lathe([(.0001, 0), (r * 1.05, 0), (r * 1.05, .002), (.0001, .003)], np.array([x, c[1] + g * .003, c[2] - .002]), EYE, lens, 28, tilt=(90, 0), bone='head')
    s.tube([(e[0][0] + .024, e[0][1] - r + .003, e[0][2] + .004), (e[0][0] + .029, 0, e[0][2] + .007), (e[0][0] + .024, -e[0][1] + r - .003, e[0][2] + .004)], w, METAL if lens is None else GLOSS, col, 6, bone='head')
def moustache(s, col, w=.036, h=.012, droop=.010, curl=.0):
    t = s.surf(*compact(s.P, s.mh.faces('body'))[:2]); z = s.seam() + .011; u = np.linspace(0, 1, 9); up = [(x * w, z + h * .45 * (1 - x ** 2) - droop * x ** 1.5 + curl * x ** 4) for x in u]; lo = [(x * w, z - h * .55 * (1 - x) - droop * x ** 1.3 + curl * x ** 4 - .001) for x in u[::-1]]; s.patch(t, up + lo, HAIR, hexc(col) * .75, out=.003, thick=.008, step=.005, bone='head', both=True); r = np.random.default_rng(9); L = []
    for g in (1, -1):
        for x in r.uniform(.02, .94, 130): a = np.interp(x, u, [p[1] for p in up]); b = np.interp(x, u, [p[1] for p in lo[::-1]]); k = r.uniform(.25, 1.05); L.append((g, x * w, b + (a - b) * k, np.array([.45 + .9 * x, -.75 * (1 - x) - .5 * droop / .012 * x + curl * 60 * x ** 3]), r.uniform(.009, .017), .0011))
    hairs(s, t, L, col, .0065)
def beard(s, col, full=.02):
    P, F, w = compact(s.P, s.mh.faces('body'), s.mh.W); m = s.seam(); e = eyes_at(s)[0]; y = np.abs(P[:, 1]); k = smoothstep(m + .012 + .5 * np.maximum(y - .03, 0), m - .004 + .7 * np.maximum(y - .03, 0), P[:, 2]) * (P[:, 2] > s.hd[2] - .055) * (P[:, 0] > s.hd[0] - .015) * ~((y < .026) & (np.abs(P[:, 2] - m) < .012)); F = [f for f in F if k[list(f)].min() > .02]; N = normals(s.P, s.mh.faces('body')); 
    Q = s.P + 0; u = np.unique([i for f in s.mh.faces('body') for i in f]); K = np.zeros(len(s.P)); K[u] = k; Q = Q + N * (K * full)[:, None] + np.array([0, 0, -1]) * (K * full * .8)[:, None]; P2, F2 = compact(Q[u], F)[:2]; P2, F2 = run(P2, F2, ('SOLIDIFY', dict(thickness=.012, offset=-1)), ('SUBSURF', dict(levels=2, render_levels=2))); r = np.abs(np.sin(P2[:, 1] * 420 + 2 * np.sin(P2[:, 2] * 60))); s.add(P2 + normals(P2, F2) * ((r - .5) * .003)[:, None], F2, HAIR, hexc(col) * (.5 + .8 * r)[:, None], bone='head')
def bag(s, d, size, col, handle=.16, mat=GLOSS, mark=None, soft=0.):
    """something in the hand, hanging straight"""
    h = s.hand[d]; b = 4 if d == 'L' else 6; L, W_, H_ = size; P = np.array([(x * L / 2, y * W_ / 2 * (1 + soft * (z < 0)), z * H_ / 2) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]); F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]; P, F = run(P, F, ('BEVEL', dict(width=.012, segments=2)), ('SUBSURF', dict(levels=2, render_levels=2, subdivision_type='SIMPLE'))); c = h + [0.02, 0, -handle - H_ / 2]; cc = np.tile(hexc(col), (len(P), 1))
    if mark: cc[(np.abs(P[:, 2] - .0) < H_ * .10)] = hexc(mark)
    s.prop(P + c, F, mat, cc, b)
    for y in (-W_ * .35, W_ * .35): a = np.linspace(0, math.pi, 13); t, f = tube_(np.c_[h[0] + .02 + L * .24 * np.cos(a), np.full(13, h[1] + 0) + y * (1 - np.sin(a) * .8), h[2] - handle - .005 + (handle + .008) * np.sin(a) ** .6], .005); s.prop(t, f, GLOSS, '2a1a14', b)
def tube_(pts, rad, n=8):
    pts = np.asarray(pts, float); rad = np.broadcast_to(rad, len(pts)); T = unit(np.gradient(pts, axis=0)); A = unit(np.cross(T, [0.13, .97, .2])); B = np.cross(T, A); a = np.arange(n) / n * 2 * math.pi; P = (pts[:, None] + (A[:, None] * np.cos(a)[None, :, None] + B[:, None] * np.sin(a)[None, :, None]) * rad[:, None, None]).reshape(-1, 3); m = len(pts); return P, [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)] + [tuple(range(n))[::-1], tuple(range((m - 1) * n, m * n))]
def cane(s, d='R', col='1a1016', knob='d0a040'):
    h = s.hand[d]; b = 6 if d == 'R' else 4; s.prop(*tube_([h + [.03, 0, .05], h + [.05, 0, -h[2] * .5], h + [.07, 0, -h[2] + .01]], [.011, .010, .007], 10), GLOSS, col, b); P, F = tube_([h + [.03, 0, .04], h + [.03, 0, .055], h + [.03, 0, .075], h + [.03, 0, .092], h + [.03, 0, .10]], [.010, .020, .024, .015, .002], 14); s.prop(P, F, METAL, knob, b)
def bell(s, col, hem_r=.05, tree=None): pass
def bun(s, col, at=(-.10, 0, .02), r=.045):
    c = s.hd + np.array([.0, 0, .10]) + np.array(at); u, v = np.meshgrid(np.linspace(0, 2 * math.pi, 40, False), np.linspace(.02, math.pi - .02, 20)); D = np.stack([np.sin(v) * np.cos(u), np.sin(v) * np.sin(u), np.cos(v)], -1).reshape(-1, 3); q = np.abs(np.sin(D[:, 2] * 9 + 3 * np.arctan2(D[:, 1], D[:, 0]))); F = [(i * 40 + j, i * 40 + (j + 1) % 40, (i + 1) * 40 + (j + 1) % 40, (i + 1) * 40 + j) for i in range(19) for j in range(40)]; s.add(c + D * (r * (1 + .10 * q))[:, None], F, HAIR, hexc(col) * (.5 + .8 * q)[:, None], bone='head')
def fur(s, cuts, col, amp=.028, vox=.0075, tip=None):
    """long hair on a hide: locks that hang and overlap"""
    P, F = run(*join(cuts), *VOX(vox, 6)); N = normals(P, F); a = np.arctan2(P[:, 1], P[:, 0]); r = np.abs(np.sin(P[:, 2] * 75 + 2.5 * np.sin(a * 13) + 1.7 * np.sin(a * 29 + P[:, 2] * 40))) * (.6 + .4 * np.abs(np.sin(a * 31 + P[:, 2] * 30))); P = P + N * (r * amp)[:, None] - np.array([0, 0, 1]) * (r * amp * .9)[:, None]; t = hexc(tip or col); s.add(P, F, HAIR, hexc(col) * (.35 + .4 * r)[:, None] + t * (r ** 2)[:, None] * .7)
checks = lambda a, b, k=26: (lambda P, c: c * (1 - .55 * ((np.sin(P[:, 2] * k * 2) > .55) | (np.sin(np.arctan2(P[:, 1], P[:, 0]) * 22) > .6)))[:, None] + hexc(b) * (.8 * ((np.abs(np.sin(P[:, 2] * k)) < .10) | (np.abs(np.sin(np.arctan2(P[:, 1], P[:, 0]) * 11)) < .10)))[:, None])
def poppy(s, P, F, y=.088, z=-.095):
    t = s.surf(P, F); h = t.ray_cast((1, y, s.neck[2] + z), (-1, 0, 0))
    if h[0] is None: return
    c = np.array(h[0]) + [.016, 0, 0]
    for i in range(4): a = i * math.pi / 2 + .4; s.lathe([(.0005, 0), (.007, .0012), (.0125, .0040), (.0128, .0050), (.007, .0024), (.0005, .0014)], c + [.001 * (i % 2), .0085 * math.cos(a), .0085 * math.sin(a)], CLOTH, 'c8141c', 14, tilt=(90, 0), fine=2)
    s.lathe([(.0045, 0), (.0045, .006), (.0005, .0075)], c, GLOSS, '0a0808', 12, tilt=(90, 0))
def gentleman(mh):
    """THE GENTLEMAN. A head above everyone, thin as a railing, collar to his ears. He is in the first picture and the last, and never hurries."""
    sp = macro(old=.55, mus='min', wei='min', hgt=('max', .55)) | {'head/head-rectangular': .6, 'head/head-scale-vert-incr': .5, 'cheek/cheek-bones-incr': .9, 'cheek/cheek-volume-decr': 1., 'cheek/cheek-inner-decr': .6, 'chin/chin-width-incr': .4, 'chin/chin-prominent-incr': .7, 'chin/chin-height-incr': .6, 'chin/chin-bones-incr': .6, 'nose/nose-hump-incr': .8, 'nose/nose-scale-vert-incr': .5, 'nose/nose-scale-depth-incr': .6, 'nose/nose-point-down': .5, 'eyebrows/eyebrows-angle-down': .6, 'forehead/forehead-temple-decr': .6, 'mouth/mouth-scale-horiz-incr': .4, 'mouth/mouth-angles-down': .5, 'armslegs/upperlegs-height-incr': .35, 'armslegs/lowerlegs-height-incr': .35, 'armslegs/hand-fingers-length-incr': .8, 'neck/neck-scale-vert-incr': .5}
    s = Person(mh, sp, head=.98, hands=1.14, feet=1.12, seed=3); s.pic = 'old_lightskinned_male_diffuse'; s.body('cda68e', face(lips='8a5550', blush='a8584a', shade='4a2c44', shk=.7, age=.9, stubble='7a6a72', stk=.25)); s.eyes('8fa3a8'); lashes(s, '2a1a20', 0); brows(s, '6e6a70', ang=.35, w=.010, h=.017); s.hair('short04', '8d888c', grow=1.02, clump=.0025, hat=True); tophat(s)
    P, F, t = coat(s, '27233a', .42, flare=.42, pad=.024, rear='8a1424', off=.022, wave=.05, back=.14, lapel=.052, lap_col='4a1420', shirt='e8e0d2', tie='7a1626', buttons=(4, 'c9a14a'), double=True, waist=.035, depth=.21, fold=.008, cuffs=('e8e0d2', 'c9a14a')); collar_up(s, '3a3350', r=.074, h=.105, lean=.36, gap=.62); poppy(s, P, F); trousers(s, '2b2935', cut=.088); s.shoes('shoes01', '1a1216'); s.pose(stoop=6, hold='R'); cane(s); return s
def lady(mh):
    """THE LADY. Furs, sequins, gloves to the elbow. She keeps her face on; in the other city one half of it is still there."""
    sp = macro('female', wei='min', hgt=('max', .35)) | {'head/head-invertedtriangular': .6, 'cheek/cheek-bones-incr': .8, 'cheek/cheek-volume-decr': .4, 'chin/chin-width-decr': .5, 'nose/nose-scale-horiz-decr': .5, 'nose/nose-point-up': .4, 'mouth/mouth-lowerlip-volume-incr': .7, 'mouth/mouth-upperlip-volume-incr': .6, 'eyes/eye-scale-incr': .9, 'eyes/eye-corner2-up': .7, 'neck/neck-scale-vert-incr': .9, 'neck/neck-scale-horiz-decr': .5, 'armslegs/upperlegs-height-incr': .5, 'armslegs/lowerlegs-height-incr': .5, 'hip/hip-scale-horiz-incr': .3}
    s = Person(mh, sp, head=1.03, hands=1.0, feet=.95, seed=5); s.pic = 'young_lightskinned_female_diffuse3'; s.relief = 0.3; s.face_on = 1; f = face(lips='b0081e', lipk=.98, blush='c8606a', blk=.55, shade='6a3a58', shk=.35, lid='2a4a6a', lidk=.85); s.body('e6bfa8', lambda s, Q, c, reg: np.where((np.abs(Q[:, 1]) > .27)[:, None], hexc('14101a'), c) if reg in ('hands', 'arms') else f(s, Q, c, reg), keep=('head', 'hands', 'arms')); s.eyes('3a8a8a', size=1.02); lashes(s, k=2.4); brows(s, '2a1418', ang=.15, w=.0042, h=.024, rise=.008); s.hair('bob01', '1a0c12', grow=1.05, clump=.0035, strands=600, lock=(.08, .18, .0021)); z0 = s.neck[2]
    P, F = s.blob([s.top_piece(.008, sleeves=False), s.skirt_piece(.02, .16, .012, back=.30, wave=.03, waves=7)], vox=.007, it=11, fold=.0025); P, dk = tailor(s, P, F, .02); c = np.tile(hexc('b8842a'), (len(P), 1)) * dk[:, None]; U = chart(s, P, 3); m = P[:, 2] > z0 - .075; Fk = [f_ for f_ in F if not m[list(f_)].any()]; ix = np.unique([i for f_ in Fk for i in f_]); s.add(*compact(P, Fk), GLOSS, c[ix]); s.pat[len(s.parts) - 1] = U[ix]; s.skirts = (len(s.parts) - 1,)
    a = np.linspace(-2.62, 2.62, 60); b = np.abs(a) / 2.62; c0 = np.array([s.neck[0] - .005, 0, z0 - .075]); st = np.c_[c0[0] - .118 * np.cos(a) * (1 + .15 * b), .215 * np.sin(a) * (1 - .10 * b ** 4), c0[2] + .030 * np.cos(a) - .030 * b ** 2 - .15 * smoothstep(.80, 1., b)]; f1 = tube_(st, .050 + .014 * np.sin(b * 3.1), 16); f2 = tube_(st + [0, 0, -.052], .046 + .012 * np.sin(b * 3.1), 16); fur(s, [f1, f2], 'b8a49c', amp=.026, tip='fff4ea')
    for k, r in enumerate((.058, .068, .080)):
        if k == 0: tb = s.surf(*compact(s.P, s.mh.faces('body'))[:2]); a = np.arange(9) / 8 * math.pi; ball_ = [(.0052 * math.sin(q) + 1e-4, -.0052 * math.cos(q)) for q in a]
        q = np.linspace(0, 2 * math.pi, 400); L = []
        for x in q: p = s.neck + [.012 + (r + .05) * math.cos(x), (r + .05) * math.sin(x), .018 - k * .013 - (.022 + .013 * k) * max(0, math.cos(x)) ** 2]; h = tb.find_nearest(Vector(p - np.array([.05 * math.cos(x), .05 * math.sin(x), 0]))); L.append(np.array(h[0]) + np.array(h[1]) * .0048)
        L = np.array(L); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]; n = int(d[-1] / .0106)
        for u in np.arange(n) / n * d[-1]: s.lathe(ball_, [np.interp(u, d, L[:, j]) for j in range(3)], EYE, 'efe6da', 12)
    for g in (1, -1): e = eyes_at(s)[0]; s.tube([(s.hd[0] + .012, g * .073, e[2] - .045), (s.hd[0] + .012, g * .074, e[2] - .07), (s.hd[0] + .012, g * .074, e[2] - .10)], [.003, .008, .002], METAL, 'e0b048', 8, bone='head')
    s.shoes('shoes02', '9a1020', sole='14080c', point=1); s.pose(arms=(.08, .16), hold='L'); bag(s, 'L', (.19, .05, .11), '9a1020', handle=.10); return s
def banker(mh):
    """THE BANKER. All shoulder and no neck; the suit is wider than the man."""
    sp = macro(old=.25, mus='max', hgt=('max', .3)) | {'head/head-square': .8, 'head/head-fat-incr': .3, 'chin/chin-width-incr': .9, 'chin/chin-prominent-incr': .5, 'chin/chin-jaw-drop-incr': .5, 'chin/chin-cleft-incr': .8, 'nose/nose-scale-horiz-incr': .3, 'mouth/mouth-scale-horiz-incr': .5, 'mouth/mouth-angles-down': .5, 'neck/neck-scale-vert-decr': .7, 'neck/neck-scale-horiz-incr': .6, 'torso/torso-vshape-incr': .7, 'eyes/eye-scale-decr': .4}
    s = Person(mh, sp, head=.93, hands=1.18, feet=1.05, seed=8); s.pic = 'middleage_lightskinned_male_diffuse'; s.relief = 0.6; s.body('d9a58a', face(lips='a8604e', blush='c85a48', blk=.7, stubble='5a5a72', stk=.45, age=.45)); s.eyes('5a6a7a'); lashes(s, '2a1a14', 0); brows(s, '2a1c18', ang=.55, w=.010, h=.016); s.hair('short01', '2a1a14', grow=1.01, clump=.002); glasses(s, 'c8a050', r=.019)
    pin = lambda P, c: c * (1 + 1.3 * (np.abs(np.sin(np.where(np.abs(P[:, 1]) > .27, P[:, 0], P[:, 1]) * 95)) < .09))[:, None]; P, F, t = coat(s, '232c4a', .80, flare=.10, pad=.062, off=.022, wave=.0, lapel=.062, shirt='f0ece2', tie='c81e2e', buttons=(2, '15121a'), waist=.06, depth=.27, fold=.006, pattern=1, slit=False, cuffs=('f0ece2', '15121a')); zt = s.neck[2]; s.patch(t, [(.095, zt - .185), (.140, zt - .180), (.141, zt - .172), (.128, zt - .150), (.117, zt - .168), (.106, zt - .152), (.095, zt - .176)], CLOTH, 'f4efe6', out=.004, thick=.004, step=.006); trousers(s, '232c4a', cut=.098, pattern=1); s.shoes('shoes01', '3a1a12'); s.pose(arms=(.05, .18), hold='R'); bag(s, 'R', (.42, .10, .30), '4a2214', handle=.07); return s
def raver(mh):
    """THE GIRL IN THE BIG COAT. Headphones, neon hair, a jacket like a cloud on legs like sticks."""
    sp = macro('female', wei='min', race='asian') | {'head/head-round': .5, 'head/head-oval': .4, 'eyes/eye-scale-incr': 1., 'chin/chin-width-decr': .5, 'nose/nose-scale-vert-decr': .4, 'nose/nose-point-up': .5, 'mouth/mouth-lowerlip-volume-incr': .5, 'mouth/mouth-scale-horiz-decr': .3, 'neck/neck-scale-horiz-decr': .4, 'armslegs/upperlegs-height-incr': .3}
    s = Person(mh, sp, head=1.10, hands=1.08, feet=1.28, seed=11); s.pic = 'young_lightskinned_female_diffuse2'; s.relief = 0.3; s.body('e8bd9c', face(lips='c84a6a', blush='e8605a', blk=.75, shade='7a4a6a', shk=.3, lid='e83a9a', lidk=.9, freck=.6)); s.eyes('3a2418', size=1.03); lashes(s, k=2.); brows(s, '1a1014', ang=.2, w=.006, h=.021); s.hair('long01', '12101c', grow=1.05, clump=.004, tip='ff2a8a', push=.062, cut=.62, strands=800, lock=(.10, .30, .0024))
    q = s.top_piece(.042, .0, .02, zlo=s.J['root____head'][2] - .02); P, F = run(*q, *VOX(.010, 10)); N = normals(P, F); arm = np.abs(P[:, 1]) > .19; ax = unit(s.J['wrist.L____head'] - s.J['upperarm01.L____head']); u = np.where(arm, np.abs((np.c_[P[:, 0], np.abs(P[:, 1]), P[:, 2]] - s.J['upperarm01.L____head']) @ ax), P[:, 2]); b = np.abs(np.sin(u * math.pi / .075)); P = P + N * ((b ** .6 - .6) * .038 + ridge(P, 4, 40) * .003)[:, None]; g = np.exp(-(P[:, 1] / .007) ** 2) * (P[:, 0] > 0); c = hexc('ffc414') * (.45 + .6 * b[:, None] ** .5); c[(P[:, 2] < s.J['root____head'][2] + .16) & ~arm] *= hexc('5a40ff') / hexc('ffc414'); s.add(P, F, GLOSS, c * (1 - .85 * g[:, None])); scarf(s, 'ffb010', r=.085, fat=.034, tails=(0, 0), mat=GLOSS)
    c, a, b_ = crown(s); 
    for g in (1, -1): s.lathe([(.001, -.018), (.030, -.018), (.036, -.008), (.036, .008), (.028, .018), (.001, .020)], np.array([s.hd[0] + .008, g * (b_ + .020), eyes_at(s)[0][2] - .010]), GLOSS, '15e0d0', 28, tilt=(0, 90), bone='head')
    a_ = np.linspace(0, math.pi, 24); s.tube(np.c_[np.full(24, s.hd[0] + .008), (b_ + .022) * np.cos(a_), eyes_at(s)[0][2] + (s.top - eyes_at(s)[0][2] + .020) * np.sin(a_)], .010, GLOSS, 'f0f0f4', 10, bone='head', flat=2.)
    trousers(s, '1a1626', hem=.055, off=.007, wide=1.0, fold=.002); s.shoes('shoes03', 'f4f0ff', sole='ff3a7a'); s.pose(stoop=5, curl=(20, 30, 20), arms=(.10, .42)); return s
def courier(mh):
    """THE COURIER. A box on his back as big as he is; the only one working."""
    sp = macro(race='african', mus='average', wei='min', hgt=('max', .25)) | {'head/head-oval': .5, 'cheek/cheek-bones-incr': .5, 'chin/chin-prominent-incr': .4, 'nose/nose-scale-vert-decr': .2, 'neck/neck-scale-vert-incr': .3, 'armslegs/upperlegs-height-incr': .4, 'armslegs/lowerlegs-height-incr': .3}
    s = Person(mh, sp, head=1.04, hands=1.16, feet=1.22, seed=14); s.pic = 'young_darkskinned_male_diffuse'; s.relief = 0.6; s.body('7a4a34', face(lips='8a4a48', blush='9a3a2a', shade='2a1428', shk=.5, lipk=.5)); s.eyes('2a1610'); lashes(s, '100808', .0); brows(s, '100a0c', ang=.15, w=.008, h=.019); s.hair('afro01', '17100f', grow=1.0, clump=.003, strands=0); s.curls(*s.parts[-1][:2], '1c1312', n=3200, w=.0012)
    P, F, t = coat(s, '1a8a74', .84, flare=.10, pad=.02, off=.032, wave=.02, depth=.12, fold=.010, slit=False, pockets=True, wrist=.014); s.patch(t, [(-.15, 1.14 / 1.75 * s.top), (.15, 1.14 / 1.75 * s.top), (.15, 1.17 / 1.75 * s.top), (-.15, 1.17 / 1.75 * s.top)], METAL, 'e8f0f0', out=.004, thick=.004); scarf(s, '14705e', r=.092, fat=.036, tails=(0, 0)); trousers(s, '3a3a4a', hem=.05, off=.03, wide=1.35, baggy=.12, fold=.008); s.shoes('shoes03', 'e84a1a', sole='f4f0e8')
    z = s.neck[2] - .30; sz = .21; P = np.array([(x * sz * .95, y * sz * 1.05, q * sz * 1.15) for x in (-1, 1) for y in (-1, 1) for q in (-1, 1)]); P, F = run(P, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], ('BEVEL', dict(width=.018, segments=2)), ('SUBSURF', dict(levels=4, render_levels=4, subdivision_type='SIMPLE'))); c = np.tile(hexc('18c0a0'), (len(P), 1)); c[np.abs(P[:, 2] + .10) < .022] = hexc('f0f4f0'); c[P[:, 2] > sz * .98] *= .6; s.add(P + [s.neck[0] - .36, 0, z], F, CLOTH, c, bone='spine02')
    s.patch(t, [(.085, s.neck[2] + .02), (.125, s.neck[2] + .02), (.135, s.neck[2] - .16), (.165, s.neck[2] - .36), (.135, s.neck[2] - .36), (.095, s.neck[2] - .16)], CLOTH, '10201e', out=.006, thick=.010, both=True)
    s.pose(stoop=9, curl=(25, 35, 25), arms=(.08, .16)); return s
def widow(mh):
    """THE OLD WOMAN. She has seen the street like this before."""
    sp = macro('female', age='old', wei='max', hgt=('min', .55)) | {'head/head-age-incr': .8, 'nose/nose-hump-incr': .9, 'nose/nose-point-down': .8, 'nose/nose-scale-depth-incr': .5, 'chin/chin-prominent-incr': .9, 'chin/chin-width-decr': .4, 'cheek/cheek-bones-incr': .7, 'mouth/mouth-scale-horiz-incr': .3, 'mouth/mouth-lowerlip-volume-decr': .6}
    s = Person(mh, sp, head=1.10, hands=1.12, feet=1.05, seed=17); s.pic = 'old_lightskinned_female_diffuse'; s.relief = 0.7; s.body('d8a890', face(lips='9a5054', blush='c04a4a', blk=.8, shade='5a3450', shk=.6, age=1.)); s.eyes('5a7a9a'); lashes(s, '3a2a2a', 0); brows(s, 'a8a0a0', ang=-.4, w=.006); glasses(s, '8a2a3a', r=.022, w=.0024)
    c, a, b = crown(s); hc = s.hd + np.array([-.006, 0, .075]); f = s.mh.faces('body'); m = [q for q in f if (lambda p: p[2] > s.hd[2] - .05 and (p[0] < s.hd[0] + .045 + max(0, p[2] - eyes_at(s)[0][2] - .035) * 1.4))(s.P[list(q)].mean(0)) and s.mh.W[list(q)][:, s.mh.bi['head']].mean() > .2]; P, G = compact(s.P + s.N * .014, m)[:2]; P, G = run(P, G, ('SOLIDIFY', dict(thickness=.010, offset=1)), *VOX(.006, 14)); P = P + normals(P, G) * (ridge(P, 3, 24) * .004)[:, None]; dots = np.sin(P[:, 0] * 230) * np.sin(P[:, 1] * 230) * np.sin(P[:, 2] * 230); s.add(P, G, CLOTH, 'a01830', bone='head'); U = np.zeros((len(P), 3)); U[:, 2] = 5; U[:, 1] = P[:, 2]; U[:, 0] = np.arctan2(P[:, 1], P[:, 0] - hc[0]) * .095; s.pat[len(s.parts) - 1] = U; s.tube([s.hd + [.055, .03, -.052], s.hd + [.075, 0, -.066], s.hd + [.055, -.03, -.052]], [.010, .016, .010], CLOTH, 'a01830', 10, bone='head')
    coat(s, '5a4a5a', .30, flare=.30, pad=.0, off=.040, wave=.03, lapel=.045, shirt='8a7a6a', buttons=(4, 'b8a080'), depth=.15, fold=.009, pattern=4, cuffs=(None, 'b8a080', 2)); trousers(s, '8a7466', off=.007, wide=1.); s.shoes('shoes01', '3a2420'); s.pose(stoop=26, curl=(50, 60, 40), arms=(.16, .16), hold='LR'); bag(s, 'L', (.34, .16, .34), 'c8b48a', handle=.12, mat=CLOTH, mark='a01830'); bag(s, 'R', (.30, .14, .30), '3a6a4a', handle=.12, mat=CLOTH); return s
def bobby(mh):
    """THE CONSTABLE. The helmet makes him taller than the doors. He is looking at you."""
    sp = macro(mus='max', hgt=('max', .45), old=.3) | {'head/head-rectangular': .8, 'chin/chin-width-incr': 1., 'chin/chin-height-incr': .7, 'chin/chin-prominent-incr': .8, 'nose/nose-scale-horiz-incr': .5, 'nose/nose-hump-incr': .4, 'eyes/eye-scale-decr': .3, 'neck/neck-scale-horiz-incr': .5}
    s = Person(mh, sp, head=1.0, hands=1.16, feet=1.18, seed=21); s.pic = 'middleage_lightskinned_male_diffuse2'; s.relief = 0.6; s.body('d8a088', face(lips='9a5a50', blush='c8503c', blk=.8, stubble='4a3a3a', stk=.35, age=.4)); s.eyes('4a6a8a'); lashes(s, '2a1a14', 0); brows(s, '4a2a18', ang=.6, w=.011, h=.015); s.hair('short04', '4a2a18', grow=1.0, clump=.002, hat=True); moustache(s, '5a3018', w=.040, h=.018, droop=.012)
    c, a, b = crown(s); r = max(a, b); o = (a / r * 1.12, b / r * 1.06); h0 = c - np.array([0, 0, .060]); s.lathe([(r * .98, 0), (r + .038, -.012), (r + .040, -.006), (r * 1.06, .012), (r * 1.10, .05), (r * 1.06, .105), (r * .90, .160), (r * .62, .200), (r * .30, .222), (.018, .230), (.022, .240), (.012, .252), (.001, .255)], h0, CLOTH, '141a30', 72, o, (6, 0), 'head', False, fine=6); s.lathe([(r * 1.115, .030), (r * 1.12, .040)], h0, METAL, 'c8ccd4', 56, o, (6, 0), 'head', False); a_ = np.linspace(0, 2 * math.pi, 17)[:-1]; st = [((.036 if i % 2 == 0 else .022) * math.sin(q), h0[2] + .092 + (.040 if i % 2 == 0 else .024) * math.cos(q)) for i, q in enumerate(a_)]; P, F = s.parts[-2][0], s.parts[-2][1]; s.patch(s.surf(P, F), st, METAL, 'd8dce4', out=.004, thick=.005, step=.008, bone='head'); e = eyes_at(s)[0]; a_ = np.linspace(-1, 1, 25); s.tube(np.c_[s.hd[0] + .010 + .052 * (1 - a_ ** 2), .078 * np.sin(a_ * 1.57), s.hd[2] - .062 + .165 * np.abs(a_) ** 1.8], .0035, GLOSS, '0c0a10', 8, bone='head', flat=1.8)
    coat(s, '141a30', .44, flare=.30, pad=.05, off=.026, wave=.02, buttons=(5, 'd0d4dc'), depth=.03, fold=.007, belt='0c0a10', waist=.05, cuffs=(None, 'd0d4dc', 2)); collar_up(s, '18203a', r=.068, h=.050, lean=.12, gap=.07, tall_back=.004, pts=0, z0=-.022); t = s.surf(*s.parts[s.skirts[-1]][:2]); shoulder_straps(s, t, '1c2442', 'd0d4dc'); zc = s.neck[2] - .16; L = [np.array(t.ray_cast((1, y, zc - .055 * math.sin(math.pi * k)), (-1, 0, 0))[0]) + [.004, 0, 0] for k, y in zip(np.linspace(0, 1, 14), np.linspace(.004, .125, 14))]; s.tube(L, .0022, METAL, 'd0d4dc', 6); s.patch(t, [(.090, zc + .006), (.160, zc + .008), (.160, zc - .080), (.090, zc - .082)], CLOTH, '1c2442', out=.002, thick=.004, both=True); trousers(s, '12141f', cut=.092); s.shoes('shoes01', '0e0c10'); s.pose(curl=(40, 55, 35), arms=(.02, .16)); return s
def redhead(mh):
    """THE WOMAN IN THE TRENCH COAT. Always walking the other way."""
    sp = macro('female', hgt=('max', .2)) | {'head/head-diamond': .6, 'cheek/cheek-bones-incr': .8, 'chin/chin-prominent-incr': .3, 'nose/nose-scale-vert-incr': .2, 'nose/nose-hump-incr': .25, 'eyes/eye-scale-incr': .6, 'mouth/mouth-lowerlip-volume-incr': .5, 'armslegs/upperlegs-height-incr': .5, 'armslegs/lowerlegs-height-incr': .4, 'neck/neck-scale-vert-incr': .5}
    s = Person(mh, sp, head=1.03, hands=1.16, feet=1.0, seed=24); s.pic = 'young_lightskinned_female_diffuse'; s.relief = 0.3; s.body('e8c0a8', face(lips='a83a3a', blush='d86a50', blk=.6, shade='6a3a4a', shk=.4, lid='6a4a3a', lidk=.5, freck=.9)); s.eyes('4a8a5a', size=1.02); lashes(s, k=1.2); brows(s, '8a3a18', ang=-.1, w=.006, h=.022); s.hair('long01', 'b8380c', grow=1.05, clump=.004, strands=800, lock=(.10, .30, .0024))
    coat(s, 'b8925a', .46, flare=.45, pad=.035, off=.024, wave=.05, lapel=.065, shirt='2a2030', buttons=(3, '3a2414'), double=True, depth=.20, fold=.008, belt='6a4420', waist=.16, cuffs=(None, '3a2414', 2)); collar_up(s, 'b8925a', r=.074, h=.055, lean=.55, gap=.75, tall_back=-.012); shoulder_straps(s, s.surf(*s.parts[s.skirts[-1]][:2]), 'b08a54', '3a2414'); trousers(s, '20202c', off=.005, wide=1.0); s.shoes('shoes04', '2a1410'); s.pose(arms=(.17, .26), hold='R'); h = s.hand['R']; P, F = tube_([h + [-.10, 0, .10], h + [0, 0, .01], h + [.06, 0, -.05], h + [.20, 0, -.19], h + [.42, 0, -.41], h + [.48, 0, -.47]], [.007, .008, .030, .034, .010, .003], 12); s.prop(P, F, GLOSS, 'c01a2a', 6); return s
def mogul(mh):
    """THE LANDLORD. A camel coat the size of a door with a very small head on it, and tiny shoes."""
    sp = macro(old=.45, wei='max', mus='average', hgt=('max', .35)) | {'head/head-fat-incr': 1., 'head/head-round': .5, 'neck/neck-double-incr': 1., 'neck/neck-scale-vert-decr': .9, 'stomach/stomach-pregnant-incr': .9, 'nose/nose-scale-horiz-incr': .7, 'nose/nose-volume-incr': .7, 'cheek/cheek-volume-incr': 1., 'eyes/eye-scale-decr': .7, 'torso/torso-scale-horiz-incr': 1., 'torso/torso-scale-depth-incr': 1., 'mouth/mouth-angles-down': .6, 'chin/chin-width-incr': .7}
    s = Person(mh, sp, head=.92, hands=1.08, feet=.95, seed=27); s.pic = 'old_lightskinned_male_diffuse2'; s.body('e0a48c', face(lips='a84a48', blush='d8483c', blk=.9, shade='6a3444', shk=.5, age=.6)); s.eyes('4a3a2a'); lashes(s, '2a1a14', 0); brows(s, 'd8d0c8', ang=.7, w=.012, h=.016); moustache(s, 'e0d8d0', w=.042, h=.016, droop=.002, curl=.012); s.hair('short04', 'd8d0c8', grow=1.0, clump=.002, hat=True)
    c, a, b = crown(s); r = max(a, b); o = (a / r * 1.05, b / r * 1.05); h0 = c - np.array([.004, 0, .052]); s.lathe([(r * .95, .002), (r * 1.06, -.002), (r + .036, .002), (r + .044, .012), (r + .040, .015), (r * 1.06, .008), (r * 1.07, .045), (r * .98, .085), (r * .70, .112), (r * .3, .122), (.001, .124)], h0, CLOTH, '1c161a', 72, o, (4, 2), 'head', False, fine=6); s.lathe([(r * 1.075, .012), (r * 1.08, .034)], h0, GLOSS, '3a1a20', 56, o, (4, 2), 'head', False)
    P, F, t = coat(s, 'b88446', .38, flare=.12, pad=.06, off=.040, wave=.015, lapel=.085, lap_col='3a1c12', shirt='f0e8dc', tie='2a6a4a', buttons=(3, '3a1c12'), double=True, depth=.27, fold=.008, cuffs=('f0e8dc', '3a1c12')); scarf(s, '8a1420', r=.088, fat=.028, tails=(.42, .34), y=.075, tree=t); trousers(s, '2a2428', cut=.094); s.shoes('shoes01', '140e10'); s.pose(arms=(.05, .30), hold='L'); cane(s, 'L'); return s
def punk(mh):
    """THE LAST PUNK. The King's Road, forty years on, still sixteen."""
    sp = macro(mus='min', wei='min') | {'head/head-triangular': .4, 'cheek/cheek-bones-incr': .9, 'cheek/cheek-volume-decr': .8, 'chin/chin-width-decr': .3, 'chin/chin-prominent-incr': .4, 'nose/nose-scale-vert-incr': .3, 'nose/nose-point-up': .3, 'neck/neck-scale-vert-incr': .6, 'armslegs/upperlegs-height-incr': .3, 'eyes/eye-scale-incr': .4}
    s = Person(mh, sp, head=1.04, hands=1.16, feet=1.35, seed=30); s.pic = 'young_lightskinned_male_diffuse'; s.relief = 0.3; s.body('dcb8a4', face(lips='8a4a50', blush='b85a5a', shade='3a2040', shk=.8, lid='14080f', lidk=.9)); s.eyes('6a9a7a'); lashes(s, k=.8); brows(s, '1a0f10', ang=.4, w=.008); c, a, b = crown(s)
    for i, q in enumerate(np.linspace(.62, 2.95, 13)): p = s.hd + np.array([.012, 0, .085]) + np.array([math.cos(q) * .0, 0, 0]); d = np.array([math.cos(q), 0, math.sin(q)]); r0 = .088 + .012 * math.sin(q); l = .17 * (.65 + .35 * math.sin(min(max(q, 0), 3.1)) + .06 * (i % 2)); s.tube([p + d * (r0 - .02), p + d * (r0 + l * .4), p + d * (r0 + l * .75) + [-.01, 0, 0], p + d * (r0 + l) + [-.028, 0, 0]], [.026, .023, .013, .001], HAIR, np.repeat(np.array([hexc('0a8a3a'), hexc('18e04a'), hexc('b0ff30'), hexc('f0ff60')]), 10, 0), 10, bone='head', flat=.45)
    P, F, t = coat(s, '15121a', .92, flare=.0, pad=.045, off=.020, wave=.0, lapel=.055, shirt='d8d0c8', depth=.24, fold=.010, slit=False, mat=GLOSS, waist=.05); r_ = np.random.default_rng(3)
    for y in np.linspace(.09, .19, 5):
        for g in (1, -1): h = t.ray_cast((s.neck[0] + .02, g * y, 2.2), (0, 0, -1)); h[0] and s.lathe([(.007, 0), (.005, .006), (.0005, .022)], np.array(h[0]), METAL, 'd0d4dc', 8)
    tart = lambda P, c: (lambda u, v: hexc('b01020') * (1 - .75 * ((np.abs(np.sin(u)) < .28) | (np.abs(np.sin(v)) < .28)))[:, None] + hexc('f0d040') * (.7 * ((np.abs(np.cos(u)) < .07) | (np.abs(np.cos(v)) < .07)))[:, None])(P[:, 2] * 42, np.where(np.abs(P[:, 0]) > .03, P[:, 1], P[:, 0]) * 48); trousers(s, 'b01020', hem=.10, off=.010, wide=1.0, fold=.006, pattern=2); s.shoes('shoes03', '120c0e', sole='e8c020'); s.pose(stoop=8, curl=(40, 50, 35), arms=(.04, .22)); return s
def discs(C, N, r, th, n=11, seed=1, tilt=.35):
    """many coins at once: centres, the way each faces, radius"""
    q = np.random.default_rng(seed); C, N = np.asarray(C, float), unit(np.asarray(N, float) + q.normal(0, 1, (len(C), 3)) * [1, 1, .5] * np.broadcast_to(tilt, len(C))[:, None]); m = len(C); up = np.array([0, 0, 1.]); A = unit(np.cross(N, up)); B = np.cross(N, A); a = np.arange(n) / n * 2 * math.pi; r = np.broadcast_to(r, m)[:, None, None]
    e = A[:, None] * np.cos(a)[None, :, None] + B[:, None] * np.sin(a)[None, :, None]; rings = [C[:, None] + e * r + N[:, None] * th, C[:, None] + e * r * .80 + N[:, None] * th * 1.05, C[:, None] + e * r * .76 + N[:, None] * th * .35, C[:, None] + e * r - N[:, None] * th]; P = np.stack(rings, 1).reshape(m, -1, 3); k = np.arange(n); k2 = (k + 1) % n
    f = [(3 * n + i, 3 * n + j, j, i) for i, j in zip(k, k2)] + [(i, j, n + j, n + i) for i, j in zip(k, k2)] + [(n + i, n + j, 2 * n + j, 2 * n + i) for i, j in zip(k, k2)] + [tuple(2 * n + k), tuple(3 * n + k[::-1])]; o = 4 * n; return P.reshape(-1, 3), [tuple(int(v) + i * o for v in g) for i in range(m) for g in f], o
def gilded(mh):
    """THE GILDED ONE. Everything the street ever sold, worn at once: sovereigns, watch chains, the drops off a hotel chandelier. Gold leaf where there was skin. She does not walk, she is pulled. Under it somebody has been a long time in the river."""
    sp = macro('female', wei='min', hgt=('max', .45)) | {'head/head-oval': .6, 'cheek/cheek-bones-incr': 1., 'cheek/cheek-volume-decr': .8, 'eyes/eye-scale-incr': .9, 'eyes/eye-corner2-up': .6, 'mouth/mouth-lowerlip-volume-incr': .5, 'mouth/mouth-scale-horiz-incr': .3, 'nose/nose-scale-horiz-decr': .5, 'neck/neck-scale-vert-incr': 1., 'neck/neck-scale-horiz-decr': .5, 'armslegs/upperlegs-height-incr': .6, 'armslegs/lowerlegs-height-incr': .6}
    rt = people_rot; G = lambda P: smoothstep(.26, .42, blotch(P, 19, 5) * .7 + blotch(P, 47, 9) * .3); gold = hexc('e0a030'); f = face(lips='f0b838', blush='b06a40', shade='2a1408', shk=.8, lid='ffd060', lidk=1.)
    def leaf(s, Q, c, reg): c = f(s, Q, c, reg) if reg == 'head' else c; k = G(Q)[:, None] * (.9 if not rt else .5); e = np.exp(-((k - .45) / .08) ** 2); return (c * (1 - k) + gold * k) * (1 - .55 * e)
    s = Person(mh, sp, head=1.0, hands=1.10, feet=.95, seed=41); s.pic = 'young_lightskinned_female_diffuse3'; s.relief = 0.3; s.settled = False; s.body('9a6236', leaf, keep=('head', 'hands', 'arms', 'legs')); s.eyes('f0c040', white='f4ead0', size=1.02); lashes(s, '120806', 1.6); brows(s, 'c88a20', ang=.1, w=.004, h=.024); z0 = s.neck[2]; q = np.random.default_rng(6)
    scale = lambda P: (.35 + .9 * np.abs(np.sin(P[:, 2] * 210 + np.sin(np.arctan2(P[:, 1], P[:, 0]) * 40) * 1.2)))[:, None]; P, F = s.blob([s.top_piece(.006, sleeves=False)], fold=.0); m = P[:, 2] > z0 - .06; Fk = [x for x in F if not m[list(x)].any()]; Pk, Fk = compact(P, Fk)[:2]; s.add(Pk, Fk, GLOSS, hexc('8a5410') * scale(Pk)); tor = s.surf(P, F)
    Ps, Fs = s.blob([s.skirt_piece(.16, .16, .014, back=.35, wave=.0)], fold=.0); sk = s.surf(Ps, Fs); s.surf_all = s.surf(s.P, s.mh.faces('body')); C, N, R = [], [], []
    def hang(tree, az, za, zb, step, r, slack=.004, keep=.985):
        ct = np.array([s.J['spine04____head'][0], 0, 0]); d = np.array([math.cos(az), math.sin(az), 0]); last = 0
        for i, z in enumerate(np.arange(za, zb, -step)):
            h = tree.ray_cast(tuple(ct + d * .9 + [0, 0, z]), tuple(-d)); rr = float(np.linalg.norm((np.array(h[0]) - ct)[:2])) if h[0] is not None else last
            if rr <= 0: continue
            last = max(rr, last * keep); C.append(ct + d * (last + slack + .003 * (i % 2)) + [0, 0, z]); N.append(d); R.append(r * (1 + .25 * q.random()) * (1.7 if q.random() < .05 else 1))
    drop = .30 if rt else 0
    for i in range(46): q.random() > drop and hang(tor, i / 46 * 2 * math.pi, z0 - .085 - .04 * abs(math.sin(i / 46 * 2 * math.pi)) , s.J['spine04____head'][2] - .02 + .05 * math.sin(i * 1.7), .0165, .0092)
    zh = s.J['upperleg01.L____head'][2] + .07
    for i in range(78): a_ = i / 78 * 2 * math.pi; q.random() > drop and hang(sk, a_, zh, (.62 - .40 * (.5 - .5 * math.cos(a_)) + .06 * math.sin(i * 2.4)), .0190, .0112, .006)
    for k, rr in enumerate((.060, .074, .088, .102, .117, .132, .148, .165)):                                       # the yoke
        n = int(rr * 2 * math.pi / .0135)
        for i in range(n):
            a_ = i / n * 2 * math.pi; x, y = s.neck[0] + .002 + rr * .82 * math.cos(a_), rr * math.sin(a_) * 1.05; h = s.surf_all.ray_cast((x, y, z0 + .05), (0, 0, -1)); h[0] is not None and (C.append(np.array(h[0]) + np.array(h[1]) * .0035), N.append(np.array(h[1]) + [.1 * math.cos(a_), .1 * math.sin(a_), 0]), R.append(.0100))
    C, N, R = map(np.array, (C, N, R)); P, F, o = discs(C, N, R, .0011, 14, tilt=np.where(C[:, 2] > z0 - .075, .10, .35)); t = q.random(len(C)); col = np.where((t < .82)[:, None], hexc('ffb52e'), np.where((t < .93)[:, None], hexc('ffe49a'), hexc('d8dce8'))) * (.75 + .5 * q.random(len(C)))[:, None]
    if rt: v = blotch(C, 9, 4)[:, None]; col = col * (.55 + .4 * v) * (1 - np.clip(v - .55, 0, 1) * 1.2) + hexc('1a6a58') * np.clip(v - .5, 0, 1) * 1.1; b_ = np.clip(blotch(C, 7, 12)[:, None] - .5, 0, 1) * 2; col = col * (1 - b_) + hexc('6a0a10') * b_
    s.add(P, F, METAL, np.repeat(np.clip(col, 0, 1), o, 0)); s.skirts = (len(s.parts) - 1,)
    a = np.linspace(0, 2 * math.pi, 60); s.tube(np.array([np.array(sk.ray_cast((s.J['spine04____head'][0] + .9 * math.cos(t_), .9 * math.sin(t_), zh + .012), (-math.cos(t_), -math.sin(t_), 0))[0] or (0, 0, zh)) + [.006 * math.cos(t_), .006 * math.sin(t_), 0] for t_ in a]), .010, METAL, 'ffc040', 10)
    for d, g in (('L', 1), ('R', -1)):                                                                # bangles, and a thimble with a claw on every finger
        S_, E_, W_ = [s.J[f'{n}.{d}____head'] for n in ('upperarm01', 'lowerarm01', 'wrist')]
        for A_, B_, n_, r0, r1 in ((E_, W_, 13, .040, .029), (S_ + (E_ - S_) * .45, E_, 6, .048, .043)):
            ax = unit(B_ - A_); u = unit(np.cross(ax, [0, 1, .2])); v = np.cross(ax, u)
            for i in range(n_): w = (i + .8) / (n_ + 1); c0 = A_ + (B_ - A_) * w; rr = r0 + (r1 - r0) * w + .003 * (i % 3); s.tube(np.array([c0 + (u * math.cos(t_) + v * math.sin(t_)) * rr for t_ in np.linspace(0, 2 * math.pi, 26)]), .0032 + .0022 * (i % 3 == 0), METAL, ('ffbe3a', 'ffe8b0', 'e09020')[i % 3], 7)
        for i in range(1, 6): j0 = s.J[f'finger{i}-3.{d}____head']; j1 = s.J.get(f'finger{i}-3.{d}____tail', j0 + (j0 - s.J[f'finger{i}-2.{d}____head']) * .9); s.tube([j0 + (j1 - j0) * .1, j0 + (j1 - j0) * .6, j1, j1 + (j1 - j0) * .8 + [0, 0, -.004], j1 + (j1 - j0) * 1.7 + [0, 0, -.014]], [.0098, .0096, .0080, .0042, .0006], METAL, 'ffc648', 10)
    c, a_, b_ = crown(s); e = eyes_at(s)[0]; cx = c[0]; top = s.top                                      # the crown: a sunburst off a shop front, hung with crystal
    band = np.array([[cx + (a_ + .010) * math.cos(t_), (b_ + .010) * math.sin(t_), e[2] + .062 + .010 * math.cos(t_)] for t_ in np.linspace(0, 2 * math.pi, 50)]); s.tube(band, .0085, METAL, 'ffb830', 10, bone='head'); s.tube(band + [0, 0, .016], .005, METAL, 'fff0c0', 8, bone='head'); s.lathe([(max(a_, b_) * 1.02, -.02), (max(a_, b_) * 1.0, .03), (max(a_, b_) * .8, .065), (.001, .085)], np.array([cx, 0, e[2] + .070]), METAL, 'b87818', 40, (a_ / max(a_, b_), b_ / max(a_, b_)), (0, 0), 'head', False, lambda t_, u_: .003 * math.sin(t_ * 24))
    for i, t_ in enumerate(np.linspace(-1.45, 1.45, 27)):
        d = np.array([-.10, math.sin(t_), math.cos(t_)]); l = (.27 if i % 2 == 0 else .19) * (.80 + .20 * math.cos(t_)); p = np.array([cx - .01, 0, e[2] + .085]) + d * [1, b_ + .004, .075]; s.tube([p, p + d * l * .5, p + d * l], [.0050, .0036, .0010], METAL, 'ffc84a' if i % 2 == 0 else 'e8952a', 7, bone='head'); s.lathe([(.001, -.011), (.009, -.004), (.011, 0), (.009, .004), (.001, .011)], p + d * l * (1 if i % 2 else .72), EYE, 'fff6e6' if i % 2 else 'c01028', 9, bone='head')
    C, N, R = [], [], []
    for i, t_ in enumerate(np.linspace(-1.75, 1.75, 31)):                                               # and a curtain in front of the face, that opens at the mouth
        d = np.array([math.cos(t_), math.sin(t_), 0]); n_ = 7 + int(9 * min(1, abs(t_) / .9)) + i % 2; l0 = np.array([cx + (a_ + .022) * d[0], (b_ + .020) * d[1], e[2] + .050])
        for k in range(n_): C.append(l0 + [0, 0, -.0112 * k] + d * .0015 * (k % 2)); N.append(d); R.append(.0056 if k < n_ - 1 else .0088)
    P, F, o = discs(C, N, np.array(R), .0008, 20, 8, .22); cc = np.where((np.arange(len(C)) % 5 == 0)[:, None], hexc('fff0c8'), hexc('ffb634')) * (.8 + .4 * q.random(len(C)))[:, None]; s.add(P, F, METAL, np.repeat(np.clip(cc, 0, 1) * (.5 if rt else 1), o, 0), bone='head')
    s.pose(curl=(8, 14, 10), arms=(.10, .30)); return s
CAST = dict(gilded=gilded, gentleman=gentleman, lady=lady, banker=banker, raver=raver, courier=courier, widow=widow, bobby=bobby, redhead=redhead, mogul=mogul, punk=punk)
