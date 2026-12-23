"""Build the district and render named shots.
Usage: scene.py <shot[,shot]> [--w 1600 --h 900 --spp 96 --out DIR --zone circus|quadrant --save FILE]"""
import argparse, math, os, random, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from shapely.geometry import Point, Polygon, LineString, box as sbox
from shapely.ops import unary_union
from shapely.geometry.polygon import orient as shapely_orient
from geom import *; import blend, materials, facades as F, city as CT, street as ST, vehicles as V

SHOTS = {  # loc, look, lens, options
 'hero': ((-21.6, -10.4, 1.62), (4.6, 28, 9.8), 21, {}),
 'east': ((-17, 12.5, 1.7), (60, 27, 6.5), 26, {}),
 'west': ((6.2, 8.75, 1.68), (-60, -8, 8.5), 26, {}),
 'south': ((-12.75, 19.6, 1.68), (5.5, -60, 7.5), 26, {}),
 'aerial': ((-62, -92, 96), (-3, 6, 4), 32, {}),
 'plan': ((-6, -30, 150), (-6, 3, 0), 32, {}),
 'quadrant': ((263.5, -529.5, 1.68), (392, -588, 11.5), 26, {}),
 'quadrant2': ((432, -590, 1.68), (330, -570, 10.5), 24, {}),
 'quadrant_air': ((470, -690, 70), (360, -565, 5), 32, {}),
 'selfridges': ((-676, -141.8, 1.68), (-800, -147, 12.5), 24, {}),
 'selfridges2': ((-729, -163.5, 1.68), (-752, -139, 12.5), 22, {}),
 'match_nw': ((12.07, -31.56, 2.6), (12.07 - 57.04, -31.56 + 82.13, 2.6 + 15.42), 35.9, {'tilt': 1}),   # solved from photo 1413465713
 'match_sf': ((-799.86, -154.29, 1.6), (-715.23, -109.59, 30.58), 29.1, {'tilt': 1}),   # solved from photo 8063941003
 'detail': ((-13, 6, 6.5), (5.5, 30, 15), 60, {}),
}
OV = {'95e75445-d7e1': dict(style='tanner', arcs=[((12.9, 23.0), (7.0, 28.8), (-.1, 32.7))]),
      '26194979-9523': dict(style='tanner', arcs=[((-26.3, 25.6), (-30.3, 20.7), (-32.2, 14.2))]),
      '89a1485e-cc47': dict(style='tanner', arcs=[((-29.5, -9.8), (-23.1, -17.1), (-17.3, -19.8))]),
      '64c3601c-ea8a': dict(style='tanner', arcs=[((8.3, -12.6), (14.0, -6.5), (17.1, 1.1))]),
      'c395b6a1-cd94': dict(style='tanner'), 'e66f091c-e7b4': dict(style='tanner'), 'fda8c878-aabb': dict(style='modern', floors=2, roof=0), 'a0122ecc-ad0e': dict(style='portland'), '882a8dfd-7c6d': dict(style='regent'), '94615429-53dd': dict(style='deco'),
      '44f94e3c-e709': dict(style='portland'), 'a7d322fb-1900': dict(style='deco'), 'df584e9c-f6af': dict(style='regent'), '9d1d9c96-666e': dict(style='regent'), '1a342e09-abb1': dict(style='station'), '6c13064d-16de': dict(style='warm', floors=5)}
STAIRS = [  # x, y, heading of the entrance end (deg from +x)
 (22.5, 21.2, 13), (-25.2, 34.5, 102), (-36.5, -9.0, 193), (6.3, -24.5, 282)]

def build_circus(R=310):
    C = CT.City(); rnd = random.Random(5); area = Point(-5, 4).buffer(R + 40, 32); t0 = time.time()
    fr = {n: unary_union([g for r, g in C.roads if r.get('name') == n and r['class'] in ('primary', 'pedestrian')]) for n in ('Regent Street', 'Oxford Street')}
    for b in C.B:
        d = b['g'].distance(Point(-5, 4))
        if d > R: continue
        o = OV.get(b['id'])
        if o: C.build(b, **o); continue
        fl = b.get('num_floors'); rr = random.Random(b['id'])
        if b['g'].distance(fr['Regent Street']) < 14: k = rr.choice(('regent', 'portland', 'regent')); fl = max(4, min(fl or 5, 6)) - (1 if k == 'portland' else 0)
        elif b['g'].distance(fr['Oxford Street']) < 14: k = rr.choice(('portland', 'deco', 'regent', 'redbrick', 'modern', 'warm')); fl = max(4, min(fl or 5, 6))
        else: k = rr.choice(('redbrick', 'stock', 'render', 'warm', 'redbrick', 'portland')); fl = fl or rr.choice((4, 5, 5, 6))
        if (b.get('num_floors') or 9) <= 1: k, fl = 'stock', 2
        try: C.build(b, k, max(3, fl))
        except np.linalg.LinAlgError as e: print('skip', b['id'], e)
    skyline(C); holes = []
    for x, y, a in STAIRS:
        t = math.radians(a); T_ = np.array([math.sin(t), -math.cos(t)]); N_ = np.array([math.cos(t), math.sin(t)]); p = np.array([x, y])
        holes.append(Polygon([p + T_ * u + N_ * d for u, d in ((-1.3, 0), (1.3, 0), (1.3, -7), (-1.3, -7))])); C.put('subway', ST.subway, p, T_, N_); [C.sign(p, -T_ * k, N_ * k, 2.99, .19, 'OXFORD CIRCUS STATION', .085, 'signwhite') for k in (1, -1)]
    H = unary_union(holes); C.holes = H; ST.street(C, area, H); furniture(C, H); traffic(C); people(C); print(f'built {C.inst} instances, {len(C.meshes)} unique, {time.time()-t0:.0f}s', flush=True); return C

def skyline(C):
    """London College of Fashion on its mapped outline and heights, checked by projection into photo 1413465713, and the All Souls spire closing the northern view."""
    from shapely.geometry import shape; import landmarks as LM
    parts = {r['id'][:8]: shape(r['geometry']) for r in CT.load('building_part')}; z0 = 9.6
    for k, top, n, plant in (('d8f1c654', 26, 5, 0), ('dd68ad92', 29, 6, 0), ('a220dd0f', 60, 15, 0), ('222aad97', 73, 16, 7.5)):   # podium wing, rear wing, 60 m slab, 73 m slab with ribbed plant storey
        P = parts[k].simplify(1.5); H = (top - plant - z0 - 1.1) / n; q = np.array(shapely_orient(P).exterior.coords)[:-1, :2]; path = Path(q, closed=True)
        for i in range(len(path.l)):
            c = max(1, round(path.l[i] / 3.6)); w = path.l[i] / c
            for j in range(c):
                o = q[i] + path.t[i] * w * (j + .5); C.put(('tower', k), lambda: LM.tower_bay(3.6, n, H), o, path.t[i], path.n[i], z0, sx=w / 3.6)
                if plant: C.put(('plant', k), lambda: LM.plant_bay(3.6, plant), o, path.t[i], path.n[i], z0 + n * H + 1.1, sx=w / 3.6)
        zr = top - (0 if plant else .6); g = G(); ST.poly(g, P, zr, 'bitumen')
        if not plant and top < 60: x, y = P.centroid.coords[0]; box(g, x - 4, x + 4, y - 3, y + 3, zr, zr + 3.4, 'concrete')
        C.raw(g, 'towerroof', lambda V: V)
    from pyproj import Transformer; e, n_ = Transformer.from_crs(4326, 27700, always_xy=True).transform(-.14334, 51.51797); p = np.array([e - 529030.276, n_ - 181224.824]); d = -p / np.hypot(*p); C.put(('souls',), LM.all_souls, p, np.array([-d[1], d[0]]), d); print('All Souls at', p.round(), flush=True)
def build_selfridges(R=150):
    """Oxford Street between Duke Street and Orchard Street."""
    c = np.array([-745., -150]); C = CT.City(center=tuple(c)); t0 = time.time(); area = Point(*c).buffer(R + 35, 32); ox = unary_union([g for r, g in C.roads if r.get('name') == 'Oxford Street'])
    for b in C.B:
        if b['g'].distance(Point(*c)) > R: continue
        rr = random.Random(b['id']); fl = b.get('num_floors')
        try:
            if b['id'].startswith('c3680bda'): C.build(b, 'selfridges')
            elif b['g'].distance(ox) < 15: C.build(b, rr.choice(('regent', 'portland', 'deco', 'warm', 'redbrick', 'modern')), max(4, min(fl or 5, 7)))
            else: C.build(b, rr.choice(('redbrick', 'stock', 'redbrick', 'warm', 'portland')), max(3, fl or rr.choice((4, 5, 5, 6))))
        except np.linalg.LinAlgError as e: print('skip', b['id'], e)
    H = Point(c[0], c[1] + 9999).buffer(1); C.holes = H; ST.street(C, area, None, circus=False); furniture(C, H, circus=False); rnd = random.Random(3); cams = [Point(*v[0][:2]) for v in SHOTS.values() if v[0][2] < 3]
    line = LineString([(-655, -133), (-700, -142), (-733, -149), (-784, -160), (-824, -169), (-890, -179)])
    for off, sg in ((1.75, -1), (-1.75, 1)):                    # left-hand running either side of the centre line
        l = line.offset_curve(off); s_ = 14 if sg > 0 else 22
        while s_ < l.length - 10:
            p, q = np.array(l.interpolate(s_).coords[0]), np.array(l.interpolate(s_ + 1).coords[0]); d = (q - p) * -sg; k = rnd.choice(('bus', 'cab', 'bus', 'cab', 'cab'))
            V.place(C, k, *p, math.degrees(math.atan2(d[1], d[0])), rnd.choice((('98', 'Willesden'), ('390', 'Archway'), ('94', 'Acton Green'), ('139', 'Golders Green'))) if k == 'bus' else None); s_ += rnd.uniform(16, 42)
    import trees; k = 0
    for off in (7.6, -7.6):                                    # plane trees at the kerb, as in the reference photographs
        l = line.offset_curve(off); s_ = 6
        while s_ < l.length - 4:
            p = l.interpolate(s_); s_ += rnd.uniform(11, 16); k += 1
            if C.road.distance(p) < .6: p = C.road.boundary.interpolate(C.road.boundary.project(p)); p = Point(p.x, p.y)
            if any(b['g'].distance(p) < 3.2 for b in C.B if b['g'].distance(p) < 9) or any(d.distance(p) < 5 for d in cams): continue
            if any(math.hypot(p.x - v[0][0], p.y - v[0][1]) < 7 for v in SHOTS.values()) or any(math.hypot(p.x - a, p.y - b) < 4.5 for a, b in C.lamps): continue      # no crown across the lens or a lamp
            a = rnd.uniform(0, 6.28); C.put(('plane', k % 3), lambda: trees.plane(k % 3), (p.x, p.y), np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)]))
    people(C, 230, 12, ax=[line], x=()); print(f'built {C.inst} instances, {len(C.meshes)} unique, {time.time()-t0:.0f}s', flush=True); return C

def build_quadrant(R=170):
    """The Quadrant: Blomfield's curved ranges between Vigo Street and Piccadilly Circus."""
    c = np.array([365., -560]); C = CT.City(center=tuple(c)); t0 = time.time(); area = Point(*c).buffer(R + 35, 32); rs = unary_union([g for r, g in C.roads if r.get('name') == 'Regent Street' and r['class'] == 'primary'])
    for b in C.B:
        if b['g'].distance(Point(*c)) > R: continue
        m = b['g'].centroid; rr = random.Random(b['id']); fl = b.get('num_floors')
        try:
            if b['g'].distance(rs) < 13 and m.y < -520 and m.x > 255: C.build(b, 'quadrant', curve=True)
            elif b['g'].distance(rs) < 15: C.build(b, rr.choice(('regent', 'portland')), 5)
            else: C.build(b, rr.choice(('redbrick', 'stock', 'render', 'warm', 'portland')), max(3, fl or rr.choice((4, 5, 5, 6))))
        except np.linalg.LinAlgError as e: print('skip', b['id'], e)
    H = Point(c[0], c[1] + 9999).buffer(1); C.holes = H; ST.street(C, area, None, circus=False); furniture(C, H, circus=False)
    ax = [g for r, g in C.roads if r.get('name') == 'Regent Street' and r['class'] == 'primary' and g.intersects(area) and g.length > 20]; cams = [Point(*v[0][:2]) for v in SHOTS.values() if v[0][2] < 3]; rnd = random.Random(8); pos = []
    for g in ax:                                               # traffic follows the mapped one-way lines
        s_ = rnd.uniform(4, 16)
        while s_ < g.length - 8:
            p, q = np.array(g.interpolate(s_).coords[0]), np.array(g.interpolate(s_ + 2).coords[0]); k = rnd.choice(('bus', 'cab', 'cab', 'cab', 'bus', 'van', 'car1', 'car2', 'car4')); P = Point(p)
            if P.within(area.buffer(-25)) and all(d.distance(P) > 9 for d in cams) and all(math.hypot(*(p - o)) > 11 for o in pos): pos.append(p); V.place(C, k, *p, math.degrees(math.atan2(*(q - p)[::-1])), rnd.choice((('159', 'Streatham'), ('12', 'Dulwich'), ('88', 'Camden Town'), ('453', 'Deptford'))) if k == 'bus' else None)
            s_ += rnd.uniform(13, 34)
    people(C, 210, 6, ax=ax, x=()); print(f'built {C.inst} instances, {len(C.meshes)} unique, {time.time()-t0:.0f}s', flush=True); return C

def furniture(C, holes, circus=True):
    """Lamps, bins, bollards and signals set out along the real kerb line, clear of doors and stairs."""
    rnd = random.Random(9); lamps = []; cams = [Point(*v[0][:2]) for v in SHOTS.values() if v[0][2] < 3]; edge = C.road.buffer(.95).boundary; bl = unary_union([b['g'] for b in C.B if b['g'].distance(Point(*C.C)) < 260]).buffer(.7)
    for nm, sp in (('Regent Street', 27), ('Oxford Street', 27)):
        c = unary_union([g for r, g in C.roads if r.get('name') == nm and r['class'] in ('primary', 'pedestrian')]).buffer(11)
        for l in getattr(edge.intersection(c), 'geoms', [edge.intersection(c)]):
            if l.geom_type != 'LineString' or l.length < 8: continue
            for i, s in enumerate(np.arange(sp / 3, l.length, sp / 3)):
                p = l.interpolate(s); q = l.interpolate(s + .1); t = np.array([q.x - p.x, q.y - p.y]); t /= np.hypot(*t) + 1e-9; P = np.array([p.x, p.y]); n = np.array([t[1], -t[0]])
                if C.road.contains(Point(P + n * 2)) is False: n = -n
                t = np.array([-n[1], n[0]])
                if bl.contains(p) or holes.distance(p) < 1.5 or C.road.distance(p) < .5: continue
                fn = (ST.lamp_regent, ST.bin_, ST.bench)[i % 3]; k = fn.__name__
                if fn is ST.bench and rnd.random() < .5: continue
                if cams and min(c.distance(p) for c in cams) < 7.5: continue
                if fn is ST.lamp_regent:
                    if math.hypot(P[0] + 21.6, P[1] + 10.4) < 13: continue
                    if any(math.hypot(P[0] - a, P[1] - b) < 16 for a, b in lamps): continue
                    lamps.append(tuple(P))
                C.put(k, fn, P - n * (.1 if i % 3 == 0 else .3), t, n)
    C.lamps = lamps
    for x, y, a in () if not circus else ((-21.0, 20.5, 100), (-3.2, 23.1, 100), (-14.8, -13.8, 280), (3.0, -11.0, 280), (6.3, 16.1, 10), (8.1, .9, 10), (-28.9, 11.6, 190), (-26.6, -5.8, 190)):
        t = math.radians(a); n = np.array([math.cos(t), math.sin(t)]); C.put('signal', ST.signal, (x, y), (-n[1], n[0]), n)

def traffic(C):
    """All-red phase at the Circus: buses and cabs held at the stop lines, others clearing away (left-hand traffic)."""
    for k, x, y, h, b in (('bus', -10.6, 31.2, 283, ('159', 'Streatham')), ('cab', -13.9, 41.5, 283, 0), ('bus', -15.2, 53.5, 283, ('88', 'Clapham Common')), ('cab', -9.7, 40.6, 283, 0), ('bus', -9.3, -20.2, 102.5, ('453', 'Marylebone')), ('cab', -7.2, -30.6, 102.5, 0), ('bus', -4.3, -42.5, 102.5, ('12', 'Oxford Circus')),
        ('bus', 14.9, 6.6, 193.5, ('98', 'Willesden')), ('cab', 25.4, 9.6, 193.5, 0), ('cab', 32.0, 11.2, 193.5, 0), ('bus', 47, 15.0, 193.5, ('390', 'Archway')), ('cab', -33.2, 4.8, 13.5, 0), ('bus', -44.5, 2.2, 13.5, ('55', 'Walthamstow')), ('cab', -21.5, 42, 103, 0), ('bus', -31.5, 88, 105, ('6', 'Willesden')), ('cab', 4.8, -34, 282, 0), ('bus', 12.5, -66, 284, ('94', 'Piccadilly Circus')), ('van', -62, -6.5, 193.5, 0), ('cab', 60, 23.5, 13.5, 0), ('bus', 84, 28.0, 13.5, ('73', 'Stoke Newington')), ('cab', -72, -4.5, 13.5, 0)): V.place(C, k, x, y, h, b or None)

def people(C, n=230, seed=4, ax=None, x=None):
    """Pedestrians on the scramble crossing and pavements; kept clear of walls, stairs, traffic and the lens."""
    d = np.load(blend.ROOT + '/assets/people.npz'); rnd = random.Random(seed); K = len([k for k in d.files if k[0] == 'v'])
    def mk(k): g = G(); f = d[f'f{k}']; g.V, g.F, g.M, g.S, g.n = [d[f'v{k}']], [f], list(d[f'm{k}']), [True] * len(f), len(d[f'v{k}']); return g
    bl = unary_union([b['g'] for b in C.B if b['g'].distance(Point(*C.C)) < 190]).buffer(.75); no = unary_union([bl, C.holes.buffer(.6), C.island.buffer(.3)]); cams = [Point(*v[0][:2]) for v in SHOTS.values() if v[0][2] < 3]; pos = []
    def put(x, y, h, z):
        if any(math.hypot(x - a, y - b) < .75 for a, b in pos) or any(c.distance(Point(x, y)) < 8.5 for c in cams): return
        pos.append((x, y)); k = rnd.randrange(K); a = math.radians(h + 90); c, s = math.cos(a), math.sin(a); blend.link(C.mesh(('person', k), lambda: mk(k)), m=[[c, -s, 0, x], [s, c, 0, y], [0, 0, 1, z], [0, 0, 0, 1]], col=C.col)
    X = [((-18.5, -6.6), (.3, 13.2)), ((-20.7, 11.6), (1.6, -3.6)), ((-18.9, 16.8), (-4.5, 19.6)), ((-13.9, -10.5), (1.4, -7.1)), ((4.8, 14.4), (5.4, 1.6)), ((-23.2, -2.6), (-26.3, 8.8))]
    for a, b in X if x is None else x:
        a, b = np.array(a), np.array(b); t = (b - a) / np.hypot(*(b - a)); h = math.degrees(math.atan2(t[1], t[0]))
        for _ in range(20): q = a + (b - a) * rnd.random() + np.array([-t[1], t[0]]) * rnd.uniform(-1.7, 1.7); put(*q, h + (180 if rnd.random() < .5 else 0) + rnd.uniform(-12, 12), 0 if not C.road.contains(Point(q)) else ST.ROAD_Z)
    ax = ax or [LineString([(-8, 14), (-27, 90)]), LineString([(-6, -6), (24, -118)]), LineString([(2, 6), (130, 36)]), LineString([(-20, 2), (-150, -29)])]
    for _ in range(4000):
        if len(pos) > n: break
        l = rnd.choice(ax); s = l.length * rnd.random() ** 1.5; p = np.array(l.interpolate(s).coords[0]); q = np.array(l.interpolate(s + 1).coords[0]) if s < l.length - 1 else p; t = q - p; L = np.hypot(*t)
        if L < .5: continue
        t /= L; w = p + np.array([-t[1], t[0]]) * rnd.choice((-1, 1)) * rnd.uniform(6.5, 16); P = Point(w)
        if no.contains(P) or C.road.distance(P) < .6 or C.road.distance(P) > 9: continue
        h = math.degrees(math.atan2(t[1], t[0])); put(*w, h + (180 if rnd.random() < .5 else 0) + rnd.uniform(-14, 14), 0)
        if rnd.random() < .35: put(w[0] - t[1] * .85, w[1] + t[0] * .85, h, 0)

LOOK = ['AgX - Medium High Contrast']
def lookdev(s, wet=0.0, hdr='kloofendal_48d_partly_cloudy_puresky', rot=0.0, strength=1.0, exposure=0.0): s.view_settings.view_transform = 'AgX'; s.view_settings.look = LOOK[0]; s.view_settings.exposure = exposure; materials.sky(hdr, strength, rot)

def render(s, shot, a):
    loc, look, lens, o = SHOTS[shot]
    # verticals stay vertical: level camera with lens shift, as in architectural photography
    d = np.subtract(look, loc); dist = math.hypot(d[0], d[1]); pitch = d[2] / dist
    if abs(pitch) < .55 and not o.get('tilt'): blend.camera(loc, (look[0], look[1], loc[2]), lens, shift=(0, pitch * lens / 36), **{k: v for k, v in o.items() if k in ('fstop', 'focus')})
    else: blend.camera(loc, look, lens)
    r = s.render; r.resolution_x, r.resolution_y = a.w, a.h; r.image_settings.file_format = 'PNG'; r.filepath = f'{a.out}/{shot}.png'; t = time.time(); bpy.ops.render.render(write_still=True); print(f'{shot} rendered in {time.time()-t:.0f}s', flush=True)

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('shots'); p.add_argument('--w', type=int, default=1600); p.add_argument('--h', type=int, default=900); p.add_argument('--spp', type=int, default=96); p.add_argument('--out', default=blend.ROOT + '/renders'); p.add_argument('--rot', type=float, default=98); p.add_argument('--wet', type=float, default=0); p.add_argument('--exp', type=float, default=.35); p.add_argument('--radius', type=float, default=310); p.add_argument('--sky', default='kloofendal_48d_partly_cloudy_puresky'); p.add_argument('--dusk', type=float, default=0); p.add_argument('--strength', type=float, default=1.0); p.add_argument('--zone', default=''); p.add_argument('--save'); p.add_argument('--load'); p.add_argument('--look', default='AgX - Medium High Contrast'); a = p.parse_args()
    materials.WET.update(amount=a.wet, dusk=a.dusk)
    if a.load: bpy.ops.wm.open_mainfile(filepath=a.load); s = bpy.context.scene
    else: s = blend.reset()
    c = s.cycles; s.render.engine = 'CYCLES'; c.samples = a.spp; c.use_denoising = True; c.use_adaptive_sampling = True; c.adaptive_threshold = .015; c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 8, 3, 4, 4, 14; c.sample_clamp_indirect = 6; s.render.use_persistent_data = True
    z = a.zone or a.shots
    LOOK[0] = a.look
    if a.load: lookdev(s, a.wet, a.sky, a.rot, a.strength, a.exp)
    else: build_quadrant() if 'quadrant' in z else build_selfridges() if 'selfridges' in z else build_circus(a.radius); lookdev(s, a.wet, a.sky, a.rot, a.strength, a.exp)
    if a.save: bpy.ops.wm.save_as_mainfile(filepath=a.save, compress=True)
    for x in a.shots.split(','):
        if x != 'none': render(s, x, a)
