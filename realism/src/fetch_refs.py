"""Download reference photographs from Wikimedia Commons with provenance (author, licence, date).
Original resolution first; if Commons throttles full-size files, its documented standard
thumbnail size (3840 px) is used and recorded. Always honours Retry-After, one request at a time.
Usage: fetch_refs.py <list.json> <outdir>"""
import hashlib, html, json, os, re, sys, time, urllib.parse, urllib.request, urllib.error
UA = {'User-Agent': 'ArchReferenceFetcher/1.0 (one-off reference download; python-urllib)'}
API = 'https://commons.wikimedia.org/w/api.php?'
class Throttled(Exception): pass
def get(url, wait=True):
    while True:
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503): raise
            if not wait: raise Throttled
            s = int(e.headers.get('Retry-After') or 600); print(time.strftime('%H:%M'), url.split('/')[2], e.code, f'waiting {s}s as asked', flush=True); time.sleep(s + 2)
def api(**kw): return json.loads(get(API + urllib.parse.urlencode({'format': 'json', 'formatversion': 2, 'action': 'query', 'maxlag': 5, **kw})))
def thumb(f, w=3840):
    f = f.replace(' ', '_'); h = hashlib.md5(f.encode()).hexdigest(); q = urllib.parse.quote(f, safe='()_,-.')
    return f'https://upload.wikimedia.org/wikipedia/commons/thumb/{h[0]}/{h[:2]}/{q}/{w}px-{q}'
def info(titles):
    out = {}
    for i in range(0, len(titles), 40):
        r = api(titles='|'.join('File:' + t for t in titles[i:i + 40]), prop='imageinfo|coordinates', iiprop='url|size|sha1|extmetadata')
        norm = {n['to']: n['from'] for n in r['query'].get('normalized', [])}
        for p in r['query']['pages']: out[norm.get(p['title'], p['title'])[5:]] = p
    return out
strip = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub('<[^>]+>', '', s or ''))).strip()
def main(lst, out):
    items = json.load(open(lst)); os.makedirs(out, exist_ok=True)
    pv = f'{out}/provenance.json'; rec = {r['id']: r for r in json.load(open(pv))} if os.path.exists(pv) else {}
    todo = [i for i in items if i['id'] not in rec]
    mf = f'{out}/commons-metadata.json'; meta = json.load(open(mf)) if os.path.exists(mf) else {}      # keep answers, so a restart asks nothing twice
    if any(i['file'] not in meta for i in todo): meta.update(info([i['file'] for i in todo])); json.dump(meta, open(mf, 'w'), ensure_ascii=False, indent=1); print('metadata for', len(meta), 'files', flush=True)
    for it in todo:
        p = meta[it['file']]
        if 'imageinfo' not in p: print('MISSING', it['id'], it['file'], flush=True); continue
        ii = p['imageinfo'][0]; em = {k: strip(str(v['value'])) for k, v in ii['extmetadata'].items()}
        fn = f"{it['id']}_{it['slug']}{os.path.splitext(it['file'])[1].lower()}"
        try: b, size = get(ii['url'], wait=False), 'original'; assert hashlib.sha1(b).hexdigest() == ii['sha1'], fn
        except Throttled:
            time.sleep(5); b, size = (get(thumb(it['file'])), '3840px') if ii['width'] > 3840 else (get(ii['url']), 'original')
        os.makedirs(os.path.dirname(f'{out}/{fn}'), exist_ok=True); open(f'{out}/{fn}', 'wb').write(b)
        rec[it['id']] = {'id': it['id'], 'path': fn, 'subject': it.get('subject', ''), 'stored': size, 'bytes': len(b), 'sha1': hashlib.sha1(b).hexdigest(),
            'original_width': ii['width'], 'original_height': ii['height'], 'original_sha1': ii['sha1'], 'author': em.get('Artist', ''), 'license': em.get('LicenseShortName', ''),
            'license_url': em.get('LicenseUrl', ''), 'date': em.get('DateTimeOriginal', ''), 'source': ii['descriptionurl'], 'coordinates': (p.get('coordinates') or [None])[0]}
        json.dump(sorted(rec.values(), key=lambda r: r['id']), open(pv, 'w'), ensure_ascii=False, indent=1)
        print('OK', it['id'], ii['width'], ii['height'], size, len(b) // 1024, 'KB', em.get('LicenseShortName'), flush=True); time.sleep(3)
    print('DONE', len(rec), 'of', len(items), flush=True)
if __name__ == '__main__': main(*sys.argv[1:3])
