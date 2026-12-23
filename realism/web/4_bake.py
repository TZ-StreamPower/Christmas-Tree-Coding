"""Step 4: per-vertex ambient occlusion and day/dusk irradiance volumes, ray traced against the whole scene. Usage: 4_bake.py <work dir> <zone>"""
import json, math, os, sys, time, numpy as np, cv2, shapely
from embreex import rtcore_scene as rtcs; from embreex.mesh_construction import TriangleMesh
from scipy.ndimage import distance_transform_edt, map_coordinates
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from materials import params, T; sys.path.insert(0, os.path.join(T, '..', 'src'))
work, zone = sys.argv[1:3]; t0 = time.time(); P = json.load(open(f'{work}/plan.json')); G = {g['g']: g for g in json.load(open(f'{work}/s0.json'))}; V = np.fromfile(f'{work}/sv0.bin', 'f4').reshape(-1, 9); I = np.fromfile(f'{work}/si0.bin', 'u4'); rng = np.random.default_rng(4)
mp = [params(n) for n in P['mats']]; ALB = np.array([p['color'] for p in mp]); TY = np.array([p['type'] for p in mp]); EM = np.minimum(np.array([p['emit'] if p['type'] != 7 else p['color'] for p in mp]), 3); IND = np.array([p['indoor'] for p in mp]); inst = P['inst']; name = P['mats']
# world-space occluders: finest level of every instance, without glass
B, Bm, first = [], [], {}
for k, (g, *A) in enumerate(inst):
    g = int(g); l = G[g]['lods'][0]
    if l is None: continue
    if g not in first: first[g] = k
    vo, nv, io, ni = l; v = V[vo:vo + nv]; A = np.array(A).reshape(3, 4); t = I[io:io + ni].reshape(-1, 3); m = v[t[:, 0], 8].astype(int); ok = TY[m] != 8; B.append((v[:, :3] @ A[:, :3].T + A[:, 3]).astype('f4')[t[ok]]); Bm.append(m[ok])
B = np.concatenate(B); Bm = np.concatenate(Bm); Bn = np.cross(B[:, 1] - B[:, 0], B[:, 2] - B[:, 0]); Bn /= np.maximum(np.linalg.norm(Bn, axis=1, keepdims=True), 1e-12); O = B.mean((0, 1)).astype('f4'); O[2] = 0
S = rtcs.EmbreeScene(); TriangleMesh(S, B - O); print(zone, 'occluder tris', len(B), f'{time.time()-t0:.0f}s', flush=True)
def trace(o, d, far=1e4, q='INTERSECT'):
    out = []
    for a in range(0, len(o), 1 << 20): b = slice(a, a + (1 << 20)); out.append(S.run((o[b] - O).astype('f4'), d[b].astype('f4'), dists=np.full(len(o[b]), far, 'f4'), query=q))
    return np.concatenate(out)
def basis(n): s = np.where(n[:, 2] >= 0, 1., -1.); a = -1 / (s + n[:, 2]); b = n[:, 0] * n[:, 1] * a; return np.stack([1 + s * n[:, 0] ** 2 * a, s * b, -s * n[:, 0]], 1), np.stack([b, s + n[:, 1] ** 2 * a, -n[:, 1]], 1)
# ambient occlusion: area samples splatted to vertices, so long triangles do not darken as a whole
AO = np.full(len(V), 255, 'u1'); R = 22; REACH = 1.1; so, sd, own = [], [], []; RO = []; RO = []
if len(sys.argv) > 3 and sys.argv[3] == 'ind': AO = np.fromfile(f'{work}/ao.bin', 'u1')
def flush():
    global so, sd, own
    if not so: return
    hit = trace(np.concatenate(so), np.concatenate(sd), REACH, 'DISTANCE'); vis = np.where(hit < REACH * .999, np.sqrt(np.clip(hit / REACH, 0, 1)), 1).reshape(-1, R).mean(1); a = 0
    for vo, nv, t, bc, aw in own:                                 # area weights: a small dark recess must not stain the wall that shares its corner
        n = len(bc); w = np.zeros(nv); s = np.zeros(nv)
        for c in range(3): k = aw * (bc[:, c] ** 2 + 1e-4); np.add.at(w, t[:, c], k); np.add.at(s, t[:, c], k * vis[a:a + n])
        AO[vo:vo + nv] = np.clip(np.where(w > 0, s / np.maximum(w, 1e-9), 1) * 255, 0, 255).astype('u1'); a += n
    so, sd, own = [], [], []
part = sys.argv[3] if len(sys.argv) > 3 else 'all'; cnt = 0          # 'ao', 'gnd' or 'vol' redo one part only
EMAX = 4.                                                         # indoor materials store lamp light instead of occlusion: E = EMAX * (byte / 255) ** 2
def clusters(mats, r):
    a = np.nonzero(np.isin(np.array(name)[Bm], mats))[0]
    if not len(a): return np.zeros((0, 5))
    c3 = B[a].mean(1); ar = np.linalg.norm(np.cross(B[a, 1] - B[a, 0], B[a, 2] - B[a, 0]), axis=1) / 2; rad = np.array([params(name[i])['emit'][0] for i in Bm[a]]); tr = cKDTree(c3); lab = -np.ones(len(a), int); nl = 0
    for j in np.argsort(-ar):
        if lab[j] < 0: s = [x for x in tr.query_ball_point(c3[j], r) if lab[x] < 0]; lab[s] = nl; nl += 1
    w = np.bincount(lab, ar); return np.c_[np.stack([np.bincount(lab, ar * c3[:, k]) / w for k in range(3)], 1), w / 4, np.bincount(lab, ar * rad) / w]
LAMP = clusters(['shoplamp', 'lamp', 'taxi'], .45); LT = cKDTree(LAMP[:, :3]) if len(LAMP) else None; print(zone, 'indoor lamps', len(LAMP), flush=True)
def lamplight(p, n):                                               # direct light of the nearest lamps plus a share for light bouncing round the room
    res = np.zeros(len(p))
    if LT is None or not len(p): return res
    d, j = LT.query(p, 6, distance_upper_bound=7.)
    for k in range(6):
        s = np.nonzero(np.isfinite(d[:, k]))[0]; l = LAMP[j[s, k]]; r = l[:, :3] - p[s]; dd = np.maximum(d[s, k], .35); r = r / np.maximum(np.linalg.norm(r, axis=1, keepdims=True), 1e-6); g_ = np.maximum((r * n[s]).sum(1), 0); e = l[:, 3] * l[:, 4] / dd ** 2; o_ = p[s] + n[s] * .06; v = trace(o_, r, 9, 'DISTANCE') > dd - .4 if len(s) else np.zeros(0, bool); np.add.at(res, s, e * v * g_ + .35 * l[:, 3] * l[:, 4] / (dd ** 2 + 2.) * (d[s, k] < 6))
    return res
for g, k in (first.items() if part in ('all', 'ao', 'ind') else ()):
    A = np.array(inst[k][1:]).reshape(3, 4)
    for lv, l in enumerate(G[g]['lods'], G[g]['fine']):
        if not l or not l[1]: continue
        vo, nv, io, ni = l; v = V[vo:vo + nv]; t = I[io:io + ni].reshape(-1, 3); p = v[:, :3] @ A[:, :3].T + A[:, 3]; f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]); ar = np.linalg.norm(f, axis=1); f /= np.maximum(ar, 1e-12)[:, None]
        nn = v[:, 3:6] @ np.linalg.inv(A[:, :3]); flip = (f * nn[t[:, 0]]).sum(1) < 0; f[flip] *= -1; rep = np.clip(3 + np.sqrt(ar / 2) * 7, 2, 40).astype(int); aw = np.repeat(ar / rep + 1e-9, rep); t = np.repeat(t, rep, 0); f = np.repeat(f, rep, 0)      # two samples per triangle, more on large ones
        r = rng.random((len(t), 3)) ** .8; bc = -np.log(np.maximum(r, 1e-9)); bc /= bc.sum(1, keepdims=True); q = (p[t] * bc[:, :, None]).sum(1) + f * (.02, .10, .32)[lv]; X, Y = basis(f)      # coarse levels stray from the occluders, so start further out
        u = rng.random((len(t), R, 2)); ph = u[..., 0] * 2 * np.pi; s = np.sqrt(u[..., 1]); d = (X[:, None] * (s * np.cos(ph))[..., None] + Y[:, None] * (s * np.sin(ph))[..., None] + f[:, None] * np.sqrt(1 - u[..., 1])[..., None]); 
        if part != 'ind': so.append(np.repeat(q, R, 0).astype('f4')); sd.append(d.reshape(-1, 3).astype('f4')); own.append((vo, nv, t, bc, aw)); cnt += len(q) * R
        k = np.nonzero(IND[v[:, 8].astype(int)] > 0)[0]
        if len(k):
            vn = np.zeros((nv, 3)); a0 = np.repeat(f * aw[:, None], 3, 0); np.add.at(vn, t.ravel(), a0); vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-9); e = np.maximum(lamplight(p[k], vn[k]), lamplight(p[k], -vn[k])); RO.append((vo + k, np.sqrt(np.clip(e / EMAX, 0, 1)) * 255))
        if sum(map(len, so)) > 3e6: flush()
if part in ('all', 'ao', 'ind'):
    flush()
    for k, e in RO: AO[k] = e
    AO.tofile(f'{work}/ao.bin'); print(zone, f'ao {cnt/1e6:.0f}M rays {time.time()-t0:.0f}s mean', AO.mean().round(), flush=True)
if part in ('ao', 'ind'): sys.exit()
# contact shade on the ground, where triangles are far too large for vertex values
W = np.load(f'{work}/walk.npz'); o = W['o']; h, w = W['mask'].shape
if part in ('all', 'gnd'):
    gq, pd = .16, 10.; gw, gh = int((w * .25 + 2 * pd) / gq), int((h * .25 + 2 * pd) / gq); A = np.zeros((gh, gw), 'f4'); K = 24; u = (np.arange(K) + .5) / K; a0 = np.arange(K) * math.pi * (3 - 5 ** .5)
    for r in range(0, gh, 256):
        rr = min(256, gh - r); Y, X = np.mgrid[r:r + rr, 0:gw]; q = np.stack([o[0] - pd + (X.ravel() + .5) * gq, o[1] - pd + (Y.ravel() + .5) * gq, np.full(X.size, .16)], 1).astype('f4'); an = rng.random((len(q), 1)) * 2 * np.pi + a0; s = np.sqrt(u); d = np.stack([np.cos(an) * s, np.sin(an) * s, np.broadcast_to(np.sqrt(1 - u), an.shape)], -1).reshape(-1, 3)
        t = trace(np.repeat(q, K, 0), d, 2.2, 'DISTANCE').reshape(-1, K); A[r:r + rr] = np.where(t < 2.19, np.sqrt(np.clip(t / 2.2, 0, 1)), 1).mean(1).reshape(rr, gw)
    A = cv2.GaussianBlur(A, (0, 0), .8); (np.clip(A, 0, 1) * 255 + .5).astype('u1').tofile(f'{work}/gnd.bin'); json.dump(dict(w=gw, h=gh, q=gq, o=[float(o[0] - pd), float(o[1] - pd)]), open(f'{work}/gnd.json', 'w')); print(zone, 'ground', gw, gh, f'{time.time()-t0:.0f}s', flush=True)
if part == 'gnd': sys.exit()
# irradiance volumes
pad = 42; st = 2.0; org = np.array([o[0] - pad, o[1] - pad, .9]); dim = np.array([int((w * .25 + 2 * pad) / st) + 1, int((h * .25 + 2 * pad) / st) + 1, 17])
gz, gy, gx = np.meshgrid(*[np.arange(n) for n in dim[::-1]], indexing='ij'); pr = org + np.stack([gx, gy, gz], -1).reshape(-1, 3) * st
up = trace(pr, np.tile([0, 0, 1.], (len(pr), 1)), 200, 'DISTANCE')
import city as CT; bl = shapely.union_all([b['g'] for b in CT.City(center=tuple(org[:2])).B if b['g'].distance(shapely.box(*org[:2], *(org + dim * st)[:2])) < 1]).buffer(-.2); good = (up > 199) | ~shapely.contains_xy(bl, pr[:, 0], pr[:, 1])      # no probes inside buildings
idx = np.nonzero(good)[0]; NR = 72 if len(idx) < 2e5 else 34; f = (np.arange(NR) + .5) / NR; ph = np.arange(NR) * math.pi * (3 - 5 ** .5); D0 = np.stack([np.cos(ph) * np.sqrt(1 - (1 - 2 * f) ** 2), np.sin(ph) * np.sqrt(1 - (1 - 2 * f) ** 2), 1 - 2 * f], 1)
an = rng.random(len(idx)) * 2 * np.pi; ca, sa = np.cos(an), np.sin(an); D = np.stack([ca[:, None] * D0[None, :, 0] - sa[:, None] * D0[None, :, 1], sa[:, None] * D0[None, :, 0] + ca[:, None] * D0[None, :, 1], np.broadcast_to(D0[None, :, 2], (len(idx), NR))], -1).reshape(-1, 3).astype('f4')
Q = np.repeat(pr[idx], NR, 0).astype('f4'); tri = trace(Q, D); miss = tri < 0; HI = np.nonzero(~miss)[0]; ti = tri[HI]; n = Bn[ti]; n = np.where((n * D[HI]).sum(1, keepdims=True) > 0, -n, n); e = ((B[ti, 0] - Q[HI]) * Bn[ti]).sum(1) / np.where(abs((D[HI] * Bn[ti]).sum(1)) < 1e-6, 1e-6, (D[HI] * Bn[ti]).sum(1)); X = Q[HI] + D[HI] * np.clip(e, 0, 1e3)[:, None] + n * .03; m = Bm[ti]; al = ALB[m]; tight = np.bincount(HI // NR, np.clip(e, 0, 1e3) < .55, len(idx)) / NR; good[idx[tight > .42]] = False; print(zone, 'embedded', int((tight > .42).sum()), 'probes', len(idx), 'of', len(pr), f'{time.time()-t0:.0f}s', flush=True)
def generic_median(a):                                              # median of the valid 3x3x3 neighbours: tames probes that sit beside a lamp
    p = np.pad(a, 1, constant_values=np.nan); s = np.stack([p[1 + i:p.shape[0] - 1 + i, 1 + j:p.shape[1] - 1 + j, 1 + k:p.shape[2] - 1 + k] for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)]); s.sort(0); n = (~np.isnan(s)).sum(0); return np.take_along_axis(s, np.maximum(n - 1, 0)[None] // 2, 0)[0]
def sky(file, rot, k, sun=True):
    im = cv2.imread(f'{T}/sky/{file}.hdr', cv2.IMREAD_UNCHANGED)[:, :, ::-1].astype('f8') * k; L = im.sum(2); H_, W_ = L.shape; y, x = np.unravel_index(L.argmax(), L.shape); wt = np.sin((np.arange(H_) + .5) / H_ * np.pi)[:, None] * (np.pi / H_) * (2 * np.pi / W_); s = L > max(L.max() * .02, 40 * k * 3)
    az = -((x + .5) / W_ - .5) * 2 * np.pi - math.radians(rot); el = math.pi / 2 - (y + .5) / H_ * math.pi; E = (im * (s * wt)[..., None]).sum((0, 1)) if s.any() else np.zeros(3); im = np.where(s[..., None], np.median(im[max(y - 60, 0):y + 60, max(x - 60, 0):x + 60].reshape(-1, 3), 0), im)
    sm = cv2.resize(im.astype('f4'), (256, 128), interpolation=cv2.INTER_AREA); r = math.radians(rot)
    def look(d): x, y = d[:, 0] * math.cos(r) - d[:, 1] * math.sin(r), d[:, 0] * math.sin(r) + d[:, 1] * math.cos(r); u = -np.arctan2(y, x) / (2 * np.pi) + .5; v = .5 - np.arcsin(np.clip(d[:, 2], -1, 1)) / np.pi; return sm[np.minimum((v * 128).astype(int), 127), (u * 256).astype(int) % 256]
    return look, np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)]), E
info = {}; INS = np.zeros((len(HI), 3)); k = np.nonzero(IND[m] > 0)[0]; INS[k] = lamplight(X[k], n[k])[:, None] * np.array([1, .9, .76]); print(zone, 'indoor hits', len(k), 'mean light', INS[k].mean().round(3), flush=True)
for mode, file, rot, k in (('day', 'kloofendal_48d_partly_cloudy_puresky', 60, 1.), ('dusk', 'kloppenheim_06_puresky', 100, .06)):
    look, sd_, E = sky(file, rot, k); Lsky = np.zeros((len(D), 3)); Lsky[miss] = look(D[miss]); c = np.maximum(n @ sd_, 0); lit = np.zeros(len(HI), bool); q = np.nonzero(c > 0)[0]; use = E.sum() > .02 and sd_[2] > .05
    if use: lit[q] = trace(X[q], np.tile(sd_, (len(q), 1)), 1e4, 'OCCLUDED') < 0 if False else trace(X[q], np.tile(sd_, (len(q), 1)), 1e3, 'DISTANCE') > 999
    base = (c * lit)[:, None] * E if use else np.zeros((len(HI), 3)); direct = np.zeros((len(idx), 4, 3)); em = EM[m] * (TY[m] >= 7)[:, None]; inside = INS; lamps = []
    if mode == 'dusk':                                            # street lanterns as point sources, nearest four, shadow tested
        a = np.nonzero(np.array(name)[Bm] == 'opal')[0]
        if len(a):
            c3 = B[a].mean(1); ar = np.linalg.norm(np.cross(B[a, 1] - B[a, 0], B[a, 2] - B[a, 0]), axis=1) / 2; tr = cKDTree(c3); lab = -np.ones(len(a), int); nl = 0
            for j in range(len(a)):
                if lab[j] < 0: s = tr.query_ball_point(c3[j], .55); s = [x for x in s if lab[x] < 0]; lab[s] = nl; nl += 1
            lamps = np.stack([np.r_[np.average(c3[lab == j], 0, ar[lab == j]), ar[lab == j].sum() / 4] for j in range(nl)]); lamps = lamps[lamps[:, 3] > .01]; col = np.array([.85, .663, .425]) * 7.15; kt = cKDTree(lamps[:, :3])
            def near(p, nrm=None):
                res = np.zeros((len(p), 3)); vec = np.zeros((len(p), 3)); d, j = kt.query(p, 4, distance_upper_bound=26)
                for z_ in range(4):
                    s = np.nonzero(np.isfinite(d[:, z_]))[0]; r = lamps[j[s, z_], :3] - p[s]; dd = np.maximum(d[s, z_], 1.4); r = r / np.maximum(np.linalg.norm(r, axis=1, keepdims=True), 1e-6); g_ = np.ones(len(s)) if nrm is None else np.maximum((r * nrm[s]).sum(1), 0); u = g_ > .01; s, r, dd, g_ = s[u], r[u], dd[u], g_[u]
                    v = trace(p[s] + r * .02, r, 30, 'DISTANCE') > d[s, z_] - .5; e = (lamps[j[s, z_], 3] / dd ** 2 * g_ * v)[:, None] * col; res[s] += e
                    if nrm is None: vec[s] += e.mean(1, keepdims=True) * r
                return (res, vec) if nrm is None else res
            base = base + near(X, n); r0, r1 = near(pr[idx]); direct = (r0 / (4 * np.pi), r1 / (4 * np.pi))
    vol = np.zeros((*dim[::-1], 6)); irr = np.zeros((len(HI), 3))
    for it in range(3):
        L = Lsky.copy(); L[HI] = al / np.pi * (base + irr + inside) + em; L = L.reshape(len(idx), NR, 3); r0 = L.mean(1); r1 = (L.mean(2)[..., None] * D.reshape(len(idx), NR, 3)).mean(1)
        if len(lamps): r0 = r0 + direct[0]; r1 = r1 + direct[1]
        F = np.zeros((len(pr), 6)); F[idx] = np.c_[r0, r1]; F = F.reshape(*dim[::-1], 6); mk_ = good.reshape(dim[::-1]); lm = np.where(mk_, F[..., :3].mean(-1), np.nan); md = generic_median(lm); lo_, hi_ = (.62, 1.35) if mode == 'day' else (.55, 3.6); F = np.nan_to_num(F * np.clip(np.ones_like(lm), lo_ * md / np.maximum(lm, 1e-6), hi_ * md / np.maximum(lm, 1e-6))[..., None]); mk = good.reshape(dim[::-1]); near_ = distance_transform_edt(~mk, sampling=(2.5, 1, 1), return_indices=True, return_distances=False); vol = F[tuple(near_)]
        cc = ((X + n * .8 - org) / st)[:, ::-1].T; s = np.stack([map_coordinates(vol[..., c_], cc, order=1, mode='nearest') for c_ in range(6)], 1); irr = np.maximum(np.pi * s[:, :3] + 2 * np.pi * (s[:, 3:] * n).sum(1, keepdims=True), .15 * np.pi * s[:, :3])
    sc = float(np.percentile(vol[..., :3], 99.8)); lum = vol[..., :3].mean(-1, keepdims=True); a = np.clip(np.sqrt(np.clip(vol[..., :3] / sc, 0, 1)) * 255 + .5, 0, 255).astype('u1'); b = np.clip((vol[..., 3:] / np.maximum(lum, 1e-6)) * 127.5 + 128, 0, 255).astype('u1'); np.concatenate([a, b], -1).tofile(f'{work}/vol_{mode}.bin')
    info[mode] = dict(scale=sc, sun=sd_.tolist(), sunE=(E if use else E * 0).tolist(), sky=file, rot=rot, k=k); print(zone, mode, 'sun', sd_.round(3), 'E', E.round(3), 'lamps', len(lamps), 'mean', vol[0, ..., :3].mean((0, 1)).round(3), f'{time.time()-t0:.0f}s', flush=True)
json.dump(dict(org=org.tolist(), step=st, dim=dim.tolist(), modes=info), open(f'{work}/vol.json', 'w'))
