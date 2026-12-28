#!/usr/bin/env python3
"""Render review images of a built .blend with Cycles.

    python render.py path/to/uh60m.blend out_folder [view,view,...] [width] [samples]
"""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

from common import materials, rig  # noqa: E402
from common.spec import Aircraft  # noqa: E402

# name: (camera position, target, focal mm or None, ortho width). Views in LIT_RIGHT turn the sun to the right side.
VIEWS = {
    "hero": ((13.5, 9.0, 2.6), (-1.1, 0, 1.95), 62, None),
    "rear": ((-19.0, -10.5, 4.6), (-3.2, 0, 2.05), 70, None),
    "nose": ((9.6, 3.4, 1.9), (2.6, .15, 1.55), 70, None),
    "rotor": ((3.6, 3.9, 4.9), (-.15, 0, 3.25), 60, None),
    "tail": ((-13.6, -4.6, 4.0), (-9.7, -.1, 2.75), 60, None),
    "gear": ((4.6, 4.6, 1.2), (1.5, 1.1, .85), 70, None),
    "engine": ((3.2, 5.6, 3.4), (-1.0, .7, 2.35), 62, None),
    "aft_deck": ((-7.4, 5.0, 4.0), (-2.2, .4, 2.3), 62, None),
    "inlet": ((3.4, 2.9, 2.75), (.45, .98, 2.5), 70, None),
    "moving": ((10.5, 11.5, 4.2), (-1.9, 0, 2.0), 52, None),
    "linkage": ((2.9, 3.0, 4.2), (-.05, 0, 3.2), 70, None),
    "side": ((-1.0, 40, 2.3), (-1.0, 0, 2.3), None, 21.5),
    "side_r": ((-1.0, -40, 2.3), (-1.0, 0, 2.3), None, 21.5),
    "front": ((40, 0, 2.3), (0, 0, 2.3), None, 9.0),
    "top": ((-1.0, 0, 40), (-1.0, 0, 0), None, 21.5),
}
# Apache views that differ from the ones above.
AH64_VIEWS = {
    "hero": ((14.6, 9.4, 3.0), (-1.0, 0, 2.2), 62, None),
    "rear": ((-19.0, -10.5, 4.8), (-3.0, 0, 2.35), 58, None),
    "nose": ((9.4, 3.6, 2.2), (3.1, .1, 1.65), 78, None),
    "sensors": ((8.4, 2.3, 2.3), (4.5, 0, 1.75), 110, None),
    "gun": ((6.6, 4.2, 1.0), (2.5, .1, .95), 80, None),
    "rotor": ((3.4, 3.7, 4.9), (0, 0, 3.55), 56, None),
    "linkage": ((2.6, 2.7, 4.1), (0, 0, 3.45), 75, None),
    "tail": ((-4.6, 6.2, 3.3), (-8.9, .2, 2.35), 62, None),
    "canopy": ((6.2, 5.6, 3.1), (2.3, .2, 2.2), 85, None),
    "stores": ((5.0, 6.2, 1.5), (-.1, 1.7, 1.35), 74, None),
    "engine": ((3.6, 5.4, 3.5), (-.6, .7, 2.4), 62, None),
    "aft_deck": ((-7.2, 4.6, 4.0), (-1.9, .4, 2.3), 62, None),
    "gear": ((4.6, 4.6, 1.1), (1.5, .8, .75), 70, None),
    "moving": ((14.6, 9.4, 3.0), (-.8, 0, 2.35), 58, None),
}

# The "moving" view poses every kind of moving part at once: doors open, coned and pitched rotor, tilted swashplate,
# stabilator down, tail wheel turned.
DEMO = {"main_rotor_spin": 38, "tail_rotor_spin": 25, "cabin_door": 1.6, "stabilator": 38, "swash_pitch": 5, "swash_heave": .045, "gear_tail_swivel": 50,
        "gun_yaw": 40, "gun_pitch": -18, "tads_yaw": 40, "tads_pitch": -12, "pnvs_yaw": 25, "tail_teeter_a": 5, "tail_teeter_b": -5}
DEMO.update({f"main_blade_{i}_flap": 6 for i in range(1, 5)})
PARKED = {"main_rotor_spin": 38, "tail_rotor_spin": 25} | {f"main_blade_{i}_flap": -2.2 for i in range(1, 5)}   # slight blade droop
LIT_RIGHT = {"rear", "tail", "side_r"}


def world(ground=True):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("sky")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(HERE / "assets" / "preview_sky.hdr"))
    mp, co = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeTexCoord")
    mp.name = "sun_turn"
    nt.links.new(co.outputs["Generated"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.9
    if ground:
        bpy.ops.mesh.primitive_plane_add(size=400)
        g = bpy.context.object
        g.name = "preview_ground"
        m, nt, b = materials._principled("preview_concrete")
        co, n, r = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeValToRGB")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = .5, 12
        r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = (.13, .125, .115, 1), (.24, .23, .21, 1)
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .35, .65
        nt.links.new(co.outputs["Object"], n.inputs["Vector"])
        nt.links.new(n.outputs["Fac"], r.inputs["Fac"])
        nt.links.new(r.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = .85
        g.data.materials.append(m)
        return g


def camera(view):
    pos, tgt, mm, ortho = VIEWS[view]
    cam = bpy.data.objects.get("preview_cam") or bpy.data.objects.new("preview_cam", bpy.data.cameras.new("preview_cam"))
    if cam.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(cam)
    cam.location = pos
    d = Vector(tgt) - Vector(pos)
    q = d.to_track_quat("-Z", "Y") if abs(d.normalized().z) < .99 else __import__("mathutils").Euler((0, 0, math.pi)).to_quaternion()
    cam.rotation_mode, cam.rotation_quaternion = "QUATERNION", q
    cam.data.type = "ORTHO" if ortho else "PERSP"
    cam.data.clip_end = 1000
    if ortho:
        cam.data.ortho_scale = ortho
    else:
        cam.data.lens = mm
    bpy.context.scene.camera = cam


def main(blend, out, views="hero,rear,side,front", width="1280", samples="40"):
    bpy.ops.wm.open_mainfile(filepath=str(Path(blend).resolve()))
    key = Path(blend).stem.removesuffix("_textured")
    ac = Aircraft(key)
    if key == "ah64e":
        VIEWS.update(AH64_VIEWS)
        LIT_RIGHT.difference_update({"tail", "aft_deck", "linkage", "nose"})
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    g = world()
    w, t = Vector(ac.head("wheel_main_l")), Vector(ac.head("wheel_tail"))
    slope = math.atan2((t.z - ac.dim("tail_wheel_radius")) - (w.z - ac.dim("main_wheel_radius")), w.x - t.x)
    g.rotation_euler = (0, slope, 0)
    g.location = (0, 0, w.x * math.tan(slope))
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CPU", int(samples), True
    sc.cycles.denoiser, sc.cycles.denoising_input_passes, sc.cycles.denoising_prefilter = "OPENIMAGEDENOISE", "RGB_ALBEDO_NORMAL", "ACCURATE"
    sc.cycles.max_bounces, sc.cycles.transparent_max_bounces = 8, 12
    sc.render.resolution_x, sc.render.resolution_y = int(width), int(int(width) * 9 / 16)
    sc.render.use_persistent_data = True
    sc.view_settings.view_transform, sc.view_settings.look, sc.view_settings.exposure = "AgX", "AgX - Medium High Contrast", 0.35
    Path(out).mkdir(parents=True, exist_ok=True)
    for v in views.split(","):
        camera(v)
        rig.reset(arm)
        for channel, value in (DEMO if v in ("moving", "linkage") else PARKED).items():
            rig.drive(arm, ac, channel, value)
        rig.solve_links(arm, ac)
        g.hide_render = v == "top"
        sc.world.node_tree.nodes["sun_turn"].inputs["Rotation"].default_value = (0, 0, math.radians(90 if v in LIT_RIGHT else 200))
        sc.render.filepath = str(Path(out).resolve() / f"{key}_{v}.png")
        bpy.ops.render.render(write_still=True)
        print("rendered", sc.render.filepath)


if __name__ == "__main__":
    main(*(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]))
