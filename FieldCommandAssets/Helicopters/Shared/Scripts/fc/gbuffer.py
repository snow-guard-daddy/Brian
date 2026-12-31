"""Rasterise a texture set: for every texel, which part it belongs to and where it sits on the aircraft (metres, bind pose)."""
import math

import bpy     # must come first: it makes bmesh importable
import bmesh
import numpy as np
from PIL import Image, ImageDraw

EDGE_PX = 3      # width of the worn-edge mask, in texels at 4K


def triangulate(ob):
    """One fixed triangulation for baking and export, so every engine builds the same tangents."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3], quad_method="BEAUTY", ngon_method="BEAUTY")
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.validate()          # drops the odd sliver that triangulation folds onto its neighbour


def _get(coll, attr, shape, dtype=np.float32):
    a = np.empty(int(np.prod(shape)), dtype)
    coll.foreach_get(attr, a)
    return a.reshape(shape)


def rasterise(objs, n):
    """Returns a dict of flat arrays, one row per covered texel. idx is row * n + column, row 0 at the top."""
    tri_im, edge_im = Image.new("I", (n, n), -1), Image.new("L", (n, n), 0)
    draw, edraw = ImageDraw.Draw(tri_im), ImageDraw.Draw(edge_im)
    P, N, F, UV, part, mat = [], [], [], [], [], []
    names, mats, base = [], [], 0
    for ob in objs:
        me = ob.data
        nt = len(me.polygons)
        co = _get(me.vertices, "co", (len(me.vertices), 3))
        lv = _get(me.loops, "vertex_index", (nt, 3), np.int32)
        uv = _get(me.uv_layers[0].data, "uv", (nt, 3, 2)).copy()
        cn = np.array([c.vector for c in me.corner_normals], np.float32).reshape(nt, 3, 3)
        px = np.stack([uv[..., 0] * n - .5, (1 - uv[..., 1]) * n - .5], -1)
        for i, t in enumerate(px.tolist()):
            draw.polygon([tuple(t[0]), tuple(t[1]), tuple(t[2])], fill=base + i)
        # Convex edges sharper than 25 degrees, where paint wears first
        bm = bmesh.new()
        bm.from_mesh(me)
        lay = bm.loops.layers.uv[0]
        for e in bm.edges:
            if len(e.link_faces) == 2 and e.is_convex and e.calc_face_angle(0) > math.radians(25):
                for l in e.link_loops:
                    a, b = l[lay].uv, l.link_loop_next[lay].uv
                    edraw.line([(a.x * n, (1 - a.y) * n), (b.x * n, (1 - b.y) * n)], fill=255, width=max(1, round(EDGE_PX * n / 4096)))
        bm.free()
        P.append(co[lv]), N.append(cn), F.append(_get(me.polygons, "normal", (nt, 3))), UV.append(px)
        part.append(np.full(nt, len(names), np.int16))
        slot = [mats.index(m.name) if m.name in mats else (mats.append(m.name) or len(mats) - 1) for m in me.materials]
        mat.append(np.array(slot, np.int16)[_get(me.polygons, "material_index", (nt,), np.int32)])
        names.append(ob.name)
        base += nt
    P, N, F, UV, part, mat = (np.concatenate(a) for a in (P, N, F, UV, part, mat))
    tri = np.asarray(tri_im, np.int32).ravel()
    idx = np.flatnonzero(tri >= 0).astype(np.int32)
    t = tri[idx]
    q = np.stack([idx % n, idx // n], -1).astype(np.float32)
    a, b, c = UV[:, 0], UV[:, 1], UV[:, 2]
    e0, e1 = b - a, c - a
    det = e0[:, 0] * e1[:, 1] - e0[:, 1] * e1[:, 0]
    det[np.abs(det) < 1e-9] = 1e-9
    d = q - a[t]
    w1 = np.clip((d[:, 0] * e1[t, 1] - d[:, 1] * e1[t, 0]) / det[t], -.5, 1.5)
    w2 = np.clip((e0[t, 0] * d[:, 1] - e0[t, 1] * d[:, 0]) / det[t], -.5, 1.5)
    w = np.stack([1 - w1 - w2, w1, w2], -1).astype(np.float32)
    pos = np.einsum("ij,ijk->ik", w, P[t]).astype(np.float32)
    nor = np.einsum("ij,ijk->ik", np.clip(w, 0, 1), N[t]).astype(np.float32)
    nor /= np.maximum(np.linalg.norm(nor, axis=1, keepdims=True), 1e-6)
    area3 = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1)
    big = area3 > 1e-5
    density = float(np.median(np.sqrt(np.abs(det[big]) / area3[big])))     # texels per metre
    return {"n": n, "idx": idx, "P": pos, "N": nor, "part": part[t], "mat": mat[t], "names": names, "mats": mats, "density": density,
            "edge": np.asarray(edge_im).ravel()[idx].astype(np.float32) / 255}


def _join(obs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.hide_viewport = o.hide_render = False
        o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1:
        bpy.ops.object.join()
    obs[0].name = name
    return obs[0]


def bake_ao(groups, blockers, out, n=1024, samples=32, distance=1.2, near=.22):
    """Ambient occlusion with Cycles, baked twice: near contact, and the wide surroundings. A closed cabin is fully enclosed on the wide scale, which would
    make it black, so the wide part only darkens to 45 %. groups: {set name: objects}; blockers: objects that shade others.

    Parts are merged first, because Blender rebuilds the scene for every baked object. The scene is not usable afterwards."""
    sc = bpy.context.scene
    sc.render.engine, sc.cycles.device, sc.cycles.samples = "CYCLES", "CPU", samples
    sc.render.use_persistent_data = True
    sc.world = sc.world or bpy.data.worlds.new("w")
    todo = []
    for name, obs in groups.items():
        for solid in (True, False):
            g = [o for o in obs if (o in blockers) == solid]
            if g:
                todo.append((name, solid, g))
    todo = [(name, solid, _join(g, f"ao_{name}_{solid}")) for name, solid, g in todo]
    merged = {o for _, _, o in todo}
    for o in bpy.data.objects:
        if o.type == "MESH" and (o not in merged or o.name.endswith("False")):
            o.hide_render = o.hide_viewport = True
    got = {}
    for (reach, count), name in [(r, g) for r in ((near, max(16, samples // 2)), (distance, samples)) for g in groups]:
        sc.world.light_settings.distance, sc.cycles.samples = reach, count
        im = bpy.data.images.new("bake_" + name, n, n, float_buffer=True, is_data=True)
        for nm, solid, o in todo:
            if nm != name:
                continue
            o.hide_render = o.hide_viewport = False
            for m in o.data.materials:
                m.use_nodes = True
                node = m.node_tree.nodes.get("_bake") or m.node_tree.nodes.new("ShaderNodeTexImage")
                node.name, node.image = "_bake", im
                m.node_tree.nodes.active = node
            bpy.ops.object.select_all(action="DESELECT")
            o.select_set(True)
            bpy.context.view_layer.objects.active = o
            bpy.ops.object.bake(type="AO", margin=4, use_clear=solid or not any(a == name and b for a, b, _ in todo))
            o.hide_render = o.hide_viewport = not solid
        a = np.empty(n * n * 4, np.float32)
        im.pixels.foreach_get(a)
        a = a.reshape(n, n, 4)[::-1, :, 0].copy()
        got[name] = got[name] * (.45 + .55 * a) if name in got else a
        np.save(out / f"ao_{name}.npy", got[name].astype(np.float16))
        bpy.data.images.remove(im)
