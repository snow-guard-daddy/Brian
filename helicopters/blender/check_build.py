#!/usr/bin/env python3
"""Check a built .blend against shared/helo_spec.json.

    python check_build.py path/to/uh60m.blend            run every group, in parallel
    python check_build.py path/to/uh60m.blend rig        run one group: rig, size, motion, uv, export
"""
import math
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
GROUPS = ("rig", "size", "motion", "uv", "export")
results = []
# Where to probe each airframe: intake ray (y, z), the x it must pass, tail joint stations, and the parts that differ.
SITE = {
    "uh60m": {"intake": (1.0, 2.69), "past": .5, "lip": .60, "joints": ((-3.70, -3.60), (-8.00, -7.90)), "joint_z": 1.15, "aftmost": "tail_pylon", "width": ("fuselage", (-1.47, -1.23), (1.20, 1.50), "fuselage_width"), "mirror": ("engine_cowl", "cabin_door", "gear_main", "exhaust")},
    # The Apache's engine nose gearbox fills the middle of the inlet, so its ray runs beside it.
    "ah64e": {"intake": (1.205, 2.34), "past": -.50, "lip": -.35, "joints": ((-3.50, -3.40), (-7.85, -7.55)), "joint_z": 1.00, "aftmost": "fin", "width": ("avionics_bay_l", (1.5, 3.0), (1.1, 1.6), "avionics_bay_width_e"), "mirror": ("engine_cowl", "engine_inlet", "exhaust", "avionics_bay", "stub_wing", "gear_main")},
}


def ok(cond, name, detail=""):
    results.append(bool(cond))
    print(f"  {'pass' if cond else 'FAIL'}  {name}{'  ' + str(detail) if detail else ''}")


def near(got, want, tol, name):
    ok(abs(got - want) <= tol, name, f"model {got:.3f}, spec {want:.3f}, tolerance {tol}")


def load(blend):
    import bpy
    from common.spec import Aircraft
    bpy.ops.wm.open_mainfile(filepath=str(Path(blend).resolve()))
    ac = Aircraft(Path(blend).stem)
    return bpy, ac, next(o for o in bpy.data.objects if o.type == "ARMATURE"), {o.name: o for o in bpy.data.objects if o.type == "MESH"}


def verts(ob):
    import numpy as np
    v = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", v)
    return v.reshape(-1, 3)


def rig(blend):
    import numpy as np
    bpy, ac, arm, me = load(blend)
    from mathutils import Vector   # only importable once bpy is loaded
    from common.rig import bone_axes
    ok(set(me) == set(ac.parts), "every spec part exists, nothing extra", f"{len(me)} parts")
    bones = arm.data.bones
    ok({b.name for b in bones} == set(ac.bones), "every spec bone exists, nothing extra", f"{len(bones)} bones")
    ok(all((b.parent.name if b.parent else None) == ac.bones[b.name]["parent"] for b in bones), "bone parents match")
    ok(max((Vector(ac.head(b.name)) - b.head_local).length for b in bones) < 1e-4, "bone positions match")
    heads = {n: b["head"] for n, b in ac.bones.items()}
    ok(min(b.matrix_local.to_3x3().col[1].dot(bone_axes(ac.bones[b.name], heads)[0]) for b in bones) > 0.99999, "bone local Y is the motion axis")
    bad = []
    for n, o in me.items():
        want = ac.parts[n]["bone"]
        if want == "root":
            continue
        gi = {g.index: g.name for g in o.vertex_groups}
        if any(len(v.groups) != 1 or gi[v.groups[0].group] != want or abs(v.groups[0].weight - 1) > 1e-6 for v in o.data.vertices):
            bad.append(n)
    ok(not bad, "moving parts weighted 100% to their spec bone", bad)
    ok(all(o.matrix_world.is_identity for o in me.values()), "all transforms applied")
    ok(all(o.data.materials and o.data.materials[0] for o in me.values()) and not [o.name for o in me.values() if o.data.materials.find(ac.parts[o.name]["material"]) < 0], "spec material on every part")
    ok(all(abs(o[f"heat_{s}"] - ac.parts[n]["heat"][s]) < 1e-6 for n, o in me.items() for s in ("off", "idle", "flight")), "heat values match")
    deg = {n: k for n, o in me.items() if (k := sum(p.area < 1e-10 for p in o.data.polygons))}
    ok(sum(deg.values()) < 0.002 * sum(len(o.data.polygons) for o in me.values()), "under 0.2% zero-area faces", sum(deg.values()))
    ok(all(np.isfinite(verts(o)).all() for o in me.values()), "no invalid vertices")
    # Intake bore must be open: a ray down the engine axis should reach well inside before hitting anything but the spinner
    dg, site = bpy.context.evaluated_depsgraph_get(), SITE[Path(blend).stem]
    for side, s in (("l", 1), ("r", -1)):
        hit = bpy.context.scene.ray_cast(dg, Vector((3, s * site["intake"][0], site["intake"][1])), Vector((-1, 0, 0)))
        ok(hit[0] and hit[1].x < site["past"], f"engine intake {side} is open", f"first surface at x {hit[1].x:.2f}, lip at {site['lip']:.2f}")
    # A part is buried if no sampled face can see the sky along its own normal
    buried = []
    for n, o in me.items():
        if ac.parts[n]["render"] in ("fx", "glass") or ac.parts[n].get("optional") or n.endswith(("interior", "crew")):
            continue
        ps = o.data.polygons
        seen = sum(not bpy.context.scene.ray_cast(dg, Vector(p.center) + p.normal * .002, p.normal)[0] for p in (ps[i] for i in range(0, len(ps), max(1, len(ps) // 400))))
        if seen < 8:
            buried.append(n)
    ok(not buried, "no part is hidden inside another", buried)
    off = {}
    for n, l in ac.lights.items():   # each spec light needs a lens of its colour on a part of the same bone
        lens = "lens_" + l["color"].split("_")[0]
        d = [(Vector(p.center) - Vector(l["pos"])).length for m, o in me.items() if ac.parts[m]["bone"] == l["bone"] and (i := o.data.materials.find(lens)) >= 0 for p in o.data.polygons if p.material_index == i]
        if not d or min(d) > .06:
            off[n] = round(min(d), 2) if d else "no lens"
    ok(not off, "every spec light sits on a lens of its colour", off)
    leaks = [x for x in np.concatenate([np.arange(*j, .001) for j in site["joints"]]) if not bpy.context.scene.ray_cast(dg, Vector((x, 5, site["joint_z"])), Vector((0, -1, 0)))[0]]
    ok(not leaks, "no daylight through the tail joints", f"{len(leaks)} open rays" if leaks else "")
    count = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
    tri = {n: count(o) for n, o in me.items()}
    print(f"  info  triangles {sum(tri.values()):,}; largest: " + ", ".join(f"{n} {t:,}" for n, t in sorted(tri.items(), key=lambda i: -i[1])[:6]))


def size(blend):
    import numpy as np
    bpy, ac, arm, me = load(blend)
    P = lambda n: verts(me[ac.raw["part_prefix"] + n])
    d, site = ac.dim, SITE[Path(blend).stem]

    def radius(part, pitch_bone, hub):   # measured along the span, which is how rotor diameter is published
        return ((P(part) - np.array(ac.head(hub))) @ np.array(ac.axis(pitch_bone))).max()
    near(2 * radius("main_blade_1", "main_blade_1_pitch", "main_rotor_hub"), d("main_rotor_diameter"), .02, "main rotor diameter")
    near(2 * radius("tail_blade_1", "tail_blade_1", "tail_rotor_hub"), d("tail_rotor_diameter"), .02, "tail rotor diameter")
    b = P("main_blade_1")
    mid = b[np.abs(np.abs(b[:, 0]) - .45 * d("main_rotor_diameter") / 2) < .12]
    near(math.hypot(np.ptp(mid[:, 1]), np.ptp(mid[:, 2])), d("main_rotor_chord"), .02, "main blade chord")
    f = P("fuselage")
    nose = max(o[:, 0].max() for o in (f, *(P(n) for n in ("tads_sensor",) if ac.raw["part_prefix"] + n in me)))
    near(nose, d("nose_x"), .06, "nose station")
    part, (x0, x1), (z0, z1), key = site["width"]
    w = P(part)
    w = w[(w[:, 0] > x0) & (w[:, 0] < x1) & (w[:, 2] > z0) & (w[:, 2] < z1)]
    near(np.ptp(w[:, 1]) if part == "fuselage" else 2 * np.percentile(w[:, 1], 80), d(key), .06, key.replace("_", " "))
    s = P("stabilator")
    near(np.ptp(s[:, 1]), d("stabilator_span"), .01, "stabilator span")
    mw, tw = P("wheel_main_l"), P("wheel_tail")
    near(mw[:, 2].min(), 0, .005, "main wheels touch the ground datum")
    near(mw[:, 0].mean() - tw[:, 0].mean(), d("wheelbase"), .03, "wheelbase")
    near(P("wheel_main_l")[:, 1].mean() - P("wheel_main_r")[:, 1].mean(), d("wheel_track"), .03, "wheel track")
    tip = np.array(ac.head("tail_rotor_hub"))
    ground = (tw[:, 2].min() - mw[:, 2].min()) / (mw[:, 0].mean() - tw[:, 0].mean()) * (mw[:, 0].mean() - tip[0])   # published heights are above the sloped static ground line
    near(tip[2] - ground + d("tail_rotor_diameter") / 2 * math.cos(math.radians(d("tail_rotor_cant"))), d("tail_rotor_tip_height"), .03, "tail rotor tip height")
    near(nose - P(site["aftmost"])[:, 0].min(), d("fuselage_length"), .10, "fuselage length")
    if ac.raw["part_prefix"] == "ah64_":
        near(np.ptp(np.concatenate([P("stub_wing_l"), P("stub_wing_r")])[:, 1]), d("wing_span"), .05, "wing span")
        near(np.ptp(np.concatenate([P("engine_cowl_l"), P("engine_cowl_r")])[:, 1]), d("nacelle_width"), .05, "width across the nacelles")
        near(P("air_data_sensor")[:, 2].max(), d("height_without_radome"), .03, "height without the radar")
        near(P("longbow_radome")[:, 2].max(), d("height_with_radome"), .03, "height with the radar")
        near(np.ptp(P("longbow_radome")[:, 0]), d("radome_diameter"), .03, "radar dome diameter")
        for i, y in enumerate(d("pylon_y"), 1):
            near(P(f"pylon_{i}")[:, 1].mean(), y, .02, f"pylon {i} station")
    for a in site["mirror"]:
        l, r = P(a + "_l"), P(a + "_r")
        ok(np.allclose([l[:, 0].min(), l[:, 1].max(), l[:, 2].max()], [r[:, 0].min(), -r[:, 1].min(), r[:, 2].max()], atol=.003), f"{a} left and right mirror each other")


def motion(blend):
    import numpy as np
    bpy, ac, arm, me = load(blend)
    from mathutils import Vector
    from common import rig as R
    pre = ac.raw["part_prefix"]

    def move(channel, value, part, pick):
        """Displacement of the vertex that maximises pick(co) in a part."""
        R.reset(arm)
        o = me[pre + part]
        o.hide_viewport = False
        v = verts(o)
        i = int(np.argmax(pick(v)))
        R.drive(arm, ac, channel, value)
        bpy.context.view_layer.update()
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        return Vector(e.data.vertices[i].co) - Vector(v[i])
    aft, fwd = (lambda v: -v[:, 0]), (lambda v: v[:, 0])
    m = move("main_blade_1_flap", 5, "main_blade_1", aft)
    ok(m.z > .5, "blade flap raises the tip", f"{m.z:+.2f} m")
    m = move("main_blade_1_pitch", 5, "main_blade_1", lambda v: -v[:, 1])   # over the tail, the leading edge faces right
    ok(m.z > .005, "blade pitch raises the leading edge", f"{m.z:+.3f} m")
    m = move("main_blade_1_lag", 5, "main_blade_1", aft)
    ok(m.y > .3, "blade lag moves the tip against rotation", f"{m.y:+.2f} m")
    m = move("main_rotor_spin", 5, "main_blade_1", aft)
    ok(m.y < -.3, "main rotor turns counter-clockwise from above", f"{m.y:+.2f} m")
    m = move("stabilator", 20, "stabilator", aft)
    ok(m.z < -.1, "stabilator trailing edge goes down", f"{m.z:+.2f} m")
    for side in "lr":
        m = move("gear_main_compress", 10, f"wheel_main_{side}", lambda v: v[:, 2])
        ok(m.z > .1, f"main gear {side} compression lifts the wheel", f"{m.z:+.2f} m")
        if pre != "uh60_":
            continue
        m = move("cabin_door", 1.6, f"cabin_door_{side}", fwd)
        ok(m.x < -1.55 and abs(m.y) < .01, f"cabin door {side} slides aft", f"{m.x:+.2f} m")
        m = move("cabin_door", 1.6, f"cabin_door_glass_{side}", fwd)
        ok(m.x < -1.55, f"cabin door glass {side} follows its door", f"{m.x:+.2f} m")
    if pre == "ah64_":
        turrets(bpy, ac, arm, me, move, R)
    m = move("gear_tail_compress", 10, "wheel_tail", lambda v: v[:, 2])
    ok(m.z > .05, "tail gear compression lifts the wheel", f"{m.z:+.2f} m")
    m = move("swash_pitch", 10, "swashplate_rotating", fwd)
    ok(m.z < -.02, "swashplate tilts forward", f"{m.z:+.3f} m")
    m = move("swash_roll", 8, "swashplate_rotating", lambda v: -v[:, 1])
    ok(m.z < -.02, "swashplate tilts right", f"{m.z:+.3f} m")
    m = move("swash_heave", .05, "swashplate_fixed", fwd)
    ok(m.z > .045, "swashplate rises", f"{m.z:+.3f} m")
    m = move("main_rotor_spin", 90, "swashplate_rotating", fwd)
    ok(m.length > .2, "rotating swashplate turns with the rotor", f"{m.length:.2f} m")
    # Blade pitch and swashplate must stay joined by the pitch links through the control range. Measured on the
    # deformed meshes: the distance from each joint to the nearest link vertex must not grow from the rest pose.
    ids = range(1, ac.dim("main_rotor_blades") + 1)
    link_ob = {i: me[f"{pre}main_pitch_link_{i}"] for i in ids}
    horn0 = {i: Vector(ac.bones[f"main_pitch_link_{i}"]["aim_point"]) for i in ids}

    def reach():
        dg, out = bpy.context.evaluated_depsgraph_get(), []
        for i in ids:
            pb, ln = arm.pose.bones[f"main_blade_{i}_pitch"], arm.pose.bones[f"main_pitch_link_{i}"]
            horn = pb.matrix @ (pb.bone.matrix_local.inverted() @ horn0[i])
            v = verts(link_ob[i].evaluated_get(dg))
            out += [np.linalg.norm(v - np.array(q), axis=1).min() for q in (horn, ln.head)]
        return np.array(out)
    R.reset(arm)
    bpy.context.view_layer.update()
    rest, worst, seen = reach(), 0, []
    ok(rest.max() < .03, "pitch links touch both joints at rest", f"nearest mesh point {rest.max() * 1000:.0f} mm from the joint centre")
    for spin in (0, 40, 75):
        for pose in ({}, {"swash_heave": .045}, {"swash_heave": -.02}, {"swash_heave": .03, "swash_pitch": 6}, {"swash_heave": .03, "swash_roll": -6}):
            R.reset(arm)
            for ch, val in {"main_rotor_spin": spin, **{f"main_blade_{i}_flap": 4 for i in ids}, **pose}.items():
                R.drive(arm, ac, ch, val)
            seen.append((pose, R.solve_links(arm, ac)))
            worst = max(worst, np.abs(reach() - rest).max())
    ok(worst < .002, "pitch links stay attached at both ends through the control range", f"worst drift {worst * 1000:.2f} mm")
    up, tilt = seen[1][1][1] - seen[0][1][1], list(seen[3][1].values())
    ok(up > 5, "raising the swashplate raises every blade's pitch", f"{up:+.1f} deg for 45 mm")
    ok(max(tilt) - min(tilt) > 5, "tilting the swashplate gives cyclic pitch", f"{min(tilt):.1f} to {max(tilt):.1f} deg")
    # Clearances from the static envelope with the blades drooped on their stops
    R.reset(arm)
    R.drive(arm, ac, "main_blade_1_flap", ac.bones["main_blade_1_flap"]["dofs"][0]["min"])
    bpy.context.view_layer.update()
    e = me[pre + "main_blade_1"].evaluated_get(bpy.context.evaluated_depsgraph_get())
    v = verts(e)
    over = v[v[:, 0] < -4.2]
    body = np.concatenate([verts(me[pre + n]) for n in ("tail_boom", "transmission_fairing", "intermediate_gearbox") if pre + n in me])
    body = body[np.abs(body[:, 1]) < .5]
    gap = min((over[np.abs(over[:, 0] - x) < .3][:, 2].min() - body[np.abs(body[:, 0] - x) < .3][:, 2].max()) for x in np.arange(max(-7.6, .1 - ac.dim("main_rotor_diameter") / 2), -4.4, .4))
    ok(gap > .25, "drooped blade clears the tail boom", f"{gap:.2f} m")
    tr = np.array(ac.head("tail_rotor_hub"))
    ok(abs(tr[0]) - ac.dim("tail_rotor_diameter") / 2 - ac.dim("main_rotor_diameter") / 2 > 0, "main and tail rotor discs do not overlap", f"{abs(tr[0]) - ac.dim('tail_rotor_diameter') / 2 - ac.dim('main_rotor_diameter') / 2:.3f} m")


def turrets(bpy, ac, arm, me, move, R):
    """Apache gun and sensors: right directions, and nothing passes through its neighbours over the full sweep."""
    from mathutils.bvhtree import BVHTree
    fwd = lambda v: v[:, 0]
    for part, yaw, pitch in (("gun_m230", "gun_yaw", "gun_pitch"), ("tads_sensor", "tads_yaw", "tads_pitch"), ("pnvs_sensor", "pnvs_yaw", "pnvs_pitch")):
        ok(move(yaw, 20, part, fwd).y > .02, f"{part}: positive yaw turns left")
        ok(move(pitch, 10, part, fwd).z > .01, f"{part}: positive pitch looks up")
    for part in ("tads_glass", "pnvs_glass"):
        ok(move(part[:4] + "_yaw", 20, part, fwd).y > .02, f"{part} follows its sensor")

    def tree(name):
        e = me["ah64_" + name].evaluated_get(bpy.context.evaluated_depsgraph_get())
        return BVHTree.FromPolygons([v.co for v in e.data.vertices], [p.vertices for p in e.data.polygons])
    # Moving part, its channels, and the parts it must never touch. The turret drum is checked in yaw only: pitch does not move it.
    sweeps = (("tads_turret", ("tads_yaw", "tads_pitch"), (0, 40, 80, 120), (0,), ("fuselage",)),
              ("gun_m230", ("gun_yaw", "gun_pitch"), (0, 40, 86), (-60, -30, 0, 11), ("fuselage", "avionics_bay_l", "avionics_bay_r", "gear_main_l", "gear_main_r", "wheel_main_l", "wheel_main_r")),
              ("tads_sensor", ("tads_yaw", "tads_pitch"), (0, 40, 80, 120), (-60, -30, 0, 30), ("fuselage", "pnvs_turret", "pnvs_sensor")),
              ("pnvs_sensor", ("pnvs_yaw", "pnvs_pitch"), (0, 45, 90), (-45, 0, 20), ("fuselage", "tads_sensor")))
    for part, (cy, cp), yaws, pitches, others in sweeps:
        R.reset(arm)
        bpy.context.view_layer.update()
        fixed, hits, top = {n: tree(n) for n in others}, [], 0
        for y in sorted({s * y for y in yaws for s in (1, -1)}):
            for p in pitches:
                R.reset(arm)
                R.drive(arm, ac, cy, y)
                R.drive(arm, ac, cp, p)
                bpy.context.view_layer.update()
                t = tree(part)
                hits += [(n, y, p) for n, f in fixed.items() if t.overlap(f)]
                top = max(top, max(v.co.z for v in me["ah64_" + part].evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices))
        ok(not hits, f"{part} clears its neighbours over the full sweep", hits[:8])
        if part == "gun_m230":
            ok(top < ac.head("gun_yaw")[2] + .035, "gun receiver stays below its mounting ring", f"highest point {top:.3f} m")


def _slot(ob, name):
    """Per loop-triangle mask of faces using a material."""
    i = ob.data.materials.find(name)
    import numpy as np
    m = np.empty(len(ob.data.loop_triangles), int)
    ob.data.loop_triangles.foreach_get("material_index", m)
    return m == i


def uv(blend):
    import numpy as np
    from PIL import Image, ImageDraw
    bpy, ac, arm, me = load(blend)
    sets = {}
    for o in me.values():
        o.data.calc_loop_triangles()
        n = len(o.data.loop_triangles)
        li, vi = np.empty(n * 3, int), np.empty(n * 3, int)
        o.data.loop_triangles.foreach_get("loops", li)
        o.data.loop_triangles.foreach_get("vertices", vi)
        co = np.empty(len(o.data.loops) * 2)
        o.data.uv_layers[0].data.foreach_get("uv", co)
        sets.setdefault(o["texture_set"], []).append((o.name, co.reshape(-1, 2)[li].reshape(-1, 3, 2), verts(o)[vi].reshape(-1, 3, 3)))
    for s, items in sorted(sets.items()):
        u, p = np.concatenate([i[1] for i in items]), np.concatenate([i[2] for i in items])
        a, b = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]
        au = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / 2
        ap = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / 2
        ok(u.min() > -1e-4 and u.max() < 1.0001, f"{s}: UVs inside the tile")
        if s == "hull":   # inner walls are deliberately lower density
            hid = np.concatenate([_slot(me[i[0]], "interior_dark") for i in items])
            au_v, ap_v = au[~hid], ap[~hid]
        else:
            au_v, ap_v = au, ap
        big = ap_v > 1e-5
        den = np.sqrt(au_v[big] / ap_v[big]) * 4096
        med = np.median(den)
        inside = ap_v[big][(den > med * .7) & (den < med * 1.43)].sum() / ap_v[big].sum()
        ok(inside > .90, f"{s}: texel density consistent", f"{med:.0f} px/m at 4K, {inside:.0%} of the area within 1.4x")
        if s not in ("fx", "glass", "interior"):
            ok(med > 350, f"{s}: sharp enough for a close third-person camera", f"{med:.0f} px/m, minimum 350")
        n = 2048
        seen = np.zeros((n, n), bool)
        for _, t, _p in items:
            im = Image.new("L", (n, n))
            d = ImageDraw.Draw(im)
            for q in t * n:
                d.polygon([tuple(x) for x in q], fill=1)
            seen |= np.array(im, bool)
        self_ov = au.sum() * n * n / seen.sum()
        ok(self_ov < 1.03, f"{s}: no stacked UVs", f"{seen.mean():.0%} of the tile painted, {au.sum():.0%} used")


def export(blend):
    """Trial exports: names, skin and size must survive glTF and FBX."""
    import numpy as np
    bpy, ac, arm, me = load(blend)
    names, bones = set(me), set(ac.bones)
    for o in me.values():
        o.hide_viewport = False
    with tempfile.TemporaryDirectory() as tmp:
        glb, fbx = str(Path(tmp) / "t.glb"), str(Path(tmp) / "t.fbx")
        bpy.ops.export_scene.gltf(filepath=glb, export_yup=True, export_skins=True, export_apply=False, export_extras=True)
        bpy.ops.export_scene.fbx(filepath=fbx, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=False, mesh_smooth_type="FACE", apply_scale_options="FBX_SCALE_UNITS")
        for kind, path in (("glTF", glb), ("FBX", fbx)):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            (bpy.ops.import_scene.gltf if kind == "glTF" else bpy.ops.import_scene.fbx)(filepath=path)
            got = {o.name for o in bpy.data.objects if o.type == "MESH"}
            a = next(o for o in bpy.data.objects if o.type == "ARMATURE")
            ok(names <= got, f"{kind}: part names survive", sorted(names - got)[:4] or f"{Path(path).stat().st_size / 1e6:.1f} MB")
            ok(bones <= {b.name for b in a.data.bones}, f"{kind}: bone names survive")
            hub = a.matrix_world @ a.data.bones["main_rotor_hub"].head_local
            ok(max(abs(x - y) for x, y in zip(hub, ac.head("main_rotor_hub"))) < .002, f"{kind}: scale and axes survive", tuple(round(c, 3) for c in hub))
            b = bpy.data.objects[ac.raw["part_prefix"] + "main_blade_1"]
            bpy.context.view_layer.update()
            v = np.array([b.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world @ x.co for x in b.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices])
            ok(abs(v[:, 0].min() + ac.dim("main_rotor_diameter") / 2) < .03, f"{kind}: skinned blade in the right place", f"tip x {v[:, 0].min():.3f}")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--"]
    if len(args) == 1:
        jobs = [(g, subprocess.Popen([sys.executable, __file__, args[0], g], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)) for g in GROUPS]
        bad = 0
        for g, j in jobs:
            text = j.communicate()[0]
            lines = [l for l in text.splitlines() if l.startswith("  ")]
            print(f"{g}")
            print("\n".join(lines if j.returncode in (0, 1) and lines else text.splitlines()[-12:]))
            if j.returncode:
                bad += 1
        print("ALL CHECKS PASSED" if not bad else f"{bad} group(s) with failures")
        sys.exit(bool(bad))
    globals()[args[1]](args[0])
    sys.stdout.flush()
    sys.exit(not all(results))
