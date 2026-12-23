"""Step 6: write the material table for the viewer, movers included. Usage: 6_materials.py <work dir> <out dir>"""
import json, os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from materials import params
work, out = sys.argv[1:3]; names = sorted({m for z in ('circus', 'quadrant', 'selfridges') for m in json.load(open(f'{work}/{z}/plan.json'))['mats']} | set(json.load(open(f'{out}/movers.json'))['mats'])); r = lambda x: [round(float(v), 4) for v in x] if hasattr(x, '__len__') else round(float(x), 4)
json.dump({n: {k: r(v) for k, v in params(n).items() if k not in ('name', 'missing')} for n in names}, open(f'{out}/materials.json', 'w')); print(len(names), 'materials')
