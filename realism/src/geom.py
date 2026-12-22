"""Geometry accumulator and architectural primitives.

Everything is authored in facade-local metres: u along the wall (to the right seen from the
street), d outward from the wall plane, z up. UVs are metric and derived in local space, so
ashlar coursing follows curved walls. Paths bend local geometry on to real footprints."""
import math
import numpy as np

class G:
    def __init__(s): s.V, s.F, s.M, s.S, s.n = [], [], [], [], 0
    def add(s, v, f, mat, smooth=False):
        v = np.asarray(v, float).reshape(-1, 3); f = np.asarray(f, int)
        if f.shape[1] == 3: f = np.c_[f, np.full(len(f), -1)]
        s.V.append(v); s.F.append(np.where(f >= 0, f + s.n, -1)); s.M += [mat] * len(f); s.S += [smooth] * len(f); s.n += len(v)
    def merge(s, o, at=(0, 0, 0), scale=(1, 1, 1), rot=0.0):
        """Insert a copy of another accumulator (rot about z, then scale, then offset)."""
        if not o.n: return
        v = np.concatenate(o.V) * np.asarray(scale, float); c, k = math.cos(rot), math.sin(rot)
        v = np.c_[v[:, 0] * c - v[:, 1] * k, v[:, 0] * k + v[:, 1] * c, v[:, 2]] + np.asarray(at, float)
        f = np.concatenate(o.F); s.V.append(v); s.F.append(np.where(f >= 0, f + s.n, -1)); s.M += o.M; s.S += o.S; s.n += len(v)
    def arrays(s):
        V = np.concatenate(s.V); F = np.concatenate(s.F)
        a = V[F[:, 1]] - V[F[:, 0]]; b = V[F[:, 2]] - V[F[:, 0]]; N = np.abs(np.cross(a, b))
        ax = N.argmax(1)                                    # dominant local axis -> metric UV
        U = np.where((ax == 0)[:, None], V[F, 1], V[F, 0]); W = np.where((ax == 2)[:, None], V[F, 1], V[F, 2])
        return V, F, np.stack([U, W], -1), np.array(s.M), np.array(s.S)

BOX = np.array([[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 6, 7], [3, 2, 1, 0]])
def box(g, u0, u1, d0, d1, z0, z1, mat):
    g.add([[u0, d1, z0], [u1, d1, z0], [u1, d0, z0], [u0, d0, z0], [u0, d1, z1], [u1, d1, z1], [u1, d0, z1], [u0, d0, z1]], BOX, mat)
def cbox(g, u0, u1, d0, d1, z0, z1, mat, c=0.012):
    """Box with chamfered street-side edges: catches a highlight like real arrises."""
    P = [(u0, d0), (u0, d1 - c), (u0 + c, d1), (u1 - c, d1), (u1, d1 - c), (u1, d0)]
    I = [(u0 + c, d0), (u0 + c, d1 - c), (u0 + c, d1 - c), (u1 - c, d1 - c), (u1 - c, d1 - c), (u1 - c, d0)]
    r = lambda Q, z: [(u, d, z) for u, d in Q]; v = r(I, z0) + r(P, z0 + c) + r(P, z1 - c) + r(I, z1); f = []
    for k in range(3):
        for i in range(5): f.append((k * 6 + i, k * 6 + 6 + i, k * 6 + 7 + i, k * 6 + i + 1))
    f += [(18, 19, 22, 23), (19, 20, 21, 22), (0, 5, 4, 1), (1, 4, 3, 2)]
    g.add(v, f, mat)
def quad(g, p, mat): g.add(p, [[0, 1, 2, 3]], mat)
def panel(g, u0, u1, z0, z1, d, mat): quad(g, [[u0, d, z0], [u1, d, z0], [u1, d, z1], [u0, d, z1]], mat)

def sweep(g, prof, us, mat, caps=True, smooth=False, closed=False):
    """Sweep a (d,z) profile along u stations (mitred by the path map)."""
    p = np.asarray(prof, float); us = np.asarray(us, float); k, n = len(p), len(us)
    v = np.empty((n, k, 3)); v[:, :, 0] = us[:, None]; v[:, :, 1:] = p
    i, j = np.meshgrid(np.arange(n - 1), np.arange(k if closed else k - 1), indexing='ij'); i, j = i.ravel(), j.ravel(); j2 = (j + 1) % k
    g.add(v, np.c_[i * k + j, (i + 1) * k + j, (i + 1) * k + j2, i * k + j2], mat, smooth)
    if caps:
        for a in (0, n - 1):
            c = v[a].mean(0); g.add(np.r_[v[a], [c]], [[q, (q + 1) % k, k] for q in range(k)], mat)

def lathe(g, prof, n, mat, at=(0, 0, 0), a0=0, a1=2 * math.pi, smooth=True, flute=0):
    """Revolve an (r,z) profile; `flute` carves n/8 flutes for classical shafts."""
    p = np.asarray(prof, float); full = abs(a1 - a0 - 2 * math.pi) < 1e-6; m = n if full else n + 1
    t = a0 + (a1 - a0) * np.arange(m) / n; r = p[:, 0][:, None] * np.ones(m)
    if flute: r = r - flute * np.sqrt(np.clip(1 - ((np.arange(m) % 8) / 3.5 - 1) ** 2, 0, 1)) * (np.arange(m) % 8 < 8)
    v = np.stack([r * np.cos(t), r * np.sin(t), p[:, 1][:, None] * np.ones(m)], -1) + np.asarray(at, float)
    i, j = np.meshgrid(np.arange(len(p) - 1), np.arange(n), indexing='ij'); i, j = i.ravel(), j.ravel(); j2 = (j + 1) % m
    g.add(v, np.c_[i * m + j, i * m + j2, (i + 1) * m + j2, (i + 1) * m + j], mat, smooth)

def tube(g, pts, r, mat, n=8):
    """Round bar along a 3D polyline."""
    P = np.asarray(pts, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    up = np.where(np.abs(T[:, 2:3]) > .9, [[1., 0, 0]], [[0, 0, 1.]]); A = np.cross(T, up); A /= np.linalg.norm(A, axis=1)[:, None]; B = np.cross(T, A)
    t = 2 * np.pi * np.arange(n) / n; rr = np.broadcast_to(r, len(P))[:, None, None]
    v = P[:, None] + rr * (A[:, None] * np.cos(t)[None, :, None] + B[:, None] * np.sin(t)[None, :, None])
    i, j = np.meshgrid(np.arange(len(P) - 1), np.arange(n), indexing='ij'); i, j = i.ravel(), j.ravel()
    g.add(v, np.c_[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j], mat, True)

def wall(g, u0, u1, z0, z1, holes, mat, reveal=0.25, d=0.0, rmat=None):
    """Wall plane with rectangular openings (u0,u1,z0,z1) and stone reveals."""
    U = sorted({u0, u1, *[h[0] for h in holes], *[h[1] for h in holes]}); Z = sorted({z0, z1, *[h[2] for h in holes], *[h[3] for h in holes]})
    for a, b in zip(U, U[1:]):
        for c, e in zip(Z, Z[1:]):
            m, q = (a + b) / 2, (c + e) / 2
            if not any(h[0] < m < h[1] and h[2] < q < h[3] for h in holes): panel(g, a, b, c, e, d, mat)
    r = rmat or mat
    for a, b, c, e in holes:
        i = d - reveal
        quad(g, [[a, d, c], [a, i, c], [a, i, e], [a, d, e]], r); quad(g, [[b, i, c], [b, d, c], [b, d, e], [b, i, e]], r)
        quad(g, [[a, d, e], [a, i, e], [b, i, e], [b, d, e]], r); quad(g, [[a, i, c], [a, d, c], [b, d, c], [b, i, c]], r)

def arch_wall(g, u0, u1, zs, z1, cu, r, mat, reveal=0.4, d=0.0, n=24, rise=None):
    """Spandrel wall above springing line zs with a (semi/segmental) arch of half-width r."""
    rise = rise or r; t = np.linspace(math.pi, 0, n + 1); A = np.c_[cu + r * np.cos(t), zs + rise * np.sin(t)]
    if u0 < cu - r: panel(g, u0, cu - r, zs, z1, d, mat)
    if u1 > cu + r: panel(g, cu + r, u1, zs, z1, d, mat)
    for (a, b), (c, e) in zip(A, A[1:]):
        quad(g, [[a, d, b], [c, d, e], [c, d, z1], [a, d, z1]], mat); quad(g, [[a, d, b], [a, d - reveal, b], [c, d - reveal, e], [c, d, e]], mat)
    return A

def voussoirs(g, cu, zs, r, w, n, mat, d0, d1, rise=None, gap=0.012, key=1.25):
    rise = rise or r
    for i in range(n):
        a, b = math.pi * (1 - i / n) - gap, math.pi * (1 - (i + 1) / n) + gap; k = key if i == n // 2 else 1; s = []
        for t in np.linspace(a, b, 4):
            for q in (0, w * k): s.append((cu + (r + q) * math.cos(t), zs + (rise + q) * math.sin(t)))
        v = [(u, dd, z) for dd in (d1 + (.05 if k > 1 else 0), d0) for u, z in s]; f = []
        for j in range(3): m = 2 * j; f += [(m, m + 2, m + 3, m + 1), (m, m + 8, m + 10, m + 2), (m + 1, m + 3, m + 11, m + 9)]
        g.add(v, f + [(0, 1, 9, 8), (6, 14, 15, 7)], mat)

class Path:
    """Open or closed ground polyline mapping (u,d,z) to world with mitred offsets.
    Points run left-to-right as seen from the street, so outward is to the right of travel."""
    def __init__(s, pts, closed=False):
        s.p = np.asarray(pts, float); s.closed = closed
        q = np.r_[s.p, s.p[:1]] if closed else s.p; e = np.diff(q, axis=0); s.l = np.linalg.norm(e, axis=1)
        s.t = e / s.l[:, None]; s.n = np.c_[s.t[:, 1], -s.t[:, 0]]; s.u = np.r_[0, np.cumsum(s.l)]; s.q = q; s.L = s.u[-1]
        a = np.r_[s.n[-1:] if closed else s.n[:1], s.n]; b = np.r_[s.n, s.n[:1] if closed else s.n[-1:]]
        m = a + b; k = (m * a).sum(1); s.m = m / np.clip(k, .35, None)[:, None]
    def __call__(s, V):
        u = np.clip(V[:, 0], 0, s.L); k = np.clip(np.searchsorted(s.u, u, 'right') - 1, 0, len(s.l) - 1); f = u - s.u[k]
        o = s.q[k] + s.t[k] * f[:, None]; n = s.n[k].copy()
        a = f < 1e-5; n[a] = s.m[k[a]]; b = s.l[k] - f < 1e-5; n[b] = s.m[k[b] + 1]
        over = V[:, 0] - u                                    # overhang past the ends stays straight
        return np.c_[o + n * V[:, 1:2] + s.t[k] * over[:, None], V[:, 2]]
    def stations(s, a=0, b=None): b = s.L if b is None else b; return np.r_[a, s.u[(s.u > a + 1e-4) & (s.u < b - 1e-4)], b]
    def frame(s, u):
        k = int(np.clip(np.searchsorted(s.u, u, 'right') - 1, 0, len(s.l) - 1)); return s.q[k] + s.t[k] * (u - s.u[k]), s.t[k], s.n[k]

def arc_pts(a, m, b, step=0.6):
    """Circle through three plan points, resampled a->b."""
    (ax, ay), (bx, by), (cx, cy) = a, m, b; D = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by)); A, B, C = ax * ax + ay * ay, bx * bx + by * by, cx * cx + cy * cy
    o = np.array([(A * (by - cy) + B * (cy - ay) + C * (ay - by)) / D, (A * (cx - bx) + B * (ax - cx) + C * (bx - ax)) / D]); r = math.dist(o, a)
    w = lambda x: (x + math.pi) % (2 * math.pi) - math.pi; t0 = math.atan2(ay - o[1], ax - o[0]); tm = w(math.atan2(by - o[1], bx - o[0]) - t0); t1 = w(math.atan2(cy - o[1], cx - o[0]) - t0)
    if tm * t1 < 0: t1 -= math.copysign(2 * math.pi, t1)
    t = t0 + np.linspace(0, t1, max(3, int(abs(t1) * r / step) + 1)); return np.c_[o[0] + r * np.cos(t), o[1] + r * np.sin(t)], o, r
