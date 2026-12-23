"""Shader parameters for every material name, taken from src/materials.py. type: 0 tinted, 1 jointed stone, 2 plain stone, 3 texture by uv, 4 texture by position, 5 paving, 6 leaf, 7 poster, 8 glass, 9 emitter"""
import os, re, colorsys, numpy as np, cv2
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'textures'); LAYERS = ['clean_asphalt', 'grey_roof_tiles_02', 'red_brick_03', 'granite_tile_03', 'beige_wall_001']
def lin(p): a = cv2.imread(p)[:, :, ::-1].astype('f4') / 255; return np.where(a < .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
_mean = {}
def mean(t):
    if t not in _mean: _mean[t] = cv2.resize(lin(f'{T}/{t}/diff.jpg'), (64, 64), interpolation=cv2.INTER_AREA).mean((0, 1))
    return _mean[t]
def hsv(c, s, v): h, sa, va = colorsys.rgb_to_hsv(*c); return colorsys.hsv_to_rgb(h, min(1, sa * s), va * v)
STONE = dict(stone=((.645, .568, .455), 1, .68), stone_plain=((.645, .568, .455), 2, .68), stone_old=((.50, .455, .38), 1, .85), stone_warm=((.62, .53, .41), 1, .55), stone_white=((.68, .655, .60), 1, .35), terracotta_buff=((.52, .39, .27), 1, .5), render=((.62, .60, .55), 2, .45), concrete=((.42, .40, .37), 2, .6))
PBR = dict(slate=(1, .4, (.62, .64, .70), .6, .8, 3), slate_green=(1, .42, (.78, .82, .70), .45, .95, 3), brick=(2, .55, (.92, .88, .85), .85, .95, 3), brick_yellow=(2, .55, (1, 1.15, 1), .35, 1.15, 3), asphalt=(0, .33, (1.45, 1.43, 1.39), .7, .95, 4), asphalt_patch=(0, .33, (.98, .97, .96), .7, .8, 4), buslane=(0, .33, (1.5, .58, .50), 1.1, 1.0, 4), buff=(0, .33, (2.35, 1.98, 1.50), .75, 1.2, 4), bitumen=(0, .2, (1.25, 1.27, 1.3), .5, 1.2, 4))
src = open(os.path.join(T, '..', 'src', 'materials.py')).read(); TINT = {}
num = r'\(([\d., ]+)\)'
for m in re.finditer(r"'(\w+)': lambda: tinted\('\w+', " + num + r", ([\d.]+)(?:, ([\d.]+))?([^)]*)", src): TINT[m[1]] = (tuple(float(x) for x in m[2].split(',')), float(m[3]), float(m[4] or 0), m[5])
for m in re.finditer(r"(\w+)=\(\(([\d., ]+)\), ([\d.]+)\)", src): TINT[m[1]] = (tuple(float(x) for x in m[2].split(',')), .22, float(m[3]), 'Coat var=.04 scale=3')
for m in re.finditer(r"\b((?:p|bag)_\w+)=\(([\d., ]+)\)", src): TINT[m[1]] = (tuple(float(x) for x in m[2].split(',')), .88, 0, 'var=.16, scale=30')
for k, c in dict(hair1=(.018, .012, .009), hair2=(.10, .055, .028), hair_grey=(.38, .37, .35), hair3=(.24, .155, .075)).items(): TINT[k] = (c, .55, 0, 'var=.35, scale=45')
for k, c in dict(skin1=(.47, .275, .195), skin2=(.43, .27, .17), skin3=(.10, .052, .032)).items(): TINT[k] = (c, .5, 0, 'var=.08, scale=25')
EMIT = {m[1]: (tuple(float(x) for x in m[2].split(',')), float(m[3])) for m in re.finditer(r"'(\w+)': lambda: emit\('\w+', " + num + r", ([\d.]+)\)", src)}
EMIT |= {'sig_amber': ((1, .42, .03), 5), 'sig_green': ((.03, .9, .42), 4), 'signred': ((.75, .02, .015), 1.1), 'signblue': ((.01, .035, .32), 1.1), 'signwhite': ((1, .98, .94), 1.5), 'shoplamp': ((1, .90, .76), 22), 'lamp': ((1, .84, .64), 5)}
POSTER = [((.62, .55, .46), (.24, .16, .11), (.75, .70, .62)), ((.10, .16, .26), (.42, .52, .60), (.72, .38, .22)), ((.55, .10, .08), (.24, .03, .03), (.80, .66, .52)), ((.70, .70, .68), (.38, .40, .42), (.06, .06, .07)), ((.60, .42, .12), (.78, .66, .40), (.12, .10, .08)), ((.08, .14, .10), (.28, .36, .22), (.70, .66, .54))]
GLASS = dict(glass=(.86, .91, .89), shopglass=(.95, .97, .96), busglass=(.52, .56, .55), busglass_o=(.3, .33, .33))
INDOOR = dict(timber=.4, room=.07, roomfloor=.07, shopwall=.07, shopwarm=.07, shopdark=.07, cloth1=.07, cloth2=.07, cloth3=.07, cloth4=.07, bus_cream=.3, seat=.3, bus_floor=.3)   # share of outdoor light; the rest comes from baked lamps
LIFT = dict(asphalt_patch=1, buslane=1, buff=1, iron=2, paint=3, paint_yellow=3, paint_red=3)
def params(n):
    p = dict(name=n, type=0, color=(.5, .5, .5), rough=.6, metal=0., var=.15, soot=0., scale=1., layer=0, tex=(1, 1, 1), sat=1., emit=(0, 0, 0), indoor=INDOOR.get(n, 0.), lift=LIFT.get(n, 0), coat=0.)
    if n in STONE: c, t, s = STONE[n]; p |= dict(type=t, color=c, soot=s, rough=.82)
    elif n in ('paving', 'setts'): p |= dict(type=5, color=(.36, .345, .32) if n == 'paving' else (.27, .265, .26), rough=.68, scale=1.0 if n == 'paving' else .33)
    elif n in PBR: l, s, t, sa, v, ty = PBR[n]; p |= dict(type=ty, layer=l, scale=s, tex=tuple(x * v for x in t), sat=sa, color=tuple(np.array(hsv(mean(LAYERS[l]), sa, v)) * t), rough=.75)
    elif n == 'leaf': p |= dict(type=6, color=(.07, .118, .027), rough=.5)
    elif n.startswith('poster'): i = int(n[6:]) - 1; p |= dict(type=7, color=POSTER[i][0], tex=POSTER[i][1], emit=tuple(x * 1.15 for x in POSTER[i][2]), scale=i)
    elif n in GLASS: p |= dict(type=8, color=GLASS[n], rough=.02)
    elif n in EMIT: c, s = EMIT[n]; p |= dict(type=9, color=c, emit=tuple(x * s for x in c))
    elif n.startswith('indicator_'): p |= dict(color=(.55, .2, .02), rough=.2, emit=(4.2, 1.5, .08), soot=2. if n.endswith('l') else 3.)      # lit by the turn signal of that side
    elif n == 'figure': p |= dict(color=(.80, .80, .79), rough=.75, var=0.)      # white scale figures
    elif n in TINT:
        c, r, m, k = TINT[n]; v = re.search(r'var=([\d.]+)', k); p |= dict(color=c, rough=r, metal=m, var=float(v[1]) if v else .25, scale=float(sc[1]) if (sc := re.search(r'scale=([\d.]+)', k)) else 6., coat=1. if 'Coat' in k else 0.)
        if n.startswith(('p_', 'bag_')): p['layer'] = 1                          # cloth: the viewer varies its tint from person to person
        if n == 'blind': p['color'] = tuple(x * .55 for x in c)                # behind glass
        if n in ('room', 'roomfloor'): p['color'] = tuple(x * .4 for x in c)
        if n == 'headlamp': p['emit'] = (1.6, 1.52, 1.36)
        if n == 'tail': p |= dict(emit=(1.2, .036, .024), soot=1.)                 # soot marks lamps that follow the brakes
        if n == 'opal': p['emit'] = (.15, .117, .075)
    else: p['missing'] = True
    return p
if __name__ == '__main__':
    import sys, json
    for z in sys.argv[1:]: m = json.load(open(z + '/plan.json'))['mats']; print(z.split('/')[-1], 'missing', [n for n in m if params(n).get('missing')])
    print({n: [round(float(x), 3) for x in params(n)['color']] for n in ('asphalt', 'slate', 'brick', 'bus_red', 'cab_black', 'granite', 'bronze_green', 'gold')})
