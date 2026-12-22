"""Restrained photographic finish: highlight bloom, vignette, fine grain. Usage: post.py in.png out.jpg [amount]"""
import sys, cv2, numpy as np
def finish(a, b, k=1.0):
    im = (cv2.imread(a, cv2.IMREAD_UNCHANGED)[:, :, :3].astype('f4')); im /= 65535. if im.max() > 255 else 255.; h, w = im.shape[:2]; lin = im ** 2.2
    hi = np.clip(lin - .72, 0, None); bl = sum(cv2.GaussianBlur(hi, (0, 0), w * s) * g for s, g in ((.003, .5), (.012, .32), (.04, .2))); lin = lin + bl * .55 * k
    y, x = np.mgrid[0:h, 0:w]; r = np.hypot((x - w / 2) / (w / 2), (y - h / 2) / (h / 2) * h / w * 1.2); lin *= (1 - .16 * k * np.clip(r - .35, 0, 1) ** 1.6)[..., None]
    im = np.clip(lin, 0, 1) ** (1 / 2.2); blur = cv2.GaussianBlur(im, (0, 0), 1.1); im = im + (im - blur) * .28; g = np.random.default_rng(1).normal(0, 1, (h, w)).astype('f4'); g = cv2.GaussianBlur(g, (0, 0), .7); lum = im.mean(2)
    im += (g * .011 * k * (1 - np.abs(lum - .45)))[..., None]; cv2.imwrite(b, (np.clip(im, 0, 1) * 255 + .5).astype('u1'), [cv2.IMWRITE_JPEG_QUALITY, 93])
if __name__ == '__main__': finish(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 1.0)
