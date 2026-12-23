"""Movers, step 1: 32 plain white figures of a few faceted volumes on a 16-bone skeleton and the vehicles with separate wheels, as flat arrays. Usage: m1_movers.py <work dir>
Local frame: +x forward, +y left, z up. Needs assets/people_rig.npz (src/humans.py <makehuman/data> rig) and a Python with bpy."""
import json, math, os, re, sys, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '..', 'src'))
import importlib.util as U; q = U.spec_from_file_location('table', H + '/materials.py'); table = U.module_from_spec(q); q.loader.exec_module(table); params = table.params      # src has a module of the same name
import bpy, blend, vehicles as V; from geom import G, box, lathe; from embreex import rtcore_scene as rtcs; from embreex.mesh_construction import TriangleMesh; from scipy.spatial import cKDTree
work = sys.argv[1]; os.makedirs(work, exist_ok=True); blend.reset(); rng = np.random.default_rng(2)
mats, VO, SK, IX, MT, geoms = {}, [], [], [], [], []; vo = io = 0
def arr(c, a, n, t='f4'): x = np.empty(len(c) * n, t); c.foreach_get(a, x); return x.reshape(-1, n) if n > 1 else x
def tris(me):
    ls = arr(me.polygons, 'loop_start', 1, 'i4'); lt = arr(me.polygons, 'loop_total', 1, 'i4'); pm = arr(me.polygons, 'material_index', 1, 'i4'); f, m = [], []
    for i in range(int(lt.max()) - 2): k = lt > i + 2; f.append(np.stack([ls[k], ls[k] + i + 1, ls[k] + i + 2], 1)); m.append(pm[k])
    return np.concatenate(f), np.concatenate(m)
def light(p, t, m, nv, vn, ground=True, R=64, reach=1.1):
    """Ambient occlusion of the piece itself over a ground plane; indoor materials store lamp light, as in 4_bake.py."""
    mp = [params(n) for n in mats]; ty = np.array([q['type'] for q in mp]); ind = np.array([q['indoor'] for q in mp]); T = p[t[ty[m] != 8]]
    if ground: g = np.array([[-20, -20, 0], [20, -20, 0], [20, 20, 0], [-20, 20, 0]], 'f4'); T = np.concatenate([T, g[[[0, 1, 2], [0, 2, 3]]]])
    S = rtcs.EmbreeScene(); TriangleMesh(S, T.astype('f4')); s = np.where(vn[:, 2] >= 0, 1., -1.); a = -1 / (s + vn[:, 2]); b = vn[:, 0] * vn[:, 1] * a; X = np.stack([1 + s * vn[:, 0] ** 2 * a, s * b, -s * vn[:, 0]], 1); Y = np.stack([b, s + vn[:, 1] ** 2 * a, -vn[:, 1]], 1)
    k = (np.arange(R) + .5) / R; ph = np.arange(R) * math.pi * (3 - 5 ** .5) + rng.random((nv, 1)) * 6.283; r = np.sqrt(k); d = X[:, None] * (np.cos(ph) * r)[..., None] + Y[:, None] * (np.sin(ph) * r)[..., None] + vn[:, None] * np.sqrt(1 - k)[None, :, None]
    h = S.run(np.repeat(p + vn * .012, R, 0).astype('f4'), d.reshape(-1, 3).astype('f4'), dists=np.full(nv * R, reach, 'f4'), query='DISTANCE'); ao = np.where(h < reach * .999, np.sqrt(np.clip(h / reach, 0, 1)), 1).reshape(nv, R).mean(1)
    vm = np.zeros(nv, int); vm[t.ravel()] = np.repeat(m, 3); q = np.nonzero(ind[vm] > 0)[0]; L = np.isin(m, [i for i, n in enumerate(mats) if n in ('lamp', 'shoplamp', 'taxi')])
    if len(q) and L.any():
        c = p[t[L]].mean(1); ar = np.linalg.norm(np.cross(p[t[L, 1]] - p[t[L, 0]], p[t[L, 2]] - p[t[L, 0]]), axis=1) / 2; n = max(1, 160 // len(c)); w = rng.dirichlet((1, 1, 1), (len(c), n)); c = (p[t[L]][:, None] * w[..., None]).sum(2).reshape(-1, 3); ar = np.repeat(ar / n, n) / 4 * 5; E = np.zeros(len(q))
        for x, a_ in zip(c, ar): v = x - p[q]; dd = np.maximum(np.linalg.norm(v, axis=1), .35); v = v / dd[:, None]; g = np.abs((v * vn[q]).sum(1)); E += a_ / dd ** 2 * g + .35 * a_ / (dd ** 2 + 2)
        ao[q] = np.sqrt(np.clip(E / 4, 0, 1))
    return ao
def add(me, name, bone, world=None, ground=True, **meta):
    """bone: (nv, 16) weights or one bone per vertex."""
    global vo, io
    co = arr(me.vertices, 'co', 3); lv = arr(me.loops, 'vertex_index', 1, 'i4'); nl = arr(me.corner_normals, 'vector', 3); uv = arr(me.uv_layers[0].data, 'uv', 2) if me.uv_layers else np.zeros((len(lv), 2), 'f4'); f, m = tris(me)
    if world is not None: co = co @ world[:3, :3].T + world[:3, 3]; nl = nl @ world[:3, :3].T
    nl /= np.maximum(np.linalg.norm(nl, axis=1, keepdims=True), 1e-9); q = np.ascontiguousarray(np.c_[lv, np.round(nl * 63).astype('i4')]); _, first, inv = np.unique(q.view([('', q.dtype)] * 4).ravel(), return_index=True, return_inverse=True); src = lv[first]; p = co[src]; n = nl[first]; t = inv.ravel()[f]
    ok = np.linalg.norm(np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]), axis=1) > 1e-9; g = np.array([mats.setdefault(re.sub(r'\.\d+$', '', x.name), len(mats)) for x in me.materials]); t, m = t[ok], g[m[ok]]
    if 'indicator' in mats:
        q = m == mats['indicator']; left = p[t].mean(1)[:, 1] > 0
        if q.any(): m = np.where(q, np.where(left, mats.setdefault('indicator_l', len(mats)), mats.setdefault('indicator_r', len(mats))), m)
    bone = np.asarray(bone); w = np.eye(16)[np.broadcast_to(bone, len(co))] if bone.ndim < 2 else bone; w = w[src]; o = np.argsort(-w, 1)[:, :4]; w4 = np.take_along_axis(w, o, 1); w4 /= w4.sum(1, keepdims=True); b4 = np.round(w4 * 255).astype(int); b4[:, 0] += 255 - b4.sum(1)
    ao = .80 + .16 * np.clip(p[:, 2] / 1.2, 0, 1) if name == 'figure' else light(p, t, m, len(p), n, ground); VO.append(np.c_[p, n, uv[first], ao].astype('f4')); SK.append(np.c_[np.where(b4 > 0, o, o[:, :1]), b4].astype('u1')); IX.append(t.astype('u4')); MT.append(m.astype('u1')); geoms.append(dict(name=name, v=[vo, len(p)], i=[io, len(t)], **meta)); vo += len(p); io += len(t); return len(geoms) - 1
R3 = lambda a: np.round(np.asarray(a, float), 4).tolist(); out = dict(people=[], cars=[], blinds=[], lamps={})
D = np.load(blend.ROOT + '/assets/people_rig.npz')
FLIP = (lambda g: -1 if (lambda P, f: np.dot(np.cross(P[f[1]] - P[f[0]], P[f[2]] - P[f[0]]), P[f].mean(0) - P.mean(0)))(np.concatenate(g.V), np.asarray(g.F[0])[0]) < 0 else 1)((lambda g: (box(g, 0, 1, 0, 1, 0, 1, 'figure'), g)[1])(G()))
def figure(j, c, bag, height, kind):
    """A plain white scale figure: head, body, arms and legs as a few faceted volumes, bound to the same bones."""
    from scipy.spatial import ConvexHull
    g, W = G(), []
    def solid(P, w):                                                # faceted convex volume; w: bone shares per point
        P = np.array(P, float); h = ConvexHull(P); f = [t if (np.dot(np.cross(P[t[1]] - P[t[0]], P[t[2]] - P[t[0]]), e[:3]) > 0) == (FLIP > 0) else t[::-1] for t, e in zip(h.simplices, h.equations)]; g.add(P, np.array(f), 'figure'); W.append(np.array(w))
    def ring(x, y, z, a, b, k=.45): return [(x + a * u, y + b * v, z) for u, v in ((1, k), (k, 1), (-k, 1), (-1, k), (-1, -k), (-k, -1), (k, -1), (1, -k))]
    def bones(n, **q): e = np.zeros(16); [e.__setitem__(int(b[1:]), v) for b, v in q.items()]; return [e] * n
    def limb(R, B): [solid(R[i] + R[i + 1], B[i] + B[i + 1]) for i in range(len(R) - 1)]
    s = height / 1.75; hip, sh = j[0], j[3]; w = abs(sh[1]); top = sh[2] + .055 * s; x1 = j[1][0]
    # head: a tall cut stone on a short neck
    z0, hx = j[2][2] + .015 * s, j[2][0] + .028 * s; zt = height; m = (zt - z0) / 2
    solid(ring(hx + .010 * s, 0, z0 + .004, .050 * s, .040 * s) + ring(hx + .004 * s, 0, z0 + m * .62, .086 * s, .066 * s) + ring(hx - .004 * s, 0, z0 + m * 1.35, .094 * s, .072 * s) + ring(hx - .010 * s, 0, zt - .032 * s, .074 * s, .055 * s) + ring(hx - .012 * s, 0, zt, .036 * s, .026 * s), bones(40, b2=1))
    solid(ring(j[2][0] - .012 * s, 0, top - .03 * s, .056 * s, .062 * s) + ring(j[2][0] + .008 * s, 0, z0 + .05 * s, .048 * s, .047 * s), bones(8, b1=1) + bones(8, b2=1))
    # body: shoulders to waist, then a jacket, coat or dress hem that follows the legs
    hem = {0: hip[2] - .06 * s, 1: hip[2] - .32 * s, 2: hip[2] - .20 * s}[kind]; hw, hd = {0: (.158, .108), 1: (.205, .165), 2: (.178, .132)}[kind]; waist = (j[1][2] + .06 * s); ww = {0: .152, 1: .132, 2: .150}[kind]
    chest = ring(sh[0] - .012, 0, sh[2] - .02, .108 * s, w * 1.12); wr = ring(x1 + .012, 0, waist, .100 * s, ww * s)
    solid(ring(sh[0] - .012, 0, top, .050 * s, w * .42) + chest, bones(16, b1=1)); solid(chest + wr, bones(16, b1=1))
    low = ring(hip[0], 0, hem, hd * s, hw * s); leg = 0 if kind == 0 else .62; bw = [bones(1, b0=1 - leg, **{('b7' if p[1] > 0 else 'b11'): leg})[0] for p in low]; solid(wr + low, bones(8, b1=1) + bw)
    for sd in (0, 1):
        y = 1 if sd == 0 else -1; a, h = 3 + sd * 2, 7 + sd * 4; S_, E_, H_, K_, A_ = j[a], j[a + 1], j[h], j[h + 1], j[h + 2]; d = np.subtract(E_, S_); q = np.add(E_, [d[0] * .5 + .05 * s, d[1] * .3 - y * .004, d[2] * 1.12])
        limb([ring(S_[0] - .008, S_[1] - y * .004, S_[2] - .012, .052 * s, .036 * s), ring(E_[0], E_[1], E_[2], .043 * s, .034 * s), ring(q[0], q[1], q[2], .026 * s, .020 * s)], [bones(8, **{f'b{a}': 1}), bones(8, **{f'b{a}': .5, f'b{a+1}': .5}), bones(8, **{f'b{a+1}': 1})])
        limb([ring(H_[0], H_[1] * .82, H_[2] + .02 * s, .092 * s, .078 * s), ring(K_[0], K_[1], K_[2], .062 * s, .054 * s), ring(A_[0], A_[1], A_[2] - .005, .042 * s, .037 * s)], [bones(8, b0=.35, **{f'b{h}': .65}), bones(8, **{f'b{h}': .5, f'b{h+1}': .5}), bones(8, **{f'b{h+1}': 1})])
        fy = c[sd][3]; T = j[h + 3]; b9 = {f'b{h+2}': 1}; b10 = {f'b{h+3}': 1}; bq = {f'b{h+2}': .5, f'b{h+3}': .5}; mid = [(T[0], fy + v * .044 * s, z) for v in (-1, 1) for z in (0, .052 * s)]
        solid([(c[sd][0], fy + v * .033 * s, 0) for v in (-1, 1)] + [(A_[0] + u * .043 * s, A_[1] + v * .034 * s, A_[2] + .02 * s) for u in (-1, 1) for v in (-1, 1)] + mid, bones(6, **b9) + bones(4, **bq)); solid(mid + [(c[sd][2] + .012, fy + v * .024 * s, z) for v in (-1, 1) for z in (0, .024 * s)], bones(4, **bq) + bones(4, **b10))
    if bag: x, y, z = j[15]; solid([(x + u * .15 * s, y + v * .05, z + e) for u in (-1, 1) for v in (-1, 1) for e in (-.30 * s, .02)], bones(8, b15=1))
    return g, np.concatenate(W)
blend._M['figure'] = bpy.data.materials.new('figure')
for k in range(32):
    j, c, bag, height = D[f'j{k}'].astype(float), D[f'c{k}'].astype(float), int(D[f'b{k}']), float(D[f'v{k}'][:, 2].max()); g, w = figure(j, c, bag, height, (0, 1, 2, 2, 0, 1, 0, 0)[k % 8])
    out['people'].append(dict(g=add(blend.to_mesh(g, f'p{k}'), 'figure', w), j=R3(j), c=R3(c), bag=bag, h=round(height, 3)))
wheel = V.wheel; got = []
def spy(g, x, y, r, w, side, hub='steel'): a = g.n; wheel(g, x, y, r, w, side, hub); got.append((a, g.n, x, y - side * w / 2, r))
V.wheel = spy
def signals(g, L, W, bus, cab):                                         # turn signals set into the four corners
    P = np.concatenate(g.V)
    for sx in (-1,) if cab else (-1, 1):                              # the cab has its own front lamps
        for sy in (-1, 1):
            y, z = sy * (W / 2 - (.2 if bus else .36)), (1.15 if bus else .62 if sx > 0 else .80); k = (abs(P[:, 1] - y) < .16) & (abs(P[:, 2] - z) < .2); x = sx * (P[k, 0] * sx).max(); box(g, *sorted((x - sx * .05, x + sx * .012)), y - .07, y + .07, z - .035, z + .035, 'indicator')
def rear_panel(g): box(g, -5.6 - .014, -5.5, -.42, .42, 2.44, 2.86, 'black')
for name, fn, L, W in (('bus', V.bus, 11.2, 2.52), ('cab', V.cab, 4.58, 1.82), ('car1', lambda: V.car(1), 4.35, 1.84), ('car2', lambda: V.car(2), 4.8, 1.86), ('car3', lambda: V.car(3), 4.35, 1.84), ('car4', lambda: V.car(4), 4.8, 1.86), ('van', V.van, 5.3, 1.98)):
    got.clear(); g = fn(); bone = np.zeros(g.n, int); wh = sorted(got, key=lambda q: (-q[2], -q[3]))
    for i, q in enumerate(wh): bone[q[0]:q[1]] = i + 1
    if name == 'bus': rear_panel(g)
    signals(g, L, W, name == 'bus', name == 'cab'); bone = np.r_[bone, np.zeros(g.n - len(bone), int)]
    out['cars'].append(dict(name=name, g=add(blend.to_mesh(g, name), name, bone), wheels=R3([q[2:] for q in wh]), L=L, W=W))
def word(s, size, M):
    o = V.text(s, size, 'blindtext', M); bpy.context.view_layer.update(); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); return bpy.data.meshes.new_from_object(e), np.array(M, float)
for no, to, ways in (('88', 'Clapham Common', 'S'), ('159', 'Streatham', 'S'), ('453', 'Deptford', 'S'), ('12', 'Dulwich', 'S'), ('88', 'Parliament Hill', 'N'), ('453', 'Marylebone', 'N'), ('139', 'Golders Green', 'N'), ('94', 'Acton Green', 'NW'), ('98', 'Willesden', 'W'), ('390', 'Victoria', 'W'), ('55', 'Walthamstow', 'E'), ('73', 'Stoke Newington', 'E'), ('390', 'Archway', 'E'), ('98', 'Holborn', 'E')):
    front = lambda y: [[0, 0, 1, 5.625], [1, 0, 0, y], [0, 1, 0, 2.64], [0, 0, 0, 1]]; back = [[0, 0, -1, -5.618], [-1, 0, 0, 0], [0, 1, 0, 2.65], [0, 0, 0, 1]]
    out['blinds'].append(dict(no=no, to=to, ways=ways, g=[add(*(lambda me, M: (me, 'blind', 0, M))(*word(s, z, M)), ground=False) for s, z, M in ((no, .36, front(-.66)), (to, .19, front(.28)), (no, .34, back))]))
for n in ('sig_amber', 'sig_green'): blend._M[n] = bpy.data.materials.new(n)
for n, z, mt in (('red', 3.0, 'sig_red'), ('amber', 2.68, 'sig_amber'), ('green', 2.36, 'sig_green')):
    t = np.linspace(0, 2 * math.pi, 21)[:-1]; g = G(); g.add([[.094 * math.cos(a), -.274, z + .094 * math.sin(a)] for a in t] + [[0, -.284, z]], [[(i + 1) % 20, i, 20] for i in range(20)], mt); out['lamps'][n] = add(blend.to_mesh(g, n), 'lamp', 0, ground=False)
for f, a in (('V', VO), ('S', SK), ('I', IX), ('M', MT)): np.concatenate(a).tofile(f'{work}/{f}.bin')
json.dump(dict(mats=list(mats), geoms=geoms, **out), open(f'{work}/movers.json', 'w')); print('geoms', len(geoms), 'verts', vo, 'tris', io, 'mats', len(mats), 'missing', [n for n in mats if params(n).get('missing')])
