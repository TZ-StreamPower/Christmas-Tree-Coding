"""Carriageways, kerbs, paving, markings and street furniture, calibrated on surveyed OSM kerb points."""
import math, random
import numpy as np, shapely, mapbox_earcut as earcut
from shapely.geometry import shape, Point, Polygon, LineString, MultiPolygon, box as sbox
from shapely.ops import unary_union
from geom import *; from orders import *; import blend, city as CT
ROAD_Z = -.11
HALF = {'Regent Street': 3.45, 'Oxford Street': 3.0, 'Oxford Circus': 3.3}
def poly(g, P, z, mat, holes=True):
    for p in getattr(P, 'geoms', [P]):
        if p.geom_type != 'Polygon' or p.area < .001: continue
        rings = [np.array(p.exterior.coords)[:-1, :2]] + [np.array(r.coords)[:-1, :2] for r in p.interiors]; V = np.concatenate(rings)
        t = earcut.triangulate_float64(V, np.cumsum([len(r) for r in rings]).astype(np.uint32)).reshape(-1, 3); g.add(np.c_[V, z(V) if callable(z) else np.full(len(V), z)], t, mat)

def carriageway(C, area):
    parts = []
    for r, g in C.roads:
        nm = r.get('name') or ''
        if not g.intersects(area) or r['class'] == 'service' or (r['class'] == 'pedestrian' and nm != 'Oxford Street'): continue
        parts.append(g.buffer(HALF.get(nm, 3.1), cap_style='flat' if nm in HALF else 'round', join_style='round'))
    U = unary_union(parts).buffer(.4).buffer(-.4); U = U.buffer(4.2).buffer(-8.4).buffer(4.2).union(U); U = U.buffer(2.2).buffer(-2.2)
    B = unary_union([b['g'] for b in C.B]).buffer(1.9, join_style='mitre'); return U.difference(B).buffer(-.4).buffer(.4).intersection(area).simplify(.04)

ISLANDS = [  # median refuges bracketed by the surveyed flush-kerb pairs
    ((-12.6, 18.6), (-14.6, 29.5), 1.75), ((-6.2, -9.1), (-3.9, -19.5), 1.6), ((3.8, 8.2), (15.5, 11.0), 1.55), ((-24.15, 2.0), (-35.0, -.8), 1.9)]

def kerbs(g_add, P, w=.3):
    for p in getattr(P, 'geoms', [P]):
        for ring, sgn in [(p.exterior, 1)] + [(r, 1) for r in p.interiors]:
            r = shapely.geometry.polygon.orient(Polygon(ring)).exterior if ring is p.exterior else ring
            c = np.array(LineString(r.coords).segmentize(6).coords)[:-1, :2]; a = Polygon(c)
            ccw = shapely.is_ccw(shapely.linearrings(np.r_[c, c[:1]])); hole = ring is not p.exterior
            if ccw == hole: c = c[::-1]
            q = Path(c, closed=True); g = G(); u = np.r_[q.u]
            # carriageway lies inside (left); kerb stones run just outside it
            sweep(g, [(0, ROAD_Z - .06), (0, -.022), (.022, 0), (w, 0), (w, -.05)], u, 'kerb'); g_add(g, 'kerb', q)
            g = G(); n = int(q.L / .915)
            for i in range(n): box(g, i * .915 - .003, i * .915 + .003, -.0015, w, ROAD_Z, .0008, 'black')
            g_add(g, 'kerbjoint', q)

def line(g, a, b, w, z, mat, dash=None):
    a, b = np.array(a, float), np.array(b, float); L = np.hypot(*(b - a)); t = (b - a) / L; n = np.array([-t[1], t[0]]) * w / 2; s = 0; on, off = dash or (L, 1)
    while s < L: e = min(L, s + on); p, q = a + t * s, a + t * e; quad(g, [[*(p - n), z], [*(q - n), z], [*(q + n), z], [*(p + n), z]], mat); s += on + off
def offline(g, ls, d, w, z, mat, dash=None):
    o = ls.offset_curve(d)
    for l in getattr(o, 'geoms', [o]):
        if l.is_empty or l.length < 1: continue
        s, (on, off) = 0, dash or (l.length, 1)
        while s < l.length:
            e = min(l.length, s + on); seg = shapely.ops.substring(l, s, e)
            if seg.length > .05: poly(g, seg.buffer(w / 2, cap_style='flat'), z, mat)
            s += on + off

def offline_mid(L, R):
    """Dashed marking midway between opposing Regent Street lanes."""
    out = []
    for a in L:
        for s in np.arange(0, a.length, 6):
            p = np.array(a.interpolate(s).coords[0]); q = np.array(a.interpolate(min(a.length, s + 2)).coords[0]); t = q - p; k = np.hypot(*t)
            if k < 1: continue
            n = np.array([-t[1], t[0]]) / k; l = LineString([p + n * 3.3, q + n * 3.3]).buffer(.05, cap_style='flat')
            if R.buffer(-2.5).contains(l) and all(l.distance(o) > .8 for o in L) and all(l.distance(o) > 1.5 for o in out): out.append(l)
    return MultiPolygon(out)
def street(C, area, holes=None, circus=True):
    g = G(); road = carriageway(C, area); isl = []
    for a, b, w in ISLANDS if circus else (): isl.append(LineString([a, b]).buffer(w / 2, cap_style='round'))
    isl = unary_union(isl).intersection(road.buffer(-1.2)); R = road.difference(isl)
    poly(g, R.buffer(.02), ROAD_Z, 'asphalt'); K = R.buffer(.3, join_style='round'); pav = area.difference(K).buffer(.004); poly(g, pav.difference(holes) if holes is not None else pav, 0, 'paving')
    C.raw(g, 'ground', lambda V: V); add = lambda g_, n, q: C.raw(g_, n, q); kerbs(add, R)
    m = G(); z = ROAD_Z + .004
    # studded crossings: lines joining refuges; the 2009 scheme marks routes with studs, not zebra bars
    X = [] if not circus else [((-18.9, 15.4), (-4.2, 18.0)), ((-19.3, 18.3), (-4.9, 21.2)), ((-13.2, -12.2), (1.9, -8.9)), ((-14.6, -8.8), (1.0, -5.4)), ((3.6, 14.4), (6.3, 1.6)), ((.8, 13.6), (3.4, 1.5)), ((-22.0, -2.1), (-24.5, 9.4)), ((-25.6, -3.2), (-28.1, 8.3)),
         ((-18.5, -6.6), (.3, 13.2)), ((-20.8, -4.2), (-2.2, 15.4)), ((-20.7, 11.6), (1.6, -3.6)), ((-18.5, 14.4), (3.6, -.6))]
    if X:                                                      # buff anti-skid surfacing between each pair of stud lines, edged by dark bands
        buff = unary_union([Polygon([a, b, d, c]).convex_hull.buffer(.18, join_style='mitre') for (a, b), (c, d) in zip(X[::2], X[1::2])]).intersection(R); band = unary_union([LineString(e).buffer(.17, cap_style='flat') for e in X]).intersection(R)
        poly(m, buff.difference(band), ROAD_Z + .0025, 'buff'); poly(m, band, ROAD_Z + .003, 'asphalt_patch')
    for a, b in X:
        a, b = np.array(a), np.array(b); L = np.hypot(*(b - a)); n = int(L / .52)
        for i in range(n + 1):
            q = a + (b - a) * i / n
            if R.contains(Point(q)): lathe(m, [(.055, 0), (.055, .006), (.035, .012), (0, .013)], 10, 'steel', (*q, ROAD_Z))
    RS = [shape(r['geometry']) for r, _ in C.roads if r.get('name') == 'Regent Street' and r['class'] == 'primary']
    # stop lines and approach markings
    for a, b in () if not circus else (((-12.0, 23.0), (-6.0, 24.2)), ((-13.9, -14.0), (-7.4, -12.6)), ((8.2, 2.3), (6.9, 7.3)), ((-29.9, 9.0), (-28.9, 4.0))): line(m, a, b, .3, z, 'paint')
    for a, b, dash in () if not circus else (((-13.4, 30.5), (-26.5, 86), None), ((-3.4, -21.5), (13.6, -90), None), ((16.8, 11.2), (118, 35.5), None), ((-36.5, -1.2), (-150, -28.5), None), ((-10.2, 24.0), (-17.0, 52), (2, 4)), ((-9.4, -13.8), (-4.0, -40), (2, 4))): line(m, a, b, .1, z, 'paint', dash)
    rnd = random.Random(3)
    cx, cy = area.centroid.coords[0]
    if not circus:                                             # centre line follows the curve
        L_ = [g_ for r, g_ in C.roads if r.get('name') == 'Regent Street' and r['class'] == 'primary' and g_.intersects(area)]
        poly(m, offline_mid(L_, R), z, 'paint')
        import vehicles as V_
        for l in L_:                                           # contraflow-side bus lane up the curve, as photographed from Piccadilly Circus
            q = np.array(l.coords)[:, :2]; hd = q[-1] - q[0]
            if hd[0] > 0 or l.length < 25: continue
            k = 1.75 if True else 0; lane = shapely.ops.substring(l.offset_curve(k), 6, l.length - 6)
            if lane.geom_type != 'LineString': continue
            poly(m, lane.buffer(1.42, cap_style='flat').intersection(R.buffer(-.55)), z - .002, 'buslane'); offline(m, LineString(lane.coords), -1.55, .22, z, 'paint')
            for t_ in np.arange(9, lane.length - 6, 34):
                a_, b_ = np.array(lane.interpolate(t_).coords[0]), np.array(lane.interpolate(t_ + 1).coords[0]); d_ = b_ - a_
                for i, w_ in enumerate(('LANE', 'BUS')): c_ = a_ + d_ * i * 2.6; V_.text(w_, .82, 'paint', [[d_[1], d_[0] * 2.4, 0, c_[0]], [-d_[0], d_[1] * 2.4, 0, c_[1]], [0, 0, 1, z - .001], [0, 0, 0, 1]], C.col)
        for l in [g_ for r, g_ in C.roads if r.get('name') == 'Oxford Street' and g_.intersects(area)]:
            offline(m, LineString(np.array(l.coords)[:, :2]), 0, .1, z, 'paint', (3, 3))
    for _ in range(46 if circus else 90):                      # covers, gullies and utility reinstatements
        x, y = cx + rnd.uniform(-75, 75), cy + rnd.uniform(-85, 85); P = Point(x, y)
        if not R.buffer(-1).contains(P): continue
        k = rnd.random(); a = math.radians(13.5); c, s_ = math.cos(a), math.sin(a); w, h = (.6, .6) if k < .35 else (.9, .6) if k < .55 else (rnd.uniform(1.2, 5), rnd.uniform(.7, 1.3)); mt = 'iron' if k < .55 else 'asphalt_patch'
        quad(m, [[x + u * c - v * s_, y + u * s_ + v * c, ROAD_Z + (.0052 if mt == 'iron' else .0012)] for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))], mt)
    import vehicles
    for x, y, a, tx in () if not circus else ((-4.9, 16.0, 193, 'LOOK RIGHT'), (.2, -4.4, 193, 'LOOK LEFT'), (-19.4, 12.6, 13, 'LOOK LEFT'), (-14.6, -7.0, 13, 'LOOK RIGHT'), (3.2, 12.9, 283, 'LOOK LEFT'), (4.2, 3.6, 103, 'LOOK RIGHT'), (-23.6, -1.0, 103, 'LOOK LEFT'), (-25.8, 7.6, 283, 'LOOK RIGHT')):
        a = math.radians(a - 90); c, s_ = math.cos(a), math.sin(a)
        for k in range(24):                                    # slide into the carriageway until both lines clear the kerb
            q = Polygon([(x + c * u - s_ * v, y + s_ * u + c * v) for u, v in ((-1.0, -.62), (1.0, -.62), (1.0, .42), (-1.0, .42))])
            if R.buffer(-.55).contains(q): break
            x, y = x - s_ * .1, y + c * .1
        else: print('marking still on the kerb', tx, round(x, 1), round(y, 1))
        for i, w in enumerate(tx.split()): vehicles.text(w, .42, 'paint', [[c, -s_, 0, x + s_ * i * .45], [s_, c, 0, y - c * i * .45], [0, 0, 1, z + .002], [0, 0, 0, 1]], C.col)
    C.raw(m, 'marks', lambda V: V); m = G()
    core = Point(-5, 4).buffer(24 if circus else .1)
    b = R.buffer(-.28).boundary.difference(core)                 # double yellow lines hug the kerb
    for off, in ((.0,), (.17,)):
        l = R.buffer(-.28 - off).boundary.difference(core).intersection(area.buffer(-1)); poly(m, l.buffer(.04, cap_style='flat'), z, 'paint_yellow')
    C.raw(m, 'yellow', lambda V: V); C.road = R; C.island = isl; return R

# ---------------------------------------------------------------- furniture (local: +y faces the carriageway)
@lru_cache(None)
def lamp_regent():
    """Cast lamp standard with fluted shaft and twin lanterns."""
    g = G(); m = 'black'; box(g, -.27, .27, -.27, .27, 0, .16, m); box(g, -.23, .23, -.23, .23, .16, .95, m); box(g, -.27, .27, -.27, .27, .95, 1.05, m)
    lathe(g, [(.2, 1.05), (.22, 1.12), (.15, 1.25), (.13, 1.5), (.15, 1.56), (.11, 1.64)], 24, m); lathe(g, [(.1, 1.64), (.085, 4.0), (.07, 6.4)], 96, m, flute=.008); lathe(g, [(.07, 6.4), (.12, 6.46), (.12, 6.55), (.06, 6.65), (.05, 7.3), (.09, 7.36), (.03, 7.5), (.045, 7.6), (0, 7.75)], 20, m)
    for q in (-1, 1):
        t = np.linspace(0, 1, 16); tube(g, [(q * (.06 + .85 * a), 0, 6.55 + .55 * math.sin(a * math.pi * .62)) for a in t], .026, m); th = np.linspace(0, 4 * math.pi, 40); tube(g, [(q * (.34 + .16 * (1 - x / 14) * math.cos(x)), 0, 6.72 + .16 * (1 - x / 14) * math.sin(x)) for x in th], .012, m, 6)
        x = q * .91; lathe(g, [(.03, 7.08), (.05, 6.98), (.2, 6.86), (.24, 6.8)], 20, m, (x, 0, 0)); lathe(g, [(.21, 6.8), (.23, 6.6), (.17, 6.38), (.05, 6.28), (0, 6.27)], 20, 'opal', (x, 0, 0)); lathe(g, [(.05, 6.3), (.03, 6.2), (0, 6.15)], 12, m, (x, 0, 0))
    lathe(g, [(.05, 7.6), (.17, 7.7), (.23, 7.92), (.21, 8.12)], 20, 'opal'); lathe(g, [(.24, 8.12), (.2, 8.2), (.05, 8.32), (.03, 8.42), (.05, 8.47), (0, 8.55)], 20, m)
    return g
@lru_cache(None)
def signal():
    g = G(); m = 'black'; lathe(g, [(.06, 0), (.057, 3.35), (0, 3.4)], 16, m); lathe(g, [(.085, 0), (.085, .5), (.06, .54)], 16, m)
    box(g, -.17, .17, .07, .1, 2.05, 3.3, m); cbox(g, -.12, .12, .06, .26, 2.15, 3.2, m)
    for z, k in ((3.0, 'sig_red'), (2.68, 'black'), (2.36, 'black')):
        t = np.linspace(0, 2 * math.pi, 21)[:-1]; g.add([[.093 * math.cos(a), .272, z + .093 * math.sin(a)] for a in t] + [[0, .28, z]], [[i, (i + 1) % 20, 20] for i in range(20)], k if k != 'black' else 'lens')
        h = np.linspace(-.25, math.pi + .25, 13)
        for a, b in zip(h, h[1:]): quad(g, [[.11 * math.cos(a), .26, z + .11 * math.sin(a)], [.11 * math.cos(b), .26, z + .11 * math.sin(b)], [.11 * math.cos(b), .26 + .16 * max(.3, math.sin(b)), z + .11 * math.sin(b)], [.11 * math.cos(a), .26 + .16 * max(.3, math.sin(a)), z + .11 * math.sin(a)]], m)
    cbox(g, -.09, .09, -.2, -.06, .95, 1.22, m); return g
@lru_cache(None)
def bin_(): g = G(); cbox(g, -.3, .3, -.3, .3, .05, 1.05, 'black'); cbox(g, -.34, .34, -.34, .34, 1.05, 1.13, 'steel'); box(g, -.22, .22, .29, .305, .72, .92, 'lens'); return g
@lru_cache(None)
def bollard(): g = G(); lathe(g, [(.1, 0), (.1, .12), (.075, .16), (.065, .8), (.085, .83), (.085, .88), (.06, .9), (.07, .97), (.04, 1.03), (0, 1.05)], 20, 'black'); return g
@lru_cache(None)
def phonebox():
    """K6 kiosk."""
    g = G(); r = 'paint_red'; w = .45; cbox(g, -w, w, -w, w, 0, .1, 'black'); [box(g, a, b, c, d, .1, 2.12, r) for a, b, c, d in ((-w, -w + .09, -w, -w + .09), (w - .09, w, -w, -w + .09), (-w, -w + .09, w - .09, w), (w - .09, w, w - .09, w))]
    cbox(g, -w - .02, w + .02, -w - .02, w + .02, 2.12, 2.36, r); box(g, -.33, .33, w + .02, w + .03, 2.17, 2.31, 'signwhite')
    for k in range(5): a = .02 + w - k * k * .02; box(g, -a, a, -a, a, 2.36 + k * .045, 2.405 + k * .045, r)
    for sx, sy in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        f = lambda u, d, z: (u, d, z) if sx == 0 and sy == 1 else (-u, -d, z) if sy == -1 else (d * sx, -u * sx, z)
        q = G(); box(q, -.36, .36, w - .05, w, .1, .42, r); panel(q, -.36, .36, .42, 2.12, w - .03, 'glass'); [box(q, -.36, .36, w - .05, w - .01, .42 + 1.7 * i / 8 - .014, .42 + 1.7 * i / 8 + .014, r) for i in range(9)]; [box(q, x - .014, x + .014, w - .05, w - .01, .42, 2.12, r) for x in (-.24, .24)]
        V = np.concatenate(q.V); g.V.append(np.array([f(*v) for v in V])); F_ = np.concatenate(q.F); g.F.append(np.where(F_ >= 0, F_ + g.n, -1)); g.M += q.M; g.S += q.S; g.n += len(V)
    return g
@lru_cache(None)
def postbox(): g = G(); lathe(g, [(.24, 0), (.24, .18)], 28, 'black'); lathe(g, [(.225, .18), (.225, 1.32), (.26, 1.34), (.27, 1.4), (.25, 1.46), (.12, 1.53), (0, 1.55)], 28, 'paint_red'); box(g, -.13, .13, .2, .24, 1.12, 1.17, 'lens'); box(g, -.09, .09, .21, .235, .75, 1.0, 'white'); return g
@lru_cache(None)
def bench(): g = G(); [box(g, -.95, .95, -.27 + i * .11, -.18 + i * .11, .43, .47, 'timber') for i in range(5)]; [cbox(g, x - .05, x + .05, -.28, .28, 0, .43, 'granite_grey') for x in (-.75, .75)]; return g
def roundel(g, u, d, z, r=.42):
    for dd, s in ((d + .035, 1), (d - .035, -1)):
        t = np.linspace(0, 2 * math.pi, 41); [quad(g, [[u + r * math.cos(a), dd, z + r * math.sin(a)], [u + r * math.cos(b), dd, z + r * math.sin(b)], [u + r * .7 * math.cos(b), dd, z + r * .7 * math.sin(b)], [u + r * .7 * math.cos(a), dd, z + r * .7 * math.sin(a)]], 'signred') for a, b in zip(t, t[1:])]
        panel(g, u - r * 1.25, u + r * 1.25, z - r * .2, z + r * .2, dd + .012 * s, 'signblue')
        g.add([[u + r * .7 * math.cos(a), dd - .005 * s, z + r * .7 * math.sin(a)] for a in t[:-1]] + [[u, dd - .005 * s, z]], [[i, (i + 1) % 40, 40] for i in range(40)], 'signwhite')
    box(g, u - r * 1.27, u + r * 1.27, d - .03, d + .03, z - r * .22, z + r * .22, 'white')
@lru_cache(None)
def subway(L=7.0, w=2.6):
    """Pavement stair to the ticket hall: stone kerb, bronze-capped railings, descending steps, sign totem."""
    g = G(); h = w / 2; st = 'granite_grey'
    for q in (-1, 1): cbox(g, q * h - .11, q * h + .11, -L, 0, 0, .28, st); [box(g, q * h - .012, q * h + .012, -L + i * .125 - .012, -L + i * .125 + .012, .28, 1.12, 'black') for i in range(int(L / .125) + 1)]; box(g, q * h - .035, q * h + .035, -L, 0, 1.12, 1.17, 'bronze')
    cbox(g, -h, h, -L - .11, -L + .11, 0, .28, st); [box(g, -h + i * .125 - .012, -h + i * .125 + .012, -L - .012, -L + .012, .28, 1.12, 'black') for i in range(int(w / .125) + 1)]; box(g, -h, h, -L - .035, -L + .035, 1.12, 1.17, 'bronze')
    n = 20
    for i in range(n): box(g, -h + .11, h - .11, -L + .15 + (n - 1 - i) * (L - .3) / n, -L + .15 + (n - i) * (L - .3) / n, -.155 * i - .4, -.155 * (i + 1) + .155 - .01, st)
    for q in (-1, 1): quad(g, [[q * (h - .1), -L, -3.2], [q * (h - .1), 0, -3.2], [q * (h - .1), 0, 0], [q * (h - .1), -L, 0]], 'white')
    quad(g, [[-h, -L + .1, -3.2], [h, -L + .1, -3.2], [h, -L + .1, 0], [-h, -L + .1, 0]], 'white'); box(g, -h + .3, h - .3, -L + .3, -L + .5, -.75, -.7, 'lamp')
    for q in (-1, 1):                                          # stone piers, posts with lanterns, and the name beam between them
        x = q * (h + .06); cbox(g, x - .3, x + .3, -.3, .3, 0, 1.0, 'stone_plain', .03); cbox(g, x - .36, x + .36, -.36, .36, 1.0, 1.16, 'stone_plain', .03); cbox(g, x - .34, x + .34, -.34, .34, 0, .22, 'stone_plain', .03)
        lathe(g, [(.12, 1.16), (.12, 1.24), (.075, 1.3), (.065, 3.3), (.1, 3.34), (.16, 3.42), (.16, 3.46)], 16, 'black', (x, 0, 0)); lathe(g, [(.12, 3.46), (.135, 3.9)], 16, 'opal', (x, 0, 0)); lathe(g, [(.18, 3.9), (.16, 3.95), (.09, 4.08), (.05, 4.12), (.08, 4.2), (.03, 4.28), (0, 4.3)], 16, 'black', (x, 0, 0))
    box(g, -h, h, -.07, .07, 2.86, 3.24, 'black'); box(g, -h + .06, h - .06, -.078, .078, 2.90, 3.20, 'signblue')
    lathe(g, [(.045, 0), (.04, 3.3), (0, 3.35)], 14, 'black', (h + 1.0, .5, 0)); roundel(g, h + 1.0, .5, 3.0, .34); return g
