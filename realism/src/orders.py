"""Classical and joinery components shared by the Regent Street buildings."""
from functools import lru_cache
from geom import *

def _spiral(g, cu, cz, R, d, hand, mat, turns=2.6, n=84, w=.17):
    """Raised volute band: rectangular fillet following a logarithmic-ish spiral."""
    t = np.linspace(0, turns * 2 * math.pi, n); r = R * (1 - t / t[-1]) ** .82 * .9 + R * .1; a = math.pi / 2 - hand * t
    c = np.c_[cu + r * np.cos(a), cz + r * np.sin(a)]; k = w * R * (.35 + .65 * r / R); ri = r - k
    e = np.c_[cu + ri * np.cos(a), cz + ri * np.sin(a)]; h = .035 * R / .3
    v = np.stack([np.c_[c[:, 0], np.full(n, d), c[:, 1]], np.c_[c[:, 0], np.full(n, d + h), c[:, 1]], np.c_[e[:, 0], np.full(n, d + h), e[:, 1]], np.c_[e[:, 0], np.full(n, d), e[:, 1]]], 1)
    i = np.arange(n - 1)[:, None] * 4; j = np.arange(3); f = np.stack([i + j, i + 4 + j, i + 5 + j, i + 1 + j], -1).reshape(-1, 4); g.add(v, f, mat, True)
    s = np.linspace(0, 2 * math.pi, 13)[:-1]; m = [[cu + .13 * R * math.cos(x), d + h, cz + .13 * R * math.sin(x)] for x in s] + [[cu, d + h * 1.8, cz]]
    g.add(m, [[q, (q + 1) % 12, 12] for q in range(12)], mat, True)

@lru_cache(None)
def ionic_capital(r, mat='stone'):
    """Four-sided read from the street; r is the upper shaft radius. Origin at shaft top."""
    g = G(); R = r * .62; h = r * .95; off = r * 1.02; front = r * 1.0
    lathe(g, [(r, 0), (r * 1.06, .02 * r), (r * 1.06, .1 * r), (r, .12 * r), (r * 1.0, .28 * r), (r * 1.2, .5 * r), (r * 1.22, .62 * r)], 48, mat)
    for i in range(22):                                       # egg-and-dart ring
        a = 2 * math.pi * i / 22; lathe(g, [(0, -.14 * r), (.06 * r, -.08 * r), (.075 * r, .02 * r), (.05 * r, .1 * r), (0, .12 * r)], 6, mat, (1.13 * r * math.cos(a), 1.13 * r * math.sin(a), .43 * r))
    for s in (-1, 1):
        c = np.linspace(-front, front, 13); pr = [(R * (.72 + .24 * (x / front) ** 2), x) for x in c]   # waisted bolster
        q = G(); lathe(q, pr, 28, mat); V = np.concatenate(q.V); g.add(np.c_[s * off + V[:, 0], V[:, 2], h * .42 + V[:, 1]], np.concatenate(q.F), mat, True)
        for f in (1,):
            a = np.linspace(0, 2 * math.pi, 29)[:-1]; m = [[s * off + R * .95 * math.cos(x), f * front, h * .42 + R * .95 * math.sin(x)] for x in a] + [[s * off, f * front, h * .42]]
            g.add(m, [[k, (k + 1) % 28, 28] for k in range(28)], mat); _spiral(g, s * off, h * .42, R, f * front, s, mat)
    box(g, -off, off, -front, front, h * .42 + R * .62, h * .42 + R * .95, mat); sweep(g, [(front, h * .42 + R * .8), (front + .05 * r, h * .42 + R * .8), (front + .05 * r, h * .42 + R * .95), (front, h * .42 + R * .95)], [-off, off], mat)
    z = h * .42 + R * .95; w = off + R * .45
    for k, (e, zz) in enumerate([(0, .1), (.07, .1), (.12, .08)]): box(g, -w - e * r, w + e * r, -front - e * r, front + (.04 + e) * r, z, z + zz * r, mat); z += zz * r
    g.height = z; return g

@lru_cache(None)
def column(h, r, order='ionic', flutes=24, mat='stone'):
    """Attic base, entasis shaft and capital. Total height h, lower radius r."""
    g = G(); b = r * 1.0; top = r * .85
    box(g, -1.38 * r, 1.38 * r, -1.38 * r, 1.38 * r, 0, .3 * r, mat)
    tor = lambda c, z, q: [(c + q * math.cos(a), z + q * math.sin(a)) for a in np.linspace(-math.pi / 2, math.pi / 2, 7)]
    lathe(g, tor(1.2 * r, .47 * r, .17 * r) + [(1.18 * r, .68 * r), (1.09 * r, .74 * r), (1.12 * r, .84 * r)] + tor(1.12 * r, .93 * r, .09 * r) + [(1.04 * r, 1.04 * r), (r, 1.12 * r)], 48, mat)
    cap = ionic_capital(round(top, 4), mat) if order == 'ionic' else None; ch = cap.height if cap else .95 * r
    zs = np.linspace(1.12 * r, h - ch, 9); e = np.linspace(0, 1, 9); rr = r - (r - top) * np.clip((e - .3) / .7, 0, 1) ** 1.6
    if flutes: lathe(g, [(a, z) for a, z in zip(rr, zs)], flutes * 8, mat, flute=.075 * r)
    else: lathe(g, [(a, z) for a, z in zip(rr, zs)], 48, mat)
    if cap: g.merge(cap, (0, 0, h - ch))
    else:
        z = h - ch; lathe(g, [(top, z), (top, z + .3 * r), (top * 1.08, z + .32 * r), (top * 1.08, z + .38 * r), (top * 1.3, z + .62 * r)], 48, mat); w = 1.34 * top; box(g, -w, w, -w, w, h - .33 * r, h - .08 * r, mat); box(g, -w - .04, w + .04, -w - .04, w + .04, h - .08 * r, h, mat)
    return g

@lru_cache(None)
def baluster(h, mat='stone'):
    g = G(); w = .15 * h; box(g, -w, w, -w, w, 0, .1 * h, mat); box(g, -w, w, -w, w, .9 * h, h, mat)
    lathe(g, [(.1 * h, .1 * h), (.115 * h, .14 * h), (.07 * h, .19 * h), (.1 * h, .24 * h), (.155 * h, .36 * h), (.13 * h, .48 * h), (.075 * h, .68 * h), (.07 * h, .76 * h), (.11 * h, .79 * h), (.11 * h, .83 * h), (.08 * h, .85 * h), (.1 * h, .9 * h)], 12, mat); return g

def balustrade(g, u0, u1, z, h=1.05, d=0.0, t=.34, mat='stone', solid=False):
    """Plinth, balusters and moulded coping between pedestals."""
    p, c = .2, .17; sweep(g, [(d - t / 2 - .03, z), (d + t / 2 + .03, z), (d + t / 2 + .03, z + p - .03), (d + t / 2, z + p), (d - t / 2, z + p)], [u0, u1], mat)
    sweep(g, [(d - t / 2 - .04, z + h - c), (d + t / 2, z + h - c), (d + t / 2 + .05, z + h - c + .05), (d + t / 2 + .05, z + h - .03), (d + t / 2 + .02, z + h), (d - t / 2 - .04, z + h)], [u0, u1], mat)
    if solid: box(g, u0, u1, d - t / 2, d + t / 2 - .04, z + p, z + h - c, mat); return
    b = h - c - p; n = max(1, int((u1 - u0) / .31)); s = (u1 - u0) / n
    for i in range(n): g.merge(baluster(round(b, 3), mat), (u0 + s * (i + .5), d, z + p))

def pedestal(g, u, w, z, h, d=0.0, t=.44, mat='stone'):
    cbox(g, u - w / 2, u + w / 2, d - t / 2, d + t / 2, z, z + h - .15, mat); cbox(g, u - w / 2 - .06, u + w / 2 + .06, d - t / 2 - .06, d + t / 2 + .06, z + h - .15, z + h + .03, mat); cbox(g, u - w / 2 - .04, u + w / 2 + .04, d - t / 2 - .04, d + t / 2 + .04, z, z + .16, mat)

CORNICE = lambda z, h, p: [(0, z), (.06 * p, z), (.08 * p, z + .1 * h), (.2 * p, z + .22 * h), (.22 * p, z + .3 * h), (.24 * p, z + .48 * h), (.72 * p, z + .5 * h), (.72 * p, z + .7 * h), (.78 * p, z + .72 * h), (.8 * p, z + .78 * h), (.93 * p, z + .88 * h), (p, z + .95 * h), (p, z + h), (0, z + h * 1.06)]
STRING = lambda z, h, p: [(0, z), (.35 * p, z + .1 * h), (.4 * p, z + .35 * h), (.85 * p, z + .55 * h), (p, z + .62 * h), (p, z + .9 * h), (0, z + h)]
def dentils(g, u0, u1, z, h, d0, d1, mat='stone', pitch=None):
    pitch = pitch or h * 1.25; n = max(1, round((u1 - u0) / pitch)); s = (u1 - u0) / n
    for i in range(n): box(g, u0 + s * (i + .2), u0 + s * (i + .8), d0, d1, z, z + h, mat)
def modillions(g, u0, u1, z, h, d0, d1, n, mat='stone'):
    s = (u1 - u0) / n; w = min(.3, s * .4)
    for i in range(n):
        c = u0 + s * (i + .5); sweep(g, [(d0, z), (d0 + .35 * (d1 - d0), z + .1 * h), (d0 + .7 * (d1 - d0), z + .5 * h), (d1, z + .55 * h), (d1, z + h), (d0, z + h)], [c - w / 2, c + w / 2], mat)

def framed_window(g, u0, u1, z0, z1, d, cols=(1,), rows=(1,), mat='bronze', f=.07, m=.05, dep=.09, sash=False, blind=None, room=True, glass='glass'):
    """Glazed frame set at depth d, with mullions, transoms, blinds and a real room behind."""
    box(g, u0, u0 + f, d - dep, d, z0, z1, mat); box(g, u1 - f, u1, d - dep, d, z0, z1, mat); box(g, u0 + f, u1 - f, d - dep, d, z0, z0 + f, mat); box(g, u0 + f, u1 - f, d - dep, d, z1 - f, z1, mat)
    cs, rs = np.cumsum(cols) / sum(cols), np.cumsum(rows) / sum(rows); W, H = u1 - u0 - 2 * f, z1 - z0 - 2 * f
    for c in cs[:-1]: box(g, u0 + f + W * c - m / 2, u0 + f + W * c + m / 2, d - dep * .9, d - .01, z0 + f, z1 - f, mat)
    for r in rs[:-1]: box(g, u0 + f, u1 - f, d - dep * .8, d - .02, z0 + f + H * r - m / 2, z0 + f + H * r + m / 2, mat)
    gd = d - dep * .55
    if sash:
        zz = z0 + (z1 - z0) * .5; panel(g, u0 + f, u1 - f, z0 + f, zz, gd - .03, glass); panel(g, u0 + f, u1 - f, zz, z1 - f, gd + .01, glass); box(g, u0 + f, u1 - f, d - dep, d - .005, zz - .025, zz + .025, mat)
    else: panel(g, u0 + f, u1 - f, z0 + f, z1 - f, gd, glass)
    if blind: panel(g, u0 + f, u1 - f, z1 - f - H * blind, z1 - f, d - dep - .1, 'blind')

def room(g, u0, u1, z0, z1, d0=-.6, depth=5.0, light=True, mat='room'):
    b = d0 - depth
    quad(g, [[u0, b, z0], [u1, b, z0], [u1, b, z1], [u0, b, z1]], mat); quad(g, [[u0, d0, z0], [u1, d0, z0], [u1, b, z0], [u0, b, z0]], 'roomfloor'); quad(g, [[u0, d0, z1], [u1, d0, z1], [u1, b, z1], [u0, b, z1]], mat)
    quad(g, [[u0, d0, z0], [u0, b, z0], [u0, b, z1], [u0, d0, z1]], mat); quad(g, [[u1, d0, z0], [u1, b, z0], [u1, b, z1], [u1, d0, z1]], mat)
    if light:
        c = (u0 + u1) / 2
        for q in (.3, .7): box(g, c - (u1 - u0) * .28, c + (u1 - u0) * .28, d0 - depth * q - .1, d0 - depth * q + .1, z1 - .12, z1 - .08, 'lamp')

def pediment(g, u0, u1, z, rise, d0, d1, mat='stone', seg=False, t=.16):
    c, h = (u0 + u1) / 2, (u1 - u0) / 2; n = 13 if seg else 3; x = np.linspace(-1, 1, n); y = rise * (1 - x * x if seg else 1 - np.abs(x))
    fan = [[c + h * a, d0 + (d1 - d0) * .35, z + b] for a, b in zip(x, y)]; g.add(fan + [[c, d0 + (d1 - d0) * .35, z]], [[i, i + 1, n] for i in range(n - 1)], mat)
    lo = np.c_[c + h * x, z + y]; hi = np.c_[c + (h + .06) * x, z + y + t]
    for (a, b, e, f2) in zip(lo, lo[1:], hi[1:], hi): g.add([[a[0], d1, a[1]], [b[0], d1, b[1]], [e[0], d1, e[1]], [f2[0], d1, f2[1]], [a[0], d0, a[1]], [b[0], d0, b[1]], [e[0], d0, e[1]], [f2[0], d0, f2[1]]], [[0, 1, 2, 3], [0, 4, 5, 1], [3, 2, 6, 7]], mat)
    box(g, u0 - .05, u1 + .05, d0, d1, z - t, z, mat)

def chimney(g, u, d, z0, z1, w=2.2, t=.95, pots=5, mat='stone'):
    cbox(g, u - w / 2, u + w / 2, d - t / 2, d + t / 2, z0, z1, mat); cbox(g, u - w / 2 - .12, u + w / 2 + .12, d - t / 2 - .12, d + t / 2 + .12, z1 - .55, z1 - .35, mat); cbox(g, u - w / 2 - .1, u + w / 2 + .1, d - t / 2 - .1, d + t / 2 + .1, z1 - .02, z1 + .12, mat)
    for i in range(pots): lathe(g, [(.15, 0), (.13, .1), (.12, .5), (.15, .54), (.15, .6), (.1, .6)], 12, 'terracotta', (u + w * ((i + .5) / pots - .5) * .9, d, z1 + .1))
