"""The picture between two pictures. The street is carried over by its true depth, from both sides, to where the eye is at that moment;
what is left over, walkers and cars moving on their own, is met half way by optical flow. So the city can be rendered twelve times a second and shown twenty-four."""
import numpy as np, cv2, numba as nb
from comp import rays, project
PANE = []                                                                                         # numbers of the glass materials, set by whoever calls
@nb.njit(cache=True)
def splat(x, y, d, H, W):
    o = np.full((H, W), np.float32(1e9), np.float32)
    for i in range(x.shape[0]):
        for j in range(x.shape[1]):
            if d[i, j] <= .02: continue
            u, v = int(np.floor(x[i, j])), int(np.floor(y[i, j]))
            for a in (0, 1):
                for b in (0, 1):
                    if 0 <= u + a < W and 0 <= v + b < H and d[i, j] < o[v + b, u + a]: o[v + b, u + a] = d[i, j]
    return o
def carry(b, im, cam, gx, gy):
    """one picture (buffers, look) seen from cam: look, depth, how far it can be trusted"""
    H, W = im.shape[:2]; z = np.minimum(b['z'], 5000).astype('f4'); g_ = np.isin(b['mat'], PANE)      # a pane of glass gives its own depth here and there and what stands behind it everywhere else
    if g_.any(): z_ = np.where(g_, 0, z); z_ = cv2.dilate(z_.astype('f4'), np.ones((3, 3), 'u1')); z = np.where(g_ & (z_ > 0), z_, z)
    P = b['cam'][:3] + rays(b['cam'], gx, gy) * z[..., None]; x, y, d = project(cam, P); s = splat(x.astype('f4'), y.astype('f4'), d.astype('f4'), H, W); hole = s > 1e8
    m = cv2.medianBlur(np.where(hole, 0, s).astype('f4'), 5); s = np.where(hole & (cv2.blur((~hole).astype('f4'), (5, 5)) > .45), cv2.erode(s, np.ones((5, 5), 'u1')), s); q = cv2.medianBlur(np.minimum(s, 6000).astype('f4'), 5); s = np.where((np.abs(s - q) > .1 * q) & (s < 1e8) & (q < 5500) & (s > q), q, s)       # pin holes, and single points seen through a pane
    hole = s > 1e8; far = cv2.dilate(np.where(hole, 0, s).astype('f4'), np.ones((31, 31), 'u1')); s = np.where(hole, np.where(far > 0, far, 5000), s).astype('f4')
    X = cam[:3] + rays(cam, gx, gy) * s[..., None]; u, v, e = project(b['cam'], X); u, v = u.astype('f4'), v.astype('f4'); o = cv2.remap(im, u, v, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); zb = cv2.remap(z, u, v, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
    ok = (u > 0) & (v > 0) & (u < W - 1) & (v < H - 1) & (e > 0) & (np.abs(zb - e) < .05 * e + .05) & ~hole; n = cv2.remap(im, u, v, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE); o = np.clip(o, 0, 1); o = np.where(ok[..., None], o, n); return o, s, cv2.blur(ok.astype('f4'), (5, 5)) * ok
def tween(A, B, cam, gx, gy, k=.5):
    """A, B: (buffers, look). cam: the eye in between. k: how far along"""
    H, W = A[1].shape[:2]; a, za, wa = carry(*A, cam, gx, gy); b, zb, wb = carry(*B, cam, gx, gy); g = lambda x: (cv2.resize(x, (W // 2, H // 2), interpolation=cv2.INTER_AREA) @ np.array([.3, .55, .15], 'f4') * 255).clip(0, 255).astype('u1')
    F = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); go = [np.isin(q['obj'] // 1, q['obj']) & (q['obj'] >= 900) & (q['obj'] < 4000) & (q['obj'] != 3500) for q in (A[0], B[0])]
    def at(q, m, z):                                                                               # where that picture's movers land
        X = cam[:3] + rays(cam, gx, gy) * z[..., None]; u, v, _ = project(q['cam'], X); return cv2.remap(m.astype('f4'), u.astype('f4'), v.astype('f4'), cv2.INTER_NEAREST)
    m = np.maximum(at(A[0], go[0], za), at(B[0], go[1], zb)); m = np.clip(cv2.GaussianBlur(cv2.dilate(m, np.ones((25, 25), 'u1')), (0, 0), 6), 0, 1)[..., None]; w = lambda p, q: (p * (1 - k) / (p * (1 - k) + q * k + 1e-4))[..., None]
    s = w(wa + 1e-3, wb + 1e-3); o = a * s + b * (1 - s)
    m = np.where((np.minimum(za, zb) < 2500)[..., None], np.maximum(m, .999), m)                    # reflections and things behind glass drift too; the flow between the two carried pictures is small
    if m.max() > .01:
        ga, gb = g(a), g(b); f1, f2 = [cv2.resize(F.calc(p, q, None), (W, H), interpolation=cv2.INTER_LINEAR) * 2 for p, q in ((ga, gb), (gb, ga))]; r = lambda im, fl, t: cv2.remap(im, (gx - fl[..., 0] * t).astype('f4'), (gy - fl[..., 1] * t).astype('f4'), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        pa, pb = r(a, f1, k), r(b, f2, 1 - k); va, vb = r(wa, f1, k), r(wb, f2, 1 - k); s = w(va + 1e-3, vb + 1e-3); o = o * (1 - m) + (pa * s + pb * (1 - s)) * m
    o = np.ascontiguousarray(o.astype('f4')); c = np.dstack([cv2.medianBlur(np.ascontiguousarray(o[..., i]), 3) for i in range(3)]); e = cv2.dilate((np.minimum(wa, wb) < .97).astype('u1'), np.ones((5, 5), 'u1')) > 0
    return np.where((e & (np.abs(o - c).max(-1) > .07))[..., None], c, o).astype('f4')                # single points left on edges that one side could not see
