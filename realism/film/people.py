"""Film: the cast. Every person is modelled here once, dressed and painted, and saved in three grades: hero, street, far.
The naked figure, its joints and its hundreds of face shapes come from MakeHuman (public data, not kept in this repository); proportions, clothes, hair, hats, props and paint are ours.
Usage: people.py <makehuman data dir> <out dir> [name ...]
Axes: metres, x forward, y to the person's left, z up. Everything is tailored in the A pose, then the arms are let down."""
import json, math, os, sys, numpy as np, bpy, bmesh; from mathutils import Vector; from mathutils.bvhtree import BVHTree; from mathutils.geometry import delaunay_2d_cdt; from scipy.spatial import cKDTree; from scipy.interpolate import PchipInterpolator
MATS = ('chr_skin', 'chr_hair', 'chr_cloth', 'chr_gloss', 'chr_eye', 'chr_metal'); SKIN, HAIR, CLOTH, GLOSS, EYE, METAL = range(6)
hexc = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]) ** 2.2
def unit(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)
def rot(axis, deg): a = unit(np.asarray(axis, float)); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); r = math.radians(deg); return np.eye(3) + math.sin(r) * K + (1 - math.cos(r)) * K @ K
def between(a, b): a, b = unit(np.asarray(a, float)), unit(np.asarray(b, float)); return rot(np.cross(a, b) + 1e-9, math.degrees(math.acos(np.clip(a @ b, -1, 1))))
def smoothstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def normals(P, F):
    N = np.zeros_like(P); T = np.array([(f[0], f[i], f[i + 1]) for f in F for i in range(1, len(f) - 1)]); n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); [np.add.at(N, T[:, i], n) for i in range(3)]; return unit(N)
def compact(P, F, *A): u = np.unique([i for f in F for i in f]); m = np.full(len(P), -1); m[u] = np.arange(len(u)); return (P[u], [tuple(int(m[i]) for i in f) for f in F], *[a[u] for a in A])
def run(P, F, *mods, close=False):
    """a mesh through a chain of modifiers"""
    me = bpy.data.meshes.new('t'); me.from_pydata(np.asarray(P, float).tolist(), [], [list(map(int, f)) for f in F]); me.update()
    if close: bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o)
    for kind, kw in mods: m = o.modifiers.new(kind, kind); [setattr(m, k, v) for k, v in kw.items()]
    bpy.context.view_layer.update(); r = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); Q = np.zeros(len(r.vertices) * 3, 'f4'); r.vertices.foreach_get('co', Q); G = [tuple(p.vertices) for p in r.polygons]; bpy.data.objects.remove(o); bpy.data.meshes.remove(me); bpy.data.meshes.remove(r); return Q.reshape(-1, 3).astype(float), G
VOX = lambda s, n=6: (('REMESH', dict(mode='VOXEL', voxel_size=s)), ('SMOOTH', dict(iterations=n, factor=.5)))
SUB = lambda n: ('SUBSURF', dict(levels=n, render_levels=n))
def join(L):
    P, F, o = [], [], 0
    for p, f in L: P.append(np.asarray(p, float)); F += [tuple(i + o for i in q) for q in f]; o += len(p)
    return np.concatenate(P), F
def ridge(P, seed, scale, n=3):
    """hard cloth folds: the creases are sharp, the cloth between is flat"""
    r = np.random.default_rng(seed); o = 0
    for i in range(n): d = r.normal(0, 1, 3); d /= np.linalg.norm(d); e = r.normal(0, 1, 3); u = P @ d * scale * (1 + i * .7) + .8 * np.sin(P @ e * scale * .5 + r.random() * 6) + r.random() * 6; o = o + (1 - 2 * np.abs(np.sin(u))) / (1 + i * .8)
    return o / 1.9
def curve(L, k):
    """a drawn profile through its points, k steps to each: no more corners on a hat"""
    L = np.asarray(L, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1) ** .5)]; t = np.concatenate([np.linspace(a, b, k, False) for a, b in zip(d, d[1:])] + [[d[-1]]]); return [tuple(p) for p in np.stack([PchipInterpolator(d, L[:, i])(t) for i in range(L.shape[1])], 1)]
def run_uv(P, F, uv, n):
    """subdivided, and where every point lies on the skin picture"""
    me = bpy.data.meshes.new('t'); me.from_pydata(np.asarray(P, float).tolist(), [], [list(map(int, f)) for f in F]); me.uv_layers.new(name='u').data.foreach_set('uv', np.asarray(uv, 'f4').ravel()); o = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = n
    bpy.context.view_layer.update(); r = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); Q = np.zeros(len(r.vertices) * 3, 'f4'); r.vertices.foreach_get('co', Q); L = np.zeros(len(r.loops), 'i4'); r.loops.foreach_get('vertex_index', L); U = np.zeros(len(L) * 2, 'f4'); r.uv_layers[0].data.foreach_get('uv', U); T = np.zeros((len(Q) // 3, 2), 'f4'); T[L] = U.reshape(-1, 2); G = [tuple(p.vertices) for p in r.polygons]; bpy.data.objects.remove(o); return Q.reshape(-1, 3).astype(float), G, T
PIC = {}
def picture(f):
    if f not in PIC: im = bpy.data.images.load(f); im.colorspace_settings.name = 'Non-Color'; w, h = im.size; a = np.zeros(w * h * 4, 'f4'); im.pixels.foreach_get(a); PIC[f] = a.reshape(h, w, 4)[..., :3]; bpy.data.images.remove(im)
    return PIC[f]                                                                               # from the bottom up, as uv goes
def sample(im, uv): from scipy.ndimage import map_coordinates; h, w = im.shape[:2]; c = [np.clip(uv[:, 1] * h - .5, 0, h - 1), np.clip(uv[:, 0] * w - .5, 0, w - 1)]; return np.stack([map_coordinates(im[..., i], c, order=1) for i in range(im.shape[2])], -1)
class MH:
    """the public figure"""
    def __init__(s, d):
        s.d = d; q = np.load(f'{d}/3dobjs/base.npz', allow_pickle=True); s.C = q['coord'].astype(float); st = q['fgstr'].tobytes().decode(errors='ignore').replace('\0', ''); ix = list(q['fgidx']); s.g = [st[a:b] for a, b in zip(ix, ix[1:] + [None])]; s.F = q['fvert']; s.gr = q['group']; s.T = np.load(f'{d}/targets.npz', allow_pickle=True); s.names = {f.rsplit('.', 1)[0][8:] for f in s.T.files}
        s.rig = json.load(open(f'{d}/rigs/default.mhskel')); W = json.load(open(f'{d}/rigs/default_weights.mhw'))['weights']; s.bones = []; todo = dict(s.rig['bones'])
        while todo: [(s.bones.append(k), todo.pop(k)) for k in list(todo) if s.rig['bones'][k]['parent'] is None or s.rig['bones'][k]['parent'] in s.bones]
        s.bi = {b: i for i, b in enumerate(s.bones)}; s.W = np.zeros((len(s.C), len(s.bones)))
        for b, l in W.items():
            for i, w in l: s.W[int(i), s.bi[b]] += w
        s.W /= np.maximum(s.W.sum(1, keepdims=True), 1e-9)
    def faces(s, *g): return [tuple(int(i) for i in f) for f, k in zip(s.F, s.gr) if s.g[k] in g]
    def uvs(s, f):
        if not hasattr(s, 'uvix'): q = np.load(f'{s.d}/3dobjs/base.npz', allow_pickle=True); s.tex = q['texco'].astype(float); s.uvix = {tuple(int(i) for i in a): b for a, b in zip(s.F, q['fuvs'])}
        return np.concatenate([s.tex[s.uvix[tuple(q)][:len(q)]] for q in f])
    def shape(s, spec):
        C = s.C.copy()
        for n, w in spec.items():
            for m in ([n] if n in s.names else [n.replace('/', '/' + q, 1) for q in ('l-', 'r-')]):
                if m not in s.names: raise KeyError(n)
                v = s.T['targets/' + m + '.vector']; C[s.T['targets/' + m + '.index']] += v * (w * (1e-3 if v.dtype.kind == 'i' else 1))
        return C
    def garment(s, C, f):
        """a fitted piece: its points ride on three points each of the figure"""
        L = [l.split() for l in open(f'{s.d}/{f}.mhclo')]; q = np.load(f'{s.d}/{f}.npz', allow_pickle=True); sc = np.ones(3); on = False; I, B, O, dele = [], [], [], []
        for l in L:
            if not l or l[0][0] == '#': continue
            if l[0] in ('x_scale', 'y_scale', 'z_scale'): k = 'xyz'.index(l[0][0]); sc[k] = abs(C[int(l[1]), k] - C[int(l[2]), k]) / float(l[3]); continue
            if l[0] == 'verts': on = True; continue
            if l[0] == 'delete_verts': on = 'del'; continue
            if l[0] in ('weights', 'material'): on = False if l[0] == 'weights' else on; continue
            if on is True and l[0].lstrip('-').isdigit():
                if len(l) >= 9: I.append([int(x) for x in l[:3]]); B.append([float(x) for x in l[3:6]]); O.append([float(x) for x in l[6:9]])
                else: I.append([int(l[0])] * 3); B.append([1, 0, 0]); O.append([0, 0, 0])
            elif on == 'del' and l[0][0].isdigit():
                n = [x for x in l if x != '-'];  j = 0; t = l
                while j < len(t):
                    if j + 2 < len(t) and t[j + 1] == '-': dele += range(int(t[j]), int(t[j + 2]) + 1); j += 3
                    else: dele.append(int(t[j])); j += 1
        I, B, O = np.array(I), np.array(B), np.array(O); P = (C[I] * B[..., None]).sum(1) + O * sc; return P, [tuple(int(x) for x in (f_ if f_[3] != f_[0] else f_[:3])) for f_ in q['fvert']], (s.W[I] * B[..., None]).sum(1), set(dele)
AX = lambda C: C[:, [2, 0, 1]] * .1                                                             # their axes to ours
ROT = False                                                                                      # the same people as they are underneath
def blotch(P, k, seed): r = np.random.default_rng(seed); return sum(np.sin(P @ (r.normal(0, 1, 3) * k * (1.7 ** i)) + r.random() * 6 + 1.5 * np.sin(P @ (r.normal(0, 1, 3) * k))) / 1.6 ** i for i in range(4)) / 1.9
class Person:
    def __init__(s, mh, spec, head=1., hands=1.1, feet=1.06, seed=1):
        head, hands, feet = 1 + (head - 1) * .45, 1 + (hands - 1) * .45, 1 + (feet - 1) * .35; ease = lambda v: (v[0], v[1] * .7) if isinstance(v, tuple) else v * .55; spec = {k: ease(v) if k.startswith(('torso/', 'armslegs/', 'neck/', 'stomach/', 'hip/')) else v * .62 if k.startswith(('head/', 'chin/', 'cheek/', 'nose/', 'eyebrows/', 'mouth/', 'forehead/', 'eyes/')) else v for k, v in spec.items()}      # a tailor's proportions; the oddness stays in the faces
        s.mh, s.seed = mh, seed; s.C = mh.shape(spec); s.P = AX(s.C); s.J = {k: s.P[v].mean(0) for k, v in mh.rig['joints'].items()}; W = mh.W; bi = mh.bi; grp = lambda *n: W[:, [i for b, i in bi.items() if b.startswith(n)]].sum(1)
        for w, c, k in [(grp('head', 'jaw', 'neck03', 'eye', 'oculi', 'orbic', 'oris', 'leva', 'ris', 'temp', 'tongue', 'special0'), s.J['head____head'], head)] + [(grp(*[f'{q}{x}{e}.{d}' for q, x, e in [('finger', i, f'-{j}') for i in range(1, 6) for j in range(1, 4)] + [('metacarpal', i, '') for i in range(1, 5)]], f'wrist.{d}'), s.J[f'wrist.{d}____head'], hands) for d in 'LR'] + [(grp(f'foot.{d}', *[f'toe{i}-{j}.{d}' for i in range(1, 6) for j in range(1, 4)]), s.J[f'foot.{d}____head'], feet) for d in 'LR']: s.P = s.P + (s.P - c) * (w[:, None] * (k - 1))
        s.C = s.P[:, [1, 2, 0]] * 10; s.P[:, 2] -= s.P[:13380, 2].min(); s.C[:, 1] = s.P[:, 2] * 10; s.J = {k: s.P[v].mean(0) for k, v in mh.rig['joints'].items()}; s.tree = cKDTree(s.P[:18722]); s.parts = []; s.pat = {}; s.hide = np.zeros(len(s.P), bool); s.top = s.P[:13380, 2].max(); s.neck = s.J['neck01____head']; s.N = normals(s.P, mh.faces('body', 'helper-tights', 'helper-skirt')); s.hd = s.J['head____head']
    def z(s, k): return s.J[k][2]
    def weights(s, Q, k=6):
        d, i = s.tree.query(Q, k=k); w = 1 / (d + .004) ** 2; w /= w.sum(1, keepdims=True); return (s.mh.W[i] * w[..., None]).sum(1)
    def add(s, P, F, mat, col, W=None, bone=None):
        P = np.asarray(P, float); n = len(P)
        if bone: W = np.zeros((n, len(s.mh.bones))); W[:, s.mh.bi[bone]] = 1
        if W is None: W = s.weights(P)
        col = np.broadcast_to(hexc(col) if isinstance(col, str) else np.asarray(col, float), (n, 3)).copy()
        if ROT and mat in (CLOTH, GLOSS, HAIR): b = blotch(P, 14, 5)[:, None]; col = col * (.62 + .30 * b) + np.array([.020, .045, .022]) * np.clip(b, 0, 1) + np.array([.14, .004, .012]) * np.clip(blotch(P, 9, 8)[:, None] - .75, 0, 1) * 2
        if ROT and mat == CLOTH and n > 4000 and bone is None: lo = P[:, 2].min(); k = np.clip(1 - (P[:, 2] - lo) / .16, 0, 1); a = np.arctan2(P[:, 1], P[:, 0]); P = P.copy(); P[:, 2] += k * (.10 * np.abs(np.sin(a * 7 + 2 * np.sin(a * 3))) ** 1.5 - .07 * np.clip(np.sin(a * 17 + 1), 0, 1) ** 3)
        s.parts.append((P, [tuple(map(int, f)) for f in F], mat, col.copy(), W)); return s
    # ---- cloth
    def blob(s, cuts, vox=.009, it=8, fold=.005, seed=0):
        """several closed pieces fused into one garment, then creased"""
        P, F = run(*join(cuts), *VOX(vox, it)); N = normals(P, F); r = ridge(P, seed + s.seed, 13) * fold + ridge(P, seed + 9, 31, 2) * fold * .35; P = P + N * r[:, None]; return run(P, F, ('SMOOTH', dict(iterations=1, factor=.4)))
    def top_piece(s, off=.02, pad=.0, wrist=.0, zlo=None, sleeves=True):
        """torso and arms, a hand's thickness out from the body"""
        T = s.mh.faces('helper-tights'); zc = zlo if zlo is not None else s.z('upperleg01.L____head') - .02; W = s.mh.W; leg = W[:, [i for b, i in s.mh.bi.items() if b.startswith(('upperleg', 'lowerleg', 'foot', 'toe'))]].sum(1); arm = W[:, [i for b, i in s.mh.bi.items() if b.startswith(('upperarm', 'lowerarm', 'wrist', 'finger', 'meta'))]].sum(1); F = [f for f in T if s.P[list(f), 2].mean() > zc and leg[list(f)].mean() < .75 and (sleeves or arm[list(f)].mean() < .45)]
        o = np.broadcast_to(off, len(s.P)).astype(float).copy(); wr = np.minimum(*[np.linalg.norm(s.P - s.J[f'wrist.{d}____head'], axis=1) for d in 'LR']); o += wrist * np.exp(-(wr / .12) ** 2); Q = s.P + s.N * o[:, None]
        if pad:
            for d, g in (('L', 1), ('R', -1)): c = s.J[f'upperarm01.{d}____head']; w = np.exp(-(np.linalg.norm(s.P - c - np.array([0, 0, .03]), axis=1) / .085) ** 2); Q += w[:, None] * pad * np.array([0, .95 * g, .12])
        P, F = compact(Q, F)[:2]; return run(P, F, close=True)
    def skirt_piece(s, hem, flare=.0, off=.02, back=0., wave=0., waves=9, ztop=None):
        K = s.mh.faces('helper-skirt'); Q = s.P + s.N * off; zt = ztop or s.P[18002:18722, 2].max(); c = np.array([s.J['root____head'][0], 0]); d = np.clip((zt - Q[:, 2]) / zt, 0, 1); r = Q[:, :2] - c; an = np.arctan2(r[:, 1], r[:, 0]); k = 1 + flare * d + wave * d * np.sin(an * waves); Q[:, :2] = c + r * k[:, None]; Q[:, 0] -= back * d * np.clip(-np.cos(an), 0, 1); F = [f for f in K if Q[list(f), 2].max() > hem]; Q[:, 2] = np.maximum(Q[:, 2], hem); P, F = compact(Q, F)[:2]; return run(P, F, close=True)
    def leg_piece(s, hem, off=.012, wide=1., zhi=None, baggy=0., cut=0.):
        T = s.mh.faces('helper-tights'); zh = zhi or s.z('spine05____head') + .02; W = s.mh.W; ft = W[:, [i for b, i in s.mh.bi.items() if b.startswith(('foot', 'toe'))]].sum(1); arm = W[:, [i for b, i in s.mh.bi.items() if b.startswith(('upperarm', 'lowerarm', 'wrist', 'finger', 'meta', 'clav', 'shoulder'))]].sum(1); Q = s.P + s.N * off
        for d, g in (('L', 1), ('R', -1)):
            h, k, a = [s.J[f'{n}.{d}____head'] for n in ('upperleg01', 'lowerleg01', 'foot')]; m = (Q[:, 1] * g > 0) & (Q[:, 2] < h[2]); u = np.clip((h[2] - Q[:, 2]) / (h[2] - a[2]), 0, 1.1); ax = np.stack([np.interp(u, [0, .5, 1], [h[i], k[i], a[i]]) for i in (0, 1)], 1); f = 1 + (wide - 1) * smoothstep(.15, .8, u) + baggy * np.exp(-((u - .93) / .09) ** 2)
            if cut: r_ = np.linalg.norm(Q[:, :2] - ax, axis=1); th = np.median(r_[m & (u > .16) & (u < .26)]); f = 1 + (np.interp(u, [.12, .5, 1], [th * 1.04, (th + cut) / 2 * 1.02, cut]) / np.maximum(r_, .01) - 1) * smoothstep(.10, .34, u) * .86
            Q[m, :2] = (ax + (Q[:, :2] - ax) * f[:, None])[m]
        F = [f for f in T if s.P[list(f), 2].mean() < zh and Q[list(f), 2].max() > hem and arm[list(f)].mean() < .5 and ft[list(f)].mean() < .45]; Q[:, 2] = np.maximum(Q[:, 2], hem); P, F = compact(Q, F)[:2]; return run(P, F, close=True)
    def surf(s, P, F): return BVHTree.FromPolygons([list(p) for p in P], [list(f) for f in F])
    def patch(s, tree, line, mat, col, out=.006, thick=.006, back=False, step=.012, lift=None, bone=None, both=False, shrink=0):
        """a flat shape, drawn from the front in (y, z), laid on to the cloth and given thickness: lapels, ties, pockets, badges"""
        for g in ((1, -1) if both else (1,)):
            L = np.array(line, float) * [g, 1]; D = []
            for a, b in zip(L, np.roll(L, -1, 0)): n = max(1, int(np.linalg.norm(b - a) / step)); D += [a + (b - a) * i / n for i in range(n)]
            lo, hi = L.min(0), L.max(0); D = np.array(D); G_ = np.stack(np.meshgrid(np.arange(lo[0], hi[0], step), np.arange(lo[1], hi[1], step)), -1).reshape(-1, 2) + step * .5; G_ = G_[cKDTree(D).query(G_)[0] > step * .55] if len(G_) else G_; V = np.r_[D, G_]; n = len(D); V2, _, F, *_ = delaunay_2d_cdt([Vector(v) for v in V], [], [list(range(n))], 1, 1e-6); P = np.array([(0, *v) for v in V2]); F = [tuple(f) for f in F]; sg = -1 if back else 1; x = np.full(len(P), np.nan)
            for i, p in enumerate(P):
                h = tree.ray_cast((sg * 1.0, p[1], p[2]), (-sg, 0, 0)); x[i] = h[0][0] if h[0] is not None else np.nan
            ok = ~np.isnan(x)
            if ok.sum() < 3: continue
            if (~ok).any(): x[~ok] = x[ok][cKDTree(P[ok, 1:]).query(P[~ok, 1:])[1]]
            for _ in range(2):                                                                       # lie across the creases, not in them
                a = np.zeros(len(P)); n = np.zeros(len(P)); [(np.add.at(a, list(f), x[list(f)].mean()), np.add.at(n, list(f), 1)) for f in F]; x = np.maximum(x * sg, (a / np.maximum(n, 1)) * sg) * sg
            P[:, 0] = x + sg * (out + (lift(P[:, 1] * g, P[:, 2]) if lift else 0)); nn = normals(P, F)
            if (nn[:, 0] * sg).mean() < 0: F = [f[::-1] for f in F]
            P, F = run(P, F, ('SOLIDIFY', dict(thickness=thick, offset=0)), ('BEVEL', dict(width=min(.0016, thick * .3), segments=1))); s.add(P, F, mat, col, bone=bone)
    def lathe(s, prof, c, mat, col, n=48, oval=(1, 1), tilt=(0, 0), bone=None, close=True, vary=None, fine=0):
        if fine: prof = curve(prof, fine)
        """(radius, height) spun about an upright axis: hats, collars, cuffs"""
        a = np.arange(n) / n * 2 * math.pi; P = np.array([(r * oval[0] * math.cos(t), r * oval[1] * math.sin(t), z + (vary(t, i / (len(prof) - 1)) if vary else 0)) for i, (r, z) in enumerate(prof) for t in a]); P = P @ rot([0, 1, 0], tilt[0]).T @ rot([1, 0, 0], tilt[1]).T + c; m = len(prof); F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)]
        if close: F += [tuple(range(n))[::-1], tuple(range((m - 1) * n, m * n))]
        s.add(P, F, mat, col, bone=bone); return P, F
    def tube(s, pts, rad, mat, col, n=10, bone=None, W=None, flat=1.):
        pts = np.asarray(pts, float); rad = np.broadcast_to(rad, len(pts)); T = unit(np.gradient(pts, axis=0)); up = np.array([1., 0, 0]) if abs(T[:, 0]).mean() < .8 else np.array([0, 0, 1.]); A = unit(np.cross(T, up)); B = np.cross(T, A); a = np.arange(n) / n * 2 * math.pi; P = (pts[:, None] + (A[:, None] * np.cos(a)[None, :, None] + B[:, None] * np.sin(a)[None, :, None] * flat) * rad[:, None, None]).reshape(-1, 3); m = len(pts); F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)] + [tuple(range(n))[::-1], tuple(range((m - 1) * n, m * n))]
        s.add(P, F, mat, col, bone=bone, W=W); return P, F
    # ---- head
    def body(s, skin, paint=None, keep=('head', 'hands'), sub=2, extra=None):
        """the skin that shows, fine enough to be painted on"""
        W = s.mh.W; bi = s.mh.bi; F = s.mh.faces('body'); hd = W[:, [i for b, i in bi.items() if b.startswith(('head', 'neck', 'jaw', 'eye', 'oculi', 'orbic', 'oris', 'leva', 'ris', 'temp', 'special', 'tongue'))]].sum(1); ha = W[:, [i for b, i in bi.items() if b.startswith(('finger', 'meta', 'wrist'))]].sum(1); lg = W[:, [i for b, i in bi.items() if b.startswith(('lowerleg', 'foot', 'toe', 'upperleg'))]].sum(1); ar = W[:, [i for b, i in bi.items() if b.startswith(('lowerarm', 'upperarm'))]].sum(1); ch = s.P[:, 2] - (s.neck[2] - .16)
        hm = (hd > .3) | ((ch > 0) & (ar < .2))
        for reg, m, lv in (('head', hm, sub), ('hands', ha > .35, 1), ('arms', ((ar + ha > .10) | (ch > -.16)) & (hd <= .5) & (lg < .1), sub), ('legs', lg > .4, 1)):
            if reg not in keep: continue
            f = [q for q in F if m[list(q)].all()]
            if reg == 'arms': nr = np.zeros(len(s.P), bool); [nr.__setitem__(list(q), True) for q in F if not hm[list(q)].all()]; f = [q for q in f if nr[list(q)].any()] if 'head' in keep else f
            P, G, w = compact(s.P, f, W); Q, G, uv = run_uv(P, G, s.mh.uvs(f), lv + (reg == 'head' and s.pic is not None)); d, i = cKDTree(P).query(Q, k=4); k = 1 / (d + 1e-4) ** 2; k /= k.sum(1, keepdims=True); w = (w[i] * k[..., None]).sum(1); c = np.tile(hexc(skin), (len(Q), 1))
            if s.pic:                                                                              # a photographed skin, its colour drawn to this person's own; what is dark and fine in it is a fold or a pore, and is cut in
                from scipy.ndimage import gaussian_filter as gf; im = picture(f'{s.mh.d}/skins/textures/{s.pic}.png'); t = sample(im, uv) ** 2.2; 
                if reg == 'head' and not hasattr(s, 'gain'): m_ = (Q[:, 0] > s.hd[0] + .055) & (np.abs(Q[:, 1]) > .018) & (np.abs(Q[:, 1]) < .055) & (Q[:, 2] < s.hd[2] + .035) & (Q[:, 2] > s.hd[2] - .04); r_ = np.maximum(np.median(t[m_], 0), .02); w_ = hexc(skin); lu = np.array([.3, .59, .11]); s.gain = min(1.35, .84 * (w_ @ lu) / (r_ @ lu)) * ((w_ / (w_ @ lu)) / (r_ / (r_ @ lu))) ** .22
                c = t * getattr(s, 'gain', 1.); k_ = f'{s.pic}+'
                if k_ not in PIC: g_ = im.mean(-1); PIC[k_] = np.stack([g_ - gf(g_, 3), gf(g_, 2) - gf(g_, 9)], -1)
                h_ = sample(PIC[k_], uv); fr_ = 1. if reg == 'hands' else np.clip((Q[:, 0] - s.hd[0]) / .03, 0, 1); Q = Q + normals(Q, G) * (np.clip(h_[:, 0] * .009 + h_[:, 1] * .016, -.0011, .0005) * fr_ * s.relief)[:, None]
            c = paint(s, Q, c, reg) if paint else c
            if reg == 'arms': Q = Q - normals(Q, G) * .0005
            if ROT: Q, c = s.rotten(Q, c, reg)
            if extra: Q = extra(s, Q, G, reg)
            s.add(Q, G, SKIN, c, W=w)
        return s
    skirts = (); settled = True; drop = (); pic = None; relief = 1.
    face_on = 0                                                                                 # 1: one half of the face is still kept on
    def rotten(s, Q, c, reg):
        b = blotch(Q, 26, 3); v = np.abs(blotch(Q, 34, 11)); g = lambda c, h, k: c * (1 - np.clip(k, 0, 1)[:, None]) + hexc(h) * np.clip(k, 0, 1)[:, None]; c0, Q0 = c, Q; c = g(c, '8a9a6a', np.full(len(Q), .62)); c = g(c, '5a3a5e', (b - .1) * 1.3); c = g(c, '1c0a18', (.10 - v) * 14); Q = Q.copy()
        if reg != 'head': return Q, c
        P = s.P; e = np.array([(p.min(0) + p.max(0)) / 2 for p in (P[np.unique([i for f in s.mh.faces(f'helper-{d}-eye') for i in f])] for d in 'lr')])[0]; y, z = np.abs(Q[:, 1]), Q[:, 2]; fr = Q[:, 0] > s.hd[0] + .02; r = np.hypot((y - e[1]) / 1.12, z - e[2] - .001); mz = s.seam(); bone = smoothstep(.2, .5, blotch(Q, 17, 21)) * fr; c = g(c, 'd8cda4', bone * .9); hole = np.clip((.0235 - r) / .005, 0, 1) * fr; Q[:, 0] -= .016 * hole * np.clip(1.3 - r / .02, 0, 1); c = g(c, '08030a', hole)
        ns = np.clip((.0125 - np.hypot(y * (1.3 + (z - e[2] + .040) * 14), (z - e[2] + .040) * .72)) / .003, 0, 1) * fr; nb = np.exp(-(y / .016) ** 2 - ((z - e[2] + .042) / .017) ** 2) * fr; Q[:, 0] -= .021 * nb; c = g(c, '08030a', ns); w = .050; k = np.clip(y / w, 0, 1); up = .013 + .007 * k ** 2; lo = .014 - .010 * k ** 2; dz = z - mz - .010 * k ** 2; t = (dz < up) & (dz > -lo) & (y < w) & fr; c = np.where(t[:, None], hexc('e8dcae') * (.55 + .45 * np.abs(np.sin(Q[:, 1] * math.pi / .0082)) ** .4)[:, None], c); c = np.where((t & (np.abs(np.sin(Q[:, 1] * math.pi / .0082)) < .28))[:, None], hexc('1a0a10'), c); c = np.where((t & (np.abs(dz) < .0017))[:, None], hexc('0a0308'), c); rim = fr & (y < w + .004) & (dz < up + .003) & (dz > -lo - .003) & ~t; c = np.where(rim[:, None], hexc('6a1220'), c); Q[:, 0] -= .010 * np.exp(-((y - .047) / .013) ** 2 - ((z - e[2] + .058) / .018) ** 2) * fr
        if s.face_on: cr = Q0[:, 1] + .006 * np.sin(z * 190) + .004 * np.sin(z * 470 + 1) - .006; k = np.clip(cr / .0016, 0, 1) * (s.neck[2] + .02 < z); k1 = k[:, None]; c = c * (1 - k1) + (c0 * .88 + .07) * k1; c = g(c, '0a0308', np.exp(-(cr / .0016) ** 2) * fr); hair = np.abs(np.sin(z * 90 + Q0[:, 1] * 160 + 2 * np.sin(Q0[:, 1] * 210))) < .035; c = g(c, '1a0a14', .8 * k * hair * fr); Q = Q * (1 - k1) + (Q0 + [.004, 0, 0]) * k1
        return Q, c
    def seam(s):
        """the height where the lips meet"""
        P, F = compact(s.P, s.mh.faces('body'))[:2]; t = s.surf(P, F); m = (s.P[15060:15128, 2].min() + s.P[14992:15060, 2].max()) / 2; Z = np.arange(m - .012, m + .012, .0005); X = np.array([(t.ray_cast((1, .0004, z), (-1, 0, 0))[0] or (0, 0, 0))[0] for z in Z]); d = np.convolve(X, np.ones(3) / 3, 'same'); c = X - (np.maximum.accumulate(X) + 0) ; c2 = X - np.maximum.accumulate(X[::-1])[::-1]; return float(Z[np.argmin(np.maximum(c, c2))])
    def eyes(s, iris='5a7a8a', white='e9e2d6', size=1.0, look=(0, 0), pupil=.32, slit=False):
        if ROT and not s.face_on: iris, white, size, slit = 'ffb010', 'ffd040', size * .62, True
        for d in 'lr':
            P, F = compact(s.P, s.mh.faces(f'helper-{d}-eye'))[:2]; c = (P.min(0) + P.max(0)) / 2; r = np.linalg.norm(P - c, axis=1).max(); a = unit(np.array([1, look[0], look[1]])); n, m = 128, 110; th = np.linspace(0, math.pi, m) ** 1.0; Q = np.array([[math.cos(t), math.sin(t) * math.cos(p), math.sin(t) * math.sin(p)] for t in th for p in np.arange(n) / n * 2 * math.pi]); G = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(m - 1) for j in range(n)]; t = np.repeat(th, n); R = between([1, 0, 0], a); e = np.where(t < .20 if not slit else (np.abs(Q[:, 1]) < .06) & (np.abs(Q[:, 2]) < .5), 0, 1); ph = np.arctan2(Q[:, 2], Q[:, 1]); im = picture(f'{s.mh.d}/eyes/materials/green_eye.png'); I = .53; rp = np.where(t < I, 116 * t / I, 116 + 174 * (t - I) / 1.0); tx = sample(im, np.c_[(300 + np.minimum(rp, 285) * np.cos(ph)) / 1024, 1 - (719 - np.minimum(rp, 285) * np.sin(ph)) / 1024]) ** 2.2; g_ = tx.mean(1, keepdims=True); ir = g_ / .085 * (hexc(iris) * .8 + hexc(iris).mean() * .2) * (1 + .5 * np.clip(-Q[:, 2:3] * 2.4, 0, 1)); wh = tx / np.array([.60, .60, .58]) * hexc(white) * (1 - .5 * np.clip((Q[:, 2:3] - .10) * 2.4, 0, 1)); k = smoothstep(I - .03, I + .035, t)[:, None]; col = ir * (1 - k) + wh * k
            if slit: col = np.where((t < .60)[:, None], hexc(iris) * (.75 + .5 * (t / .56))[:, None], hexc(white))
            col = np.where((e == 0)[:, None], .003, col); col = np.where((np.hypot(Q[:, 1] - .20, Q[:, 2] - .24) < .070)[:, None], 1.3, col) if not slit else col; s.add(c + Q @ R.T * r * size - ([.006, 0, 0] if ROT and not s.face_on else 0), G, EYE, col, bone='head')
    def hair(s, style, col, vox=.0045, grow=1.0, clump=.0035, tip=None, shift=(0, 0, 0), strands=420, lock=(.05, .13, .0022), hat=False, push=0., cut=0.):
        """their hair cards fused into one carved mass"""
        P, F, W, _ = s.mh.garment(s.C, f'hair/{style}/{style}'); P = AX(P); hc = s.hd + np.array([.02, 0, .08]); P = hc + (P - hc) * grow + np.array(shift); P[:, 0] -= push * smoothstep(s.hd[2] - .02, s.hd[2] - .16, P[:, 2]) * (P[:, 0] < s.hd[0] + .03); z0_ = s.hd[2] - .10; lo_ = P[:, 2] < z0_; P[lo_, 2] = z0_ + (P[lo_, 2] - z0_) * (1 - cut); P, F = run(P, F, ('SOLIDIFY', dict(thickness=vox * 1.9, offset=0)), *VOX(vox, 5)); N = normals(P, F); v = P - hc; an = np.arctan2(v[:, 1], v[:, 0] + .03); r = (.65 * np.abs(np.sin(an * 15 + 2.2 * np.sin(v[:, 2] * 16) + 1.3 * np.sin(an * 5))) + .35 * np.abs(np.sin(an * 41 + 3 * np.sin(v[:, 2] * 21)))); P = P + N * (((r - .5) * clump * 1.3) - .0022 * bool(strands))[:, None]; c = hexc(col) * (.45 + .85 * r)[:, None]
        if tip: k = smoothstep(.02, .20, s.top - P[:, 2])[:, None]; c = c * (1 - k) + hexc(tip) * (.5 + .8 * r)[:, None] * k
        q = s.parts[0]; d_ = cKDTree(P).query(q[0])[0]; k = (np.clip((.016 - d_) / .008, 0, 1) * smoothstep(s.top - .075, s.top - .045, q[0][:, 2]))[:, None]; q[3][:] = q[3] * (1 - k) + hexc(col) * .5 * k                                      # no bald seams
        if strands: s.strands(P, F, c, int(strands * 7), lock[0], lock[1], lock[2] * .36, at=((P - hc) * N).sum(1) > 0 if not hat else (((P - hc) * N).sum(1) > 0) & (P[:, 2] < s.top - .085))
        w = np.zeros((len(P), len(s.mh.bones))); w[:, s.mh.bi['head']] = 1; low = smoothstep(s.hd[2] - .02, s.hd[2] - .14, P[:, 2])[:, None]; s.add(P, F, HAIR, c, W=w * (1 - low) + s.weights(P) * low)
    def strands(s, P, F, c, n, l0, l1, rad, at=None, way=None, lift=.0014):
        """single locks laid over the mass, following it down from the crown, thinning to nothing"""
        t = s.surf(P, F); r = np.random.default_rng(s.seed + len(s.parts)); N = normals(P, F); fr = ~((P[:, 0] > s.hd[0] + .035) & (P[:, 2] < s.top - .075) & (np.abs(P[:, 1]) < .055)); at = fr if at is None else at & fr; hc = s.hd + np.array([.0, 0, .075]); cr = np.array([s.hd[0] - .035, 0, s.top]); ok = np.where((((P - hc) * N).sum(1) > 0) if at is None else at)[0]; V, G, C, o = [], [], [], 0
        for i in r.choice(ok, n):
            p, nn = P[i].copy(), N[i]; L = r.uniform(l0, l1); m = 9; w = rad * r.uniform(.55, 1.25); pts = [p + nn * lift]; d0 = None; free = 0
            for _ in range(m - 1):
                g = way(p) if way else unit((p - cr) * [1, 1, .35]) * float(np.clip((p[2] - hc[2]) / .07, 0, 1)) + np.array([-.10, 0, -1.]) * float(np.clip(1.25 - (p[2] - hc[2]) / .07, .12, 1)); g = g - nn * (g @ nn); g = unit(g if d0 is None else g * .55 + d0 * .45); d0 = g; h = t.find_nearest(Vector(p + g * L / m))
                if h[0] is None: break
                q, k = np.array(h[0]), np.array(h[1]); 
                if np.linalg.norm(q - p) < L / m * .35:
                    if free: break
                    free = 1; q = p + g * L / m * .7; k = nn
                p, nn = q, k; pts.append(p + nn * lift)
            if len(pts) < 5 or free and any(q[0] > s.hd[0] + .045 and abs(q[1]) < .062 and q[2] < s.top - .060 for q in pts): continue
            pts = np.array(pts); u = np.linspace(0, 1, len(pts)); W_ = w * np.clip(np.minimum(u * 5 + .25, (1 - u) * 2.2), .04, 1); T = unit(np.gradient(pts, axis=0)); A = unit(np.cross(T, np.tile(nn, (len(pts), 1)))); B = np.cross(T, A); a = np.arange(5) / 5 * 2 * math.pi; X = (pts[:, None] + (A[:, None] * np.cos(a)[None, :, None] + B[:, None] * np.sin(a)[None, :, None] * .7) * W_[:, None, None]).reshape(-1, 3); k = len(pts); V.append(X); G += [(o + i * 5 + j, o + i * 5 + (j + 1) % 5, o + (i + 1) * 5 + (j + 1) % 5, o + (i + 1) * 5 + j) for i in range(k - 1) for j in range(5)]; C.append(np.tile(c[i] * r.uniform(.7, 1.9) + .004, (len(X), 1))); o += len(X)
        if not V: return
        V = np.concatenate(V); w = np.zeros((len(V), len(s.mh.bones))); w[:, s.mh.bi['head']] = 1; low = smoothstep(s.hd[2] - .02, s.hd[2] - .14, V[:, 2])[:, None]; s.add(V, G, HAIR, np.concatenate(C), W=w * (1 - low) + s.weights(V) * low)
    def curls(s, P, F, col, n=1500, r0=.0062, w=.0017):
        """tight coils standing off the mass"""
        q = np.random.default_rng(s.seed); N = normals(P, F); hc = s.hd + np.array([0, 0, .075]); ok = np.where(((P - hc) * N).sum(1) > .02)[0]; V, G, C, o = [], [], [], 0; a = np.linspace(0, 2 * math.pi * 1.6, 13); th = np.arange(5) / 5 * 2 * math.pi
        for i in q.choice(ok, n):
            nn = unit(N[i] + q.normal(0, .35, 3)); X = unit(np.cross(nn, q.normal(0, 1, 3))); Y = np.cross(nn, X); r = r0 * q.uniform(.6, 1.2); c = P[i] + np.outer(np.linspace(-.003, .012 * q.uniform(.5, 1.1), 13), nn) + r * (np.outer(np.cos(a), X) + np.outer(np.sin(a), Y)); T = unit(np.gradient(c, axis=0)); A = unit(np.cross(T, nn)); B = np.cross(T, A); R = w * np.clip((1 - np.linspace(0, 1, 13)) * 3, .15, 1); V.append((c[:, None] + (A[:, None] * np.cos(th)[None, :, None] + B[:, None] * np.sin(th)[None, :, None]) * R[:, None, None]).reshape(-1, 3)); G += [(o + k * 5 + j, o + k * 5 + (j + 1) % 5, o + (k + 1) * 5 + (j + 1) % 5, o + (k + 1) * 5 + j) for k in range(12) for j in range(5)]; o += 65; C.append(np.tile(hexc(col) * q.uniform(.7, 2.4), (65, 1)))
        s.add(np.concatenate(V), G, HAIR, np.concatenate(C), bone='head')
    def shoes(s, n, col, sole='17140f', heel=None, point=0):
        P, F, W, _ = s.mh.garment(s.C, f'clothes/{n}/{n}'); P = AX(P)
        if point:                                                                                  # drawn out to a point
            for g in (1, -1): m = P[:, 1] * g > 0; x = P[m, 0]; u = smoothstep(np.quantile(x, .45), x.max(), x); y0 = np.median(P[m, 1][u > .3]); P[m, 1] = y0 + (P[m, 1] - y0) * (1 - .62 * point * u - .12); P[m, 0] += .035 * point * u ** 2; P[m, 2] *= 1 - .35 * point * u
        P, F = run(P, F, SUB(1)); s.add(P, F, GLOSS, np.where((P[:, 2] < .022)[:, None], hexc(sole), hexc(col)))
    # ---- finish
    def pose(s, stoop=0, curl=(16, 26, 18), arms=(.05, .10), hold=''):
        """arms down, fingers half closed; then sixteen bones instead of a hundred and sixty-three"""
        J = s.J; B = s.mh.rig['bones']; R = {}; stoop = stoop * .15 - 3.5; arms = (arms[0] * .6, min(arms[1], .10 + arms[1] * .4))      # everybody stands up straight
        for d, g in (('L', 1), ('R', -1)):
            S_, E_, W_ = [J[f'{n}.{d}____head'] for n in ('upperarm01', 'lowerarm01', 'wrist')]; a = between(E_ - S_, [arms[0], g * arms[1], -1]); R[f'upperarm01.{d}'] = a; R[f'lowerarm01.{d}'] = between(a @ (W_ - E_), [arms[0] + .10, g * .03, -1]) ; h, k, f = [J[f'{n}.{d}____head'] for n in ('upperleg01', 'lowerleg01', 'foot')]; b = between(k - h, [.02, g * .015, -1]); R[f'upperleg01.{d}'] = b; R[f'lowerleg01.{d}'] = between(b @ (f - k), [-.02, 0, -1]); R[f'foot.{d}'] = (R[f'lowerleg01.{d}'] @ b).T
            for i in range(1, 6):
                a0 = J[f'finger{i}-1.{d}____head']; a1 = J[f'finger{i}-3.{d}____tail'] if f'finger{i}-3.{d}____tail' in J else J[f'finger{i}-3.{d}____head']; pn = unit(np.cross(J[f'finger2-1.{d}____head'] - W_, J[f'finger5-1.{d}____head'] - W_)) * g; ax = np.cross(a1 - a0, -pn); c = [q * ((.40, 1., 1., 1., 1.)[i - 1]) for q in (62, 78, 44)] if d in hold else [q * ((.38, .62, .85, 1.05, 1.25)[i - 1]) for q in ((17, 24, 14) if curl != 'own' else curl)] if s.settled else [q * ((.45, .75, 1, 1.12, 1.25)[i - 1]) for q in curl]
                for j in range(3): R[f'finger{i}-{j + 1}.{d}'] = rot(ax, c[j])
                if i == 1 and s.settled: ix = unit(J[f'finger2-1.{d}____head'] - W_); th = unit(a1 - a0); R[f'finger1-1.{d}'] = between(th, th * .42 + ix * .58 - pn * .10)      # the thumb lies along the hand
            if s.settled: f_ = unit(W_ - E_); R[f'lowerarm02.{d}'] = rot(f_, g * 6); R[f'wrist.{d}'] = rot(f_, g * 10)      # palms to the thigh
        if stoop: R['spine03'] = rot([0, 1, 0], stoop * .5); R['spine01'] = rot([0, 1, 0], stoop * .5); R['neck01'] = rot([0, 1, 0], -stoop * .35)
        G = {}
        for b in s.mh.bones:
            p = B[b]['parent']; h = J[b + '____head'] if b + '____head' in J else J[B[b]['head']]; M = np.eye(4); r = R.get(b, np.eye(3))
            if b.startswith(('lowerarm01', 'lowerleg01', 'foot')) and b in R: pr = G[p][:3, :3]; r = pr.T @ R[b] @ pr
            M[:3, :3] = r; M[:3, 3] = h - r @ h; G[b] = (G[p] @ M) if p else M
        T = np.stack([G[b] for b in s.mh.bones]); mv = lambda P, W: np.einsum('vb,bij,vj->vi', W, T[:, :3], np.c_[P, np.ones(len(P))]); pt = lambda n: G[n.split('____')[0]][:3] @ np.r_[J[n], 1]
        def of(b):
            d = 0 if b.endswith('.L') else 1
            if b.startswith(('upperarm',)): return (3, 5)[d]
            if b.startswith(('lowerarm', 'wrist', 'finger', 'meta')): return (4, 6)[d]
            if b.startswith('upperleg'): return (7, 11)[d]
            if b.startswith('lowerleg'): return (8, 12)[d]
            if b.startswith('foot'): return (9, 13)[d]
            if b.startswith('toe'): return (10, 14)[d]
            if b.startswith(('root', 'pelvis', 'spine05')): return 0
            if b.startswith(('spine', 'clav', 'shoulder', 'breast', 'neck01')): return 1
            return 2
        M16 = np.zeros((len(s.mh.bones), 16)); [M16.__setitem__((i, of(b)), 1) for i, b in enumerate(s.mh.bones)]; j = np.array([pt(n + '____head') for n in ('root', 'spine04', 'neck02', 'upperarm01.L', 'lowerarm01.L', 'upperarm01.R', 'lowerarm01.R', 'upperleg01.L', 'lowerleg01.L', 'foot.L', 'toe2-1.L', 'upperleg01.R', 'lowerleg01.R', 'foot.R', 'toe2-1.R', 'root')]); sh = {g: pt(f'upperarm01.{d}____head') for d, g in (('L', 1), ('R', -1))}
        def settle(P, m):                                                                            # cloth over the shoulder drops with the arm, it does not stand up in a ball
            if m not in (CLOTH, GLOSS, HAIR, METAL) or not s.settled: return P
            for g, c in sh.items(): v = P - c; w = np.exp(-(np.linalg.norm(v * [1, 1, .9], axis=1) / .13) ** 2); up = np.clip(v[:, 2] - .010, 0, None); ou = np.clip(v[:, 1] * g - .045, 0, None); P = P - np.c_[0 * w, g * w * ou * .55, w * up * .62 * smoothstep(-.10, .02, v[:, 1] * g)]
            return P
        def hang(P, W):                                                                              # a skirt is one cloth: what hangs between the legs is pulled by both
            W = W.copy(); t = W[:, 7:15].sum(1); u = smoothstep(-.13, .13, P[:, 1]); kn = (j[8][2] + j[12][2]) / 2; k = .62 * smoothstep(kn + .10, kn - .22, P[:, 2]); lo = smoothstep(j[7][2] + .06, j[7][2] - .12, P[:, 2]) * (t > .02); nt = t * (1 - .12 * lo); W[:, 7:15] *= (1 - lo)[:, None]; W[:, 0] += lo * t * .12
            for c_, q in ((7, u), (11, 1 - u)): W[:, c_] += lo * nt * q * (1 - k); W[:, c_ + 1] += lo * nt * q * k
            return W
        out = [(settle(mv(P, W), m) if len(P) > 2500 or m == METAL or i in s.drop else mv(P, W), F, m, c, hang(P, W @ M16) if i in s.skirts else W @ M16, s.pat.get(i, np.zeros((len(P), 3)))) for i, (P, F, m, c, W) in enumerate(s.parts)]; z = min(p[0][:, 2].min() for p in out); j[:, 2] -= z; [p[0].__setitem__((slice(None), 2), p[0][:, 2] - z) for p in out]; s.hand = {d: pt(f'finger3-1.{d}____head') - [0, 0, z] for d in 'LR'}; s.out, s.j = out, j; return s
    def prop(s, P, F, mat, col, b): P = np.asarray(P, float); W = np.zeros((len(P), 16)); W[:, b] = 1; s.out.append((P, [tuple(map(int, f)) for f in F], mat, np.broadcast_to(hexc(col) if isinstance(col, str) else col, (len(P), 3)).copy(), W, np.zeros((len(P), 3)))); return s
    def save(s, path, grades=(1, .20, .035)):
        d = dict(j=s.j, top=max(p[0][:, 2].max() for p in s.out))
        for g, k in enumerate(grades):
            P, F, M, C, W, U = [], [], [], [], [], []; o = 0
            for p, f, m, c, w, u in s.out:
                if k < 1 and m == HAIR and len(p) > 6000:                                         # of the single hairs only some, further off, and those thicker
                    import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components as cc; a_ = np.concatenate([np.array(q)[:, None] for q in f])[:, 0]; n_ = np.array([len(q) for q in f]); st = np.r_[0, np.cumsum(n_)[:-1]]; b_ = np.roll(a_, -1); b_[st + n_ - 1] = a_[st]; N_, l_ = cc(sp.coo_matrix((np.ones(len(a_)), (a_, b_)), (len(p),) * 2), False)
                    if N_ > 150: ct = np.bincount(l_); cen = np.stack([np.bincount(l_, p[:, i]) / ct for i in range(3)], 1); go = np.random.default_rng(1).random(N_) < (.30 if g == 1 else .04); kv = go[l_]; f = [q for q in f if kv[q[0]]]; ix = np.full(len(p), -1); ix[kv] = np.arange(kv.sum()); f = [tuple(ix[list(q)]) for q in f]; p, c, w, u = p[kv], c[kv], w[kv], u[kv]; P.append(p); F += [tuple(x + o for x in q) for q in f]; M += [m] * len(f); C.append(c); W.append(w); U.append(u); o += len(p); continue
                if k < 1 and len(f) > 60:
                    q, f2 = run(p, f, ('DECIMATE', dict(ratio=max(k, 40 / len(f))))); i = cKDTree(p).query(q)[1]; p, f, c, w, u = q, f2, c[i], w[i], u[i]
                P.append(p); F += [tuple(x + o for x in q) for q in f]; M += [m] * len(f); C.append(c); W.append(w); U.append(u); o += len(p)
            n = np.array([len(f) for f in F]); d |= {f'P{g}': np.concatenate(P).astype('f4'), f'L{g}': np.concatenate([np.array(f) for f in F]).astype('i4'), f'n{g}': n.astype('u1'), f'M{g}': np.array(M, 'u1'), f'C{g}': np.concatenate(C).astype('f4'), f'W{g}': np.concatenate(W).astype('f2'), f'U{g}': np.concatenate(U).astype('f4')}
        np.savez(path, **d); return {g: len(d[f'n{g}']) for g in range(len(grades))}
if __name__ == '__main__':
    import people, cast; people.ROT = cast.people_rot = '--rot' in sys.argv; sys.argv = [a for a in sys.argv if a != '--rot']; bpy.ops.wm.read_factory_settings(use_empty=True); mh = MH(sys.argv[1]); os.makedirs(sys.argv[2], exist_ok=True); import time
    for n in sys.argv[3:] or cast.CAST: t = time.time(); print(n, cast.CAST[n](mh).save(f'{sys.argv[2]}/{n}{"_rot" if people.ROT else ""}.npz'), f'{time.time() - t:.0f}s', flush=True)
