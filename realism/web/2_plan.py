"""Step 2: walkable area, distance to it, merging of one-off pieces. Usage: 2_plan.py <work dir> <zone>"""
import json, os, sys, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src'))
import city as CT, shapely
from shapely.geometry import Point
from shapely.ops import unary_union
work, zone = sys.argv[1:3]
C0, R, NAMES = {'circus': ((-5, 4), 150, ('Oxford Street', 'Regent Street')), 'quadrant': ((348, -580), 125, ('Regent Street',)), 'selfridges': ((-768, -156), 105, ('Oxford Street',))}[zone]
C = CT.City(center=C0); near = [b['g'] for b in C.B if b['g'].distance(Point(C0)) < R + 40]
W = unary_union([g for r, g in C.roads if r.get('name') in NAMES]).buffer(13).intersection(Point(C0).buffer(R)).difference(unary_union(near).buffer(.45)); W = max(getattr(W, 'geoms', [W]), key=lambda g: g.area); shapely.prepare(W)
z = np.load(f'{work}/geo.npz'); V, I, H, N, inst = z['V'], z['I'], z['H'], z['N'], z['inst']; n = len(H)
lo, hi = np.zeros((n, 3)), np.zeros((n, 3))
for i, (vo, vn, _, _) in enumerate(H): p = V[vo:vo + vn, :3]; lo[i], hi[i] = p.min(0), p.max(0)
g = inst[:, 0].astype(int); A = inst[:, 1:].reshape(-1, 3, 4); c, h = (lo[g] + hi[g]) / 2, (hi[g] - lo[g]) / 2; wc = np.einsum('nij,nj->ni', A[:, :, :3], c) + A[:, :, 3]; wh = np.einsum('nij,nj->ni', abs(A[:, :, :3]), h)
d2 = shapely.distance(W, shapely.box(wc[:, 0] - wh[:, 0], wc[:, 1] - wh[:, 1], wc[:, 0] + wh[:, 0], wc[:, 1] + wh[:, 1])); up = np.maximum(wc[:, 2] - wh[:, 2] - 1.7, 0); d = np.hypot(d2, up)
use = np.bincount(g, minlength=n); fine = np.searchsorted((34, 95), d)                      # finest level ever needed
geoms, out, cells = [], [], {}; big = wh[:, :2].max(1) > 25
for k in range(len(g)):
    if use[g[k]] == 1 and not big[k]: cells.setdefault((int(wc[k, 0] // 18), int(wc[k, 1] // 18), int(fine[k])), []).append(k)
    else:
        key = ('m', int(g[k]))
        if key not in cells: cells[key] = len(geoms); geoms.append(dict(parts=[[int(g[k])]], fine=9, name=str(N[g[k]])))
        G = geoms[cells[key]]; G['fine'] = min(G['fine'], int(fine[k])); out.append([cells[key], *A[k].ravel().tolist()])
for key, ks in list(cells.items()):
    if key[0] == 'm': continue
    out.append([len(geoms), *np.eye(4)[:3].ravel().tolist()]); geoms.append(dict(parts=[[int(g[k]), *A[k].ravel().tolist()] for k in ks], fine=key[2], name='cell'))
V.astype('f4').tofile(f'{work}/V.bin'); I.tofile(f'{work}/I.bin'); z['M'].tofile(f'{work}/M.bin')
mats = [str(m) for m in z['mats']]; json.dump(dict(H=H.tolist(), geoms=geoms, inst=out, mats=mats), open(f'{work}/plan.json', 'w'))
x0, y0, x1, y1 = W.bounds; q = .25; X, Y = np.meshgrid(np.arange(x0, x1, q) + q / 2, np.arange(y0, y1, q) + q / 2); mask = shapely.contains_xy(W, X, Y); np.savez(f'{work}/walk.npz', mask=mask, o=(x0, y0), q=q)
print(zone, 'walk area', round(W.area), 'bounds', [round(v) for v in W.bounds], 'geoms', len(geoms), 'instances', len(out), 'finest level counts', np.bincount([G['fine'] for G in geoms]))
