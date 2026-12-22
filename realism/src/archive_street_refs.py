"""Archive the chosen YFCC100M photographs by category, with author, licence, date and position.
Usage: archive_street_refs.py yfcc.jsonl outdir"""
import hashlib, json, os, sys, urllib.request
PICK = {
 'oxford-circus/facades': {8162204006: 'Tanner quadrant, giant order and attic', 1413465713: 'North-west quadrant, whole elevation and roof', 1091504592: 'Pilaster bases, cartouches and wreath panels', 1090642349: 'Shop cornice soffit and iron balcony', 6492707291: 'Street front with pavilions and balconies', 8124505095: 'North-east quadrant from the subway stair', 5562231596: 'Quadrant with balustrade and slate roof'},
 'oxford-circus/junction': {4068770774: 'Buff diagonal crossing with stud bands', 8018636929: 'Subway portal, paving and quadrant', 6492719267: 'View along Oxford Street from the junction', 433867128: 'Wet pavement and shopfronts', 8496729343: 'Buses, taxis and side-street massing'},
 'oxford-circus/station': {4574618403: 'Leslie Green station, both fronts', 5462453588: 'Station front to Argyll Street', 8018632757: 'Faience arches and cornice', 6025259733: 'Faience, lettering and oculus', 2121067635: 'Station sign and lanterns'},
 'regent-street': {8666449086: 'Upper Regent Street to All Souls', 1938905587: 'Lower blocks, lamps and railings', 2289137504: 'Giant-order commercial front', 5905176863: 'Mosaic arcade, Regent House', 12503580354: 'Long front and box junction', 3248841308: 'Triple lamp standards, looking south', 8079171270: 'Mid Regent Street with refuges', 7637047502: 'Traffic and signals'},
 'quadrant': {3809996081: 'Aerial of the whole curve, roofs and stacks', 3248036579: 'Column screen and arcade', 7454733862: 'Plain range: shop, triple window, casements', 2697693266: 'Both curves in the 1960s', 2711889200: 'Arched pavilion with loggia', 8162153442: 'Curve with triple lamp', 7973750944: 'Vermiculated rustication and street sign', 167191610: 'Double-height arch', 9006890537: 'Upper end of the curve'},
 'selfridges': {8063941003: 'Colonnade, piers and plane trees', 6521841001: 'Entrance bay and columns', 8063943888: 'Canopy fringe, clock group and fluting', 8583205264: 'Backlit honeycomb canopy soffit', 8587222504: 'Under the canopy', 5951563861: 'Front at dusk', 13642149934: 'Entrance elevation', 2751337319: 'Oxford Street west with trees'},
 'neighbours': {5461610087: 'Liberty, Great Marlborough Street', 8162186194: 'Liberty timber front', 5461597277: 'Ideal House, black granite', 8369682491: 'Liberty on a wet night', 4076617554: 'London Palladium at night'},
 'street-objects': {5361604800: 'TX4 taxi', 7460722038: 'Double-decker at the kerb', 6852238802: 'Bus and yellow box', 4390828000: 'Pillar boxes', 4884594661: 'K6 kiosk'}}
R = {}
for l in open(sys.argv[1]):
    r = json.loads(l); R[r['photoid']] = r
out, rec = sys.argv[2], []
for cat, ids in PICK.items():
    os.makedirs(f'{out}/{cat}', exist_ok=True)
    for i, sub in ids.items():
        r = R[i]; assert r['licensename'] in ('Attribution License', 'Attribution-ShareAlike License'), i
        k = r['key']; f = f'{cat}/{i}.jpg'; b = open(f'{out}/{f}', 'rb').read() if os.path.exists(f'{out}/{f}') else urllib.request.urlopen(f'https://multimedia-commons.s3-us-west-2.amazonaws.com/data/images/{k[:3]}/{k[3:6]}/{k}.jpg', timeout=40).read(); open(f'{out}/{f}', 'wb').write(b)
        rec.append(dict(path=f, subject=sub, title=r['title_clean'], author=urllib.parse.unquote_plus(r['unickname']), license=r['licensename'].replace('Attribution-ShareAlike License', 'CC BY-SA 2.0').replace('Attribution License', 'CC BY 2.0'), license_url=r['licenseurl'], date=r['datetaken'], source=r['pageurl'], longitude=r['longitude'], latitude=r['latitude'], sha1=hashlib.sha1(b).hexdigest(), via='YFCC100M (Multimedia Commons, 500 px)'))
json.dump(rec, open(f'{out}/provenance.json', 'w'), ensure_ascii=False, indent=1); print(len(rec), 'photos')
