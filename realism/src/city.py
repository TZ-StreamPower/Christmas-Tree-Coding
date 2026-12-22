"""Assemble buildings on their real footprints."""
import json, math, os, random
import numpy as np, bpy, mapbox_earcut as earcut
from shapely.geometry import shape, Point, Polygon, LineString, box as sbox
from shapely.strtree import STRtree
import shapely
from geom import *; from orders import *; import facades as F, landmarks as LM, blend
GEO = os.path.join(blend.ROOT, 'geo')
load = lambda n: json.load(open(f'{GEO}/{n}.json'))

snap = lambda w: max(1.6, round(w / .3) * .3)            # quantised bay widths; the instance is stretched < 3%
LANDMARK = ('tanner', 'quadrant', 'selfridges', 'station')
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
        if style == 'tanner': H = LM.T['par']; roofk = 5; key = None
        elif style == 'quadrant': H = LM.Q['par']; roofk = 2; key = None
        elif style == 'selfridges': H = LM.SF['par']; roofk = 4; key = None
        elif style == 'station': H = LM.ST['par']; roofk = 0; key = None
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
                else: s.run(P[i], t, o, L, es, key, w0 if es not in LANDMARK else None, rnd, H)
            else: s.back(P[i], t, o, L, H, k, rnd)
            i += 1
        s.trim(path, kinds, style, key, H); s.roof(b, path, kinds, H, roofk, style, rnd)

    NAMES = ['HANOVER & SONS', 'ARGYLL HOUSE', 'MARLBOROUGH', 'CAVENDISH', 'THE LINEN COMPANY', 'PRINCES & CO', 'HAREWOOD', 'MADDOX TAILORING', 'CONDUIT', 'KINGLY', 'MARGARET & BELL', 'BEAK STREET BOOKS', 'FOUBERTS', 'GREAT CASTLE COFFEE', 'WINSLEY', 'NEWBURGH']
    def sign(s, p, t, o, z, size, name, d=.1, mat='signcream'):
        import vehicles; q = np.asarray(p) + np.asarray(o) * d; s.inst += 1
        vehicles.text(name, size, mat, [[t[0], 0, o[0], q[0]], [t[1], 0, o[1], q[1]], [0, 1, 0, z], [0, 0, 0, 1]], s.col)
    def run(s, p, t, o, L, style, key, w0, rnd, H):
        def seq(items):
            tot = sum(x[1] for x in items); k = L / tot; u = 0
            for key_, w, fn in items: s.put(key_, fn, p + t * (u + w / 2) * k, t, o, sx=k); u += w
        if style == 'selfridges':
            pv = 6.4; m = L - 2 * pv; c = max(1, round(m / 6.9)); w = round(m / c, 3)
            for u in (pv / 2, L - pv / 2): s.put(('sfe', pv), lambda: LM.selfridges_bay(pv, 2, end=True), p + t * u, t, o)
            for i in range(c): v = rnd.randrange(8); e = L > 50 and i == c // 2; la = i == c - 1; s.put(('sf', w, v, la, e), lambda: LM.selfridges_bay(w, v, la, e), p + t * (pv + w * (i + .5)), t, o)
            return
        near_ = L > 9 and math.hypot(*(np.asarray(p) + t * L / 2 - s.C)) < 130
        if near_ and style not in ('quadrant', 'station'):
            z = LM.T['shop'] + .22 if style == 'tanner' else dict(key)['shop'] + .36
            for i in range(max(1, round(L / 24))): s.sign(p + t * (L * (i + .5) / max(1, round(L / 24))), t, o, z, .32 if style == 'tanner' else .40, rnd.choice(s.NAMES), .1 if style == 'tanner' else .09, 'black' if style == 'tanner' else rnd.choice(('signcream', 'gold', 'signwhite')))
        if style == 'tanner':
            it = []; pv = 6.4; pav = L > 11; m = L - (2 * pv if L > 18 else pv if pav else 0)
            P_ = lambda: (lambda v: (('tp', v), pv, lambda: LM.tanner_pavilion(pv, v)))(rnd.randrange(4))
            if pav: it.append(P_())
            if 11 < L <= 18: it.append(P_()); m = 0
            c = max(0 if pav and m < 3.2 else 1, round(m / 6.3))
            for i in range(c): v = rnd.randrange(2) + 2 * rnd.randrange(3); w = snap(m / c); it.append((('tb', w, v), w, (lambda w=w, v=v: LM.tanner_bay(w, v))))
            if L > 18: it.append(P_())
            seq(it); k = L / sum(x[1] for x in it)
            for u in ([pv * k / 2] if pav else []) + ([L - pv * k / 2] if L > 11 else []): s.put(('aed',), LM.aedicule, p + t * u - o * .5, t, o, LM.T['att'] + .22)
            return
        if style == 'station':
            c = max(1, round(L / 6.2)); w = snap(L / c); seq([(('st', w, i % 2), w, (lambda i=i: LM.station_bay(w, i % 2))) for i in range(c)])
            if L > 9: s.sign(p + t * L / 2, t, o, LM.ST['shop'] + .52, .62, 'OXFORD CIRCUS STATION' if L > 14 else 'OXFORD CIRCUS', .06, 'gold')
            return
        if style == 'quadrant':
            it = []; pv = 8.4; two = L > 32; one = L > 15 and not two; m = L - pv * (2 if two else 1 if one else 0); c = max(1, round(m / 6.6)); w = snap(m / c); pav = (('qp', 1), pv, lambda: LM.quadrant_pavilion(pv, 1))
            if two or one: it.append(pav)
            for i in range(c): v = rnd.randrange(8); it.append((('q', w, v), w, (lambda v=v: LM.quadrant_bay(w, v))))
            if two: it.append(pav)
            seq(it); return
        c = max(1, round(L / w0)); r = L / c; w = snap(r)
        for i in range(c): v = rnd.randrange(8); s.put((key, w, v), lambda: F.commercial_bay(w, v, key), p + t * r * (i + .5), t, o, sx=r / w)
    def arc(s, path, u0, u1, style, rnd):
        L = u1 - u0
        if style == 'tanner': c = max(1, round(L / 5.4)); B = [(L / c, (lambda w, v, i=i: LM.tanner_arc(w, v, i == 0, i == c - 1))) for i in range(c)]
        else:                                                   # Quadrant ranges: arched pavilions, plain bays, and one long column screen
            pv, w0 = 8.4, 6.6; q_, pav = (lambda w, v: LM.quadrant_bay(w, v)), (lambda w, v: LM.quadrant_pavilion(w, v)); n = max(1, round((L - 2 * pv) / w0))
            B = [(w0, q_)] * max(1, round(L / w0)) if L < 34 else [(pv, pav)] + [(w0, q_)] * n + [(pv, pav)]
            if L > 95: k = 7; r_ = max(2, round((L - 2 * pv - k * 6.2) / w0)); a = r_ // 2; B = [(w0, q_)] * a + [(pv, pav)] + [(6.2, LM.quadrant_screen)] * k + [(pv, pav)] + [(w0, q_)] * (r_ - a)
        k = L / sum(b[0] for b in B); u = u0
        for w, f in B: g = f(round(w * k, 3), rnd.randrange(8)); m = u + w * k / 2; s.raw(g, 'arcbay', lambda V: path(V + [m, 0, 0])); u += w * k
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
            if style == 'tanner': LM.tanner_trim(g, u)
            elif style == 'station': pass
            elif style == 'quadrant': LM.quadrant_trim(g, u)
            elif style == 'selfridges': LM.selfridges_trim(g, u)
            else:
                d = dict(key); m = d.get('trim', d['mat']); top = F.commercial_top(key)
                if d.get('cor'): sweep(g, CORNICE(top + .55, .85, .8), u, m); sweep(g, STRING(d['shop'] + .85 + d['floors'][0] - .12, .2, .16), u, m); sweep(g, [(-.3, top + 1.4), (.82, top + 1.4), (.82, top + 1.43), (-.3, top + 1.47)], u, 'lead')
            for x in range(1, len(q.l)) if not whole else range(len(q.l)):   # solid masonry closes every convex corner
                c = q.t[x - 1][0] * q.t[x][1] - q.t[x - 1][1] * q.t[x][0]
                if c > .3 and q.l[x] > .5 and q.l[x - 1] > .5:
                    r_ = min(.3, q.l[x] * .4, q.l[x - 1] * .4); st_ = [q.u[x] - r_, q.u[x], q.u[x] + r_] if x else [0, r_]; T, Q, k = LM.T, LM.Q, G()
                    if style == 'tanner': bands = [(0, .55, .16, 'stone_plain', 0), (.55, T['shop'], .1, 'stone', 0), (T['shop'], T['frz'], .08, 'stone', 0), (T['g1'], T['col'], .28, 'stone', 0), (T['ent'], T['att'], .01, 'stone', 0), (T['att'] + .2, T['par'], .0, 'stone_plain', 0)]
                    elif style == 'quadrant': bands = [(0, .5, .24, 'granite_grey', 0), (.5, Q['mez'][1] + .1, .2, 'stone_plain', .5), (Q['mez'][1] + .1, Q['f1'], .1, 'stone_plain', 0), (Q['f1'], Q['ent'], .06, 'stone_plain', .5)]
                    elif style == 'station': bands = [(0, 8.4, .1, 'oxblood', 0), (8.4, H, .02, 'stone', 0)]
                    else: mt = 'stone_plain' if style == 'selfridges' else dict(key)['mat']; bands = [(0, .8, .13, 'granite', 0), (.8, H - 2.6, .1, mt, .45)]
                    for z0, z1, dd, mt, crs in bands:
                        n_c = max(1, round((z1 - z0) / crs)) if crs else 1; hh = (z1 - z0) / n_c; gp = .015 if crs else 0
                        for m_ in range(n_c): sweep(k, [(-.3, z0 + m_ * hh + gp), (dd, z0 + m_ * hh + gp), (dd, z0 + (m_ + 1) * hh - gp), (-.3, z0 + (m_ + 1) * hh - gp)], st_, mt)
                    s.raw(k, 'quoin', q)
            if g.n: s.raw(g, 'trim', q)
    def roof(s, b, path, kinds, H, kind, style, rnd):
        """kind 0 flat, 1 single mansard, 2 tall mansard, 3 double attic."""
        full, fk = path, kinds; ring = roof_ring(path.p, 3.4) if kind else path.p
        path = Path(ring, closed=True); kinds = []
        for i in range(len(ring)):                             # simplified edges inherit the frontage they came from
            m = ring[i] + path.t[i] * path.l[i] / 2; q = [LineString([full.q[j], full.q[j + 1]]).distance(Point(m)) + 3 * (1 - full.t[j] @ path.t[i]) for j in range(len(fk))]; kinds.append(fk[int(np.argmin(q))])
        n = len(kinds); base = H - (1.0 if kind else .9); rise = {0: 0, 1: 2.7, 2: 3.6, 3: 6.4, 4: 3.4, 5: 6.0}[kind]; run_ = {0: 0, 1: 1.0, 2: 1.4, 3: 2.6, 4: .25, 5: 2.3}[kind]; att = kind == 4; si = 3.2 if att else 1.0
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
                quad(w, e, ('stone' if att else 'slate_green' if kind == 5 else 'slate') if st[i] else 'brick_yellow'); me = blend.to_mesh(w, 'mansard', lambda V: V)
                me.uv_layers[0].data.foreach_set('uv', np.c_[(e - e[0]) @ t3, np.r_[0, 0, 1, 1] * math.hypot(rise, run_)].astype('f').ravel()); blend.link(me, col=s.col)
                if st[i] and L > 5 and kind == 5:
                    m = max(1, round((L - 14) / 5.2)) if L > 24 else max(1, round(L / 3.6))
                    for x in range(m): u_ = (L * (x + .5) / m) if L <= 24 else 8 + (L - 16) * (x + .5) / m; s.put(('dflat',), LM.dormer_flat, path.p[i] + path.t[i] * u_ - path.n[i] * (1.0 + run_ * 1.35 / rise - .25), path.t[i], path.n[i], base + 1.35)
                elif st[i] and L > 3 and not att and kind != 5:
                    dw = 1.75 if kind == 3 else 1.6; m = max(1, round(L / (3.15 if kind == 3 else 2.9)))
                    for r in range(2 if kind == 3 else 1):
                        z = base + (.55 if r == 0 else 3.55); ins = 1.0 + run_ * (z - base) / rise; hh = 2.0 if r == 0 else 1.45; mm = m if r == 0 else max(1, m - 1)
                        for x in range(mm): s.put(('dormer', dw, hh, r), lambda: F.dormer(dw if r == 0 else 1.4, hh, 1.6, r == 1 or kind == 2), path.p[i] + path.t[i] * L * (x + .5) / mm - path.n[i] * (ins - .3), path.t[i], path.n[i], z)
            if style == 'quadrant':                             # the tall banded stacks that punctuate the Quadrant skyline
                for i in range(n):
                    if st[i] and path.l[i] > 9 and i % 3 == 0: ww = G(); quad_stack(ww); blend.link(blend.to_mesh(ww, 'stack'), m=blend.frame_matrix((c[i] + c[(i + 1) % n]) / 2 - path.n[i] * .9, path.t[i], path.n[i], zt - .6), col=s.col)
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
            for _ in range(int(min(30, cen.area / 50))):
                q = Point(rnd.uniform(x0, x1), rnd.uniform(y0, y1)); kd = rnd.random(); sx, sy = (rnd.uniform(1.2, 3.2), rnd.uniform(1, 2.4)) if kd < .35 else (rnd.uniform(.4, .9), rnd.uniform(.4, .9)) if kd < .7 else (rnd.uniform(1.5, 4), .8)
                if not cen.buffer(-3.4).contains(q): continue
                if kd < .7: h_ = rnd.uniform(1.4, 2.8) if kd < .35 else rnd.uniform(.7, 1.3); box(g, q.x - sx, q.x + sx, q.y - sy, q.y + sy, zt + .15, zt + h_, rnd.choice(('steel', 'lead', 'concrete'))); [box(g, q.x - sx + .1, q.x + sx - .1, q.y - sy - .02, q.y + sy + .02, zt + .3 + i * .18, zt + .36 + i * .18, 'black') for i in range(int((h_ - .3) / .18) - 1)]
                else: [quad(g, [[q.x - sx, q.y, zt + .75], [q.x + sx, q.y, zt + .75], [q.x + sx, q.y + e * sy, zt + .2], [q.x - sx, q.y + e * sy, zt + .2]], 'carglass') for e in (-1, 1)]; box(g, q.x - sx - .05, q.x + sx + .05, q.y - sy - .05, q.y + sy + .05, zt, zt + .2, 'white')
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

def quad_stack(g, h=6.4, w=2.7, t=1.25):
    m = 'stone_plain'
    for k in range(int(h / .5)): cbox(g, -w / 2, w / 2, -t / 2, t / 2, k * .5 + .02, k * .5 + .48, m, .03)
    box(g, -w / 2 + .05, w / 2 - .05, -t / 2 + .05, t / 2 - .05, 0, h, m); cbox(g, -w / 2 - .22, w / 2 + .22, -t / 2 - .22, t / 2 + .22, h, h + .25, m); cbox(g, -w / 2 - .1, w / 2 + .1, -t / 2 - .1, t / 2 + .1, h + .25, h + .7, m)
    for i in range(6): lathe(g, [(.14, 0), (.12, .1), (.11, .5), (.14, .55), (.1, .55)], 12, 'terracotta', (-w / 2 + .3 + i * (w - .6) / 5, 0, h + .7))
