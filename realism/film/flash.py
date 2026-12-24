"""flash.py <film.mp4>: how often the whole picture swings between light and dark. More than three such flashes in a second is unsafe for some viewers."""
import sys, subprocess, numpy as np
r = subprocess.run(['ffmpeg', '-v', 'error', '-i', sys.argv[1], '-vf', 'scale=64:36', '-pix_fmt', 'gray', '-f', 'rawvideo', '-'], capture_output=True).stdout; v = (np.frombuffer(r, 'u1').reshape(-1, 36, 64) / 255.) ** 2.2
ev = []                                                                                            # opposing changes of a tenth or more over a quarter of the picture
last = v[0].copy(); sign = np.zeros(v[0].shape)
for i in range(1, len(v)):
    d = v[i] - last; big = (np.abs(d) >= .1) & (np.minimum(v[i], last) < .8); turn = big & (np.sign(d) != sign); ext = big | (np.sign(d) == sign); sign = np.where(big, np.sign(d), sign); last = np.where(ext, v[i], last)
    if turn.mean() > .25: ev.append(i)
ev = np.array(ev); n = [((ev >= i) & (ev < i + 24)).sum() / 2 for i in range(len(v))]; print(len(v), 'frames; most flashes in one second', max(n), 'at', round(int(np.argmax(n)) / 24, 1), 's; seconds over 3:', sorted({i // 24 for i, k in enumerate(n) if k > 3}))
