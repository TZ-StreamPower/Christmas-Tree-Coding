"""London vehicles. Local frame: +x forward, y left, z up, origin on the road under the centre."""
import math
from functools import lru_cache
import numpy as np, bpy
from geom import *; import blend

def wheel(g, x, y, r, w, side, hub='steel'):
    q = G(); lathe(q, [(r * .55, 0), (r * .62, .02), (r * .93, .02), (r, .06), (r, w - .05), (r * .93, w), (r * .6, w)], 36, 'tyre'); lathe(q, [(0, .05), (r * .18, .05), (r * .2, .0), (r * .28, .0), (r * .3, .07), (r * .52, .05), (r * .57, 0), (r * .6, .01)], 36, hub)
    for i in range(10): a = 2 * math.pi * i / 10; lathe(q, [(.016, -.02), (.016, .02), (0, -.02)], 8, hub, (r * .24 * math.cos(a), r * .24 * math.sin(a), 0))
    V = np.concatenate(q.V); s = side; P = np.c_[x + V[:, 0], y - s * V[:, 2], r + V[:, 1]]; F = np.concatenate(q.F); g.V.append(P); g.F.append(np.where(F >= 0, F + g.n, -1)); g.M += q.M; g.S += q.S; g.n += len(P)
def rrect(L, W, rf, rr, n=8):
    """Rounded plan, clockwise from the rear-left so Path normals point outward."""
    P = []
    for cx, cy, r, a in ((L / 2 - rf, W / 2 - rf, rf, 90), (L / 2 - rf, -W / 2 + rf, rf, 0), (-L / 2 + rr, -W / 2 + rr, rr, -90), (-L / 2 + rr, W / 2 - rr, rr, 180)):
        for t in np.linspace(a, a - 90, n): P.append((cx + r * math.cos(math.radians(t)), cy + r * math.sin(math.radians(t))))
    return np.array(P[::-1])
def put_path(g, q, path):
    P = path(np.concatenate(q.V)); F = np.concatenate(q.F); g.V.append(P); g.F.append(np.where(F >= 0, F + g.n, -1)); g.M += q.M; g.S += q.S; g.n += len(P)

@lru_cache(None)
def bus():
    g = G(); L, W = 11.2, 2.52; R = rrect(L, W, .62, .42); p = Path(R, closed=True); u = p.u; q = G(); red = 'bus_red'
    band = lambda pr, m: sweep(q, pr, u, m, caps=False, smooth=False)
    band([(-.03, .3), (0, .33), (0, .52)], 'bus_grey'); band([(0, .52), (.012, .54), (.012, 1.24), (0, 1.27)], red); band([(0, 2.32), (.012, 2.35), (.012, 2.98), (0, 3.0)], red); band([(0, 3.92), (.01, 3.94), (.0, 4.1), (-.06, 4.24), (-.17, 4.34), (-.36, 4.4)], red)
    top = p(np.c_[u[:-1], np.full(len(u) - 1, -.36), np.full(len(u) - 1, 4.4)]); g.add(np.r_[top, [[0, 0, 4.43]]], [[i, (i + 1) % len(top), len(top)] for i in range(len(top))], red, True)
    # glazing: continuous bands, dark pillars, wrapped round the nose
    for z0, z1 in ((1.27, 2.32), (3.0, 3.92)):
        for a, b in zip(u, u[1:]):
            n = max(1, round((b - a) / 1.36)); s = (b - a) / n
            for i in range(n):
                quad(q, [[a + s * i, -.012, z0], [a + s * (i + 1), -.012, z0], [a + s * (i + 1), -.012, z1], [a + s * i, -.012, z1]], 'busglass')
                if b - a > 1: box(q, a + s * i - .045, a + s * i + .045, -.06, .002, z0, z1, 'black')
    put_path(g, q, p)
    for z in (.42, 2.42): box(g, -L / 2 + .15, L / 2 - .25, -W / 2 + .06, W / 2 - .06, z - .04, z, 'bus_floor')
    for z in (2.3, 4.28): box(g, -L / 2 + .3, L / 2 - .5, -W / 2 + .1, W / 2 - .1, z - .02, z, 'bus_cream'); [box(g, -L / 2 + .8, L / 2 - 1, y - .04, y + .04, z - .05, z - .025, 'lamp') for y in (-.72, .72)]
    for z in (.42, 2.42):
        for i in range(10):
            x = -4.6 + i * .95
            if z < 1 and x > 2.6: continue
            for y in (-.88, -.44, .44, .88): box(g, x, x + .42, y - .2, y + .2, z + .36, z + .46, 'seat'); box(g, x - .09, x, y - .2, y + .2, z + .36, z + 1.02, 'seat')
            for y in (-.24, .24): tube(g, [(x, y, z + .9), (x, y, z + 1.82)], .017, 'paint_yellow')
    # doors on the nearside (left), driver bulkhead, nose
    for x in (3.55, -1.0): box(g, x - .62, x + .62, W / 2 - .02, W / 2 + .016, .38, 2.28, 'black'); [box(g, x + a, x + b, W / 2 + .012, W / 2 + .02, .55, 2.18, 'busglass_o') for a, b in ((-.56, -.04), (.04, .56))]
    f = L / 2; box(g, f - .1, f + .02, -.98, .98, 2.42, 2.86, 'black'); box(g, f - .1, f + .012, -.98, .98, .42, .72, 'bus_grey')
    for y in (-.92, .92): q = G(); lathe(q, [(.13, 0), (.12, .03), (0, .045)], 20, 'headlamp'); V = np.concatenate(q.V); g.add(np.c_[f - .02 + V[:, 2], y * .93 + V[:, 0], .84 + V[:, 1]], np.concatenate(q.F), 'headlamp', True)
    for y in (-1.12, 1.12): box(g, -f - .008, -f + .1, y - .06, y + .06, 1.0, 1.24, 'tail'); box(g, -f - .008, -f + .1, y - .06, y + .06, .8, .92, 'indicator')
    for y in (-1, 1): tube(g, [(f - .35, y * 1.24, 2.45), (f + .16, y * 1.42, 2.4), (f + .2, y * 1.44, 2.25)], .02, 'black'); cbox(g, f + .1, f + .22, y * 1.44 - .11, y * 1.44 + .11, 1.86, 2.26, 'black')
    box(g, f - .02, f + .02, -.26, .26, .5, .61, 'signwhite')
    for x in (f - 2.75, -f + 2.9):
        for s in (-1, 1):
            t = np.linspace(0, math.pi, 17); y = s * (W / 2 + .014); c = [[x + .57 * math.cos(a), y, .48 + .57 * math.sin(a)] for a in t]; g.add(c + [[x + .57, y, .3], [x - .57, y, .3], [x, y, .48]], [[i, i + 1, 19] for i in range(16)] + [[17, 0, 19], [16, 18, 19], [18, 17, 19]], 'black'); wheel(g, x, s * (W / 2 + .03), .48, .3, s)
    return g

def loft_car(L, W, zt, zb, belt, wx, rail_=.14, paint='cab_black', wheels=.33, axle=None, chrome=True):
    """zt: silhouette [(x,z)], belt: waist height, wx: [(x0,x1)] side-glass ranges measured from the nose."""
    g = G(); xs = np.unique(np.r_[np.linspace(0, L, 70), [p[0] for p in zt], np.ravel(wx)]); T = np.interp(xs, *np.array(zt).T); nose = lambda x: W / 2 * (1 - .32 * max(0, 1 - x / .75) ** 2.4 - .22 * max(0, 1 - (L - x) / .5) ** 2.4)
    rows = []; tb = np.r_[0, .08, .35, .65, 1]; tg = np.linspace(0, 1, 7)[1:]
    for x, t in zip(xs, T):
        w = nose(x); b = min(belt, t - .06); r = []
        for k in tb: r.append((w * (.93 + .07 * math.sin(min(1, k * 1.5) * math.pi / 2)) - .03 * (k == 1), zb + (b - zb) * k))
        for k in tg: y = (w - .03) * (1 - .16 * k ** 1.3 * min(1, (t - b) / .7)); r.append((y * (1 - max(0, k - .7) / .3 * .2), b + (t - b) * (1 - (1 - k) ** 1.35)))
        r.append((0, t + .025)); rows.append(r)
    A = np.array(rows); n, m, _ = A.shape
    for s in (-1, 1):
        V = np.stack([L / 2 - np.repeat(xs, m), s * A[:, :, 0].ravel(), A[:, :, 1].ravel()], -1); F, M = [], []
        for i in range(n - 1):
            xm = (xs[i] + xs[i + 1]) / 2; slope = abs(T[i + 1] - T[i]) / (xs[i + 1] - xs[i])
            for j in range(m - 1):
                zz = A[i:i + 2, j:j + 2, 1].mean(); side = 5 <= j <= 8 and any(a < xm < b for a, b in wx) and zz > belt + .02; scr = slope > .45 and zz > belt + .03 and j >= 5 and .8 < xm < L - .12
                F.append((i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1)); M.append('carglass' if side or scr else paint)
        F = np.array(F); M = np.array(M)
        for k in set(M): g.add(V, F[M == k], str(k), True)
        for i in (0, n - 1): c = V[i * m:(i + 1) * m]; g.add(np.r_[c, [[c[0, 0], 0, c[0, 2]]]], [[a, a + 1, m] for a in range(m - 1)], paint)
    box(g, -L / 2 + .3, L / 2 - .3, -W / 2 + .15, W / 2 - .15, zb - .05, zb + .1, 'black'); ax = axle or (.85, L - .95)
    for x in ax:
        for s in (-1, 1):
            t = np.linspace(-.25, math.pi + .25, 19); r = wheels * 1.2; y = s * (nose(x) + .006); g.add([[L / 2 - x + r * math.cos(a), y, wheels + r * math.sin(a)] for a in t] + [[L / 2 - x, y, wheels]], [[i, i + 1, 19] for i in range(18)], 'black'); wheel(g, L / 2 - x, s * (nose(x) + .012), wheels, .2, s)
    f = L / 2
    for s in (-1, 1):
        q = G(); lathe(q, [(.12, 0), (.11, .05), (.06, .09), (0, .1)], 20, 'headlamp'); V = np.concatenate(q.V); g.add(np.c_[f - .16 + V[:, 2], s * W * .335 + V[:, 0] * 1.25, belt * .64 + V[:, 1] * .8], np.concatenate(q.F), 'headlamp', True); box(g, -f + .02, -f + .14, s * W * .36 - .07, s * W * .36 + .07, belt * .66, belt * .92, 'tail'); cbox(g, f - 1.55, f - 1.42, s * (W / 2 + .1) - .09, s * (W / 2 + .1) + .09, belt + .02, belt + .18, paint)
    for i in range(9): box(g, f - .1, f - .035, -.33 + i * .074, -.30 + i * .074, belt * .42, belt * .62, 'steel')
    box(g, f - .06, f - .02, -.38, .38, belt * .62, belt * .65, 'steel'); box(g, f - .05, f - .01, -.26, .26, zb + .12, zb + .23, 'signwhite'); box(g, -f + .01, -f + .05, -.26, .26, zb + .34, zb + .45, 'paint_yellow'); return g
@lru_cache(None)
def cab(paint='cab_black'):
    g = loft_car(4.86, 1.87, [(0, .72), (.12, .95), (.5, 1.07), (1.2, 1.16), (1.35, 1.2), (2.02, 1.79), (2.5, 1.87), (3.7, 1.87), (4.3, 1.8), (4.72, 1.22), (4.86, .85)], .26, 1.12, [(1.62, 2.32), (2.4, 3.42), (3.5, 4.1)], paint=paint, wheels=.35, axle=(.82, 3.8)); cbox(g, .22, .38, -.3, .3, 1.88, 2.02, 'black'); box(g, .375, .385, -.25, .25, 1.905, 1.995, 'taxi'); return g
@lru_cache(None)
def car(k):
    if k % 2: return loft_car(4.5, 1.86, [(0, .62), (.1, .82), (.6, .95), (1.15, 1.02), (1.95, 1.56), (2.4, 1.64), (3.6, 1.6), (4.2, 1.2), (4.5, .85)], .22, 1.0, [(1.7, 2.45), (2.53, 3.45)], paint=('car_grey', 'car_white', 'car_blue')[k % 3], wheels=.34)
    return loft_car(4.75, 1.82, [(0, .58), (.1, .74), (.7, .87), (1.3, .95), (2.15, 1.4), (2.6, 1.44), (3.3, 1.38), (4.1, 1.04), (4.75, .92)], .18, .93, [(1.9, 2.6), (2.67, 3.4)], paint=('car_black', 'car_grey', 'car_white')[k % 3], wheels=.33)
@lru_cache(None)
def van():
    g = loft_car(5.4, 2.0, [(0, .7), (.1, .95), (.65, 1.1), (1.0, 1.25), (1.75, 2.2), (2.1, 2.32), (5.2, 2.32), (5.4, 1.6)], .28, 1.2, [(1.35, 2.15)], paint='car_white', wheels=.35, axle=(.95, 4.3)); return g

_font = {}
def text(s, size, mat, M, col=None):
    """Extruded lettering; matrix maps text x,y to world."""
    c = bpy.data.curves.new('t', 'FONT'); c.body, c.size, c.align_x, c.align_y, c.extrude = s, size, 'CENTER', 'CENTER', .004; c.materials.append(blend.material(mat)); return blend.link(c, m=M, col=col)
def place(C, kind, x, y, heading, blind=None):
    fn = {'bus': bus, 'cab': cab, 'van': van}.get(kind) or (lambda: car(int(kind[3:]))); a = math.radians(heading); c, s = math.cos(a), math.sin(a); from street import ROAD_Z as z; o = blend.link(C.mesh(('veh', kind), fn), m=[[c, -s, 0, x], [s, c, 0, y], [0, 0, 1, z], [0, 0, 0, 1]], col=C.col)
    if kind == 'bus' and blind:
        for t, sz, w in ((blind[0], .36, -.66), (blind[1], .19, .28)): p = (x + c * 5.625 + s * -w, y + s * 5.625 - c * -w); text(t, sz, 'blindtext', [[-s, 0, c, p[0]], [c, 0, s, p[1]], [0, 1, 0, z + 2.64], [0, 0, 0, 1]], C.col)
    return o
