"""Bay-by-bay facade families. Each bay is built once per (style, width, variant) and instanced along
the true street frontage; continuous mouldings are swept separately so they mitre round corners."""
from functools import lru_cache
from orders import *

def figure(g, u, d, z, v):
    """Dressed display mannequin, 1.8 m, read only through shop glass."""
    m, a, b = 'shopwall', f'cloth{1 + v % 4}', f'cloth{1 + (v // 4 + v + 1) % 4}'
    for s in (-1, 1): lathe(g, [(.05, .05), (.06, .45), (.085, .85)], 10, b, (u + s * .09, d, z)); tube(g, [(u + s * .19, d, z + 1.42), (u + s * .25, d + .02, z + 1.12), (u + s * .21, d + .1, z + .86)], .04, a)
    lathe(g, [(.17, .78), (.15, 1.02), (.19, 1.3), (.17, 1.45), (.06, 1.52)], 14, a, (u, d, z)); lathe(g, [(.045, 1.5), (.045, 1.58), (.08, 1.64), (.09, 1.73), (.06, 1.82), (0, 1.84)], 12, m, (u, d, z)); lathe(g, [(.25, 0), (.25, .03), (0, .03)], 16, 'steel', (u, d, z))

def shop(g, u0, u1, z1, v, d=-.35, frame='bronze', depth=7.0, base='granite', transom=None, room_=True):
    """Glazed shopfront with stallriser, transom lights, entrance and dressed interior."""
    w = u1 - u0; T = transom or z1 * .72; f = .07
    box(g, u0, u1, d - .16, d + .06, 0, .38, base); box(g, u0, u1, d - .1, d + .08, T - .07, T + .07, frame); box(g, u0, u0 + f, d - .1, d + .04, .38, z1, frame); box(g, u1 - f, u1, d - .1, d + .04, .38, z1, frame); box(g, u0, u1, d - .1, d + .04, z1 - .09, z1, frame)
    n = max(1, round(w / 1.75)); s = w / n; door = v % 4 == 1
    for i in range(1, n): box(g, u0 + s * i - .03, u0 + s * i + .03, d - .08, d + .03, .38, z1, frame)
    k = n // 2
    for i in range(n):
        a = u0 + s * i
        if door and i == k:
            panel(g, a, a + s / 2, .05, T, d - .5, 'shopglass'); panel(g, a + s / 2, a + s, .05, T, d - .5, 'shopglass'); box(g, a + s / 2 - .04, a + s / 2 + .04, d - .54, d - .46, .02, T, frame); tube(g, [(a + s / 2 - .13, d - .43, .85), (a + s / 2 - .13, d - .43, 1.6)], .016, 'steel'); tube(g, [(a + s / 2 + .13, d - .43, .85), (a + s / 2 + .13, d - .43, 1.6)], .016, 'steel')
            for q in (a, a + s): quad(g, [[q, d, .38], [q, d - .5, .38], [q, d - .5, T], [q, d, T]], frame)
        else: panel(g, a, a + s, .38, T, d - .02, 'shopglass')
        panel(g, a, a + s, T, z1, d - .02, 'shopglass')
    if not room_: return
    b = d - depth; quad(g, [[u0, b, 0], [u1, b, 0], [u1, b, z1], [u0, b, z1]], 'shopwall'); quad(g, [[u0, d - .15, .04], [u1, d - .15, .04], [u1, b, .04], [u0, b, .04]], 'roomfloor'); quad(g, [[u0, d - .15, z1], [u1, d - .15, z1], [u1, b, z1], [u0, b, z1]], 'shopwall')
    for q in (u0, u1): quad(g, [[q, d - .15, 0], [q, b, 0], [q, b, z1], [q, d - .15, z1]], 'shopwall')
    for i in range(int(w / .9)): box(g, u0 + .45 + i * .9 - .05, u0 + .45 + i * .9 + .05, d - .75, d - .65, z1 - .14, z1 - .1, 'shoplamp')
    for q in (2.4, 4.4): box(g, u0 + .3, u1 - .3, d - q - .06, d - q + .06, z1 - .1, z1 - .06, 'shoplamp')
    import random; R = random.Random(v * 7 + int(w * 100))
    if not door:
        box(g, u0 + .1, u1 - .1, d - 1.5, d - .2, .04, .4, 'shopwall')
        for i in range(max(1, int(w / 1.3))):
            if R.random() < .8: figure(g, u0 + .75 + i * 1.3 + R.uniform(-.2, .2), d - .85 - R.uniform(-.15, .2), .4, R.randrange(16))
        if v % 4 == 2: panel(g, u0 + .3, u0 + w * .55, .5, T - .4, d - 1.55, f'cloth{1 + v % 4}')
    for i in range(int(w / 1.6)):
        a = u0 + .5 + i * 1.6; q = d - 3 - R.random(); tube(g, [(a, q, 1.45), (a + 1.1, q, 1.45)], .015, 'steel'); [box(g, a + .04 + j * .1, a + .1 + j * .1, q - .25, q + .2, .55 + .1 * (j % 2), 1.42, f'cloth{1 + (j // 3 + i + v) % 4}') for j in range(11)]
        for zz in (1.0, 1.5, 2.0): box(g, a, a + 1.3, b, b + .35, zz, zz + .03, 'timber'); [box(g, a + .05 + .3 * j, a + .28 + .3 * j, b + .05, b + .3, zz + .03, zz + .03 + R.uniform(.06, .22), f'cloth{R.randrange(1, 5)}') for j in range(4)]

def rusticated(g, u0, u1, z0, z1, d, mat='stone_plain', course=.45, gap=.035, back=None):
    """Channelled masonry: real recessed joints, so the shadow lines hold at any distance."""
    n = max(1, round((z1 - z0) / course)); h = (z1 - z0) / n; b = back if back is not None else d - .06
    panel(g, u0 + .02, u1 - .02, z0, z1, b, mat)
    for i in range(n): cbox(g, u0, u1, b - .3, d, z0 + i * h + gap / 2, z0 + (i + 1) * h - gap / 2, mat, .018)

BL = [None, .25, .5, None, .15, None, .4, .1]
def blind(v, k): return BL[(v * 3 + k * 5) % 8]
def lit(v, k): return (v * 5 + k * 3) % 7 < 2

# ---------------------------------------------------------------- Tanner, Oxford Circus 1912-28
T = dict(shop=4.7, g1=5.75, f1=10.1, col=18.6, ent=21.1, par=22.2)
@lru_cache(None)
def tanner_bay(w, v, columns=False, last=False):
    """Oxford Circus quadrants: shop, first floor, then a two-storey bronze window between giant order."""
    g = G(); h = w / 2; p = .62; s, o1 = 'stone', h - p
    for q in (-1, 1): cbox(g, q * h - (p if q > 0 else 0), q * h + (p if q < 0 else 0), -.7, .06, 0, T['shop'] + .1, 'stone'); box(g, q * h - (p + .03 if q > 0 else 0), q * h + (p + .03 if q < 0 else 0), -.7, .1, 0, .75, 'granite')
    shop(g, -o1, o1, T['shop'], v); box(g, -h, h, -.7, 0, T['shop'], T['g1'], s); box(g, -o1 + .15, o1 - .15, 0, .03, T['shop'] + .14, T['g1'] - .34, 'granite')
    z0, z1 = T['g1'] + .45, T['f1'] - .55; a = o1 - .15
    wall(g, -h, h, T['g1'], T['f1'], [(-a, a, z0, z1)], s, .32); framed_window(g, -a, a, z0, z1, -.24, (1, 2.1, 1), (2.2, 1), blind=blind(v, 0)); room(g, -a - .2, a + .2, z0 - .3, z1 + .2, light=lit(v, 0)); box(g, -a - .12, a + .12, 0, .1, z0 - .16, z0, s)
    for q in (-a * .49, a * .49): cbox(g, q - .11, q + .11, -.24, -.04, z0, z1, 'bronze')
    zz, zt = T['f1'] + .12, T['col']; b = h - (.72 if columns else .6); zm = (zz + zt) / 2
    back = -.75 if columns else -.12
    wall(g, -h, h, zz - .12, zt, [(-b, b, zz + .3, zt - .35)], s, .3, back)
    fd = back - .22; framed_window(g, -b, b, zz + .3, zt - .35, fd, (1, .95, .95, 1), (1.55, 1.55, 1.15, 1.45, 1.45), blind=None, m=.04)
    box(g, -b, b, fd - .05, fd + .05, zm - .55, zm + .45, 'bronze')                 # cast spandrel
    for q in (-b * .487, b * .487): cbox(g, q - .1, q + .1, fd, fd + .16, zz + .3, zt - .35, 'bronze'); box(g, q - .14, q + .14, fd, fd + .2, zt - .62, zt - .35, 'bronze')
    for i in (-1, 0, 1): cbox(g, i * b * .97 * .66 - b * (.27 if i == 0 else .13), i * b * .97 * .66 + b * (.27 if i == 0 else .13), fd + .05, fd + .075, zm - .4, zm + .3, 'bronze', .01)
    room(g, -b, b, zz + .1, zm - .3, back - .5, light=lit(v, 1)); room(g, -b, b, zm + .1, zt - .1, back - .5, light=lit(v, 2))
    for zz_, k in ((zz + .4, 1), (zm + .5, 2)):
        if blind(v, k): panel(g, -b + .08, b - .08, (zm - .55 if k == 1 else zt - .42) - 3 * blind(v, k), zm - .55 if k == 1 else zt - .42, back - .45, 'blind')
    if columns:
        c = column(round(T['col'] - T['f1'], 2), .47)
        g.merge(c, (-h, -.02, T['f1']))
        if last: g.merge(c, (h, -.02, T['f1']))
    else:
        for q in (-1, 1):
            e = (q * h - (.5 if q > 0 else 0), q * h + (.5 if q < 0 else 0)); cbox(g, *e, -.12, .1, T['f1'], zt - .62, s); box(g, e[0] - .04 * (q > 0), e[1] + .04 * (q < 0), -.12, .16, zt - .62, zt - .42, s); box(g, e[0] - .08 * (q > 0), e[1] + .08 * (q < 0), -.12, .22, zt - .16, zt, s); box(g, *e, -.12, .12, zt - .42, zt - .16, s)
    dentils(g, -h, h, T['col'] + 1.22, .17, .0, .42, s); modillions(g, -h, h, T['col'] + 1.42, .3, .1, .82, max(2, round(w / .85)), s)
    balustrade(g, -h + .4, h - .4, T['ent'] + .02, T['par'] - T['ent'], -.1); [box(g, q * h - (.4 if q > 0 else 0), q * h + (.4 if q < 0 else 0), -.33, .13, T['ent'], T['par'] + .06, s) for q in (-1, 1)]
    return g

@lru_cache(None)
def tanner_pavilion(w, v):
    """Projecting rusticated pavilion that closes each quadrant."""
    g = G(); h = w / 2; s = 'stone_plain'; o = min(1.55, h - .8); D = .35
    for q in (-1, 1): a, b = (o, h) if q > 0 else (-h, -o); rusticated(g, a, b, .8, T['shop'], D); box(g, a, b, -.7, D + .05, 0, .8, 'granite')
    shop(g, -o, o, T['shop'], v, 0, room_=True); box(g, -h, h, -.7, D, T['shop'], T['g1'], 'stone')
    zt = T['f1'] - .55; z0 = T['g1'] + .45
    for q in (-1, 1): a, b = (o, h) if q > 0 else (-h, -o); rusticated(g, a, b, T['g1'], T['col'], D)
    wall(g, -o, o, T['g1'], T['f1'], [(-o + .25, o - .25, z0, zt)], 'stone', .35, D - .05); framed_window(g, -o + .25, o - .25, z0, zt, D - .3, (1, 1), (2.2, 1), blind=blind(v, 3)); room(g, -o, o, z0 - .2, zt + .2)
    # aedicule on second floor, plain window on third, with a stone balcony between brackets
    z2, z3 = T['f1'] + .75, T['f1'] + 4.35; wall(g, -o, o, T['f1'], T['col'], [(-o + .45, o - .45, z2, z3), (-o + .45, o - .45, z3 + 1.25, T['col'] - .6)], 'stone', .35, D - .05)
    for a, b, k in ((z2, z3, 1), (z3 + 1.25, T['col'] - .6, 2)): framed_window(g, -o + .45, o - .45, a, b, D - .3, (1, 1), (2, 1), blind=blind(v, k)); room(g, -o, o, a - .1, b + .1, light=lit(v, k))
    pediment(g, -o + .1, o - .1, z3 + .42, .5, D - .1, D + .38, 'stone', seg=True); box(g, -o + .15, o - .15, D - .1, D + .12, z3, z3 + .28, 'stone')
    for q in (-1, 1): cbox(g, q * (o - .32) - .13, q * (o - .32) + .13, D - .1, D + .16, z2, z3 + .05, 'stone'); sweep(g, [(D, z2 - .65), (D + .2, z2 - .6), (D + .5, z2 - .28), (D + .5, z2 - .12), (D, z2 - .12)], [q * (o - .35) - .14, q * (o - .35) + .14], 'stone')
    box(g, -o + .05, o - .05, D - .1, D + .62, z2 - .14, z2, 'stone'); rail(g, -o + .1, o - .1, z2, D + .56, .85); [rail_side(g, q * (o - .1), z2, D, D + .56, .85) for q in (-1, 1)]
    dentils(g, -h, h, T['col'] + 1.22, .17, .0, .42 + D, 'stone'); modillions(g, -h, h, T['col'] + 1.42, .3, .1, .82 + D, max(2, round(w / .85)), 'stone'); box(g, -h, h, -.4, D - .1, T['ent'], T['par'] + .3, 'stone'); cbox(g, -h - .05, h + .05, -.45, D - .02, T['par'] + .3, T['par'] + .48, 'stone')
    cbox(g, -o * .8, o * .8, D - .12, D - .04, T['ent'] + .4, T['par'] + .1, 'stone'); return g

def rail(g, u0, u1, z, d, h=.95, mat='black', pitch=.13):
    n = max(2, int((u1 - u0) / pitch)); box(g, u0, u1, d - .02, d + .02, z + h - .03, z + h, mat); box(g, u0, u1, d - .015, d + .015, z + .08, z + .1, mat)
    for i in range(n + 1): a = u0 + (u1 - u0) * i / n; box(g, a - .008, a + .008, d - .008, d + .008, z, z + h, mat)
    for i in range(n // 3):
        c = u0 + (u1 - u0) * (i * 3 + 1.5) / n; t = np.linspace(0, 2 * math.pi, 13); tube(g, [(c + .11 * math.cos(x), d, z + h * .55 + .16 * math.sin(x)) for x in t], .008, mat, 5)
def rail_side(g, u, z, d0, d1, h, mat='black'):
    box(g, u - .02, u + .02, d0, d1, z + h - .03, z + h, mat)
    for i in range(5): a = d0 + (d1 - d0) * i / 4; box(g, u - .008, u + .008, a - .008, a + .008, z, z + h, mat)

# ---------------------------------------------------------------- general commercial classicism / brick / modern
def n_(P): return int(sum(dict(P)['floors']) * 10)
@lru_cache(None)
def commercial_bay(w, v, P):
    """P: hashable parameter tuple -> dict(stone, frame, floors=[heights], shop, win, pil, cor, arch, spandrel)."""
    p = dict(P); g = G(); h = w / 2; s, f = p['mat'], p['frame']; tr = p.get('trim', s); sh = p['shop']; pw = p.get('pw', .5); z = sh + .85
    for q in (-1, 1): cbox(g, q * h - (pw if q > 0 else 0), q * h + (pw if q < 0 else 0), -.6, .08, 0, sh, p.get('shopmat', 'granite'))
    shop(g, -h + pw, h - pw, sh, v, frame=f); box(g, -h, h, -.6, .06, sh, z - .1, p.get('fascia', tr)); sweep(g, STRING(z - .22, .24, .28), [-h, h], tr, caps=False)
    if v in (3, 6) and p['win'] != 'strip':                    # retractable canvas awning
        a, c = h - pw - .05, 'awning_green' if n_(P) % 2 else 'awning_navy'; sweep(g, [(.02, sh - .12), (1.55, sh - 1.05), (1.55, sh - 1.3), (1.535, sh - 1.3), (1.535, sh - 1.06), (.02, sh - .15)], [-a, a], c); [tube(g, [(q * a * .97, 0, sh - 1.5), (q * a * .97, 1.5, sh - 1.07)], .014, 'black') for q in (-1, 1)]
    n = len(p['floors']); top = z + sum(p['floors']); wt = p['win']
    for k, H in enumerate(p['floors']):
        a = h - pw - p.get('marg', .12); z0, z1 = z + p.get('sill', .7), z + H - p.get('head', .45); rows = (2, 1) if wt != 'sash' else (1,)
        if wt == 'sash':
            m = max(1, round(2 * a / 2.0)); c = 2 * a / m; ho = [(-a + c * i + c * .22, -a + c * i + c * .78, z0, z1) for i in range(m)]
            wall(g, -h, h, z, z + H, ho, s, .16)
            for i, (x0, x1, y0, y1) in enumerate(ho):
                framed_window(g, x0, x1, y0, y1, -.1, (1, 1), (1,), f, .06, .03, .08, True, blind(v + i, k)); room(g, x0 - .3, x1 + .3, y0 - .3, y1 + .3, -.5, 4, lit(v + i, k)); box(g, x0 - .1, x1 + .1, 0, .1, y0 - .12, y0, tr)
                cbox(g, x0 - .16, x0, 0, .06, y0, y1, tr); cbox(g, x1, x1 + .16, 0, .06, y0, y1, tr); box(g, x0 - .22, x1 + .22, 0, .08, y1, y1 + .22, tr)
                if k == 0: pediment(g, x0 - .2, x1 + .2, y1 + .32, .3, 0, .26, tr, seg=i % 2 == 1)
        elif wt == 'strip':
            z0, z1 = z + .95, z + H - .25; wall(g, -h, h, z, z + H, [(-h, h, z0, z1)], s, .2); framed_window(g, -h, h, z0, z1, -.12, (1, 1, 1, 1), (1, 3), f, .05, .04, blind=blind(v, k)); room(g, -h, h, z0 - .3, z1 + .2, light=lit(v, k)); box(g, -h, h, 0, .07, z0 - .1, z0, tr)
        else:
            wall(g, -h, h, z, z + H, [(-a, a, z0, z1)], s, .3); framed_window(g, -a, a, z0, z1, -.22, (1, 1.8, 1), rows, f, blind=blind(v, k)); room(g, -a - .2, a + .2, z0 - .3, z1 + .2, light=lit(v, k))
            for q in (-a * .47, a * .47): cbox(g, q - .09, q + .09, -.22, -.03, z0, z1, f if wt == 'metal' else tr)
            if wt == 'metal' and k: box(g, -a, a, -.2, -.05, z - .35, z0, f)
            else: box(g, -a - .08, a + .08, 0, .1, z0 - .14, z0, tr)
        z += H
    zb = sh + .85
    if p.get('pil'):
        for q in (-1, 1):
            a, b = (h - pw, h) if q > 0 else (-h, -h + pw); cbox(g, a, b, -.05, .2, zb, zb + .5, tr); cbox(g, a + .03 * (q > 0), b - .03 * (q < 0), -.05, .15, zb + .5, top - .5, tr); box(g, a - .04 * (q > 0), b + .04 * (q < 0), -.05, .2, top - .5, top - .36, tr); box(g, a - .09 * (q > 0), b + .09 * (q < 0), -.05, .27, top - .14, top, tr); box(g, a, b, -.05, .17, top - .36, top - .14, tr)
    if p.get('cor'): box(g, -h, h, -.4, .12, top, top + .55, tr); dentils(g, -h, h, top + .62, .14, 0, .3, tr); (balustrade(g, -h + .3, h - .3, top + 1.42, .95, -.12, mat=tr), [box(g, q * h - (.3 if q > 0 else 0), q * h + (.3 if q < 0 else 0), -.33, .1, top + 1.4, top + 2.42, tr) for q in (-1, 1)]) if p.get('bal') else box(g, -h, h, -.3, -.02, top + 1.4, top + 2.1, tr)
    else: box(g, -h, h, -.35, .04, top, top + 1.0, tr); box(g, -h, h, -.4, .1, top + 1.0, top + 1.12, tr)
    return g
def commercial_top(P): p = dict(P); return p['shop'] + .85 + sum(p['floors'])

STYLES = {
    'portland': dict(mat='stone', frame='bronze', floors=(4.2, 3.8, 3.6, 3.3), shop=4.6, win='metal', pil=1, cor=1, bal=1, pw=.62, w=5.6, roof=2),
    'regent': dict(mat='stone', frame='bronze', floors=(4.3, 4.0, 3.7), shop=5.0, win='tri', pil=1, cor=1, bal=1, pw=.7, w=5.9, roof=2),
    'warm': dict(mat='stone_warm', frame='white', floors=(4.0, 3.7, 3.4, 3.0), shop=4.4, win='sash', cor=1, pw=.55, w=5.0, roof=1),
    'redbrick': dict(mat='brick', trim='stone_plain', frame='white', floors=(3.9, 3.6, 3.4, 3.0), shop=4.2, win='sash', cor=1, pw=.5, w=4.6, roof=1),
    'stock': dict(mat='brick_yellow', trim='render', frame='white', floors=(3.7, 3.4, 3.0), shop=3.9, win='sash', cor=0, pw=.45, w=4.4, roof=1),
    'deco': dict(mat='stone_white', frame='bronze_green', floors=(4.0, 3.8, 3.7, 3.5), shop=4.8, win='metal', cor=0, pil=0, pw=.8, w=5.2, roof=0),
    'modern': dict(mat='stone_white', frame='steel', floors=(4.2, 3.9, 3.9, 3.9), shop=5.0, win='strip', cor=0, pw=.3, w=6.0, roof=0),
    'render': dict(mat='render', frame='white', floors=(3.6, 3.3, 2.9), shop=3.9, win='sash', cor=1, pw=.45, w=4.4, roof=1),
}
KEY = {k: tuple(sorted((a, b) for a, b in d.items() if a not in ('w', 'roof'))) for k, d in STYLES.items()}

# ---------------------------------------------------------------- roofs
@lru_cache(None)
def dormer(w, h, dep, seg=False, mat='stone_plain', arched=False):
    g = G(); a = w / 2; box(g, -a, -a + .2, -dep, .1, 0, h, mat); box(g, a - .2, a, -dep, .1, 0, h, mat); box(g, -a, a, -dep, .1, -.15, .1, mat); box(g, -a, a, -dep, .08, h, h + .22, mat)
    framed_window(g, -a + .2, a - .2, .1, h, -.05, (1, 1), (1,), 'white', .06, .03, .07, True); quad(g, [[-a, -.5, 0], [a, -.5, 0], [a, -.5, h], [-a, -.5, h]], 'room'); pediment(g, -a - .02, a + .02, h + .3, .4 if not seg else .34, -.05, .26, mat, seg)
    sweep(g, [(-dep, h + .25), (.2, h + .25), (.2, h + .3), (-dep, h + .3)], [-a - .08, a + .08], 'lead'); quad(g, [[-a, -dep, 0], [-a, 0, 0], [-a, 0, h + .2], [-a, -dep, h + .2]], 'lead'); return g
