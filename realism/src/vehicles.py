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

def auto(L, W, zb, body, roof, wins, axle, paint, wheels=.33, glass_y=.07, tumble=.17, nose=(.85, .34, 2.3), tail=(.55, .24, 2.3)):
    """Smooth car: lofted lower body with round wheel arches, plus a separate greenhouse with flush glazing.
    body / roof are side silhouettes [(x from nose, z)]; wins are side-glass spans."""
    from scipy.interpolate import PchipInterpolator as PC
    g = G(); H = PC(*np.array(body, float).T); R = PC(*np.array(roof, float).T); X = np.unique(np.r_[np.linspace(0, .3, 16) ** 1.4 / .3 ** .4, np.arange(.3, L - .2, .035), np.linspace(L - .2, L, 9)]); ra = wheels + .055
    hw = lambda x: W / 2 * (1 - nose[1] * np.clip(1 - x / nose[0], 0, 1) ** nose[2] - tail[1] * np.clip(1 - (L - x) / tail[0], 0, 1) ** tail[2])
    k = np.r_[np.linspace(0, 1, 15), np.linspace(1.12, 2, 7)]; ry = PC([0, .12, .35, .6, .82, .93, 1.0], [.90, .965, .995, 1.0, .985, .955, .87]); rz = PC([0, .12, .35, .6, .82, .93, 1.0], [0, .12, .36, .62, .87, .965, 1.0])
    for s in (-1, 1):
        V = np.zeros((len(X), len(k), 3)); h = H(X); w = hw(X); V[:, :, 0] = X[:, None]; low = k <= 1
        V[:, low, 1] = w[:, None] * ry(k[low]); V[:, low, 2] = zb + (h - zb)[:, None] * rz(k[low]); y = .87 * (2 - k[~low]); V[:, ~low, 1] = w[:, None] * y; V[:, ~low, 2] = h[:, None] + .035 * (1 - (y / .87) ** 2)
        side = np.arange(len(k)) < 12; dead = np.zeros(V.shape[:2], bool)
        for ax in axle:                                        # vertices inside an arch are pushed on to its rim, wholly inside faces dropped
            dx, dz = V[:, :, 0] - ax, V[:, :, 2] - wheels; d = np.hypot(dx, dz); q = (d < ra) & side; dead |= q; d = np.maximum(d, 1e-6); f = ra / d; V[:, :, 0] = np.where(q, ax + dx * f, V[:, :, 0]); V[:, :, 2] = np.where(q, wheels + dz * f, V[:, :, 2])
        n, m = V.shape[:2]; i, j = np.meshgrid(np.arange(n - 1), np.arange(m - 1), indexing='ij'); i, j = i.ravel(), j.ravel(); F = np.c_[i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1]; F = F[~dead.ravel()[F].all(1)]
        P = np.stack([L / 2 - V[:, :, 0], s * V[:, :, 1], V[:, :, 2]], -1).reshape(-1, 3); g.add(P, F, paint, True)
        for e in (0, n - 1): c = P[e * m:(e + 1) * m]; g.add(np.r_[c, [[c[0, 0], 0, (c[0, 2] + c[-1, 2]) / 2], [c[0, 0], 0, c[0, 2]]]], [[a, a + 1, m] for a in range(m - 1)] + [[m + 1, 0, m]], paint)
        # greenhouse
        x0, x1 = roof[0][0], roof[-1][0]; Xg = np.unique(np.r_[np.linspace(x0, x1, 64), np.ravel(wins)]); r = R(Xg); b = H(Xg) - .01; wb = hw(Xg) * .925; t = np.r_[0, .06, .30, .60, .86, .95, 1.0]; top = np.array([1, .97, .93, .85, .6, .3, 0]); rise = np.clip(r - b, .002, None); wr = wb - tumble * np.clip(rise / .62, 0, 1) ** 1.1
        S = np.zeros((len(Xg), 14, 3)); S[:, :, 0] = Xg[:, None]; S[:, :7, 1] = wb[:, None] + (wr - wb)[:, None] * t; S[:, :7, 2] = b[:, None] + (rise - np.minimum(.07, rise * .3))[:, None] * t; S[:, 7:, 1] = wr[:, None] * top; S[:, 7:, 2] = r[:, None] + .03 * (1 - top ** 2) - np.minimum(.07, rise * .3)[:, None] * np.clip((top - .85) / .15, 0, 1) ** 1.7
        P = np.stack([L / 2 - S[:, :, 0], s * S[:, :, 1], S[:, :, 2]], -1).reshape(-1, 3); rt = R(np.linspace(x0, x1, 200)).max()
        fm = {}
        for i in range(len(Xg) - 1):
            xm = (Xg[i] + Xg[i + 1]) / 2; rake = r[i] < rt - .07 or r[i + 1] < rt - .07
            for j in range(13):
                sidegl = 1 <= j <= 3 and any(a < xm < b_ for a, b_ in wins) and rise[i] > .16; scr = j >= 9 and rake
                fm.setdefault('carglass' if sidegl or scr else 'black' if 1 <= j <= 3 and rise[i] > .16 and wins[0][0] < xm < wins[-1][1] else paint, []).append((i * 14 + j, (i + 1) * 14 + j, (i + 1) * 14 + j + 1, i * 14 + j + 1))
        for mt, fs in fm.items(): g.add(P, fs, mt, True)
        for ax in axle:
            t_ = np.linspace(-.35, math.pi + .35, 25); y = s * (float(hw(ax)) - .012); tube(g, [(L / 2 - ax + ra * math.cos(a), y, wheels + ra * math.sin(a)) for a in t_], .014, 'black' if paint == 'cab_black' else paint, 6); y = s * (float(hw(ax)) - .30); g.add([[L / 2 - ax + ra * 1.05 * math.cos(a), y, wheels + ra * 1.05 * math.sin(a)] for a in t_] + [[L / 2 - ax, y, wheels]], [[i, i + 1, 25] for i in range(24)], 'black'); wheel(g, L / 2 - ax, s * (float(hw(ax)) - .025), wheels, .21, s)
        d0 = wins[0][0] + .02                                   # shut lines, handles, mirrors
        for xd in (d0, wins[0][1] + .03, min(wins[-1][1], axle[1] - .1)): zz = np.linspace(zb + .1, float(H(xd)) - .03, 10); fr = (zz - zb) / (float(H(xd)) - zb); tube(g, [(L / 2 - xd, s * (float(hw(xd)) * float(ry(PC([0, .12, .36, .62, .87, .965, 1.0], [0, .12, .35, .6, .82, .93, 1.0])(f))) + .0005), z) for z, f in zip(zz, fr)], .005, 'black', 4)
        for xd in (wins[0][1] - .16, min(wins[-1][1], axle[1] - .1) - .16): z = float(H(xd)) * .86; cbox(g, L / 2 - xd - .09, L / 2 - xd + .09, min(s * (float(hw(xd)) + .0), s * (float(hw(xd)) + .035)), max(s * (float(hw(xd)) + .0), s * (float(hw(xd)) + .035)), z - .016, z + .016, 'steel' if paint != 'cab_black' else 'black')
        q = G(); lathe(q, [(0, -.07), (.07, -.055), (.1, 0), (.095, .05), (0, .055)], 16, paint); V_ = np.concatenate(q.V); mx = L / 2 - wins[0][0] - .22; yy = s * (float(hw(wins[0][0])) + .10); g.add(np.c_[mx + V_[:, 2], yy + V_[:, 0] * 1.25, float(H(wins[0][0])) + .1 + V_[:, 1] * .85], np.concatenate(q.F), paint, True); box(g, mx - .02, mx + .02, min(yy, yy - s * .16), max(yy, yy - s * .16), float(H(wins[0][0])) + .02, float(H(wins[0][0])) + .06, 'black')
        box(g, -L / 2 + .015, -L / 2 + .16, s * float(hw(L - .1)) - .07 * (s > 0) - .03, s * float(hw(L - .1)) + .07 * (s < 0) + .03, body[-1][1] * .72, body[-1][1] * 1.02, 'tail')
    box(g, -L / 2 + .3, L / 2 - .3, -W / 2 + .3, W / 2 - .3, zb - .05, zb + .2, 'black'); box(g, -L / 2 - .005, -L / 2 + .03, -.26, .26, zb + .34, zb + .45, 'paint_yellow'); return g, hw, H
def plate_front(g, x, z): box(g, x, x + .015, -.26, .26, z, z + .11, 'signwhite'); box(g, x + .015, x + .017, -.21, -.02, z + .025, z + .085, 'black'); box(g, x + .015, x + .017, .03, .2, z + .025, z + .085, 'black')
def disc_x(g, x, y, z, r, mat, dep=.05, n=24, sy=1.0): q = G(); lathe(q, [(0, dep), (r * .6, dep * .9), (r * .95, dep * .3), (r, 0)], n, mat); V = np.concatenate(q.V); g.add(np.c_[x + V[:, 2], y + V[:, 0] * sy, z + V[:, 1]], np.concatenate(q.F), mat, True)
@lru_cache(None)
def cab(paint='cab_black'):
    """TX4 taxi, proportioned from photograph 5361604800."""
    L, W = 4.58, 1.82; g, hw, H = auto(L, W, .24, [(0, .72), (.05, .86), (.18, .95), (.7, 1.03), (1.35, 1.09), (2.4, 1.12), (3.6, 1.12), (4.3, 1.08), (4.5, .98), (4.58, .80)], [(1.18, 1.08), (1.5, 1.38), (1.85, 1.70), (2.2, 1.80), (3.0, 1.83), (3.7, 1.78), (4.05, 1.62), (4.3, 1.30), (4.42, 1.06)], [(1.62, 2.42), (2.52, 3.42), (3.52, 3.98)], (.80, 3.70), paint, .335, tumble=.13, nose=(.9, .30, 2.0))
    f = L / 2; cbox(g, f - .10, f + .035, -.34, .34, .50, .93, 'black', .02); [box(g, f + .03, f + .045, -.29 + i * .058, -.27 + i * .058, .54, .88, 'bus_grey') for i in range(11)]; tube(g, [(f + .035, y, .52 + .42 * math.sqrt(max(0, 1 - (y / .35) ** 6))) for y in np.linspace(-.35, .35, 25)], .012, 'steel', 6); box(g, f + .03, f + .05, -.05, .05, .925, .95, 'gold')
    for s in (-1, 1): disc_x(g, f - .005, s * .515, .745, .125, 'steel', .03); disc_x(g, f + .015, s * .515, .745, .105, 'headlamp', .06); disc_x(g, f + .16, s * .50, .45, .04, 'indicator', .03); tube(g, [(f - 1.05, s * .5, 1.075), (f - 1.32, s * .1, 1.14)], .01, 'black', 5)
    sweep_b = [(f - .34, -.88), (f - .10, -.76), (f + .06, -.5), (f + .085, 0), (f + .06, .5), (f - .10, .76), (f - .34, .88)]; [tube(g, [(x, y, z) for x, y in sweep_b], .075, 'black' if z < .45 else paint, 10) for z in (.36, .45)]; tube(g, [(-f + .3, -.86, .42), (-f - .02, -.6, .42), (-f - .05, 0, .42), (-f - .02, .6, .42), (-f + .3, .86, .42)], .085, 'black', 10); plate_front(g, f + .15, .37)
    q = G(); lathe(q, [(0, .13), (.16, .115), (.23, .06), (.24, 0)], 24, 'taxi'); V = np.concatenate(q.V); g.add(np.c_[f - 2.12 + V[:, 0] * .42, V[:, 1] * 1.25, 1.80 + V[:, 2]], np.concatenate(q.F), 'taxi', True); return g
@lru_cache(None)
def car(k):
    paint = ('car_black', 'car_grey', 'car_white', 'car_blue')[k % 4]
    if k % 2: L, W, zb = 4.35, 1.84, .22; g, hw, H = auto(L, W, zb, [(0, .55), (.05, .70), (.2, .80), (.8, .93), (1.2, .99), (2.2, 1.0), (3.4, 1.04), (4.1, 1.03), (4.3, .92), (4.35, .74)], [(1.02, .98), (1.6, 1.30), (2.05, 1.46), (2.6, 1.51), (3.4, 1.46), (3.9, 1.30), (4.2, 1.02)], [(1.55, 2.38), (2.46, 3.25), (3.32, 3.72)], (.86, 3.50), paint, .33)
    else: L, W, zb = 4.80, 1.86, .19; g, hw, H = auto(L, W, zb, [(0, .52), (.05, .66), (.2, .76), (.9, .88), (1.35, .94), (2.6, .95), (3.7, 1.0), (4.6, 1.0), (4.76, .9), (4.80, .72)], [(1.22, .93), (1.85, 1.24), (2.3, 1.39), (2.8, 1.43), (3.4, 1.38), (3.95, 1.18), (4.35, .99)], [(1.78, 2.62), (2.70, 3.45), (3.52, 3.85)], (.88, 3.78), paint, .335)
    f = L / 2; cbox(g, f - .05, f + .012, -.42, .42, zb + .22, zb + .42, 'black', .015); [box(g, f + .01, f + .018, -.4, .4, zb + .24 + i * .045, zb + .25 + i * .045, 'steel') for i in range(4)]; cbox(g, f - .06, f + .02, -.62, .62, zb + .02, zb + .13, 'black', .015); plate_front(g, f + .02, zb + .15); disc_x(g, f + .01, 0, zb + .36, .05, 'steel', .02)
    for s in (-1, 1): q = G(); lathe(q, [(0, .05), (.07, .045), (.1, 0)], 20, 'headlamp'); V = np.concatenate(q.V); g.add(np.c_[f + .0 - np.abs(V[:, 0]) * .2 + V[:, 2], s * .54 + V[:, 0] * 1.2, zb + .40 + V[:, 1] * .62], np.concatenate(q.F), 'headlamp', True)
    return g
@lru_cache(None)
def van():
    """Mid-size panel van."""
    L, W, zb = 5.3, 1.98, .24; g, hw, H = auto(L, W, zb, [(0, .62), (.05, .82), (.2, .96), (.8, 1.14), (1.15, 1.2), (2.6, 1.24), (5.15, 1.24), (5.3, 1.1)], [(.92, 1.17), (1.45, 1.62), (1.85, 1.93), (2.2, 1.98), (4.9, 1.98), (5.2, 1.9), (5.28, 1.2)], [(1.45, 2.25)], (.95, 4.15), 'car_white', .35, tumble=.10, nose=(.7, .26, 2.2), tail=(.2, .06, 2.2))
    f = L / 2; cbox(g, f - .05, f + .02, -.5, .5, .56, .82, 'black', .02); cbox(g, f - .3, f + .04, -.85, .85, .26, .48, 'bus_grey', .05); plate_front(g, f + .04, .32)
    for s in (-1, 1): disc_x(g, f - .01, s * .62, .80, .11, 'headlamp', .06, sy=.9)
    return g
_font = {}
def text(s, size, mat, M, col=None):
    """Extruded lettering; matrix maps text x,y to world."""
    c = bpy.data.curves.new('t', 'FONT'); c.body, c.size, c.align_x, c.align_y, c.extrude = s, size, 'CENTER', 'CENTER', .004; c.materials.append(blend.material(mat)); return blend.link(c, m=M, col=col)
def place(C, kind, x, y, heading, blind=None):
    fn = {'bus': bus, 'cab': cab, 'van': van}.get(kind) or (lambda: car(int(kind[3:]))); a = math.radians(heading); c, s = math.cos(a), math.sin(a); from street import ROAD_Z as z; o = blend.link(C.mesh(('veh', kind), fn), m=[[c, -s, 0, x], [s, c, 0, y], [0, 0, 1, z], [0, 0, 0, 1]], col=C.col)
    if kind == 'bus' and blind:
        for t, sz, w in ((blind[0], .36, -.66), (blind[1], .19, .28)): p = (x + c * 5.625 + s * -w, y + s * 5.625 - c * -w); text(t, sz, 'blindtext', [[-s, 0, c, p[0]], [c, 0, s, p[1]], [0, 1, 0, z + 2.64], [0, 0, 0, 1]], C.col)
    return o
