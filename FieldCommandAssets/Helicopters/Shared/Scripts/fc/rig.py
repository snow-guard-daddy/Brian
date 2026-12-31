"""Armature, posing and animation clips from a Model."""
import math

import bpy
from mathutils import Matrix, Vector


def bone_up(axis):
    return Vector((0, 0, 1)) if abs(axis[2]) < .9 else Vector((1, 0, 0))


def build(m):
    arm = bpy.data.armatures.new(m.key + "_rig")
    ob = bpy.data.objects.new("Armature", arm)          # Unreal drops a top node with this name, so Root stays the first bone
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    s = m.stance_matrix()
    for n, b in m.bones.items():
        e = arm.edit_bones.new(n)
        q = s.to_3x3() if n != "Root" else Matrix.Identity(3)        # Root stays square to the ground
        e.head = q @ Vector(b["head"])
        e.tail = q @ (Vector(b["head"]) + Vector(b["axis"]) * b["length"])
        e.align_roll(q @ bone_up(b["axis"]))
        if b["parent"]:
            e.parent = arm.edit_bones[b["parent"]]
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in ob.pose.bones:
        pb.rotation_mode = "QUATERNION"
    arm.display_type = "STICK"
    return ob


def bind(ob, arm, bone):
    """Rigid skin: every vertex fully weighted to one bone."""
    ob.parent = arm
    ob.vertex_groups.new(name=bone).add(range(len(ob.data.vertices)), 1.0, "REPLACE")
    ob.modifiers.new("Armature", "ARMATURE").object = arm


def pose(arm, m, values, unit=1.0):
    """Set the whole pose from {channel: value}: degrees or metres. unit = 100 for an armature scaled to centimetres.
    m.links holds functions (arm, m, unit) that keep rods and struts connected; they run last."""
    loc, rot = {}, {}
    for c, v in values.items():
        for bone, kind, axis, gain in m.channels[c]["drives"]:
            rest = arm.data.bones[bone].matrix_local.to_3x3()
            ax = (rest.inverted() @ (m.stance_matrix().to_3x3() @ Vector(axis))).normalized() if axis else Vector((0, 1, 0))
            if kind == "loc":
                loc[bone] = loc.get(bone, Vector()) + ax * v * gain * unit
            else:
                rot[bone] = rot.get(bone, Matrix.Identity(3)) @ Matrix.Rotation(math.radians(v * gain), 3, ax)
    for pb in arm.pose.bones:
        pb.location = loc.get(pb.name, Vector())
        pb.rotation_quaternion = rot[pb.name].to_quaternion() if pb.name in rot else (1, 0, 0, 0)
    if m.links:
        bpy.context.view_layer.update()
        for f in m.links:
            f(arm, m, unit)
    bpy.context.view_layer.update()


def aim(arm, bone, target, stretch=False):
    """Turn a bone (which points along its own +Y) at a point in armature space. For rods, hydraulic rams and links."""
    pb = arm.pose.bones[bone]
    pb.rotation_quaternion, pb.location = (1, 0, 0, 0), (0, 0, 0)
    bpy.context.view_layer.update()
    d = pb.matrix.to_3x3().inverted() @ (Vector(target) - pb.head)
    pb.rotation_quaternion = Vector((0, 1, 0)).rotation_difference(d.normalized())
    bpy.context.view_layer.update()


def carried(arm, m, bone, point, unit=1.0):
    """Where a point given at rest (metres, level body frame) sits now that `bone` has moved."""
    pb = arm.pose.bones[bone]
    return pb.matrix @ (pb.bone.matrix_local.inverted() @ (m.stance_matrix() @ (Vector(point) * unit)))


def bake(arm, m, name, unit=1.0, fps=30):
    """Turn one clip into an action keyed on every frame. Only bones that move in the clip get keys."""
    c = m.clips[name]
    old = bpy.data.actions.get(name)
    if old:
        bpy.data.actions.remove(old)
    n, frames, moving = max(1, round(c["seconds"] * fps)), [], set()
    arm.animation_data_clear()
    for f in range(n + 1):
        pose(arm, m, c["fn"](f / fps), unit)
        now = {}
        for pb in arm.pose.bones:
            q, l = pb.rotation_quaternion.copy(), pb.location.copy()
            if frames and frames[-1][pb.name][0].dot(q) < 0:       # stay on the short side, so interpolation never flips
                q.negate()
            now[pb.name] = (q, l)
            if abs(abs(q.w) - 1) > 1e-9 or l.length > 1e-6 * unit:
                moving.add(pb.name)
        frames.append(now)
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    arm.animation_data_create().action = act
    for f, now in enumerate(frames):
        for b in moving:
            pb = arm.pose.bones[b]
            pb.rotation_quaternion, pb.location = now[b]
            pb.keyframe_insert("rotation_quaternion", frame=f)
            pb.keyframe_insert("location", frame=f)
    act.frame_range = (0, n)
    act.use_frame_range = True
    act.use_cyclic = bool(c["loop"])
    return act, n


def ramp(t, a, b):
    """0 to 1 between times a and b with a soft start and stop."""
    x = min(1, max(0, (t - a) / (b - a)))
    return x * x * (3 - 2 * x)
