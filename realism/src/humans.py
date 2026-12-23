"""Bake dressed, posed pedestrians from the CC0 MakeHuman base mesh, morph targets and rig weights.
Clothing is grown from the helper garment meshes. Usage: humans.py <makehuman/data> -> ../assets/people.npz
With 'rig' as second argument the same 32 people are written standing, with 16 bones, for animation: ../assets/people_rig.npz"""
import json, math, os, random, sys
import numpy as np
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets')

def load_obj(p):
    V, G, cur = [], {}, None
    for l in open(p):
        if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('g '): cur = l.split()[1]
        elif l.startswith('f '): f = [int(x.split('/')[0]) - 1 for x in l.split()[1:]]; G.setdefault(cur, []).append((f + [-1])[:4])
    return np.array(V), {k: np.array(v) for k, v in G.items()}
def target(D, name, n):
    d = np.zeros((n, 3))
    for l in open(f'{D}/targets/macrodetails/{name}.target'):
        if l[0] != '#' and l.strip(): a = l.split(); d[int(a[0])] = [float(x) for x in a[1:4]]
    return d
def rot(ax, deg): a = math.radians(deg); c, s = math.cos(a), math.sin(a); x, y, z = ax; return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s], [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s], [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])
TW = float(os.environ.get('TW', 20))
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)

def pose(V, rig, W, P, heads=()):
    B, J = rig['bones'], {k: V[i].mean(0) for k, i in rig['joints'].items()}; M = {}
    def m(b):
        if b in M: return M[b]
        par = np.eye(4) if not B[b]['parent'] else m(B[b]['parent']); j = J[B[b]['head']]; R = np.eye(3)
        for ax, d in P.get(b, ()):
            if ax == 'bone': ax = J[B[b]['tail']] - j; ax = ax / np.linalg.norm(ax)
            R = rot(ax, d) @ R
        L = np.eye(4); L[:3, :3] = R; L[:3, 3] = j - R @ j; M[b] = par @ L; return M[b]
    H = np.c_[V, np.ones(len(V))]; o = np.zeros((len(V), 3)); w = np.zeros(len(V))
    for b, iw in W.items():
        i = np.array([x[0] for x in iw]); k = np.array([x[1] for x in iw]); o[i] += k[:, None] * (H[i] @ m(b).T)[:, :3]; w[i] += k
    r = m('root'); o[w < 1e-6] = (H[w < 1e-6] @ r.T)[:, :3]; w[w < 1e-6] = 1; o = o / w[:, None]; return (o, np.array([(m(b) @ np.r_[J[B[b]['head']], 1])[:3] for b in heads])) if heads else o

# reduced skeleton for animation: pelvis, chest, head, arms, legs, and a bag that hangs from the hand
HEADS = ['spine05', 'spine04', 'neck01', 'upperarm01.L', 'lowerarm01.L', 'upperarm01.R', 'lowerarm01.R', 'upperleg01.L', 'lowerleg01.L', 'foot.L', 'toe1-1.L', 'upperleg01.R', 'lowerleg01.R', 'foot.R', 'toe1-1.R']; BAG = 15
def core(b):
    """MakeHuman bone -> shares of the reduced bones."""
    s = 4 if b.endswith('.R') else 0
    for t, r in (('upperarm', ((3 + s // 2, 1),)), (('lowerarm', 'wrist', 'finger', 'metacarpal'), ((4 + s // 2, 1),)), ('upperleg', ((7 + s, 1),)), ('lowerleg', ((8 + s, 1),)), ('foot', ((9 + s, 1),)), ('toe', ((10 + s, 1),)), (('root', 'pelvis', 'spine05'), ((0, 1),)), ('spine04', ((0, .5), (1, .5))), (('spine', 'clavicle', 'shoulder', 'breast'), ((1, 1),)), ('neck01', ((1, .5), (2, .5)))):
        if b.startswith(t): return r
    return ((2, 1),)
def rest():
    e = {'spine03': [(X, 2)], 'neck01': [(X, 4)]}
    for sd, k in (('L', 1), ('R', -1)): e |= {f'upperleg01.{sd}': [(Z, -k * 6.5)], f'foot.{sd}': [(Z, k * 5)], f'upperarm01.{sd}': [(Z, -k * 36)], f'lowerarm01.{sd}': [(X, 12), (Z, k * 3)], f'lowerarm02.{sd}': [('bone', TW * k)], f'wrist.{sd}': [('bone', TW * k)], f'clavicle.{sd}': [(Z, -k * 3)]} | {f'finger{f}-{j}.{sd}': [(Z, -k * 16)] for f in (2, 3, 4, 5) for j in (1, 2, 3)}
    return e

def walk(ph, amp=1.0, stand=False, rnd=random):
    s = math.sin(ph) * amp; c = math.cos(ph) * amp; e = {} ; q = lambda *a: list(a)
    if stand: s, c = .12, 0
    for sd, k in (('L', 1), ('R', -1)):
        leg = 24 * s * k; knee = max(4, 34 * max(0, -c * k) + 9) if not stand else 3
        e[f'upperleg01.{sd}'] = q((Z, -k * 6.5), (X, -leg - knee * .3)); e[f'lowerleg01.{sd}'] = q((X, knee)); e[f'foot.{sd}'] = q((Z, k * 5), (X, leg * .55 - knee * .35 + (14 if leg < -10 else 0)))
        arm = 24 * s * k; e[f'upperarm01.{sd}'] = q((Z, -k * 36), (X, arm * .8)); e[f'lowerarm01.{sd}'] = q((X, 12 - 14 * max(0, -s * k)), (Z, k * 3)); A = 'bone'; e[f'lowerarm02.{sd}'] = q((A, TW * k)); e[f'wrist.{sd}'] = q((A, TW * k)); [e.__setitem__(f'finger{f}-{j}.{sd}', q((Z, -k * 16))) for f in (2, 3, 4, 5) for j in (1, 2, 3)]; e[f'clavicle.{sd}'] = q((Z, -k * 3))
    e['spine03'] = q((Y, -5 * s), (X, 2)); e['neck01'] = q((X, 4), (Y, rnd.uniform(-14, 14))); return e

def normals(V, F):
    N = np.zeros_like(V); t = F[:, :3]; n = np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]])
    for i in range(4): ok = F[:, i] >= 0; np.add.at(N, F[ok, i], n[ok])
    return N / np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
def smooth(V, F, it):
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[F[:, 3] >= 0][:, [2, 3]], F[F[:, 3] >= 0][:, [3, 0]]]); E = np.r_[E, E[:, ::-1]]; deg = np.maximum(np.bincount(E[:, 0], minlength=len(V)), 1)[:, None]
    for _ in range(it): S = np.zeros_like(V); np.add.at(S, E[:, 0], V[E[:, 1]]); V = np.where(np.bincount(E[:, 0], minlength=len(V))[:, None] > 0, .5 * V + .5 * S / deg, V)
    return V
def wrinkle(V, a):
    p = V * 1.0; return a * (np.sin(p[:, 1] * 5.1 + 1.7 * np.sin(p[:, 0] * 3.3)) * .5 + np.sin(p[:, 1] * 9.7 + p[:, 0] * 6.1 + p[:, 2] * 4) * .3 + np.sin(p[:, 0] * 13 + p[:, 1] * 4 + p[:, 2] * 9) * .2)

def border(F, n):
    """Open edges of a face set, both directions."""
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[F[:, 3] >= 0][:, [2, 3]], F[F[:, 3] >= 0][:, [3, 0]]]); k = np.sort(E, 1); u, c = np.unique(k[:, 0] * n + k[:, 1], return_counts=True); u = u[c == 1]; e = np.c_[u // n, u % n]; return np.r_[e, e[:, ::-1]]
def hem(T, F, n, it=6):
    """Relax the open border of a garment along itself so necklines and hems run smoothly."""
    e = border(F, n); d = np.bincount(e[:, 0], minlength=n); ok = d == 2
    for _ in range(it): S = np.zeros_like(T); np.add.at(S, e[:, 0], T[e[:, 1]]); T[ok] = .4 * T[ok] + .6 * S[ok] / 2
def rings(F, n, k):
    """0 on the border of a face set rising to 1 after k rings."""
    w = np.ones(n); on = np.zeros(n, bool); on[border(F, n)[:, 0]] = True; w[on] = 0
    for i in range(1, k): hit = F[np.where(F >= 0, on[F], False).any(1)]; new = np.zeros(n, bool); new[hit[hit >= 0]] = True; new &= ~on; w[new] = i / k; on |= new
    return w

def bake(D, rigged=False):
    V0, G = load_obj(f'{D}/3dobjs/base.obj'); rig = json.load(open(f'{D}/rigs/default.mhskel')); W = json.load(open(f'{D}/rigs/default_weights.mhw'))['weights']; n = len(V0); out = {}
    CW = np.zeros((n, 16))
    for b, iw in W.items():
        for c_, share in core(b):
            for i, k in iw: CW[i, c_] += k * share
    CW[CW.sum(1) < 1e-6, 0] = 1; CW /= CW.sum(1, keepdims=True)
    dom = np.full(n, '', dtype='U24'); best = np.zeros(n)
    for b, iw in W.items():
        for i, k in iw:
            if k > best[i]: best[i] = k; dom[i] = b
    hand = np.array([any(t in d for t in ('finger', 'metacarpal', 'wrist')) for d in dom]); foot = np.array([d.startswith(('foot', 'toe')) for d in dom])
    head = np.array([not d.startswith(('spine', 'root', 'pelvis', 'upper', 'lower', 'foot', 'toe', 'clavicle', 'shoulder', 'breast', 'finger', 'metacarpal', 'wrist')) for d in dom])
    st_ = lambda *t: np.array([d.startswith(t) for d in dom]); arm = st_('upperarm', 'lowerarm', 'finger', 'metac', 'wrist'); fore = st_('lowerarm', 'finger', 'metac', 'wrist'); legb = st_('upperleg', 'lowerleg')
    rnd = random.Random(11); kinds = ['caucasian', 'caucasian', 'african', 'asian', 'caucasian', 'asian', 'african', 'caucasian']; any_ = lambda F, mask: (np.where(F >= 0, mask[F], False)).any(1); all_ = lambda F, mask: (np.where(F >= 0, mask[F], True)).all(1)
    B = G['body']; bi = np.unique(B); m = np.zeros(n, bool); m[bi[bi >= 0]] = True
    M_, F_ = ['jacket', 'tee', 'coat', 'shirt', 'jumper', 'suit'], ['jacket', 'dress', 'coat', 'tee', 'skirt', 'jumper']
    for k in range(32):
        sex, race = ('male', 'female')[k % 2], kinds[(k // 2) % 8]; age = 'old' if k in (5, 12, 27) else 'young'; wt = rnd.choice(('averageweight', 'averageweight', 'maxweight', 'minweight')); fit = (M_ if sex == 'male' else F_)[(k // 2) % 6]
        V = V0 + target(D, f'{race}-{sex}-{age}', n) + target(D, f'universal-{sex}-{age}-averagemuscle-averageweight', n) + .45 * (target(D, f'universal-{sex}-{age}-averagemuscle-{wt}', n) - target(D, f'universal-{sex}-{age}-averagemuscle-averageweight', n))
        st = k % 7 == 3; ph = [.5 * math.pi, 1.5 * math.pi, .75, 2.2, 3.9, 5.3][k % 6]; opened = fit in ('jacket', 'coat', 'suit'); tail = {'coat': .33 + rnd.uniform(0, .06), 'suit': .47, 'jacket': .50, 'dress': .30 + rnd.uniform(0, .06), 'skirt': .29}.get(fit, .505); bare = fit in ('dress', 'skirt'); short = fit in ('tee', 'dress')
        N = normals(V, np.concatenate([G['helper-tights'], G['helper-skirt'], B])); T = V.copy(); base = V[bi[bi >= 0], 1].min(); H = V[m, 1].max() - base; rel = (V[:, 1] - base) / H; x = np.abs(V[:, 0])
        tights = np.unique(G['helper-tights']); tights = tights[tights >= 0]; skirt = np.unique(G['helper-skirt']); skirt = skirt[skirt >= 0]; leg = (rel < .485) & ~arm; front = N[:, 2] > .25
        gap = opened & front & ~arm & (rel > .46) & (rel < .84) & (x < (.42 + 1.5 * np.clip((rel - .60) / .22, 0, 1) if fit != 'suit' else .10 + 1.1 * np.clip((rel - .64) / .18, 0, 1)))
        S = smooth(V, G['helper-tights'], 9); thick = np.where(leg, .16 + .20 * np.clip((.30 - rel) / .22, 0, 1), {'coat': .26, 'jacket': .22, 'suit': .17, 'jumper': .20}.get(fit, .11)) * np.where(gap, .30, 1); T[tights] = (S + N * (thick + wrinkle(V, .05))[:, None])[tights]
        Sk = smooth(V, G['helper-skirt'], 2); T[skirt] = (Sk + N * (.24 + wrinkle(V, .05) + .10 * np.sin(np.arctan2(V[:, 0], V[:, 2]) * 9) * np.clip((.5 - rel) / .15, 0, 1))[:, None])[skirt]
        shoe = foot & (V[:, 1] < base + .11 * H) & m; Fs = B[any_(B, shoe)]; So = smooth(V, Fs, 40); So = So + (V[shoe].mean(0) - So) * 0; Ns = normals(So, Fs); T[shoe] = (So + Ns * .02)[shoe]; T[shoe, 1] = np.maximum(T[shoe, 1], base - .05)
        lim = np.where(rel > 0, (.42 + 1.5 * np.clip((rel - .60) / .22, 0, 1) if fit != 'suit' else .10 + 1.1 * np.clip((rel - .64) / .18, 0, 1)), 0); TF = G['helper-tights']; ga = all_(TF, gap); vi = lambda F: np.isin(np.arange(n), F[F >= 0])
        if opened: e = vi(TF[ga]) & vi(TF[~ga]) & (rel > .47) & (rel < .825); dx = np.sign(V[:, 0]) * lim - V[:, 0]; dx = np.where(np.abs(dx) < .35, dx, 0); T[e, 0] += dx[e]; T[e, 2] -= (dx * N[:, 0] / np.maximum(N[:, 2], .3))[e]
        # hair: short styles are grown from the scalp, long ones add the smoothed helper volume behind the face
        hm = head & m; hy = (rel - .872) / .128; zz = V[hm & (hy > .35) & (hy < .9), 2]; z0, z1 = np.percentile(zz, 2), np.percentile(zz, 93); q = (V[:, 2] - z0) / (z1 - z0); wd = np.percentile(x[hm & (hy > .7) & (hy < .85)], 98); ear = (x > wd * .985) & (hy < .66) & (hy > .2)
        line = .40 + .10 * np.clip((hy - .45) / .3, 0, 1) + .50 * np.clip((hy - .74) / .13, 0, 1); scalp = hm & (hy > .30 - .1 * (sex == 'female')) & (q < line) & ~ear; vol = {0: .10, 1: .20, 2: .28, 3: .14}[(k // 2) % 4] if sex == 'male' else .22; no = np.sin(V[:, 0] * 9 + 3 * np.sin(V[:, 2] * 5)) * .4 + np.sin(V[:, 1] * 11 + V[:, 0] * 7) * .3
        Th = T.copy(); edge = rings(B[all_(B, scalp)], n, 5); Th[scalp] += N[scalp] * (.02 + edge * vol * (.45 + .75 * np.clip((hy - .5) / .4, 0, 1)) * (1 + .22 * no))[scalp][:, None]; bald = age == 'old' and sex == 'male'
        HF = G['helper-hair']; hv = np.unique(HF); hv = hv[hv >= 0]; long = sex == 'female' and k % 6 != 3; low = (.80, .845, .87)[k % 3]; Hs = V; c0 = np.array([0, 0, V[hm, 2].mean()]); T[hv] = (Hs + (c0 - Hs) * np.array([.06, 0, .05]) + N * 0)[hv]; T[hv] += (np.stack([np.sin(np.arctan2(V[:, 0], V[:, 2] - c0[2]) * 23), np.zeros(n), np.cos(np.arctan2(V[:, 0], V[:, 2] - c0[2]) * 19)], 1) * .035)[hv]
        tors = m & ~arm & (rel < .835) & (rel > .7); T[tors] -= (N * .22)[tors]; SF = G['helper-skirt']
        hem(T, TF[~any_(TF, leg) & ~any_(TF, hand | (fore if short else hand)) & ~any_(TF, (rel > (.815 if short or fit == 'shirt' else .835)) & (x < .62))], n); hem(T, TF[any_(TF, leg) & ~any_(TF, foot & (rel < .045))], n, 3); hem(T, SF[any_(SF, rel > tail) & ~(all_(SF, (x < .55) & (V[:, 2] > 0) & front) if opened else np.zeros(len(SF), bool))], n, 4)
        if opened: hem(T, TF[ga], n, 5)
        hand_l = np.where(hand & m & (V[:, 0] > 0))[0]; hand_r = np.where(hand & m & (V[:, 0] < 0))[0]; al = np.concatenate([T, Th]); A = walk(ph, rnd.uniform(.8, 1.1), st, rnd); A = rest() if rigged else A; Q, JP = pose(T, rig, W, A, HEADS); Qh = pose(Th, rig, W, A)
        parts, mats, tone = [], [], {'caucasian': 'skin1', 'asian': 'skin2', 'african': 'skin3'}[race]; hc = 'hair_grey' if age == 'old' else rnd.choice(('hair1', 'hair2', 'hair3')) if race == 'caucasian' else 'hair1'
        up = rnd.choice({'suit': ('p_navy', 'p_grey', 'p_black'), 'tee': ('p_white', 'p_grey', 'p_navy', 'p_rust', 'p_sage'), 'shirt': ('p_sky', 'p_white', 'p_sky'), 'dress': ('p_rust', 'p_sage', 'p_navy', 'p_cream', 'p_black'), 'coat': ('p_camel', 'p_navy', 'p_grey', 'p_black'), 'skirt': ('p_white', 'p_cream', 'p_sky')}.get(fit, ('p_navy', 'p_olive', 'p_black', 'p_denim', 'p_camel', 'p_burg', 'p_grey')))
        lo = up if fit == 'suit' else rnd.choice(('p_denim', 'p_jean', 'p_black', 'p_navy', 'p_stone', 'p_grey')); inner = 'p_white' if fit == 'suit' else rnd.choice(('p_white', 'p_grey', 'p_cream', 'p_black', 'p_sky')); low_c = rnd.choice(('p_black', 'p_navy', 'p_camel', 'p_sage')) if fit == 'skirt' else up; leg_c = tone if bare and k % 3 else 'p_black'
        def put(F, mat): parts.append(F); mats.extend([mat] * len(F))
        sh = any_(B, foot & (rel < (.045 if bare else .06))); keep = head | hand | (st_('neck') & True) | ((rel > .79) & ~arm & (x < 1.1)); arms = any_(B, fore) if short else any_(B, hand); put(B[(any_(B, keep) | arms) & ~sh], tone); shc = rnd.choice(('p_shoe', 'p_shoe', 'p_white', 'p_tan', 'p_black')); put(B[sh], shc if bare else 'p_black')
        if bare: put(B[any_(B, legb | foot) & ~sh], leg_c)
        TF = G['helper-tights']; lg = any_(TF, leg) & ~any_(TF, foot & (rel < .045)); ub = ~any_(TF, leg) & ~any_(TF, hand | (fore if short else hand)) & ~any_(TF, (rel > (.815 if short or fit == 'shirt' else .835)) & (x < .62)); g_ = all_(TF, gap)
        if not bare: put(TF[lg], lo)
        put(TF[ub & g_], inner); put(TF[ub & ~g_], up); SF = G['helper-skirt']; open_ = all_(SF, (x < .55) & (V[:, 2] > 0) & front) if opened else np.zeros(len(SF), bool); put(SF[any_(SF, rel > tail) & ~open_], low_c)
        if not bald: F = B[all_(B, scalp)] + 0; parts.append(np.where(F >= 0, F + n, -1)); mats.extend([hc] * len(F))
        if long: face = (V[:, 2] > V[hm, 2].mean() + .22) & (rel < .965); put(HF[any_(HF, rel > low) & ~any_(HF, face)], hc)
        F = np.concatenate(parts); QQ = np.concatenate([Q, Qh]); fl = 1 / 10; extra = []; WW = [CW, CW]; one = lambda b, n_: np.tile(np.eye(16)[b], (n_, 1)); grip, side_ = JP[0], 0; flat = np.zeros(len(F), bool)
        bag = [None, 'carrier', None, 'tote', 'pack', 'carrier', None, 'carrier'][k % 8]
        if bag in ('carrier', 'tote'):
            i = hand_l if k % 4 < 2 else hand_r; h = Q[i]; c = np.array([h[:, 0].mean() + (.25 if k % 4 < 2 else -.25), np.percentile(h[:, 1], 25), h[:, 2].mean()]); grip, side_ = c, 1 if k % 4 < 2 else -1; w, hh_, dp = ((1.7, 2.2, .55), (1.25, 1.6, .5))[k % 3 == 0]; bc = rnd.choice(('bag_yellow', 'p_white', 'p_black', 'bag_kraft')) if bag == 'carrier' else 'p_tan'
            v = np.array([[c[0] + a * dp, c[1] - .9 - t_ * hh_, c[2] + b_ * w] for t_ in (0, 1) for a, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); extra.append((v, np.array([[4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]), bc))
            for a in (-1, 1): r_ = .07; v = np.array([p for b_ in (-.45, 0, .45) for p in ([c[0] + a * dp * (.2 if b_ == 0 else 1) - r_, c[1] - (.9 if b_ else -.05), c[2] + b_ * w - r_], [c[0] + a * dp * (.2 if b_ == 0 else 1) + r_, c[1] - (.9 if b_ else -.05), c[2] + b_ * w + r_])]); extra.append((v, np.array([[0, 1, 3, 2], [2, 3, 5, 4]]), 'p_black'))
        if bag == 'pack':
            tb = np.where(st_('spine01', 'spine02', 'spine03') & np.isin(np.arange(n), tights))[0]; c = Q[tb]; bz = c[:, 2].min(); y0, y1 = c[:, 1].min(), c[:, 1].max(); th = np.linspace(0, 2 * math.pi, 20, endpoint=False); rows = [np.stack([1.45 * r1 * np.sign(np.cos(th)) * np.abs(np.cos(th)) ** .6, np.full(20, yy), bz - .45 + .95 * r1 * np.sign(np.sin(th)) * np.abs(np.sin(th)) ** .6], 1) for yy, r1 in ((y0 + .1, .82), (y0 + .5, 1), (y1 - 1.0, 1), (y1 - .2, .85), (y1 + .1, .4))]; v = np.concatenate(rows); f = np.array([[r1 * 20 + i, r1 * 20 + (i + 1) % 20, (r1 + 1) * 20 + (i + 1) % 20, (r1 + 1) * 20 + i] for r1 in range(4) for i in range(20)]); extra.append((v, f, rnd.choice(('p_black', 'p_navy', 'p_olive'))))
        for v, f, mt in extra: F = np.r_[F, f + len(QQ)]; QQ = np.r_[QQ, v]; mats += [mt] * len(f); WW.append(one(1 if bag == 'pack' else BAG, len(v))); flat = np.r_[flat, np.full(len(f), bag != 'pack')]
        from scipy.spatial import ConvexHull
        for sd in (1, -1):                                       # shoes: slightly inflated hull of the posed foot, with a separate sole
            fi = np.where(m & foot & (rel < (.034 if bare else .05)) & (V[:, 0] * sd > 0))[0]; P = Q[fi]; o = P.mean(0); P = P + (P - o) * np.array([.10, .06, .05]); h = ConvexHull(P); v = P[h.vertices]; mp = np.full(len(P), -1); mp[h.vertices] = np.arange(len(v)); f = mp[h.simplices]; cr = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); fl_ = (cr * h.equations[:, :3]).sum(1) < 0; f[fl_] = f[fl_][:, ::-1]; f = np.c_[f, np.full(len(f), -1)]; extra.append((v, f, shc)); WW.append(CW[fi[h.vertices]])
        for v, f, mt in extra[-2:]: F = np.r_[F, np.where(f >= 0, f + len(QQ), -1)]; QQ = np.r_[QQ, v]; mats += [mt] * len(f)
        flat = np.r_[flat, np.zeros(len(F) - len(flat), bool)]; used = np.unique(F[F >= 0]); mp = np.full(len(QQ) + 1, -1); mp[used] = np.arange(len(used)); v = QQ[used]; body0 = used < n; tall = rnd.uniform(.97, 1.04) * (1.77 if sex == 'male' else 1.65) / (H * .1)
        if rigged:                                               # +x forward, +y left
            to = lambda p: np.c_[p[:, 2], p[:, 0], p[:, 1]] * .1; j = to(np.r_[JP, [grip]]); v = to(v); o = np.array([j[0, 0], j[0, 1], v[:, 2].min()]); v = (v - o) * tall; j = (j - o) * tall; ws = np.concatenate(WW)[used]; sole = []
            for sd, b in ((1, 9), (-1, 13)): q = v[(v[:, 2] < .03) & (ws[:, [b, b + 1]].sum(1) > .6)]; sole.append([q[:, 0].min(), j[b + 1, 0], q[:, 0].max(), q[:, 1].mean()])
            out |= {f'w{k}': ws.astype('f4'), f'j{k}': j.astype('f4'), f'c{k}': np.array(sole, 'f4'), f'b{k}': np.array(side_), f'l{k}': flat}
        else: v = np.c_[v[:, 0], -v[:, 2], v[:, 1]] * .1; v[:, 2] -= v[body0, 2].min(); v[:, :2] -= v[body0, :2].mean(0); v *= tall
        out[f'v{k}'], out[f'f{k}'], out[f'm{k}'] = v.astype('f4'), np.where(F >= 0, mp[F], -1).astype('i4'), np.array(mats); out[f's{k}'] = np.array(st); print(k, sex, race, fit, bag, len(v), len(F), v.max(0).round(2), v.min(0).round(2))
    os.makedirs(OUT, exist_ok=True); np.savez_compressed(f'{OUT}/people_rig.npz' if rigged else f'{OUT}/people.npz', **out)
if __name__ == '__main__': bake(sys.argv[1], 'rig' in sys.argv[2:])
