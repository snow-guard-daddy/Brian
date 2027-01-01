#!/usr/bin/env python3
"""Read every exported FBX back and compare it with the source model:  python check_export.py mh6

Checks: file units and axes, clean nodes (no scale, no rotation), size and position in centimetres, triangle counts, one full-weight bone per vertex,
bone positions, every animation at several frames against the pose solver, module pivots, collision pieces convex and named for their mesh."""
import json
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bpy                                               # noqa: E402
import bmesh                                             # noqa: E402
import numpy as np                                       # noqa: E402
from mathutils import Matrix, Vector                     # noqa: E402

import export                                            # noqa: E402
from fc import kit, model, paths, rig                           # noqa: E402

bad, done = [], 0


def check(ok, what):
    global done
    done += 1
    if not ok:
        bad.append(what)


def raw(path):
    """Header facts straight from the file, without any importer in between."""
    try:
        from bl_ext.blender_org.io_scene_fbx import parse_fbx
    except ImportError:
        from io_scene_fbx import parse_fbx
    root, _ = parse_fbx.parse(str(path))
    kids = {e.id: e for e in root.elems}
    g = {p.props[0]: p.props[4] for e in kids[b"GlobalSettings"].elems if e.id == b"Properties70" for p in e.elems}
    nodes = {}
    for e in kids[b"Objects"].elems:
        if e.id == b"Model":
            pr = {p.props[0]: p.props[4:] for s in e.elems if s.id == b"Properties70" for p in s.elems}
            nodes[e.props[1].split(b"\0")[0].decode()] = (e.props[2], pr)
    return g, nodes


def header(path):
    g, nodes = raw(path)
    check(abs(g[b"UnitScaleFactor"] - 1) < 1e-6, f"{path.name}: unit is not 1 cm ({g[b'UnitScaleFactor']})")
    check((g[b"UpAxis"], g[b"UpAxisSign"], g[b"FrontAxis"], g[b"FrontAxisSign"], g[b"CoordAxis"], g[b"CoordAxisSign"]) == (2, 1, 1, -1, 0, 1), f"{path.name}: axes")
    for n, (kind, pr) in nodes.items():
        s = pr.get(b"Lcl Scaling", (1, 1, 1))
        check(max(abs(v - 1) for v in s) < 1e-4, f"{path.name}: {n} is scaled {s}")
        if kind != b"LimbNode":
            for k in (b"Lcl Rotation", b"Lcl Translation"):
                check(max(map(abs, pr.get(k, (0, 0, 0)))) < 1e-4, f"{path.name}: {n} has a {k.decode()}")
    return nodes


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path), use_anim=True, ignore_leaf_bones=False, automatic_bone_orientation=False)
    bpy.context.view_layer.update()
    return [o for o in bpy.context.scene.objects if o.type == "MESH"], next((o for o in bpy.context.scene.objects if o.type == "ARMATURE"), None)


def cloud(o):
    v = np.empty(len(o.data.vertices) * 3, np.float32)
    o.data.vertices.foreach_get("co", v)
    m = np.array(o.matrix_world, np.float64)
    return v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]


def box(p):
    return np.array([p.min(0), p.max(0)])


def main(key):
    t0 = time.time()
    J = export.Job(key)
    J.arm_exists = len(J.m.bones) > 1
    m, D = J.m, J.dir
    exp = {f.stem: json.loads(f.read_text()) for f in (export.paths.CACHE / f"export_{key}").glob("*.json")}
    J.open(tex=False)
    src = {o.name: (o["module"], o["bone"], bool(o["fx"]), cloud(o)) for o in J.meshes}
    rest = {b.name: b.matrix_local.copy() for b in J.arm.data.bones} if J.arm else {}
    want = {}
    for n, c in m.clips.items():                      # reference poses straight from the control functions
        last = round(c["seconds"] * 30)
        want[n] = {}
        for f in sorted({0, last // 3, last // 2, last}):
            rig.pose(J.arm, m, c["fn"](f / 30))
            want[n][f] = {b.name: b.matrix.copy() for b in J.arm.pose.bones}
    if J.arm_exists:
        body = box(np.vstack([p for md, b, fx, p in src.values() if not md and not fx]))
        for lv in range(4):
            f = D / ("LODs" if lv else "Meshes") / (f"SK_{J.N}" + (f"_LOD{lv}" if lv else "") + ".fbx")
            header(f)
            me, arm = load(f)
            check(len(me) == 1, f"{f.name}: {len(me)} meshes")
            e = np.abs(box(cloud(me[0])) - body).max()
            check(e < (.001, .02, .10, .30)[lv], f"{f.name}: size off by {e * 100:.1f} cm")
            check(kit.tris(me[0]) == exp["SK" if not lv else f"SK_LOD{lv}"][1], f"{f.name}: triangle count")
            check({b.name for b in arm.data.bones} == set(m.bones), f"{f.name}: bones differ")
            for b in arm.data.bones:
                d = ((arm.matrix_world @ b.matrix_local).translation - rest[b.name].translation).length
                check(d < 1e-4, f"{f.name}: bone {b.name} off by {d * 100:.2f} cm")
                check((b.parent.name if b.parent else None) == m.bones[b.name]["parent"], f"{f.name}: parent of {b.name}")
            w = [(len(v.groups), v.groups[0].weight if v.groups else 0) for v in me[0].data.vertices]
            check(all(n == 1 and x > .999 for n, x in w), f"{f.name}: vertices without one full weight")
            check(len(me[0].data.uv_layers) == 1, f"{f.name}: uv layers")
    for stem, r in exp.get("modules", {}).items():
        f = D / r["folder"] / f"{stem}.fbx"
        header(f)
        me, _ = load(f)
        vis = [o for o in me if not o.name.startswith("UCX_")]
        col = [o for o in me if o.name.startswith("UCX_")]
        check(len(vis) == 1 and vis[0].name == stem, f"{f.name}: visible meshes {[o.name for o in vis]}")
        piv = Vector(r["pivot_ue_cm"]) / 100
        base = J.m.socket_matrix(r["socket"]) if r["socket"] else J.m.stance_matrix() @ Matrix.Translation(J.m.bones[r["bone"]]["head"])
        p = np.vstack([q for n, (md, b, fx, q) in src.items() if (md == r["module"] and b == r["bone"]) or (r["module"] == "FX" and fx and stem.endswith(n[len(m.prefix):]))])
        inv = np.array(base.inverted())
        p = p @ inv[:3, :3].T + inv[:3, 3]
        e = np.abs(box(cloud(vis[0])) - box(p)).max()
        check(e < .001, f"{f.name}: placed {e * 100:.1f} cm off its pivot")
        check((Vector((piv.x, -piv.y, piv.z)) - base.translation).length < 1e-4, f"{f.name}: pivot in manifest")
        check(kit.tris(vis[0]) == r["tris"][0] and len(col) == r["collision_pieces"], f"{f.name}: triangles or collision count")
        for o in col:
            convex(o, f.name)
    for stem, r in exp.get("collision", {}).items():
        f = D / "Collision" / f"{stem}.fbx"
        header(f)
        me, _ = load(f)
        col = [o for o in me if o.name.startswith("UCX_")]
        check(len(col) == len(r["pieces"]), f"{f.name}: {len(col)} pieces")
        for o in col:
            convex(o, f.name)
    worst = 0
    for n in m.clips:
        f = D / "Animations" / f"A_{J.N}_{n}.fbx"
        header(f)
        _, arm = load(f)
        acts = [a for a in bpy.data.actions]
        check(len(acts) == 1, f"{f.name}: {len(acts)} actions")
        rng = acts[0].frame_range
        sc = bpy.context.scene
        base = rng[0]
        check(abs((rng[1] - rng[0]) - max(want[n])) < .01, f"{f.name}: {rng[1] - rng[0]} frames")
        for fr, ref in want[n].items():
            sc.frame_set(int(base + fr))
            for pb in arm.pose.bones:
                q = arm.matrix_world @ pb.matrix
                d = (q.translation - ref[pb.name].translation).length
                a = q.to_3x3().normalized().to_quaternion().rotation_difference(ref[pb.name].to_quaternion()).angle
                a = min(a, math.tau - a)
                worst = max(worst, d * 100, math.degrees(a))
                check(d < 2e-4 and a < math.radians(.1), f"{f.name}: frame {fr} bone {pb.name} off by {d * 100:.2f} cm, {math.degrees(a):.2f} deg")
    print(f"{key}: {done:,} checks, {len(bad)} failed; largest animation error {worst:.4f} (cm or degrees); {time.time() - t0:.0f} s")
    for b in bad[:25]:
        print("   FAIL", b)
    (paths.ROOT / paths.FOLDER[key] / "Documentation" / f"{paths.NAME[key]}_ExportCheck.json").write_text(json.dumps({"checks": done, "failed": bad, "largest_animation_error_cm_or_deg": round(worst, 4)}, indent=1))
    sys.exit(bool(bad))


def convex(o, where):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.normal_update()
    ok = all(e.is_convex or e.calc_face_angle(0) < .01 for e in bm.edges)
    check(ok, f"{where}: {o.name} is not convex")
    bm.free()


if __name__ == "__main__":
    main(sys.argv[1])
