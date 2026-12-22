"""London plane trees for the western half of Oxford Street: recursive branching with leaf clusters."""
import random
from functools import lru_cache
from geom import *

@lru_cache(None)
def plane(seed=0, height=10.5):
    g = G(); rnd = random.Random(seed); tips = []
    def grow(p, d, L, r, lvl):
        n = 5; P = [p]; q = p.copy(); v = d.copy()
        for i in range(n): v = v + np.array([rnd.gauss(0, .10), rnd.gauss(0, .10), .05 if lvl else 0]); v /= np.linalg.norm(v); q = q + v * L / n; P.append(q)
        tube(g, P, np.linspace(r, r * .62, n + 1), 'bark', 8 if lvl < 2 else 5)
        if lvl >= 2: tips.extend(P[2:])
        if lvl >= 4: return
        k = 3 if lvl == 0 else rnd.choice((2, 3)); a0 = rnd.uniform(0, 6.28)
        for i in range(k + (lvl == 1)):
            a = a0 + 6.283 * i / k + rnd.uniform(-.4, .4); s = rnd.uniform(.45, .85); x = np.cross(v, [0, 0, 1.0] if abs(v[2]) < .9 else [1.0, 0, 0]); x /= np.linalg.norm(x); y = np.cross(v, x)
            grow(q if i < k else P[3], (lambda w: w / np.linalg.norm(w))(v * math.cos(s) + (x * math.cos(a) + y * math.sin(a)) * math.sin(s)), L * rnd.uniform(.58, .76), r * .58, lvl + 1)
    grow(np.array([0, 0, -.05]), np.array([0, 0, 1.0]), height * .36, .17, 0); T = np.array(tips); r_ = np.random.default_rng(seed); n = 21000
    c = T[r_.integers(0, len(T), n)] + r_.normal(0, .34, (n, 3)); c = c[c[:, 2] > 2.9]; n = len(c); nrm = r_.normal(0, 1, (n, 3)) + [0, 0, .9]; nrm /= np.linalg.norm(nrm, axis=1)[:, None]
    a = np.cross(nrm, r_.normal(0, 1, (n, 3))); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(nrm, a); s = r_.uniform(.045, .085, (n, 1)); fold = nrm * s * .35
    for w in (-.85, 0, .85):                                   # three pointed lobes from one stalk read as a plane leaf
        d = a * math.cos(w) + b * math.sin(w); e = np.cross(nrm, d); l = 1.0 if w == 0 else .78; v = np.stack([c, c + d * s * l * .95 - e * s * .42 + fold, c + d * s * l * 2.1, c + d * s * l * .95 + e * s * .42 + fold], 1).reshape(-1, 3); i = np.arange(n) * 4; g.add(v, np.c_[i, i + 1, i + 2, i + 3], 'leaf')
    return g
