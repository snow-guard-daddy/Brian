"""UV unwrapping at a fixed texel density, packed into named 4K texture sets."""
import math

import bpy

SETS = {   # first match wins; anything unlisted goes to the last set
    "glass": lambda n, p: p["render"] == "glass",
    "fx": lambda n, p: p["render"] == "fx",
    "interior": lambda n, p: n.endswith(("interior", "crew")),
    "hull": lambda n, p: n.endswith("fuselage"),
    "rotors": lambda n, p: "blade" in n,
    "stores": lambda n, p: any(s in n for s in ("esss", "stub_wing", "pylon_", "hellfire", "rocket_pod")),
    "tail": lambda n, p: any(s in n for s in ("tail_boom", "tail_pylon", "_fin", "stabilator", "intermediate_gearbox", "tail_gearbox")),
    "upper": lambda n, p: any(s in n for s in ("transmission", "engine", "exhaust", "avionics_bay")),
    "mechanical": lambda n, p: True,
}


HIDDEN = {"interior_dark": 0.25}   # inner walls only seen through glass get a quarter of the texel density


def set_of(name, part):
    return next(s for s, f in SETS.items() if f(name, part))


def _select(obs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.hide_viewport = False
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]


SPLIT_X = {"ah64_fuselage": (.62, -1.02, -2.72), "uh60_fuselage": (2.44, 0.98, -0.82, -2.25)}   # fuselage frames where long islands are cut, so seams sit on panel joints


def _prepare_hull(o):
    """Scale hidden faces down and separate islands at the split frames. Both rely on packing afterwards."""
    k = [HIDDEN.get(m.name, 1.0) for m in o.data.materials]
    cuts = SPLIT_X.get(o.name, ())
    uv = o.data.uv_layers[0].data
    for p in o.data.polygons:
        shift = 3.0 * sum(p.center.x < c for c in cuts)
        if shift or k[p.material_index] != 1:
            for li in p.loop_indices:
                u, v = uv[li].uv * k[p.material_index]
                uv[li].uv = (u + shift, v)


def unwrap(ac, objs):
    groups = {}
    for o in objs:
        s = set_of(o.name, ac.parts[o.name])
        o["texture_set"] = s
        groups.setdefault(s, []).append(o)
    for s, obs in groups.items():
        hidden = {o: o.hide_viewport for o in obs}
        for o in obs:
            while o.data.uv_layers:
                o.data.uv_layers.remove(o.data.uv_layers[0])
            o.data.uv_layers.new(name="UVMap")
        _select(obs)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
        bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.average_islands_scale()
        if s == "hull":
            bpy.ops.object.mode_set(mode="OBJECT")
            for o in obs:
                _prepare_hull(o)
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.pack_islands(udim_source="CLOSEST_UDIM", rotate=True, scale=True, margin_method="FRACTION", margin=0.0008, shape_method="CONCAVE" if s == "hull" else "AABB")
        bpy.ops.object.mode_set(mode="OBJECT")
        for o, h in hidden.items():
            o.hide_viewport = h
