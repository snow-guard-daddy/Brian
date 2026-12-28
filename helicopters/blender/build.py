#!/usr/bin/env python3
"""Build one helicopter from the shared spec and save a .blend.

    python build.py uh60m                  (Python with the bpy module: pip install bpy==5.2.6)
    blender -b -P build.py -- uh60m        (installed Blender 5.2)
"""
import importlib
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bpy  # noqa: E402

from common import kit, materials, rig, uv  # noqa: E402
from common.spec import Aircraft  # noqa: E402

SLOTS = ["interior_dark", "seal_black", "metal_dark", "lens_red", "lens_green", "lens_white", "metal_bare"]


def main(key, out=None):
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.length_unit = "METRIC", "METERS"
    ac = Aircraft(key)
    pieces = importlib.import_module(key).build(ac)
    prefix = ac.raw["part_prefix"]
    wanted, got = set(ac.parts), {prefix + n for n in pieces}
    if wanted != got:
        raise SystemExit(f"parts do not match the spec. Missing: {sorted(wanted - got)}  Extra: {sorted(got - wanted)}")

    cols = {}
    for c in ("static", "moving", "fx", "optional"):
        cols[c] = bpy.data.collections.new(f"{prefix}{c}")
        sc.collection.children.link(cols[c])
    arm = rig.build(ac, f"{prefix}rig")
    for n, objs in pieces.items():
        p = ac.parts[prefix + n]
        ob = kit.clean(kit.join(objs, p["name"]))
        ob.data.name = p["name"]
        materials.assign(ob, [p["material"], *SLOTS])
        ob["heat_off"], ob["heat_idle"], ob["heat_flight"] = p["heat"]["off"], p["heat"]["idle"], p["heat"]["flight"]
        ob["render_class"] = p["render"]
        if p["bone"] == "root":
            ob.parent = arm
        else:
            rig.bind(ob, arm, p["bone"])
        sc.collection.objects.unlink(ob)
        hidden = p.get("optional") and p["optional"] not in ac.raw["default_options"]
        dest = "optional" if hidden else "fx" if p["render"] == "fx" else "static" if p["bone"] == "root" else "moving"
        cols[dest].objects.link(ob)
        if dest in ("fx", "optional"):
            ob.hide_render = True
            ob.hide_viewport = True
    uv.unwrap(ac, [o for o in bpy.data.objects if o.type == "MESH"])
    out = Path(out) if out else HERE.parent / "export" / "blend" / f"{key}.blend"
    out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    tris = sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == "MESH" and not o.hide_render for p in o.data.polygons)
    print(f"built {key}: {len(pieces)} parts, {tris:,} triangles, {out.stat().st_size / 1e6:.1f} MB, {time.time() - t0:.0f} s -> {out}")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    main(*(args or ["uh60m"]))
