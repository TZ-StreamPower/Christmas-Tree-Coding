"""Film: everything that is not in the city model. Faceted people and moving vehicles, the light of each act, the station passage, the walker's own feet, and the rotten street: ribs, spine, heart and sinews."""
import json, math, os, numpy as np, bpy, bmesh; from mathutils import Matrix; from mathutils.bvhtree import BVHTree; import blend, shots, weave, vehicles as V
rng = np.random.default_rng(7)
def mat(name, color=(.5, .5, .5), emit=0, rough=.8):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    if emit: b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = emit
    return m
def mesh(name, P, F, mats, mi=None, at=None, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(P, float).tolist(), [], [list(map(int, f)) for f in F]); [me.materials.append(m) for m in mats]
    if mi is not None: me.polygons.foreach_set('material_index', np.asarray(mi, 'i4'))
    if smooth: me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    me.update(); return blend.link(me, name, at)
def tube(pts, rad, n=8, seed=0, lump=0):
    pts = np.asarray(pts, float); rad = np.broadcast_to(rad, len(pts)); T = np.gradient(pts, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9; up = np.array([0, 0, 1.]) if abs(T[:, 2]).mean() < .8 else np.array([1., 0, 0]); A = np.cross(T, up); A /= np.linalg.norm(A, axis=1, keepdims=True) + 1e-9; B = np.cross(T, A); a = np.arange(n) / n * 2 * math.pi; k = 1 + lump * np.random.default_rng(seed).uniform(-1, 1, (len(pts), n))
    P = (pts[:, None] + (A[:, None] * np.cos(a)[None, :, None] + B[:, None] * np.sin(a)[None, :, None]) * (rad[:, None] * k)[..., None]).reshape(-1, 3); F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(len(pts) - 1) for j in range(n)]; return P, F + [tuple(range(n)), tuple(range((len(pts) - 1) * n, len(pts) * n))]
def ball(c, r, sub=2, lump=0, seed=1):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1); P = np.array([v.co[:] for v in bm.verts]); F = [[v.index for v in f.verts] for f in bm.faces]; bm.free(); q = np.random.default_rng(seed); k = 1 + lump * sum(np.sin(P @ q.normal(0, 3, 3) + q.random() * 6) for _ in range(4)) / 2; return P * k[:, None] * np.asarray(r) + np.asarray(c), F
def join(parts):
    P, F, M, o = [], [], [], 0
    for (p, f), m in parts: P.append(np.asarray(p, float)); F += [[i + o for i in q] for q in f]; M += [m] * len(f); o += len(p)
    return np.concatenate(P), F, M
CAST = {                                                                                          # who plays whom: walkers by number, in each set of movements
    'calm': {90: 'gentleman', 22: 'banker', 70: 'lady', 12: 'redhead', 13: 'bobby', 55: 'widow', 47: 'courier', 45: 'mogul', 20: 'punk', 91: 'raver'},
    'gilt': {106: 'banker', 161: 'bobby', 195: 'redhead', 72: 'lady', 201: 'raver', 87: 'mogul', 74: 'courier', 165: 'gilded', 63: 'gentleman', 64: 'widow', 138: 'punk', 166: 'mogul', 205: 'courier'},
    'crack': {57: 'lady', 14: 'mogul', 13: 'redhead', 62: 'gilded', 99: 'gentleman', 94: 'punk', 76: 'raver', 102: 'bobby', 9: 'courier', 97: 'widow'},
    'rot': {124: 'banker', 126: 'raver', 128: 'punk', 129: 'widow', 132: 'redhead', 133: 'gilded', 135: 'bobby', 140: 'gentleman', 144: 'lady', 38: 'courier', 48: 'redhead'},
    'gilt2': {127: 'gentleman', 168: 'lady', 65: 'mogul', 132: 'bobby', 153: 'raver', 155: 'banker', 161: 'punk', 162: 'widow', 134: 'redhead', 144: 'courier'}}
UNDER = {'gilt2': {65: 'gilded', 168: 'gilded'}, 'crack': {57: 'gilded'}, 'gilt': {138: 'gilded', 63: 'gilded'}}      # who is standing there in the other city
EXTRAS = ('banker', 'redhead', 'widow', 'raver', 'banker', 'mogul', 'punk', 'redhead', 'courier', 'widow', 'raver', 'banker', 'mogul'); TINTS = [np.array(t) for t in ((1, 1, 1), (.55, .75, 1.5), (1.5, .8, .6), (.75, 1.3, .8), (1.25, 1.1, .7), (.8, .7, 1.3), (.6, .6, .65), (1.5, 1.45, 1.4))]
PARENT = [None, 0, 1, 1, 3, 1, 5, 0, 7, 8, 9, 0, 11, 12, 13, 0]
class Crowd:
    """The cast (people.py, cast.py) walking the paths of the browser version: its sixteen turning bones on our own skeletons. Near ones in full, the street in half, the far ones in outline."""
    def __init__(s, movers, people, act, rot=False):
        s.dir, s.act, s.rot, s.live, s.who = people, act, rot, {}, {}; s.old = [np.array(q['j']) for q in json.load(open(f'{movers}/movers.json'))['people']]; look = dict(chr_skin=(.50, 0), chr_hair=(.45, 0), chr_cloth=(.85, 0), chr_gloss=(.30, 0), chr_eye=(.08, 0), chr_metal=(.30, 1)); s.mats = []
        for n, (r, mt) in look.items(): m = mat(n, rough=r); nt = m.node_tree; b = nt.nodes['Principled BSDF']; b.inputs['Metallic'].default_value = mt; v = nt.nodes.new('ShaderNodeVertexColor'); v.layer_name = 'c'; s.cloth(nt, b, v, n); s.mats.append(m)
    def cloth(s, nt, b, v, n):
        """close to, wool is not plastic: a twill, a nap that catches the light, wear at the folds; skin has pores and blood"""
        out = weave.weave(nt, b, v.outputs[0], n == 'chr_gloss') if n in ('chr_cloth', 'chr_gloss') else v.outputs[0]
        if n in ('chr_cloth', 'chr_skin', 'chr_hair'):
            N, K = nt.nodes.new, nt.links.new; at = N('ShaderNodeAttribute'); at.attribute_name = 'rest'; w = n == 'chr_cloth'; f1 = N('ShaderNodeTexNoise'); f1.inputs['Scale'].default_value = 340 if w else 260; f1.inputs['Detail'].default_value = 2; f2 = N('ShaderNodeTexNoise'); f2.inputs['Scale'].default_value = 11 if w else 30; f2.inputs['Detail'].default_value = 5; tw = N('ShaderNodeTexWave'); tw.bands_direction = 'DIAGONAL'; tw.inputs['Scale'].default_value = 120; tw.inputs['Distortion'].default_value = .6
            for t in (f1, f2, tw): K(at.outputs['Vector'], t.inputs['Vector'])
            def m(op, a, c): q = N('ShaderNodeMath'); q.operation = op; [K(x, q.inputs[i]) if hasattr(x, 'links') else setattr(q.inputs[i], 'default_value', x) for i, x in enumerate((a, c))]; return q.outputs[0]
            amt = (.62, .75, .34) if w else (.25, .30, 0) if n == 'chr_skin' else (.5, .6, 0); k = m('ADD', m('ADD', m('MULTIPLY', f1.outputs[0], amt[0]), m('MULTIPLY', f2.outputs[0], amt[1])), m('MULTIPLY', tw.outputs[1], amt[2])); k = m('ADD', k, 1 - (amt[0] + amt[1] + amt[2]) / 2); vm = N('ShaderNodeVectorMath'); vm.operation = 'SCALE'; K(out, vm.inputs[0]); K(k, vm.inputs['Scale']); out = vm.outputs[0]; bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = .16 if w else .08; bp.inputs['Distance'].default_value = .004 if w else .001; K(k, bp.inputs['Height']); K(bp.outputs[0], b.inputs['Normal'])
            if w: b.inputs['Sheen Weight'].default_value = .5; b.inputs['Sheen Roughness'].default_value = .4
        nt.links.new(out, b.inputs['Base Color'])
    def char(s, n, under=False):
        if under and n in UNDER.get(s.act, {}): return UNDER[s.act][n]
        return CAST.get(s.act, {}).get(n) or EXTRAS[(n * 7919 + 13) % 997 % len(EXTRAS)]
    def load(s, name, rot):
        k = name + ('_rot' if rot else '')
        if k not in s.who: q = np.load(f'{s.dir}/{k}.npz'); s.who[k] = {a: q[a] for a in q.files}
        return s.who[k]
    def build(s, tag, q, g, tint):
        P, L, n, M, C = [q[f'{a}{g}'] for a in 'PLnMC']; n = n.astype('i4'); me = bpy.data.meshes.new(tag); me.vertices.add(len(P)); me.loops.add(len(L)); me.polygons.add(len(n)); me.vertices.foreach_set('co', P.ravel()); me.loops.foreach_set('vertex_index', L); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(n)[:-1]].astype('i4')); [me.materials.append(m) for m in s.mats]; me.polygons.foreach_set('material_index', M.astype('i4')); me.polygons.foreach_set('use_smooth', np.ones(len(n), bool)); C = C.copy()
        if tint is not None: c = np.zeros(len(P), bool); c[L[np.isin(np.repeat(M, n), (2, 3))]] = True; C[c] = np.clip(C[c] * tint, 0, 1)
        me.update(calc_edges=True); me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.c_[C, np.ones(len(C))].astype('f4').ravel()); me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', P.astype('f4').ravel()); f'U{g}' in q and me.attributes.new('pat', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', q[f'U{g}'].astype('f4').ravel()); return blend.link(me, tag)
    def put(s, frame, eye=None, stare=None, under=False, fr_=0):
        on = set(); rot = s.rot or under; f_ = shots.basis(*eye[3:6])[2]
        for n, k, m in frame['people']:
            T = np.array(m).reshape(16, 3, 4); name = s.char(n, under); q = s.load(name, rot); J, O = q['j'], s.old[k]; R = T[:, :, :3]; at = lambda b: R[b] @ O[b] + T[b, :, 3]; p = [None] * 16; p[0] = at(0)
            for b in range(1, 16): p[b] = p[PARENT[b]] + R[PARENT[b]] @ (J[b] - J[PARENT[b]])
           
            if name == 'gilded':                                                                     # she is danced: held, held, snatched
                k_ = fr_ / 5.2 + n; b0 = math.floor(k_); w = min(1, (k_ - b0) * 2.6); w = w * w * (3 - 2 * w); rn = lambda j, c: float(np.random.default_rng([n, int(j), c]).uniform(-1, 1)); at_ = lambda c: rn(b0 - 1, c) * (1 - w) + rn(b0, c) * w; R = R.copy(); X0 = R[1].copy(); ax = lambda v, a: np.array(Matrix.Rotation(a, 3, X0 @ np.array(v)))
                tw = ax((0, 0, 1), at_(0) * .55) @ ax((1, 0, 0), at_(1) * .22) @ ax((0, 1, 0), at_(2) * .20 - .06); R[1] = tw @ R[1]; R[2] = tw @ ax((1, 0, 0), at_(3) * .45) @ ax((0, 1, 0), at_(4) * .25) @ R[2]
                for sh, sg, c_ in ((3, 1, 5), (5, -1, 8)): u_ = tw @ ax((1, 0, 0), sg * (1.55 + 1.0 * at_(c_))) @ ax((0, 1, 0), -.5 * at_(c_ + 1) - .25); R[sh] = u_ @ R[sh]; R[sh + 1] = u_ @ ax((1, 0, 0), sg * (.95 + .8 * at_(c_ + 2))) @ ax((0, 1, 0), -.6) @ R[sh + 1]
                p = [p[0]] + [None] * 15
                for b in range(1, 16): p[b] = p[PARENT[b]] + R[PARENT[b]] @ (J[b] - J[PARENT[b]])
            p = np.array(p); lift = min(at(9)[2], at(13)[2]) - min(p[9][2], p[13][2]) + (J[9][2] - O[9][2]); p[:, 2] += lift; c = p[2]; d = c - np.array(eye[:3]); far = float(np.linalg.norm(d)); front = d @ f_ > -1; g = 0 if far < 6.5 and front else 1 if far < 20 and front else 2; tag = (n, name, g, rot); on.add(tag); a = 0
            if isinstance(stare, dict): a = stare.get(n, 0)
            elif stare: f = R[2] @ [1, 0, 0]; a = (math.atan2(-d[1], -d[0]) - math.atan2(f[1], f[0]) + math.pi) % (2 * math.pi) - math.pi; a = max(-1, min(1, a / math.radians(stare[1]))) * math.radians(stare[1]) * stare[0] * max(0, min(1, (38 - far) / 10))
            if tag not in s.live:
                hero = n in CAST.get(s.act, {}); o = s.live[tag] = s.build(f'cast{n}-{g}-{int(rot)}', q, g, None if hero else TINTS[(n * 31 + 7) % len(TINTS)]); o.pass_index = 2000 + n; o['w'] = 0
            P, W = q[f'P{g}'], q[f'W{g}'].astype('f4'); X = np.zeros((len(P), 3), 'f4')
            for b in np.where(W.max(0) > .004)[0]: i = np.where(W[:, b] > .004)[0]; X[i] += W[i, b, None] * ((P[i] - J[b]) @ R[b].T + p[b]).astype('f4')
            X /= np.where(W > .004, W, 0).sum(1, keepdims=True)
            if a: t = a * W[:, 2]; x, y = X[:, 0] - c[0], X[:, 1] - c[1]; X[:, 0] = c[0] + x * np.cos(t) - y * np.sin(t); X[:, 1] = c[1] + x * np.sin(t) + y * np.cos(t)
            me = s.live[tag].data; me.vertices.foreach_set('co', X.ravel()); me.update(); s.live[tag].hide_render = False
        for n, o in s.live.items():
            if n not in on: o.hide_render = True
class Cars:
    def __init__(s, veh): s.me, s.live = dict(veh), {}
    def put(s, frame):
        on = set()
        for n, kind, m, v, blind in frame['cars']:
            num = n; n = (n, kind); on.add(n)
            if n not in s.live:
                if not s.me.get(kind): s.me[kind] = blend.to_mesh({'bus': V.bus, 'cab': V.cab, 'van': V.van}[kind]() if kind[:3] != 'car' else V.car(int(kind[3:])), kind)
                o = s.live[n] = blend.link(s.me[kind], f'car{num}'); o.pass_index = 1000 + num
                if blind:
                    front = lambda y: [[0, 0, 1, 5.625], [1, 0, 0, y], [0, 1, 0, 2.64], [0, 0, 0, 1]]
                    for t, z, M in ((blind[0], .36, front(-.66)), (blind[1], .19, front(.28)), (blind[0], .34, [[0, 0, -1, -5.618], [-1, 0, 0, 0], [0, 1, 0, 2.65], [0, 0, 0, 1]])): b = V.text(t, z, 'blindtext', M); b.parent = o; b.matrix_parent_inverse = Matrix(); b.matrix_basis = Matrix(M)
            o = s.live[n]; o.matrix_world = Matrix([m[:4], m[4:8], m[8:12], [0, 0, 0, 1]]); o.hide_render = False; [c.__setattr__('hide_render', False) for c in o.children]
        for n, o in s.live.items():
            if n not in on: o.hide_render = True; [c.__setattr__('hide_render', True) for c in o.children]
def sun(toward, elev, color, power, size=1.5):
    l = bpy.data.lights.new('key', 'SUN'); l.color, l.energy, l.angle = color, power, math.radians(size); o = bpy.data.objects.new('key', l); bpy.context.scene.collection.objects.link(o); a, e = math.radians(toward), math.radians(elev); d = -np.array([math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)]); from mathutils import Vector; o.rotation_euler = Vector(d).to_track_quat('-Z', 'Y').to_euler(); return o
def point(at, color, power, r=.5): l = bpy.data.lights.new('p', 'POINT'); l.color, l.energy, l.shadow_soft_size = color, power, r; o = bpy.data.objects.new('p', l); o.location = at; bpy.context.scene.collection.objects.link(o); return o
def beat(t, rate=66):                                                                                  # two thumps, lub and dub
    p = (t * rate / 60) % 1; return math.exp(-((p - .08) / .05) ** 2) + .6 * math.exp(-((p - .30) / .06) ** 2)
def passage(s):
    """The way up from the trains: the end wall of the stair is opened on to a low tiled passage."""
    P0, N, R = shots.P0, shots.N0, shots.R0; o = min((o for o in s.objects if o.type == 'MESH' and o.data.name.startswith('subway')), key=lambda o: (o.matrix_world.translation.xy - Matrix.Translation((*P0, 0)).translation.xy).length); me = o.data = o.data.copy(); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(abs(v.co.y + 6.9) < .02 for v in f.verts) and min(v.co.z for v in f.verts) < -3], context='FACES'); bm.to_mesh(me); bm.free()
    W = lambda r, d, z: (*(P0 + N * d + R * r), z); a, b = getattr(shots, 'PASS', -16.0), -6.9; h, z0, z1 = 1.2, -3.12, -.62; q = lambda *c: [W(*x) for x in c]; Q = [q((-h, a, z0), (-h, b, z0), (-h, b, z1), (-h, a, z1)), q((h, a, z0), (h, b, z0), (h, b, z1), (h, a, z1)), q((-h, a, z1), (h, a, z1), (h, b, z1), (-h, b, z1)), q((-h, a, z0), (h, a, z0), (h, b, z0), (-h, b, z0)), q((-h, a, z0), (h, a, z0), (h, a, z1), (-h, a, z1)), q((-h, b, z1), (h, b, z1), (h, b, .0), (-h, b, .0))]
    mesh('passage', [p for f in Q for p in f], [range(i * 4, i * 4 + 4) for i in range(6)], [mat('tile', (.6, .6, .56), rough=.25), mat('passage_floor', (.12, .12, .13), rough=.3), mat('passage_top', (.2, .2, .2))], [0, 0, 2, 1, 0, 2])
    for i in range(int((-8.0 - a) // 2.8) + 1): d = -8.6 - 2.8 * i; f = q((-.5, d, z1 - .02), (.5, d, z1 - .02), (.5, d + .16, z1 - .02), (-.5, d + .16, z1 - .02)); mesh('strip', f, [range(4)], [mat(f'strip.{i:03d}', (1, .9, .7), 9)])
class Feet:
    def __init__(s, cam):
        s.cam, s.o = cam, []; leg = lambda: join([(tube([(-.30, 0, .86), (-.10, 0, .50), (-.03, 0, .10)], [.088, .076, .068], 8), 0), (([(-.10, y * .036, z) for y in (-1, 1) for z in (0, .10)] + [(.09, y * .052, z) for y in (-1, 1) for z in (0, .085)] + [(.205, y * .036, z) for y in (-1, 1) for z in (0, .045)], [(0, 1, 3, 2), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3), (4, 8, 9, 5), (6, 7, 11, 10), (5, 9, 11, 7), (8, 10, 11, 9), (0, 2, 6, 4), (4, 6, 10, 8)]), 1)])
        for i in range(2): P, F, M = leg(); o = mesh(f'own{i}', P, F, [mat('own_leg'), mat('own_shoe')], M); o.pass_index = 900 + i; s.o.append(o)
    def put(s, f):
        x, y, z, yaw, pit, _, _, d = s.cam[f]; show = z > .1; sink = min(0, z - 1.55)               # when he goes down, his legs go down with him
        for i, o in enumerate(s.o):
            v = (d - s.cam[max(f - 4, 0)][7]) * 6; w = min(1, v / 1.0); ph = (d / 1.56 + i / 2) % 1; e = ((.3 - ph) * 1.56 if ph < .6 else (-.3 + (ph - .6) / .4 * .6) * 1.56) * .55 * w; up = math.sin(max(0, ph - .6) / .4 * math.pi) * .10 * w + sink; sd = (.105 if i else -.105); ca, sa = math.cos(yaw), math.sin(yaw); fx = .27 + e + (.05 if i else 0) * (1 - w); o.matrix_world = Matrix([[ca, -sa, 0, x + ca * fx - sa * sd], [sa, ca, 0, y + sa * fx + ca * sd], [0, 0, 1, up], [0, 0, 0, 1]]) @ Matrix.Rotation(math.radians(7 * (1 if i else -1)), 4, 'Z'); o.hide_render = not show
class Hands:
    """The walker's own hands: one skin over a simple skeleton, in the camera's space. They come up to the forehead, then over the eyes."""
    def __init__(s, act='hand'):
        s.o = []; s.act = act; J_ = []
        for sd in (1, -1):                                                                          # right, left. +y fingers, -z palm, +x thumb (left hand; the right is its mirror)
            parts = []; add = lambda pts, r: (parts.append((tube(pts, r, 12), 0)), parts.append((ball(pts[-1], (r[-1],) * 3, 2), 0)), parts.append((ball(pts[0], (r[0],) * 3, 2), 0)))
            for x, y, l, r, sp in ((-.033, .092, .062, .0074, -.16), (-.011, .100, .077, .0084, -.04), (.011, .101, .083, .0087, .04), (.032, .094, .073, .0085, .13)):
                p = np.array([x, y, 0.]); a = .16; P = [p]
                for k, (f, da) in enumerate(((.46, .30), (.31, .34), (.23, .22))): p = p + l * f * np.array([math.sin(sp) * math.cos(a), math.cos(a) * math.cos(sp), -math.sin(a)]); P.append(p); a += da
                if sd == 1: J_ += [(P[i] + (P[i + 1] - P[i]) * o_, (P[i + 1] - P[i]) / np.linalg.norm(P[i + 1] - P[i]), r) for i, o_ in ((0, .28), (1, -.03), (1, .05), (2, -.02))] + [(P[3], None, r)]
                Q = np.concatenate([[P[i] + (P[i + 1] - P[i]) * u for u in (0, .5)] for i in range(3)] + [[P[3]]]); add(Q, r * np.array([1.12, .98, 1.08, .92, .98, .88, .80]))
            add(np.array([[.022, .018, -.004], [.041, .042, -.013], [.057, .068, -.022], [.066, .094, -.028]]), np.array([.0165, .0135, .0112, .0092])); w = np.linspace(0, 1, 9)
            for x0, x1, r0, r1 in ((-.020, -.033, .0165, .0125), (-.007, -.011, .0185, .0140), (.008, .011, .0190, .0140), (.020, .031, .0165, .0130)): add(np.c_[x0 + (x1 - x0) * w, -.004 + .100 * w, -.002 + .004 * np.sin(w * 3)], r0 + (r1 - r0) * w)
            for x in (-.012, .010): add(np.c_[x + 0 * w, -.15 + .16 * w, 0 * w], .0205 - .001 * w)
            P, F, _ = join(parts); P = P * [-sd, 1, 1]; o = mesh(f'hand{sd}', P, F, [mat('own_skin', rough=.5)], smooth=True); m = o.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = .0015; m.use_smooth_shade = True; m = o.modifiers.new('s', 'SMOOTH'); m.iterations = 24; m.factor = .5
            bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me      # bake the skin once
            s.palm(me, sd, J_)
            P, F = tube(np.c_[np.zeros(8), np.linspace(-.075, -.42, 8), np.zeros(8)], np.linspace(.041, .062, 8), 14, 3, .05); c = mesh(f'sleeve{sd}', P, F, [mat('own_sleeve')], smooth=True); c.parent = o; o.pass_index = 950 + sd; c.pass_index = 953 + sd; s.o.append(o); o.parent = bpy.context.scene.camera
    def palm(s, me, sd, J):
        """What makes it a hand and not a glove: the three lines of the palm, the folds of the fingers, red tips and heel, veins at the wrist. Written into the colour of the skin."""
        from scipy.interpolate import make_interp_spline; from scipy.spatial import cKDTree
        Q = np.zeros(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', Q); Q = Q.reshape(-1, 3) * [-sd, 1, 1]; x, y, z = Q.T; low = np.clip((.004 - z) / .006, 0, 1); C = np.ones((len(Q), 3)); r = np.random.default_rng(12)
        def line(pts, w, k, col=(.62, .40, .36), fade=True):
            t = np.linspace(0, 1, len(pts)); u = np.linspace(0, 1, 160); L = make_interp_spline(t, np.array(pts), k=min(3, len(pts) - 1))(u); L += .0005 * np.c_[np.sin(u * 31), np.sin(u * 23 + 1)]; d, i = cKDTree(L).query(Q[:, :2]); f = np.sin(np.pi * np.clip(u[i] * .94 + .03, 0, 1)) ** .35 if fade else 1; a = k * np.exp(-(d / w) ** 2) * low * f; C[:] = C * (1 - a[:, None] * (1 - np.array(col)))
        for d_, w, k in ((0, .0013, .95), (0, .0042, .30)):                                          # each line is a thin dark fold in a wider soft one
            line([(-.050, .064), (-.030, .068), (-.010, .076), (.004, .092)], w, k); line([(.040, .062), (.018, .055), (-.010, .047), (-.036, .030)], w, k); line([(.040, .064), (.022, .050), (.008, .026), (.006, .000)], w, k)
        line([(-.004, .014), (-.003, .040), (.000, .070)], .0011, .38); line([(-.030, -.012), (.000, -.016), (.028, -.010)], .0012, .8); line([(-.028, -.019), (.002, -.023), (.026, -.018)], .0011, .5)
        for i in range(16): a = r.uniform(-.034, .030), r.uniform(.012, .080); e = r.uniform(0, 3.14); n = r.uniform(.005, .012); line([a, (a[0] + n * math.cos(e), a[1] + n * math.sin(e))], .0008, r.uniform(.18, .40))
        for x0, k in ((-.010, .34), (.004, .42), (.013, .26)): line([(x0, -.15), (x0 + .004, -.10), (x0 - .002, -.06), (x0 + .003, -.02)], .0024, k, (.74, .84, .98))
        for p, d, rr in J:
            q = Q - p
            if d is None: a = .50 * np.exp(-((np.linalg.norm(q, axis=1)) / .011) ** 2); C *= 1 - a[:, None] * np.array([.02, .30, .28]); continue
            al = q @ d; rad = np.linalg.norm(q - al[:, None] * d, axis=1); a = np.exp(-((al + .0003 * np.sin(x * 420 + rr * 9e3)) / .0009) ** 2) * (rad < rr * 1.5) * (.12 + .50 * low); C *= 1 - a[:, None] * np.array([.36, .56, .60])
        for (cx, cy), w, k in (((.030, .022), .022, .30), ((-.032, .022), .020, .30), ((-.028, .086), .014, .26), ((.010, .092), .016, .22), ((.0, .045), .016, -.14)): a = k * np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / w ** 2) * low; C *= 1 - a[:, None] * np.array([.04, .44, .40])
        at = me.color_attributes.new('skin', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.c_[np.clip(C, 0, 1.2) * .5, np.ones(len(C))].astype('f4').ravel()); m = me.materials[0]; nt = m.node_tree
        if not nt.nodes.get('skin'): n = nt.nodes.new('ShaderNodeVertexColor'); n.name = 'skin'; n.layer_name = 'skin'; nt.links.new(n.outputs[0], nt.nodes['Principled BSDF'].inputs['Base Color'])
    def put(s, t):
        T = [0, .45, .95, 1.25, 1.7, 2.15, 2.5, 2.75, 3.0, 3.25, 3.65, 4.0]                       # wrist x, y, depth, turn of the fingers inwards, tilt
        K = [[(.34, -.60, .34, 15, 0), (.27, -.30, .27, 35, 0), (.155, .015, .175, 66, 8), (.135, .060, .150, 74, 10), (.120, .066, .145, 77, 10), (.130, .050, .145, 70, 8), (.066, -.085, .095, 22, 4), (.058, -.100, .080, 18, 2), (.066, -.088, .084, 25, 5), (.062, -.104, .084, 19, 2), (.20, -.22, .20, 18, 0), (.36, -.65, .34, 10, 0)],
             [(.36, -.70, .34, 10, 0)] * 5 + [(.25, -.34, .25, 18, 0), (.066, -.090, .097, 20, 3), (.060, -.082, .084, 25, 5), (.066, -.102, .080, 18, 2), (.061, -.088, .086, 23, 4), (.23, -.26, .22, 14, 0), (.38, -.70, .34, 8, 0)]]
        if s.act == 'wake':                                                                         # held out in front, shaking less and less, then let fall
            T = [0, .9, 1.9, 2.5, 3.1, 9]; K = [[(.082, -.105, .235, 6, -6), (.080, -.095, .225, 9, -2), (.086, -.110, .240, 5, -8), (.12, -.17, .26, 2, -14), (.26, -.52, .33, 0, -20), (.3, -.8, .34, 0, -20)], [(.080, -.112, .240, 9, -3), (.084, -.100, .230, 5, -8), (.082, -.112, .238, 8, -4), (.11, -.18, .26, 4, -12), (.25, -.55, .33, 0, -20), (.3, -.8, .34, 0, -20)]]
        off = 4.0 if s.act == 'hand' else 3.3; am = max(0, 1 - t / 2.6) if s.act == 'wake' else 0
        for o, k, sd in zip(s.o, K, (1, -1)): x, y, z, a, b = [np.interp(t, T, [q[i] for q in k]) + am * n * math.sin(t * w + i * 2 + sd) for i, (n, w) in enumerate(((.0022, 47), (.0026, 53), (.001, 31), (1.0, 43), (1.6, 37)))]; o.matrix_parent_inverse = Matrix(); o.matrix_basis = Matrix.Translation((sd * x, y, -z)) @ Matrix.Rotation(math.radians(sd * a), 4, 'Z') @ Matrix.Rotation(math.radians(b - 12), 4, 'X') @ Matrix.Rotation(math.pi, 4, 'Y'); o.hide_render = t > off; [setattr(c, 'hide_render', t > off) for c in o.children]
def carcass(s, cars):
    """The rotten street. The city is an animal: ribs spring from the façades, a spine runs over the road, a heart hangs in it."""
    bone, flesh, sinew, heart, vein = mat('bone', (.62, .6, .5)), mat('flesh', (.35, .1, .1), rough=.3), mat('sinew', (.4, .12, .14), rough=.3), mat('heart', (.5, .03, .05), .35, .2), mat('vein', (.2, .05, .16), rough=.3); C = lambda q, off=0: np.array(shots.on3(q, off)); n = 0
    for q in np.arange(19, 150, 6.5):
        u = C(q + 1) - C(q); u /= np.hypot(*u); hw, z0, zt = 14.6, 3.2, 17.5 + 1.6 * math.sin(q * .7)
        for sd in (-1, 1):
            t = np.linspace(0, 1, 16); a = t * math.pi / 2; o = hw * np.cos(a) ** .8 * sd; z = z0 + (zt - z0) * np.sin(a); adv = -3.2 * (1 - t) ** 2 + .5 * np.sin(q); p0 = np.array([C(q, k) for k in o]); P = np.c_[p0 + u * adv[:, None], z]; rad = .30 + .42 * np.sin(np.pi * np.clip(t * .85 + .1, 0, 1)); P_, F_ = tube(P, rad, 9, n, .13); n += 1
            if n % 9 == 5: k = 9 * 9; P_, F_ = tube(P[:9], rad[:9] * np.r_[np.ones(7), .8, .35], 9, n, .2)                                                    # a broken one
            mesh(f'rib{n}', P_, F_, [bone]).pass_index = 3000 + n
        c = C(q); parts = [(ball((*c, zt + .2), (1.15, 1.15, .95), 2, .12, n), 0), (tube([(*c, zt + .6), (*(c + u * -.8), zt + 2.6)], [.5, .12], 7, n, .1), 0)]; [parts.append((tube([(*c, zt), (*(c + u * e * 1.6), zt + .1), (*(c + u * e * 3.0), zt + .15)], [.7, .52, .7], 8, n, .1), 0)) for e in (1,)]; nn = np.array([-u[1], u[0]]); [parts.append((tube([(*c, zt + .1), (*(c + nn * e * 2.4 - u * .5), zt + .7)], [.5, .16], 7, n), 0)) for e in (-1, 1)]; P, F, _ = join(parts); mesh(f'vert{n}', P, F, [bone]).pass_index = 3200 + n
    H = np.array([*C(46.5), 11.8]); u = C(47) - C(46); u /= np.hypot(*u); nn = np.array([-u[1], u[0], 0.]); u = np.array([*u, 0.])
    P, F = ball((0, 0, 0), (1.9, 2.15, 2.6), 3, .09, 3); P[:, 2] += -.18 * P[:, 1]; lobes = [((P, F), 0), (ball((.1, 1.3, 1.7), (1.25, 1.15, 1.2), 2, .1, 4), 0), (ball((-.1, -1.25, 1.55), (1.2, 1.2, 1.1), 2, .1, 5), 0)]; k = np.linspace(0, 1, 9)
    lobes += [(tube(np.c_[-.2 + .5 * np.sin(k * 3), .3 - 1.6 * k ** 2, 2.0 + 2.6 * np.sin(k * 2.2)], .52 - .12 * k, 9, 6, .06), 0), (tube(np.c_[.4 * k, -.5 - .2 * k, 1.9 + 3.4 * k], .42, 9, 7, .06), 0), (tube(np.c_[0 * k, .9 + .5 * k, 2.2 + 3.0 * k], .34, 8, 8, .06), 0)]; r2 = np.random.default_rng(4)
    for i in range(11):                                                                              # vessels over the surface
        a = r2.uniform(0, 6.28); b = np.linspace(2.2, -2.2, 12); th = a + .5 * np.sin(b * 1.3 + i) + b * .15; e = np.sqrt(np.clip(1 - (b / 2.65) ** 2, 0, 1)); lobes.append((tube(np.c_[1.93 * e * np.cos(th), 2.2 * e * np.sin(th), b - .18 * 2.2 * e * np.sin(th)], np.linspace(.13, .03, 12), 6), 1))
    P, F, M = join(lobes); ho = mesh('heart', P, F, [heart, vein], M); ho.pass_index = 3500; R0 = Matrix([[u[0], nn[0], 0, H[0]], [u[1], nn[1], 0, H[1]], [0, 0, 1, H[2]], [0, 0, 0, 1]])
    for i in range(10):                                                                              # arteries to the buildings
        sd = 1 if i % 2 else -1; e = np.array([*C(46.5 + r2.uniform(-22, 20), sd * r2.uniform(13.5, 15.5)), r2.uniform(5, 17)]); a = H + nn * sd * .6 + np.array([0, 0, 2.2]); t = np.linspace(0, 1, 18)[:, None]; m = (a + e) / 2 + np.array([0, 0, r2.uniform(-3.5, 1)]); mesh(f'art{i}', *tube((1 - t) ** 2 * a + 2 * t * (1 - t) * m + t * t * e, np.linspace(.34, .16, 18), 8, i, .12), [sinew]).pass_index = 3520 + i
    for i in range(54):                                                                              # sinews strung between the walls, and what hangs from them
        q = r2.uniform(16, 110); sd = r2.choice((-1, 1)); a = np.array([*C(q, sd * r2.uniform(12, 15)), r2.uniform(6, 17)]); e = np.array([*C(q + r2.uniform(-6, 6), -sd * r2.uniform(3, 15)), r2.uniform(8, 18)]); t = np.linspace(0, 1, 14); P = a + (e - a) * t[:, None]; P[:, 2] -= r2.uniform(.8, 3.5) * np.sin(t * math.pi); mesh(f'sin{i}', *tube(P, r2.uniform(.025, .085) * (1 + .6 * np.abs(2 * t - 1)), 5), [sinew]).pass_index = 3540 + i
        if i % 2: j = r2.integers(4, 10); l = r2.uniform(.6, 2.6); mesh(f'drip{i}', *tube([P[j], P[j] - [0, 0, l * .6], P[j] - [0, 0, l * .9], P[j] - [0, 0, l]], [.03, .02, .06, .012], 6), [flesh]).pass_index = 3600 + i
    for q, off, roll, kind, hd in ((58, 4.4, -13, 'bus', 9), (33, -4.6, 78, 'cab', 30), (84, -4.2, 9, 'bus', 186)):                      # what is left of the traffic
        x, y = C(q, off); o = blend.link(cars.me[kind], 'wreck'); o.matrix_world = Matrix.Translation((x, y, -.11 if roll < 40 else .62)) @ Matrix.Rotation(math.radians(191 + hd), 4, 'Z') @ Matrix.Rotation(math.radians(roll), 4, 'X'); o.pass_index = 1900 + q
    glow = point((*C(41), 7.5), (1, .10, .08), 900, 1.2); return ho, R0, glow
def between(movers, x):
    """The ordinary city moves on ones: people and cars half way from one picture to the next."""
    x = max(0, min(x, len(movers) - 1)); i = int(x); a = movers[i]
    if x == i: return a
    b = movers[i + 1]; pb = {p[0]: p for p in b['people']}; cb = {(c[0], c[1]): c for c in b['cars']}; out = dict(a, people=[], cars=[])
    for p in a['people']:
        o = pb.get(p[0])
        if o is not None and o[1] == p[1]:
            M = (np.array(p[2], float).reshape(16, 3, 4) + np.array(o[2], float).reshape(16, 3, 4)) / 2; U_, _, V_ = np.linalg.svd(M[:, :, :3]); M[:, :, :3] = U_ @ V_; p = [p[0], p[1], M.ravel()]
        out['people'].append(p)
    for c in a['cars']: o = cb.get((c[0], c[1])); out['cars'].append(c if o is None else [c[0], c[1], ((np.array(c[2], float) + np.array(o[2], float)) / 2).tolist(), *c[3:]])
    return out
def build(act, A, s, movers, veh, mdir, cam, mirror, dusk=False):
    rot = act == 'rot'; crowd = Crowd(mdir, os.environ.get('PEOPLE', mdir + '/../../people'), A.get('movers', act), rot); cars = Cars(veh); feet = Feet(cam) if act in ('crack', 'hand', 'wake') and not mirror else None; hs = None; hands = Hands(act) if act in ('hand', 'wake') else None
    if dusk: sun(197, 5, (1, .42, .40), .30, 6); sun(300, 62, (.52, .36, 1), .34, 50)                 # the ordinary city: the sun has gone, violet sky, lamps on
    elif A['zone'] == 'circus': sun(193 + 4, 8, (1, .58, .22), 2.1); sun(300, 38, (.45, .3, 1), .10, 20)
    if act in ('gilt', 'dusk', 'walk'): passage(s)
    if act == 'crack': sun(150, 15, (1, .55, .24), 2.1); sun(330, 35, (.4, .35, 1), .10, 20)
    if rot:
        for o in s.objects:                                                                          # nothing is in leaf here
            if o.type == 'MESH' and any(m and m.name.split('.')[0] == 'leaf' for m in o.data.materials) and not o.data.get('bare'): me = o.data; i = [n for n, m in enumerate(me.materials) if m.name.split('.')[0] == 'leaf'][0]; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == i], context='FACES'); bm.to_mesh(me); bm.free(); me['bare'] = 1
        sun(200, 24, (.62, 1, .30), .85, 4); sun(60, 30, (.62, .25, 1), .22, 25); hs = carcass(s, cars)
    if mirror: [o.__setattr__('hide_render', True) for o in s.objects if o.type == 'MESH' and o.data.name.split('.')[0] in ('ground', 'kerb', 'kerbjoint', 'marks', 'yellow')]
    if os.environ.get('RELIEF'): import surfaces; surfaces.dress(s)
    def step(f):
        g = f if act != 'hand' and act != 'wake' else len(cam) - 1 - f if act == 'wake' else shots.CUT + (f if f < A['shut'] else f - len(cam))
        if movers: q = between(movers, (g - (act == 'wake')) / 2) if dusk else movers[min(g // 2, len(movers) - 1)]; crowd.put(q, cam[f], (float(np.interp(f / 24, [3.0, 5.0, 8.5, 9.5], [0, .8, 1, 1])), float(np.interp(f / 24, [7, 10], [80, 180]))) if dusk and act == 'dusk' else (float(np.interp(f / 24, [3.9, 4.9], [0, 1])), 180) if act == 'calm' else (1, 180) if dusk else None, any(k == 'full' and x <= (f - (shots.CUT if act == 'walk' else 0)) / 24 < y for x, y, k in shots.FLASH.get('gilt' if act == 'walk' else act, [])), f); cars.put(q)
        if feet: feet.put(f)
        if hands: hands.put(f / 24)
        if hs: b = beat(f / 24); k = 1 + .10 * b; hs[0].matrix_world = hs[1] @ Matrix.Diagonal((k, k, 1 + .05 * b, 1)); hs[2].data.energy = 500 + 2600 * b
    return step
