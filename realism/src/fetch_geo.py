"""Fetch Overture Maps (OpenStreetMap, ODbL) layers for the site and project them
to a local metric frame: British National Grid, origin at the centre of Oxford Circus,
x = east, y = north.  Usage: fetch_geo.py [layer ...]"""
import json, os, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pyarrow.fs as fs, pyarrow.dataset as ds, pyarrow.compute as pc, shapely
from shapely import wkb
from pyproj import Transformer
RELEASE = '2026-12-16.0'
W, E, S, N = -0.1545, -0.1345, 51.5085, 51.5178
ORIGIN = (529030.276, 181224.824)
OUT = os.path.join(os.path.dirname(__file__), '..', 'geo')
LAYERS = {'building': 'buildings', 'building_part': 'buildings', 'segment': 'transportation', 'infrastructure': 'base'}
KEEP = ['names', 'height', 'min_height', 'num_floors', 'roof_shape', 'class', 'subtype', 'has_parts', 'building_id', 'width_rules', 'source_tags']
T = Transformer.from_crs(4326, 27700, always_xy=True)
s3 = fs.S3FileSystem(anonymous=True, region='us-west-2', proxy_options=os.environ.get('HTTPS_PROXY'))

def fetch(layer):
    d = ds.dataset(f'overturemaps-us-west-2/release/{RELEASE}/theme={LAYERS[layer]}/type={layer}/', filesystem=s3)
    f = (pc.field('bbox', 'xmin') < E) & (pc.field('bbox', 'xmax') > W) & (pc.field('bbox', 'ymin') < N) & (pc.field('bbox', 'ymax') > S)
    cols = [c for c in ['id', 'geometry'] + KEEP if c in d.schema.names]
    out = []
    for r in d.to_table(filter=f, columns=cols).to_pylist():
        g = shapely.transform(wkb.loads(r.pop('geometry')), lambda a: np.c_[T.transform(a[:, 0], a[:, 1])] - ORIGIN)
        r['name'] = (r.pop('names', None) or {}).get('primary')
        out.append({**{k: v for k, v in r.items() if v not in (None, [], False)}, 'geometry': json.loads(shapely.to_geojson(shapely.set_precision(g, 0.01)))})
    out.sort(key=lambda r: r['id'])
    with open(f'{OUT}/{layer}.json', 'w') as h:
        h.write('[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False, default=str) for r in out) + '\n]\n')
    return f'{layer}: {len(out)}'

with ThreadPoolExecutor(4) as ex:
    for m in ex.map(fetch, sys.argv[1:] or LAYERS): print(m)
