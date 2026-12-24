"""Film: everything that is not in the city model. Faceted people and moving vehicles, the light of each act, the station passage, the walker's own feet, and the rotten street: ribs, spine, heart and sinews."""
import json, math, numpy as np, bpy, bmesh; from mathutils import Matrix; import blend, shots, vehicles as V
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
class Crowd:
    """The faceted figures of the browser version, dressed: one mesh per person, posed from sixteen bones."""
    def __init__(s, movers, rot):
        d = json.load(open(f'{movers}/movers.json')); V_ = np.fromfile(f'{movers}/V.bin', 'f4').reshape(-1, 9); K = np.fromfile(f'{movers}/S.bin', 'u1').reshape(-1, 8); I = np.fromfile(f'{movers}/I.bin', 'u4').reshape(-1, 3); s.kind, s.rot, s.live = [], rot, {}
        s.mats = [mat(n) for n in ('fig_head', 'fig_coat', 'fig_leg', 'fig_shoe', 'fig_bag', 'fig_hat', 'fig_eye', 'fig_shirt')]; names = np.array([1, 1, 0, 1, 1, 1, 1, 2, 2, 3, 3, 2, 2, 3, 3, 4])
        for k, q in enumerate(d['people']):
            g = d['geoms'][q['g']]; vo, nv = g['v']; io, ni = g['i']; P = V_[vo:vo + nv, :3].astype(float); W = np.zeros((nv, 16)); np.add.at(W, (np.arange(nv)[:, None], K[vo:vo + nv, :4]), K[vo:vo + nv, 4:] / 255.); F = I[io:io + ni].astype(int); b = W[F].sum(1).argmax(1); M = names[b]; J = np.array(q['j']); hd = P[W.argmax(1) == 2]; top, c = hd[:, 2].max(), hd.mean(0); parts = [((P, F.tolist()), 0)]; M = M.tolist(); w = [W]
            def more(pf, m, bone): parts.append((pf, 0)); M.extend([m] * len(pf[1])); e = np.zeros((len(pf[0]), 16)); e[:, bone] = 1; w.append(e)
            cx, r = c[0], .085
            if rot:                                                                             # skulls: sockets, nose, a row of teeth
                for sy in (-1, 1): more(ball((cx + .072, sy * .032, top - .115), (.030, .024, .028), 1), 6, 2)
                more(ball((cx + .088, 0, top - .155), (.014, .010, .018), 1), 6, 2); more(ball((cx + .070, 0, top - .200), (.026, .038, .010), 1), 6, 2)
            elif k % 4 == 0: a = [(cx - .012, 0, top - .055 + z) for z in (0, .018, .019, .10, .215)]; more(tube(a, [.165, .165, .098, .098, .112], 10), 5, 2)         # top hat
            elif k % 4 == 1: more(ball((cx - .028, 0, top - .075), (.106, .094, .096), 1), 5, 2); more(ball((cx - .10, 0, top - .10), (.05, .05, .05), 1), 5, 2)      # hair and bun
            elif k % 4 == 2: more(ball((cx - .024, 0, top - .062), (.104, .090, .088), 1), 5, 2)
            else: a = [(cx - .005, 0, top - .06 + z) for z in (0, .012, .013, .085)]; more(tube(a, [.24, .23, .10, .075], 12), 5, 2)                          # wide-brimmed hat
            if k % 8 == 0 and not rot: hb = np.array(q['j'][4]); more(tube([(.05, hb[1], .72), (.09, hb[1] * 1.1, .0)], [.012, .010], 6), 5, 4)                           # cane
            P, F, _ = join(parts); s.kind.append((P, F, M, np.concatenate(w))); s.neck = getattr(s, 'neck', []) + [np.array([cx, 0, hd[:, 2].min()])]
    def put(s, frame, eye=None, stare=None):
        on = set()
        for n, k, m in frame['people']:
            P, F, M, W = s.kind[k]; T = np.array(m).reshape(16, 3, 4)
            if stare:                                                                             # every head turns to keep you in sight, and later turns too far
                c = T[2, :, :3] @ s.neck[k] + T[2, :, 3]; f = T[2, :, :3] @ [1, 0, 0]; far = math.hypot(eye[0] - c[0], eye[1] - c[1]); d = (math.atan2(eye[1] - c[1], eye[0] - c[0]) - math.atan2(f[1], f[0]) + math.pi) % (2 * math.pi) - math.pi; d = max(-1, min(1, d / math.radians(stare[1]))) * math.radians(stare[1]) * stare[0] * max(0, min(1, (38 - far) / 10)); ca, sa = math.cos(d), math.sin(d); Q = np.array([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1]]); T[2, :, :3] = Q @ T[2, :, :3]; T[2, :, 3] = Q @ (T[2, :, 3] - c) + c
            X = np.einsum('vb,bij,vj->vi', W, T, np.c_[P, np.ones(len(P))]); num = n; n = (n, k); on.add(n)
            if n not in s.live: o = s.live[n] = mesh(f'crowd{num}-{k}', X, F, s.mats, M); o.pass_index = 2000 + num
            else: me = s.live[n].data; me.vertices.foreach_set('co', X.astype('f4').ravel()); me.update()
            s.live[n].hide_render = False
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
    W = lambda r, d, z: (*(P0 + N * d + R * r), z); a, b = -16.0, -6.9; h, z0, z1 = 1.2, -3.12, -.62; q = lambda *c: [W(*x) for x in c]; Q = [q((-h, a, z0), (-h, b, z0), (-h, b, z1), (-h, a, z1)), q((h, a, z0), (h, b, z0), (h, b, z1), (h, a, z1)), q((-h, a, z1), (h, a, z1), (h, b, z1), (-h, b, z1)), q((-h, a, z0), (h, a, z0), (h, b, z0), (-h, b, z0)), q((-h, a, z0), (h, a, z0), (h, a, z1), (-h, a, z1)), q((-h, b, z1), (h, b, z1), (h, b, .0), (-h, b, .0))]
    mesh('passage', [p for f in Q for p in f], [range(i * 4, i * 4 + 4) for i in range(6)], [mat('tile', (.6, .6, .56), rough=.25), mat('passage_floor', (.12, .12, .13), rough=.3), mat('passage_top', (.2, .2, .2))], [0, 0, 2, 1, 0, 2])
    for d in (-14.2, -11.4, -8.6): f = q((-.5, d, z1 - .02), (.5, d, z1 - .02), (.5, d + .16, z1 - .02), (-.5, d + .16, z1 - .02)); mesh('strip', f, [range(4)], [mat('strip', (1, .9, .7), 9)])
class Feet:
    def __init__(s, cam):
        s.cam, s.o = cam, []; leg = lambda: join([(tube([(-.30, 0, .86), (-.10, 0, .50), (-.03, 0, .10)], [.088, .076, .068], 8), 0), (([(-.10, y * .036, z) for y in (-1, 1) for z in (0, .10)] + [(.09, y * .052, z) for y in (-1, 1) for z in (0, .085)] + [(.205, y * .036, z) for y in (-1, 1) for z in (0, .045)], [(0, 1, 3, 2), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3), (4, 8, 9, 5), (6, 7, 11, 10), (5, 9, 11, 7), (8, 10, 11, 9), (0, 2, 6, 4), (4, 6, 10, 8)]), 1)])
        for i in range(2): P, F, M = leg(); o = mesh(f'own{i}', P, F, [mat('own_leg'), mat('own_shoe')], M); o.pass_index = 900 + i; s.o.append(o)
    def put(s, f):
        x, y, z, yaw, pit, _, _, d = s.cam[f]; show = z > .9
        for i, o in enumerate(s.o):
            v = (d - s.cam[max(f - 4, 0)][7]) * 6; w = min(1, v / 1.0); ph = (d / 1.56 + i / 2) % 1; e = ((.3 - ph) * 1.56 if ph < .6 else (-.3 + (ph - .6) / .4 * .6) * 1.56) * .55 * w; up = math.sin(max(0, ph - .6) / .4 * math.pi) * .10 * w; sd = (.105 if i else -.105); ca, sa = math.cos(yaw), math.sin(yaw); fx = .27 + e + (.05 if i else 0) * (1 - w); o.matrix_world = Matrix([[ca, -sa, 0, x + ca * fx - sa * sd], [sa, ca, 0, y + sa * fx + ca * sd], [0, 0, 1, up], [0, 0, 0, 1]]) @ Matrix.Rotation(math.radians(7 * (1 if i else -1)), 4, 'Z'); o.hide_render = not show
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
def build(act, A, s, movers, veh, mdir, cam, mirror, dusk=False):
    rot = act == 'rot'; crowd = Crowd(mdir, rot); cars = Cars(veh); feet = Feet(cam) if act == 'crack' and not mirror else None; hs = None; red = None
    if dusk: sun(197, 5, (1, .42, .40), .30, 6); sun(300, 62, (.52, .36, 1), .34, 50)                 # the ordinary city: the sun has gone, violet sky, lamps on
    elif act in ('gilt', 'gilt2'): sun(193 + 4, 8, (1, .58, .22), 2.1); sun(300, 38, (.45, .3, 1), .10, 20)
    if act == 'gilt': passage(s)
    if act == 'crack': sun(150, 15, (1, .55, .24), 2.1); sun(330, 35, (.4, .35, 1), .10, 20)
    if rot:
        for o in s.objects:                                                                          # nothing is in leaf here
            if o.type == 'MESH' and any(m and m.name.split('.')[0] == 'leaf' for m in o.data.materials) and not o.data.get('bare'): me = o.data; i = [n for n, m in enumerate(me.materials) if m.name.split('.')[0] == 'leaf'][0]; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == i], context='FACES'); bm.to_mesh(me); bm.free(); me['bare'] = 1
        sun(200, 24, (.62, 1, .30), .85, 4); sun(60, 30, (.62, .25, 1), .22, 25); hs = carcass(s, cars)
    if mirror: [o.__setattr__('hide_render', True) for o in s.objects if o.type == 'MESH' and o.data.name.split('.')[0] in ('ground', 'kerb', 'kerbjoint', 'marks', 'yellow')]
    def step(f):
        if movers: q = movers[min(f // 2, len(movers) - 1)]; crowd.put(q, cam[f], (float(np.interp(f / 24, [3.0, 5.0, 8.5, 9.5], [0, .8, 1, 1])), float(np.interp(f / 24, [7, 10], [80, 180]))) if dusk and act == 'gilt' else (1, 180) if dusk else None); cars.put(q)
        if feet: feet.put(f)
        if hs: b = beat(f / 24); k = 1 + .10 * b; hs[0].matrix_world = hs[1] @ Matrix.Diagonal((k, k, 1 + .05 * b, 1)); hs[2].data.energy = 500 + 2600 * b
    return step
