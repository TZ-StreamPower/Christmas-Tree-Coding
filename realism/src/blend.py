"""Blender bridge: numpy geometry -> meshes, PBR materials, sky, camera, Cycles settings."""
import os, bpy, numpy as np
from mathutils import Matrix
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); TEX = f'{ROOT}/textures'

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); s = bpy.context.scene; s.render.engine = 'CYCLES'; return s

def to_mesh(g, name, world=None):
    """world: optional function mapping local Nx3 -> world Nx3."""
    V, F, UV, M, S = g.arrays(); me = bpy.data.meshes.new(name); P = world(V) if world else V
    # author in (u right, d toward viewer, z up), which is left-handed: flip winding on output
    n = np.where(F[:, 3] < 0, 3, 4); start = np.r_[0, np.cumsum(n)[:-1]]; keep = np.ones_like(F, bool); keep[:, 3] = F[:, 3] >= 0
    me.vertices.add(len(P)); me.vertices.foreach_set('co', P.astype('f').ravel()); me.loops.add(int(n.sum())); me.loops.foreach_set('vertex_index', F[keep].astype('i'))
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', start.astype('i'))
    names = sorted(set(M)); me.polygons.foreach_set('material_index', np.searchsorted(names, M).astype('i')); me.polygons.foreach_set('use_smooth', S)
    uv = me.uv_layers.new(name='UV'); uv.data.foreach_set('uv', UV[keep].astype('f').ravel())
    for k in names: me.materials.append(material(str(k)))
    me.update(calc_edges=True); return me

def link(me, name=None, m=None, col=None):
    o = bpy.data.objects.new(name or me.name, me); (col or bpy.context.scene.collection).objects.link(o)
    if m is not None: o.matrix_world = Matrix(m)
    return o
def frame_matrix(p, t, n, z=0): return [[t[0], n[0], 0, p[0]], [t[1], n[1], 0, p[1]], [0, 0, 1, z], [0, 0, 0, 1]]

_M = {}
def material(name):
    if name not in _M or name not in bpy.data.materials:
        import materials; _M[name] = materials.make(name)
    return _M[name]

def camera(loc, look, lens=28, sensor=36, shift=(0, 0), fstop=None, focus=None):
    from mathutils import Vector
    c = bpy.data.cameras.new('cam'); o = bpy.data.objects.new('cam', c); bpy.context.scene.collection.objects.link(o); c.lens, c.sensor_width, c.clip_end, c.clip_start = lens, sensor, 3000, .05
    d = Vector(look) - Vector(loc); o.location = loc; o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); c.shift_x, c.shift_y = shift
    if fstop: c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.focus_distance = focus or d.length
    bpy.context.scene.camera = o; return o
