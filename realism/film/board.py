"""board.py <calm|gilt2> <work> <blends> <movers>: storyboard pictures. Our cast, placed by hand, seen from a camera placed by hand, through the ordinary render.py.
One setup per picture number, three apart so that comp.py never blends two of them."""
import json, math, os, runpy, sys, numpy as np; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, H + '/../src']
import bpy, shots, extras; from mathutils import Matrix, Vector
act, work, blends, mdir = sys.argv[1:5]; path0 = shots.path; REAL = {a: json.load(open(f'{mdir}/{a}-movers.json')) for a in (('calm',) if act == 'calm' else ('gilt', 'gilt2'))}
old = [np.array(q['j']) for q in json.load(open(f'{mdir}/movers.json'))['people']]; KIND = [p[1] for p in next(iter(REAL.values()))[0]['people']][0]; ids = iter(range(9000, 9900)); CAST = extras.CAST.setdefault(act, {}); coins = {}; hands = {}
rz = lambda a: np.array(Matrix.Rotation(a, 3, 'Z')); ry = lambda d: np.array(Matrix.Rotation(math.radians(d), 3, 'Y'))
def person(name, xy, face, bend={}, pose=None):
    """bend: bone -> degrees about the body's own left-right axis; pose: a walking person's matrices to borrow"""
    k = pose[1] if pose else KIND; O = old[k]; n = next(ids); CAST[n] = name
    if pose: T = np.array(pose[2], float).reshape(16, 3, 4); f = T[2, :, :3] @ [1, 0, 0]; Q = rz(face - math.atan2(f[1], f[0])); R = Q @ T[:, :, :3]
    else: R = np.stack([rz(face) @ ry(bend.get(b, 0)) for b in range(16)])
    p0 = np.array([xy[0], xy[1], O[0][2]]); t = np.stack([p0 - R[b] @ O[0] for b in range(16)]); return (n, k, np.concatenate([R, t[:, :, None]], 2).ravel())
def ahead(c, d, side=0): return c[0] + d * math.cos(c[3]) + side * math.sin(c[3]), c[1] + d * math.sin(c[3]) - side * math.cos(c[3])
def eye(x, y, z, yaw, pitch, lens, roll=0): return [x, y, z, math.radians(yaw), math.radians(pitch), math.radians(roll), lens, 0]
def halt(fr, c, near=1.2):
    """everyone in this picture stops where they are and turns to the camera"""
    out = []
    for p in fr['people']:
        T = np.array(p[2], float).reshape(16, 3, 4); q = T[0, :, :3] @ old[p[1]][0] + T[0, :, 3]
        if math.hypot(q[0] - c[0], q[1] - c[1]) > near: n = person(extras.CAST[act].get(p[0]) or extras.EXTRAS[(p[0] * 7919 + 13) % 997 % len(extras.EXTRAS)], q, math.atan2(c[1] - q[1], c[0] - q[0])); out.append(n)
    return out
S = {}; HOLD = {1: 0, 5: -14, 6: -78, 3: 0}
back = lambda c: c[3] + math.pi
if act == 'calm':
    cam = path0('calm'); m = REAL['calm']; walk = [p for p in m[20]['people'] if p[0] in CAST]; at = lambda f: list(cam[f][:8])
    c = at(44); S[96] = (c, dict(m[22])); g = [p for p in m[22]['people'] if p[0] == 90][0]; T = np.array(g[2], float).reshape(16, 3, 4); q = T[0, :, :3] @ old[g[1]][0] + T[0, :, 3]; coins[96] = (q + [-.05 + .46 * math.sin(c[3]), -.46 * math.cos(c[3]), -.18], .020, (70, 200))
    c = eye(cam[80][0], cam[80][1], .62, 190, -56, 40); S[99] = (c, dict(m[30], people=[])); x = ahead(c, .42, .0); coins[99] = (np.array([*x, .004]), .017, (0, 0))
    c = eye(cam[80][0], cam[80][1], 1.55, 190, -50, 20); S[102] = (c, dict(m[36], people=[])); hands[102] = 1
    c = eye(438.6, -588.3, 1.62, 193, 8, 21); S[105] = (c, dict(m[30], people=[person('redhead', ahead(c, d, s), back(c), pose=walk[i % len(walk)]) for i, (d, s) in enumerate(((2.3, .75), (5.2, -.2), (9.2, .55), (14.5, -.1)))]))
    c = eye(424.5, -594.2, 1.62, 62, 7, 20); L = [('gilded', 3.2, 0), ('banker', 4.6, -1.7), ('lady', 4.2, 1.5), ('bobby', 6.2, 2.8), ('widow', 5.6, -3.0), ('courier', 7.2, .9), ('punk', 7.6, -1.1), ('mogul', 8.8, 3.9), ('redhead', 8.4, -4.2)]; S[108] = (c, dict(m[30], people=[person(n, ahead(c, d, s), math.atan2(c[1] - ahead(c, d, s)[1], c[0] - ahead(c, d, s)[0])) for n, d, s in L]))
else:
    cam = path0('dusk'); m = REAL['gilt']; c = list(cam[150]); CAST.update(extras.CAST['gilt']); S[24] = (c, dict(m[75], people=halt(m[75], c)))
    c = list(cam[172]); L = [('redhead', 2.1, -.95), ('bobby', 2.6, .75), ('banker', 3.6, -.15), ('widow', 3.9, 1.9), ('courier', 4.2, -2.2), ('punk', 5.6, .8), ('raver', 6.0, -1.3)]; c[4] = math.radians(2); c[6] = 17; S[27] = (c, dict(m[86], people=[person(n, ahead(c, d, s), math.atan2(c[1] - ahead(c, d, s)[1], c[0] - ahead(c, d, s)[0]), HOLD) for n, d, s in L]))
    c = list(cam[172]); c[4] = math.radians(-4); c[6] = 19; S[30] = (c, dict(m[86], people=halt(m[86], c, 7) + [person('gentleman', ahead(c, 1.75, .1), back(c), HOLD)]))
    c = list(path0('gilt2')[60]); c[4] = math.radians(-20); c[6] = 19; m2 = REAL['gilt2'][30]; far = [p for p in halt(m2, c, 5)]; S[33] = (c, dict(m2, people=far + [person('raver', ahead(c, 2.05, .12), back(c), {1: 48, 2: 74, 3: 10, 4: 4, 5: -20, 6: -30, 8: 0})])); x = ahead(c, 1.18, -.1); coins[33] = (np.array([*x, .01]), .02, (0, 0))
    c = list(c); c[4] = math.radians(-2); S[36] = (c, dict(m2, people=far + [person('raver', ahead(c, 1.35, .1), back(c), HOLD)]))
only = [int(x) for x in os.environ.get('ONLY', '').split(',') if x]; S = {k: v for k, v in S.items() if not only or k in only}; n = max(S) + 60; P = np.tile(np.array(next(iter(S.values()))[0], float), (n, 1))
for f, (c, _) in S.items(): P[f] = c
shots.path = lambda name: P; extras.between = lambda mv, x: S[int(round(x * 2))][1] if int(round(x * 2)) in S else S[min(S)][1]
put0 = extras.Crowd.put; extras.Crowd.put = lambda s, fr, eye=None, stare=None, under=False, fr_=0: put0(s, fr, eye, None, under, fr_)
build0 = extras.build
def build(a, A, s, *k):
    step = build0(a, A, s, *k); gm = extras.mat('coin', (1, .56, .12), rough=.22); gm.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 1; a_ = np.linspace(0, 2 * math.pi, 65)[:-1]; ring = lambda r, z: [(r * math.cos(t), r * math.sin(t), z) for t in a_]
    lev = [ring(1, -.05), ring(1, .05), ring(.88, .06), ring(.84, .02)]; lens = [ring(.62, .02)]                                       # rim, field and an eye
    V = sum(lev, []); F = [[i * 64 + j, i * 64 + (j + 1) % 64, i * 64 + 64 + (j + 1) % 64, i * 64 + 64 + j] for i in range(3) for j in range(64)] + [list(range(192, 256)), list(range(63, -1, -1))]; o = extras.mesh('coin', V, F, [gm]); o.pass_index = 980
    lid = [(.62 * u, .30 * (1 - u * u), .05) for u in np.linspace(-1, 1, 25)] + [(.62 * u, -.30 * (1 - u * u), .05) for u in np.linspace(1, -1, 25)]; e = extras.mesh('coin_eye', *extras.tube(lid, .035, 6), [gm]); b = extras.mesh('coin_ball', *extras.ball((0, 0, .02), (.17, .22, .07), 2), [gm]); e.parent = b.parent = o; e.pass_index = b.pass_index = 980
    H_ = extras.Hands('wake') if hands else None
    def go(f):
        step(f); q = coins.get(f); [x.__setattr__('hide_render', q is None and f not in hands) for x in (o, e, b)]
        if q: o.parent = None; o.matrix_world = Matrix.Translation(q[0]) @ Matrix.Rotation(math.radians(q[2][1]), 4, 'Z') @ Matrix.Rotation(math.radians(q[2][0]), 4, 'X') @ Matrix.Scale(q[1], 4)
        if H_:
            H_.put(1.6 if f in hands else 99)
            if f in hands: r = H_.o[0]; R_, U_, F_ = shots.basis(*P[f][3:6]); o.matrix_world = Matrix([[R_[i], U_[i], -F_[i], P[f][i]] for i in range(3)] + [[0, 0, 0, 1]]) @ r.matrix_basis @ Matrix.Translation((0, .045, -.030)) @ Matrix.Rotation(math.pi, 4, 'X') @ Matrix.Scale(.0155, 4)
    go_ = go; return go_
extras.build = build
sys.argv = ['render.py', act, work, blends, mdir, '--w', '1920', '--h', '1080', '--spp', '6', '--step', '3', '--from', str(min(S)), '--to', str(max(S) + 1), '--tag', os.environ.get('TAG', '_n'), '--dusk', '1']; runpy.run_path(H + '/render.py', run_name='__main__')
