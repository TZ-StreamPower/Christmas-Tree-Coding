"""Check modelled heights against a photograph: solve camera and one vertical scale from footprint corners.
Horizontal positions come from the mapped footprint, so the scale is an independent estimate of real height
(1.00 = the model is right). Usage: solve_height.py points.json"""
import json, math, sys
import numpy as np
from scipy.optimize import least_squares
def proj(q, X, wh):
    x, y, z, yaw, pit, rol, f, s = q; f *= 1000; X = X * [1, 1, s]
    fw = np.array([math.cos(pit) * math.cos(yaw), math.cos(pit) * math.sin(yaw), math.sin(pit)]); r = np.array([math.sin(yaw), -math.cos(yaw), 0]); u = np.cross(r, fw)
    r, u = r * math.cos(rol) + u * math.sin(rol), u * math.cos(rol) - r * math.sin(rol); d = X - [x, y, z]; w = np.maximum(d @ fw, .5); return np.c_[wh[0] / 2 + f * (d @ r) / w, wh[1] / 2 - f * (d @ u) / w]
def solve(pts, wh, starts, look, eye=1.65, fix=None, tol=6):
    """eye: assumed lens height above the road, held within 0.5 m because it sets the zero of the vertical scale."""
    X, U = np.array([p[:3] for p in pts], float), np.array([p[3:] for p in pts], float); best = None
    for x0, y0 in starts:
        q0 = [x0, y0, eye, math.atan2(look[1] - y0, look[0] - x0), .1, 0, 1.0 * wh[0] / 1000, 1.0]; lo = [-1e4, -1e4, eye - .5, -10, -.6, -.15, .3, .5]; hi = [1e4, 1e4, eye + .5, 10, .8, .15, 12, 1.6]
        if fix: lo[7], hi[7], q0[7] = fix - 1e-6, fix + 1e-6, fix
        r = least_squares(lambda q: (proj(q, X, wh) - U).ravel(), q0, bounds=(lo, hi), loss='soft_l1', f_scale=tol, x_scale=[10, 10, .3, .3, .1, .05, .5, .1])
        if best is None or r.cost < best.cost: best = r
    e = proj(best.x, X, wh) - U; return best.x, e
def report(d):
    a = (d['points'], d['size'], d['starts'], d['look'], d.get('eye', 1.65)); q, e = solve(*a); rms = lambda e: float(np.sqrt((e ** 2).sum(1).mean()))
    print(f"{d['name']}: scale {q[7]:.3f}, rms {rms(e):.1f} px of {d['size'][0]}, camera {q[:3].round(1).tolist()}, f35 {q[6] * 1000 / d['size'][0] * 36:.0f} mm")
    # spread: leave one point out, and residual when the scale is forced
    s = [solve([p for j, p in enumerate(a[0]) if j != i], *a[1:])[0][7] for i in range(len(a[0]))]; print('  leave-one-out scale', round(min(s), 3), 'to', round(max(s), 3))
    for f in d.get('test', (.75, .85, 1.0, 1.15)): print(f'  forced scale {f}: rms {rms(solve(*a, fix=f)[1]):.1f} px')
    return q, e
if __name__ == '__main__': [report(d) for d in json.load(open(sys.argv[1]))]
