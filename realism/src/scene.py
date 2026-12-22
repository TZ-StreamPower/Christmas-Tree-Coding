"""Build the district and render named shots.
Usage: scene.py <shot[,shot]> [--w 1600 --h 900 --spp 96 --out DIR --zone circus|quadrant --save FILE]"""
import argparse, math, os, random, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from shapely.geometry import Point, Polygon, LineString, box as sbox
from shapely.ops import unary_union
from geom import *; import blend, materials, facades as F, city as CT, street as ST, vehicles as V

SHOTS = {  # loc, look, lens, options
 'hero': ((-24.8, -12.6, 1.62), (4.0, 28, 9.4), 22, {}),
 'east': ((-17, 12.5, 1.7), (60, 27, 6.5), 26, {}),
 'west': ((24, 8.5, 1.7), (-60, -9, 7.5), 28, {}),
 'south': ((-9.5, 27, 1.7), (6, -60, 7.5), 28, {}),
 'aerial': ((-72, -78, 62), (8, 14, 5), 30, {}),
 'plan': ((-6, -30, 150), (-6, 3, 0), 32, {}),
 'detail': ((-13, 6, 6.5), (5.5, 30, 15), 60, {}),
}
OV = {'95e75445-d7e1': dict(style='tanner', arcs=[((12.9, 23.0), (7.0, 28.8), (-.1, 32.7))]),
      '26194979-9523': dict(style='tanner', arcs=[((-26.3, 25.6), (-30.3, 20.7), (-32.2, 14.2))]),
      '89a1485e-cc47': dict(style='tanner', arcs=[((-29.5, -9.8), (-23.1, -17.1), (-17.3, -19.8))]),
      '64c3601c-ea8a': dict(style='tanner', arcs=[((8.3, -12.6), (14.0, -6.5), (17.1, 1.1))]),
      'c395b6a1-cd94': dict(style='tanner'), 'e66f091c-e7b4': dict(style='tanner'), 'fda8c878-aabb': dict(style='modern', floors=6), 'a0122ecc-ad0e': dict(style='portland'), '882a8dfd-7c6d': dict(style='regent'), '94615429-53dd': dict(style='deco'),
      '44f94e3c-e709': dict(style='portland'), 'a7d322fb-1900': dict(style='deco'), 'df584e9c-f6af': dict(style='regent'), '9d1d9c96-666e': dict(style='regent'), '1a342e09-abb1': dict(style='warm', floors=6), '6c13064d-16de': dict(style='warm', floors=5)}
STAIRS = [  # x, y, heading of the entrance end (deg from +x)
 (22.5, 21.2, 13), (-25.2, 34.5, 102), (-36.5, -9.0, 193), (6.3, -24.5, 282)]

def build_circus(R=215):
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
    holes = []
    for x, y, a in STAIRS:
        t = math.radians(a); T_ = np.array([math.sin(t), -math.cos(t)]); N_ = np.array([math.cos(t), math.sin(t)]); p = np.array([x, y])
        holes.append(Polygon([p + T_ * u + N_ * d for u, d in ((-1.3, 0), (1.3, 0), (1.3, -7), (-1.3, -7))])); C.put('subway', ST.subway, p, T_, N_)
    H = unary_union(holes); C.holes = H; ST.street(C, area, H); furniture(C, H); traffic(C); people(C); print(f'built {C.inst} instances, {len(C.meshes)} unique, {time.time()-t0:.0f}s', flush=True); return C

def furniture(C, holes):
    """Lamps, bins, bollards and signals set out along the real kerb line, clear of doors and stairs."""
    rnd = random.Random(9); edge = C.road.buffer(.95).boundary; bl = unary_union([b['g'] for b in C.B if b['g'].distance(Point(-5, 4)) < 260]).buffer(.7)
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
                C.put(k, fn, P - n * (.1 if i % 3 == 0 else .3), t, n)
    for x, y, a in ((-20.4, 20.6, 100), (-3.2, 23.1, 100), (-14.8, -13.8, 280), (3.0, -11.0, 280), (6.7, 14.7, 10), (8.1, .9, 10), (-28.9, 11.6, 190), (-27.0, -4.0, 190)):
        t = math.radians(a); n = np.array([math.cos(t), math.sin(t)]); C.put('signal', ST.signal, (x, y), (-n[1], n[0]), n)

def traffic(C):
    """All-red phase at the Circus: buses and cabs held at the stop lines, others clearing away (left-hand traffic)."""
    for k, x, y, h, b in (('bus', -10.6, 31.2, 283, ('159', 'Streatham')), ('cab', -13.9, 41.5, 283, 0), ('bus', -15.2, 53.5, 283, ('88', 'Clapham Common')), ('cab', -9.7, 40.6, 283, 0), ('bus', -9.3, -20.2, 102.5, ('453', 'Marylebone')), ('cab', -7.2, -30.6, 102.5, 0), ('bus', -4.3, -42.5, 102.5, ('12', 'Oxford Circus')),
        ('bus', 14.9, 6.6, 193.5, ('98', 'Willesden')), ('cab', 25.4, 9.6, 193.5, 0), ('cab', 32.0, 11.2, 193.5, 0), ('bus', 47, 15.0, 193.5, ('390', 'Archway')), ('cab', -33.2, 4.8, 13.5, 0), ('bus', -44.5, 2.2, 13.5, ('55', 'Walthamstow')), ('cab', -21.5, 42, 103, 0), ('bus', -31.5, 88, 105, ('6', 'Willesden')), ('cab', 4.8, -34, 282, 0), ('bus', 12.5, -66, 284, ('94', 'Piccadilly Circus')), ('van', -62, -6.5, 193.5, 0), ('cab', 60, 23.5, 13.5, 0), ('bus', 84, 28.0, 13.5, ('73', 'Stoke Newington')), ('cab', -72, -4.5, 13.5, 0)): V.place(C, k, x, y, h, b or None)

def people(C, n=230, seed=4, clear=()):
    """Pedestrians on the scramble crossing and pavements; kept clear of walls, stairs, traffic and the lens."""
    d = np.load(blend.ROOT + '/assets/people.npz'); rnd = random.Random(seed); K = len([k for k in d.files if k[0] == 'v'])
    def mk(k): g = G(); f = d[f'f{k}']; g.V, g.F, g.M, g.S, g.n = [d[f'v{k}']], [f], list(d[f'm{k}']), [True] * len(f), len(d[f'v{k}']); return g
    bl = unary_union([b['g'] for b in C.B if b['g'].distance(Point(-5, 4)) < 160]).buffer(.75); no = unary_union([bl, C.holes.buffer(.6), C.island.buffer(.3)]); cams = [Point(*v[0][:2]) for v in SHOTS.values() if v[0][2] < 3]; pos = []
    def put(x, y, h, z):
        if any(math.hypot(x - a, y - b) < .75 for a, b in pos) or any(c.distance(Point(x, y)) < 8.5 for c in cams): return
        pos.append((x, y)); k = rnd.randrange(K); a = math.radians(h + 90); c, s = math.cos(a), math.sin(a); blend.link(C.mesh(('person', k), lambda: mk(k)), m=[[c, -s, 0, x], [s, c, 0, y], [0, 0, 1, z], [0, 0, 0, 1]], col=C.col)
    X = [((-18.5, -6.6), (.3, 13.2)), ((-20.7, 11.6), (1.6, -3.6)), ((-18.9, 16.8), (-4.5, 19.6)), ((-13.9, -10.5), (1.4, -7.1)), ((4.8, 14.4), (5.4, 1.6)), ((-23.2, -2.6), (-26.3, 8.8))]
    for a, b in X:
        a, b = np.array(a), np.array(b); t = (b - a) / np.hypot(*(b - a)); h = math.degrees(math.atan2(t[1], t[0]))
        for _ in range(11): q = a + (b - a) * rnd.random() + np.array([-t[1], t[0]]) * rnd.uniform(-1.7, 1.7); put(*q, h + (180 if rnd.random() < .5 else 0) + rnd.uniform(-12, 12), 0 if not C.road.contains(Point(q)) else ST.ROAD_Z)
    ax = [LineString([(-8, 14), (-27, 90)]), LineString([(-6, -6), (24, -118)]), LineString([(2, 6), (130, 36)]), LineString([(-20, 2), (-150, -29)])]
    for _ in range(4000):
        if len(pos) > n: break
        l = rnd.choice(ax); s = l.length * rnd.random() ** 1.5; p = np.array(l.interpolate(s).coords[0]); q = np.array(l.interpolate(s + 1).coords[0]) if s < l.length - 1 else p; t = q - p; L = np.hypot(*t)
        if L < .5: continue
        t /= L; w = p + np.array([-t[1], t[0]]) * rnd.choice((-1, 1)) * rnd.uniform(6.5, 16); P = Point(w)
        if no.contains(P) or C.road.distance(P) < .6 or C.road.distance(P) > 9: continue
        h = math.degrees(math.atan2(t[1], t[0])); put(*w, h + (180 if rnd.random() < .5 else 0) + rnd.uniform(-14, 14), 0)
        if rnd.random() < .35: put(w[0] - t[1] * .85, w[1] + t[0] * .85, h, 0)

def lookdev(s, wet=0.0, hdr='kloofendal_48d_partly_cloudy_puresky', rot=0.0, strength=1.0, exposure=0.0): s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'; s.view_settings.exposure = exposure; materials.sky(hdr, strength, rot)

def render(s, shot, a):
    loc, look, lens, o = SHOTS[shot]
    # verticals stay vertical: level camera with lens shift, as in architectural photography
    d = np.subtract(look, loc); dist = math.hypot(d[0], d[1]); pitch = d[2] / dist
    if abs(pitch) < .55 and not o.get('tilt'): blend.camera(loc, (look[0], look[1], loc[2]), lens, shift=(0, pitch * lens / 36), **{k: v for k, v in o.items() if k in ('fstop', 'focus')})
    else: blend.camera(loc, look, lens)
    r = s.render; r.resolution_x, r.resolution_y = a.w, a.h; r.image_settings.file_format = 'PNG'; r.filepath = f'{a.out}/{shot}.png'; t = time.time(); bpy.ops.render.render(write_still=True); print(f'{shot} rendered in {time.time()-t:.0f}s', flush=True)

if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('shots'); p.add_argument('--w', type=int, default=1600); p.add_argument('--h', type=int, default=900); p.add_argument('--spp', type=int, default=96); p.add_argument('--out', default=blend.ROOT + '/renders'); p.add_argument('--rot', type=float, default=0); p.add_argument('--wet', type=float, default=0); p.add_argument('--exp', type=float, default=0); p.add_argument('--radius', type=float, default=215); p.add_argument('--save'); a = p.parse_args()
    materials.WET['amount'] = a.wet; s = blend.reset(); c = s.cycles; c.samples = a.spp; c.use_denoising = True; c.use_adaptive_sampling = True; c.adaptive_threshold = .02; c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 8, 3, 4, 4, 12; c.sample_clamp_indirect = 6; s.render.use_persistent_data = True
    build_circus(a.radius); lookdev(s, a.wet, rot=a.rot, exposure=a.exp)
    if a.save: bpy.ops.wm.save_as_mainfile(filepath=a.save, compress=True)
    for x in a.shots.split(','): render(s, x, a)
