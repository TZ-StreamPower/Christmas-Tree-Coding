"""Movers, step 3: lanes, stop lines, signals, pavement routes and standing places of one zone. Usage: m3_routes.py <work dir> <zone> <out dir> [debug.png]
Runs after 3_simplify.mjs, whose geometry supplies the obstacles between knee and head height."""
import base64, gzip, json, math, os, sys, numpy as np, shapely, cv2
from scipy import ndimage as nd; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import dijkstra
from shapely.geometry import LineString, Point, Polygon; from shapely.ops import unary_union
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src')); import city as CT, street as ST, scene as SC
work, zone, out = sys.argv[1:4]; rng = np.random.default_rng(7)
SH = 'shared'                                                    # sections drawn as one centre line for both directions
Z = dict(
 circus=dict(c=(-5, 4), R=350, main=('Regent Street', 'Oxford Street'), reach=212, lanes=dict(
  S=(1, [(-74.5, 237.7), (-71.5, 227.7), (-58.3, 187), (-54, 170.5), (-48.7, 154.8), (-45.5, 144.6), (-42.8, 134.7), (-38.5, 119.8), (-32.2, 99.6)], 0, [(-25.3, 86), (-23.3, 81.8), (-20.9, 76.2), (-19.4, 69.3), (-14, 43.1), (-12.4, 35.7), (-10.1, 24.5), (-8.9, 19.2), (-6.9, 9.3), (-5.4, 2.4), (-3, -8.3), (.4, -24.2), (4.2, -41.5), (8.9, -61.4), (14.4, -82.2), (17.7, -93.5), (23.8, -109.6), (29.5, -120.6), (35.3, -131.4), (54.4, -166), (75.4, -202), (92.7, -228.2), (120.2, -274.1), (149.7, -323.3)]),
  N=(0, [(147.5, -336.3), (123.8, -295.7), (96.8, -250.3), (86.7, -231.4), (51.7, -179.7), (46.2, -170.7), (32.9, -147.4), (26.9, -136.2), (19.7, -121.4), (14.1, -108.3), (10, -95.3), (6.9, -83.7), (2.4, -66), (-9, -15.6), (-10.2, -9.9), (-12.7, .7), (-14.2, 7.8), (-16.4, 17.8), (-18.2, 25.8), (-29, 74.2), (-29.8, 79), (-30.4, 86.3)], 1, [(-32.2, 99.6), (-38.5, 119.8), (-42.8, 134.7), (-45.5, 144.6), (-48.7, 154.8), (-54, 170.5), (-58.3, 187), (-71.5, 227.7), (-74.5, 237.7)]),
  E=(1, [(-346.3, -72.2), (-324.8, -67.7), (-292.8, -60.1), (-247.2, -49.4), (-192.2, -36.3), (-161.8, -29.1), (-139, -22.6), (-101.9, -13.5), (-74.3, -7.1), (-57.7, -3.3)], 0, [(-44.9, 1.4), (-30, 4.7), (-16.6, 7.3), (-6.9, 9.3), (3.2, 11.5), (22.5, 17.2), (46.6, 22.8), (61.4, 27.9), (72.2, 30.6)], 1, [(88.7, 30.7), (107.7, 34.6)], 0, [(116, 38.8), (172.8, 48.3), (244.4, 60.6), (290.8, 69.8), (337.5, 78.8)]),
  W=(0, [(337, 73.4), (291.3, 64.3), (259.2, 58), (178.2, 42.1), (132.4, 34.1), (117, 32)], 1, [(107.7, 34.6), (88.7, 30.7)], 0, [(76, 23.4), (39, 15), (9.4, 5.8), (4.5, 4.7), (-5.4, 2.4), (-12.7, .7), (-23.3, -1.5), (-42.9, -5.6)], 1, [(-57.7, -3.3), (-74.3, -7.1), (-101.9, -13.5), (-139, -22.6), (-161.8, -29.1), (-192.2, -36.3), (-247.2, -49.4), (-292.8, -60.1), (-324.8, -67.7), (-346.3, -72.2)])),
  stops=dict(S=((-12, 23), (-6, 24.2)), N=((-13.9, -14), (-7.4, -12.6)), W=((8.2, 2.3), (6.9, 7.3)), E=((-29.9, 9), (-28.9, 4))),
  cross=dict(n=((-19.1, 16.85), (-4.55, 19.6)), s=((-13.9, -10.5), (1.45, -7.15)), e=((2.2, 14), (4.85, 1.55)), w=((-23.8, -2.65), (-26.3, 8.85)), d=((-19.65, -5.4), (-.95, 14.3)), g=((-19.6, 13), (2.6, -2.1))),
  ends=dict(Ne=(-47, 189), Nw=(-68, 183), En=(174, 56), Es=(171, 36.5), Se=(76, -182), Sw=(47, -192), Wn=(-187, -25), Ws=(-184, -46)),
  # each route: far end, crossings on the way (a capital letter walks it backwards), far end; or one of the four station stairs; then its share of the crowd
  routes=[('En', 'N', 'Wn', 3), ('Es', 'S', 'Sw', 2.2), ('Nw', 'W', 'Sw', 2.6), ('Ne', 'e', 'Se', 2.6), ('Ne', 'D', 'Sw', 2), ('Nw', 'g', 'Es', 2), ('En', 'D', 'Sw', 2), ('Wn', 'g', 'Se', 2), ('Ne', '', 'En', 1), ('Nw', '', 'Wn', 1), ('Se', '', 'Es', 1),
   ('En', '', 0, 1.3), ('Nw', '', 1, 1.2), ('Ws', '', 2, 2.6), ('Se', '', 3, 1.3)], idle=22),
 quadrant=dict(c=(365, -560), R=205, main=('Regent Street',), reach=178, lanes=dict(
  W=(0, [(541.8, -652.9), (522, -620.8), (508, -598), (504.6, -592.5), (501.2, -586), (495.2, -573.8), (490.4, -567.1), (485.5, -564.4), (478.9, -563.5), (469.2, -568.4), (455.1, -574.7), (437.9, -581.5), (426.2, -585), (412.7, -587.4), (401.3, -588.4), (382.7, -589.3), (362.3, -587.5), (345.6, -584.9), (328, -580.1), (314.7, -575), (297.3, -566.6), (283.3, -557.5), (269.7, -543.8), (262.1, -532.5), (252.2, -516.1), (227.5, -473.9), (216.2, -454.6), (198, -423.5)]),
  E=(0, [(194.1, -399.6), (207.2, -423.5), (223.2, -450.8), (243.1, -484.8), (262.2, -516.3), (267.7, -527.2), (273.8, -536.5), (283.3, -546.2), (296.6, -556.4), (311.8, -564.9), (328.9, -571.9), (346.4, -576.4), (366, -580.4), (393.8, -581.1), (407.1, -580.3), (424.3, -577.2), (446.9, -570), (466.1, -561.3), (478.3, -554.8), (485.2, -553.4), (498.3, -553.9), (516.3, -557.3), (529.2, -548), (541.5, -533.9)])), stops={}, cross={},
  ends=dict(oW=(219, -435), oE=(503, -545), iW=(204, -444), iE=(486, -580)), routes=[('oW', '', 'oE', 1), ('iW', '', 'iE', 1)], idle=16),
 selfridges=dict(c=(-745, -150), R=185, main=('Oxford Street',), reach=172, lanes=dict(
  E=(1, [(-955.8, -188.2), (-891.2, -179.2), (-838.8, -171.2), (-824, -168.7), (-805.7, -165.4), (-783.9, -159.6), (-744, -151.3), (-699.7, -142.2), (-654.2, -132.6), (-612.2, -126.2), (-576.4, -120.4), (-547.5, -114.8)]),
  W=(1, [(-547.5, -114.8), (-576.4, -120.4), (-612.2, -126.2), (-654.2, -132.6), (-699.7, -142.2), (-744, -151.3), (-783.9, -159.6), (-805.7, -165.4), (-824, -168.7), (-838.8, -171.2), (-891.2, -179.2), (-955.8, -188.2)])), stops={}, cross={},
  ends=dict(nW=(-912, -174), nE=(-580, -112), sW=(-910, -190), sE=(-578, -128)), routes=[('nW', '', 'nE', 1.2), ('sW', '', 'sE', 1)], idle=18))[zone]
c0 = np.array(Z['c'], float); C = CT.City(center=Z['c']); area = Point(*Z['c']).buffer(Z['R'], 32); road = ST.carriageway(C, area); circus = zone == 'circus'
isl = unary_union([LineString([a, b]).buffer(w / 2) for a, b, w in ST.ISLANDS]).intersection(road.buffer(-1.2)) if circus else Polygon(); R = road.difference(isl)
q, o = .25, c0 - Z['reach'] - 12; n = int(2 * (Z['reach'] + 12) / q); X, Y = np.meshgrid(o[0] + (np.arange(n) + .5) * q, o[1] + (np.arange(n) + .5) * q); inside = lambda P: shapely.contains_xy(P, X, Y)
# ---- lanes
def lane(*sec):
    P = []
    for shared, pts in zip(sec[::2], sec[1::2]):
        p = np.array(pts, float)
        if shared: t = np.gradient(p, axis=0); t /= np.hypot(*t.T)[:, None]; p = p + np.c_[-t[:, 1], t[:, 0]] * 1.8       # keep left
        P.append(p)
    l = LineString(np.concatenate(P)).intersection(area.buffer(-5)); l = max(getattr(l, 'geoms', [l]), key=lambda g: g.length); m = int(l.length / 1.5); p = np.array([l.interpolate(i / m, normalized=True).coords[0] for i in range(m + 1)]); p0 = p.copy(); shapely.prepare(R); edge = R.boundary
    for it in range(420):                                        # smooth, stay near the mapped line, keep the swept width off kerbs and refuges
        s = p.copy(); s[1:-1] += .5 * (p[:-2] + p[2:] - 2 * p[1:-1]); s += .012 * (p0 - s); g = shapely.points(s); d = shapely.distance(edge, g); near = np.array([edge.interpolate(edge.project(x)).coords[0] for x in g]) if it % 7 == 0 else near; v = s - near; e = np.hypot(*v.T); push = np.clip(1.44 - d, 0, .25); s += v / np.maximum(e, 1e-6)[:, None] * push[:, None] * .5; s[[0, -1]] = p0[[0, -1]]; p = s
    d = shapely.distance(edge, shapely.points(p)); return p, float(d[4:-4].min())
# side streets, from the main road outwards: (points, 'out' traffic leaves by it, 'in' traffic arrives by it); turns: from, to, 1 left / -1 right, share of the vehicles that may turn
SIDE = dict(circus={}, selfridges=dict(dukeN=([(-654.2, -132.6), (-678, -61), (-693, -18)], 'out'), orchard=([(-824, -168.7), (-858, -55), (-866, -30)], 'in'), audley=([(-824, -168.7), (-812, -211), (-793, -271)], 'in'), dukeS=([(-654.2, -132.6), (-626, -222)], 'out')),
 quadrant=dict(sack=([(262.1, -532.5), (245.8, -536.1), (221.8, -544.2), (216, -546.1), (220.3, -553.1), (306.1, -694), (311.9, -703.1)], 'out'), glass=([(270, -532), (325, -514)], 'in')))[zone]
TURNS = dict(circus=[('N', 'W', 1, .22), ('S', 'E', 1, .22), ('E', 'N', 1, .25), ('W', 'S', 1, .25), ('S', 'W', -1, .22), ('E', 'S', -1, .22)],
 selfridges=[('E', 'dukeN', 1, .3), ('W', 'dukeS', 1, .22), ('W', 'dukeN', -1, .22), ('orchard', 'E', 1, 1), ('audley', 'W', 1, 1)],
 quadrant=[('W', 'sack', 1, .25), ('E', 'sack', -1, .25), ('glass', 'E', 1, 1)])[zone]
lanes = {}
for k, sec in Z['lanes'].items():
    p, d = lane(*sec); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; e = dict(p=np.round(p, 2).tolist(), stop=None); lanes[k] = e
    if k in Z['stops']: x = LineString(p).intersection(LineString(Z['stops'][k]).buffer(.6)); e['stop'] = round(LineString(p).project(x.centroid) - .4, 2)
    print(zone, 'lane', k, 'length', round(s[-1]), 'least distance to a kerb', round(d, 2), 'stop', e['stop'])
CAR = dict(L=5.3, W=2.0, f=1.7, r=-1.55); turns = []
def sweep(l, s0, s1):                                            # least room to a kerb while the axles follow the line
    s = np.arange(s0, s1, .4); f, r = [np.array([l.interpolate(v + e).coords[0] for v in s]) for e in (CAR['f'], CAR['r'])]; u = (f - r) / np.hypot(*(f - r).T)[:, None]; nn = np.c_[-u[:, 1], u[:, 0]]; c = r - u * CAR['r']; q = np.concatenate([c + u * a * CAR['L'] / 2 + nn * b * CAR['W'] / 2 for a in (-1, -.3, .3, 1) for b in (-1, 1)]); g = shapely.points(q); return float(np.where(shapely.contains_properly(R, g), 1, -1).__mul__(shapely.distance(R.boundary, g)).min())
for k, (pts, way) in SIDE.items():
    l = max((lambda g: getattr(g, 'geoms', [g]))(LineString(pts).intersection(area.buffer(-3))), key=lambda g: g.length); p = np.array(l.coords); u = p[0] - p[1]; p = np.r_[[p[0] + u / np.hypot(*u) * 14], p]; l = LineString(p); m = int(l.length / 1.5); p = np.array([l.interpolate(i / m, normalized=True).coords[0] for i in range(m + 1)]); shapely.prepare(R)
    for it in range(300):                                        # the mapped lines bend sharply: smooth, then centre between the kerbs
        s = p.copy(); s[1:-1] += .5 * (p[:-2] + p[2:] - 2 * p[1:-1]); t = np.gradient(s, axis=0); t /= np.hypot(*t.T)[:, None]; nn = np.c_[-t[:, 1], t[:, 0]]; dl, dr = [shapely.distance(R.boundary, shapely.points(s + nn * e)) for e in (.3, -.3)]; far = np.arange(len(s)) > 12; s += nn * (np.clip(dl - dr, -.1, .1) * far)[:, None]; p = s
    SL = LineString(p); print(zone, 'side', k, 'length', round(SL.length), 'room', round(sweep(SL, 24, SL.length - 4), 2))
    lanes[k] = dict(p=np.round(p if way == 'out' else p[::-1], 2).tolist(), stop=None, side=way)
def turn(a, b, side, share):
    A, B = LineString(lanes[a]['p']), LineString(lanes[b]['p']); X0 = A.intersection(B); X0 = getattr(X0, 'geoms', [X0])[0]; sa, sb = A.project(X0), B.project(X0); best = None
    for da in np.arange(4, 17, 1):
        for db in np.arange(4, 17, 1):
            if max(da, db) > 1.9 * min(da, db): continue
            p0, p1 = [np.array(v.coords[0]) for v in (A.interpolate(sa - da), B.interpolate(sb + db))]; ta, tb = [np.array(v.interpolate(w + .5).coords[0]) - np.array(v.interpolate(w - .5).coords[0]) for v, w in ((A, sa - da), (B, sb + db))]
            t = np.linspace(0, 1, 25)[:, None]; c0, c1 = p0 + ta * da * .62, p1 - tb * db * .62; P = (1 - t) ** 3 * p0 + 3 * t * (1 - t) ** 2 * c0 + 3 * t * t * (1 - t) * c1 + t ** 3 * p1; d1 = np.diff(P, axis=0); an = np.unwrap(np.arctan2(d1[:, 1], d1[:, 0])); rad = float((np.hypot(*d1.T)[1:] / np.maximum(abs(np.diff(an)), 1e-6)).min())
            pre = [A.interpolate(v).coords[0] for v in np.arange(sa - da - 14, sa - da - .2, 1)]; post = [B.interpolate(v).coords[0] for v in np.arange(sb + db + 1, min(sb + db + 14, B.length), 1)]; l = LineString(np.r_[pre, P, post]); room_ = sweep(l, 4, l.length - 4); q = min(rad, 11) + 14 * min(room_, .3)
            if best is None or q > best[0]: best = (q, rad, room_, sa - da, sb + db, P)
    _, rad, room_, s0, s1, P = best; C_ = LineString(P); con, hold = [], None
    for k, e in lanes.items():                                   # where the curve comes near another lane
        if k == a or e.get('side'): continue
        l = LineString(e['p']); v = np.arange(0, C_.length + .1, .25); d = np.array([l.distance(C_.interpolate(x)) for x in v]); i = np.nonzero(d < 2.45)[0]
        if len(i): w = [l.project(C_.interpolate(v[j])) for j in i]; con.append([k, round(min(w) - 2, 1), round(s1 + 4 if k == b else max(w) + 2, 1), round(float(v[i[-1]]), 1)]); hold = min(hold if hold is not None else 1e9, float(v[i[0]]) - .5)
    turns.append(dict(a=a, b=b, side=side, share=share, s0=round(s0, 2), s1=round(s1, 2), p=np.round(P, 2).tolist(), v=round(min(5.5, math.sqrt(1.9 * rad)), 2), hold=None if hold is None else round(s0 + hold, 2), con=con)); print(zone, 'turn', a, b, 'radius', round(rad, 1), 'room', round(room_, 2), 'hold', turns[-1]['hold'], 'conflicts', con)
for t in TURNS: turn(*t)
# ---- obstacles from the simplified scene
P = json.load(open(f'{work}/plan.json')); G = {g['g']: g for g in json.load(open(f'{work}/s0.json'))}; V = np.fromfile(f'{work}/sv0.bin', 'f4').reshape(-1, 9); I = np.fromfile(f'{work}/si0.bin', 'u4'); hit = np.zeros((n, n), bool); sig = []
for g, *A in P['inst']:
    if P['geoms'][int(g)]['name'] == 'signal': sig.append([round(float(v), 4) for v in A])
    l = next((l for l in G[int(g)]['lods'] if l), None)
    if l is None or not l[1]: continue
    vo, nv, io, ni = l; A = np.array(A).reshape(3, 4); p = V[vo:vo + nv, :3] @ A[:, :3].T + A[:, 3]; lo, hi = p.min(0), p.max(0)
    if hi[2] < .3 or lo[2] > 1.9 or hi[0] < o[0] or hi[1] < o[1] or lo[0] > o[0] + n * q or lo[1] > o[1] + n * q: continue
    t = p[I[io:io + ni].reshape(-1, 3)]; t = t[(t[:, :, 2].max(1) > .3) & (t[:, :, 2].min(1) < 1.9)]
    if not len(t): continue
    ar = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2; k = np.clip((ar * 40).astype(int), 3, 1500); t = np.repeat(t, k, 0); b = rng.dirichlet((.6, .6, .6), len(t)); s = (t * b[:, :, None]).sum(1); s = s[(s[:, 2] > .3) & (s[:, 2] < 1.9)]; x, y = ((s[:, 0] - o[0]) / q).astype(int), ((s[:, 1] - o[1]) / q).astype(int); ok = (x >= 0) & (y >= 0) & (x < n) & (y < n); hit[y[ok], x[ok]] = True
bld = unary_union([b['g'] for b in C.B if b['g'].distance(Point(*c0)) < Z['reach'] + 40]); lines = unary_union([g for r, g in C.roads if r.get('name') in Z['main'] and r['class'] in ('primary', 'pedestrian') and g.intersects(area)]); mainroad = R.intersection((lines if zone != 'quadrant' else unary_union([g for r, g in C.roads if r['class'] == 'primary' and g.intersects(area)])).buffer(6.4 if circus else 5.6)); holes = steps = Polygon(); stairs = []
if circus:
    H, J = [], []
    for x, y, a in SC.STAIRS: a = math.radians(a); T_, N_ = np.array([math.sin(a), -math.cos(a)]), np.array([math.cos(a), math.sin(a)]); H.append(Polygon([np.array([x, y]) + T_ * u + N_ * d for u, d in ((-1.3, .5), (1.3, .5), (1.3, -7), (-1.3, -7))])); J.append(Polygon([np.array([x, y]) + T_ * u + N_ * d for u, d in ((-.85, .7), (.85, .7), (.85, -7.7), (-.85, -7.7))])); stairs.append([x, y, round(float(N_[0]), 4), round(float(N_[1]), 4)])
    holes, steps = unary_union(H), unary_union(J)
X_ = {}
for k, (a, b) in Z['cross'].items(): a, b = np.array(a), np.array(b); t = (b - a) / np.hypot(*(b - a)); X_[k] = LineString([a - t * 1.6, b + t * 1.6])
crossing = unary_union([l.buffer(1.7, cap_style='flat') for l in X_.values()]) if X_ else Polygon(); onroad = inside(R); solid = hit | inside(bld) | inside(holes)
clear = nd.distance_transform_edt(~solid) * q; pave = (clear > .24) & (nd.distance_transform_edt(~inside(mainroad)) * q > .3) & inside(area.buffer(-3)); free = pave | (inside(crossing) & (clear > .32)); near_ = inside(lines.buffer(17).union(Point(*c0).buffer(38 if circus else .1)).buffer(0)); pave &= near_; free = free & near_ | inside(steps); room = nd.distance_transform_edt(pave) * q
# ---- routes over the grid; the middle of the pavement is cheapest
h = 1; pc = pave[::h, ::h]; rc = room[::h, ::h]; m = pc.shape[0]; cost = 1 + 2.2 * np.clip(1.5 - rc, 0, 2) ** 2; idx = np.arange(m * m).reshape(m, m); E = []
for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
    a = (slice(0, m - dy), slice(max(0, -dx), m - max(0, dx))); b = (slice(dy, m), slice(max(0, dx), m - max(0, -dx))); ok = pc[a] & pc[b]; E.append(np.stack([idx[a][ok], idx[b][ok], (cost[a] + cost[b])[ok] / 2 * math.hypot(dx, dy)]))
E = np.concatenate(E, 1); gr = coo_matrix((E[2], (E[0], E[1])), shape=(m * m, m * m)).tocsr(); XY = lambda i: np.array([o[0] + (i % m * h + .5) * q, o[1] + (i // m * h + .5) * q]); lab, nl = nd.label(pc, np.ones((3, 3)))
def node(p, grow=14): yy, xx = np.nonzero(pc & (rc > min(.5, rc.max()))); d = np.hypot(o[0] + (xx * h + .5) * q - p[0], o[1] + (yy * h + .5) * q - p[1]) - np.minimum(rc[yy, xx], 1.4) * 1.2; i = d.argmin(); return int(yy[i] * m + xx[i])
seen = {}
def lab_big(a): f = np.isfinite(seen[a][0]).reshape(m, m); return np.kron(f, np.ones((h, h), 'u1'))[:n, :n].astype('u1')
def plan(a, b):
    a, b = node(a), node(b)
    if a not in seen: seen[a] = dijkstra(gr, directed=False, indices=a, return_predecessors=True)
    d, pr = seen[a]
    if not np.isfinite(d[b]): cv2.imwrite(f'{work}/pave.png', ((pave * 255).astype('u1') // 2 + (lab_big(a) * 127))[::-1]); raise SystemExit(f'no way {XY(a)} -> {XY(b)}: see pave.png')
    r = [b]
    while r[-1] != a: r.append(int(pr[r[-1]]))
    return np.array([XY(i) for i in r[::-1]])
def smooth(p):
    l = LineString(p); k = max(int(l.length), 2); p = np.array([l.interpolate(i / k, normalized=True).coords[0] for i in range(k + 1)])
    for _ in range(26):
        s = p.copy(); s[1:-1] += .5 * (p[:-2] + p[2:] - 2 * p[1:-1]); i = ((s - o) / q).astype(int); ok = free[np.clip(i[:, 1], 0, n - 1), np.clip(i[:, 0], 0, n - 1)]; p = np.where(ok[:, None], s, p)
    return p
routes = []; shapely.prepare(R)
for a, xs, b, w in Z['routes']:
    at, leg = np.array(Z['ends'][a], float), []
    for k in xs:
        l = np.array(X_[k.lower()].coords); l = l[::-1] if k.isupper() else l; leg += [plan(at, l[0]), l]; at = l[1]
    if isinstance(b, int): e, u = np.array(stairs[b][:2]), np.array(stairs[b][2:]); leg += [plan(at, e + u * 1.5), np.array([e + u * 1.2, e, e - u * 4, e - u * 7.6])]
    else: leg.append(plan(at, Z['ends'][b]))
    p = smooth(np.concatenate(leg)); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; cr = []
    if xs:                                                       # where the route steps off and back on to the kerb
        f = np.linspace(0, s[-1], int(s[-1] * 10)); pt = np.c_[np.interp(f, s, p[:, 0]), np.interp(f, s, p[:, 1])]; on = shapely.contains_xy(mainroad, *pt.T) & shapely.contains_xy(crossing.buffer(.6), *pt.T); j = np.nonzero(on)[0]; cr = [round(float(f[j[0]]), 2), round(float(f[j[-1]]), 2)]
    routes.append(dict(p=np.round(p, 2).tolist(), x=cr, w=w, down=isinstance(b, int))); print(zone, 'route', a, xs, b, 'length', round(s[-1]), 'crossing', cr)
# ---- people who stand: by the walls, some in pairs
rl = unary_union([LineString(r['p']) for r in routes]); dw = nd.distance_transform_edt(~inside(bld)) * q; yy, xx = np.nonzero(pave & (dw < 1.5) & (clear > .5) & (np.hypot(X - c0[0], Y - c0[1]) < Z['reach'] * .62)); idle = []; gy, gx = np.gradient(dw)
for i in rng.permutation(len(xx)):
    p = np.array([X[yy[i], xx[i]], Y[yy[i], xx[i]]])
    if len(idle) >= Z['idle']: break
    if any(math.hypot(*(p - e[:2])) < 7 and True for e in idle) or rl.distance(Point(p)) < .9 or (circus and holes.distance(Point(p)) < 2) or lines.distance(Point(p)) > 17: continue
    a = math.atan2(gy[yy[i], xx[i]], gx[yy[i], xx[i]]); u = p + np.array([-math.sin(a), math.cos(a)]) * .95; j = ((u - o) / q).astype(int)
    if rng.random() < .45 and pave[j[1], j[0]]: idle += [[*p, a + 1.25], [*u, a - 1.25]]
    else: idle.append([*p, a + rng.uniform(-.7, .7)])
pk = lambda b: base64.b64encode(gzip.compress(np.packbits(b, axis=1, bitorder='little').tobytes(), 9)).decode(); data = dict(lanes=lanes, turns=turns, signals=sig, routes=routes, stairs=stairs, idle=[[round(float(v), 2) for v in e] for e in idle], cross={k: [[round(v, 2) for v in p] for p in l.coords] for k, l in X_.items()}, grid=dict(o=[float(v) for v in o], q=q, n=n, free=pk(free), road=pk(onroad)))
json.dump(data, open(f'{out}/{zone}-move.json', 'w')); print(zone, 'signals', len(sig), 'idle', len(idle), 'file', os.path.getsize(f'{out}/{zone}-move.json') // 1000, 'kB')
if len(sys.argv) > 4:
    im = np.full((n, n, 3), 255, 'u1'); im[onroad] = 190; im[free & ~onroad] = (205, 235, 205); im[free & onroad] = (170, 220, 235); im[solid] = (120, 130, 150); im = im[::-1].copy(); px = lambda p: np.c_[(np.asarray(p)[:, 0] - o[0]) / q, n - (np.asarray(p)[:, 1] - o[1]) / q].astype(int)
    for k, l in lanes.items(): cv2.polylines(im, [px(l['p'])], False, (0, 0, 220), 2)
    for t in turns: cv2.polylines(im, [px(t['p'])], False, (0, 150, 0), 2)
    for k, l in lanes.items():
        if l.get('side'): print(k, 'solid cells on the way', int(sum(hit[int((y - o[1]) / q) + j, int((x - o[0]) / q) + i] for x, y in l['p'][10:] if abs(x - c0[0]) < Z['reach'] and abs(y - c0[1]) < Z['reach'] for i in range(-4, 5) for j in range(-4, 5))))
    for i, r in enumerate(routes): cv2.polylines(im, [px(np.array(r['p']) + (i % 4) * .15)], False, [(200, 60, 0), (0, 130, 0), (160, 0, 160), (0, 140, 200)][i % 4], 1)
    for e in idle: cv2.circle(im, tuple(map(int, px([e[:2]])[0])), 3, (0, 0, 0), -1)
    cv2.imwrite(sys.argv[4], im)
