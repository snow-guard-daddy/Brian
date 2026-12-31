#!/usr/bin/env python3
"""Model one asset and save its working .blend:  python build.py mh6 [nouv]"""
import importlib
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bpy                                             # noqa: E402
from fc import materials, paths, rig, uv               # noqa: E402


def main(key, *opts):
    """opts: nouv (skip unwrapping), only=a,b (build just these sub-modules, for quick work on one area)"""
    t0 = time.time()
    o_ = dict(x.split("=", 1) if "=" in x else (x, "1") for x in opts)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.length_unit = "METRIC", "METERS"
    mod = importlib.import_module(key)
    m = mod.spec()
    m.only = o_["only"].split(",") if "only" in o_ else None
    mod.build(m)
    if m.stance:
        s = m.stance_matrix()
        for o in m.objs:
            o.data.transform(s)
    if m.base:                                         # shared airframe: take the finished, unwrapped parts as they are
        with bpy.data.libraries.load(str(paths.work_blend(m.base))) as (src, dst):
            dst.objects = [n for n in src.objects if n in src.meshes]
        for o in dst.objects:
            sc.collection.objects.link(o)
            o.parent = None
            o.modifiers.clear(), o.vertex_groups.clear()
            m.objs.append(o)
    for o in [o for o in bpy.data.objects if o.type == "ARMATURE"]:      # the base file's rig came along with its parts
        bpy.data.objects.remove(o)
    arm = rig.build(m) if len(m.bones) > 1 else None
    assert arm is None or arm.name == "Armature", arm.name
    cols = {}

    def collection(name):
        if name not in cols:
            cols[name] = bpy.data.collections.new(name)
            sc.collection.children.link(cols[name])
        return cols[name]

    for o in m.objs:
        if o["owner"] == key:
            materials.assign(o, o["main_mat"])
        if o["bone"] not in m.bones:
            raise SystemExit(f"{o.name}: no bone called {o['bone']}")
        if o["module"] and o["module"] not in m.modules:
            raise SystemExit(f"{o.name}: no module called {o['module']}")
        if arm:
            rig.bind(o, arm, o["bone"])
        sc.collection.objects.unlink(o)
        collection("FX" if o["fx"] else "Module_" + o["module"] if o["module"] else "Aircraft").objects.link(o)
        o.hide_render = bool(o["fx"])
    for n, s in m.sockets.items():
        e = bpy.data.objects.new(n, None)
        e.empty_display_type, e.empty_display_size, e["use"], e["bone"] = "ARROWS", .12, s["use"], s["parent"]
        collection("AttachPoints").objects.link(e)
        if arm:
            e.parent, e.parent_type, e.parent_bone = arm, "BONE", s["parent"]
            bpy.context.view_layer.update()
        e.matrix_world = m.socket_matrix(n)
    missing = {o["set"] for o in m.objs} - set(m.sets) - {"glass", "fx"}
    if missing:
        raise SystemExit(f"texture sets not declared: {missing}")
    if "nouv" not in o_:
        uv.unwrap([o for o in m.objs if o["owner"] == key])
    out = paths.work_blend(key)
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    from fc.kit import tris
    n = sum(tris(o) for o in m.objs if not o["module"] and not o["fx"])
    print(f"built {key}: {len(m.objs)} parts, {n:,} triangles + {sum(tris(o) for o in m.objs if o['module']):,} in modules, {len(m.bones)} bones, {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main(*sys.argv[1:])
