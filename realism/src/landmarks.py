"""Landmark elevations, proportioned from photographs (see references/streetview and REFERENCES.md).

Tanner's Oxford Circus quadrants, Blomfield's Quadrant, Selfridges and the Leslie Green tube station.
Footprints are mapped; heights are NOT surveyed. Storey levels are read from photographs, then checked with
height_checks.py. Only 78 of the 2771 mapped buildings carry a height, and those are cross-checks, not inputs."""
from functools import lru_cache
import mapbox_earcut as earcut
from orders import *
import facades as F
from facades import blind, lit, rail, rail_side, rusticated, shop

# ------------------------------------------------------------------ carved ornament
def boss(g, u, d, z, prof, su, sz, mat='stone', n=24):
    """Oval relief facing the street: (radius, height) profile from rim to centre."""
    t = np.linspace(0, 2 * math.pi, n + 1)[:-1]; p = np.asarray(prof, float)[::-1]; k = len(p)
    v = np.stack([u + su * p[:, 0][:, None] * np.cos(t), d + p[:, 1][:, None] * np.ones(n), z + sz * p[:, 0][:, None] * np.sin(t)], -1)
    i, j = np.meshgrid(np.arange(k - 1), np.arange(n), indexing='ij'); i, j = i.ravel(), j.ravel(); q = (j + 1) % n
    g.add(v, np.c_[i * n + j, (i + 1) * n + j, (i + 1) * n + q, i * n + q], mat, True)
def ring(g, u, d, z, ru, rz, r, mat='stone', bumps=0, n=48, a0=0, a1=2 * math.pi):
    t = np.linspace(a0, a1, n + 1); tube(g, np.c_[u + ru * np.cos(t), np.full(n + 1, d), z + rz * np.sin(t)], r * (1 + (.28 * np.sin(t * bumps) if bumps else 0 * t)), mat, 8)
def drop(g, u, d, z, h, mat='stone'):
    """Hanging husk swag."""
    t = np.linspace(0, 1, 13); tube(g, np.c_[np.full(13, u), np.full(13, d), z - h * t], .08 * (1.1 - .55 * t) * (1 + .4 * np.sin(t * 22)), mat, 7); box(g, u - .09, u + .09, d - .05, d + .06, z, z + .09, mat)
def wreath(g, u, z, d, r=.36, spread=.95):
    """Laurel wreath hung from a ribbon between two husk drops, in a sunk panel."""
    ring(g, u, d + .08, z, r * .86, r, .125, bumps=17); x = np.linspace(-1, 1, 17); tube(g, np.c_[u + spread * x, np.full(17, d + .04), z + r * 1.25 - .10 * np.sin(np.abs(x) * math.pi)], .035, 'stone', 6)
    for q in (-1, 1): drop(g, u + q * spread, d + .04, z + r * 1.15, r * 1.9)
def cartouche(g, u, z, d, w=.42, h=.62):
    """Oval shield in a scrolled frame with a cherub head: marks every shop pier at Oxford Circus."""
    boss(g, u, d, z, [(1.0, .02), (.9, .07), (.55, .12), (0, .14)], w * .74, h * .76); ring(g, u, d + .06, z, w * .84, h * .86, .07, bumps=15); ring(g, u, d + .04, z, w, h, .035, bumps=9)
    boss(g, u, d + .05, z + h * 1.02, [(1, 0), (.95, .08), (.6, .17), (0, .2)], .12, .14)
    for q in (-1, 1): ring(g, u + q * w * .62, d + .07, z + h * .86, .11, .10, .035); boss(g, u + q * w * .75, d + .02, z + h * 1.04, [(1, 0), (.7, .07), (0, .09)], .17, .08); drop(g, u + q * w * .55, d + .03, z - h * .72, .28)
    boss(g, u, d + .04, z - h * 1.0, [(1, 0), (.7, .08), (0, .11)], .13, .13)
def extrude(g, prof, z0, z1, mat):
    p = np.asarray(prof, float); n = len(p); v = np.r_[np.c_[p, np.full(n, z0)], np.c_[p, np.full(n, z1)]]; i = np.arange(n - 1); g.add(v, np.c_[i, i + 1, i + 1 + n, i + n], mat)
def pilaster(g, u, z0, z1, w=1.15, d=0.0, proj=.28, n=7, mat='stone'):
    """Giant fluted pilaster with attic base and Ionic capital hung with husks."""
    h = w / 2; b = .5; ch = .86; m = 'stone_plain'; s = lambda pr, e: sweep(g, pr, [u - h - e, u + h + e], m)
    box(g, u - h - .13, u + h + .13, d - .05, d + proj + .13, z0, z0 + .17, m)
    for a, e, zz, hh in ((.11, .11, .17, .13), (.04, .04, .30, .07), (.08, .08, .37, .09)): cbox(g, u - h - e, u + h + e, d - .05, d + proj + a, z0 + zz, z0 + zz + hh, m, .03)
    f = (w - .12) / n; pr = [(u - h, d), (u - h, d + proj)]
    for i in range(n): c = u - h + .06 + f * (i + .5); r = f * .39; pr += [(c - r, d + proj)] + [(c - r * math.cos(t), d + proj - .75 * r * math.sin(t)) for t in np.linspace(.35, math.pi - .35, 5)] + [(c + r, d + proj)]
    extrude(g, pr + [(u + h, d + proj), (u + h, d)], z0 + .46, z1 - ch - .12, mat); box(g, u - h, u + h, d, d + proj, z1 - ch - .12, z1 - .2, m); box(g, u - h - .03, u + h + .03, d, d + proj + .035, z1 - ch - .12, z1 - ch - .05, m)
    c = ionic_capital(round(w * .43, 3), m); g.merge(c, (u, d + proj * .55, z1 - c.height), (1, .62, 1))
    for q in (-1, 0, 1): drop(g, u + q * h * .72, d + proj + .06, z1 - c.height + (.12 if q else .22), .36 if q else .26, m)
def colonnette(g, u, z0, z1, d, r=.085, mat='stone_plain'):
    box(g, u - r * 1.5, u + r * 1.5, d - r * 1.5, d + r * 1.5, z0, z0 + .12, mat); lathe(g, [(r * 1.3, .12), (r * 1.3, .17), (r, .2), (r * .9, z1 - z0 - .26), (r * 1.15, z1 - z0 - .24), (r * 1.15, z1 - z0 - .2), (r * .95, z1 - z0 - .18), (r * 1.4, z1 - z0 - .1)], 14, mat, (u, d, z0)); box(g, u - r * 1.6, u + r * 1.6, d - r * 1.6, d + r * 1.6, z1 - .1, z1, mat)
def light(g, a, b, z0, z1, d, v, k, cols=(1, 1), rows=(2, 1), mat='bronze', depth=4.5, f=.075, m=.055):
    framed_window(g, a, b, z0, z1, d, cols, rows, mat, f, m, .08, blind=blind(v, k)); room(g, a - .1, b + .1, z0 - .15, z1 + .15, d - .3, depth, lit(v, k))
def sill(g, a, b, z, d=0.0, p=.14, mat='stone_plain', brackets=False):
    sweep(g, [(d, z - .16), (d + p * .5, z - .14), (d + p, z - .07), (d + p, z), (d, z + .015)], [a - .1, b + .1], mat)
    if brackets: [sweep(g, [(d, z - .42), (d + .05, z - .4), (d + p * .85, z - .22), (d + p * .85, z - .16), (d, z - .16)], [x - .09, x + .09], mat) for x in (a + .06, b - .06)]
def balcony(g, a, b, z, d=0.0, p=.55, consoles=True):
    box(g, a, b, d, d + p, z - .13, z, 'stone_plain'); rail(g, a + .04, b - .04, z, d + p - .05, .92); [rail_side(g, x, z, d, d + p - .05, .92) for x in (a + .04, b - .04)]
    c = (a + b) / 2; t = np.linspace(0, 2 * math.pi, 25); tube(g, [(c + .24 * math.cos(x), d + p - .03, z + .46 + .27 * math.sin(x)) for x in t], .03, 'black', 6)
    for x in (a + .04, b - .04, a + (b - a) * .3, a + (b - a) * .7): lathe(g, [(.02, .9), (.045, .97), (.02, 1.03), (0, 1.06)], 8, 'black', (x, d + p - .05, z))
    if consoles: [sweep(g, [(d, z - .95), (d + .14, z - .92), (d + .2, z - .6), (d + p * .8, z - .36), (d + p * .92, z - .13), (d, z - .13)], [x - .13, x + .13], 'stone_plain') for x in (a + .22, b - .22)]

# ------------------------------------------------------------------ Tanner, Oxford Circus 1912-28
T = dict(shop=4.5, frz=5.3, g1=5.72, l1=(5.95, 9.0), l2=(10.45, 13.05), l3=(14.35, 15.95), col=16.65, ent=19.0, att=21.0, par=22.2)
def _shopfloor(g, w, v, pw, left=True, right=True, n=1):
    h = w / 2; s = 'stone'
    for q in (-1, 1):
        a, b = (h - pw, h) if q > 0 else (-h, -h + pw); box(g, a, b, -.7, .1, .55, T['shop'], s); box(g, a - (.03 if q > 0 else 0), b + (.03 if q < 0 else 0), -.7, .16, 0, .55, 'stone_plain'); box(g, a - (.04 if q > 0 else 0), b + (.04 if q < 0 else 0), -.3, .17, T['shop'] - .32, T['shop'] - .2, 'stone_plain')
    shop(g, -h + pw, h - pw, T['shop'], v, -.4); box(g, -h, h, -.7, .08, T['shop'], T['frz'], s); [box(g, -h, h, 0, .08 + p, zz, zz + .07, 'stone_plain') for p, zz in ((.05, T['shop']), (.03, T['frz'] - .16))]
def _attic(g, w, v, lights, piers, bal=True):
    """Attic storey over the cornice, with shield piers, coping and balustrade."""
    h = w / 2; z0, z1 = T['ent'] + .5, T['att'] - .3; d = -.15; s = 'stone'; wall(g, -h, h, T['ent'] - .05, T['att'], [(a, b, z0, z1) for a, b in lights], s, .28, d)
    for i, (a, b) in enumerate(lights): light(g, a, b, z0, z1, d - .2, v + i, 3, (1, 1) if b - a > .8 else (1,), (1.4, 1), depth=3)
    for u, w_ in piers:
        cbox(g, u - w_ / 2, u + w_ / 2, d - .1, d + .16, T['ent'], T['att'], s); cbox(g, u - w_ / 2 + .14, u + w_ / 2 - .14, d + .1, d + .2, T['ent'] + .3, T['att'] - .55, 'stone_plain'); ring(g, u, d + .22, T['att'] - .42, .13, .12, .05, bumps=5)
        for q in (-1, 1): drop(g, u + q * (w_ / 2 - .1), d + .18, T['att'] - .5, .75)
        cbox(g, u - w_ / 2, u + w_ / 2, d - .3, d + .12, T['att'] + .2, T['par'] + .06, 'stone_plain')
    xs = sorted([-h] + [x for u, w_ in piers for x in (u - w_ / 2, u + w_ / 2)] + [h])
    for a, b in zip(xs, xs[1:]):
        if b - a > .5 and not any(abs((a + b) / 2 - u) < .05 for u, _ in piers): balustrade(g, a, b, T['att'] + .22, T['par'] - T['att'] - .22, d - .1, solid=not bal, mat='stone_plain')
def _modillions(g, h): dentils(g, -h, h, T['col'] + 1.27, .12, .1, .44, 'stone_plain'); modillions(g, -h, h, T['col'] + 1.47, .27, .3, 1.02, max(3, round(2 * h / .68)), 'stone_plain')

def tanner_arc(w, v, first=False, last=False):
    """Curved front: tripartite colonnette windows between fluted pilasters."""
    g = G(); h = w / 2; s = 'stone'; _shopfloor(g, w, v, .62); a = h - .575 - .30; ho = [(-a, a, *T[k]) for k in ('l1', 'l2')] + [(-a, a, *T['l3'])]
    wall(g, -h, h, T['g1'], T['col'], ho, s, .42)
    for k, key in enumerate(('l1', 'l2')):
        z0, z1 = T[key]; c = a * .52
        for i, (x, y) in enumerate(((-a, -c - .09), (-c + .09, c - .09), (c + .09, a))): light(g, x, y, z0, z1, -.3, v + i, k, (1, 1) if i == 1 else (1,), (1.9, 1), depth=5)
        for q in (-c, c): box(g, q - .09, q + .09, -.36, -.12, z0, z1, 'stone_plain'); colonnette(g, q, z0, z1, -.06)
        for q in (-a - .11, a + .11): cbox(g, q - .11, q + .11, -.02, .07, z0 - .05, z1 + .1, 'stone_plain')
        sweep(g, STRING(z1 + .02, .24, .17), [-a - .22, a + .22], 'stone_plain'); sill(g, -a, a, z0, p=.17)
    z0, z1 = T['l3']
    for i, (x, y) in enumerate(((-a, -.17), (.17, a))): light(g, x + .22 * (i == 0), y - .22 * (i == 1), z0, z1, -.3, v + i, 2, (1, 1), (1, .01) if 0 else (1.6, 1), depth=4)
    for q in (-a + .11, 0, a - .11): cbox(g, q - (.17 if q == 0 else .11), q + (.17 if q == 0 else .11), -.42, -.05, z0, z1, 'stone_plain')
    sill(g, -a, a, z0, p=.15); m = (T['l1'][1] + T['l2'][0]) / 2 + .02; cbox(g, -a + .02, a - .02, -.01, .035, m - .42, m + .40, 'stone_plain'); wreath(g, 0, m - .04, .03, .36, a * .62)
    m = (T['l2'][1] + T['l3'][0]) / 2; cbox(g, -a + .1, a - .1, -.01, .05, m - .28, m + .22, 'stone_plain'); [box(g, -a, a, 0, .02, x, x + .05, 'stone_plain') for x in (m - .4, m + .34)]
    for u in [-h] * (not first) + [h] * last * 0: pilaster(g, u, T['g1'], T['col'])
    if first: pilaster(g, -h + .62, T['g1'], T['col'])
    if last: pilaster(g, h - .62, T['g1'], T['col'])
    c = a * .56; _attic(g, w, v, [(-a * .86, -c - .02), (-c + .22, c - .22), (c + .02, a * .86)], [(-h + (.5 if first else 0), .95)] + [(h - .5, .95)] * last); _modillions(g, h)
    for u in [-h + (.33 if first else 0)] + [h - .33] * last: cartouche(g, u, 4.72, .1)
    return g

@lru_cache(None)
def tanner_pavilion(w, v):
    """Street-front pavilion: narrow-wide-narrow windows between giant pilasters."""
    g = G(); h = w / 2; s = 'stone'; _shopfloor(g, w, v, .95); W = [(-1.98, -1.28), (-.76, .76), (1.28, 1.98)]; W = [(a * (h - 1.35) / 1.98, b * (h - 1.35) / 1.98) for a, b in W]
    wall(g, -h, h, T['g1'], T['col'], [(a, b, *T[k]) for a, b in W for k in ('l1', 'l2', 'l3')], s, .34)
    for i, (a, b) in enumerate(W):
        for k, key in enumerate(('l1', 'l2', 'l3')): light(g, a, b, *T[key], -.26, v + i, k, (1, 1) if i == 1 else (1,), (1.9, 1) if k < 2 else (1.6, 1)); sill(g, a, b, T[key][0], brackets=False)
    a, b = W[1]; balcony(g, a - .12, b + .12, T['g1'] + .02, 0, .48, False); m = (T['l1'][1] + T['l2'][0]) / 2; cbox(g, a - .1, b + .1, -.01, .04, m - .42, m + .42, 'stone_plain'); wreath(g, 0, m - .02, .035, .34, .66)
    for x, y in (W[0], W[2]): cbox(g, x, y, -.01, .04, m - .38, m + .36, 'stone_plain'); cbox(g, x, y, -.01, .04, T['l2'][1] + .35, T['l3'][0] - .35, 'stone_plain')
    for q in (-1, 1): e = q * (b + .16); cbox(g, e - .11, e + .11, 0, .1, T['l2'][0], T['l2'][1], 'stone_plain'); sweep(g, [(0, T['l2'][1] - .1), (.14, T['l2'][1] - .06), (.22, T['l2'][1] + .3), (.34, T['l2'][1] + .46), (0, T['l2'][1] + .46)], [e - .12, e + .12], 'stone_plain')
    pediment(g, a - .34, b + .34, T['l2'][1] + .6, .5, 0, .42, 'stone_plain', seg=True); cartouche(g, 0, T['l2'][1] + .56, .12, .26, .34)
    for q in (-1, 1): pilaster(g, q * (h - .64), T['g1'], T['col']); cartouche(g, q * (h - .5), 4.72, .1)
    _attic(g, w, v, W, [(-h + .64, .95), (h - .64, .95)], False); _modillions(g, h); return g

@lru_cache(None)
def tanner_bay(w, v):
    """Plain ashlar bay between the pavilions: three casements, iron balcony at second floor."""
    g = G(); h = w / 2; s = 'stone'; _shopfloor(g, w, v, .5); n = v % 2; c = .72; e = .42 if n else .58; x = w * .325
    W = [(-x - e, -x + e), (-c, c), (x - e, x + e)]; wall(g, -h, h, T['g1'], T['col'], [(a, b, *T[k]) for a, b in W for k in ('l1', 'l2', 'l3')], s, .32)
    for i, (a, b) in enumerate(W):
        for k, key in enumerate(('l1', 'l2', 'l3')): light(g, a, b, *T[key], -.24, v + i, k, (1, 1) if b - a > .9 else (1,), (2.1, 1) if k < 2 else (1.6, 1)); k and sill(g, a, b, T[key][0], p=.12)
        for k in ('l1', 'l2'): cbox(g, a - .02, b + .02, 0, .05, T[k][1] + .12, T[k][1] + .34, 'stone_plain')
        if i != 1: cbox(g, a + .04, b - .04, -.01, .04, 9.55, 10.0, 'stone_plain'); cbox(g, a + .04, b - .04, -.01, .04, 13.55, 14.0, 'stone_plain')
    balcony(g, -c - .22, c + .22, T['l2'][0] - .02, 0, .62); sweep(g, STRING(T['l2'][1] + .42, .26, .3), [-c - .3, c + .3], 'stone_plain')
    for q in (-1, 1): cartouche(g, q * h, 4.86, .1, .24, .3) if q < 0 else None
    A = [(-x - .45, -x + .45), (-.45, .45), (x - .45, x + .45)]; _attic(g, w, v, A, [(-h, .7)], False); _modillions(g, h); return g

@lru_cache(None)
def aedicule(w=2.5, h=2.55, dep=2.4):
    """Pedimented stone dormer that breaks the parapet above each pavilion."""
    g = G(); a = w / 2; m = 'stone_plain'; wall(g, -a, a, 0, h, [(-.55, .55, .35, h - .35)], m, .25); framed_window(g, -.55, .55, .35, h - .35, -.18, (1, 1), (1.8, 1), 'bronze', .05, .035, .07); panel(g, -.6, .6, .2, h - .2, -.7, 'room')
    for q in (-1, 1): cbox(g, q * (a - .2) - .17, q * (a - .2) + .17, 0, .16, .12, h - .1, m); cbox(g, q * (a - .2) - .21, q * (a - .2) + .21, 0, .21, h - .24, h, m); quad(g, [[q * a, 0, 0], [q * a, -dep, 0], [q * a, -dep, h + .62], [q * a, 0, h + .62]], m); quad(g, [[q * a, 0, h], [0, 0, h], [0, 0, h + 1.25], [q * a, 0, h + .6]], m)
    box(g, -a - .1, a + .1, -.1, .24, h, h + .26, m); pediment(g, -a - .08, a + .08, h + .42, .72, -.1, .34, m); boss(g, 0, .02, h + .7, [(1, 0), (.7, .08), (0, .1)], .2, .17); balcony(g, -.72, .72, .3, 0, .34, False)
    for q in (-1, 1): quad(g, [[0, .3, h + 1.32], [q * (a + .14), .3, h + .56], [q * (a + .14), -dep, h + .56], [0, -dep, h + 1.32]], 'lead')
    return g
@lru_cache(None)
def dormer_flat(w=1.5, h=1.35, dep=1.9):
    """Small lead-cheeked dormer in the green slate slope."""
    g = G(); a = w / 2; box(g, -a, a, -dep, .02, h, h + .14, 'lead'); box(g, -a - .07, a + .07, -dep, .1, h + .14, h + .2, 'lead'); framed_window(g, -a + .08, a - .08, .05, h, 0, (1, 1, 1), (1,), 'black', .06, .04, .08); panel(g, -a, a, 0, h, -.45, 'room'); box(g, -a, a, -dep, .05, -.06, .05, 'lead')
    for q in (-1, 1): box(g, q * a - .05, q * a + .05, -dep, .02, 0, h, 'lead')
    return g

def tanner_trim(g, u):
    c = T['col']; z = T['frz']; sweep(g, [(.0, z), (.1, z), (.14, z + .08), (.22, z + .14), (.52, z + .17), (.52, z + .30), (.58, z + .36), (.58, z + .42), (-.05, z + .45)], u, 'stone_plain'); sweep(g, [(-.05, z + .45), (.60, z + .42), (.60, z + .435), (-.05, z + .47)], u, 'lead')
    sweep(g, [(-.42, c), (.32, c), (.32, c + .22), (.36, c + .24), (.36, c + .50), (.40, c + .52), (.46, c + .60), (.46, c + .66), (.33, c + .68), (.33, c + 1.22), (.1, c + 1.25)], u, 'stone_plain')
    sweep(g, [(.1, c + 1.25), (.36, c + 1.25), (.36, c + 1.27), (.46, c + 1.42), (.46, c + 1.47), (.46, c + 1.74), (1.1, c + 1.76), (1.1, c + 1.98), (1.16, c + 2.0), (1.2, c + 2.12), (1.32, c + 2.22), (1.32, T['ent'] - .02), (-.1, T['ent'] + .03)], u, 'stone_plain'); sweep(g, [(-.1, T['ent'] + .03), (1.35, T['ent'] - .02), (1.35, T['ent'] + .01), (-.1, T['ent'] + .07)], u, 'lead')
    z = T['att']; sweep(g, [(-.45, z), (-.12, z), (-.05, z + .06), (.05, z + .12), (.05, z + .2), (-.45, z + .23)], u, 'stone_plain')

# ------------------------------------------------------------------ Blomfield, The Quadrant 1923-28
# Photograph 7454733862, scaled by people standing at the wall: first string 7.4 m, wall-top string 19.1 m (18.2 to 20.0), bays 8.4 m, piers 1.6 m.
Q = dict(shop=4.0, mez=(4.4, 6.65), f1=7.4, l1=(8.15, 11.25), l2=(12.85, 15.35), l3=(16.8, 18.7), top=19.1, ent=20.7, par=21.2)
def _qtop(g, h, w):
    modillions(g, -h, h, Q['ent'] - 1.0, .36, .08, .95, max(3, round(w / .72)), 'stone_plain'); dentils(g, -h, h, Q['ent'] - 1.2, .14, 0, .26, 'stone_plain'); box(g, -h, h, -.5, .06, Q['top'], Q['ent'] - .9, 'stone'); box(g, -h, h, -.4, -.1, Q['ent'], Q['ent'] + .3, 'stone_plain'); rail(g, -h, h, Q['ent'] + .28, -.2, .8, pitch=.2)
def _white(g, a, b, z0, z1, v, k, rows, d=-.2, cols=(1, 1, 1, 1)): framed_window(g, a, b, z0, z1, d, cols, rows, 'white', .06, .03, .08, blind=blind(v, k)); room(g, a - .2, b + .2, z0 - .2, z1 + .2, d - .3, 4.5, lit(v, k))
@lru_cache(None)
def quadrant_bay(w, v):
    """Standard range: plate shopfront, railed triple window, three storeys of plain ashlar."""
    g = G(); h = w / 2; m = 'stone_plain'; pw = .8; o = h - pw; zc = Q['mez'][1] + .1
    for q in (-1, 1): a, b = (o, h) if q > 0 else (-h, -o); rusticated(g, a, b, .5, zc, .2, course=.5, gap=.05); box(g, a, b, -.7, .24, 0, .5, 'granite_grey')
    shop(g, -o, o, Q['shop'], v, -.35); box(g, -o, o, -.5, -.1, Q['shop'], Q['mez'][0], 'bronze'); t = (2 * o - .5) / 3
    for i in range(3): a = -o + i * (t + .25); _white(g, a, a + t, *Q['mez'], v + i, 0, (1, 1, 1, 1), -.25); i and box(g, a - .25, a, -.4, -.02, Q['mez'][0], zc, m)
    rail(g, -o, o, Q['mez'][0], .08, .95); box(g, -h, h, -.6, .06, zc, Q['f1'], m)
    for i in range(9): x = -o + (i + .5) * 2 * o / 9; cbox(g, x - o / 9 + .015, x + o / 9 - .015, 0, .12 + .08 * (i == 4), zc - .06 * (i == 4), Q['f1'] - .32, m)
    W = [(-w / 4 - .76, -w / 4 + .76), (w / 4 - .76, w / 4 + .76)]; wall(g, -h, h, Q['f1'], Q['top'], [(a, b, *Q[k]) for a, b in W for k in ('l1', 'l2', 'l3')], 'stone', .26)
    for i, (a, b) in enumerate(W):
        for k, key in enumerate(('l1', 'l2', 'l3')):
            z0, z1 = Q[key]; _white(g, a, b, z0, z1, v + i, k + 1, (1,) * (5, 4, 3)[k]); sill(g, a, b, z0, p=.16, brackets=k > 0)
            for x in (a - .09, b + .09): cbox(g, x - .09, x + .09, -.01, .045, z0, z1 + .16, m)
            cbox(g, a, b, -.01, .045, z1, z1 + .16, m)
    _qtop(g, h, w); return g
def _qarch(g, w, v, r, zs, o_=None):
    """Double-height rusticated arch with radiating voussoirs."""
    h = w / 2; m = 'stone_plain'
    for q in (-1, 1): a, b = (r, h) if q > 0 else (-h, -r); rusticated(g, a, b, .5, zs, .24, course=.5, gap=.05); box(g, a, b, -.7, .28, 0, .5, 'granite_grey')
    A = arch_wall(g, -h, h, zs, Q['f1'], 0, r, m, .7, .1, 36); n = 15; voussoirs(g, 0, zs, r, min(1.0, h - r + .2), n, m, 0, .24, gap=.018)
    shop(g, -r, r, zs, v, -.5); box(g, -r, r, -.62, -.4, zs, zs + .3, 'bronze'); B = A.copy(); g.add(np.c_[B[:, 0], np.full(len(B), -.5), B[:, 1]], earcut.triangulate_float64(B, np.array([len(B)], np.uint32)).reshape(-1, 3), 'glass'); room(g, -r, r, zs + .3, Q['f1'] - .3, -.9, 5)
    for x in np.linspace(-r, r, 7)[1:-1]: box(g, x - .03, x + .03, -.55, -.44, zs + .3, zs + math.sqrt(r * r - x * x), 'white')
    for zz in (1.1, 1.9): xx = math.sqrt(max(.01, r * r - zz * zz)); box(g, -xx, xx, -.55, -.45, zs + zz - .03, zs + zz + .03, 'white')
def _loggia(g, a, zb, zt, v, cols, dep=2.3, single=True):
    """Recessed upper order: free columns in front of a windowed back wall."""
    m = 'stone_plain'; b = -dep; quad(g, [[-a, 0, zb], [a, 0, zb], [a, b, zb], [-a, b, zb]], m); quad(g, [[-a, 0, zt], [a, 0, zt], [a, b, zt], [-a, b, zt]], m)
    if single: [quad(g, [[q * a, 0, zb], [q * a, b, zb], [q * a, b, zt], [q * a, 0, zt]], m) for q in (-1, 1)]
    n = max(1, round(2 * a / 3.0)); c = 2 * a / n; H = zt - zb; ho = [(-a + c * (i + .5) - .7, -a + c * (i + .5) + .7, zb + p * H, zb + q * H) for i in range(n) for p, q in ((.12, .44), (.55, .82))]
    wall(g, -a, a, zb, zt, ho, 'stone', .25, b)
    for i, (x, y, z0, z1) in enumerate(ho): _white(g, x, y, z0, z1, v + i, i % 3, (1,) * (4 if i % 2 == 0 else 3), b - .18); sill(g, x, y, z0, b)
    c = column(round(H, 2), .47, 'tuscan', 0, m)
    for u in cols: g.merge(c, (u, -.62, zb))
    balustrade(g, -a, a, zb, .95, -.62, mat=m) if not single else rail(g, -a, a, zb, -.2, .95)
@lru_cache(None)
def quadrant_pavilion(w, v):
    """Terminal pavilion: great arch below, two columns in antis above."""
    g = G(); h = w / 2; r = min(2.75, h - 1.15); _qarch(g, w, v, r, 3.5); zb, zt = Q['f1'] + .95, 17.9; a = r - .05
    for q in (-1, 1): x, y = (a, h) if q > 0 else (-h, -a); rusticated(g, x, y, Q['f1'], Q['top'], .14, course=.5, gap=.045)
    box(g, -a, a, -2.4, .1, Q['f1'], zb, 'stone'); _loggia(g, a, zb, zt, v, (-a * .42, a * .42)); box(g, -a, a, -2.4, .08, zt, Q['top'], 'stone'); sweep(g, STRING(zt + .3, .22, .16), [-a, a], 'stone_plain'); _qtop(g, h, w); return g
def quadrant_screen(w, v):
    """Piccadilly Hotel section: arcade below, paired giant columns in front of the recessed wall."""
    g = G(); h = w / 2; r = min(2.35, h - .8); _qarch(g, w, v, r, 3.65); zb, zt = Q['f1'] + .3, 17.9; box(g, -h, h, -2.4, .1, Q['f1'], zb, 'stone'); _loggia(g, h, zb, zt, v, (-h + .62, h - .62), single=False); box(g, -h, h, -2.4, .08, zt, Q['top'], 'stone'); sweep(g, STRING(zt + .3, .22, .16), [-h, h], 'stone_plain'); _qtop(g, h, w); return g
def quadrant_trim(g, u):
    m = 'stone_plain'; sweep(g, STRING(Q['f1'] - .32, .34, .34), u, m); sweep(g, STRING(Q['top'], .3, .24), u, m); sweep(g, CORNICE(Q['ent'] - .9, .9, 1.3), u, m); sweep(g, [(-.3, Q['ent']), (1.32, Q['ent']), (1.32, Q['ent'] + .04), (-.3, Q['ent'] + .08)], u, 'lead')

# ------------------------------------------------------------------ Selfridges, 1909-28
# Levels from photograph 8063941003 (bay pitch 6.4 m, lens 1.6 m above the pavement); parapet cross-checks with the mapped 18.2 m total.
SF = dict(shop=3.35, pod=4.75, col=16.1, att=(17.3, 19.0), ent=20.1, par=20.75)
@lru_cache(None)
def selfridges_bay(w, v, last=False, entrance=False, end=False):
    """Giant fluted Ionic column per bay before a dark cast-iron window wall; plain piers below."""
    g = G(); h = w / 2; s = 'stone'; r = .76; pw = .72; o = h - pw; back = -1.45; m = 'stone_plain'
    for q in (-1, 1):
        a, b = (o, h) if q > 0 else (-h, -o); e0, e1 = (1, 0) if q > 0 else (0, 1); box(g, a, b, -.7, .1, .9, SF['shop'] - .1, s); box(g, a - .05 * e0, b + .05 * e1, -.7, .18, 0, .9, m)
        for p, z0, z1 in ((.05, 2.55, 2.64), (.04, 2.90, 3.0), (.1, 3.08, 3.2), (.15, 3.2, 3.33)): box(g, a - p * e0, b + p * e1, -.7, .1 + p, z0, z1, m)
    if not entrance: shop(g, -o, o, SF['shop'] - .05, v if v % 4 != 1 else 0, -.4, frame='bronze', base='granite', transom=2.75)
    else:
        room(g, -o, o, 0, SF['shop'], -2.4, 6); [box(g, x - .06, x + .06, -2.5, -2.3, 0, SF['shop'], 'bronze') for x in np.linspace(-o, o, 7)]; box(g, -o, o, -2.5, -2.2, 2.45, 2.65, 'bronze'); panel(g, -o, o, 0, SF['shop'], -2.4, 'shopglass'); [quad(g, [[q * o, 0, 0], [q * o, -2.4, 0], [q * o, -2.4, SF['shop']], [q * o, 0, SF['shop']]], s) for q in (-1, 1)]
        canopy(g, w)
    box(g, -h, h, -2.4, .04, SF['shop'], SF['pod'], s)
    if end: selfridges_end(g, h, v); return g
    z0, zt = SF['pod'], SF['col']; b = h - .62; wall(g, -h, h, z0, zt, [(-b, b, z0 + .3, zt - .3)], s, .3, back); fd = back - .1; H = (zt - .6 - z0) / 3; mt = 'bronze_green'; c = b * .52
    for k in range(3):
        a = z0 + .3 + k * H; q0 = a + (1.02 if k else .1)
        for i, (x, y) in enumerate(((-b, -c - .13), (-c + .13, c - .13), (c + .13, b))):    # wide centre light between narrow side lights
            framed_window(g, x, y, q0, a + H, fd, (1,), (2.3, 1) if i != 1 else (2.3, 1), mt, .08, .05, .1, blind=(.95 if (v + i + k) % 3 == 0 else blind(v + i, k))); room(g, x, y, a + .2, a + H - .1, back - .8, light=lit(v + i, k))
        for x in (-c, c): cbox(g, x - .13, x + .13, fd - .05, fd + .24, a, a + H, mt); cbox(g, x - .07, x + .07, fd + .2, fd + .3, a + .1, a + H - .1, mt)
        if k:
            box(g, -b, b, fd - .1, fd + .1, a, a + 1.02, mt); sweep(g, [(fd + .1, a + .9), (fd + .3, a + .95), (fd + .3, a + 1.02), (fd, a + 1.04)], [-b, b], mt); sweep(g, [(fd + .1, a - .02), (fd + .24, a + .02), (fd + .24, a + .12), (fd + .1, a + .14)], [-b, b], mt)
            for x, ww in ((-(b + c) / 2, (b - c) / 2 - .24), (0, c - .28), ((b + c) / 2, (b - c) / 2 - .24)): cbox(g, x - ww, x + ww, fd + .1, fd + .16, a + .24, a + .80, mt); boss(g, x, fd + .15, a + .52, [(1, 0), (.8, .05), (.4, .05), (0, .09)], .2, .2, mt)
    if entrance: clock(g, z0)
    col = column(round(zt - z0, 2), r); g.merge(col, (-h, -.62, z0)); last and g.merge(col, (h, -.62, z0)); _sftop(g, h, w); return g
def _sftop(g, h, w):
    """Attic storey over the order: framed centre light, narrow side lights, wreathed oval over every column, mutule cornice, low parapet."""
    s = 'stone_plain'; z0, z1 = SF['att']; c = min(.8, h * .27); ho = [(-c, c, z0, z1), (-h * .73, -h * .73 + .62, z0, z1), (h * .73 - .62, h * .73, z0, z1)]; wall(g, -h, h, SF['col'] + 1.0, SF['ent'] - .75, ho, 'stone', .28)
    for i, (a, b, x, y) in enumerate(ho): framed_window(g, a, b, x, y, -.2, (1, 1) if i == 0 else (1,), (1,), 'bronze_green', .06, .04, .08, blind=blind(i * 3, 1)); room(g, a - .1, b + .1, x - .1, y + .1, -.4, 4, lit(i, 3))
    for q in (-1, 1): box(g, q * c - (.2 if q < 0 else 0), q * c + (.2 if q > 0 else 0), -.02, .1, z0 - .16, z1 + .2, s); cbox(g, q * c - (.13 if q < 0 else -.05), q * c + (.13 if q > 0 else -.05), .1, .15, z0 - .1, z1 + .12, s)
    box(g, -c, c, -.02, .1, z1, z1 + .2, s); box(g, -c - .25, c + .25, -.02, .2, z0 - .22, z0 - .06, s); n = max(4, round(w / .8)); coffers = [(-h + w * (i + .5) / n) for i in range(n)]
    for x in coffers: boss(g, x, -.02, SF['col'] + .5, [(1, 0), (.7, .03), (0, .05)], .1, .1, s, 12)
    cartouche(g, -h, (z0 + z1) / 2 + .02, .04, .50, .70); dentils(g, -h, h, SF['ent'] - .95, .16, 0, .30, s); modillions(g, -h, h, SF['ent'] - .74, .30, .1, .85, max(3, round(w / .72)), s)
    box(g, -h, h, -.5, -.12, SF['ent'], SF['par'], s); box(g, -h, h, -.56, -.06, SF['par'] - .1, SF['par'], s); [box(g, x - .16, x + .16, .62, .8, SF['ent'] + .02, SF['ent'] + .26, s) for x in np.linspace(-h, h, 5)[:-1] + w / 8]
def canopy(g, w, dep=3.1):
    """1930s bronze canopy: gilt fringe over a backlit honeycomb soffit."""
    h = w / 2 + .5; z = 3.45; box(g, -h, h, 0, dep, z + .08, z + .55, 'black'); box(g, -h, h, dep - .03, dep + .03, z - .06, z + .62, 'bronze')
    for i in range(int(2 * h / .22)): x = -h + .11 + i * .22; g.add([[x - .08, dep + .035, z + .12], [x + .08, dep + .035, z + .12], [x, dep + .09, z - .10], [x, dep + .06, z + .34]], [[0, 2, 1], [0, 1, 3]], 'gold')
    quad(g, [[-h, 0, z + .07], [h, 0, z + .07], [h, dep, z + .07], [-h, dep, z + .07]], 'soffit'); a = .42; dx, dy = 1.5 * a, math.sqrt(3) * a
    for i in range(int(2 * h / dx) + 1):
        for j in range(int(dep / dy) + 1):
            cx, cy = -h + i * dx, (j + .5 * (i % 2)) * dy; P = [(cx + a * math.cos(t), cy + a * math.sin(t)) for t in np.arange(4) * math.pi / 3]
            for (x0, y0), (x1, y1) in zip(P, P[1:]):
                if all(-h < x < h for x in (x0, x1)) and all(0 < y < dep for y in (y0, y1)): tube(g, [(x0, y0, z + .05), ((x0 + x1) / 2, (y0 + y1) / 2, z + .05), (x1, y1, z + .05)], .018, 'black', 4)
    for q in (-1, 1): tube(g, [(q * h * .8, dep - .2, z + .5), (q * h * .8, 1.6, 4.4), (q * h * .8, .1, 5.3)], .03, 'bronze')
def clock(g, z0):
    """The Queen of Time group over the door, simplified to its masses."""
    box(g, -.9, .9, -.9, .5, z0, z0 + .5, 'stone_plain'); lathe(g, [(.42, 0), (.35, .5), (.22, .9), (.2, 1.7), (.3, 2.0), (.34, 2.2), (.12, 3.1), (.1, 3.6), (.13, 3.7), (.1, 3.95), (0, 4.05)], 18, 'bronze', (0, .1, z0 + .5)); boss(g, 0, .3, z0 + 5.1, [(1, 0), (1, .25), (.86, .3), (.84, .24), (0, .24)], .62, .62, 'gold', 32); boss(g, 0, .55, z0 + 5.1, [(1, 0), (0, .01)], .5, .5, 'signcream', 32); box(g, -.12, .12, .1, .34, z0 + 3.6, z0 + 4.55, 'bronze')
    for a, l in ((1.1, .3), (2.5, .42)): tube(g, [(0, .58, z0 + 5.1), (l * .5 * math.cos(a), .58, z0 + 5.1 + l * .5 * math.sin(a)), (l * math.cos(a), .58, z0 + 5.1 + l * math.sin(a))], .018, 'black', 5)
    for q in (-1, 1): tube(g, [(q * .2, .1, z0 + 2.9), (q * .8, .1, z0 + 3.3), (q * 1.05, .1, z0 + 3.0)], .09, 'bronze', 7)
def selfridges_end(g, h, v):
    s = 'stone'; o = 1.35; z = SF['pod']
    for q in (-1, 1): a, b = (o, h) if q > 0 else (-h, -o); F.rusticated(g, a, b, z, SF['col'], .06, course=.62)
    H = (SF['col'] - z) / 3; ho = [(-o + .3, o - .3, z + k * H + .8, z + (k + 1) * H - .7) for k in range(3)]; wall(g, -o, o, z, SF['col'], ho, s, .35)
    for k, (a, b, c, e) in enumerate(ho): framed_window(g, a, b, c, e, -.25, (1, 1), (2, 1), 'bronze_green', blind=blind(v, k)); room(g, a - .2, b + .2, c - .2, e + .2); box(g, a - .2, b + .2, 0, .16, c - .18, c, s); pediment(g, a - .25, b + .25, e + .3, .42, 0, .3, s, seg=k == 1)
    _sftop(g, h, 2 * h)
def selfridges_trim(g, u):
    m, c, p, e = 'stone_plain', SF['col'], SF['pod'], SF['ent']; sweep(g, STRING(p - .34, .34, .42), u, m); sweep(g, STRING(SF['shop'] + .02, .16, .12), u, m)
    sweep(g, [(-1.9, c), (.26, c), (.26, c + .26), (.31, c + .28), (.31, c + .56), (.36, c + .60), (.44, c + .70), (.5, c + .74), (.5, c + .86), (.1, c + 1.0), (-1.9, c + 1.0)], u, m)
    sweep(g, CORNICE(e - .95, .95, 1.2), u, m); sweep(g, [(-.8, e), (1.22, e), (1.22, e + .04), (-.8, e + .1)], u, 'lead')

# ------------------------------------------------------------------ Oxford Circus station, Leslie Green 1906, with offices over
ST = dict(shop=3.9, spr=5.35, cor=8.4, f=(3.7, 3.5, 3.3, 3.1), par=23.2)
@lru_cache(None)
def station_bay(w, v):
    """Ox-blood faience: shop, name frieze, great semicircular mezzanine window, dentil cornice."""
    g = G(); h = w / 2; m = 'oxblood'; r = min(2.35, h - .55); pw = h - r
    for q in (-1, 1): a, b = (r, h) if q > 0 else (-h, -r); box(g, a, b, -.6, .1, 0, ST['spr'], m); box(g, a, b, -.6, .16, 0, .5, 'granite')
    shop(g, -r, r, ST['shop'], v, -.3); box(g, -r, r, -.5, .04, ST['shop'], ST['spr'] - .2, m); box(g, -r, r, -.1, .08, ST['shop'] + .25, ST['shop'] + .3, m); box(g, -r, r, -.1, .1, ST['spr'] - .28, ST['spr'] - .16, m)
    A = arch_wall(g, -h, h, ST['spr'] - .16, ST['cor'] - .3, 0, r, m, .45, .04, 32); B = A.copy(); g.add(np.c_[B[:, 0], np.full(len(B), -.3), B[:, 1]], earcut.triangulate_float64(B, np.array([len(B)], np.uint32)).reshape(-1, 3), 'glass'); room(g, -r, r, ST['spr'], ST['cor'] - .4, -.7, 4)
    t = np.linspace(0, math.pi, 33); [tube(g, np.c_[(r + e) * np.cos(t), np.full(33, d), ST['spr'] - .16 + (r + e) * np.sin(t)], x, m, 8) for e, d, x in ((.1, .06, .07), (.3, .05, .05))]
    for x in np.linspace(-r, r, 6)[1:-1]: box(g, x - .035, x + .035, -.36, -.24, ST['spr'] - .16, ST['spr'] - .16 + math.sqrt(r * r - x * x), 'white')
    for zz in (.8, 1.55): xx = math.sqrt(max(.01, r * r - zz * zz)); box(g, -xx, xx, -.36, -.25, ST['spr'] - .16 + zz - .03, ST['spr'] - .16 + zz + .03, 'white')
    box(g, -h, h, -.4, .1, ST['cor'] - .3, ST['cor'], m); dentils(g, -h, h, ST['cor'] - .14, .16, .1, .34, m); sweep(g, STRING(ST['cor'], .34, .5), [-h, h], m, caps=False); z = ST['cor'] + .34
    for k, H in enumerate(ST['f']):
        W = [(-w / 4 - .72, -w / 4 + .72), (w / 4 - .72, w / 4 + .72)]; z0, z1 = z + .75, z + H - .4; wall(g, -h, h, z, z + H, [(a, b, z0, z1) for a, b in W], 'stone', .25)
        for i, (a, b) in enumerate(W): framed_window(g, a, b, z0, z1, -.18, (1, 1), (1,), 'white', .06, .04, .08, True, blind(v + i, k)); room(g, a, b, z0, z1, -.6, 4, lit(v + i, k)); sill(g, a, b, z0)
        for x in (-h, h): cbox(g, max(-h, x - .22), min(h, x + .22), 0, .1, z, z + H, 'stone_plain')
        z += H
    dentils(g, -h, h, z + .3, .16, 0, .3, 'stone_plain'); sweep(g, CORNICE(z, .8, .7), [-h, h], 'stone_plain', caps=False); box(g, -h, h, -.3, 0, z + .8, ST['par'], 'stone_plain'); return g

# ------------------------------------------------------------------ skyline
@lru_cache(None)
def tower_bay(w=3.6, floors=11, H=3.2):
    """1960s slab of the London College of Fashion: concrete fins, white spandrels, ribbon casements."""
    g = G(); h = w / 2; m = 'concrete'
    for k in range(floors):
        z = k * H; box(g, -h, h, -.3, 0, z, z + 1.0, 'stone_white'); framed_window(g, -h, h, z + 1.0, z + H, -.12, (1, 1, 1, 1), (1, 2.6), 'steel', .06, .05, blind=blind(k * 3 + int(w * 10), k)); room(g, -h, h, z + .8, z + H, -.5, 4, lit(k * 5, k))
    for x in (-h, 0): cbox(g, x - .09, x + .09, -.3, .2, 0, floors * H + .3, m)
    box(g, -h, h, -.4, .3, floors * H, floors * H + 1.1, m); return g
def plant_bay(w=3.6, H=7.5):
    """Windowless ribbed plant storey on the taller slab."""
    g = G(); h = w / 2; box(g, -h, h, -.4, .05, 0, H, 'concrete')
    for i in range(6): x = -h + w * (i + .5) / 6; cbox(g, x - .12, x + .12, .05, .4, 0, H + .15, 'stone_white')
    return g
def all_souls():
    """Nash's All Souls, Langham Place: ringed Ionic portico, colonnaded drum and needle spire. Origin at ground centre."""
    g = G(); m = 'stone'; lathe(g, [(7.6, 0), (7.6, .5), (7.1, .5), (7.1, 1.0)], 48, m); lathe(g, [(4.6, 1), (4.6, 9.2)], 48, m); c = column(7.6, .46, 'ionic', 0, m)
    for i in range(12): a = 2 * math.pi * i / 12; g.merge(c, (6.3 * math.cos(a), 6.3 * math.sin(a), 1.0))
    lathe(g, [(0, 8.6), (6.7, 8.6), (6.7, 9.3), (6.8, 9.35), (6.8, 9.9), (7.4, 10.1), (7.4, 10.4), (6.6, 10.5), (6.6, 11.6), (4.4, 11.6), (4.4, 12.6), (4.1, 12.6), (4.1, 13.2)], 48, m); lathe(g, [(2.3, 13), (2.3, 18.4)], 32, m); c = column(4.9, .3, 'tuscan', 0, m)
    for i in range(14): a = 2 * math.pi * i / 14; g.merge(c, (3.4 * math.cos(a), 3.4 * math.sin(a), 13.2))
    lathe(g, [(0, 18.0), (3.75, 18.0), (3.75, 18.7), (4.2, 18.9), (4.2, 19.15), (3.4, 19.2), (3.1, 19.8), (2.5, 20.2), (1.5, 29), (.7, 37.2), (.12, 41.5), (0, 41.6)], 40, m); box(g, -8, 8, -30, -3, 0, 12.4, 'brick_yellow'); box(g, -8.3, 8.3, -30.3, -3, 12.4, 13.2, m); return g
