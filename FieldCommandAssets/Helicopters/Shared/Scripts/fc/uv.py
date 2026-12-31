"""Unwrap each texture set at one texel density and pack it into a 0 to 1 square."""
import math

import bpy


def unwrap(objs, only=None):
    groups = {}
    for o in objs:
        groups.setdefault(o["set"], []).append(o)
    for s, obs in groups.items():
        if only and s not in only:
            continue
        for o in obs:
            while o.data.uv_layers:
                o.data.uv_layers.remove(o.data.uv_layers[0])
            o.data.uv_layers.new(name="UVMap")
            o.hide_viewport = False
        bpy.ops.object.select_all(action="DESELECT")
        for o in obs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
        bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.average_islands_scale()
        if any(o.get("uv_scale", 1) != 1 for o in obs):      # parts the player reads up close get more texels
            bpy.ops.object.mode_set(mode="OBJECT")
            for o in obs:
                k = o.get("uv_scale", 1)
                if k != 1:
                    for d in o.data.uv_layers[0].data:
                        d.uv = d.uv * k
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.pack_islands(udim_source="CLOSEST_UDIM", rotate=True, scale=True, margin_method="FRACTION", margin=.0008, shape_method="CONCAVE" if len(obs) < 12 else "AABB")
        bpy.ops.object.mode_set(mode="OBJECT")
