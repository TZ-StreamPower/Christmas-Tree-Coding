"""Step 4b: take vehicles, people, lamp posts and railings out of the walkable mask. Usage: 4b_walk.py <work dir>"""
import json, sys, numpy as np
from scipy import ndimage as nd
work = sys.argv[1]; w = np.load(f'{work}/walk.npz'); mask, o, q = w['mask'], w['o'], float(w['q']); P = json.load(open(f'{work}/plan.json')); G = {g['g']: g for g in json.load(open(f'{work}/s0.json'))}; V = np.fromfile(f'{work}/sv0.bin', 'f4').reshape(-1, 9); I = np.fromfile(f'{work}/si0.bin', 'u4'); H, W = mask.shape; hit = np.zeros(mask.shape, bool); rng = np.random.default_rng(1)
for g, *A in P['inst']:
    l = G[int(g)]['lods'][0]
    if l is None or not l[1]: continue
    vo, nv, io, ni = l; A = np.array(A).reshape(3, 4); p = V[vo:vo + nv, :3] @ A[:, :3].T + A[:, 3]; lo, hi = p.min(0), p.max(0)
    if hi[2] < .4 or lo[2] > 1.8 or hi[0] < o[0] or hi[1] < o[1] or lo[0] > o[0] + W * q or lo[1] > o[1] + H * q: continue
    t = p[I[io:io + ni].reshape(-1, 3)]; t = t[(t[:, :, 2].max(1) > .4) & (t[:, :, 2].min(1) < 1.8)]
    if not len(t): continue
    ar = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2; k = np.clip((ar * 90).astype(int), 3, 4000); t = np.repeat(t, k, 0); b = rng.dirichlet((.6, .6, .6), len(t)); s = (t * b[:, :, None]).sum(1); s = s[(s[:, 2] > .4) & (s[:, 2] < 1.8)]
    x, y = ((s[:, 0] - o[0]) / q).astype(int), ((s[:, 1] - o[1]) / q).astype(int); ok = (x >= 0) & (y >= 0) & (x < W) & (y < H); hit[y[ok], x[ok]] = True
free = mask & ~nd.binary_dilation(hit, nd.generate_binary_structure(2, 1), 1); lab, n = nd.label(free); free = lab == 1 + np.argmax(nd.sum(free, lab, range(1, n + 1)))
np.packbits(free, axis=1, bitorder='little').tofile(f'{work}/walk.bin'); json.dump(dict(w=W, h=H, o=[float(x) for x in o], q=q), open(f'{work}/walk.json', 'w')); print(work.split('/')[-1], 'free area', round(free.sum() * q * q), 'of', round(mask.sum() * q * q))
