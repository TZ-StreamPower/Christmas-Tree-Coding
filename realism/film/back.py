"""back.py <roll|toll> <work> <blends> <movers> [from to step]: two more shots of the other city. roll: the coin gets away and runs for the puddle (the coin itself is drawn on later). toll: the old gentleman, what is left of him, lifts his hat and holds out his hand."""
import json, math, os, sys, runpy, numpy as np; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, H + '/../src']
import shots; from scipy.interpolate import PchipInterpolator
S0 = np.array([424.9, -592.55]); PUD = np.array(shots.PUD) + [-.12, .42]; smooth = lambda t, a, b: (lambda x: x * x * (3 - 2 * x))(min(1, max(0, (t - a) / (b - a))))
def trail(t):
    """where the coin is on the ground t seconds in, how upright, and how far it has rolled"""
    s = np.interp(t, np.linspace(0, 2.7, 40), 1 - (1 - np.linspace(0, 1, 40)) ** 1.35); d = PUD - S0; n = np.array([-d[1], d[0]]) / np.hypot(*d); p = S0 + d * s + n * .42 * math.sin(s * math.pi * 1.35) * (1 - s) ** .3; return p, s * np.hypot(*d)
def cam_roll():
    n = 84; P = np.zeros((n, 8))
    for i in range(n):
        t = i / 24; q, _ = trail(max(0, t - .34)); a, _ = trail(t + .10); d = (PUD - S0) / np.hypot(*(PUD - S0)); e = q - d * (.62 + .30 * smooth(t, 1.9, 2.9)) + np.array([-d[1], d[0]]) * (.66 - .30 * smooth(t, 1.9, 2.9)); z = np.interp(t, [0, .5, 1.8, 2.9, 3.5], [.80, .36, .27, .62, .95]); v = np.array([*(a - e), .10 - z]); P[i] = [*e, z, math.atan2(v[1], v[0]), math.atan2(v[2], np.hypot(*v[:2])) + math.radians(np.interp(t, [0, .5, 1.9, 2.8], [2, 9, 9, 3])), math.radians(5 * math.sin(t * 2.6)), 21, 0]
    P[:, 3] = np.unwrap(P[:, 3]); k = np.ones(7) / 7; Q = np.pad(P, ((3, 3), (0, 0)), 'edge'); return np.stack([np.convolve(Q[:, j], k, 'valid') for j in range(8)], 1)
def cam_toll(): c = shots.path('rot')[300].copy(); P = np.repeat(c[None], 66, 0); t = np.arange(66) / 24; P[:, 2] = 1.62 + .012 * np.sin(t * 3); P[:, 3] = math.radians(191) + .008 * np.sin(t * 2.1); P[:, 4] = math.radians(6) - .10 * np.array([smooth(x, 1.1, 2.0) for x in t]); P[:, 5] = .03 * np.sin(t * 1.7); P[:, 6] = 19 + 2.5 * t / 2.75; return P
PATHS = dict(roll=('crack', cam_roll), toll=('rot', cam_toll))
if __name__ == '__main__':
    import bpy, extras, hand; from mathutils import Matrix
    name, work, blends, mdir = sys.argv[1:5]; act, f_ = PATHS[name]; PATH = f_(); shots.path = lambda n: PATH; shots.FLASH = {}
    if name == 'toll':
        L = json.load(open(f'{mdir}/rot-movers.json')); KIND = L[0]['people'][0][1]; O = np.array(json.load(open(f'{mdir}/movers.json'))['people'][KIND]['j']); rz = lambda a: np.array(Matrix.Rotation(a, 3, 'Z')); ry = lambda d: np.array(Matrix.Rotation(math.radians(d), 3, 'Y')); rx = lambda d: np.array(Matrix.Rotation(math.radians(d), 3, 'X')); extras.CAST['rot'][9100] = 'gentleman'; put0 = extras.Crowd.put
        c = PATH[0]; at = np.array([c[0] + 1.62 * math.cos(c[3]) , c[1] + 1.62 * math.sin(c[3])]); face = c[3] + math.pi; HH = []
        def hands():
            H_ = hand.Pair(); HH.append(H_); me = H_.o[0].data; H_.o[1].hide_render = True; [x.__setattr__('hide_render', True) for x in H_.o[1].children]
            Q = np.zeros(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', Q); Q = Q.reshape(-1, 3); tip = Q[np.argmax(Q[:, 1] - 30 * np.maximum(0, np.abs(Q[:, 0] + .03) - .012))]; k = np.clip((.022 - np.linalg.norm(Q - tip, axis=1)) / .005, 0, 1)[:, None]; A = me.color_attributes['skin']; C = np.zeros(len(Q) * 4, 'f4'); A.data.foreach_get('color', C); C = C.reshape(-1, 4); C[:, :3] = C[:, :3] * (1 - k) + np.array([1.35, .92, .22], 'f4') * k; A.data.foreach_set('color', C.ravel()); H_.pose(0, 'cup')
        HAT = {}
        def hat(q, g):                                                                             # the pieces of him that lie wholly above the brow
            if g not in HAT:
                import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components as cc
                P, L, n = q[f'P{g}'], q[f'L{g}'], q[f'n{g}'].astype(int); s_ = np.r_[0, np.cumsum(n)[:-1]]; b = np.roll(L, -1); b[s_ + n - 1] = L[s_]; k, l = cc(sp.coo_matrix((np.ones(len(L)), (L, b)), (len(P),) * 2), False); lo = np.full(k, 9.); np.minimum.at(lo, l, P[:, 2]); HAT[g] = lo[l] > 2.12
            return HAT[g]
        def put(s, frame, eye=None, stare=None, under=False, f=0):
            t = f / 24; up = smooth(t, .10, .55) * (1 - smooth(t, 1.05, 1.5)); lift = smooth(t, .42, .75) * (1 - smooth(t, .95, 1.25)); out = smooth(t, 1.25, 1.95); bow = 9 * lift + 7 * out
            R = np.stack([ry(bow if b in (1, 2, 3, 4, 5, 6) else 0) for b in range(16)]); R[2] = ry(bow * 1.6); R[3] = ry(bow) @ ry(-116 * up - 46 * out); R[4] = ry(bow) @ rx(32 * up) @ ry(-178 * up - 84 * out); R[5] = ry(-14); R[6] = ry(-78); R = np.einsum('ij,bjk->bik', rz(face), R); p0 = np.array([*at, O[0][2]]); m = (9100, KIND, np.concatenate([R, np.stack([p0 - R[b] @ O[0] for b in range(16)])[:, :, None]], 2).ravel()); T = lambda p: np.array(p[2], float).reshape(16, 3, 4); h = lambda p: T(p)[0, :, :3] @ s.old[p[1]][0] + T(p)[0, :, 3]
            fr = dict(frame, people=[p for p in frame['people'] if np.hypot(*(h(p)[:2] - at)) > 1.3 and np.hypot(*(h(p)[:2] - c[:2])) > 2.2] + [m]); put0(s, fr, eye, stare, under, f)
            for (n, nm, g, rot), o in s.live.items():
                if n == 9100 and not o.hide_render and lift > 0:                                   # the hat comes off
                    q = s.load(nm, rot); i = hat(q, g); X = np.zeros(len(i) * 3, 'f4'); o.data.vertices.foreach_get('co', X); X = X.reshape(-1, 3); c0 = X[i].mean(0); X[i] = (X[i] - c0) @ (rz(face) @ ry(20 * lift) @ rz(-face)).T.astype('f4') + c0 + (np.array([math.cos(face) * .05, math.sin(face) * .05, .17]) * lift); o.data.vertices.foreach_set('co', X.ravel()); o.data.update()
            y = smooth(t, 1.45, 2.35); o = HH[0].o[0]; o.matrix_parent_inverse = Matrix(); o.matrix_basis = Matrix.Translation((.13 - .05 * y, -.62 + .47 * y, -.40 - .12 * y)) @ Matrix.Rotation(math.radians(9), 4, 'Z') @ Matrix.Rotation(math.radians(-38), 4, 'X') @ Matrix.Rotation(math.radians(0), 4, 'Y') @ Matrix.Rotation(math.pi, 4, 'Y'); [x.__setattr__('hide_render', y <= .01) for x in (o, *o.children)]
        extras.Crowd.put = put; b0 = extras.build
        def build(*k): r = b0(*k); hands(); return r
        extras.build = build
    a = (sys.argv[5:8] + ['0', '100000', '2'][len(sys.argv[5:8]):]); W, H__ = os.environ.get('W', '1920'), os.environ.get('H', '1080')
    sys.argv = ['render.py', act, work, blends, mdir, '--w', W, '--h', H__, '--spp', os.environ.get('SPP', '3'), '--step', a[2], '--from', a[0], '--to', a[1], '--tag', '_' + name + os.environ.get('TAG', '')]; runpy.run_path(H + '/render.py', run_name='__main__')
