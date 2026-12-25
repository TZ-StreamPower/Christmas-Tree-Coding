"""through.py <frames dir>: the second in which the bus goes through the walker, smeared in time. Fewer flashes, and it reads as speed. Originals are kept beside as gilt_raw."""
import sys, os, shutil, glob, numpy as np, cv2
D = sys.argv[1]; raw = f'{D}/gilt_raw'; os.path.isdir(raw) or shutil.copytree(f'{D}/gilt', raw); L = {f: cv2.imread(f'{raw}/{f:04d}.png').astype('f4') / 255 for f in range(24, 80)}
for f in range(29, 75):
    w = float(np.interp(f, [28, 35, 54, 62, 75], [0, 1, 1, .5, 0])); g = np.arange(-5, 6); k = np.exp(-(g / (.35 + 3.2 * w)) ** 2); k /= k.sum(); im = sum(a * L[min(79, max(24, f + i))] ** 2.2 for i, a in zip(g, k)) ** (1 / 2.2); cv2.imwrite(f'{D}/gilt/{f:04d}.png', (im * 255 + .5).astype('u1'), [cv2.IMWRITE_PNG_COMPRESSION, 1])
raw = f'{D}/hand_raw'; os.path.isdir(raw) or shutil.copytree(f'{D}/hand', raw); L = {f: cv2.imread(f'{raw}/{f:04d}.png').astype('f4') / 255 for f in range(80, 122)}     # lifting the head: the city drags behind the eyes for a moment, and does not strobe
for f in range(85, 118):
    w = float(np.interp(f, [84, 88, 112, 118], [0, 1, 1, 0])); g = np.arange(-3, 4); k = np.exp(-(g / (.3 + w)) ** 2); k /= k.sum(); im = sum(a * L[min(121, max(80, f + i))] ** 2.2 for i, a in zip(g, k)) ** (1 / 2.2); cv2.imwrite(f'{D}/hand/{f:04d}.png', (im * 255 + .5).astype('u1'), [cv2.IMWRITE_PNG_COMPRESSION, 2])
