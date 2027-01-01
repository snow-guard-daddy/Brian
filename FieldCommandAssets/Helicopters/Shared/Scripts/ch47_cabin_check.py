#!/usr/bin/env python3
"""Numeric checks of the built CH-47 hold:  python ch47_cabin_check.py
Ram ends on their pins, stroke, ground contact, cargo door clearance inside the ramp, and room for a walking player from the ground to the cockpit."""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy                                             # noqa: E402
import numpy as np                                     # noqa: E402
from mathutils import Euler, Matrix, Vector            # noqa: E402
from mathutils.bvhtree import BVHTree                  # noqa: E402

import ch47                                            # noqa: E402
import ch47_dims as D                                  # noqa: E402
from ch47_cabin_base import rp                         # noqa: E402
from ch47_cabin_ramp import BARREL, CLOSED, DOOR_TURN, PIN, RAM_TOP, ROD, SLOPE_DOWN, SLOPE_TOE, TOE_DOWN  # noqa: E402
from fc import paths, rig                              # noqa: E402

RAD, TALL, STEP = .34, 1.83, .15
POSES = {"closed": {}, "level": {"ramp": CLOSED, "ramp_door": DOOR_TURN}, "down": {"ramp": D.RAMP_DOWN_DEG, "ramp_door": DOOR_TURN, "ramp_toe": TOE_DOWN}}


def tris(objs, arm):
    """Posed vertices and faces of rigidly skinned parts."""
    V, F, own = [], [], []
    for o in objs:
        pb = arm.pose.bones[o["bone"]]
        M = np.array(pb.matrix @ pb.bone.matrix_local.inverted())
        co = np.empty(len(o.data.vertices) * 3, np.float32)
        o.data.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        n = len(V)
        V += co.tolist()
        for p in o.data.polygons:
            F.append([n + i for i in p.vertices]), own.append(o["part"])
    return V, F, own


def main():
    bpy.ops.wm.open_mainfile(filepath=str(paths.work_blend("ch47")))
    m, arm = ch47.spec(), bpy.data.objects["Armature"]
    parts = {o["part"]: o for o in bpy.data.objects if o.type == "MESH" and "part" in o}
    print(f"ramp down {D.RAMP_DOWN_DEG} deg: slope on the ground {SLOPE_DOWN:.1f} deg, flaps {SLOPE_TOE:.1f} deg")
    for name, pose in POSES.items():
        rig.pose(arm, m, pose)
        for e, s in ((1, "L"), (-1, "R")):
            top, pin = Vector((RAM_TOP[0], e * RAM_TOP[1], RAM_TOP[2])), rp(PIN[0], e * PIN[1], PIN[2])
            T, P = rig.carried(arm, m, "Fuselage", top), rig.carried(arm, m, "Ramp_Rear", pin)
            b, r = arm.pose.bones[f"Ramp_Ram_{s}"], arm.pose.bones[f"Ramp_Rod_{s}"]
            line = (P - T).normalized()
            ln = (P - T).length
            err = max((b.head - T).length, (r.head - P).length, (b.y_axis - line).length, (r.y_axis + line).length)
            print(f"  {name:7s} ram {s}: pin to pin {ln:.3f} m, rod still inside barrel {BARREL + ROD - ln:.3f} m, rod end to barrel pin {ln - ROD:.3f} m, worst end error {err * 1000:.4f} mm")
        for k in ("Ramp_Skin", "Ramp_Ears", "Ramp_ToeFlaps", "Ramp_CargoDoor", "Ramp_RamRod_L", "Ramp_RamBarrel_L"):
            V, _, _ = tris([parts[k]], arm)
            z = np.array(V)[:, 2]
            print(f"          lowest point of {k}: {z.min():.4f} m above ground")
    # the cargo door while it runs into the shut ramp: distance to floor and skin of the ramp
    worst = 9
    for t in np.linspace(0, 1, 9):
        rig.pose(arm, m, {"ramp_door": DOOR_TURN * t})
        V, F, own = tris([parts[k] for k in ("Ramp_Floor", "Ramp_Skin", "Ramp_Ears", "Ramp_SideBeams", "Ramp_Hardware")], arm)
        tree = BVHTree.FromPolygons(V, F)
        W, G, _ = tris([parts["Ramp_CargoDoor"]], arm)
        hit = tree.overlap(BVHTree.FromPolygons(W, G))
        names = {}
        for a, b in hit:
            names[own[a]] = names.get(own[a], 0) + 1
        near = min(tree.find_nearest(Vector(v))[3] for v in W[::7])
        worst = min(worst, near)
        print(f"  cargo door at {t:.2f}: {len(hit)} crossing faces {names if hit else ''}, nearest {near * 1000:.0f} mm")
    # walking room
    for cfg, seats in (("B_Personnel", 0), ("B_Personnel", 87), ("A_HeavyCargo", 0), ("C_Mixed", 0), ("D_Medevac", 0)):
        rig.pose(arm, m, {**POSES["down"], "seats_l": seats, "seats_r": seats})
        on = set(m.configs[cfg]["modules"])
        V, F, own = tris([o for o in parts.values() if not o["fx"] and o["set"] != "glass" and (not o["module"] or o["module"] in on)], arm)
        tree = BVHTree.FromPolygons(V, F)
        s = m.stance_matrix()
        path = [s @ Vector(p) for p in ((-7.6, 0, 2.2), (-6.4, 0, 2.2), (-4.1, 0, 2.2), (0, 0, 2.2), (4.7, 0, 2.2), (5.66, 0, 2.2), (6.10, 0, 2.2))]
        res = {}
        for a, b in zip(path[:-1], path[1:]):
            for t in np.arange(0, 1, .08 / (b - a).length):
                p = a.lerp(b, t)
                q = tree.ray_cast(p, Vector((0, 0, -1)))
                foot = q[0].z if q[0] and q[0].z > 0 else 0
                best, who, step = 9, "", STEP if p.x > -4.3 else .22       # on the slope the ground ahead rises .12 m within the radius
                for h in np.linspace(RAD, TALL - RAD, 14):
                    c = Vector((p.x, p.y, foot + h))
                    ok = lambda loc: foot + step < loc.z < foot + 1.72
                    q = tree.find_nearest(c)
                    if not ok(q[0]):                                   # the floor is nearer: look further, but no more than matters
                        near = [w for w in tree.find_nearest_range(c, .50) if ok(w[0])]
                        q = min(near, key=lambda w: w[3]) if near else None
                    if q and q[3] < best:
                        best, who = q[3], own[q[2]]
                x = p.x
                zone = "ramp" if x < -4.1 else "hold" if x < 4.36 else "door" if x < 5.1 else "companionway" if x < 5.68 else "cockpit"
                if best < res.get(zone, (9,))[0]:
                    res[zone] = (best, who, round(x, 2))
        # headroom straight up from the floor
        head = min((tree.ray_cast(Vector((x, y, 1.6)), Vector((0, 0, 1)))[0] or Vector((0, 0, 9))).z - (tree.ray_cast(Vector((x, y, 1.6)), Vector((0, 0, -1)))[0] or Vector((0, 0, 0))).z for x in np.arange(-4.0, 5.6, .1) for y in (-.25, 0, .25))
        print(f"  {cfg}, seats at {seats}: " + ", ".join(f"{z} {(d - RAD) * 100:.0f} cm ({w}, x {x})" for z, (d, w, x) in res.items()) + f"; least height under the ceiling {head:.2f} m")
    # the same walk against the collision shapes
    s = m.stance_matrix()
    rig.pose(arm, m, POSES["down"])
    boxes = []
    for c in m.collision:
        if c["module"] and c["module"] not in m.configs["B_Personnel"]["modules"]:
            continue
        if c["bone"] not in arm.pose.bones:
            continue
        pb = arm.pose.bones[c["bone"]]
        M = pb.matrix @ pb.bone.matrix_local.inverted() @ s
        if c["kind"] == "box":
            R = Matrix.Translation(c["center"]) @ Euler([math.radians(a) for a in c["rot"]]).to_matrix().to_4x4()
            pts = [R @ Vector((i * c["size"][0] / 2, j * c["size"][1] / 2, k * c["size"][2] / 2)) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
        else:
            pts = [Vector(p) for p in c["points"]]
        boxes.append((c["name"], [M @ p for p in pts]))
    import bmesh
    trees = []
    for n, pts in boxes:
        bm = bmesh.new()
        for p in pts:
            bm.verts.new(p)
        bmesh.ops.convex_hull(bm, input=bm.verts)
        trees.append((n, BVHTree.FromBMesh(bm)))
        bm.free()
    worst = (9, "", 0)
    for a, b in zip(path[:-1], path[1:]):
        for t in np.arange(0, 1, .08 / (b - a).length):
            p = a.lerp(b, t)
            foot = max([q[0].z for _, tr in trees for q in [tr.ray_cast(p, Vector((0, 0, -1)))] if q[0]] + [0])
            for h in np.linspace(RAD, TALL - RAD, 10):
                for n, tr in trees:
                    q = tr.find_nearest(Vector((p.x, p.y, foot + h)))
                    if q[0] and foot + (STEP if p.x > -4.3 else .22) < q[0].z < foot + 1.72 and q[3] < worst[0] and not n.startswith(("Hold_Floor", "Ramp_Deck", "Ramp_Flaps")):
                        worst = (q[3], n, round(p.x, 2))
    print(f"  collision shapes: least side clearance {(worst[0] - RAD) * 100:.0f} cm at {worst[1]}, x {worst[2]}")


if __name__ == "__main__":
    main()
