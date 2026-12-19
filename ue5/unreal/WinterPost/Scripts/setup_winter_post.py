"""Winter Post · build the UE5 prototype level from the exported glTF files.

Run inside the Unreal Editor (Python Editor Script Plugin enabled):
  Tools > Execute Python Script... > Scripts/setup_winter_post.py
or from the Output Log Python console:
  exec(open(r"<repo>/ue5/unreal/WinterPost/Scripts/setup_winter_post.py").read())

What it does, in order:
  1. Imports every GLB in ue5/assets into /Game/WinterPost/Imported with Interchange,
     as scenes, so each glTF node becomes an actor at its exported transform.
  2. Turns on Nanite for the imported static meshes (the tree keeps its masked sprays).
  3. Spawns sun, sky light, sky atmosphere, height fog, post process (Lumen GI + reflections)
     and the street's warm lights, then applies one of the web presets: day, dusk or night.
  4. Saves the level as /Game/WinterPost/Maps/WinterPost_Street.

Not tested in the cloud session that wrote it (no Unreal Editor there). Every API call that
differs between engine versions is wrapped and logged, so a failure names the step.
Target: Unreal Engine 5.8 or newer.
"""
import json
import os
import shutil

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_UE5 = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
ASSETS = os.path.join(REPO_UE5, "assets")
PRESET = os.environ.get("WINTER_POST_PRESET", "night")  # day | dusk | night
SCENES = [
    "WinterPost_Street.glb",
    "WinterPost_Tree.glb",
    "WinterPost_Walkers.glb",
    # The Oxford corner files overlap the street's (1,-1) corner. Import them into a separate level.
]
CONTENT = "/Game/WinterPost/Imported"
MAP = "/Game/WinterPost/Maps/WinterPost_Street"
M_TO_CM = 100.0

log = unreal.log
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def gltf_to_ue(v, scale=1.0):
    """glTF is right-handed Y-up metres. Unreal is left-handed Z-up centimetres.
    Interchange maps (x, y, z) to (z, x, y). Check() at the end verifies it on the tree."""
    x, y, z = v
    return unreal.Vector(z * scale, x * scale, y * scale)


def linear(rgb, a=1.0):
    return unreal.LinearColor(rgb[0], rgb[1], rgb[2], a)


# ---------- 1. Import ----------
def import_scene(file_name):
    path = os.path.join(ASSETS, file_name)
    dest = CONTENT + "/" + os.path.splitext(file_name)[0]
    manager = unreal.InterchangeManager.get_interchange_manager_scripted()
    params = unreal.ImportAssetParameters()
    params.is_automated = True
    source = unreal.InterchangeManager.create_source_data(path)
    try:
        manager.import_scene(dest, source, params)
        log("Imported scene %s -> %s" % (file_name, dest))
        return True
    except Exception as error:  # Older builds expose only asset import.
        unreal.log_warning("import_scene failed for %s (%s). Falling back to AssetImportTask." % (file_name, error))
    task = unreal.AssetImportTask()
    task.filename = path
    task.destination_path = dest
    task.automated = True
    task.save = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    unreal.log_warning("%s imported as assets only. Use File > Import Into Level to place it." % file_name)
    return False


# ---------- 2. Nanite ----------
def enable_nanite():
    count = 0
    for asset_path in unreal.EditorAssetLibrary.list_assets(CONTENT, recursive=True):
        mesh = unreal.EditorAssetLibrary.load_asset(asset_path)
        if not isinstance(mesh, unreal.StaticMesh):
            continue
        settings = mesh.get_editor_property("nanite_settings")
        if settings.enabled:
            continue
        settings.enabled = True
        mesh.set_editor_property("nanite_settings", settings)
        unreal.EditorAssetLibrary.save_loaded_asset(mesh)
        count += 1
    log("Nanite enabled on %d static meshes" % count)


# ---------- 3. Lighting ----------
def spawn(cls, label, location=unreal.Vector(0, 0, 0), rotation=unreal.Rotator(0, 0, 0)):
    for actor in actors.get_all_level_actors():
        if actor.get_actor_label() == label:
            return actor
    actor = actors.spawn_actor_from_class(cls, location, rotation)
    actor.set_actor_label(label)
    actor.set_folder_path("WinterPost/Lighting")
    return actor


def build_lighting(preset):
    p = preset
    sun_dir = gltf_to_ue(p["sun"]["direction"])  # towards the light
    sun = spawn(unreal.DirectionalLight, "WP_Sun")
    sun.set_actor_rotation(unreal.MathLibrary.make_rot_from_x(sun_dir * -1.0), False)
    light = sun.get_component_by_class(unreal.DirectionalLightComponent)
    light.set_light_color(linear(p["sun"]["color"]))
    # The web sun (2.15-3.16) is a relative weight. Lux values are a starting point for art review.
    light.set_intensity({"day": 10.0, "dusk": 4.0, "night": 0.4}[PRESET])
    light.set_editor_property("atmosphere_sun_light", True)

    spawn(unreal.SkyAtmosphere, "WP_SkyAtmosphere")
    sky = spawn(unreal.SkyLight, "WP_SkyLight")
    sky_c = sky.get_component_by_class(unreal.SkyLightComponent)
    sky_c.set_editor_property("real_time_capture", True)
    sky_c.set_light_color(linear(p["hemisphere"]["sky"]))
    sky_c.set_intensity(p["hemisphere"]["intensity"] * 0.5)

    fog = spawn(unreal.ExponentialHeightFog, "WP_HeightFog")
    fog_c = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
    fog_c.set_fog_inscattering_color(linear(p["fog"]["color"]))
    fog_c.set_editor_property("volumetric_fog", True)
    fog_c.set_fog_density(0.02 if PRESET == "night" else 0.01)

    ppv = spawn(unreal.PostProcessVolume, "WP_PostProcess")
    ppv.set_editor_property("unbound", True)
    s = ppv.get_editor_property("settings")
    for key, value in [
        ("dynamic_global_illumination_method", unreal.DynamicGlobalIlluminationMethod.LUMEN),
        ("reflection_method", unreal.ReflectionMethod.LUMEN),
        ("auto_exposure_bias", {"day": 0.0, "dusk": 0.5, "night": 1.5}.get(PRESET, 0.0)),
        ("bloom_intensity", 0.8),
    ]:
        try:
            s.set_editor_property("override_" + key, True)
            s.set_editor_property(key, value)
        except Exception as error:
            unreal.log_warning("Post process %s skipped: %s" % (key, error))
    ppv.set_editor_property("settings", s)

    # Real lights replace the web's painted pavement pools and tree glow (shader fakes there).
    lit = PRESET != "day"
    halo = p["treeHalo"]
    tree_light = spawn(unreal.PointLight, "WP_TreeHalo", gltf_to_ue(halo["position"], M_TO_CM))
    c = tree_light.get_component_by_class(unreal.PointLightComponent)
    c.set_light_color(linear(halo["color"]))
    c.set_intensity(halo["intensity"] * 40.0 if lit else 0.0)  # same factor as AWinterPostTreeLights
    c.set_attenuation_radius(halo["distance"] * M_TO_CM)
    for side in (-1, 1):
        for z in (-16, -8, -3, 3, 8, 16):
            lamp = spawn(unreal.PointLight, "WP_Lamp_%+d_%+d" % (side, z), gltf_to_ue((side * 3.83, 3.69, z), M_TO_CM))
            lc = lamp.get_component_by_class(unreal.PointLightComponent)
            lc.set_light_color(unreal.LinearColor(1.0, 0.52, 0.17, 1.0))
            lc.set_intensity(p["pavementSpill"] * 2000.0 if lit else 0.0)
            lc.set_attenuation_radius(600.0)
            lc.set_editor_property("source_radius", 12.0)
    log("Lighting preset '%s' applied" % PRESET)


def apply_emissive(preset):
    """Copy the preset's emissive colours into the imported material instances, matched by name."""
    wanted = preset["emissive"]
    hits = 0
    for asset_path in unreal.EditorAssetLibrary.list_assets(CONTENT, recursive=True):
        name = asset_path.split(".")[-1]
        key = next((k for k in wanted if name == k or name.startswith(k + "_") or name.endswith(k)), None)
        if not key:
            continue
        mi = unreal.EditorAssetLibrary.load_asset(asset_path)
        if not isinstance(mi, unreal.MaterialInstanceConstant):
            continue
        names = [str(n) for n in unreal.MaterialEditingLibrary.get_vector_parameter_names(mi)]
        param = next((n for n in names if "emissive" in n.lower() and "factor" in n.lower()), None) or \
            next((n for n in names if "emissive" in n.lower()), None)
        if not param:
            unreal.log_warning("%s has no emissive vector parameter (%s)" % (name, names))
            continue
        unreal.MaterialEditingLibrary.set_material_instance_vector_parameter_value(mi, param, linear(wanted[key]))
        for scalar in [str(n) for n in unreal.MaterialEditingLibrary.get_scalar_parameter_names(mi)]:
            if "emissive" in scalar.lower() and "strength" in scalar.lower():
                unreal.MaterialEditingLibrary.set_material_instance_scalar_parameter_value(mi, scalar, 4.0)
        unreal.EditorAssetLibrary.save_loaded_asset(mi)
        hits += 1
    log("Emissive preset applied to %d material instances (%d keys in preset)" % (hits, len(wanted)))


# ---------- 4. Checks ----------
def check():
    tree = [a for a in actors.get_all_level_actors() if "StreetTree" in a.get_actor_label()]
    if tree:
        loc = tree[0].get_actor_location()
        ok = abs(loc.z - 48.5) < 1.0 and abs(loc.x) < 1.0 and abs(loc.y) < 1.0
        (log if ok else unreal.log_warning)("Tree root at %s, expected (0, 0, 48.5) cm" % loc)
    else:
        unreal.log_warning("StreetTree actor not found. Check the tree import.")


def main():
    with open(os.path.join(ASSETS, "lighting-presets.json"), encoding="utf-8") as f:
        presets = json.load(f)
    if PRESET not in presets:
        raise ValueError("WINTER_POST_PRESET must be one of %s" % list(presets))
    # AWinterPostLightingDirector reads the same presets at runtime.
    data = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()), "WinterPost", "Data")
    os.makedirs(data, exist_ok=True)
    shutil.copy(os.path.join(ASSETS, "lighting-presets.json"), data)
    levels.new_level(MAP)
    for name in SCENES:
        import_scene(name)
    enable_nanite()
    build_lighting(presets[PRESET])
    apply_emissive(presets[PRESET])
    check()
    levels.save_current_level()
    log("Winter Post level ready: %s" % MAP)


main()
