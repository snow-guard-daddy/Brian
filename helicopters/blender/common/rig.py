"""Armature built from the spec.

Bone orientation rule: a bone's local +Y is the axis of its first rotating channel, so an animator, the
Three.js viewer and Unreal all drive a channel as "rotate about local Y" (or slide along local Y).
swashplate_fixed has three channels: local Y = shaft (heave), local Z = roll axis (+X fwd), local X = pitch axis.
"""
import bpy
from mathutils import Vector


def bone_axes(b, heads):
    """Return (y_axis, z_hint) for a spec bone, in aircraft space."""
    if b["name"] == "swashplate_fixed":
        d = {c["channel"]: Vector(c["axis"]) for c in b["dofs"]}
        return d["swash_heave"], d["swash_roll"]
    if b.get("aim_at"):
        return (Vector(b["aim_point"]) - Vector(b["head"])).normalized(), Vector((1, 0, 0))
    if b["dofs"]:
        y = Vector(b["dofs"][0]["axis"]).normalized()
        return y, (Vector((0, 0, 1)) if abs(y.z) < 0.9 else Vector((1, 0, 0)))
    return Vector((1, 0, 0)), Vector((0, 0, 1))


def build(ac, name):
    arm = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, arm)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    heads = {n: b["head"] for n, b in ac.bones.items()}
    for n, b in ac.bones.items():
        e = arm.edit_bones.new(n)
        y, z = bone_axes(b, heads)
        e.head = b["head"]
        e.tail = e.head + y * (1.0 if n == "root" else 0.25)
        e.align_roll(z)
        if b["parent"]:
            e.parent = arm.edit_bones[b["parent"]]
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in ob.pose.bones:
        pb.rotation_mode = "QUATERNION"
    arm.display_type = "STICK"
    ob.show_in_front = True
    return ob


def bind(ob, arm, bone):
    """Rigid skin: every vertex fully weighted to one bone."""
    ob.parent = arm
    vg = ob.vertex_groups.new(name=bone)
    vg.add(range(len(ob.data.vertices)), 1.0, "REPLACE")
    ob.modifiers.new("Armature", "ARMATURE").object = arm


def drive(arm, ac, channel, value):
    """Pose one spec channel by name. Angles in degrees, translations in metres."""
    import math
    from mathutils import Matrix
    for n, b in ac.bones.items():
        for d in b["dofs"]:
            if d["channel"] != channel:
                continue
            pb = arm.pose.bones[n]
            rest = arm.data.bones[n].matrix_local.to_3x3()
            ax = (rest.inverted() @ Vector(d["axis"])).normalized()
            if d["type"] == "translate":
                pb.location = pb.location + ax * value
            else:
                pb.rotation_quaternion = pb.rotation_quaternion @ Matrix.Rotation(math.radians(value), 3, ax).to_quaternion()


def reset(arm):
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)


def solve_links(arm, ac):
    """Tie blade pitch to the swashplate: call after posing spin, swashplate and flap.

    Each link's aim_point in the spec is the pitch horn joint. For each blade this finds the pitch angle that keeps the
    pitch link at its rest length, applies it, and aims the link at the horn. Returns {i: blade pitch in degrees}.
    The Three.js viewer and the Unreal AnimBP use the same method.
    """
    import math
    import bpy
    from mathutils import Matrix
    out = {}
    for i in range(1, ac.dim("main_rotor_blades") + 1):
        horn = ac.bones[f"main_pitch_link_{i}"]["aim_point"]
        blade, link = arm.pose.bones[f"main_blade_{i}_pitch"], arm.pose.bones[f"main_pitch_link_{i}"]
        blade.rotation_quaternion = link.rotation_quaternion = (1, 0, 0, 0)
        bpy.context.view_layer.update()
        base, m = link.head.copy(), blade.matrix.copy()
        local = blade.bone.matrix_local.inverted() @ Vector(horn)
        length = (Vector(horn) - link.bone.head_local).length
        ax = Vector((0, 1, 0))
        at = lambda deg: m @ (Matrix.Rotation(math.radians(deg), 4, ax) @ local)
        lo, hi = -30.0, 45.0
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if (at(mid) - base).length < length else (lo, mid)
        blade.rotation_quaternion = Matrix.Rotation(math.radians(lo), 3, ax).to_quaternion()
        aim = link.matrix.to_3x3().inverted() @ (at(lo) - base).normalized()
        link.rotation_quaternion = ax.rotation_difference(aim)
        out[i] = lo
    bpy.context.view_layer.update()
    return out
