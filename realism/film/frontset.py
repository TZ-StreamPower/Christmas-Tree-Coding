"""frontset.py: the scene half of front.py: who stands where at which second, the coin, the hands, the lamps. Run by it, in its own names."""
import bpy, runpy, extras, hand; from mathutils import Matrix, Vector
name, work, blends, mdir = sys.argv[2:6]; only_seen = name in CLOCK; key, ta, tb = (name, 0, 0) if only_seen else SHOT[name]; PATH = walk(key) if only_seen else cut(name); base = walk(key); shots.PASS = -44.
L_ = lambda n: json.load(open(f'{work}/../{key}-{n}.json')); CROWD, MARKS, OUT = L_('crowd'), L_('in'), L_('out'); old = [np.array(q['j']) for q in json.load(open(f'{mdir}/movers.json'))['people']]; KIND = CROWD[0]['people'][0][1]
rz = lambda a: np.array(Matrix.Rotation(a, 3, 'Z')); ry = lambda d: np.array(Matrix.Rotation(math.radians(d), 3, 'Y')); EX = [n for n in extras.EXTRAS if n != dict(q='redhead', e='raver', c='raver').get(key)]; CAST = extras.CAST[key] = {}; far = lambda a, b: math.hypot(a[0] - b[0], a[1] - b[1]); ids = {}
def number(tag, who): n = ids.setdefault(tag, 9000 + len(ids)); CAST[n] = who; return n
def mats(m): return np.array(m, float).reshape(16, 3, 4)
def hips(p): T = mats(p[2]); return T[0, :, :3] @ old[p[1]][0] + T[0, :, 3]
def body(n, k, xy, R): O = old[k]; p0 = np.array([xy[0], xy[1], O[0][2]]); return (n, k, np.concatenate([R, np.stack([p0 - R[b] @ O[0] for b in range(16)])[:, :, None]], 2).ravel())
def ortho(M): u, _, v = np.linalg.svd(M); return u @ v
def pose(bend): return np.stack([ry(bend.get(b, 0)) for b in range(16)])
def turned(p, face, bend, u, n=None):
    """from whatever this one was doing to standing there, facing that way; u 0..1"""
    T = mats(p[2]); R = T[:, :, :3]; f = R[1] @ [1, 0, 0]; a = math.atan2(f[1], f[0]); d = (face - a + math.pi) % (2 * math.pi) - math.pi; loc = np.einsum('ij,bjk->bik', rz(-a), R); return body(n or p[0], p[1], hips(p), np.einsum('ij,bjk->bik', rz(a + d * u), np.stack([ortho(x) for x in loc * (1 - u) + pose(bend) * u])))
def stand(tag, who, xy, face, bend={}, was={}, u=1.): return body(number(tag, who), KIND, xy, np.einsum('ij,bjk->bik', rz(face), np.stack([ortho(x) for x in pose(was) * (1 - u) + pose(bend) * u])))
HOLD = {1: 0, 5: -14, 6: -78, 3: 0}; BEND = {0: 22, 1: 74, 2: 44, 3: 34, 4: -20, 5: -4, 6: -12, 7: -78, 8: 42, 9: 0, 10: 0, 11: -48, 12: 66, 13: 30, 14: 0}; to = lambda a, b: math.atan2(b[1] - a[1], b[0] - a[0]); between0 = extras.between
def crowd(t, clear=(), r=1.0):
    """the street at this second, without whoever comes too near an actor or the eye in this shot"""
    x = min(t * 12, len(CROWD) - 1); fr = between0(CROWD, round(x * 2) / 2); return dict(fr, people=[p for p in fr['people'] if p[0] not in DROP])
def actors(t, only=None): i = min(int(round(t * 12)), len(OUT[0]) - 1) if OUT else 0; return [(number(f'a{n}', w['name']), w['k'], OUT[n][i]) for n, w in enumerate(MARKS) if only is None or n in only]
span = np.arange(int(ta * 12), min(int(tb * 12) + 1, len(CROWD))) if key != 'c' else np.arange(0, min(int(max(tb, 1) * 12), 152)); DROP = set(); real = base[np.minimum(np.arange(len(base)), len(base) - 1)]
for i in span:                                                                                       # nobody walks through anybody
    M = [real[min(i * 2, len(real) - 1)][:2]] + [w['tr'][min(i, len(w['tr']) - 1)][:2] for w in MARKS]
    for p in CROWD[i]['people']:
        if p[0] not in DROP: h = hips(p); any(far(h, m) < (1.0 if j else 1.3) for j, m in enumerate(M)) and DROP.add(p[0])
for p in {p[0]: p for fr in CROWD[::6] for p in fr['people']}: CAST[p] = EX[(p * 7919 + 13) % 997 % len(EX)]
HALT = 12.6; C15 = base[round(17.4 * 24)] if key == 'c' else None; ROW = [('redhead', 2.1, -.95), ('bobby', 2.6, .75), ('banker', 3.6, -.15), ('widow', 3.9, 1.9), ('courier', 4.2, -2.2), ('punk', 5.6, .8), ('raver', 6.0, -1.3)]
def row(t):
    """seven who want it back: arms at their sides, then all together; and after the eyes were shut they are nearer"""
    near = 0 if t < 18.62 else 1.85; u = smooth(t, 17.25, 17.85); o = []
    for w, d, s in ROW: q = ahead(C15, d + 1.35 - near, s * (1 + .10 * (1.85 - near))); o.append(stand('row' + w, w, q, to(q, C15), {5: -36, 6: -86, 3: 4, 2: 4}, {}, u))
    return o
def frame(f):
    t = ta + f / 24; stare = {}; c = PATH[f]
    if key == 'q':
        if name in ('s01', 's04'): return dict(CROWD[0], people=[], cars=[]), stare
        if name == 's09': fr = crowd(t); return dict(fr, people=[]), stare
        if name == 's09m':                                                                          # in the glass nobody walks, and where you should be is somebody else
            e = real[min(round(31 * 24), len(real) - 1)]; out = -1 * NV; L = [('banker', 4.6, -1.9), ('lady', 3.9, 1.7), ('bobby', 6.4, 2.9), ('widow', 5.6, -3.3), ('courier', 7.2, 1.0), ('punk', 7.6, -1.2), ('mogul', 8.8, 4.2), ('redhead', 5.2, .72), ('gentleman', 9.0, -4.4)]; o = []
            i = np.array([NV[1], -NV[0]]); r = real[round(t * 24)]; o.append(stand('me', 'gilded', (r[0], r[1]), to((r[0], r[1]), W0 + 0 * i + (np.array([r[0], r[1]]) - W0) @ i * i)))
            for w, d, s in L: q = W0 + NV * d + i * (s + .4); o.append(stand('g' + w, w, q, to(q, W0)))
            fr = crowd(28.); return dict(fr, people=o, cars=[c_ for c_ in fr['cars'] if far((c_[2][3], c_[2][7]), W0) > 9]), stare
        fr = crowd(t); A = actors(t, {'s02': [0], 's03': [0], 's05': [0], 's06': [0] if t < 18.05 else [1], 's07': [1, 2, 3, 4, 5], 's08': [1, 2, 3, 4, 5], 's10': []}[name])
        if name == 's06': stare[number('a0', 'gentleman')] = -math.radians(158) * smooth(t, 16.7, 17.7)
        if name == 's05': A = [p for p in A if t > 14]
        return dict(fr, people=[p for p in fr['people'] if name != 's05' or t > 14] + A), stare
    if key == 'c':
        fr = crowd(min(t, HALT)); P = [p for p in fr['people'] if hips(p)[2] > .6]; cars = [c_ for c_ in fr['cars'] if min(far((c_[2][3], c_[2][7]), q[:2]) for q in base[300:]) > 4.6 + 3 * (c_[1] == 'bus')]
        if name in ('s11', 's12'): return dict(fr, people=[], cars=[]), stare
        if t > HALT: P = [turned(p, to(hips(p), c), {}, smooth(t, HALT + .2 + (p[0] * 37 % 10) * .05, HALT + 1.3 + (p[0] * 37 % 10) * .05)) for p in P if far(hips(p), C15) > 7]
        if name == 's13' or t < 13.4: top = [('redhead', .9, -.75), ('bobby', 1.0, .72)]; P = [p for p in P if far(hips(p), st(1)) > 2.5] + [stand('top' + w, w, st(d, s * 1.9), to(st(d, s * 1.9), c), {2: 14}) for w, d, s in top]
        if t > 12.0:                                                                                # and those who were crossing, caught in the middle of a step
            o = base[round(14.6 * 24)]
            for i, a in enumerate((-9, -17, -24, -33, -41, -52, -60, -71, -82, -93, -104, -113, -124, -168, -176, -186)):
                d = (9.5, 6.2, 13, 7.4, 10.5, 5.4, 12, 8.3)[i % 8]; q = (o[0] + d * math.cos(math.radians(a)), o[1] + d * math.sin(math.radians(a)))
                if any(abs((q[0] - c_[2][3]) * c_[2][0] + (q[1] - c_[2][7]) * c_[2][4]) < (6.3 if c_[1] == 'bus' else 3.0) and abs(-(q[0] - c_[2][3]) * c_[2][4] + (q[1] - c_[2][7]) * c_[2][0]) < 1.9 for c_ in cars) or any(far(hips(p), q) < .8 for p in P): continue
                w = CROWD[60 + i * 5]['people']; w = w[i * 5 % len(w)]; T = mats(w[2]); P.append(turned(body(number(f'x{i}', EX[(i * 5 + 1) % len(EX)]), w[1], q, np.einsum('ij,bjk->bik', rz(i * 2.4), T[:, :, :3])), to(q, c), {}, smooth(t, HALT + .3 + (i * 7 % 10) * .06, HALT + 1.4 + (i * 7 % 10) * .06)))
        if t > 13.4: P = P + row(t)
        if t > 20.62: g = ahead(base[round(22 * 24)], 1.75, .1); P = [p for p in P if p[0] < 9000 or far(hips(p), g) > .9] + [stand('old', 'gentleman', g, to(g, base[round(22 * 24)]), HOLD)]
        return dict(fr, people=P, cars=cars), stare
    fr = crowd(t); e = base[round(9.2 * 24)]; P = fr['people']; g = ahead(e, 9.5, -.9); P = [p for p in P if far(hips(p), g) > 1] + [stand('old', 'gentleman', g, to(g, e))]
    a = actors(t, [0])[0] if t > 6.4 else None
    if a:
        if t > 8.9:
            u = smooth(t, 8.9, 9.5); b = smooth(t, 9.5, 10.35) * (1 - smooth(t, 10.75, 11.7)); up = smooth(t, 10.9, 11.7); k = {x: BEND.get(x, 0) * b + {5: -34, 6: -104, 2: 16 * (1 - smooth(t, 12.3, 13.1))}.get(x, 0) * up for x in range(16)}; a = turned(a, to(hips(a), e), k, u) if u < 1 else turned(a, to(hips(a), e), k, 1.)
        P = P + [a]
    return dict(fr, people=P), stare
# ---------------------------------------------------------------- the coin
def coin(t, hand=None):
    """where it is and how it lies (tilt from flat, about which heading, turn on its own axis), or nothing"""
    if key == 'q':
        if name in ('s01',): t = 8.0 + t * .9
        h = way(8)[2]; a = np.array([*way(7.62, .34)[:2], .80]); b = np.array([*way(7.98, .36)[:2], .02]); c_ = np.array([*way(8.12, .37)[:2], .02]); d = np.array([*way(8.2, .37)[:2], .02])
        if t < FALL or t >= 12.5: return None
        for p, q, t0, t1, up in ((a, b, 5.2, 5.6, 0), (b, c_, 5.6, 5.95, .15), (c_, d, 5.95, 6.15, .05)):
            if t < t1: u = (t - t0) / (t1 - t0); z = (p[2] + (q[2] - p[2]) * u * u) if not up else .02 + 4 * up * u * (1 - u); return np.array([*(p + (q - p) * u)[:2], z]), 40 + 900 * (t - 5.2), h, 300 * t
        if t < 7.9: u = (t - 6.15) / 1.75; u = 1 - (1 - u) ** 1.8; m = np.array([*way(8.75, .30)[:2], 0]); p = (1 - u) ** 2 * d + 2 * u * (1 - u) * m + u * u * COIN; v = 2 * (1 - u) * (m - d) + 2 * u * (COIN - m); return np.array([p[0], p[1], .0275]), 90 - 14 * u ** 3, math.degrees(math.atan2(v[1], v[0])), -3000 * u
        w = min(1., (t - 7.9) / 1.15); tl = 76 * (1 - w) ** 1.6; return np.array([COIN[0], COIN[1], .004 + .024 * math.sin(math.radians(tl))]), tl, h + 360 * (2.2 * w + 3.2 * w ** 3), 0
    if key == 'e' and t < 10.55: g = ahead(base[round(9.2 * 24)], 1.50, -.20); return np.array([*g, .004]), 0, 60, 0
    return None
def hold(H_, t):
    """the walker's hands in the ordinary city: x, y, depth, turn, tilt, palm (0 to the eye, 180 to the ground)"""
    if name == 's05':
        T = [12.0, 12.42, 12.58, 12.95, 13.5, 14.3, 14.75, 15.2]; R = [(.17, -.50, .40, 14, -20, 180), (.030, -.115, .560, 6, -24, 180), (.030, -.112, .570, 6, -26, 180), (.05, -.13, .44, 8, -10, 95), (.084, -.105, .245, 6, -6, 0), (.084, -.110, .240, 6, -7, 0), (.13, -.22, .27, 2, -14, 0), (.30, -.62, .33, 0, -20, 0)]
        L = [(.2, -.7, .40, 10, 0, 0)] * 3 + [(.2, -.6, .36, 12, 0, 0), (.083, -.112, .245, 8, -4, 0), (.082, -.110, .240, 6, -6, 0), (.14, -.30, .28, 4, -12, 0), (.30, -.72, .33, 0, -20, 0)]; S = [R, L]; j = .0016; Z = [['reach', 'reach', 'pinch', 'pinch', 'cup', 'cup', 'rest', 'rest'], ['rest'] * 4 + ['rest', 'open', 'rest', 'rest']]
    elif name in ('s17', 's18'):
        T = [23.5, 27.0, 27.55, 28.05, 28.6, 29.15, 29.5, 30.0, 30.5]; S = [[(.34, -.62, .34, 15, 0, 0)] * 2 + [(.17, -.10, .20, 50, 4, 0), (.140, .045, .160, 72, 9, 0), (.124, .062, .150, 76, 10, 0), (.10, -.02, .13, 45, 6, 0), (.066, -.085, .095, 22, 4, 0), (.060, -.100, .082, 19, 3, 0), (.062, -.092, .080, 22, 4, 0)], [(.36, -.70, .34, 10, 0, 0)] * 5 + [(.20, -.26, .22, 18, 0, 0), (.066, -.090, .097, 20, 3, 0), (.062, -.084, .084, 24, 5, 0), (.064, -.098, .080, 19, 3, 0)]]; j = .0022; Z = [['rest', 'rest', 'rest', 'rub', 'rub', 'rest', 'rest', 'cup', 'rest'], ['rest'] * 6 + ['cup', 'rest', 'rest']]
    else: T = [0, 1.0, 2.2, 2.9, 3.5, 9]; S = [[(.082, -.105, .235, 6, -6, 0), (.080, -.095, .225, 9, -2, 0), (.086, -.108, .236, 5, -8, 0), (.12, -.17, .26, 2, -14, 0), (.26, -.52, .33, 0, -20, 0), (.3, -.8, .34, 0, -20, 0)], [(.080, -.112, .240, 9, -3, 0), (.084, -.100, .230, 5, -8, 0), (.082, -.112, .238, 8, -4, 0), (.11, -.18, .26, 4, -12, 0), (.25, -.55, .33, 0, -20, 0), (.3, -.8, .34, 0, -20, 0)]]; j = .0024 * max(0, 1 - t / 2.8); Z = [['stiff', 'stiff', 'open', 'rest', 'rest', 'rest'], ['stiff', 'open', 'open', 'rest', 'rest', 'rest']]
    for o, K, sd in zip(H_.o, S, (1, -1)):
        z_ = Z[0 if sd == 1 else 1]; i = min(max(int(np.searchsorted(T, t, 'right')) - 1, 0), len(T) - 2); F_, S_, T_ = hand.mix(z_[i], z_[i + 1], smooth(t, T[i], T[i + 1])); r = j / .0022; F_ = F_ + r * np.array([[(1.6, 1.2, .8)[q] * math.sin(t * (17 + 3 * p) + p * 1.7 + q * .6 + sd) for q in range(3)] for p in range(4)]); H_.pose(0 if sd == 1 else 1, (F_, S_, T_ + r * 1.2 * math.sin(t * 21 + sd)))
        x, y, z, a, b, fl = [float(PchipInterpolator(T, [k[i] for k in K])(min(max(t, T[0]), T[-1]))) for i in range(6)]; n = [j * w * math.sin(t * v + i * 2 + sd) for i, (w, v) in enumerate(((1, 19), (1.2, 23), (.5, 13), (400, 17), (600, 15)))]; o.matrix_parent_inverse = Matrix(); o.matrix_basis = Matrix.Translation((sd * (x + n[0]), y + n[1], -z - n[2])) @ Matrix.Rotation(math.radians(sd * a + n[3]), 4, 'Z') @ Matrix.Rotation(math.radians(b - 12 + n[4]), 4, 'X') @ Matrix.Rotation(math.pi + math.radians(sd * fl), 4, 'Y'); [q.__setattr__('hide_render', y < -.56) for q in (o, *o.children)]
def gild(H_):
    """what the coin leaves on the finger that touched it"""
    me = H_.o[0].data; Q = np.zeros(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', Q); Q = Q.reshape(-1, 3); tip = Q[np.argmax(Q[:, 1] - 30 * np.maximum(0, np.abs(Q[:, 0] + .03) - .012))]; d = np.linalg.norm(Q - tip, axis=1); k = np.clip((.020 + .003 * np.sin(Q[:, 0] * 900) - d) / .005, 0, 1)[:, None]; A = me.color_attributes['skin']; C = np.zeros(len(Q) * 4, 'f4'); A.data.foreach_get('color', C); C = C.reshape(-1, 4); C[:, :3] = C[:, :3] * (1 - k) + np.array([1.35, .92, .22], 'f4') * k; A.data.foreach_set('color', C.ravel())
LAMPS = [(3.7, 11, 12), (4.45, 9, 10), (5.2, 7, 8), (5.95, 5, 6), (6.65, 4, 4), (7.35, 2, 3), (8.2, 1, 1), (8.95, 0, 0)]                   # when, and which of the passage lights
build0 = extras.build
def build(a, A, s, movers, *k):
    step = build0('dusk' if key == 'c' else 'calm', A, s, CROWD, *k); put = extras.Crowd.put; gm = extras.mat('coin', (1, .56, .12), rough=.24); bs = gm.node_tree.nodes['Principled BSDF'].inputs; bs['Metallic'].default_value = 1; bs['Emission Color'].default_value = (1, .52, .12, 1); bs['Emission Strength'].default_value = .06; an = np.linspace(0, 2 * math.pi, 65)[:-1]; ring = lambda r, z: [(r * math.cos(t), r * math.sin(t), z) for t in an]
    V = ring(1, -.05) + ring(1, .05) + ring(.88, .06) + ring(.84, .02); F = [[i * 64 + j, i * 64 + (j + 1) % 64, i * 64 + 64 + (j + 1) % 64, i * 64 + 64 + j] for i in range(3) for j in range(64)] + [list(range(192, 256)), list(range(63, -1, -1))]; o = extras.mesh('coin', V, F, [gm]); lid = [(.62 * u, .30 * (1 - u * u), .05) for u in np.linspace(-1, 1, 25)] + [(.62 * u, -.30 * (1 - u * u), .05) for u in np.linspace(1, -1, 25)]; O = [o, extras.mesh('coin_eye', *extras.tube(lid, .035, 6), [gm]), extras.mesh('coin_ball', *extras.ball((0, 0, .02), (.17, .22, .07), 2), [gm])]; [setattr(x, 'pass_index', 980) for x in O]; [setattr(x, 'parent', o) for x in O[1:]]
    H_ = hand.Pair() if name in ('s05', 's17', 's18', 's30') else None; H_ and name != 's05' and gild(H_); strips = {i: bpy.data.materials.get(f'strip.{i:03d}') for i in range(13)}; cam = s.camera
    def go(f):
        t = ta + f / 24; step(f); [x.__setattr__('hide_render', True) for x in O]
        if H_: hold(H_, t)
        q = coin(t); M = None
        if q: p, tl, hd, sp = q; M = Matrix.Translation(p) @ Matrix.Rotation(math.radians(hd), 4, 'Z') @ Matrix.Rotation(math.radians(tl), 4, 'X') @ Matrix.Rotation(math.radians(sp), 4, 'Z') @ Matrix.Scale(.027, 4)
        elif name == 's05' and t < 15: R_, U_, F_ = shots.basis(*PATH[f][3:6]); M = Matrix([[R_[i], U_[i], -F_[i], PATH[f][i]] for i in range(3)] + [[0, 0, 0, 1]]) @ H_.o[0].matrix_basis @ Matrix.Translation((.002, .046, H_.palm())) @ Matrix.Rotation(math.pi, 4, 'X') @ Matrix.Scale(.0165, 4)
        elif key == 'e':
            g = [x for x in CREW[0].live.items() if x[0][0] == number('a0', 'raver') and not x[1].hide_render]
            if g: me = g[0][1].data; W = CREW[0].load('raver', False)[f'W{g[0][0][2]}']; X = np.zeros(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', X); X = X.reshape(-1, 3)[W[:, 6] > .9]; d = np.linalg.norm(X - X.mean(0), axis=1); fw = np.array([math.cos(to(X.mean(0), PATH[f])), math.sin(to(X.mean(0), PATH[f]))]); tip = X[np.argsort(-(X[:, :2] @ fw))[:60]].mean(0); M = Matrix.Translation((*tip[:2] + fw * .004, tip[2] + .012)) @ Matrix.Rotation(math.atan2(fw[1], fw[0]) + math.pi / 2, 4, 'Z') @ Matrix.Rotation(math.radians(62), 4, 'X') @ Matrix.Scale(.021, 4)
        if M is not None: o.matrix_world = M; [x.__setattr__('hide_render', False) for x in O]
        if key == 'c':
            for t0, i, j in LAMPS:
                for n in range(i, j + 1):
                    if strips.get(n): strips[n].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 9 * (1 - smooth(t, t0, t0 + .14))
        if name == 's09m': d = (np.array(PATH[f][:2]) - W0) @ NV; cam.data.clip_start = max(.1, abs(d) + .10)
    return go
CREW = []; put0 = extras.Crowd.put; now = {}
def put(s, fr, eye=None, stare=None, under=False, fr_=0): CREW[:] = [s]; put0(s, fr[0], eye, fr[1], False, fr_ if name != 's09m' else fr_ * .12)
extras.Crowd.put = put; cars0 = extras.Cars.put; extras.Cars.put = lambda s, fr: cars0(s, fr[0]); extras.between = lambda mv, x: frame(int(round(x * 2)))
if name == 's01': c = base[round(10.9 * 24)].copy(); PATH = np.tile(c, (73, 1)); ta = 0
if name == 's04': pass
extras.build = build; shots.path = lambda n: PATH; shots.ACTS[name] = dict(zone=CLOCK[key]['zone'], movers=key); a0, a1, st_ = (int(x) for x in (sys.argv[6:9] + ['0', '100000', '2'][len(sys.argv[6:9]):]))
os.environ['RELIEF'] = '1'; sys.argv = ['render.py', name, work, blends, mdir, '--w', os.environ.get('W', '1920'), '--h', os.environ.get('H', '1080'), '--spp', os.environ.get('SPP', '2'), '--step', str(st_), '--from', str(a0), '--to', '0' if only_seen else str(a1), '--tag', os.environ.get('TAG', '_n'), '--dusk', '1', '--shard', os.environ.get('SHARD', '0')]; runpy.run_path(H + '/render.py', run_name='__main__')
