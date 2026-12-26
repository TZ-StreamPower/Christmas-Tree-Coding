"""The ordinary city holds still. Every picture is path-traced on its own, so its noise is its own too: glass, wet road and thin edges boiled at picture rate.
Here the neighbours in time are seen from this picture's eye (by depth; walkers and cars by optical flow), held to what this picture allows, and averaged."""
import numpy as np, cv2                                                                            # someone close moves too far from one picture to the next to be laid over themselves: they stay as they are
GO = lambda o: ((o >= 900) & (o < 4000) & (o != 3500)) | ((o >= 11000) & (o < 12000))        # walkers and cars, hands; and the few with a face, who have numbers of their own
def steady(q, im, others, rays, project, gx, gy):
    """q, im: this picture's buffers and its finished look. others: [(buffers, look, weight)]."""
    H, W = im.shape[:2]; z = np.minimum(q['z'], 5000).astype('f4'); P = q['cam'][:3] + rays(q['cam'], gx, gy) * z[..., None]; go = GO(q['obj']); go_ = cv2.dilate(go.astype('u1'), np.ones((5, 5), 'u1')) > 0
    m = cv2.blur(im, (5, 5)); sd = np.sqrt(np.maximum(cv2.blur(im * im, (5, 5)) - m * m, 0)); lo, hi = m - sd * 1.6 - .035, m + sd * 1.6 + .035; acc, n = im.copy(), np.ones((H, W), 'f4'); half = lambda x: (cv2.resize(x, (W // 2, H // 2), interpolation=cv2.INTER_AREA) @ np.array([.3, .55, .15], 'f4') * 255).clip(0, 255).astype('u1'); g0 = half(im) if go.any() else None
    for b, bi, w in others:
        x, y, d = project(b['cam'], P); x, y = x.astype('f4'), y.astype('f4')
        if go.any():
            fl = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST).calc(g0, half(bi), None); fl = cv2.resize(fl, (W, H), interpolation=cv2.INTER_LINEAR) * 2; x, y = np.where(go, gx + fl[..., 0], x), np.where(go, gy + fl[..., 1], y)
        s = cv2.remap(bi, x, y, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); zb = cv2.remap(np.minimum(b['z'], 5000).astype('f4'), x, y, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE); ob = cv2.remap(b['obj'], x, y, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
        ok = (x > 1) & (y > 1) & (x < W - 2) & (y < H - 2) & (d > 0) & np.where(go, ob == q['obj'], (np.abs(zb - d) < .04 * d + .05) & ~GO(ob)); ok |= (q['z'] > 2500) & (zb > 2500); k = cv2.blur(ok.astype('f4'), (3, 3)) * ok * w; k = np.where(go, k * np.clip((z - 5) / 5, 0, 1) * np.exp(-(np.abs(cv2.blur(s, (5, 5)) - m).max(-1) / .035) ** 2), k); acc += np.clip(s, lo, hi) * k[..., None]; n += k
    return (acc / n[..., None]).astype('f4')
