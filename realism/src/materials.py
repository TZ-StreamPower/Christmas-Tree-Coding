"""Physically based Cycles materials. Scanned maps come from Poly Haven (CC0); weathering is procedural."""
import os, bpy
TEX = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'textures'))
WET = {'amount': 0.0, 'dusk': 0.0}          # street wetness, set by the shot before materials are built

class N:
    """Tiny node-graph helper."""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear(); s.out = s.t.nodes.new('ShaderNodeOutputMaterial')
    def __call__(s, typ, inp=None, out=0, **props):
        n = s.t.nodes.new('ShaderNode' + typ)
        for k, v in props.items(): setattr(n, k, v)
        for k, v in (inp or {}).items(): s.set(n, k, v)
        return n.outputs[out] if out is not None else n
    def set(s, n, k, v):
        i = n.inputs[k]
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, i)
        else:
            if isinstance(v, (tuple, list)) and len(v) == 3 and i.type == 'RGBA': v = (*v, 1)
            i.default_value = v
    def math(s, op, a, b=0.0, clamp=False): return s('Math', {0: a, 1: b}, operation=op, use_clamp=clamp)
    def mix(s, f, a, b, blend='MIX'): n = s('Mix', None, None, data_type='RGBA', blend_type=blend); s.set(n, 0, f); s.set(n, 6, a); s.set(n, 7, b); return n.outputs[2]
    def ramp(s, v, lo, hi, a=0.0, b=1.0): return s('MapRange', {0: v, 1: lo, 2: hi, 3: a, 4: b})
    def noise(s, vec, scale, detail=4, rough=.55): return s('TexNoise', {'Vector': vec, 'Scale': scale, 'Detail': detail, 'Roughness': rough})
    def scale(s, vec, k): return s('VectorMath', {0: vec, 1: k}, operation='MULTIPLY')
    def uv(s): return s('UVMap', uv_map='UV')
    def pos(s): return s('NewGeometry')
    def img(s, tex, m, vec, box=False):
        p = f'{TEX}/{tex}/{m}.jpg'; im = bpy.data.images.load(p, check_existing=True); im.colorspace_settings.name = 'sRGB' if m == 'diff' else 'Non-Color'
        n = s('TexImage', {'Vector': vec}, None, image=im)
        if box: n.projection = 'BOX'; n.projection_blend = .3
        return n.outputs[0]
    def bump(s, h, dist, strength=1.0, normal=None):
        i = {'Height': h, 'Distance': dist, 'Strength': strength}
        if normal: i['Normal'] = normal
        return s('Bump', i)
    def bsdf(s, color, rough, normal=None, **k):
        i = {'Base Color': color, 'Roughness': rough, **{a.replace('_', ' '): v for a, v in k.items()}}
        if normal: i['Normal'] = normal
        b = s('BsdfPrincipled', i); s.t.links.new(b, s.out.inputs[0]); return s.m
    def surface(s, sh): s.t.links.new(sh, s.out.inputs[0]); return s.m

def stone(name, base=(.645, .568, .455), joints=True, soot=.68, course=.42, block=1.05, warm=0.0):
    n = N(name); uv, p = n.uv(), n.pos()
    big, mid = n.noise(p, .22, 3), n.noise(p, 2.2, 6, .65); fine = n.img('beige_wall_001', 'disp', n.scale(uv, (.7, .7, .7)))
    c = n.mix(n.ramp(big, .35, .65), tuple(x * .9 for x in base), tuple(min(1, x * 1.07) for x in base)); c = n.mix(n.ramp(mid, .3, .75, 0, .22), c, tuple(x * .72 for x in base))
    h = n.math('MULTIPLY', fine, .25); h = n.math('ADD', h, n.math('MULTIPLY', mid, .25))
    if joints:
        b = n('TexBrick', {'Vector': uv, 'Color1': (.82, .815, .80), 'Color2': (1.04, 1.03, 1.0), 'Mortar': (.52, .50, .47), 'Scale': 1.0, 'Mortar Size': .004, 'Mortar Smooth': .15, 'Bias': 0.0, 'Brick Width': block, 'Row Height': course}, None, offset=.5)
        c = n.mix(1.0, c, b.outputs[0], 'MULTIPLY'); h = n.math('SUBTRACT', h, n.math('MULTIPLY', b.outputs[1], .9))
    # rain streaks: noise stretched down the wall, soot gathers in occluded recesses
    st = n.noise(n.scale(uv, (3.2, .16, 1)), 1.0, 5, .6); ao = n('AmbientOcclusion', {'Distance': .55}, 1, samples=4)
    dirt = n.math('MULTIPLY', n.math('SUBTRACT', 1.0, n.ramp(ao, .15, .85)), n.ramp(n.noise(p, 1.1, 5, .7), .25, .7, .45, 1), True)
    c = n.mix(n.math('MULTIPLY', n.ramp(st, .52, .78, 0, .38), soot), c, (.20, .185, .16)); c = n.mix(n.math('MULTIPLY', dirt, soot * 1.25, True), c, (.085, .078, .068))
    nz = n('SeparateXYZ', {0: n('NewGeometry', None, 1)}, 2); c = n.mix(n.ramp(nz, .6, .95, 0, .55 * soot + .2), c, (.17, .165, .15))
    return n.bsdf(c, n.ramp(mid, .3, .7, .72, .92), n.bump(h, .006, .7), Specular_IOR_Level=.35)

def tinted(name, color, rough, metallic=0.0, var=.25, bump=0.0, scale=6.0, **k):
    n = N(name); p = n.pos(); a = n.noise(p, scale, 5, .6); c = n.mix(n.ramp(a, .3, .7), tuple(x * (1 - var) for x in color), tuple(min(1, x * (1 + var)) for x in color))
    r = n.ramp(n.noise(p, scale * 2.3, 4), .3, .7, max(.02, rough * .75), min(1, rough * 1.25)); return n.bsdf(c, r, n.bump(a, bump) if bump else None, Metallic=metallic, **k)

def glass(name, tint=(.86, .91, .89), wobble=.0011, rough=0.0):
    """Architectural glazing: Fresnel reflection over straight-through transmission, slightly uneven panes."""
    n = N(name); p = n.pos(); nn = n.bump(n.noise(p, .9, 2), wobble * 30, .16); f = n('Fresnel', {'IOR': 1.52, 'Normal': nn}); f = n.math('ADD', n.math('MULTIPLY', f, 1.75), .015, True)
    d = n.ramp(n.noise(p, 1.7, 6, .7), .45, .8, 0, .035); t = n('MixShader', {0: d, 1: n('BsdfTransparent', {'Color': tint}), 2: n('BsdfDiffuse', {'Color': (.55, .54, .5)})})
    return n.surface(n('MixShader', {0: f, 1: t, 2: n('BsdfGlossy', {'Color': (1, 1, 1), 'Roughness': rough, 'Normal': nn})}))

def pbr(name, tex, scale, tint=(1, 1, 1), sat=1.0, val=1.0, rough=(0, 1), bump=.004, wet=False, uvmode='uv', extra=None):
    n = N(name); p = n.pos(); v = n.scale(n.uv() if uvmode == 'uv' else p, (scale,) * 3)
    c = n('HueSaturation', {'Saturation': sat, 'Value': val, 'Color': n.img(tex, 'diff', v)}); c = n.mix(1.0, c, tint, 'MULTIPLY'); r = n.ramp(n.img(tex, 'rough', v), 0, 1, *rough); h = n.img(tex, 'disp', v)
    if extra: c, r = extra(n, p, c, r)
    nrm = n.bump(h, bump)
    w = WET['amount']
    if wet and w > 0:
        pud = n.ramp(n.math('ADD', n.math('MULTIPLY', n.noise(p, .32, 3), .75), n.math('MULTIPLY', n.noise(p, 1.7, 5), .25)), .64 - .20 * w, .73 - .17 * w)
        damp = n.math('MAXIMUM', pud, .55 * w); c = n.mix(damp, c, n.mix(1.0, c, (.42, .42, .43), 'MULTIPLY')); r = n('Mix', {0: damp, 2: r, 3: .30}); r = n('Mix', {0: pud, 2: r, 3: .035})
        nrm = n.bump(h, bump, n.math('SUBTRACT', 1.0, n.math('MULTIPLY', pud, .97)))
    return n.bsdf(c, r, nrm)

def road_wear(n, p, c, r):
    # polished, stained asphalt: oil drips, sealed cracks and faded overlays
    dr = n.ramp(n.noise(p, 1.9, 2, .5), .62, .70, 0, .5); c = n.mix(dr, c, n.mix(1.0, c, (.45, .45, .46), 'MULTIPLY')); vo = n('TexVoronoi', {'Vector': n('VectorMath', {0: p, 1: n.scale(n('TexNoise', {'Vector': p, 'Scale': .7, 'Detail': 6}, 1), (2.4,) * 3)}, operation='ADD'), 'Scale': .10}, 0, feature='DISTANCE_TO_EDGE'); c = n.mix(n.ramp(vo, .0042, .0026, 0, .7), c, (.012, .012, .013))
    f = n.noise(p, 55, 3, .75); c = n.mix(n.ramp(f, .35, .7), n.mix(1.0, c, (.62, .62, .63), 'MULTIPLY'), n.mix(1.0, c, (1.5, 1.47, 1.42), 'MULTIPLY'))
    a = n.ramp(n.noise(p, .09, 5, .6), .35, .7, 0, .5); c = n.mix(a, c, n.mix(1.0, c, (1.5, 1.45, 1.38), 'MULTIPLY')); s = n.ramp(n.noise(p, .55, 6, .7), .56, .72, 0, .55); c = n.mix(s, c, n.mix(1.0, c, (.55, .55, .56), 'MULTIPLY')); return c, r

def paving(name, w=.62, h=.31, base=(.36, .345, .32), wet=True, joint=.006):
    """Sawn natural-stone flags laid in broken bond, with per-flag tone, gum and foot-traffic staining."""
    n = N(name); p = n.pos(); v = n('VectorRotate', {'Vector': p, 'Angle': .235}, rotation_type='Z_AXIS')
    b = n('TexBrick', {'Vector': v, 'Color1': (.66, .67, .70), 'Color2': (1.14, 1.10, 1.02), 'Mortar': (.33, .32, .3), 'Scale': 1.0, 'Mortar Size': joint, 'Mortar Smooth': .1, 'Brick Width': w, 'Row Height': h}, None, offset=.42)
    g = n.img('granite_tile_03', 'diff', n.scale(p, (1.7, 1.7, 1.7))); c = n.mix(.55, base, n.mix(1.0, g, (1.6, 1.65, 1.75), 'MULTIPLY')); c = n.mix(1.0, c, b.outputs[0], 'MULTIPLY')
    s = n.ramp(n.noise(p, .5, 6, .7), .5, .75, 0, .4); c = n.mix(s, c, (.12, .115, .105)); vo = n('TexVoronoi', {'Vector': p, 'Scale': 2.1}); c = n.mix(n.ramp(vo, .028, .02, 0, .7), c, (.09, .09, .09))
    r = n.ramp(n.noise(p, 3, 5), .3, .7, .55, .8); hh = n.math('SUBTRACT', n.math('MULTIPLY', n.noise(p, 90, 2), .15), b.outputs[1]); nrm = n.bump(hh, .004); wt = WET['amount']
    if wet and wt > 0:
        pud = n.ramp(n.noise(p, .55, 4), .66 - .15 * wt, .74 - .12 * wt); damp = n.math('MAXIMUM', pud, .6 * wt); c = n.mix(damp, c, n.mix(1.0, c, (.5, .5, .51), 'MULTIPLY')); r = n('Mix', {0: damp, 2: r, 3: .26}); r = n('Mix', {0: pud, 2: r, 3: .05}); nrm = n.bump(hh, .004, n.math('SUBTRACT', 1.0, n.math('MULTIPLY', pud, .9)))
    return n.bsdf(c, r, nrm)

def leaf(name):
    n = N(name); v = n('NewGeometry', None, 8) if 0 else n.ramp(n.noise(n.pos(), 1.6, 3), .3, .7); c = n.mix(v, (.035, .075, .018), (.105, .16, .035)); b = n('BsdfPrincipled', {'Base Color': c, 'Roughness': .5}); t = n('BsdfTranslucent', {'Color': n.mix(1.0, c, (1.6, 1.9, .9), 'MULTIPLY')}); return n.surface(n('MixShader', {0: .38, 1: b, 2: t}))
def poster(name, a, b, c, seed):
    """Backlit campaign graphic: soft studio gradient with an abstract draped form."""
    n = N(name); uv = n.uv(); w = n.scale(n('VectorMath', {0: uv, 1: (seed * 3.7, seed * 1.3, 0)}, operation='ADD'), (.42, .30, 1)); f = n('TexNoise', {'Vector': w, 'Scale': 1.0, 'Detail': 2.5, 'Roughness': .42, 'Distortion': 1.5})
    k = n.mix(n.ramp(f, .38, .62), a, b); k = n.mix(n.ramp(f, .56, .60, 0, .9), k, c); e = n('Emission', {'Color': k, 'Strength': 1.15}); return n.surface(e)
def emit(name, color, strength):
    n = N(name); return n.surface(n('Emission', {'Color': (*color, 1), 'Strength': strength}))

def make(name):
    f = {
        'stone': lambda: stone('stone'), 'stone_plain': lambda: stone('stone_plain', joints=False), 'stone_old': lambda: stone('stone_old', (.50, .455, .38), soot=.85),
        'stone_warm': lambda: stone('stone_warm', (.62, .53, .41), soot=.55), 'stone_white': lambda: stone('stone_white', (.68, .655, .60), soot=.35),
        'granite': lambda: tinted('granite', (.075, .075, .08), .28, var=.35, scale=70), 'granite_grey': lambda: tinted('granite_grey', (.30, .29, .28), .5, var=.3, scale=60),
        'bronze': lambda: tinted('bronze', (.052, .041, .030), .42, .6, var=.18, scale=4), 'bronze_green': lambda: tinted('bronze_green', (.030, .040, .035), .42, .5, scale=9), 'black': lambda: tinted('black', (.012, .012, .013), .32, scale=8), 'white': lambda: tinted('white', (.74, .73, .69), .42, var=.06),
        'steel': lambda: tinted('steel', (.55, .55, .56), .3, 1.0, var=.08), 'gold': lambda: tinted('gold', (.75, .5, .16), .28, 1.0, var=.1), 'lead': lambda: tinted('lead', (.22, .235, .25), .55, .35, scale=3, bump=.006),
        'slate': lambda: pbr('slate', 'grey_roof_tiles_02', .4, (.62, .64, .70), .6, .8, (.35, .85), .012), 'brick': lambda: pbr('brick', 'red_brick_03', .55, (.92, .88, .85), .85, .95, bump=.008), 'brick_yellow': lambda: pbr('brick_yellow', 'red_brick_03', .55, (1.0, 1.15, 1.0), .35, 1.15, bump=.008),
        'shopdark': lambda: tinted('shopdark', (.05, .05, .055), .6, var=.08), 'shopwarm': lambda: tinted('shopwarm', (.30, .20, .12), .55, var=.2, scale=2),
        **{f'poster{i + 1}': (lambda i=i, q=q: poster(f'poster{i + 1}', *q, i)) for i, q in enumerate((((.62, .55, .46), (.24, .16, .11), (.75, .70, .62)), ((.10, .16, .26), (.42, .52, .60), (.72, .38, .22)), ((.55, .10, .08), (.24, .03, .03), (.80, .66, .52)), ((.70, .70, .68), (.38, .40, .42), (.06, .06, .07)), ((.60, .42, .12), (.78, .66, .40), (.12, .10, .08)), ((.08, .14, .10), (.28, .36, .22), (.70, .66, .54))))},
        'leaf': lambda: leaf('leaf'), 'bark': lambda: tinted('bark', (.16, .145, .11), .9, var=.45, scale=9, bump=.01),
        'slate_green': lambda: pbr('slate_green', 'grey_roof_tiles_02', .42, (.78, .82, .70), .45, .95, (.4, .9), .014), 'soffit': lambda: emit('soffit', (.92, 1, .80), 2.2), 'buslane': lambda: pbr('buslane', 'clean_asphalt', .33, (1.0, .42, .36), 1.1, 1.0, (.5, 1.0), .006, True, 'pos', road_wear), 'buff': lambda: pbr('buff', 'clean_asphalt', .33, (1.35, 1.16, .90), .75, 1.2, (.5, 1.0), .006, True, 'pos', road_wear),
        'asphalt': lambda: pbr('asphalt', 'clean_asphalt', .33, (.80, .79, .77), .7, .95, (.45, 1.0), .006, True, 'pos', road_wear), 'asphalt_patch': lambda: pbr('asphalt_patch', 'clean_asphalt', .33, (.5, .5, .5), .7, .8, (.5, 1.0), .008, True, 'pos'), 'bitumen': lambda: pbr('bitumen', 'clean_asphalt', .2, (1.25, 1.27, 1.3), .5, 1.2, (.6, 1), uvmode='pos', extra=road_wear),
        'paving': lambda: paving('paving'), 'setts': lambda: paving('setts', .2, .1, (.27, .265, .26), joint=.012), 'kerb': lambda: tinted('kerb', (.33, .325, .32), .6, var=.25, scale=55, bump=.001),
        'paint': lambda: tinted('paint', (.62, .62, .60), .5, var=.3, scale=14), 'paint_yellow': lambda: tinted('paint_yellow', (.62, .42, .05), .5, var=.2, scale=14), 'paint_red': lambda: tinted('paint_red', (.35, .02, .015), .3, var=.08),
        'oxblood': lambda: tinted('oxblood', (.17, .012, .010), .09, var=.35, scale=14, bump=.002, Coat_Weight=.8, Coat_Roughness=.04), 'terracotta': lambda: tinted('terracotta', (.40, .20, .11), .8), 'terracotta_buff': lambda: stone('terracotta_buff', (.52, .39, .27), soot=.5),
        'glass': lambda: glass('glass'), 'shopglass': lambda: glass('shopglass', (.95, .97, .96), .0004), 'blind': lambda: tinted('blind', (.62, .59, .52), .85, var=.08), 'room': lambda: tinted('room', (.40, .38, .35), .9, var=.1), 'roomfloor': lambda: tinted('roomfloor', (.16, .12, .09), .5, var=.2),
        'lamp': lambda: emit('lamp', (1, .84, .64), 5), 'shoplamp': lambda: emit('shoplamp', (1, .90, .76), 22), 'shopwall': lambda: tinted('shopwall', (.62, .60, .56), .7, var=.05), 'signred': lambda: emit('signred', (.75, .02, .015), 1.1), 'signblue': lambda: emit('signblue', (.01, .035, .32), 1.1), 'signwhite': lambda: emit('signwhite', (1, .98, .94), 1.5),
        **{f'skin{i+1}': (lambda c=c, i=i: tinted(f'skin{i+1}', c, .5, var=.08, scale=25, Subsurface_Weight=.12, Subsurface_Radius=(.012, .005, .003))) for i, c in enumerate(((.55, .33, .24), (.50, .32, .20), (.10, .052, .032)))},
        **{k: (lambda k=k, c=c: tinted(k, c, .55, var=.35, scale=45)) for k, c in dict(hair1=(.018, .012, .009), hair2=(.10, .055, .028), hair_grey=(.38, .37, .35)).items()},
        **{k: (lambda k=k, c=c: tinted(k, c, .88, var=.16, scale=30, bump=.002, Sheen_Weight=.25)) for k, c in dict(p_navy=(.018, .024, .05), p_black=(.014, .014, .015), p_camel=(.25, .165, .095), p_grey=(.14, .14, .145), p_olive=(.075, .075, .042), p_burg=(.07, .014, .017), p_cream=(.52, .47, .38), p_denim=(.03, .042, .075), p_shoe=(.02, .017, .015)).items()},
        **{k: (lambda k=k, c=c, m=m: tinted(k, c, .22, m, var=.04, scale=3, Coat_Weight=1.0, Coat_Roughness=.03)) for k, (c, m) in dict(bus_red=((.42, .008, .008), 0), cab_black=((.006, .006, .007), 0), car_black=((.01, .01, .012), .3), car_grey=((.13, .135, .14), .6), car_white=((.62, .62, .61), 0), car_blue=((.02, .04, .09), .5)).items()},
        'tyre': lambda: tinted('tyre', (.013, .013, .013), .85), 'bus_grey': lambda: tinted('bus_grey', (.05, .05, .055), .5), 'bus_floor': lambda: tinted('bus_floor', (.06, .05, .045), .7), 'bus_cream': lambda: tinted('bus_cream', (.55, .50, .40), .6), 'seat': lambda: tinted('seat', (.09, .035, .035), .9),
        'busglass': lambda: glass('busglass', (.52, .56, .55), .0003), 'busglass_o': lambda: glass('busglass_o', (.3, .33, .33), .0003), 'carglass': lambda: tinted('carglass', (.008, .01, .011), .03, var=.02, Specular_IOR_Level=.7),
        'headlamp': lambda: tinted('headlamp', (.8, .8, .8), .08, .6, var=.02, Emission_Color=(1, .95, .85, 1), Emission_Strength=1.6), 'tail': lambda: tinted('tail', (.3, .006, .006), .12, Emission_Color=(1, .03, .02, 1), Emission_Strength=1.2), 'indicator': lambda: tinted('indicator', (.5, .16, .01), .15), 'taxi': lambda: emit('taxi', (1, .5, .08), 3), 'blindtext': lambda: emit('blindtext', (1, .93, .8), 3.2),
        'signcream': lambda: tinted('signcream', (.80, .76, .66), .45, var=.03), 'awning_green': lambda: tinted('awning_green', (.02, .055, .035), .85, var=.12), 'awning_navy': lambda: tinted('awning_navy', (.012, .02, .05), .85, var=.12), 'iron': lambda: tinted('iron', (.09, .085, .08), .45, .8, var=.3, scale=30),
        'opal': lambda: tinted('opal', (.85, .84, .8), .25, var=.03, Emission_Color=(1, .78, .5, 1), Emission_Strength=.15 + 7 * WET['dusk']), 'lens': lambda: tinted('lens', (.02, .02, .022), .12), 'sig_red': lambda: emit('sig_red', (1, .03, .01), 14), 'sig_green': lambda: emit('sig_green', (.02, 1, .45), 9),
        'copper': lambda: tinted('copper', (.24, .40, .33), .7, scale=3), 'timber': lambda: tinted('timber', (.055, .038, .026), .6, var=.35, scale=5), 'render': lambda: stone('render', (.62, .60, .55), joints=False, soot=.45), 'concrete': lambda: stone('concrete', (.42, .40, .37), joints=False, soot=.6),
        'cloth1': lambda: tinted('cloth1', (.12, .13, .17), .9), 'cloth2': lambda: tinted('cloth2', (.42, .33, .24), .9), 'cloth3': lambda: tinted('cloth3', (.32, .06, .05), .9), 'cloth4': lambda: tinted('cloth4', (.55, .53, .48), .9),
    }
    return f[name]()

def sky(hdr=None, strength=1.0, rot=0.0, elev=None, sun=1.0, az=0.0):
    """HDRI sky, or physical Nishita-type sky when hdr is None. Sun azimuth in degrees clockwise from north."""
    import math
    w = bpy.data.worlds.new('sky'); bpy.context.scene.world = w; w.use_nodes = True; t = w.node_tree; bg = t.nodes['Background']; bg.inputs[1].default_value = strength
    if hdr:
        e = t.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(f'{TEX}/sky/{hdr}.hdr', check_existing=True); m = t.nodes.new('ShaderNodeMapping'); c = t.nodes.new('ShaderNodeTexCoord')
        m.inputs['Rotation'].default_value = (0, 0, math.radians(rot)); t.links.new(c.outputs['Generated'], m.inputs[0]); t.links.new(m.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], bg.inputs[0])
    else:
        n = t.nodes.new('ShaderNodeTexSky'); n.sky_type = 'MULTIPLE_SCATTERING'; n.sun_elevation = math.radians(elev); n.sun_rotation = math.radians(az); n.sun_intensity = sun; n.sun_disc = sun > 0; t.links.new(n.outputs[0], bg.inputs[0])
