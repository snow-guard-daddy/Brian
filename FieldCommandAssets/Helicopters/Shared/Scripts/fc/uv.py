"""Unwrap each texture set at one texel density and pack it into a 0 to 1 square."""
import math

import bpy
import numpy as np

BIG, SMALL, FILL = .24, .035, .55              # island length as a share of the square root of the total area. Longer than BIG is cut up; so is
                                             # anything longer than SMALL that fills less than FILL of its box (rings and curved strips), so everything packs tightly


def fingerprint(objs):
    """Short code of the texture layout of these objects. Packing is not repeatable, so a rebuilt model needs its textures painted again."""
    import hashlib
    h = hashlib.md5()
    for o in sorted(objs, key=lambda o: o["part"]):
        a = np.empty(len(o.data.loops) * 2, np.float32)
        o.data.uv_layers[0].data.foreach_get("uv", a)
        h.update(np.round(a.reshape(-1, 2).mean(0) * 1e4).astype(np.int32).tobytes() + np.round(a.reshape(-1, 2).std(0) * 1e4).astype(np.int32).tobytes())
    return h.hexdigest()[:12]


def _split_big(obs):
    """Cut long islands into pieces along face edges. Texels are painted by position on the aircraft, so extra seams stay invisible."""
    area, data = 0, []
    for o in obs:
        me = o.data
        n = len(me.loops)
        uv = np.empty(n * 2, np.float32)
        me.uv_layers[0].data.foreach_get("uv", uv)
        uv = uv.reshape(-1, 2)
        start, count, vert = np.empty(len(me.polygons), np.int32), np.empty(len(me.polygons), np.int32), np.empty(n, np.int32)
        me.polygons.foreach_get("loop_start", start), me.polygons.foreach_get("loop_total", count), me.loops.foreach_get("vertex_index", vert)
        face = np.repeat(np.arange(len(start)), count)
        # loops at the same vertex with the same uv belong to one island
        key = np.column_stack([vert, np.round(uv * 1e5).astype(np.int64)])
        _, node = np.unique(key, axis=0, return_inverse=True)
        node = node.ravel()
        lab = np.arange(len(start))
        while True:                                     # label spreading; converges in a few passes thanks to the pointer jump
            m = np.full(node.max() + 1, len(start), np.int64)
            np.minimum.at(m, node, lab[face])
            new = lab.copy()
            np.minimum.at(new, face, m[node])
            new = new[new]
            if (new == lab).all():
                break
            lab = new
        x, y = uv[:, 0], uv[:, 1]
        nxt = np.arange(n) + 1
        nxt[start + count - 1] = start
        fa = abs(np.bincount(face, x * y[nxt] - x[nxt] * y, len(start)) / 2)
        area += fa.sum()
        cen = np.column_stack([np.bincount(face, x, len(start)), np.bincount(face, y, len(start))]) / count[:, None]
        lo = np.full((len(start), 2), np.inf)
        np.minimum.at(lo, face, uv)
        hi = np.full((len(start), 2), -np.inf)
        np.maximum.at(hi, face, uv)
        data.append((o, uv, face, lab, cen, fa, lo, hi))
    unit = math.sqrt(area)
    for o, uv, face, lab, cen, fa, lo, hi in data:
        shift, k = np.zeros(len(lab), np.float32), 0
        order = np.argsort(lab, kind="stable")
        for isl in np.split(order, np.flatnonzero(np.diff(lab[order])) + 1):
            todo = [isl]
            while todo:
                f = todo.pop()
                ext = hi[f].max(0) - lo[f].min(0)
                a = int(ext[1] > ext[0])
                if len(f) > 3 and (ext[a] > BIG * unit or ext[a] > SMALL * unit and fa[f].sum() < FILL * ext[0] * ext[1]):
                    s = cen[f, a] < (cen[f, a].min() + cen[f, a].max()) / 2
                    if s.any() and not s.all():
                        todo += [f[s], f[~s]]
                        continue
                if len(f) < len(isl):
                    k += 1
                    shift[f] = k
        if k:
            step = np.ptp(uv, axis=0).max() + 1
            uv = uv + (shift[face] * step)[:, None] * np.array([1, 0], np.float32)
            o.data.uv_layers[0].data.foreach_set("uv", uv.astype(np.float32).ravel())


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
        bpy.ops.object.mode_set(mode="OBJECT")
        for o in obs:                                        # parts the player reads up close get more texels
            k = o.get("uv_scale", 1)
            if k != 1:
                for d in o.data.uv_layers[0].data:
                    d.uv = d.uv * k
        if s not in ("glass", "fx"):
            _split_big(obs)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.pack_islands(udim_source="CLOSEST_UDIM", rotate=True, scale=True, margin_method="FRACTION", margin=.0008, shape_method="AABB" if s in ("glass", "fx") else "CONCAVE")
        bpy.ops.object.mode_set(mode="OBJECT")
