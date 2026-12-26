"""risky.py <work> <shot>...: which in-between pictures cannot be made from their neighbours. Part of the frame (per mille) that slides against its surroundings by more than 14 pixels to the middle; in shots with hands also how much hand there is, for hands go with the eye. --ranges: what to render again, every picture."""
import sys, os, json, numpy as np, cv2, front, zipfile
from comp import rays, project, W, H
RANGES = '--ranges' in sys.argv; sys.argv = [x for x in sys.argv if x != '--ranges']; w = sys.argv[1]; HANDS = ('s01', 's05', 's08', 's17', 's18', 's30', 's32', 's33'); gy, gx = np.mgrid[0:H:6, 0:W:6].astype('f4')
for s in sys.argv[2:]:
    D = f'{w}/{s}_n'
    if not os.path.isdir(D): continue
    have = sorted(int(f[:4]) for f in os.listdir(D) if f[4:] == '.npz'); P = front.cut(s) if s != 's01' else np.tile(front.walk('q')[round(10.9 * 24)], (73, 1)); out = []
    for a, b in zip(have, have[1:]):
        if b - a < 2: continue
        q = np.load(f'{D}/{a:04d}.npz'); z = q['z'].astype('f4')[::6, ::6]; m = (a + b) // 2; X = P[a][:3] + rays(P[a], gx, gy) * np.minimum(z, 5000)[..., None]; u, v, e = project(P[m], X); d = np.dstack([u - gx, v - gy]).astype('f4'); base = cv2.blur(d, (61, 61)); r = np.hypot(*np.moveaxis(d - base, -1, 0)); zmin = cv2.erode(z, np.ones((7, 7))); zmax = cv2.dilate(z, np.ones((7, 7))); edge = zmax > 1.5 * zmin; near = ((z < .85) & (z > .02)).mean() if s in HANDS else 0; out.append((m, int(1000 * max(((r > 14) & edge & (e > .05)).mean(), near * .5))))
    if RANGES:                                                                                    # from:to, near ones joined, for front.py with step 1
        bad = [m for m, v in out if v > 8]; R = []
        for m in bad:
            if R and m - R[-1][1] <= 8: R[-1][1] = m + 1
            else: R.append([m, m + 1])
        print(s, *(f'{a}:{b}' for a, b in R)); continue
    print(s, 'step', have[1] - have[0], ' '.join(f'{m}:{v}' for m, v in out if v > 3))
