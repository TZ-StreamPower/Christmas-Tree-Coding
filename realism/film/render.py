"""Film, step 2: render one act with Cycles, twelve pictures a second, with depth, normals and material numbers for the ink stage.
Usage: render.py <act> <work dir> <blend dir> <movers dir> [--w 1920 --h 1080 --spp 3 --step 2 --from 0 --to 1e9 --mirror 0]"""
import argparse, json, math, os, sys, time, numpy as np; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, H + '/../src']
import bpy, bmesh; from mathutils import Matrix; import blend, scene as S, shots, OpenEXR, extras
p = argparse.ArgumentParser(); [p.add_argument(x) for x in ('act', 'work', 'blends', 'movers')]
for k, v in dict(w=1920, h=1080, spp=3, step=2, to=10 ** 9, mirror=0, dusk=0, shard=0, shards=1).items(): p.add_argument('--' + k, type=int, default=v)
p.add_argument('--from', type=int, default=0, dest='a'); p.add_argument('--tag', default=''); a = p.parse_args(); A = shots.ACTS[a.act]; cam = shots.path(a.act); t0 = time.time()
bpy.ops.wm.open_mainfile(filepath=f"{a.blends}/{A['zone']}_dusk.blend"); s = bpy.context.scene; S.lookdev(s, .8, 'kloppenheim_06_puresky', 100, .06, 0); s.view_settings.view_transform = 'Raw'
base = lambda n: n.split('.')[0]; kill = [o for o in s.objects if o.type == 'FONT' and any(m and base(m.name) == 'blindtext' for m in o.data.materials) or base(o.data.name).startswith(("('veh'", "('person'"))]; veh = {k: bpy.data.meshes.get(f"('veh', '{k}')") for k in ('bus', 'cab', 'van')}; [m.__setattr__('use_fake_user', True) for m in veh.values() if m]
bpy.data.batch_remove(kill)
r = s.render; r.engine = 'CYCLES'; c = s.cycles; r.use_persistent_data = True; c.use_adaptive_sampling = False; c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 3, 1, 2, 2, 6; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 3; c.sample_clamp_direct = 30
v = s.view_layers[0]; [setattr(v, 'use_pass_' + q, True) for q in ('z', 'normal', 'diffuse_color', 'material_index', 'object_index')]; i = r.image_settings
try: i.media_type = 'MULTI_LAYER_IMAGE'
except Exception: pass
i.file_format = 'OPEN_EXR_MULTILAYER'; i.color_depth = '16'; i.exr_codec = 'NONE'; r.image_settings.color_mode = 'RGB'
co = bpy.data.cameras.new('eye'); C = bpy.data.objects.new('eye', co); s.collection.objects.link(C); s.camera = C; co.sensor_width = 36; co.clip_start, co.clip_end = .03, 3000
def look(f, mirror=False):
    x, y, z, yaw, pit, rol, lens = cam[f][:7]
    if mirror: z, pit, rol = -.22 - z, -pit, -rol
    R, U, F = shots.basis(yaw, pit, rol); C.matrix_world = Matrix([[R[0], U[0], -F[0], x], [R[1], U[1], -F[1], y], [R[2], U[2], -F[2], z], [0, 0, 0, 1]]); co.lens = lens
def shoot(file, w, h, spp): r.resolution_x, r.resolution_y = w, h; c.samples = spp; r.filepath = file; bpy.ops.render.render(write_still=True)
def layers(file): return {(k.split('.', 1)[1]): v.pixels for q in OpenEXR.File(file).parts for k, v in q.channels.items()}
frames = [f for f in range(a.a, min(a.to, len(cam)), a.step)][a.shard::a.shards]; tmp = f'{a.work}/tmp-{a.act}{a.tag}-{a.shard}.exr'; os.makedirs(f'{a.work}/{a.act}{a.tag}', exist_ok=True)
# keep only what the camera, its reflections and the shadows on screen can see
cull = f"{a.work}/{A.get('movers', a.act)}-seen.json"; obs = sorted((o for o in s.objects if o.type == 'MESH'), key=lambda o: o.name)
if not os.path.exists(cull):
    for n, o in enumerate(obs): o.pass_index = n + 1
    c.use_denoising = False; seen = set()
    for f in list(range(0, len(cam), 30)) + [len(cam) - 1]:
        look(f); L = co.lens; x = C.matrix_world.copy(); shots_ = [(0, 0), (0, .5)] if f % 60 else [(0, 0), (0, .5), (1.57, .2), (-1.57, .2), (3.14, .2)]
        for dy, dp in shots_:
            R, U, F = shots.basis(cam[f][3] + dy, dp, 0); C.matrix_world = Matrix([[R[0], U[0], -F[0], cam[f][0]], [R[1], U[1], -F[1], cam[f][1]], [R[2], U[2], -F[2], max(cam[f][2], .4)], [0, 0, 0, 1]]); co.lens = 11; shoot(tmp, 640, 360, 1); seen |= set(np.unique(layers(tmp)['Object Index.X']).astype(int))
    json.dump([obs[n - 1].name for n in sorted(seen) if n > 0], open(cull, 'w'))
keep = set(json.load(open(cull))); near = lambda o: min(np.hypot(cam[::12, 0] - o.matrix_world.translation.x, cam[::12, 1] - o.matrix_world.translation.y)) < 34; bpy.data.batch_remove([o for o in obs if o.name not in keep and not near(o)]); bpy.data.orphans_purge(do_recursive=True); print(f"{len(keep)} seen, {sum(o.type == 'MESH' for o in s.objects)} of {len(obs)} objects kept, {time.time() - t0:.0f}s", flush=True)
step = extras.build(a.act, A, s, json.load(open(a.movers + '/' + A.get('movers', a.act) + '-movers.json')) if os.path.exists(a.movers + '/' + A.get('movers', a.act) + '-movers.json') else None, veh, a.movers, cam, bool(a.mirror), bool(a.dusk))
names = sorted({base(m.name) for m in bpy.data.materials})
for m in bpy.data.materials: m.pass_index = names.index(base(m.name)) + 1
json.dump([''] + names, open(f'{a.work}/{a.act}{a.tag}-mats.json', 'w')); c.use_denoising = True; c.denoising_prefilter = 'FAST'
for f in frames:
    out = f'{a.work}/{a.act}{a.tag}/{f:04d}.npz'
    if os.path.exists(out): continue
    t = time.time(); step(f); look(f, bool(a.mirror)); shoot(tmp, a.w, a.h, a.spp); t1 = time.time(); L = layers(tmp)
    np.savez_compressed(out + '.part.npz', rgb=L['Combined'][..., :3].astype('f2'), alb=(np.clip(L['Diffuse Color'], 0, 1) ** .5 * 255 + .5).astype('u1'), nrm=np.clip(np.stack([L['Normal.' + q] for q in 'XYZ'], -1) * 127, -127, 127).astype('i1'), z=L['Depth.Z'].astype('f4'), mat=L['Material Index.X'].astype('u1'), obj=L['Object Index.X'].astype('u2'), cam=cam[f]); os.rename(out + '.part.npz', out)
    print(f'{a.act}{a.tag} {f} {t1 - t:.1f}s + {time.time() - t1:.1f}s', flush=True)
print('DONE', a.act, a.tag, f'{time.time() - t0:.0f}s', flush=True)
