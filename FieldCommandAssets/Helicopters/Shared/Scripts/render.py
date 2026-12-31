#!/usr/bin/env python3
"""Render views of a built asset with Cycles.

    python render.py mh6 side,front,hero [width=960] [samples=24] [scheme=OliveDrab] [config=Name] [plain=1] [out=folder] [clip=Name@seconds]

Views come from VIEWS below plus the asset module's own VIEWS: name -> (camera, target, lens mm, ortho width or None, options).
"""
import importlib
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bpy                                             # noqa: E402
from mathutils import Matrix, Vector                   # noqa: E402
from fc import materials, paths, rig, textured         # noqa: E402

VIEWS = {}


def world(ground=True, sun=200, strength=.9, studio=False):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("sky")
    sc.world, w.use_nodes = w, True
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    if studio:
        bg.inputs["Color"].default_value, bg.inputs["Strength"].default_value = (.55, .57, .60, 1), 1.0
    else:
        env, mp, co = nt.nodes.new("ShaderNodeTexEnvironment"), nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexCoord")
        env.image = bpy.data.images.load(str(HERE / "preview_sky.hdr"))
        mp.name = "sun_turn"
        mp.inputs["Rotation"].default_value = (0, 0, math.radians(sun))
        nt.links.new(co.outputs["Generated"], mp.inputs["Vector"]), nt.links.new(mp.outputs["Vector"], env.inputs["Vector"]), nt.links.new(env.outputs["Color"], bg.inputs["Color"])
        bg.inputs["Strength"].default_value = strength
    bpy.ops.mesh.primitive_plane_add(size=600)
    g = bpy.context.object
    g.name = "preview_ground"
    m, nt, b = materials.principled("preview_concrete")
    co, n, r = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeValToRGB")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = .5, 12
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (.13, .125, .115, 1), (.24, .23, .21, 1)
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .35, .65
    nt.links.new(co.outputs["Object"], n.inputs["Vector"]), nt.links.new(n.outputs["Fac"], r.inputs["Fac"]), nt.links.new(r.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .85
    g.data.materials.append(m)
    g.hide_render = not ground
    return g


def camera(pos, tgt, mm, ortho):
    cam = bpy.data.objects.get("preview_cam") or bpy.data.objects.new("preview_cam", bpy.data.cameras.new("preview_cam"))
    if cam.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(cam)
    d = Vector(tgt) - Vector(pos)
    cam.location, cam.rotation_mode = pos, "QUATERNION"
    # Straight up or down: keep the aircraft's nose pointing up the page
    cam.rotation_quaternion = d.to_track_quat("-Z", "Y") if abs(d.normalized().z) < .995 else (Matrix(((0, -1, 0), (1, 0, 0), (0, 0, 1))) if d.z < 0 else Matrix(((0, 1, 0), (1, 0, 0), (0, 0, -1)))).to_quaternion()
    cam.data.type, cam.data.clip_start, cam.data.clip_end = ("ORTHO" if ortho else "PERSP"), .02, 2000
    if ortho:
        cam.data.ortho_scale = ortho
    else:
        cam.data.lens = mm
    bpy.context.scene.camera = cam


def quality(width, samples, height=None):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CPU", int(samples), True
    sc.cycles.use_adaptive_sampling, sc.cycles.adaptive_threshold = True, .03
    sc.cycles.denoiser, sc.cycles.denoising_input_passes, sc.cycles.denoising_prefilter = "OPENIMAGEDENOISE", "RGB_ALBEDO_NORMAL", "ACCURATE"
    sc.cycles.max_bounces, sc.cycles.transparent_max_bounces = 7, 14
    sc.render.resolution_x, sc.render.resolution_y = int(width), int(height or int(width) * 9 / 16)
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = "AgX", "AgX - Medium High Contrast", .45


def show(m, config):
    """Show one configuration: its modules and nothing optional besides."""
    on = set(m.configs[config]["modules"]) if config else (set(next(iter(m.configs.values()))["modules"]) if m.configs else set(m.modules))
    for o in bpy.data.objects:
        if o.type == "MESH" and "module" in o:
            o.hide_render = bool(o["fx"]) or bool(o["module"]) and o["module"] not in on


def main(key, views, *opts):
    o = dict(x.split("=", 1) for x in opts)
    bpy.ops.wm.open_mainfile(filepath=str(paths.work_blend(key)))
    mod = importlib.import_module(key)
    m = mod.spec()
    objs = [x for x in bpy.data.objects if x.type == "MESH"]
    if not o.get("plain"):
        textured.apply(objs, key, o.get("scheme", "OliveDrab"))
    all_views = {**VIEWS, **getattr(mod, "VIEWS", {})}
    arm = bpy.data.objects.get("Armature")
    g = world()
    quality(o.get("width", 960), o.get("samples", 24))
    out = Path(o.get("out", paths.CACHE / "shots"))
    out.mkdir(parents=True, exist_ok=True)
    for v in views.split(","):
        pos, tgt, mm, ortho, *rest = all_views[v]
        opt = rest[0] if rest else {}
        camera(pos, tgt, mm, ortho)
        show(m, o.get("config") or opt.get("config"))
        if arm:
            pose = dict(getattr(mod, "PARKED", {}))
            pose.update(opt.get("pose", {}))
            if o.get("clip"):
                n, t = o["clip"].split("@")
                pose = m.clips[n]["fn"](float(t))
            rig.pose(arm, m, pose)
        g.hide_render = opt.get("ground") is False
        bpy.context.scene.world.node_tree.nodes["sun_turn"].inputs["Rotation"].default_value[2] = math.radians(opt.get("sun", 200))
        bpy.context.scene.view_settings.exposure = opt.get("exposure", .45)
        for x in bpy.data.objects:
            if x.type == "MESH" and x.get("part") and any(p in x["part"] for p in opt.get("hide", [])):
                x.hide_render = True
        bpy.context.scene.render.filepath = str(out / f"{key}_{v}.png")
        with paths.slot("render", 2):
            bpy.ops.render.render(write_still=True)
        print("rendered", bpy.context.scene.render.filepath, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
