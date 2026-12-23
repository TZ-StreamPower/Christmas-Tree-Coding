"""Render every camera of an opened london-*.blend into a renders folder beside it. Started by render_all_views.bat.
GPU when there is one, otherwise CPU. Finished pictures are skipped, so it can be stopped and started again."""
import math, os, re, sys, time, bpy

scene = bpy.context.scene
percent = int(sys.argv[sys.argv.index('--') + 1]) if '--' in sys.argv else 100
zone = os.path.splitext(os.path.basename(bpy.data.filepath))[0]
out = os.path.join(os.path.dirname(bpy.data.filepath), 'renders', zone)
os.makedirs(out, exist_ok=True)


def use_gpu():
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):
        try:
            prefs.compute_device_type = kind
            prefs.refresh_devices()
        except Exception:
            continue
        found = [d for d in prefs.devices if d.type == kind]
        if found:
            for d in prefs.devices:
                d.use = d.type == kind
            scene.cycles.device = 'GPU'
            return kind + ' ' + found[0].name
    scene.cycles.device = 'CPU'
    return 'CPU'


def render(path):
    """True when a new picture was written."""
    part = path[:-4] + '.part.png'
    if os.path.exists(part):
        os.remove(part)
    scene.render.filepath = part
    try:
        bpy.ops.render.render(write_still=True)
    except RuntimeError as e:
        print('Render error:', e, flush=True)
        return False
    if not os.path.exists(part):
        return False
    os.replace(part, path)
    return True


try:
    device = use_gpu()
except Exception as e:
    scene.cycles.device, device = 'CPU', 'CPU (%s)' % e
print('=== %s, rendering on %s ===' % (zone, device), flush=True)
sky = next((n for n in scene.world.node_tree.nodes if n.type == 'MAPPING'), None)
scene.render.image_settings.file_format = 'PNG'
scene.render.resolution_percentage = percent
views = sorted(scene.timeline_markers, key=lambda m: m.frame)
for i, m in enumerate(views, 1):
    size = re.search(r'(\d+)x(\d+)$', m.name)
    name = m.name.split(' ')[0]
    path = os.path.join(out, name + '.png')
    if os.path.exists(path):
        print('[%d/%d] %s already done' % (i, len(views), name), flush=True)
        continue
    scene.frame_set(m.frame)
    scene.camera = m.camera
    scene.render.resolution_x, scene.render.resolution_y = (int(size[1]), int(size[2])) if size else (1920, 1080)
    if sky:
        sky.inputs['Rotation'].default_value[2] = math.radians(40 if size else 60)
    print('[%d/%d] %s ...' % (i, len(views), name), flush=True)
    t = time.time()
    ok = render(path)
    if not ok and scene.cycles.device == 'GPU':
        print('The graphics card could not render this scene, continuing on the CPU.', flush=True)
        scene.cycles.device = 'CPU'
        ok = render(path)
    print('[%d/%d] %s %s after %.0f s' % (i, len(views), name, 'saved' if ok else 'FAILED', time.time() - t), flush=True)
