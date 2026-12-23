"""Shared viewer assets: texture layers, skies, noise and a colour table sampled from Blender's AgX view. Usage (python with bpy): 0_assets.py <out dir>"""
import base64, json, math, os, sys, numpy as np, cv2, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from materials import LAYERS, T
out = sys.argv[1]; os.makedirs(out, exist_ok=True); w = lambda n, a, q: cv2.imwrite(f'{out}/{n}.webp', a, [cv2.IMWRITE_WEBP_QUALITY, q])
for i, t in enumerate(LAYERS):
    rd = lambda m: cv2.resize(cv2.imread(f'{T}/{t}/{m}.jpg'), (1024, 1024), interpolation=cv2.INTER_AREA)
    n, r = rd('nor'), rd('rough'); w(f'a{i}', rd('diff'), 84); w(f'n{i}', np.dstack([r[:, :, 0], n[:, :, 1], n[:, :, 2]]), 84)      # RGB = normal x, normal y, roughness
for n, f, k in (('day', 'kloofendal_48d_partly_cloudy_puresky', 1), ('dusk', 'kloppenheim_06_puresky', 1)):
    h = cv2.imread(f'{T}/sky/{f}.hdr', cv2.IMREAD_UNCHANGED).astype('f4'); h = cv2.resize(h, (4096, 2048), interpolation=cv2.INTER_AREA)[:1088]; m = 2.; e = np.sqrt(np.clip(h / m, 0, 1)); w(f'sky_{n}', (e * 255 + .5).astype('u1'), 97)
rng = np.random.default_rng(2); N = 512
def fbm(per, octs, rough):
    tot = np.zeros((N, N)); amp = 1.; y, x = np.mgrid[0:N, 0:N] / N
    for o in range(octs):
        p = per * 2 ** o; a = rng.random((p, p)) * 2 * np.pi; g = np.stack([np.cos(a), np.sin(a)], -1); X, Y = x * p, y * p; i, j = X.astype(int), Y.astype(int); fx, fy = X - i, Y - j; d = lambda di, dj: (g[(j + dj) % p, (i + di) % p] * np.stack([fx - di, fy - dj], -1)).sum(-1); s = lambda t: t ** 3 * (t * (6 * t - 15) + 10)
        tot += amp * ((d(0, 0) * (1 - s(fx)) + d(1, 0) * s(fx)) * (1 - s(fy)) + (d(0, 1) * (1 - s(fx)) + d(1, 1) * s(fx)) * s(fy)); amp *= rough
    return np.clip((tot / tot.std()) * .125 + .5, 0, 1)
cv2.imwrite(f'{out}/noise.png', (np.dstack([fbm(16, 5, .55), fbm(16, 2, .5), fbm(16, 5, .7)]) * 255).astype('u1'))
# colour table: log2 input over [-11, 7] stops, 33 cubed, through the same view transform as the renders
n = 33; g = 2 ** np.linspace(-11, 7, n); r, gg, b = np.meshgrid(g, g, g, indexing='ij'); px = np.stack([r, gg, b, np.ones_like(r)], -1).transpose(2, 1, 0, 3).reshape(n * n, n, 4); s = bpy.context.scene; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_depth = '16'; s.render.image_settings.color_mode = 'RGB'; s.view_settings.view_transform = 'AgX'
for k, look, ex in (('day', 'AgX - High Contrast', .5), ('dusk', 'AgX - Medium High Contrast', 2.9)):
    im = bpy.data.images.new(k, n, n * n, float_buffer=True, alpha=False); im.colorspace_settings.name = 'Linear Rec.709'; im.pixels.foreach_set(px.astype('f4').ravel()); im.update(); s.view_settings.look = look; s.view_settings.exposure = ex; im.save_render(f'/tmp/lut_{k}.png', scene=s)
    a = cv2.imread(f'/tmp/lut_{k}.png', cv2.IMREAD_UNCHANGED)[::-1, :, ::-1]; print(k, a.shape, a.dtype, 'grey .18 ->', np.interp(math.log2(.18), np.linspace(-11, 7, n), [a[i * n + i, i, 1] / 65535 for i in range(n)]).round(3)); json.dump([base64.b64encode((a / 65535 * 255 + .5).astype('u1').tobytes()).decode()], open(f'{out}/lut_{k}.json', 'w'))
