"""Assemble buildings on their real footprints."""
import json, math, os, random
import numpy as np, bpy, mapbox_earcut as earcut
from shapely.geometry import shape, Point, Polygon, LineString, box as sbox
from shapely.strtree import STRtree
import shapely
from geom import *; from orders import *; import facades as F, blend
GEO = os.path.join(blend.ROOT, 'geo')
load = lambda n: json.load(open(f'{GEO}/{n}.json'))

snap = lambda w: max(1.6, round(w / .3) * .3)            # quantised bay widths; the instance is stretched < 3%
class City:
    def __init__(s, center=(0, 0), radius=230):
        s.C, s.R = center, radius; s.B = []
        for r in load('building'):
            for i, g in enumerate(getattr(shape(r['geometry']), 'geoms', [shape(r['geometry'])])):
                if g.geom_type == 'Polygon' and g.area > 25: s.B.append({**r, 'g': shapely.geometry.polygon.orient(g), 'id': r['id'][:13] + (f'#{i}' if i else '')})
        s.tree = STRtree([b['g'] for b in s.B]); s.by = {b['id']: b for b in s.B}
        s.roads = [(r, shape(r['geometry'])) for r in load('segment') if r['subtype'] == 'road' and r.get('class') in ('primary', 'secondary', 'tertiary', 'unclassified', 'residential', 'living_street', 'pedestrian', 'service')]
        s.rt = STRtree([g for _, g in s.roads]); s.meshes = {}; s.inst = 0; s.col = bpy.data.collections.new('city'); bpy.context.scene.collection.children.link(s.col)
    def covered(s, p, me): return any(s.B[i] is not me for i in s.tree.query(Point(p), 'intersects'))
    def street(s, p, n):
        """Nearest named road in front of a facade point, or None if it faces a yard."""
        best = None
        for i in s.rt.query(Point(p).buffer(26)):
            r, g = s.roads[i]; q = np.array(g.interpolate(g.project(Point(p))).coords[0])[:2]; v = q - p; d = np.hypot(*v)
            if d < 26 and v @ n > .35 * d and (best is None or d < best[0]):
                l = LineString([p + n * .4, q])
                if not any(l.intersection(s.B[j]['g']).length > 1 for j in s.tree.query(l)): best = (d, r.get('name') or '', r['class'])
        return best
    def mesh(s, key, fn):
        if key not in s.meshes: s.meshes[key] = blend.to_mesh(fn(), str(key)[:60])
        return s.meshes[key]
    def put(s, key, fn, p, t, n, z=0, sx=1.0): s.inst += 1; return blend.link(s.mesh(key, fn), m=blend.frame_matrix(p, np.asarray(t) * sx, n, z), col=s.col)
    def raw(s, g, name, path=None): return blend.link(blend.to_mesh(g, name, path), col=s.col)

    def outline(s, b, arcs=(), curve=False):
        """Simplified CCW outline; `arcs` = [(start,mid,end)] plan points replaced by true curves."""
        P = np.array(b['g'].exterior.coords)[:-1, :2]; tags = {}
        for a, m, e in arcs:
            i, j = [int(np.argmin(((P - q) ** 2).sum(1))) for q in (a, e)]; i, j = (j, i) if (j - i) % len(P) > len(P) / 2 else (i, j); c, o, r = arc_pts(P[i], m, P[j]); P = np.roll(P, -i, 0); j = (j - i) % len(P); P = np.r_[c, P[j + 1:]]; tags[tuple(c[0].round(3))] = c
        if curve:                                              # gently turning frontage -> one smooth spline
            from scipy.interpolate import CubicSpline
            Pp = [P[0]]
            for q in P[1:]:
                if np.hypot(*(q - Pp[-1])) > 1.2: Pp.append(q)
            P = np.array(Pp); n = len(P); e = np.roll(P, -1, 0) - P; l = np.hypot(*e.T); a = np.arctan2(e[:, 1], e[:, 0]); turn = np.abs((a - np.roll(a, 1) + np.pi) % (2 * np.pi) - np.pi)
            soft = [turn[i] < math.radians(17) and l[i] > 3.5 and l[i - 1] > 3.5 for i in range(n)]; best = None
            for i in range(n):
                k = 0
                while k < n and soft[(i + k) % n]: k += 1
                if k and (best is None or k > best[1]): best = (i, k)
            if best:
                i, k = best; idx = [(i - 1 + m) % n for m in range(k + 2)]; Q_ = P[idx]; u = np.r_[0, np.cumsum(np.hypot(*np.diff(Q_, axis=0).T))]; c = CubicSpline(u, Q_, bc_type='natural')(np.linspace(0, u[-1], int(u[-1] / .8) + 2)); P = np.r_[c, P[[(idx[-1] + 1 + m) % n for m in range(n - k - 2)]].reshape(-1, 2)]; tags[tuple(c[0].round(3))] = c
        keep = []; fixed = {tuple(q.round(3)) for c in tags.values() for q in c}
        for i in range(len(P)):
            a, q, e = P[i - 1], P[i], P[(i + 1) % len(P)]; u, v = q - a, e - q; x = u[0] * v[1] - u[1] * v[0]; dv = abs(math.atan2(x, u @ v))
            if tuple(q.round(3)) in fixed or (dv > .035 and np.hypot(*u) > .25): keep.append(q)
        return np.array(keep), fixed

    def build(s, b, style, floors=None, arcs=(), roof=None, edge_style=None, seed=None, curve=False):
        rnd = random.Random(seed if seed is not None else b['id']); P, arcset = s.outline(b, arcs, curve); n = len(P)
        path = Path(P, closed=True); kinds = []
        for i in range(n):
            m = P[i] + path.t[i] * path.l[i] / 2; o = path.n[i]
            if sum(s.covered(P[i] + path.t[i] * path.l[i] * f + o * .9, b) for f in (.15, .5, .85)) >= 2: kinds.append(('party', ''))
            else: st = s.street(m, o); kinds.append(('street', st[1]) if st and (st[2] != 'service' or st[0] < 9) else ('back', ''))
        for i in range(n):                                     # short returns follow their neighbours
            if path.l[i] < 3.2 and kinds[i][0] == 'back' and 'street' in (kinds[i - 1][0], kinds[(i + 1) % n][0]): kinds[i] = ('street', '')
        isarc = [tuple(P[i].round(3)) in arcset and tuple(P[(i + 1) % n].round(3)) in arcset for i in range(n)]
        d = F.STYLES.get(style)
        if style == 'tanner': H = F.T['par']; roofk = 3; key = None
        elif style == 'quadrant': H = Q['par']; roofk = 2; key = None
        elif style == 'selfridges': H = SF['par']; roofk = 4; key = None
        else:
            q = dict(d); w0 = q.pop('w'); roofk = q.pop('roof'); fl = list(q['floors'])
            if floors: k = max(1, min(floors, 9) - 1); fl = (fl + [fl[-1]] * 9)[:k]
            j = rnd.choice((0, .2)); q['floors'] = tuple(round(x + (j if i == 0 else 0), 2) for i, x in enumerate(fl)); q['shop'] = round(q['shop'] + rnd.choice((-.2, .1)), 2); key = tuple(sorted(q.items())); H = F.commercial_top(key) + (2.4 if q.get('cor') else 1.1)
        roofk = roof if roof is not None else roofk; b['H'], b['kinds'], b['path'] = H, kinds, path
        # bays
        i = 0
        while i < n:
            k, st = kinds[i]; L = path.l[i]; t, o = path.t[i], path.n[i]
            if isarc[i]:
                j = i
                while j < n and isarc[j]: j += 1
                s.arc(path, path.u[i], path.u[j], style, rnd); i = j; continue
            if k == 'street':
                es = (edge_style or {}).get(st, style)
                if L < 2.2: s.pier(path, i, H, es, key)
                else: s.run(P[i], t, o, L, es, key, w0 if es not in ('tanner', 'quadrant', 'selfridges') else None, rnd, H)
            else: s.back(P[i], t, o, L, H, k, rnd)
            i += 1
        s.trim(path, kinds, style, key, H); s.roof(b, path, kinds, H, roofk, style, rnd)

    NAMES = ['HANOVER & SONS', 'ARGYLL HOUSE', 'MARLBOROUGH', 'CAVENDISH', 'THE LINEN COMPANY', 'PRINCES & CO', 'HAREWOOD', 'MADDOX TAILORING', 'CONDUIT', 'KINGLY', 'MARGARET & BELL', 'BEAK STREET BOOKS', 'FOUBERTS', 'GREAT CASTLE COFFEE', 'WINSLEY', 'NEWBURGH']
    def sign(s, p, t, o, z, size, name, d=.1, mat='signcream'):
        import vehicles; q = np.asarray(p) + np.asarray(o) * d; s.inst += 1
        vehicles.text(name, size, mat, [[t[0], 0, o[0], q[0]], [t[1], 0, o[1], q[1]], [0, 1, 0, z], [0, 0, 0, 1]], s.col)
    def run(s, p, t, o, L, style, key, w0, rnd, H):
        if style == 'selfridges':
            pv = 6.4; m = L - 2 * pv; c = max(1, round(m / 6.9)); w = round(m / c, 3)
            for u in (pv / 2, L - pv / 2): s.put(('sfe', pv), lambda: selfridges_bay(pv, 2, end=True), p + t * u, t, o)
            for i in range(c): v = rnd.randrange(8); e = L > 50 and i == c // 2; la = i == c - 1; s.put(('sf', w, v, la, e), lambda: selfridges_bay(w, v, la, e), p + t * (pv + w * (i + .5)), t, o)
            return
        if L > 9 and math.hypot(*(np.asarray(p) + t * L / 2 - s.C)) < 130:
            z = F.T['shop'] + .55 if style == 'tanner' else 5.0 if style == 'quadrant' else dict(key)['shop'] + .36
            if style != 'quadrant':
                k = max(1, round(L / 24)); bays = max(1, round(L / w0)) if w0 else None
                for i in range(k): s.sign(p + t * (L * (i + .5) / k), t, o, z, .40, rnd.choice(s.NAMES), .05 if style == 'tanner' else .09, rnd.choice(('signcream', 'gold', 'signwhite')))
        if style == 'tanner':
            pv = 5.4; pav = int(L > 20); m = L - (2 * pv if pav else 0); c = max(1, round(m / 6.3)); w = round(m / c, 3); u = 0; seq = [('p', pv)] * pav + [('b', w)] * c + [('p', pv)] * pav
            for a, x in seq:
                v = rnd.randrange(8); q = p + t * (u + x / 2)
                if a == 'p': s.put(('tp', x, v), lambda: F.tanner_pavilion(x, v), q, t, o)
                else: s.put(('tb', x, v), lambda: F.tanner_bay(x, v), q, t, o)
                u += x
            return
        if style == 'quadrant':
            c = max(1, round(L / 5.3)); r = L / c; w = snap(r)
            for i in range(c): v = rnd.randrange(8); s.put(('q', w, v), lambda: quadrant_bay(w, v), p + t * r * (i + .5), t, o, sx=r / w)
            return
        c = max(1, round(L / w0)); r = L / c; w = snap(r)
        for i in range(c): v = rnd.randrange(8); s.put((key, w, v), lambda: F.commercial_bay(w, v, key), p + t * r * (i + .5), t, o, sx=r / w)
    def arc(s, path, u0, u1, style, rnd, w0=5.5):
        c = max(1, round((u1 - u0) / w0)); w = (u1 - u0) / c
        for i in range(c):
            g = F.tanner_bay(round(w, 3), rnd.randrange(8), True, i == c - 1) if style == 'tanner' else quadrant_bay(round(w, 3), rnd.randrange(8)); m = u0 + w * (i + .5); s.raw(g, 'arcbay', lambda V: path(V + [m, 0, 0]))
    def pier(s, path, i, H, style, key):
        g = G(); a, b = path.u[i], path.u[i + 1]; F.rusticated(g, a, b, .8, H - 1.2, .06, 'stone_plain' if style in ('tanner', 'quadrant', 'selfridges', 'regent', 'portland') else dict(key)['mat']); box(g, a, b, -.5, .1, 0, .8, 'granite'); box(g, a, b, -.4, .05, H - 1.2, H, 'stone_plain'); s.raw(g, 'pier', path)
    def back(s, p, t, o, L, H, kind, rnd):
        g = G(); m = rnd.choice(('brick_yellow', 'brick_yellow', 'brick', 'render')); ho = []
        if kind == 'back' and L > 3: c = int(L / 2.9); w = L / c; ho = [(w * (i + .32), w * (i + .68), z, z + 1.8) for i in range(c) for z in np.arange(1.2, H - 3, 3.5)]
        wall(g, 0, L, 0, H, ho, m, .14)
        for a, b, z0, z1 in ho: framed_window(g, a, b, z0, z1, -.09, (1, 1), (1,), 'white', .05, .03, .06, True); panel(g, a, b, z0, z1, -.4, 'room')
        blend.link(blend.to_mesh(g, 'back'), m=blend.frame_matrix(p, t, o), col=s.col)
    def chains(s, path, kinds):
        n = len(kinds); f = [k[0] == 'street' for k in kinds]
        if all(f): return [(0, n, True)]
        if not any(f): return []
        st = next(i for i in range(n) if f[i] and not f[i - 1]); out = []; i = 0
        while i < n:
            if f[(st + i) % n]:
                j = i
                while j < n and f[(st + j) % n]: j += 1
                out.append((st + i, st + j, False)); i = j
            else: i += 1
        return out
    def trim(s, path, kinds, style, key, H):
        """Cornices and string courses swept along every continuous frontage."""
        n = len(kinds)
        for a, b, whole in s.chains(path, kinds):
            pts = np.array([path.p[i % n] for i in range(a, b + (0 if whole else 1))]); q = Path(pts, closed=whole); u = q.stations(); g = G(); m = 'stone'
            if style == 'tanner':
                T = F.T; sweep(g, STRING(T['g1'] - .32, .36, .42), u, m); sweep(g, STRING(T['f1'] - .3, .42, .55), u, m); sweep(g, [(-.5, T['col']), (.12, T['col']), (.12, T['col'] + .28), (.16, T['col'] + .3), (.16, T['col'] + .58), (.24, T['col'] + .66), (.24, T['col'] + .72), (.1, T['col'] + .74), (.1, T['col'] + 1.2), (.0, T['col'] + 1.22)], u, m)
                sweep(g, CORNICE(T['ent'] - 1.0, 1.0, 1.15), u, m); sweep(g, [(-.3, T['ent'] - .02), (1.17, T['ent'] - .02), (1.17, T['ent'] + .02), (-.3, T['ent'] + .08)], u, 'lead')
            elif style == 'quadrant': quadrant_trim(g, u)
            elif style == 'selfridges': selfridges_trim(g, u)
            else:
                d = dict(key); m = d.get('trim', d['mat']); top = F.commercial_top(key)
                if d.get('cor'): sweep(g, CORNICE(top + .55, .85, .8), u, m); sweep(g, STRING(d['shop'] + .85 + d['floors'][0] - .12, .2, .16), u, m); sweep(g, [(-.3, top + 1.4), (.82, top + 1.4), (.82, top + 1.43), (-.3, top + 1.47)], u, 'lead')
            w = {'tanner': .1, 'quadrant': .235}.get(style, .1); mt = 'stone_plain' if style in ('tanner', 'quadrant', 'selfridges') else dict(key)['mat']
            for x in range(1, len(q.l)) if not whole else range(len(q.l)):   # solid quoins close every convex corner
                c = q.t[x - 1][0] * q.t[x][1] - q.t[x - 1][1] * q.t[x][0]
                if c > .3 and q.l[x] > .5 and q.l[x - 1] > .5:
                    for z0, z1, dd in ((0, .8, w + .03), (.8, (Q['arch'] + .15) if style == 'quadrant' else H - 2.6, w)) + (((Q['arch'] + .15, Q['f1'] - .3, .2), (Q['f1'], Q['top'], .015)) if style == 'quadrant' else ()):
                        k = G(); r_ = min(.3, q.l[x] * .4, q.l[x - 1] * .4); st_ = [q.u[x] - r_, q.u[x], q.u[x] + r_] if x else [0, r_]
                        n_c = max(1, round((z1 - z0) / .45)); hh = (z1 - z0) / n_c
                        for m_ in range(n_c): sweep(k, [(-.3, z0 + m_ * hh + .015), (dd, z0 + m_ * hh + .015), (dd, z0 + (m_ + 1) * hh - .015), (-.3, z0 + (m_ + 1) * hh - .015)], st_, 'granite' if z0 == 0 else mt)
                        s.raw(k, 'quoin', q)
            if g.n: s.raw(g, 'trim', q)
    def roof(s, b, path, kinds, H, kind, style, rnd):
        """kind 0 flat, 1 single mansard, 2 tall mansard, 3 double attic."""
        full, fk = path, kinds; ring = roof_ring(path.p, 3.4) if kind else path.p
        path = Path(ring, closed=True); kinds = []
        for i in range(len(ring)):                             # simplified edges inherit the frontage they came from
            m = ring[i] + path.t[i] * path.l[i] / 2; q = [LineString([full.q[j], full.q[j + 1]]).distance(Point(m)) + 3 * (1 - full.t[j] @ path.t[i]) for j in range(len(fk))]; kinds.append(fk[int(np.argmin(q))])
        n = len(kinds); base = H - (1.0 if kind else .9); rise = {0: 0, 1: 2.7, 2: 3.6, 3: 6.4, 4: 3.4}[kind]; run_ = {0: 0, 1: 1.0, 2: 1.4, 3: 2.6, 4: .25}[kind]; att = kind == 4; si = 3.2 if att else 1.0
        def inset(e):
            out = []
            for i in range(n):
                n1, n2 = path.n[i - 1], path.n[i]; o1, o2 = -e[i - 1], -e[i]; A = np.array([n1, n2])
                x = np.linalg.solve(A, [o1, o2]) if abs(np.linalg.det(A)) > .12 else (n1 + n2) / 2 * (o1 + o2) / 2
                l = np.hypot(*x); x = x * min(1, 7 / max(l, 1e-6)); out.append(path.p[i] + x)
            return np.array(out)
        st = [k[0] == 'street' for k in kinds]; a = inset([si if q else .3 for q in st]); c = inset([si + run_ if q else .3 for q in st])
        if kind and (not Polygon(c).is_valid or Polygon(c).area < .35 * b['g'].area): return s.roof(b, path, kinds, H, 0, style, rnd)
        g = G(); zt = base + rise
        if kind:
            for i in range(n):
                j = (i + 1) % n; L = path.l[i]; w = G(); e = np.array([[*a[i], base], [*a[j], base], [*c[j], zt], [*c[i], zt]]); t3 = np.r_[path.t[i], 0]
                quad(w, e, ('stone' if att else 'slate') if st[i] else 'brick_yellow'); me = blend.to_mesh(w, 'mansard', lambda V: V)
                me.uv_layers[0].data.foreach_set('uv', np.c_[(e - e[0]) @ t3, np.r_[0, 0, 1, 1] * math.hypot(rise, run_)].astype('f').ravel()); blend.link(me, col=s.col)
                if st[i] and L > 3 and not att:
                    dw = 1.75 if kind == 3 else 1.6; m = max(1, round(L / (3.15 if kind == 3 else 2.9)))
                    for r in range(2 if kind == 3 else 1):
                        z = base + (.55 if r == 0 else 3.55); ins = 1.0 + run_ * (z - base) / rise; hh = 2.0 if r == 0 else 1.45; mm = m if r == 0 else max(1, m - 1)
                        for x in range(mm): s.put(('dormer', dw, hh, r), lambda: F.dormer(dw if r == 0 else 1.4, hh, 1.6, r == 1 or kind == 2), path.p[i] + path.t[i] * L * (x + .5) / mm - path.n[i] * (ins - .3), path.t[i], path.n[i], z)
            for i in range(n):                                 # lead hips and ridge rolls
                j = (i + 1) % n; tube(g, [[*a[i], base], [*((a[i] + c[i]) / 2), (base + zt) / 2], [*c[i], zt]], .09, 'lead'); tube(g, [[*c[i], zt], [*((c[i] + c[j]) / 2), zt], [*c[j], zt]], .1, 'lead')
        for rg, z, mat in ((c, zt, 'bitumen'), (full.p, base - .05, 'lead')):
            if Polygon(rg).is_valid: tri = earcut.triangulate_float64(rg, np.array([len(rg)], np.uint32)).reshape(-1, 3); g.add(np.c_[rg, np.full(len(rg), z)], tri, mat)
        for i in range(n):                                     # party-wall upstands and chimneys
            if kinds[i][0] == 'party' and path.l[i] > 5:
                p, q = path.p[i], path.p[(i + 1) % n]
                if kind and rnd.random() < .6: ww = G(); chimney(ww, path.l[i] * rnd.uniform(.3, .7), -.8, base, zt + rnd.uniform(1.4, 2.4), rnd.choice((1.8, 2.4, 3.0)), .9, rnd.choice((4, 5, 6)), rnd.choice(('brick_yellow', 'brick', 'stone_plain')) if style not in ('tanner', 'quadrant', 'regent', 'portland') else 'stone_plain'); blend.link(blend.to_mesh(ww, 'chimney'), m=blend.frame_matrix(p, path.t[i], path.n[i]), col=s.col)
        cen = Polygon(c)
        if cen.is_valid and cen.area > 120:                    # plant and rooflights
            x0, y0, x1, y1 = cen.bounds
            for _ in range(int(min(9, cen.area / 110))):
                q = Point(rnd.uniform(x0, x1), rnd.uniform(y0, y1)); sx, sy = rnd.uniform(.8, 2.6), rnd.uniform(.8, 2)
                if cen.buffer(-2.6).contains(q): box(g, q.x - sx, q.x + sx, q.y - sy, q.y + sy, zt, zt + rnd.uniform(.9, 2.2), rnd.choice(('steel', 'lead', 'concrete', 'white')))
        s.raw(g, 'roof', lambda V: V)

def roof_ring(P, short):
    """Roof outline: small jogs dropped and short chamfers collapsed to a true corner, so slopes stay planar."""
    R = [np.array(q) for q in shapely.geometry.polygon.orient(Polygon(P).simplify(.7)).exterior.coords[:-1]]
    while len(R) > 4:
        l = [np.hypot(*(R[(i + 1) % len(R)] - R[i])) for i in range(len(R))]; i = int(np.argmin(l))
        if l[i] > short: break
        n = len(R); a, b, c, d = R[i - 1], R[i], R[(i + 1) % n], R[(i + 2) % n]; u, v = b - a, d - c; k = u[0] * v[1] - u[1] * v[0]; q = (b + c) / 2
        if abs(k) > .25 * np.hypot(*u) * np.hypot(*v): w = c - a; x = a + u * (w[0] * v[1] - w[1] * v[0]) / k; q = x if np.hypot(*(x - q)) < 2.6 else q
        R[i] = q; R.pop((i + 1) % n)
    return np.array(R)

# ---------------------------------------------------------------- Blomfield, The Quadrant 1923-28
Q = dict(arch=5.0, mez=7.6, f1=8.2, top=19.4, ent=21.4, par=22.4)
from functools import lru_cache
@lru_cache(None)
def quadrant_bay(w, v):
    """Rusticated shop arch and mezzanine, three rusticated storeys, balcony, bracketed cornice."""
    g = G(); h = w / 2; s = 'stone_plain'; pw = .85; o = h - pw
    for q in (-1, 1): a, b = (o, h) if q > 0 else (-h, -o); F.rusticated(g, a, b, .8, Q['arch'] + .15, .22); box(g, a, b, -.7, .27, 0, .8, 'granite')
    A = arch_wall(g, -h, h, Q['arch'], Q['f1'], 0, o, s, .6, .22, 28, rise=2.25); voussoirs(g, 0, Q['arch'], o, .62, 15, s, .1, .27, rise=2.25)
    F.shop(g, -o, o, Q['arch'] - .55, v, -.3); box(g, -o, o, -.5, -.2, Q['arch'] - .55, Q['arch'] + .1, 'bronze')
    g.add(np.c_[A[:, 0], np.full(len(A), -.36), A[:, 1]], earcut.triangulate_float64(A, np.array([len(A)], np.uint32)).reshape(-1, 3), 'glass')
    for x in (-o * .5, 0, o * .5): box(g, x - .04, x + .04, -.42, -.3, Q['arch'] + .1, Q['arch'] + 2.25 * math.sqrt(1 - (x / o) ** 2), 'bronze')
    room(g, -o, o, Q['arch'], Q['f1'] - .3, -.6, 5)
    H = [(3.9, 'a'), (3.9, 'b'), (3.4, 'c')]; z = Q['f1']
    for k, (fh, _) in enumerate(H):
        a = .82; z0, z1 = z + (.35 if k == 0 else .85), z + fh - (.95 if k < 2 else .7)
        for q in (-1, 1): F.rusticated(g, a + .22 if q > 0 else -h, h if q > 0 else -a - .22, z, z + fh, 0)
        wall(g, -a - .22, a + .22, z, z + fh, [(-a, a, z0, z1)], s, .3); framed_window(g, -a, a, z0, z1, -.2, (1, 1), (1, 1, 1), 'white', .07, .035, .08, True, F.blind(v, k)); room(g, -a - .2, a + .2, z0 - .2, z1 + .2, -.5, 4.5, F.lit(v, k))
        for q in (-1, 1): cbox(g, q * (a + .13) - .13, q * (a + .13) + .13, 0, .09, z0 - .1, z1 + .02, s)
        cbox(g, -a - .28, a + .28, 0, .1, z1, z1 + .26, s)
        if k == 0:
            pediment(g, -a - .34, a + .34, z1 + .46, .46, 0, .36, s, seg=v % 2 == 0)
        elif k == 1: cbox(g, -.17, .17, 0, .2, z1 - .02, z1 + .42, s); sweep(g, STRING(z1 + .26, .2, .26), [-a - .34, a + .34], s); box(g, -a - .5, a + .5, 0, .72, z0 - .2, z0 - .04, s); F.rail(g, -a - .44, a + .44, z0 - .04, .66, .9); [F.rail_side(g, q * (a + .44), z0 - .04, 0, .66, .9) for q in (-1, 1)]; [sweep(g, [(0, z0 - .75), (.15, z0 - .72), (.55, z0 - .34), (.6, z0 - .2), (0, z0 - .2)], [q * (a + .2) - .13, q * (a + .2) + .13], s) for q in (-1, 1)]
        z += fh
    modillions(g, -h, h, Q['ent'] - 1.0, .42, .08, .92, max(3, round(w / .75)), s); box(g, -h, h, -.5, .1, Q['top'], Q['ent'] - .95, s); balustrade(g, -h + .3, h - .3, Q['ent'], Q['par'] - Q['ent'], -.15, mat=s); [box(g, q * h - (.3 if q > 0 else 0), q * h + (.3 if q < 0 else 0), -.36, .06, Q['ent'], Q['par'] + .05, s) for q in (-1, 1)]
    return g
def quadrant_trim(g, u):
    m = 'stone_plain'; sweep(g, STRING(Q['f1'] - .34, .4, .5), u, m); sweep(g, STRING(Q['f1'] + 3.62, .28, .16), u, m); sweep(g, STRING(Q['top'], .3, .28), u, m); sweep(g, CORNICE(Q['ent'] - .85, .85, 1.25), u, m); sweep(g, [(-.3, Q['ent']), (1.27, Q['ent']), (1.27, Q['ent'] + .04), (-.3, Q['ent'] + .08)], u, 'lead')

# ---------------------------------------------------------------- Selfridges, 1909-28: giant Ionic order before a metal-framed curtain wall
SF = dict(shop=5.3, pod=6.9, col=21.0, ent=24.0, par=25.1)
@lru_cache(None)
def selfridges_bay(w, v, last=False, entrance=False, end=False):
    g = G(); h = w / 2; s = 'stone'; r = .86; pw = 1.0; o = h - pw; back = -2.35
    for q in (-1, 1): a, b = (o, h) if q > 0 else (-h, -o); F.rusticated(g, a, b, .95, SF['shop'] + .5, .1); cbox(g, a, b, -.7, .2, 0, .95, 'granite_grey')
    if not entrance: F.shop(g, -o, o, SF['shop'], v if v % 4 != 1 else 0, -.45, frame='bronze', base='granite', transom=4.1)
    else:
        room(g, -o, o, 0, SF['shop'], -2.4, 6); [box(g, x - .06, x + .06, -2.5, -2.3, 0, SF['shop'], 'bronze') for x in np.linspace(-o, o, 7)]; box(g, -o, o, -2.5, -2.2, 2.7, 3.0, 'bronze'); panel(g, -o, o, 0, SF['shop'], -2.4, 'shopglass'); [quad(g, [[q * o, 0, 0], [q * o, -2.4, 0], [q * o, -2.4, SF['shop']], [q * o, 0, SF['shop']]], s) for q in (-1, 1)]
        box(g, -o - .4, o + .4, 0, 2.9, 4.45, 4.75, 'bronze'); [box(g, x - .02, x + .02, 0, 2.85, 4.4, 4.45, 'lamp') for x in np.linspace(-o, o, 9)]; [tube(g, [(q * o * .9, 2.7, 4.75), (q * o * .9, .1, 7.2)], .03, 'bronze') for q in (-1, 1)]
    box(g, -h, h, -2.4, 0, SF['shop'], SF['pod'], s); cbox(g, -o + .2, o - .2, 0, .05, SF['shop'] + .3, SF['pod'] - .6, s)
    if end:                                                    # solid terminal pavilion with paired window
        rusticate_top(g, h, v); return g
    z0, zt = SF['pod'], SF['col']; b = h - .55; wall(g, -h, h, z0, zt, [(-b, b, z0 + .5, zt - .3)], s, .3, back); fd = back - .1; H = (zt - .3 - z0 - .5) / 3
    for k in range(3):
        a = z0 + .5 + k * H; framed_window(g, -b, b, a + (1.15 if k else 0), a + H, fd, (1, 1, 1, 1, 1, 1), (2.6, 1), 'bronze_green', .09, .05, .1, blind=F.blind(v, k)); room(g, -b, b, a + .2, a + H - .1, back - .8, light=F.lit(v, k))
        if k: box(g, -b, b, fd - .1, fd + .06, a, a + 1.15, 'bronze_green'); [cbox(g, x - b / 6 + .12, x + b / 6 - .12, fd + .06, fd + .11, a + .18, a + .97, 'bronze_green') for x in (np.arange(6) - 2.5) * b / 3]; sweep(g, [(fd, a + 1.1), (fd + .18, a + 1.13), (fd + .18, a + 1.2), (fd, a + 1.22)], [-b, b], 'bronze_green')
        for x in (-b / 3, b / 3): cbox(g, x - .11, x + .11, fd, fd + .2, a, a + H, 'bronze_green')
    c = column(round(zt - z0, 2), r); g.merge(c, (-h, -.95, z0)); last and g.merge(c, (h, -.95, z0)); rail_z = z0
    balustrade(g, -h + 1.25, h - 1.25, z0, 1.0, -.35)
    dentils(g, -h, h, SF['col'] + 1.55, .22, 0, .42, s); modillions(g, -h, h, SF['col'] + 1.83, .36, .1, 1.0, max(3, round(w / 1.0)), s); top_(g, h); return g
def top_(g, h): balustrade(g, -h + .55, h - .55, SF['ent'] + .02, SF['par'] - SF['ent'], -.3); [cbox(g, q * h - (.55 if q > 0 else 0), q * h + (.55 if q < 0 else 0), -.6, .02, SF['ent'], SF['par'] + .12, 'stone') for q in (-1, 1)]
def rusticate_top(g, h, v):
    s = 'stone'; o = 1.35; z = SF['pod']
    for q in (-1, 1): a, b = (o, h) if q > 0 else (-h, -o); F.rusticated(g, a, b, z, SF['col'], .06, course=.62)
    H = (SF['col'] - z) / 3; ho = [(-o + .3, o - .3, z + k * H + .8, z + (k + 1) * H - .7) for k in range(3)]; wall(g, -o, o, z, SF['col'], ho, s, .35)
    for k, (a, b, c, e) in enumerate(ho): framed_window(g, a, b, c, e, -.25, (1, 1), (2, 1), 'bronze_green', blind=F.blind(v, k)); room(g, a - .2, b + .2, c - .2, e + .2); box(g, a - .2, b + .2, 0, .16, c - .18, c, s); pediment(g, a - .25, b + .25, e + .3, .42, 0, .3, s, seg=k == 1)
    dentils(g, -h, h, SF['col'] + 1.55, .22, 0, .42, s); modillions(g, -h, h, SF['col'] + 1.83, .36, .1, 1.0, 4, s); top_(g, h)
def selfridges_trim(g, u):
    m, c = 'stone', SF['col']; sweep(g, STRING(SF['pod'] - .45, .45, .45), u, m); sweep(g, [(-2.4, c), (.0, c), (.0, c + .42), (.05, c + .44), (.05, c + .86), (.14, c + .95), (.14, c + 1.02), (.0, c + 1.04), (.0, c + 1.55), (-2.4, c + 1.55)], u, m); sweep(g, CORNICE(SF['ent'] - 1.2, 1.2, 1.45), u, m); sweep(g, [(-.8, SF['ent']), (1.47, SF['ent']), (1.47, SF['ent'] + .04), (-.8, SF['ent'] + .1)], u, 'lead')
