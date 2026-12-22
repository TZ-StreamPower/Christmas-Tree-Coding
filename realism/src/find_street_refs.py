"""Find geotagged, openly licensed (CC BY / BY-SA) photographs of the study area in YFCC100M.
Streams the public metadata of the dalle-mini/YFCC100M_OpenAI_subset dataset and keeps rows inside the box.
Usage: find_street_refs.py out.jsonl"""
import concurrent.futures as cf, gzip, json, sys, time, urllib.request
BOX = (-0.1580, 51.5085, -0.1330, 51.5180)
URL = 'https://huggingface.co/datasets/dalle-mini/YFCC100M_OpenAI_subset/resolve/main/metadata/metadata_%s.jsonl.gz'
def one(k):
    for n in range(4):
        try: b = urllib.request.urlopen(URL % k, timeout=60).read(); break
        except urllib.error.HTTPError as e:
            if e.code == 404: return k, None, []
            time.sleep(2 ** n * 2)
        except Exception: time.sleep(2 ** n)
    else: return k, False, []
    out = []
    for l in gzip.decompress(b).splitlines():
        if b'-0.1' not in l: continue
        r = json.loads(l)
        try: x, y = float(r['longitude']), float(r['latitude'])
        except (KeyError, TypeError, ValueError): continue
        if BOX[0] <= x <= BOX[2] and BOX[1] <= y <= BOX[3]: out.append(r)
    return k, len(b), out
if __name__ == '__main__':
    ks = ['%03x' % i for i in range(4096)]; t = time.time(); got = miss = err = 0
    if len(sys.argv) > 2: ks = ks[:int(sys.argv[2])]
    with cf.ThreadPoolExecutor(12) as ex, open(sys.argv[1], 'w') as f:
        for k, n, rows in ex.map(one, ks):
            miss += n is None; err += n is False
            for r in rows: f.write(json.dumps(r, ensure_ascii=False) + '\n'); got += 1
    print(f'{len(ks)} parts, {miss} absent, {err} failed, {got} photos in box, {time.time()-t:.0f}s')
