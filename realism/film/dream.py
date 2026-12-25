"""dream.py <take> <rotten take> <frames out> : shot 19, what is behind the lids. The take of vision.py at twenty-four a second, printed like everything else; near the end her face is no longer a face. And shot 20, the way out: the city burns through her from the brightest places first."""
import os, sys, numpy as np, cv2; import comp; from comp import W, H, GX, GY, smooth, under_lids, through; import ink
A, B, out = sys.argv[1:4]; os.makedirs(f'{out}/s19', exist_ok=True); rd = lambda d, i: cv2.imread(f'{d}/{min(59, i):04d}.png')[..., ::-1].astype('f4') / 255; F = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); g = lambda x: (cv2.resize(x, (W // 2, H // 2), interpolation=cv2.INTER_AREA).mean(-1) * 255).astype('u1')
def pic(d, f):
    if f % 2 == 0 or f >= 118: return rd(d, f // 2)
    a, b = rd(d, f // 2), rd(d, f // 2 + 1); r = lambda im, fl: cv2.remap(im, (GX - fl[..., 0]).astype('f4'), (GY - fl[..., 1]).astype('f4'), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); return .5 * r(a, cv2.resize(F.calc(g(a), g(b), None), (W, H))) + .5 * r(b, cv2.resize(F.calc(g(b), g(a), None), (W, H)))
y_, x_ = np.mgrid[0:H // 4, 0:W // 4].astype('f4'); N_ = ink.field(np.stack([x_ * .013, y_ * .013, np.zeros_like(x_)], -1), np.ones(x_.shape, bool), 1., 4, 5., np.zeros(x_.shape, 'f4')); N_ = (N_ - N_.min()) / (N_.max() - N_.min())
def she(f):
    im = pic(A, f)
    if f > 88:
        k = smooth(f, 88, 106); m = np.clip((k * 1.3 - N_) / .22, 0, 1); m = cv2.resize(m, (W, H), interpolation=cv2.INTER_CUBIC)[..., None]; b = pic(B, f); rim = (4 * m * (1 - m)) ** 3 * .35; im = im * (1 - m) + b * m + rim * np.array([1, .62, .2], 'f4') * im.max(-1, keepdims=True)
    y = im.max(-1); gl = cv2.resize(cv2.GaussianBlur(cv2.resize(np.clip(im - .52, 0, 1), (W // 8, H // 8), interpolation=cv2.INTER_AREA), (0, 0), 12), (W, H)); im = im ** .92 * 1.12 + gl * np.array([1.0, .62, .30], 'f4') * 1.3; d = .5 - .25 * (np.cos((GX * .79 + GY * .61) * .74) + np.cos((GY * .79 - GX * .61) * .74)); k = np.clip(1 - np.abs(y - .42) * 3.2, 0, 1) * .30; im = im * (1 - k * np.clip((d - .5) * 4, 0, 1))[..., None]; s = 4; return np.stack([np.roll(im[..., 0], s, 1), im[..., 1], np.roll(im[..., 2], -s, 1)], -1).astype('f4')
def finish(im, o): cv2.imwrite(o, (np.clip(im, 0, 1)[..., ::-1] * 255 + .5).astype('u1'), [cv2.IMWRITE_PNG_COMPRESSION, 1])
last = cv2.imread(f'{out}/s18/0052.png'); last = np.full((H, W, 3), .25, 'f4') if last is None else last[..., ::-1].astype('f4') / 255      # what the street leaves on the eye
for f in range(120):
    o = f'{out}/s19/{f:04d}.png'
    if os.path.exists(o) or not os.path.exists(f'{A}/{min(59, (f + 1) // 2):04d}.png') or f > 86 and not os.path.exists(f'{B}/{min(59, (f + 1) // 2):04d}.png'): continue
    v = she(f) * smooth(f, 2, 26); u = under_lids(last, v) * (.35 + .65 * smooth(f, 0, 14)); u = u * (1 - .0 * f); finish(u * smooth(f, -4, 6), o)
if os.path.isdir(f'{out}/hand') and os.path.exists(f'{out}/s19/0119.png'):
    raw = f'{out}/hand_raw'; os.path.isdir(raw) or os.rename(f'{out}/hand', raw); os.makedirs(f'{out}/hand', exist_ok=True); v = under_lids(last, she(119)).astype('f4')
    L = {f: cv2.imread(f'{raw}/{f:04d}.png')[..., ::-1].astype('f4') / 255 for f in range(86, 132) if os.path.exists(f'{raw}/{f:04d}.png')}
    for f in range(88, 132):
        w = float(np.interp(f, [86, 90, 112, 118], [0, 1, 1, 0])); q = np.arange(-3, 4); k = np.exp(-(q / (.3 + w)) ** 2); k /= k.sum(); im = sum(a * L[min(131, max(86, f + i))] ** 2.2 for i, a in zip(q, k)) ** (1 / 2.2); finish(through(im.astype('f4'), v, 1 - smooth(f, 87, 101), f / 24), f'{out}/hand/{f:04d}.png')
print('DONE dream', len(os.listdir(f'{out}/s19')))
