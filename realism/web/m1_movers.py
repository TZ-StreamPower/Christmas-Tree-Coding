"""Movers, step 1: 32 people with a 16-bone skeleton and the vehicles with separate wheels, as flat arrays. Usage: m1_movers.py <work dir>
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
    bone = np.asarray(bone); w = np.eye(16)[np.broadcast_to(bone, len(co))] if bone.ndim < 2 else bone; w = w[src]; o = np.argsort(-w, 1)[:, :4]; w4 = np.take_along_axis(w, o, 1); w4 /= w4.sum(1, keepdims=True); b4 = np.round(w4 * 255).astype(int); b4[:, 0] += 255 - b4.sum(1)
    ao = light(p, t, m, len(p), n, ground); VO.append(np.c_[p, n, uv[first], ao].astype('f4')); SK.append(np.c_[np.where(b4 > 0, o, o[:, :1]), b4].astype('u1')); IX.append(t.astype('u4')); MT.append(m.astype('u1')); geoms.append(dict(name=name, v=[vo, len(p)], i=[io, len(t)], **meta)); vo += len(p); io += len(t); return len(geoms) - 1
R3 = lambda a: np.round(np.asarray(a, float), 4).tolist(); out = dict(people=[], cars=[], blinds=[], lamps={})
D = np.load(blend.ROOT + '/assets/people_rig.npz')
for k in range(32):
    g = G(); f = D[f'f{k}']; g.V, g.F, g.M, g.S, g.n = [D[f'v{k}']], [f], list(D[f'm{k}']), [not x for x in D[f'l{k}']], len(D[f'v{k}']); me = blend.to_mesh(g, f'p{k}')
    # winding is flipped on output: author mirrored faces so the result is right-handed
    out['people'].append(dict(g=add(me, 'person', D[f'w{k}']), j=R3(D[f'j{k}']), c=R3(D[f'c{k}']), bag=int(D[f'b{k}']), h=round(float(D[f'v{k}'][:, 2].max()), 3)))
wheel = V.wheel; got = []
def spy(g, x, y, r, w, side, hub='steel'): a = g.n; wheel(g, x, y, r, w, side, hub); got.append((a, g.n, x, y - side * w / 2, r))
V.wheel = spy
def rear_panel(g): box(g, -5.6 - .014, -5.5, -.42, .42, 2.44, 2.86, 'black')
for name, fn, L, W in (('bus', V.bus, 11.2, 2.52), ('cab', V.cab, 4.58, 1.82), ('car1', lambda: V.car(1), 4.35, 1.84), ('car2', lambda: V.car(2), 4.8, 1.86), ('car3', lambda: V.car(3), 4.35, 1.84), ('car4', lambda: V.car(4), 4.8, 1.86), ('van', V.van, 5.3, 1.98)):
    got.clear(); g = fn(); bone = np.zeros(g.n, int); wh = sorted(got, key=lambda q: (-q[2], -q[3]))
    for i, q in enumerate(wh): bone[q[0]:q[1]] = i + 1
    if name == 'bus': rear_panel(g); bone = np.r_[bone, np.zeros(g.n - len(bone), int)]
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
