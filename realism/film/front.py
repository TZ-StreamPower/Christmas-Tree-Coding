"""front.py: the ordinary evening, as settled in the second storyboard: shots 1-18 and 30-33. Three unbroken walks (q: the Quadrant, c: station and circus, e: the awakening), cut into shots.
Everybody with a part is on marks (gait.mjs); the rest is the crowd of the browser version, minus whoever would walk through an actor or the eye.
Usage: front.py plan <web data> <dir>     movers and marks, once
       front.py shot <name> <dir> <blends> <movers> [from to]     one shot, twelve pictures a second"""
import json, math, os, subprocess, sys, numpy as np; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, H + '/../src']
import shots; from scipy.interpolate import PchipInterpolator
FPS = 24; st = shots.st; path0 = shots.path
# ---------------------------------------------------------------- the pavement of the Quadrant, measured from its shop windows
WALL = np.array([(455.47, -587.54, 111.4), (450.41, -588.91, 109.4), (445.86, -590.44, 107.8), (442.80, -591.39, 106.6), (438.17, -592.68, 104.5), (433.49, -593.79, 102.3), (430.35, -594.43, 100.8), (426.61, -595.24, 99.4), (422.98, -595.81, 98.6)])
_A = np.c_[2 * WALL[:, :2], np.ones(len(WALL))]; _c = np.linalg.lstsq(_A, (WALL[:, :2] ** 2).sum(1), rcond=None)[0]; CEN = _c[:2]; RAD = math.sqrt(_c[2] + CEN @ CEN); OFF = 4.1; A0 = math.atan2(-587.54 - CEN[1], 455.47 - CEN[0])
SGN = 1 if math.atan2(-595.81 - CEN[1], 422.98 - CEN[0]) > A0 else -1; IN = -1 if np.hypot(*(WALL[0, :2] + 3 * np.array([math.cos(math.radians(111.4)), math.sin(math.radians(111.4))]) - CEN)) < RAD else 1
def way(s, side=0.):
    """s metres along the walk, side metres nearer the road: x, y, heading in degrees"""
    r = RAD + IN * (OFF + side); a = A0 + SGN * s / (RAD + IN * OFF); return CEN[0] + r * math.cos(a), CEN[1] + r * math.sin(a), math.degrees(a) + SGN * 90
WIN = 17.6                                                                                          # where the street is looked at in a window
def q_(t, s, side, z, yaw, pitch, roll, lens, gait): x, y, h = way(s, side); return (t, x, y, z, h + yaw, pitch, roll, lens, gait)
COIN = np.array([*way(8.30, .02)[:2], .006]); FALL = 5.2
CLOCK = dict(
 q=dict(zone='quadrant', phase=6, crowd=190, secs=35.0, keys=[
    q_(0, 0, 0, 1.62, 14, 9, 0, 17, 1), q_(1.7, 1.7, 0, 1.62, 26, 8, 0, 17, 1), q_(3.0, 3.0, 0, 1.62, -4, 15, 0, 17, 1), q_(4.6, 4.6, 0, 1.62, 2, 3, 0, 18, 1), q_(5.5, 5.5, 0, 1.62, 1, -16, 0, 19, 1), q_(6.6, 6.35, 0, 1.60, 1, -34, 0, 20, .7), q_(8.3, 6.95, 0, 1.50, 1, -48, 0, 23, .2),
    q_(9.4, 7.35, .0, 1.02, 1, -50, 1, 30, 0), q_(10.6, 7.80, .0, .64, 1, -52, 1, 38, 0), q_(12.0, 7.86, .0, .60, 1, -53, 1, 39, 0), q_(12.6, 7.86, .0, .62, 1, -53, 0, 36, 0), q_(13.5, 7.86, 0, 1.45, 1, -50, 0, 22, 0), q_(14.7, 7.88, 0, 1.60, 1, -42, 0, 21, 0), q_(15.6, 7.9, 0, 1.62, 2, 1, 0, 24, 0), q_(16.6, 8.0, 0, 1.62, 2, 4, 0, 31, .1), q_(18.2, 8.1, 0, 1.62, 2, 4, 0, 33, .1),
    q_(19.0, 8.3, 0, 1.62, 4, 6, 0, 20, .7), q_(20.4, 9.8, 0, 1.62, 1, 5, 0, 18, 1), q_(21.5, 11.1, 0, 1.62, 20, 3, 1, 18, 1), q_(22.1, 11.8, 0, 1.62, 44, 1, 1, 18, 1), q_(22.9, 12.7, 0, 1.62, 4, 5, 0, 18, 1), q_(24.4, 14.4, 0, 1.62, 3, 5, 0, 19, 1), q_(25.6, 15.8, 0, 1.62, 1, 5, 0, 21, .9), q_(26.8, 16.8, -.2, 1.62, 16, 5, 0, 19, .7),
    q_(27.7, 17.0, -.8, 1.62, 84, 3, 0, 19, .4), q_(29.0, 16.75, -1.2, 1.62, 90, 3, 0, 21, .2), q_(32.2, 16.35, -1.5, 1.62, 90, 3, 0, 25, 0), q_(32.55, 16.35, -1.58, 1.62, 84, 3, 0, 24, 0), q_(33.05, 16.35, -1.4, 1.62, -82, 6, -3, 16, 0), q_(34.0, 16.35, -1.35, 1.62, -78, 7, 0, 16, 0), q_(35.0, 16.35, -1.35, 1.62, -76, 6, 0, 16, 0)]),
 c=dict(zone='circus', phase=36, crowd=340, secs=30.5, keys=[
    (0, *st(-20), -1.50, 13, 2, 0, 17, .3), (1.6, *st(-19.6), -1.50, 13, 3, 0, 17, .6), (3.0, *st(-18.3), -1.50, 10, 3, 0, 17, 1), (3.75, *st(-17.7), -1.50, 100, 2, 2, 17, .8), (4.25, *st(-17.5), -1.50, 186, 2, 0, 18, .3), (5.6, *st(-17.2), -1.50, 190, 2, 0, 18, .2), (6.05, *st(-16.6), -1.50, 100, 0, -2, 17, .8), (6.5, *st(-15.6), -1.50, 13, 4, 0, 16.5, 1), (8.0, *st(-11.6), -1.50, 13, 7, 0, 16, 1),
    (9.6, *st(-7.4), -1.48, 13, 15, 0, 16, 1), (10.4, *st(-6.0), -.98, 13, 25, 1, 16, 1), (12.4, *st(-1.0), 1.22, 13, 16, 0, 15.5, 1), (13.3, *st(1.3), 1.62, 9, 8, -1, 15.5, 1), (14.6, *st(2.5, 1.2), 1.62, -50, 7, -2, 15.5, .7), (16.2, *st(2.0, 3.0), 1.62, -132, 6, 0, 16, .7), (17.2, *st(1.5, 3.4), 1.62, -152, 3, 0, 17, .3), (18.6, *st(1.9, 3.3), 1.62, -152, 2, 0, 17, .5), (20.4, *st(2.3, 3.2), 1.62, -154, 2, 0, 17, .3), (20.9, *st(2.1, 3.3), 1.62, -156, 0, 1, 19, 0), (23.4, *st(1.7, 3.4), 1.62, -157, 2, 0, 18, 0),
    (24.4, *st(1.75, 3.4), 1.62, -160, 7, 4, 17, 0), (25.4, *st(1.75, 3.4), 1.62, -152, 9, -6, 16, 0), (26.4, *st(1.75, 3.4), 1.61, -163, 8, 5, 15.5, 0), (27.4, *st(1.75, 3.4), 1.60, -160, -4, -5, 15, 0), (28.6, *st(1.75, 3.4), 1.52, -159, -52, 3, 14, 0), (30.5, *st(1.75, 3.4), 1.49, -158, -60, -2, 14, 0)]),
 e=dict(zone='circus', phase=47, crowd=340, secs=15.5, keys=[
    (0, -21.6, -10.4, 1.55, 56, -47, 2, 15, 0), (1.6, -21.6, -10.4, 1.56, 57, -45, -1, 15, 0), (2.9, -21.6, -10.4, 1.58, 56, -37, 1, 15, 0), (4.1, -21.6, -10.4, 1.62, 56, 9, 0, 15, 0), (5.4, -21.5, -10.25, 1.62, 56, 11, 0, 15, .1), (7.4, -21.45, -10.15, 1.62, 56, 11, 0, 15.5, 0), (8.6, -21.45, -10.15, 1.61, 54, -8, 0, 17, 0), (9.7, -21.45, -10.15, 1.61, 53, -27, 0, 18, 0), (10.8, -21.45, -10.15, 1.61, 53, -29, 0, 19, 0), (12.2, -21.45, -10.15, 1.61, 53, -5, 0, 22, 0), (15.5, -21.45, -10.15, 1.61, 53, -2.5, 0, 30, 0)]))
SHOT = {'s02': ('q', 0, 5), 's03': ('q', 5, 8.5), 's04': ('q', 8.5, 12), 's05': ('q', 12, 16), 's06': ('q', 16, 19), 's07': ('q', 19, 23), 's08': ('q', 23, 27), 's09': ('q', 27, 32.5), 's09m': ('q', 27.5, 32.5), 's10': ('q', 32.5, 35),
 's11': ('c', 0, 3), 's12': ('c', 3, 8), 's13': ('c', 8, 12), 's14': ('c', 12, 16.5), 's15': ('c', 16.5, 20.5), 's16': ('c', 20.5, 23.5), 's17': ('c', 23.5, 27), 's18': ('c', 27, 30.5), 's30': ('e', 0, 4.5), 's31': ('e', 4.5, 8), 's32': ('e', 8, 12), 's33': ('e', 12, 15.5)}
def walk(k):                                                                                        # the whole of one walk, twenty-four a second
    shots.ACTS[k] = dict(CLOCK[k]); return path0(k)
P0_ = np.array(way(WIN)[:2]); W0 = np.array([439.72, -592.27]); WN = math.radians(105.2); NV = np.array([math.cos(WN), math.sin(WN)])      # the pane that is looked into
def mirrored(P):
    P = P.copy(); d = (P[:, :2] - W0) @ NV; P[:, :2] -= 2 * d[:, None] * NV; P[:, 3] = 2 * WN + math.pi - P[:, 3]; P[:, 5] *= -1; return P
def cut(name):
    k, a, b = SHOT[name]; P = walk(k)[round(a * FPS):round(b * FPS) + 1]; return mirrored(P) if name == 's09m' else P      # one more than shown, so the last picture has a neighbour
# ---------------------------------------------------------------- the parts
def smooth(t, a, b): x = min(1., max(0., (t - a) / (b - a))); return x * x * (3 - 2 * x)
def track(keys, secs):
    """marks (t, x, y) or with a facing for those who stand: position, heading, distance, how much of a walk"""
    n = round(secs * 12) + 2; t = np.arange(n) / 12; K = np.array([k[:3] for k in keys], float); f = PchipInterpolator(K[:, 0], K[:, 1:]); c = np.clip(t, K[0, 0], K[-1, 0]); p = f(c); v = np.where(((t >= K[0, 0]) & (t <= K[-1, 0]))[:, None], f(c, 1), 0); sp = np.hypot(*v.T); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; h = np.arctan2(v[:, 1], v[:, 0]); o = []; last = None
    for i in range(n): last = h[i] if sp[i] > .08 else last if last is not None else next((h[j] for j in range(i, n) if sp[j] > .08), 0.); o.append([*p[i], float(last), float(d[i]), float(min(1, sp[i] / .75))])
    return o
def along(L): return [(t, *way(s, side)[:2]) for t, s, side in L]
def ahead(c, d, side=0): return c[0] + d * math.cos(c[3]) + side * math.sin(c[3]), c[1] + d * math.sin(c[3]) - side * math.cos(c[3])
def parts():
    red = lambda t0, side, v=1.15: along([(t0 - 9, 0, side), (t0 + 6, 0, side)]) if 0 else [(t, *way(sq(t0) + v * (t0 - t), side)[:2]) for t in np.linspace(t0 - 12, t0 + 3, 16)]
    Q = walk('q'); S_ = np.array([k_ for k_ in range(1)]); 
    ts = [k[0] for k in CLOCK['q']['keys']]; ss = [0, 1.7, 3.0, 4.6, 5.5, 6.35, 6.95, 7.35, 7.80, 7.86, 7.86, 7.86, 7.88, 7.9, 8.0, 8.1, 8.3, 9.8, 11.1, 11.8, 12.7, 14.4, 15.8, 16.8, 17.25, 17.5, 18.0, 18.0, 18.0, 18.0, 18.0]; global sq; sq = PchipInterpolator(ts, ss)
    e = walk('e')[round(9.2 * 24)]; g = ahead(e, 1.95, .10); far = [(6.4, *ahead(e, 5.6, 4.6)), (7.6, *ahead(e, 3.6, 2.6)), (8.7, *ahead(e, 2.15, .55)), (9.2, *g)]
    return dict(q=[('gentleman', along([(0, 2.75, .10), (5, 7.35, .10), (11.0, 13.3, .35), (11.6, 13.6, .38)])), ('gentleman', along([(17.5, 17.2, .5), (27, 27, .8)])), ('redhead', red(21.6, .78)), ('redhead', red(24.8, .72)), ('redhead', red(27.2, .95)), ('redhead', red(29.6, .60)), ('redhead', red(32.0, 1.05))], e=[('raver', far)], c=[])
def plan(data, out):
    head = json.load(open(f'{data}/movers.json')); plain = [i for i, p in enumerate(head['people']) if not p.get('bag')]; D = parts()
    for k, C in CLOCK.items():
        P = walk(k); json.dump(np.round(P, 4).tolist(), open(f'{out}/{k}-cam.json', 'w')); subprocess.run(['node', f'{H}/movers.mjs', data, C['zone'], str(C['phase']), str(min(C['secs'] + .5, 14.5 if k == 'c' else 99)), str(C['crowd']), f'{out}/{k}-cam.json', f'{out}/{k}-crowd.json'], check=True)
        L = [dict(k=plain[(n * 5 + 2) % len(plain)], name=a, tr=track(m, C['secs'])) for n, (a, m) in enumerate(D[k])]; json.dump(L, open(f'{out}/{k}-in.json', 'w')); subprocess.run(['node', f'{H}/gait.mjs', data, C['zone'], f'{out}/{k}-in.json', f'{out}/{k}-out.json'], check=True)
if __name__ == '__main__' and sys.argv[1] == 'plan': plan(*sys.argv[2:4]); sys.exit()
SHOT['s01'] = ('q', 0, 3)
if __name__ == '__main__': exec(compile(open(H + '/frontset.py').read(), 'frontset.py', 'exec'))
