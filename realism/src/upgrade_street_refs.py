"""Replace the 500 px YFCC copies by the 1024 px versions on Flickr's static host.
Full-size originals answer 429 to anonymous clients, so they are not requested unless --originals is given.
Usage: upgrade_street_refs.py yfcc.jsonl refdir"""
import hashlib, io, json, os, sys, time, urllib.error, urllib.request
from PIL import Image
R = {}
for l in open(sys.argv[1]): r = json.loads(l); R[str(r['photoid'])] = r
d = sys.argv[2]; pv = f'{d}/provenance.json'; rec = json.load(open(pv)); UA = {'User-Agent': 'ArchReferenceFetcher/1.0 (one-off reference download)'}
def get(u):
    for n in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code in (429, 503): time.sleep(int(e.headers.get('Retry-After') or 5) + 1); continue
            return None
        except OSError: time.sleep(2 ** n)
for x in rec:
    if x.get('stored'): continue
    i = os.path.basename(x['path'])[:-4]; r = R[i]; base = f"https://live.staticflickr.com/{r['serverid']}/{i}_"
    for tag, u in ((('original', f"{base}{r['secretoriginal']}_o.{r['ext']}"),) if '--originals' in sys.argv else ()) + (('1024 px', f"{base}{r['secret']}_b.jpg"),):
        b = get(u)
        if not b: continue
        try: im = Image.open(io.BytesIO(b)); im.load()
        except Exception: continue
        if max(im.size) <= 500: continue
        open(f"{d}/{x['path']}", 'wb').write(b); x.update(stored=tag, width=im.width, height=im.height, bytes=len(b), sha1=hashlib.sha1(b).hexdigest(), via='Flickr static host; record from YFCC100M'); break
    else: im = Image.open(f"{d}/{x['path']}"); x.update(stored='500 px', width=im.width, height=im.height, bytes=os.path.getsize(f"{d}/{x['path']}"))
    json.dump(rec, open(pv, 'w'), ensure_ascii=False, indent=1); print(i, x['stored'], x['width'], x['height'], x['bytes'] // 1024, 'KB', flush=True); time.sleep(.3)
