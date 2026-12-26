"""The walker's hands, made like hands: the generic hand of the WebXR input profiles (MIT, hand/LICENSE.md) for shape and joints, and over it what a hand has that a model has not:
thick joints and thin bones between, pads, the folds and lines of the palm cut in, knuckles, tendons, veins, nails. It bends at its joints: pose()."""
import os, sys, math, tempfile, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); FING = ('index-finger', 'middle-finger', 'ring-finger', 'pinky-finger'); LEVEL = 3
N_ = ['wrist'] + [f'thumb-{x}' for x in ('metacarpal', 'phalanx-proximal', 'phalanx-distal', 'tip')] + [f'{f}-{x}' for f in FING for x in ('metacarpal', 'phalanx-proximal', 'phalanx-intermediate', 'phalanx-distal', 'tip')]
CH = [[1, 2, 3, 4]] + [[5 + 5 * i + k for k in range(5)] for i in range(4)]                       # thumb, then the four
to_ = lambda p: np.stack([-p[..., 1] - .018, .051 - p[..., 2], p[..., 0] - .034], -1)              # right hand: +y fingers, -z palm, -x thumb
un = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def bake(level=LEVEL):
    """the bare hand, once: points, faces, how much each joint holds each point"""
    f = f'{tempfile.gettempdir()}/hand-{level}-{int(os.path.getmtime(__file__))}.npz'
    if os.path.exists(f): return dict(np.load(f))
    import bpy, bmesh; had = set(bpy.data.objects); mats = set(bpy.data.materials); bpy.ops.import_scene.gltf(filepath=f'{HERE}/hand/right.glb'); new = [o for o in bpy.data.objects if o not in had]
    arm = next(o for o in new if o.type == 'ARMATURE'); o = next(o for o in new if o.type == 'MESH' and len(o.data.vertices) > 200); J = np.array([list(arm.matrix_world @ arm.data.bones[n].head_local) for n in N_]); o.modifiers.clear()
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.normal_update(); bmesh.ops.delete(bm, geom=[x for x in bm.faces if x.normal.z > .9 and min(v.co.z for v in x.verts) > .052], context='FACES'); bmesh.ops.join_triangles(bm, faces=bm.faces, angle_face_threshold=.7, angle_shape_threshold=.7); dl = bm.verts.layers.deform.verify(); wr = o.vertex_groups['wrist'].index
    for n, dz in ((0, .035), (1, .035), (2, .055)):                                                 # an arm for it: the open end drawn on, a little wider
        e = [x for x in bm.edges if x.is_boundary]; r = bmesh.ops.extrude_edge_only(bm, edges=e); v = [x for x in r['geom'] if isinstance(x, bmesh.types.BMVert)]; c = sum((x.co for x in v), v[0].co * 0) / len(v)
        for x in v: x.co = c + (x.co - c) * (1.04 if n else 1.0); x.co.x += .002; x.co.z = (x.co.z * (.4 if n == 0 else 0) + c.z * (.6 if n == 0 else 1)) + dz; x[dl].clear(); x[dl][wr] = 1.
    bm.to_mesh(o.data); bm.free(); m = o.modifiers.new('s', 'SUBSURF'); m.levels = m.render_levels = level; dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); n = len(me.vertices)
    P = np.zeros(n * 3, 'f4'); me.vertices.foreach_get('co', P); P = to_(P.reshape(-1, 3)); ix = {o.vertex_groups[x].index: i for i, x in enumerate(N_) if x in o.vertex_groups}; Wt = np.zeros((n, 25), 'f4')
    for i, v in enumerate(me.vertices):
        for g in v.groups:
            if g.group in ix: Wt[i, ix[g.group]] += g.weight
    Wt /= np.maximum(Wt.sum(1, keepdims=True), 1e-6); L = np.zeros(len(me.loops), 'i4'); me.loops.foreach_get('vertex_index', L); q = dict(P=P, F=L.reshape(-1, 4), W=Wt, J=to_(J)); [bpy.data.objects.remove(x) for x in new]; np.savez(f, **q); return q
def normals(P, F): a, b, c, d = (P[F[:, i]] for i in range(4)); n = np.cross(c - a, d - b); N = np.zeros_like(P); [np.add.at(N, F[:, i], n) for i in range(4)]; return un(N)
def noise(P, f, seed): r = np.random.default_rng(seed); k = r.normal(size=(14, 3)) * f; p = r.uniform(0, 6.3, 14); return np.sin(P @ k.T + p).mean(1) * 1.9
def skin(q):
    """rest pose with its detail; colour of every point (1 = plain skin)"""
    from scipy.interpolate import make_interp_spline; from scipy.spatial import cKDTree
    P, F, Wt, J = q['P'].astype('f8'), q['F'], q['W'], q['J']; N = normals(P, F); n = len(P); D = np.zeros(n); C = np.ones((n, 3)); pal = np.clip(-N[:, 2] * 1.6 + .1, 0, 1); dor = np.clip(N[:, 2] * 1.6 + .1, 0, 1); G = lambda x, s: np.exp(-(x / s) ** 2)
    def tint(a, c): C[:] = C * (1 - np.clip(a, 0, 1)[:, None] * (1 - np.array(c)))
    fold = lambda a, d, k=1.: (D.__isub__(a * d), tint(a * .72 * k, (.58, .36, .31)))
    for i, c in enumerate(CH):
        own = Wt[:, c[1:] if i else c].sum(1); B = J[c]; thumb = i == 0; seg = list(range(1, len(c) - 1)); up = np.array([0, 0, 1.]) if not thumb else un(np.array([-.78, -.10, .62]))       # the thumb looks aside
        T = B[-1]; d3 = un(B[-1] - B[-2]); tipw = np.clip((own - .5) * 4, 0, 1)
        for k in ([1, 2] if thumb else [2, 3]):                                                    # the joints of the finger
            p = B[k]; d = un(un(B[k + 1] - p) + un(p - B[k - 1])); al = (P - p) @ d; near = np.linalg.norm(P - p, axis=1) < .022; w = near * np.clip((own - .3) * 3, 0, 1); u_ = un(up - d * (up @ d)); hi = np.clip(N @ u_ * 1.5 + .1, 0, 1); lo = np.clip(-(N @ u_) * 1.5 + .1, 0, 1); la = (P - p) @ np.cross(d, u_); wob = .0004 * np.sin(la * 700 + k * 2 + i)
            D += w * (.0007 * G(al, .0075) - .0002 * G(al - .0125, .007)); s = 1. if k == (1 if thumb else 2) else .75
            fold(w * lo * G(al + wob, .00075) * s, .0011); fold(w * lo * G(al + .0028 - wob, .0006) * .7 * s, .0007, .7)
            for j, x in enumerate((-.0060, -.0041, -.0023, -.0006, .0012, .0031, .0052)): fold(w * hi * G(al - x + .0012 * (la / .006) ** 2 * np.sign(x) + wob * 1.3, .00050) * G(x, .0058) * s, .00055, .55)
            tint(w * hi * G(al, .008) * .30, (.95, .62, .56))
        if not thumb:
            p = B[1]; d = un(B[2] - p); al = (P - p) @ d; w = np.clip((Wt[:, c[1]] + Wt[:, c[2]] - .2) * 2, 0, 1); fold(w * pal * G(al - .0225 + .0006 * np.sin(P[:, 0] * 600), .0009) * np.clip(own * 2, 0, 1), .0010); K = np.linalg.norm(P - (p + [0, 0, .010]), axis=1); D += .0022 * G(K, .0085) * dor; tint(G(K, .009) * dor * .28, (.95, .64, .58))    # knuckle
            t = np.clip((P[:, 1] - .004) / (p[1] - .004), 0, 1); xl = .35 * (p[0] + .006) - .006 + (p[0] - (.35 * (p[0] + .006) - .006)) * t; D += .0010 * G(P[:, 0] - xl, .0028) * dor * np.clip(t * 3, 0, 1) * np.clip((1 - t) * 5, 0, 1); D -= .0007 * G(P[:, 0] - xl - .009, .004) * dor * G(t - .85, .3) * (own < .5)     # the cord that lifts it
        # finger end: pad, red tip, nail
        q_ = P - T; al = q_ @ d3; u_ = un(up - d3 * (up @ d3)); la = q_ @ np.cross(d3, u_); hi = N @ u_; end = al[tipw > .5].max(); r = np.percentile(np.abs(la[(tipw > .5) & (al > -.008) & (al < 0)]), 96); lo = np.clip(-hi * 1.5 + .1, 0, 1); D += tipw * lo * .0009 * G(al + .003, .008); tint(tipw * G(al - end, .013) * .42, (1.0, .62, .56))
        hw = r * .80; n1 = end - .0012; n0 = n1 - (.0145 if thumb else .0118 if i < 4 else .0095); v = (al - n0) / (n1 - n0); s_ = la / hw; e = np.maximum(np.abs(s_), np.where(v < .30, np.sqrt(np.clip(((.30 - v) / .30), 0, 9) ** 2 + s_ ** 2 * .9), np.abs(s_))); top = tipw * (hi > .05); a = top * np.clip((1.0 - e) * 14, 0, 1) * np.clip((1.02 - v) * 30, 0, 1); rim = top * G(e - 1.06, .09) * (v < 1.0)
        D += a * .00035 - rim * .00055; D += top * G(e - 1.30, .14) * .0004 * (v < .9); C[:] = C * (1 - a[:, None]) + a[:, None] * np.where((v > .90)[:, None], np.array([1.30, 1.42, 1.42]), np.where(((v < .22) & (np.abs(s_) < .75))[:, None], np.array([1.22, 1.22, 1.20]), np.array([1.16, .98, .95]))); tint(rim * .75, (.60, .36, .32))
    tr = cKDTree(P[:, :2])
    def line(pts, w, d, k=1., side=pal, vein=False):
        t = np.linspace(0, 1, len(pts)); u = np.linspace(0, 1, 200); L = make_interp_spline(t, np.array(pts), k=min(3, len(pts) - 1))(u); L += .0004 * np.c_[np.sin(u * 37), np.sin(u * 29 + 1)]; x, i = cKDTree(L).query(P[:, :2]); f = np.sin(np.pi * np.clip(u[i] * .94 + .03, 0, 1)) ** .4; a = G(x, w) * side * f * (Wt[:, 7:10].sum(1) + Wt[:, 12:15].sum(1) + Wt[:, 17:20].sum(1) + Wt[:, 22:].sum(1) < .3)
        if vein: D.__iadd__(a * d); tint(a * k, (.72, .84, .95))
        else: fold(a, d, k)
    # palm of the right hand: heart, head, life, fate; the wrist
    for a in ([(.040, .066), (.022, .067), (.000, .072), (-.017, .084)], [(-.041, .060), (-.018, .054), (.008, .045), (.033, .030)], [(-.041, .063), (-.022, .050), (-.008, .028), (-.007, .004)]): line(a, .0010, .0013); line(a, .0036, .0006, .30)
    line([(.004, .014), (.003, .040), (.000, .066)], .0009, .0006, .6); line([(.028, -.006), (.000, -.010), (-.026, -.006)], .0010, .0009); line([(.026, -.014), (.000, -.018), (-.024, -.013)], .0009, .0006, .7); r = np.random.default_rng(12)
    for i in range(26): a = r.uniform(-.036, .036), r.uniform(.006, .080); e = r.uniform(0, 3.14); l = r.uniform(.005, .013); line([a, (a[0] + l * math.cos(e), a[1] + l * math.sin(e))], .0006, .00035, r.uniform(.25, .5))
    for a in ([(-.010, -.09), (-.012, -.05), (-.004, -.015), (.004, .02), (.002, .05), (.010, .074)], [(.014, -.08), (.018, -.03), (.016, .01), (.022, .04), (.018, .068)], [(-.012, -.01), (-.018, .02), (-.016, .045), (-.020, .066)], [(.004, .02), (.014, .036), (.022, .04)]): line(a, .0020, .0007, .28, dor, True)
    for x0, k in ((-.010, .30), (.003, .36), (.012, .22)): line([(x0, -.15), (x0 + .004, -.10), (x0 - .002, -.06), (x0 + .003, -.016)], .0020, .0005, k, pal, True)
    for x0 in (-.004, .006): line([(x0, -.12), (x0, -.06), (x0 + .001, -.010)], .0026, .0012, 0., pal, True)          # cords of the wrist
    for (cx, cy), w, k in (((-.036, .026), .020, .34), ((.032, .024), .018, .34), ((.028, .084), .012, .28), ((-.012, .092), .014, .24), ((.0, .046), .016, -.16)): a = k * G(np.hypot(P[:, 0] - cx, P[:, 1] - cy), w) * pal; C *= 1 - a[:, None] * np.array([.04, .44, .40]); D += a * .0022
    b = noise(P, 180, 1) * .5 + noise(P, 420, 2) * .5; C *= 1 + (b * .05)[:, None] * np.array([.6, 1.3, 1.2]); D += noise(P, 2600, 3) * .00006 + noise(P, 900, 4) * .00010
    tint(dor * .16, (.90, .86, .78)); P = P + N * D[:, None]; return P, C
def turn(ax, a): x, y, z = un(np.asarray(ax, 'f8')); c, s = math.cos(a), math.sin(a); K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3) + s * K + (1 - c) * K @ K
# how far each finger is bent, degrees at its three joints; spread; the thumb: across, bend, bend
POSE = dict(open=([(6, 9, 5), (7, 10, 6), (9, 12, 7), (12, 14, 8)], (-3, 0, 2, 5), (4, 6, 8)), rest=([(14, 24, 14), (20, 28, 16), (25, 31, 18), (30, 32, 20)], (-2, 0, 0, -1), (12, 10, 16)),
            cup=([(24, 25, 14), (28, 28, 16), (32, 30, 17), (36, 30, 18)], (-1, 0, -2, -5), (22, 10, 18)), reach=([(18, 20, 10), (22, 24, 12), (30, 34, 16), (38, 40, 20)], (-6, -1, 3, 7), (16, 12, 14)),
            pinch=([(48, 42, 22), (50, 44, 24), (52, 50, 26), (54, 54, 28)], (-2, 0, 0, -2), (40, 14, 26)), rub=([(16, 18, 10), (17, 20, 11), (20, 22, 12), (24, 26, 14)], (1, 0, -2, -4), (10, 8, 12)), stiff=([(-4, 20, 14), (-2, 26, 16), (0, 30, 18), (-3, 26, 20)], (-9, -2, 5, 12), (-4, 14, 24)))
def mix(a, b, k): A, B = (POSE[x] if isinstance(x, str) else x for x in (a, b)); return tuple((np.array(x, float) * (1 - k) + np.array(y, float) * k) for x, y in zip(A, B))
def bend(P, q, pose, jit=0.):
    """linear blend over the joints"""
    J, Wt = q['J'].astype('f8'), q['W']; F_, S_, T_ = POSE[pose] if isinstance(pose, str) else pose; M = np.tile(np.eye(4), (25, 1, 1)); at = lambda R, p: np.block([[R, (p - R @ p)[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]])
    B = J[CH[0]]; d = un(B[2] - B[1]); goal = un(np.array([.030, .052, -.045]) - B[2]); ax = un(np.cross(d, goal)); G = np.eye(4)
    for k, a in zip((1, 2, 3), T_): G = G @ at(turn(ax, math.radians(a)), J[k]); M[k] = G
    M[4] = G
    for i in range(4):
        c = CH[i + 1]; B = J[c]; d = un(B[2] - B[1]); ax = un(np.cross(d, [0, 0, -1.])); G = at(turn([0, 0, -1.], math.radians(float(S_[i]))), B[1])
        for k, a in zip((1, 2, 3), F_[i]): G = G @ at(turn(ax, math.radians(float(a))), B[k]); M[c[k]] = G
        M[c[4]] = G
        M[c[0]] = at(turn([0, 1., 0], math.radians((0, 0, -3, -7)[i] * float(F_[i][0]) / 30)), J[c[0]])       # the palm hollows as the last two come in
    X = np.einsum('nj,jab->nab', Wt, M); return np.einsum('nab,nb->na', X[:, :3, :3], P) + X[:, :3, 3]
class Pair:
    """two hands in the camera's space, as extras.Hands had them: .o = [right, left], a sleeve on each"""
    def __init__(s):
        import bpy, extras; s.q = q = dict(bake()); s.rest, C = skin(q); s.o = []; s.now = [None, None]; nf, n = len(q['F']), len(s.rest)
        y = np.array([-.076, -.070, -.0702, -.073, -.079, -.0805, -.082, -.10, -.125, -.15, -.19, -.24, -.33, -.42]); r = np.array([.0335, .0335, .0355, .0366, .0368, .0358, .0368, .0385, .0405, .0425, .046, .050, .057, .064]); K = 56; a = np.arange(K) / K * 2 * math.pi; Q = np.stack([np.outer(r, np.cos(a)), np.repeat(y[:, None], K, 1), np.outer(r, np.sin(a)) * .90 - .004], -1); w = np.clip((-.09 - Q[..., 1]) * 18, 0, 1); u = Q[..., 1] * 95 + np.sin(a * 2 + 1) * 1.3 + Q[..., 1] ** 2 * 400; Q[..., 0::2] *= (1 + .055 * w * (1 - 2 * np.abs(np.sin(u))) * (.6 + .4 * np.cos(a + 2)))[..., None]
        k = np.arange(len(r) - 1)[:, None] * K; c = np.arange(K)[None]; c1 = (c + 1) % K; Fs = np.stack([k + c, k + K + c, k + K + c1, k + c1], -1).reshape(-1, 4) + n      # the sleeve goes with the hand, one body: a turned edge, a seam, creases
        s.rest = np.concatenate([s.rest, Q.reshape(-1, 3)]); C = np.concatenate([C, np.ones((Q.size // 3, 3))]); W_ = np.zeros((Q.size // 3, 25), 'f4'); W_[:, 0] = 1; q['W'] = np.concatenate([q['W'], W_]); q['F'] = np.concatenate([q['F'], Fs]); mi = np.r_[np.zeros(nf, 'i4'), np.ones(len(Fs), 'i4')]
        for sd in (1, -1):
            P = s.rest * [sd, 1, 1]; Fc = q['F'] if sd == 1 else q['F'][:, ::-1]; me = bpy.data.meshes.new(f'hand{sd}'); me.vertices.add(len(P)); me.vertices.foreach_set('co', P.astype('f4').ravel()); me.loops.add(Fc.size); me.loops.foreach_set('vertex_index', Fc.astype('i4').ravel()); me.polygons.add(len(Fc)); me.polygons.foreach_set('loop_start', np.arange(0, Fc.size, 4, 'i4')); me.polygons.foreach_set('use_smooth', np.ones(len(Fc), bool)); me.update(calc_edges=True)
            at = me.color_attributes.new('skin', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.c_[np.clip(C, 0, 1.5) * .5, np.ones(len(C))].astype('f4').ravel()); m = extras.mat('own_skin', rough=.5); me.materials.append(m); me.materials.append(extras.mat('own_sleeve')); me.polygons.foreach_set('material_index', mi); nt = m.node_tree
            if not nt.nodes.get('skin'): v = nt.nodes.new('ShaderNodeVertexColor'); v.name = 'skin'; v.layer_name = 'skin'; nt.links.new(v.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])
            o = bpy.data.objects.new(f'hand{sd}', me); bpy.context.scene.collection.objects.link(o); o.pass_index = 950 + sd; o.parent = bpy.context.scene.camera; s.o.append(o)
    def palm(s, x=.002, y=.046):
        """how low the hollow of the right hand is: where a coin would lie"""
        X = s.now[0]; k = (np.hypot(X[:, 0] - x, X[:, 1] - y) < .010) & (s.rest[:, 2] < -.004); return float(np.percentile(X[k, 2], 6)) - .0030
    def pose(s, i, pose):
        X = bend(s.rest, s.q, pose) * [1 if i == 0 else -1, 1, 1]; s.now[i] = X; me = s.o[i].data; me.vertices.foreach_set('co', X.astype('f4').ravel()); me.update()
if __name__ == '__main__':                                                                         # hand.py <out.png>: palm and back, open and bent
    import bpy; from mathutils import Matrix, Vector; bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; q = bake(); P, C = skin(q); print(len(P)); w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.32, .30, .42, 1); m = bpy.data.materials.new('m'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .45; v = nt.nodes.new('ShaderNodeVertexColor'); v.layer_name = 'skin'; nt.links.new(v.outputs[0], b.inputs['Base Color'])
    ZZ = float(os.environ.get('Z', 0))
    for i, (ps, bk) in enumerate(((x, y) for y in (0, 1) for x in ('open', 'rest', 'cup', 'reach', 'pinch', 'stiff'))):
        X = bend(P, q, ps); X = X * [-1, 1, -1] if not bk else X; me = bpy.data.meshes.new('h'); me.from_pydata(X + np.array([(i % 6) * .15, -(i // 6) * .27, 0]), [], q['F'].tolist()); me.polygons.foreach_set('use_smooth', np.ones(len(q['F']), bool)); a = me.color_attributes.new('skin', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[C * np.array([.42, .23, .165]) , np.ones(len(C))].astype('f4').ravel()); me.materials.append(m); o = bpy.data.objects.new('h', me); s.collection.objects.link(o)
    c = bpy.data.objects.new('c', bpy.data.cameras.new('c')); c.data.type = 'ORTHO'; c.data.ortho_scale = .92; c.location = (.375, -.075, 1); s.collection.objects.link(c); s.camera = c; l = bpy.data.lights.new('l', 'SUN'); l.energy = 3; l.angle = .15; lo = bpy.data.objects.new('l', l); lo.rotation_euler = (math.radians(-38), math.radians(-42), 0); s.collection.objects.link(lo); s.render.engine = 'CYCLES'; s.cycles.samples = 10; s.cycles.use_denoising = False; s.render.threads_mode = 'FIXED'; s.render.threads = 3; s.render.resolution_x, s.render.resolution_y = 1920, 1130; s.render.filepath = sys.argv[1]; bpy.ops.render.render(write_still=True)
