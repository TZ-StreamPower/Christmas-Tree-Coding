"""edit.py: the cut. Which pictures, in which order; everything else (sound, assembly, checks) reads it from here. edit.py list: what is there and what is missing."""
import os, sys
CUT = [('s01', 0, 72), ('s02', 0, 120), ('s03', 0, 84), ('s04', 0, 84), ('s05', 0, 96), ('s06', 0, 72), ('s07', 0, 96), ('s08', 0, 96), ('s09', 0, 132), ('s10', 0, 60), ('s11', 0, 72), ('s12', 0, 120), ('s13', 0, 96), ('s14', 0, 108), ('s15', 0, 96), ('s16', 0, 72), ('s17', 0, 84), ('s18', 0, 84), ('s19', 0, 120), ('hand', 88, 132), ('gilt', 0, 120), ('crack', 0, 154), ('roll', 0, 84), ('crack', 154, 254), ('rot', 0, 300), ('toll', 0, 64), ('s30', 0, 108), ('s31', 0, 84), ('s32', 0, 96), ('s33', 0, 84)]
FPS = 24; START = []; n = 0
for a, b, c in CUT: START.append(n / FPS); n += c - b
LENGTH = n / FPS
def at(name, t=0.):
    """the second in the film at which that act or shot reaches its own second t"""
    for (a, b, c), s in zip(CUT, START):
        if a == name and b / FPS <= t < c / FPS + 1e-6: return s + t - b / FPS
    raise KeyError((name, t))
def files(d): return [f'{d}/{a}/{i:04d}.png' for a, b, c in CUT for i in range(b, c)]
if __name__ == '__main__':
    print(f'{LENGTH:.2f}s, {n} pictures')
    for (a, b, c), s in zip(CUT, START): m = sum(not os.path.exists(f'{sys.argv[2]}/{a}/{i:04d}.png') for i in range(b, c)) if len(sys.argv) > 2 else 0; print(f'{int(s // 60)}:{s % 60:05.2f} {a:6} {c - b:4} missing {m}')
