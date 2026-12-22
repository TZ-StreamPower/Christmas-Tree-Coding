"""Fetch CC0 PBR textures, skies and models from Poly Haven into ../textures (git-ignored). MD5 verified."""
import hashlib, json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
UA = {'User-Agent': 'ArchViz/1.0'}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'textures')
TEX = {t: '2k' for t in ['asphalt_02', 'clean_asphalt', 'worn_asphalt', 'granite_tile', 'granite_tile_03', 'concrete_pavers_02', 'large_sandstone_blocks_01',
       'concrete_wall_008', 'concrete_wall_006', 'beige_wall_001', 'plastered_wall_04', 'roof_slates_02', 'grey_roof_tiles_02', 'brick_wall_006', 'red_brick_03', 'bitumen']}
MAPS = {'Diffuse': 'diff', 'Rough': 'rough', 'nor_gl': 'nor', 'Displacement': 'disp'}
HDRI = {'kloofendal_48d_partly_cloudy_puresky': '4k', 'kloppenheim_06_puresky': '4k', 'kloofendal_overcast_puresky': '4k'}
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read()
def save(url, md5, path):
    if os.path.exists(path) and hashlib.md5(open(path, 'rb').read()).hexdigest() == md5: return
    b = get(url); assert hashlib.md5(b).hexdigest() == md5, path
    os.makedirs(os.path.dirname(path), exist_ok=True); open(path, 'wb').write(b)
def tex(n):
    try: f = json.loads(get(f'https://api.polyhaven.com/files/{n}'))
    except Exception as e: return f'{n} FAILED {e}'
    for k, s in MAPS.items():
        if k in f:
            j = f[k][TEX[n]]['jpg']; save(j['url'], j['md5'], f'{OUT}/{n}/{s}.jpg')
    return n
def hdri(n):
    j = json.loads(get(f'https://api.polyhaven.com/files/{n}'))['hdri'][HDRI[n]]['hdr']; save(j['url'], j['md5'], f'{OUT}/sky/{n}.hdr'); return n
if __name__ == '__main__':
    with ThreadPoolExecutor(6) as ex:
        a = [ex.submit(tex, n) for n in TEX] + [ex.submit(hdri, n) for n in HDRI]
        for r in a: print(r.result(), flush=True)
