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
    import random; R = random.Random(v * 7 + int(w * 100)); b = d - depth; wl = ('shopwall', 'shopwarm', 'shopdark', 'shopwall', 'shopwall', 'shopwarm', 'shopwarm', 'shopwall')[v % 8]
    quad(g, [[u0, b, 0], [u1, b, 0], [u1, b, z1], [u0, b, z1]], wl); quad(g, [[u0, d - .15, .04], [u1, d - .15, .04], [u1, b, .04], [u0, b, .04]], 'roomfloor'); quad(g, [[u0, d - .15, z1], [u1, d - .15, z1], [u1, b, z1], [u0, b, z1]], 'shopdark' if wl == 'shopdark' else 'shopwall')
    for q in (u0, u1): quad(g, [[q, d - .15, 0], [q, b, 0], [q, b, z1], [q, d - .15, z1]], wl)
    for i in range(int(w / .9)): lathe(g, [(.05, z1 - .04), (.05, z1 - .2), (.035, z1 - .21)], 10, 'black', (u0 + .45 + i * .9, d - .7, 0)); boss_ = [(u0 + .45 + i * .9 + .035 * math.cos(x), d - .7 + .035 * math.sin(x), z1 - .212) for x in np.arange(6) * math.pi / 3]; g.add(boss_, [[0, 1, 2, 3], [0, 3, 4, 5]], 'shoplamp')
    for q in (2.4, 4.4, 6.0): [box(g, x - .5, x + .5, d - q - .05, d - q + .05, z1 - .1, z1 - .06, 'shoplamp') for x in np.arange(u0 + .8, u1 - .5, 1.7)]
    kind = v % 4                                               # 0 dressed figures, 1 open door, 2 poster and figures, 3 plinths of goods
    if not door:
        box(g, u0 + .1, u1 - .1, d - 1.5, d - .2, .04, .4, wl); bw = w * (.42 if kind == 2 else .62); c = u0 + w * (.3 if kind == 2 else .5)
        box(g, c - bw / 2, c + bw / 2, d - 1.62, d - 1.56, .4, T - .25, f'poster{1 + v % 6}'); box(g, c - bw / 2 - .05, c + bw / 2 + .05, d - 1.66, d - 1.6, .36, T - .2, 'white')
        if kind != 3:
            for i in range(max(1, int(w / 1.05))):
                if R.random() < .85: figure(g, u0 + .65 + i * 1.05 + R.uniform(-.15, .15), d - .8 - R.uniform(-.2, .25), .4, R.randrange(16))
        else:
            for i in range(max(2, int(w / .85))):
                x, y, hh, ww = u0 + .55 + i * .85 + R.uniform(-.08, .08), d - .75 - R.uniform(-.15, .3), R.choice((.35, .6, .95, 1.25)), R.uniform(.22, .32); cbox(g, x - ww, x + ww, y - ww, y + ww, .4, .4 + hh, 'white'); m_ = f'cloth{R.randrange(1, 5)}'; cbox(g, x - .17, x + .17, y - .08, y + .08, .4 + hh, .4 + hh + .25, m_, .03); t_ = np.linspace(0, math.pi, 9); tube(g, [(x - .1 * math.cos(a_), y, .4 + hh + .24 + .16 * math.sin(a_)) for a_ in t_], .012, m_, 5)
    else:
        for i in range(n):
            if i == k: continue
            x0, x1 = u0 + s * i + .1, u0 + s * (i + 1) - .1; box(g, x0, x1, d - 1.3, d - .2, .04, .4, wl); box(g, x0 + .1, x1 - .1, d - 1.42, d - 1.36, .4, T - .3, f'poster{1 + (v + i) % 6}'); figure(g, (x0 + x1) / 2 + R.uniform(-.2, .2), d - .75, .4, R.randrange(16))
    for i in range(int(w / 1.6)):
        for q in (d - 2.9 - R.random() * .6, d - 4.6 - R.random() * .6):
            a = u0 + .4 + i * 1.6 + R.uniform(-.1, .2); tube(g, [(a, q, 1.45), (a + 1.1, q, 1.45)], .015, 'steel'); [box(g, a + .04 + j * .1, a + .1 + j * .1, q - .25, q + .2, .55 + .1 * (j % 2), 1.42, f'cloth{1 + (j // 3 + i + v) % 4}') for j in range(11)]
        a = u0 + .5 + i * 1.6
        for zz in (.6, 1.1, 1.6, 2.1, 2.6): box(g, a, a + 1.4, b, b + .35, zz, zz + .03, 'timber'); [box(g, a + .05 + .22 * j, a + .22 + .22 * j, b + .05, b + .3, zz + .03, zz + .03 + R.uniform(.08, .34), f'cloth{R.randrange(1, 5)}') for j in range(6)]

def rusticated(g, u0, u1, z0, z1, d, mat='stone_plain', course=.45, gap=.035, back=None):
    """Channelled masonry: real recessed joints, so the shadow lines hold at any distance."""
    n = max(1, round((z1 - z0) / course)); h = (z1 - z0) / n; b = back if back is not None else d - .06
    panel(g, u0 + .02, u1 - .02, z0, z1, b, mat)
    for i in range(n): cbox(g, u0, u1, b - .3, d, z0 + i * h + gap / 2, z0 + (i + 1) * h - gap / 2, mat, .018)

BL = [None, .25, .5, None, .15, None, .4, .1]
def blind(v, k): return BL[(v * 3 + k * 5) % 8]
def lit(v, k): return (v * 5 + k * 3) % 7 < 2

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
