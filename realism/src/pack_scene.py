"""Make a built scene self-contained: textures and day sky packed, one named camera per shot. Usage: pack_scene.py <zone.blend> <out.blend> <circus|quadrant|selfridges>"""
import math, sys, numpy as np, bpy
import blend, materials, scene as S
src, out, zone = sys.argv[1:4]
VIEWS = {'circus': ('hero', 'west', 'match_nw', 'detail', 'aerial', 'east', 'south'), 'quadrant': ('quadrant2', 'quadrant', 'quadrant_air'), 'selfridges': ('selfridges2', 'selfridges', 'match_sf')}[zone]
SIZE = {'match_nw': (1600, 1200), 'match_sf': (1200, 1600)}
bpy.ops.wm.open_mainfile(filepath=src); s = bpy.context.scene
for o in [o for o in bpy.data.objects if o.type == 'CAMERA']: bpy.data.objects.remove(o)
S.LOOK[0] = 'AgX - High Contrast'; S.lookdev(s, 0, rot=60, exposure=.5)
s.render.engine = 'CYCLES'; c = s.cycles; c.samples = 40; c.use_denoising = c.use_adaptive_sampling = True; c.adaptive_threshold = .015; c.sample_clamp_indirect = 6
c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 8, 3, 4, 4, 14
s.render.resolution_x, s.render.resolution_y, s.render.filepath = 1920, 1080, '//render.png'; s.frame_start, s.frame_end = 1, len(VIEWS); first = None
for i, n in enumerate(VIEWS):
    loc, look, lens, o = S.SHOTS[n]; d = np.subtract(look, loc); p = d[2] / math.hypot(d[0], d[1])         # same rule as scene.render
    cam = blend.camera(loc, (look[0], look[1], loc[2]), lens, shift=(0, p * lens / 36)) if abs(p) < .55 and not o.get('tilt') else blend.camera(loc, look, lens)
    cam.name = cam.data.name = n + (' %dx%d' % SIZE[n] if n in SIZE else ''); m = s.timeline_markers.new(cam.name, frame=i + 1); m.camera = cam; first = first or cam
s.camera = first; s.frame_set(1)
t = bpy.data.texts.new('README'); t.write('Drag the timeline (frames 1-%d) to switch camera, then F12 to render with Cycles.\nCameras with a size in their name need that output resolution, and sky rotation 40 instead of 60 degrees.\n' % len(VIEWS)
    + 'The published JPGs also have light bloom, vignette and grain from src/post.py.\nMap data (c) OpenStreetMap contributors, ODbL, via Overture Maps. Textures and sky: Poly Haven, CC0. People: MakeHuman, CC0.\n')
for sc in bpy.data.screens:
    for a in sc.areas:
        if a.type == 'VIEW_3D': v = a.spaces[0]; v.clip_end = 3000; v.region_3d.view_perspective = 'CAMERA'
bpy.data.orphans_purge(do_recursive=True); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=out, compress=True, copy=True)
im = [i for i in bpy.data.images if i.source == 'FILE']; print(f'{zone}: {len(im)} images, not packed: {[i.name for i in im if not i.packed_file]}, libraries {len(bpy.data.libraries)}, screens {len(bpy.data.screens)}, cameras {[m.name for m in s.timeline_markers]}', flush=True)
