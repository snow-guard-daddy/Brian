#!/usr/bin/env python3
"""Render the review pictures and turntables of one asset.

    python showcase.py mh6 01_Front,15_Scale   or   all   [width=2560] [samples=64] [draft=1] [scheme=OliveDrab]
    python showcase.py mh6 turntable [frames=120] [width=960]
    python showcase.py compare all

SHOTS live in shots.py: camera, target, lens, plus options
  config, pose, clip, scheme, ground, exposure, hide     as in render.py
  figures   [(socket, mannequin pose)] or [((x, y, z, yaw), pose)]
  carried   move a figure with the bone its socket belongs to (default yes)
  wire      triangle edges on plain clay
  explode   {part or module pattern: (x, y, z)} offsets in metres
  blur      show the rotor blur discs
  cargo     [(cargo module, attachment point or (x, y, z, yaw))]
  extra     [(asset key, config, (x, y, z, yaw))] further assets in the same scene
"""
import fnmatch
import importlib
import math
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bpy                                                  # noqa: E402
from mathutils import Matrix, Vector                        # noqa: E402
from fc import kit, mannequin, materials, paths, rig, textured  # noqa: E402
import render                                               # noqa: E402


def place(at):
    x, y, z, yaw = (*at, 0)[:4]
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, "Z")


def figure(pose, M, **kw):
    obs = mannequin.figure(pose, **kw)
    for o in obs:
        materials.assign(o, "mannequin")
        kit.transform(o, M)
        o["figure"] = True
    return obs


def wire_material():
    m, nt, b = materials.principled("wire_clay")
    w, mx, e = nt.nodes.new("ShaderNodeWireframe"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeEmission")
    w.use_pixel_size, w.inputs[0].default_value = True, .55
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.42, .44, .46, 1), .7
    e.inputs["Color"].default_value = (.012, .016, .02, 1)
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    nt.links.new(w.outputs[0], mx.inputs[0]), nt.links.new(b.outputs[0], mx.inputs[1]), nt.links.new(e.outputs[0], mx.inputs[2]), nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return m


def bring(key, config, at, scheme, pose=None):
    """Append another built asset, posed and textured, at a place on the ground."""
    before = set(bpy.data.objects)
    with bpy.data.libraries.load(str(paths.work_blend(key))) as (src, dst):
        dst.objects = src.objects
    new = [o for o in dst.objects if o]
    for o in new:
        bpy.context.scene.collection.objects.link(o)
    mod = importlib.import_module(key)
    m = mod.spec()
    arm = next((o for o in new if o.type == "ARMATURE"), None)
    meshes = [o for o in new if o.type == "MESH"]
    on = set(m.configs[config]["modules"]) if config else (set(next(iter(m.configs.values()))["modules"]) if m.configs else set(m.modules))
    for o in meshes:
        if bool(o["fx"]) or o["module"] and o["module"] not in on:
            bpy.data.objects.remove(o)
    meshes = [o for o in new if o.name and o.type == "MESH"] if False else [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    textured.apply(meshes, key, scheme)
    if arm:
        rig.pose(arm, m, {**getattr(mod, "PARKED", {}), **(pose or {})})
    bpy.context.view_layer.update()
    M = place(at)
    for o in [o for o in bpy.data.objects if o not in before and o.parent is None]:
        o.matrix_world = M @ o.matrix_world
    return [o for o in bpy.data.objects if o not in before], m, arm


def loads(m, items, scheme):
    """Air cargo modules at attachment points or places: [(module, socket name or (x, y, z, yaw))]."""
    before = set(bpy.data.objects)
    with bpy.data.libraries.load(str(paths.work_blend("cargo"))) as (src, dst):
        dst.objects = src.objects
    cm = importlib.import_module("cargo").spec()
    new = [o for o in bpy.data.objects if o not in before]
    for n, at in items:
        M = (m.socket_matrix(at) if isinstance(at, str) else place(at)) @ cm.socket_matrix(cm.modules[n]["socket"]).inverted()
        for o in new:
            if o.type == "MESH" and o["module"] == n:
                c = o.copy()
                bpy.context.scene.collection.objects.link(c)
                c.parent, c.matrix_world = None, M @ o.matrix_world
                c.hide_render = False
                for md in [x for x in c.modifiers if x.type == "ARMATURE"]:
                    c.modifiers.remove(md)
                textured.apply([c], "cargo", scheme)
    for o in new:
        bpy.data.objects.remove(o)


def setup(key, s, scheme, textures=True):
    bpy.ops.wm.open_mainfile(filepath=str(paths.work_blend(key)))
    mod = importlib.import_module(key)
    m, arm = mod.spec(), bpy.data.objects.get("Armature")
    objs = [x for x in bpy.data.objects if x.type == "MESH"]
    scheme = s.get("scheme", scheme)
    if s.get("wire"):
        w = wire_material()
        for o in objs:
            if o["set"] not in ("glass", "fx"):
                o.data.materials.clear()
                o.data.materials.append(w)
                o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons))
    elif textures:
        textured.apply(objs, key, scheme)
    g = render.world()
    render.show(m, s.get("config"))
    for o in objs:
        if o.get("part") and any(fnmatch.fnmatch(o["part"], p) for p in s.get("hide", [])):
            o.hide_render = True
        if s.get("blur") and o["fx"]:
            o.hide_render = False
        if s.get("only") and not o.hide_render and not any(fnmatch.fnmatch(o["part"], p) or fnmatch.fnmatch(o["module"] or "", p) for p in s["only"]):
            o.hide_render = True
    pose = dict(getattr(mod, "PARKED", {}))
    pose.update(s.get("pose", {}))
    if s.get("clip"):
        n, t = s["clip"]
        pose = {**m.clips[n]["fn"](float(t)), **s.get("pose", {})}
    if arm:
        rig.pose(arm, m, pose)
        bpy.context.view_layer.update()
    for o in objs:
        for p, v in s.get("explode", {}).items():
            if fnmatch.fnmatch(o["part"], p) or fnmatch.fnmatch(o["module"] or "-", p):
                o.location = Vector(o.location) + Vector(v)
                break
    for at, ps, *rest in s.get("figures", []):
        if isinstance(at, str):
            b, M = m.sockets[at]["parent"], m.socket_matrix(at)
            if arm and b in arm.pose.bones:
                M = arm.pose.bones[b].matrix @ arm.data.bones[b].matrix_local.inverted() @ M
        else:
            M = place(at)
        figure(ps, M, **(rest[0] if rest else {}))
    for k, cfg, at, *rest in s.get("extra", []):
        bring(k, cfg, at, scheme, rest[0] if rest else None)
    if s.get("cargo"):
        loads(m, s["cargo"], scheme)
    g.hide_render = s.get("ground") is False
    bpy.context.scene.world.node_tree.nodes["sun_turn"].inputs["Rotation"].default_value[2] = math.radians(s.get("sun", 200))
    bpy.context.scene.view_settings.exposure = s.get("exposure", .45)
    for p in s.get("lamps", []):                    # work lights for dark interiors: (x, y, z, watts, size); a sixth value turns it to shine forward ("fwd") or upwards (1)
        l = bpy.data.lights.new("work", "AREA")
        l.energy, l.size = p[3], p[4]
        ob = bpy.data.objects.new("work", l)
        ob.location, ob.visible_camera = p[:3], False
        ob.rotation_euler = (0, -math.pi / 2, 0) if p[5:] == ("fwd",) else (math.pi if len(p) > 5 else 0, 0, 0)
        bpy.context.scene.collection.objects.link(ob)
    return m, arm


def main(key, names, *opts):
    import shots
    o = dict(x.split("=", 1) for x in opts)
    out = Path(o["out"]) if "out" in o else paths.CACHE / "showcase" if o.get("draft") else (paths.SHARED / "PreviewGallery" / "renders" if key == "compare" else paths.ROOT / paths.FOLDER[key] / "Renders")
    out.mkdir(parents=True, exist_ok=True)
    pre = "" if key == "compare" else paths.NAME[key] + "_"
    if names == "turntable":
        return turntable(key, shots.TURN[key], out, pre, o)
    table = shots.SHOTS[key]
    W, S = int(o.get("width", 960 if o.get("draft") else 2560)), int(o.get("samples", 20 if o.get("draft") else 64))
    for n in (table if names == "all" else names.split(",")):
        t, s = time.time(), table[n]
        setup(s.get("asset", key), s, o.get("scheme", "OliveDrab"), not o.get("plain"))
        render.camera(s["cam"], s["at"], s.get("mm", 50), s.get("ortho"))
        h = int(W * s.get("aspect", 9 / 16))
        render.quality(W, S, h)
        sc = bpy.context.scene
        sc.render.image_settings.file_format, sc.render.image_settings.quality = "JPEG", 93
        sc.render.filepath = str(out / f"{pre}{n}.jpg")
        with paths.slot("render", 2):
            bpy.ops.render.render(write_still=True)
        print(f"shot {key} {n}: {time.time() - t:.0f} s", flush=True)


def turntable(key, s, out, pre, o):
    n, W = int(o.get("frames", 120)), int(o.get("width", 960))
    setup(key, s, o.get("scheme", "OliveDrab"))
    render.quality(W, int(o.get("samples", 14)))
    tmp = paths.CACHE / f"turn_{key}"
    tmp.mkdir(exist_ok=True)
    sc, c = bpy.context.scene, Vector(s["at"])
    sc.render.use_persistent_data = True            # only the camera moves: keep the scene loaded between frames
    a, b = map(int, o.get("part", f"0:{n}").split(":"))
    for f in range(a, b):
        t = math.tau * f / n + math.radians(40)
        render.camera(c + Vector((math.cos(t) * s["r"], math.sin(t) * s["r"], s["h"])), c, s.get("mm", 50), None)
        sc.render.image_settings.file_format, sc.render.image_settings.quality = "JPEG", 95
        sc.render.filepath = str(tmp / f"{f:04d}.jpg")
        k = time.time()
        with paths.slot("render", 2):
            bpy.ops.render.render(write_still=True)
        print(f"frame {key} {f}: {time.time() - k:.1f} s", flush=True)
    if len(list(tmp.glob("*.jpg"))) >= n:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(o.get("fps", 15)), "-i", str(tmp / "%04d.jpg"), "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out / f"{pre}Turntable.mp4")], check=True)
        print("turntable", key, flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
