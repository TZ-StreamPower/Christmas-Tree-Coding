"""Bake dressed, posed pedestrians from the CC0 MakeHuman base mesh, morph targets and rig weights.
Clothing is grown from the helper garment meshes. Usage: humans.py <makehuman/data> -> ../assets/people.npz"""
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
TW = float(os.environ.get('TW', 38))
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)

def pose(V, rig, W, P):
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
    r = m('root'); o[w < 1e-6] = (H[w < 1e-6] @ r.T)[:, :3]; w[w < 1e-6] = 1; return o / w[:, None]

def walk(ph, amp=1.0, stand=False, rnd=random):
    s = math.sin(ph) * amp; c = math.cos(ph) * amp; e = {} ; q = lambda *a: list(a)
    if stand: s, c = .12, 0
    for sd, k in (('L', 1), ('R', -1)):
        leg = 24 * s * k; knee = max(4, 34 * max(0, -c * k) + 9) if not stand else 3
        e[f'upperleg01.{sd}'] = q((Z, -k * 6.5), (X, -leg - knee * .3)); e[f'lowerleg01.{sd}'] = q((X, knee)); e[f'foot.{sd}'] = q((Z, k * 5), (X, leg * .55 - knee * .35 + (14 if leg < -10 else 0)))
        arm = 24 * s * k; e[f'upperarm01.{sd}'] = q((Z, -k * 41), (X, arm * .8)); e[f'lowerarm01.{sd}'] = q((X, 12 - 14 * max(0, -s * k)), (Z, -k * 6)); A = 'bone'; e[f'lowerarm02.{sd}'] = q((A, TW * k)); e[f'wrist.{sd}'] = q((A, TW * k)); [e.__setitem__(f'finger{f}-{j}.{sd}', q((Z, -k * 16))) for f in (2, 3, 4, 5) for j in (1, 2, 3)]; e[f'clavicle.{sd}'] = q((Z, -k * 3))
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

def bake(D):
    V0, G = load_obj(f'{D}/3dobjs/base.obj'); rig = json.load(open(f'{D}/rigs/default.mhskel')); W = json.load(open(f'{D}/rigs/default_weights.mhw'))['weights']; n = len(V0); out = {}
    dom = np.full(n, '', dtype='U24'); best = np.zeros(n)
    for b, iw in W.items():
        for i, k in iw:
            if k > best[i]: best[i] = k; dom[i] = b
    hand = np.array([any(t in d for t in ('finger', 'metacarpal', 'wrist')) for d in dom]); foot = np.array([d.startswith(('foot', 'toe')) for d in dom])
    head = np.array([not d.startswith(('spine', 'root', 'pelvis', 'upper', 'lower', 'foot', 'toe', 'clavicle', 'shoulder', 'breast', 'finger', 'metacarpal', 'wrist')) for d in dom])
    rnd = random.Random(11); kinds = ['caucasian', 'caucasian', 'african', 'asian', 'caucasian', 'asian', 'african', 'caucasian']
    for k in range(20):
        sex, race = ('male', 'female')[k % 2], kinds[(k // 2) % 8]; age = 'old' if k in (5, 12) else 'young'; wt = rnd.choice(('averageweight', 'averageweight', 'maxweight', 'minweight'))
        V = V0 + target(D, f'{race}-{sex}-{age}', n) + target(D, f'universal-{sex}-{age}-averagemuscle-averageweight', n) + .45 * (target(D, f'universal-{sex}-{age}-averagemuscle-{wt}', n) - target(D, f'universal-{sex}-{age}-averagemuscle-averageweight', n))
        coat = k % 4 in (0, 1, 3); skirtlen = rnd.uniform(.34, .5); st = k in (7, 14, 18); ph = [.5 * math.pi, 1.5 * math.pi, .75, 2.2, 3.9, 5.3][k % 6]
        N = normals(V, np.concatenate([G['helper-tights'], G['helper-skirt'], G['body']])); T = V.copy(); H = V[:, 1].max() - V[G['body'].max(1), 1].min(); base = V[G['body'][:, 0], 1].min()
        tights = np.unique(G['helper-tights']); tights = tights[tights >= 0]; skirt = np.unique(G['helper-skirt']); skirt = skirt[skirt >= 0]
        S = smooth(V, G['helper-tights'], 9); rel = (V[:, 1] - base) / H; leg = (rel < .485) & ~np.array([d.startswith(('upperarm', 'lowerarm', 'finger', 'metac', 'wrist')) for d in dom])
        thick = np.where(leg, .20 + .22 * np.clip((.30 - rel) / .22, 0, 1), .22 if coat else .15); T[tights] = (S + N * (thick + wrinkle(V, .055))[:, None])[tights]; Sk = smooth(V, G['helper-skirt'], 2); T[skirt] = (Sk + N * (.30 + wrinkle(V, .05))[:, None])[skirt]
        T[head] += 0; shoe = foot & (V[:, 1] < base + .11 * H); body = np.unique(G['body']); m = np.zeros(n, bool); m[body[body >= 0]] = True; T[shoe & m] += (N * .06)[shoe & m]
        hair = np.unique(G['helper-hair']); hair = hair[hair >= 0]; long = sex == 'female'
        Q = pose(T, rig, W, walk(ph, rnd.uniform(.8, 1.1), st, rnd))
        parts, mats = [], []; tone = {'caucasian': 'skin1', 'asian': 'skin2', 'african': 'skin3'}[race]; hc = 'hair_grey' if age == 'old' else rnd.choice(('hair1', 'hair2')) if race == 'caucasian' else 'hair1'
        up, lo = rnd.choice(('p_navy', 'p_black', 'p_camel', 'p_grey', 'p_olive', 'p_black', 'p_cream', 'p_navy', 'p_grey', 'p_black', 'p_burg')), rnd.choice(('p_denim', 'p_black', 'p_navy', 'p_grey', 'p_black'))
        def put(F, mask, mat):
            keep = np.array([all(mask[i] for i in f if i >= 0) for f in F]); parts.append(F[keep]); mats.extend([mat] * keep.sum())
        any_ = lambda F, mask: np.array([any(mask[i] for i in f if i >= 0) for f in F])
        B = G['body']; hh = any_(B, head | hand) ; parts.append(B[hh & ~any_(B, shoe)]); mats += [tone] * int((hh & ~any_(B, shoe)).sum()); sh = any_(B, foot) ; parts.append(B[sh]); mats += ['p_shoe'] * int(sh.sum())
        TF = G['helper-tights']; lg = any_(TF, leg) & ~any_(TF, foot & (rel < .045)); up_ = ~any_(TF, leg) & ~any_(TF, hand); parts += [TF[lg], TF[up_]]; mats += [lo] * int(lg.sum()) + [up] * int(up_.sum())
        SF = G['helper-skirt']; q = any_(SF, rel > (skirtlen if coat else .455)); parts.append(SF[q]); mats += [up] * int(q.sum())
        HF = G['helper-hair']; zc = V[head & m, 2].mean(); face = (V[:, 2] > zc + .30) & (rel < .962); q = any_(HF, rel > (.80 if long and k % 4 != 1 else .905)) & ~any_(HF, face); parts.append(HF[q]); mats += [hc] * int(q.sum())
        F = np.concatenate(parts); used = np.unique(F[F >= 0]); mp = np.full(n + 1, -1); mp[used] = np.arange(len(used)); v = Q[used]; v = np.c_[v[:, 0], -v[:, 2], v[:, 1]] * .1; v[:, 2] -= v[:, 2].min(); v[:, :2] -= v[:, :2].mean(0); v *= rnd.uniform(.97, 1.03) * (1.77 if sex == 'male' else 1.65) / (H * .1)
        hd = Q[np.unique(G['body'][any_(G['body'], hand & np.char.endswith(dom, '.L'))])]
        out[f'v{k}'], out[f'f{k}'], out[f'm{k}'] = v.astype('f4'), np.where(F >= 0, mp[F], -1).astype('i4'), np.array(mats); out[f's{k}'] = np.array(st)
        print(k, sex, race, 'coat' if coat else '', len(v), len(F), v.max(0).round(2))
    os.makedirs(OUT, exist_ok=True); np.savez_compressed(f'{OUT}/people.npz', **out)
if __name__ == '__main__': bake(sys.argv[1])
