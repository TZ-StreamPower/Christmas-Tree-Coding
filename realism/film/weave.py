"""Woven patterns drawn by the shader, not by the mesh, so that a stripe is a stripe at any distance. The cloth's own coordinates ride in the attribute 'pat': (metres round the body, height, which): 1 pin stripe, 2 tartan, 3 sequins, 4 window check."""
def weave(nt, b, col, gloss):
    N, K = nt.nodes.new, nt.links.new; at = N('ShaderNodeAttribute'); at.attribute_name = 'pat'; sp = N('ShaderNodeSeparateXYZ'); K(at.outputs['Vector'], sp.inputs[0]); u, v, k = sp.outputs
    def m(op, a, c=0., d=None):
        q = N('ShaderNodeMath'); q.operation = op
        for i, x in enumerate((a, c, d)):
            if x is None: continue
            K(x, q.inputs[i]) if hasattr(x, 'links') else setattr(q.inputs[i], 'default_value', x)
        return q.outputs[0]
    near = lambda n: m('COMPARE', k, float(n), .3); line = lambda x, gap, w, o=0.: m('LESS_THAN', m('ABSOLUTE', m('SUBTRACT', m('FRACT', m('ADD', m('DIVIDE', x, gap), o)), .5)), w / gap / 2)
    def mix(a, c, f): q = N('ShaderNodeMix'); q.data_type = 'RGBA'; K(f, q.inputs[0]); [K(x, q.inputs[i]) if hasattr(x, 'links') else setattr(q.inputs[i], 'default_value', (*x, 1)) for i, x in ((6, a), (7, c))]; return q.outputs[2]
    if not gloss:
        o = mix(col, (.33, .38, .55), m('MULTIPLY', m('MULTIPLY', near(1), line(u, .021, .0017)), .72))
        t = near(2); band = lambda x: line(x, .062, .024); o = mix(o, (.018, .012, .022), m('MULTIPLY', t, m('MULTIPLY', m('ADD', band(u), band(v)), .42))); o = mix(o, (.75, .55, .08), m('MULTIPLY', t, m('MULTIPLY', m('MAXIMUM', line(u, .062, .0028, .5), line(v, .062, .0028, .5)), .85))); o = mix(o, (.7, .7, .68), m('MULTIPLY', t, m('MULTIPLY', m('MAXIMUM', line(u, .062, .0020, .32), line(v, .062, .0020, .32)), .6)))
        w = near(4); o = mix(o, (.30, .10, .035), m('MULTIPLY', w, m('MULTIPLY', m('MAXIMUM', line(u, .055, .0042), line(v, .055, .0042)), .8))); o = mix(o, (.02, .015, .025), m('MULTIPLY', w, m('MULTIPLY', m('MAXIMUM', line(u, .055, .003, .16), line(v, .055, .003, .16)), .55)))
        d = lambda x, o_: m('SUBTRACT', m('FRACT', m('ADD', m('DIVIDE', x, .026), o_)), .5); dot = lambda o_: m('LESS_THAN', m('ADD', m('MULTIPLY', d(u, o_), d(u, o_)), m('MULTIPLY', d(v, o_), d(v, o_))), .042); return mix(o, (.85, .74, .55), m('MULTIPLY', near(5), m('MAXIMUM', dot(0.), dot(.5))))
    r = N('ShaderNodeAttribute'); r.attribute_name = 'rest'; vo = N('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 215; K(r.outputs['Vector'], vo.inputs['Vector']); s3 = near(3); hs = N('ShaderNodeSeparateColor'); K(vo.outputs['Color'], hs.inputs[0]); a = hs.outputs[0]                                   # each sequin its own tilt and its own gold
    vm = N('ShaderNodeVectorMath'); vm.operation = 'SCALE'; K(col, vm.inputs[0]); K(m('ADD', m('MULTIPLY', m('POWER', a, 4.), 3.4), .38), vm.inputs['Scale']); o = mix(col, vm.outputs[0], s3); g = N('ShaderNodeNewGeometry'); ns = N('ShaderNodeVectorMath'); ns.operation = 'SUBTRACT'; K(vo.outputs['Color'], ns.inputs[0]); ns.inputs[1].default_value = (.5, .5, .5); sc = N('ShaderNodeVectorMath'); sc.operation = 'SCALE'; K(ns.outputs[0], sc.inputs[0]); K(m('MULTIPLY', s3, .55), sc.inputs['Scale']); ad = N('ShaderNodeVectorMath'); K(g.outputs['Normal'], ad.inputs[0]); K(sc.outputs[0], ad.inputs[1]); nn = N('ShaderNodeVectorMath'); nn.operation = 'NORMALIZE'; K(ad.outputs[0], nn.inputs[0]); K(nn.outputs[0], b.inputs['Normal']); K(m('MULTIPLY', s3, .65), b.inputs['Metallic']); return o
