"""Film: the camera. One continuous first-person walk in four acts; every act is one Blender scene.
Keys: time (s), x, y, eye height, yaw, pitch, roll (degrees), lens (mm), stride (0 floats, 1 walks). Usage: shots.py <out dir>"""
import json, math, sys, numpy as np
from scipy.interpolate import PchipInterpolator
FPS = 24
P0, N0, R0 = np.array([22.5, 21.2]), np.array([.9744, .225]), np.array([.225, -.9744])          # station stair: top step, way out, right-hand side
def st(d, r=0): return tuple(P0 + N0 * d + R0 * r)
A3 = np.array([(-655, -133), (-700, -142), (-733, -149), (-784, -160), (-824, -169)], float)      # centre line of Oxford Street by Selfridges
def on3(s, off=0):
    d = np.hypot(*np.diff(A3, axis=0).T); c = np.r_[0, np.cumsum(d)]; i = min(max(np.searchsorted(c, s) - 1, 0), len(d) - 1); u = (A3[i + 1] - A3[i]) / d[i]; return tuple(A3[i] + u * (s - c[i]) + np.array([-u[1], u[0]]) * off)
PUD = (418.0, -593.9)                                                                             # the puddle, on the outer pavement of the Quadrant
ACTS = {
 'gilt': dict(zone='circus', secs=14.5, phase=36, crowd=340, keys=[
    (0, *st(-13.2), -1.50, 13, 4, 0, 17, 1), (2.6, *st(-7.4), -1.48, 13, 10, 0, 17, 1), (3.4, *st(-6.0), -.98, 13, 26, 1, 16, 1), (5.6, *st(-1.0), 1.22, 13, 20, 0, 15, 1), (6.6, *st(1.4), 1.62, 9, 24, -2, 14.5, 1),
    (7.7, *st(2.9, 1.0), 1.62, -40, 12, -7, 14.5, .8), (8.7, *st(2.4, 2.9), 1.62, -128, 13, -5, 14, .9), (9.5, *st(.6, 3.6), 1.62, -158, 15, 0, 14, 1), (11.2, *st(-5.0, 4.9), 1.62, -152, 9, 1, 15, 1), (12.4, *st(-8.6, 6.4), 1.6, -150, 21, 3, 14, 1), (13.7, *st(-11.8, 8.2), 1.6, -138, 40, 6, 13.5, .7), (14.5, *st(-13.2, 9.0), 1.6, -30, 30, 14, 14, .4)]),
 'crack': dict(zone='quadrant', secs=10.6, phase=20, crowd=190, keys=[
    (0, 431.5, -590.6, 1.62, 262, 30, 12, 14, .6), (.8, 430.2, -591.1, 1.62, 194, 15, 3, 14.5, 1), (2.6, 426.2, -592.4, 1.62, 186, 10, 0, 16, 1), (4.0, 423.4, -592.9, 1.62, 218, 8, -1, 18, .8), (5.2, 421.4, -593.3, 1.62, 208, 13, -1, 17, .9),
    (6.4, 419.8, -593.7, 1.62, 188, -10, 0, 17, 1), (7.4, PUD[0] + 1.16, PUD[1] - .02, 1.60, 183, -57, 0, 18, .5), (8.9, PUD[0] + 1.10, PUD[1], 1.55, 183, -60, 1, 19, 0), (9.7, PUD[0] + .80, PUD[1], 1.15, 182, -64, -6, 20, 0), (10.3, PUD[0] + .22, PUD[1], .34, 181, -76, -30, 20, 0), (10.6, PUD[0], PUD[1], .03, 181, -84, -60, 20, 0)]),
 'rot': dict(zone='selfridges', secs=14.0, phase=0, crowd=230, keys=[
    (0, *on3(13), .25, 191, 46, 178, 14, 0), (.7, *on3(13.4), .9, 191, 30, 120, 14, 0), (1.7, *on3(14.6), 1.62, 191, 12, 8, 14, .3), (3.2, *on3(17.6), 1.62, 192, 8, -2, 15, 1), (5.0, *on3(21.4), 1.62, 180, 14, -4, 15, 1), (6.6, *on3(24.6), 1.60, 196, 22, 2, 14.5, .9),
    (8.4, *on3(28.4), 1.58, 192, 44, 4, 14, .7), (10.0, *on3(31.0), 1.58, 191, 50, -3, 15, .3), (11.2, *on3(32.6), 1.6, 191, 18, 0, 16, .6), (12.8, *on3(35.0), 1.6, 191, 5, 1, 19, .8), (14.0, *on3(36.2), 1.6, 191, 4, 0, 24, .4)]),
 'gilt2': dict(zone='circus', secs=6.0, phase=47, crowd=340, keys=[
    (0, -21.6, -10.4, 1.62, 56, 11, 0, 15, 0), (1.5, -21.2, -9.9, 1.62, 56, 11, 0, 15, .5), (4.5, -18.9, -6.6, 1.62, 56, 12, 0, 15.5, .8), (6.0, -18.2, -5.6, 1.62, 56, 14, 0, 16, .3)]),
}
ACTS['calm'] = dict(zone='quadrant', secs=5.5, phase=6, crowd=190, keys=[(0, 440.2, -587.6, 1.62, 200, 13, 0, 16, 1), (2.6, 436.7, -588.9, 1.62, 194, 12, 0, 16, 1), (4.4, 434.2, -589.8, 1.62, 190, 9, 0, 16.5, 1), (5.5, 432.7, -590.3, 1.62, 189, 8, 0, 17, .9)])      # the street before anything is wrong with it
ACTS['wake'] = dict(zone='circus', secs=94 / FPS, movers='gilt2')                                   # hands again, clean this time, almost; then the head comes up
CUT = 228                                                                                          # the walk up from the trains: calm city before this picture, the gilded one after it
ACTS['dusk'] = dict(ACTS['gilt'], secs=CUT / FPS, movers='gilt', first=0); ACTS['hand'] = dict(zone='circus', secs=5.5, movers='gilt', first=CUT, shut=86); ACTS['walk'] = ACTS['gilt'] = dict(ACTS['gilt'], movers='gilt'); ACTS['gilt'] = dict(ACTS['walk'], secs=14.5 - CUT / FPS, first=CUT)
def path(name):
    if name in ('dusk', 'gilt'): p = path('walk'); return p[:CUT] if name == 'dusk' else p[CUT:]
    if name == 'hand':                                                                             # sway, look down, hands over the eyes, look up
        c = path('walk')[CUT].copy(); K = np.array([(0, 0, 0, 0, 0), (.55, 5, -6, 2, 0), (1.15, -10, 7, -3, -.02), (2.1, -66, -5, 3, -.10), (2.9, -71, 4, -2, -.13), (3.75, -68, -3, 1, -.12), (4.15, -50, 2, 0, -.08), (4.75, 6, -2, 0, .0), (5.1, 2, 0, 0, 0), (5.5, 0, 0, 0, 0)], float); n = round(ACTS['hand']['secs'] * FPS); t = np.arange(n) / FPS; q = PchipInterpolator(K[:, 0], K[:, 1:])(t); w = np.sin(np.clip(t / 5.5, 0, 1) * math.pi) ** .5; P = np.repeat(c[None], n, 0); P[:, 2] += q[:, 3]; P[:, 3] += np.radians(q[:, 2] + w * 1.5 * np.sin(t * 3.1)); P[:, 4] += np.radians(q[:, 0] + w * 1.2 * np.sin(t * 4.3)); P[:, 5] += np.radians(q[:, 1] + w * 2 * np.sin(t * 2.3)); P[:, 7] = 0; return P
    if name == 'wake':
        c = path('gilt2')[0].copy(); n = round(ACTS['wake']['secs'] * FPS); t = np.arange(n) / FPS; q = PchipInterpolator([0, 1.6, 2.7, 3.55, 3.92], [-58, -54, -42, 1.5, 0])(t); w = 1 - t / t[-1]; P = np.repeat(c[None], n, 0); P[:, 4] += np.radians(q + w * .9 * np.sin(t * 3.7)); P[:, 3] += np.radians(w * 1.6 * np.sin(t * 2.6)); P[:, 5] += np.radians(w * 2.4 * np.sin(t * 1.9 + .6)); P[:, 2] -= .05 * w; P[:, 7] = 0; return P
    A = ACTS[name]; K = np.array(A['keys'], float); K[:, 4] = np.degrees(np.unwrap(np.radians(K[:, 4]))); n = round(A['secs'] * FPS); t = np.arange(n) / FPS; c = PchipInterpolator(K[:, 0], K[:, 1:])(np.minimum(t, K[-1, 0]))
    k = np.ones(9) / 9; pad = np.pad(c, ((4, 4), (0, 0)), 'edge'); c = np.stack([np.convolve(pad[:, i], k, 'valid') for i in range(c.shape[1])], 1)      # soften the keys
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(c[:, :2], axis=0).T))]; g = c[:, 7]; ph = d / .78 * math.pi; rng = np.random.default_rng(len(name))
    def drift(a): return sum(a / (i + 1) * np.sin(2 * math.pi * (.31 * (i + 1) * t + rng.random())) for i in range(4))
    c[:, 2] += g * (.034 * np.abs(np.sin(ph)) - .02); side = g * .026 * np.sin(ph); y = np.radians(c[:, 3]); c[:, 0] -= np.sin(y) * side; c[:, 1] += np.cos(y) * side
    c[:, 3] += drift(.35) + g * .35 * np.sin(ph); c[:, 4] += drift(.28) + g * .4 * np.cos(2 * ph); c[:, 5] += drift(.3) + g * .7 * np.sin(ph)
    return np.c_[c[:, :3], np.radians(c[:, 3:6]), c[:, 6], d]                                      # x y z yaw pitch roll lens distance
def basis(yaw, pitch, roll):                                                                       # right, up, forward
    f = np.array([math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), math.sin(pitch)]); r = np.array([math.sin(yaw), -math.cos(yaw), 0]); u = np.cross(r, f); c, s = math.cos(roll), math.sin(roll); return r * c + u * s, u * c - r * s, f
if __name__ == '__main__':
    for n in ACTS: json.dump(np.round(path(n), 5).tolist(), open(f'{sys.argv[1]}/{n}-cam.json', 'w')); print(n, len(path(n)), 'frames')
FLASH = {'gilt': [(.80, 1.10, 'eye'), (2.62, 2.90, 'full'), (3.55, 3.95, 'full'), (4.25, 5.1, 'full')],
 'crack': [(0, .22, 'full'), (.85, .98, 'tear'), (1.45, 1.90, 'full'), (2.40, 2.50, 'tear'), (2.95, 3.60, 'full'), (4.10, 4.24, 'full'), (5.42, 5.62, 'tear'), (5.80, 6.42, 'full')], 'gilt2': [(3.52, 3.60, 'full'), (3.86, 4.05, 'full'), (4.75, 9, 'full')]}
