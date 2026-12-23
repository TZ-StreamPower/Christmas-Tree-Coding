"""Step 1: dump a built scene to flat arrays. Usage (python with bpy): 1_dump.py <zone.blend> <work dir> <circus|quadrant|selfridges>
Writes geo.npz: one entry per (mesh, mirrored) with welded corners, plus instances. Mirrored frames are baked so every matrix is right-handed."""
import os, re, sys, numpy as np, bpy
src, work, zone = sys.argv[1:4]; os.makedirs(work, exist_ok=True); bpy.ops.wm.open_mainfile(filepath=src)
def arr(c, a, n, t='f4'): x = np.empty(len(c) * n, t); c.foreach_get(a, x); return x.reshape(-1, n) if n > 1 else x
LAMP = {'sig_red': 'lens'}                                          # signal lamps are lit by the viewer
mats = {}; V, I, M, H, N = [], [], [], [], []; vo = io = 0; keys = {}; inst = []
def add(me, mirror, name, world=None):
    global vo, io
    co = arr(me.vertices, 'co', 3); lv = arr(me.loops, 'vertex_index', 1, 'i4'); nl = arr(me.corner_normals, 'vector', 3); ls = arr(me.polygons, 'loop_start', 1, 'i4'); lt = arr(me.polygons, 'loop_total', 1, 'i4'); pm = arr(me.polygons, 'material_index', 1, 'i4')
    uv = arr(me.uv_layers[0].data, 'uv', 2) if me.uv_layers else np.zeros((len(lv), 2), 'f4')
    if world is not None: co = co @ world[:3, :3].T + world[:3, 3]; nl = nl @ np.linalg.inv(world[:3, :3])
    if mirror: co = co * (1, -1, 1); nl = nl * (1, -1, 1)
    nl = nl / np.maximum(np.linalg.norm(nl, axis=1, keepdims=True), 1e-9)
    k = int(lt.max()); F = [(np.stack([ls[lt > i + 2 - 1], ls[lt > i + 2 - 1] + i + 1, ls[lt > i + 2 - 1] + i + 2], 1), pm[lt > i + 1]) for i in range(k - 2)]   # fan
    F = [(f[lt[lt > i + 1] > i + 2], m[lt[lt > i + 1] > i + 2]) for i, (f, m) in enumerate(F)]; tri = np.concatenate([f for f, _ in F]); tm = np.concatenate([m for _, m in F])
    q = np.c_[lv, np.round(nl * 63).astype('i4'), np.round(uv * 200).astype('i4')]; h = np.ascontiguousarray(q).view([('', q.dtype)] * q.shape[1]).ravel(); _, first, inv = np.unique(h, return_index=True, return_inverse=True)
    v = np.c_[co[lv[first]], nl[first], uv[first]].astype('f4'); t = inv[tri].astype('u4'); p = v[:, :3]; a = np.linalg.norm(np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]), axis=1); ok = a > 1e-9
    g = np.array([mats.setdefault(LAMP.get(k_ := re.sub(r'\.\d+$', '', m.name), k_), len(mats)) for m in me.materials] or [mats.setdefault('white', len(mats))])
    V.append(v); I.append(t[ok]); M.append(g[np.minimum(tm[ok], len(g) - 1)].astype('u1')); H.append((vo, len(v), io, int(ok.sum()))); N.append(name); vo += len(v); io += int(ok.sum()); return len(H) - 1
dg = bpy.context.evaluated_depsgraph_get()
moving = lambda o: o.type == 'MESH' and re.match(r"\('(person|veh)'", o.data.name) or o.type == 'FONT' and any(m and m.name.startswith('blindtext') for m in o.data.materials)
for o in bpy.data.objects:
    if moving(o): continue                                          # people and traffic are animated: see m1_movers.py
    w = np.array(o.matrix_world, 'f8')
    if o.type == 'FONT':
        e = o.evaluated_get(dg); me = e.to_mesh()
        if len(me.polygons): inst.append((add(me, False, 'text', w), *np.eye(4)[:3].ravel()))
        e.to_mesh_clear(); continue
    if o.type != 'MESH' or not len(o.data.polygons): continue
    mir = np.linalg.det(w[:3, :3]) < 0; k = (o.data.name, bool(mir))
    if k not in keys: keys[k] = add(o.data, mir, re.sub(r'\.\d+$', '', o.data.name)[:60])
    if mir: w = w @ np.diag([1, -1, 1, 1.])
    inst.append((keys[k], *w[:3].ravel()))
np.savez(f'{work}/geo.npz', V=np.concatenate(V), I=np.concatenate(I), M=np.concatenate(M), H=np.array(H, 'i8'), N=np.array(N), inst=np.array(inst, 'f8'), mats=np.array(sorted(mats, key=mats.get)))
print(zone, 'meshes', len(H), 'tris', io, 'verts', vo, 'instances', len(inst), 'materials', len(mats))
