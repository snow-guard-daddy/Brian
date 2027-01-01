#!/usr/bin/env python3
"""Write the deliverables of one asset from its working .blend and texture sets.

    python export.py mh6 [blend,sk,lod,modules,anim,collision,glb,docs]

  Blender/<N>_Source.blend        textured, rigged, with modules, attachment empties, collision pieces and every clip
  Meshes/SK_<N>.fbx               one skinned mesh (LOD0) and its skeleton, no modules
  LODs/SK_<N>_LOD1..3.fbx         same skeleton, lighter meshes
  ModularParts/SM_<N>_<Module>[_<Bone>].fbx     static, pivot at its attachment point, UCX_ collision included; LODs/ holds _LOD1 and _LOD2
  Animations/A_<N>_<Clip>.fbx     skeleton only, one clip per file, 30 frames per second
  Collision/SM_<N>_Collision[_<Bone>].fbx       simple convex pieces for the aircraft itself
  Documentation/<N>_manifest.json, <N>_AttachPoints.csv
  ../Shared/PreviewGallery/models/<n>.glb       everything in one file with small textures

FBX files are in centimetres, +X forward, +Z up, no scale or rotation on any node.
"""
import csv
import importlib
import json
import math
import struct
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bpy                                              # noqa: E402
import bmesh                                            # noqa: E402
import numpy as np                                      # noqa: E402
from mathutils import Matrix, Vector                    # noqa: E402
from PIL import Image                                   # noqa: E402
from fc import kit, materials, model, paths, rig, textured, uv  # noqa: E402

CM = 100.0
# share of triangles kept, and the smallest loose piece (metres across) still shown
LODS = {1: (.50, .008), 2: (.20, .030), 3: (.055, .090)}
MODULE_LODS = {1: (.45, .010), 2: (.14, .035)}


class Job:
    def __init__(self, key):
        self.key, self.N = key, paths.NAME[key]
        self.dir = paths.ROOT / paths.FOLDER[key]
        self.mod = importlib.import_module(key)
        self.m = self.mod.spec()

    def open(self, scheme="OliveDrab", tex=True):
        """Fresh copy of the working file with final materials and everything visible."""
        bpy.ops.wm.open_mainfile(filepath=str(paths.work_blend(self.key)))
        self.meshes = [o for o in bpy.data.objects if o.type == "MESH"]
        for o in bpy.data.objects:
            o.hide_viewport = o.hide_render = False
        if tex:
            self.match()
            textured.apply(self.meshes, self.key, scheme)
        for mt in bpy.data.materials:
            if mt.name in materials.GLASS or mt.name == "rotor_blur":
                mt.name = {"glass": "M_Glass", "glass_dark": "M_Glass_Dark", "rotor_blur": "M_RotorBlur"}[mt.name]
        self.arm = bpy.data.objects.get("Armature")

    def match(self):
        """The painted sheets must belong to exactly this unwrapped model."""
        sets = {}
        for o in self.meshes:
            if o["set"] not in ("fx", "glass"):
                sets.setdefault((o.get("owner", self.key), o["set"]), []).append(o)
        for (k, s), objs in sets.items():
            f = paths.CACHE / f"ao_{k}" / f"{s}.json"
            if not f.exists() or json.loads(f.read_text()).get("layout") != uv.fingerprint(objs):
                sys.exit(f"{self.key}: texture set {k}/{s} was painted for another build of the model. Run texture.py {k} {s}")

    def parts(self, module, level=0):
        """Folder of a module's file. Cargo is sorted by resource; an aircraft keeps its modules together."""
        if self.key != "cargo":
            return self.dir / ("LODs" if level else "ModularParts")
        r = module.split("_")[1] if module.startswith("Cargo_") else ""
        d = self.dir / (r if r and (self.dir / r).is_dir() else "CargoEquipment")
        return d / "LODs" if level else d

    def body(self, level=0):
        return [o for o in self.meshes if not o["module"] and not o["fx"] and (o["lod"] >= level or not level)]


# ---------------------------------------------------------------- helpers
def select(objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.hide_viewport = False
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]


def fbx(objs, path, anim=False, types=("ARMATURE", "MESH")):
    path.parent.mkdir(parents=True, exist_ok=True)
    sc = bpy.context.scene
    sc.unit_settings.system, sc.unit_settings.scale_length = "METRIC", .01
    select(objs)
    bpy.ops.export_scene.fbx(filepath=str(path), use_selection=True, object_types=set(types), global_scale=1.0, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE", axis_forward="Y", axis_up="Z", bake_space_transform=False,
                             add_leaf_bones=False, primary_bone_axis="Y", secondary_bone_axis="X", use_armature_deform_only=False, mesh_smooth_type="FACE", use_tspace="MESH" in types, use_mesh_modifiers=False, colors_type="NONE", path_mode="STRIP",
                             bake_anim=anim, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False, bake_anim_use_all_actions=False, bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0)


def triangulate(ob):
    ob.modifiers.clear()
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
    flat = [f for f in bm.faces if f.calc_area() < 1e-10]           # slivers without area have no tangent and importers drop some of them
    if flat:
        bmesh.ops.delete(bm, geom=flat, context="FACES_ONLY")
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.validate()                  # drops a triangle that splitting laid exactly on its neighbour


def drop_small(ob, size):
    """Remove loose pieces smaller than `size` across."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    seen, gone = set(), []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, isl = [v], []
        seen.add(v.index)
        while stack:
            q = stack.pop()
            isl.append(q)
            for e in q.link_edges:
                w = e.other_vert(q)
                if w.index not in seen:
                    seen.add(w.index)
                    stack.append(w)
        c = np.array([q.co for q in isl])
        if np.linalg.norm(np.ptp(c, axis=0)) < size:
            gone += isl
    if gone and len(gone) < len(bm.verts):
        bmesh.ops.delete(bm, geom=gone, context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()


def reduce(ob, ratio, size):
    """Lighter version of a triangulated part. Seam vertices are welded first so the surface does not tear."""
    drop_small(ob, size)
    n = kit.tris(ob)
    if n < 40:
        return
    ratio = max(ratio, min(1, 24 / n))
    md = ob.modifiers.new("lod", "DECIMATE")
    md.ratio, md.use_collapse_triangulate = ratio, True
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    ob.modifiers.clear()
    old, ob.data = ob.data, me
    bpy.data.meshes.remove(old)
    # collapsing can leave two faces on the same three corners, or faces without area
    bm = bmesh.new()
    bm.from_mesh(me)
    seen, gone = set(), []
    for f in bm.faces:
        k = frozenset(v.index for v in f.verts)
        if k in seen or f.calc_area() < 1e-12:
            gone.append(f)
        seen.add(k)
    if gone:
        bmesh.ops.delete(bm, geom=gone, context="FACES")
        bm.to_mesh(me)
    bm.free()


def rejoin(objs, name):
    """Join parts into one object, keeping one vertex group per bone."""
    for o in objs:
        o.modifiers.clear()
        for g in list(o.vertex_groups):
            o.vertex_groups.remove(g)
        o.vertex_groups.new(name=o["bone"]).add(range(len(o.data.vertices)), 1.0, "REPLACE")
    if len(objs) > 1:
        with bpy.context.temp_override(active_object=objs[0], selected_editable_objects=objs):
            bpy.ops.object.join()
    ob = objs[0]
    ob.name = ob.data.name = name
    order = sorted(range(len(ob.data.materials)), key=lambda i: ob.data.materials[i].name)
    idx = np.empty(len(ob.data.polygons), np.int32)
    ob.data.polygons.foreach_get("material_index", idx)
    mats = [ob.data.materials[i] for i in order]
    names, remap = [], {}
    for new, i in enumerate(order):
        if ob.data.materials[i] not in names:
            names.append(ob.data.materials[i])
        remap[i] = names.index(ob.data.materials[i])
    ob.data.materials.clear()
    for x in names:
        ob.data.materials.append(x)
    ob.data.polygons.foreach_set("material_index", np.array([remap[i] for i in idx], np.int32))
    ob.data.update()
    return ob


def to_cm(objs, arm=None, pivot=None):
    """Bake a pivot shift and the change to centimetres into the data itself, so nodes stay clean."""
    M = Matrix.Scale(CM, 4) @ (pivot.inverted() if pivot else Matrix())
    for o in objs:
        w = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = Matrix()
        o.data.transform(M @ w)
        if o.data.has_custom_normals:
            o.data.update()
    if arm:
        arm.data.transform(Matrix.Scale(CM, 4))


def pieces(m, bone=None, module=None):
    """Collision shapes of one owner as point clouds, in the ground frame, metres."""
    s, out = m.stance_matrix(), []
    for c in m.collision:
        if c["module"] != module or (bone and c["bone"] != bone):
            continue
        if c["kind"] == "box":
            h = Vector(c["size"]) / 2
            r = Matrix.Translation(c["center"]) @ (Matrix.Rotation(math.radians(c["rot"][2]), 4, "Z") @ Matrix.Rotation(math.radians(c["rot"][1]), 4, "Y") @ Matrix.Rotation(math.radians(c["rot"][0]), 4, "X"))
            pts = [r @ Vector((h.x * a, h.y * b, h.z * d)) for a in (1, -1) for b in (1, -1) for d in (1, -1)]
        else:
            pts = [Vector(p) for p in c["points"]]
        out.append((c, [s @ p for p in pts]))
    return out


def hull(name, pts):
    """Convex collision piece. Points that lie on a line or plane of the others, or almost on each other, can leave dented slivers; they are dropped then."""
    size = max(max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3))

    def wrap(pts):
        bm = bmesh.new()
        for p in pts:
            bm.verts.new(p)
        r = bmesh.ops.convex_hull(bm, input=bm.verts)
        bmesh.ops.delete(bm, geom=list({g for g in r["geom_interior"] + r["geom_unused"] if isinstance(g, bmesh.types.BMVert)}), context="VERTS")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.normal_update()
        return bm
    bm = wrap(pts)
    for near, flat in ((1e-4, .1), (.001, .3), (.002, .6), (.004, 1.2), (.008, 2.0)):
        if all(e.is_convex or e.calc_face_angle(0) < .008 for e in bm.edges):
            break
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=size * near)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=size * near)
        bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(flat), verts=bm.verts, edges=bm.edges)
        keep = [v.co.copy() for v in bm.verts]
        bm.free()
        bm = wrap(keep)
    else:
        print(f"  {name}: still dented")
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- stages
def stage_blend(J):
    J.open()
    out = J.dir / "Blender" / f"{J.N}_Source.blend"
    out.parent.mkdir(parents=True, exist_ok=True)
    col = bpy.data.collections.new("Collision")
    bpy.context.scene.collection.children.link(col)
    for i, (c, pts) in enumerate(p for md in [None, *J.m.modules] for p in pieces(J.m, module=md)):
        h = hull(f"UCX_{J.N}_{c['module'] or 'Body'}_{c['name']}_{i:02d}", pts)
        bpy.context.scene.collection.objects.unlink(h)
        col.objects.link(h)
        h.display_type, h["bone"], h["use"] = "WIRE", c["bone"], c["use"]
        h.hide_render = True
        if J.arm and c["bone"] != "Root":
            h.parent, h.parent_type, h.parent_bone = J.arm, "BONE", c["bone"]
            bpy.context.view_layer.update()
            h.matrix_world = Matrix()
    if J.arm:
        for n in J.m.clips:
            rig.bake(J.arm, J.m, n)
        J.arm.animation_data_clear()
        rig.pose(J.arm, J.m, getattr(J.mod, "PARKED", {}))
    first = next(iter(J.m.configs.values()))["modules"] if J.m.configs else list(J.m.modules)
    for o in J.meshes:
        o.hide_viewport = o.hide_render = bool(o["fx"]) or bool(o["module"]) and o["module"] not in first
    vl = bpy.context.view_layer.layer_collection.children
    vl["Collision"].hide_viewport = True
    bpy.context.scene.render.fps = 30
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile(compress=True)


def skeletal(J, level):
    J.open()
    objs = J.body(level)
    for o in J.meshes:
        if o not in objs:
            bpy.data.objects.remove(o)
    for o in objs:
        triangulate(o)
        if level:
            reduce(o, *LODS[level])
    ob = rejoin(objs, f"SK_{J.N}" + (f"_LOD{level}" if level else ""))
    to_cm([ob], J.arm)
    ob.parent = J.arm
    ob.modifiers.new("Armature", "ARMATURE").object = J.arm
    out = J.dir / ("LODs" if level else "Meshes") / f"{ob.name}.fbx"
    fbx([J.arm, ob], out)
    return out.name, kit.tris(ob), len(ob.data.materials)


def stage_sk(J):
    return {"SK": skeletal(J, 0)}


def stage_lod(J):
    return {f"SK_LOD{i}": skeletal(J, i) for i in LODS}


def module_groups(J, name):
    """A module as separate static meshes, one per bone it moves with, each with its pivot."""
    base = J.m.modules[name]["socket"]
    g = {}
    for o in J.meshes:
        if o["module"] == name:
            g.setdefault(o["bone"], []).append(o)
    host = J.m.sockets[base]["parent"]
    out = {}
    for b, objs in g.items():
        if b == host or len(g) == 1:
            out[b] = (objs, J.m.socket_matrix(base), base, "")
        else:
            h = J.m.stance_matrix() @ Matrix.Translation(J.m.bones[b]["head"])
            out[b] = (objs, h, None, "_" + b)
    return out


def stage_modules(J, only=None):
    res = {}
    J.open()
    todo = [(n, b) for n in J.m.modules for b in module_groups(J, n)]
    fx = [o.name for o in J.meshes if o["fx"]]
    # keep pristine copies: every export works on duplicates and removes them again
    for n, b in todo:
        objs, piv, sock, suf = module_groups(J, n)[b]
        stem = f"SM_{J.N}_{n}{suf}"
        for level in (0, *MODULE_LODS):
            src = [o for o in objs if o["lod"] >= level or not level] or objs
            dup = [kit.copy(o) for o in src]
            for o, d in zip(src, dup):
                for k in ("bone", "lod"):
                    d[k] = o[k]
                d.matrix_world = o.matrix_world
                triangulate(d)
                if level:
                    reduce(d, *MODULE_LODS[level])
            ob = rejoin(dup, stem + (f"_LOD{level}" if level else ""))
            for g in list(ob.vertex_groups):
                ob.vertex_groups.remove(g)
            to_cm([ob], None, piv)
            extra = []
            if not level:
                for i, (c, pts) in enumerate(pieces(J.m, b if len(module_groups(J, n)) > 1 else None, n)):
                    extra.append(hull(f"UCX_{stem}_{i:02d}", [CM * (piv.inverted() @ p) for p in pts]))
            out = J.parts(n, level) / f"{ob.name}.fbx"
            fbx([ob, *extra], out, types=("MESH",))
            t = kit.tris(ob)
            if not level:
                sz = [round(v, 1) for v in ob.dimensions]
                res[stem] = {"module": n, "folder": str(J.parts(n).relative_to(J.dir)), "bone": b, "socket": sock, "pivot_ue_cm": model.ue_loc(piv.translation), "size_cm": sz, "tris": [t], "materials": [x.name for x in ob.data.materials], "collision_pieces": len(extra)}
            else:
                res[stem]["tris"].append(t)
            for o in [ob, *extra]:
                bpy.data.objects.remove(o)
    for n in fx:
        o = bpy.data.objects[n]
        b = o["bone"]
        d = kit.copy(o)
        d.matrix_world = o.matrix_world
        blur_uv(d, Vector(J.m.bones[b]["head"]), Vector(J.m.bones[b]["axis"]), J.m)
        triangulate(d)
        d.name = d.data.name = stem = f"SM_{J.N}_{o['part']}"
        piv = J.m.stance_matrix() @ Matrix.Translation(J.m.bones[b]["head"])
        to_cm([d], None, piv)
        fbx([d], J.dir / "ModularParts" / f"{stem}.fbx", types=("MESH",))
        res[stem] = {"module": "FX", "folder": "ModularParts", "bone": b, "socket": None, "pivot_ue_cm": model.ue_loc(piv.translation), "size_cm": [round(v, 1) for v in d.dimensions], "tris": [kit.tris(d)], "materials": [x.name for x in d.data.materials], "collision_pieces": 0}
        bpy.data.objects.remove(d)
    return {"modules": res}


def blur_uv(o, c, a, m):
    """u = radius from 0 at the inner edge to 1 at the tip, v = angle."""
    s = m.stance_matrix()
    c, a = s @ c, (s.to_3x3() @ a).normalized()
    u, w, _ = kit._frame(a)
    pts = [(v.co - c) - a * (v.co - c).dot(a) for v in o.data.vertices]
    r = [p.length for p in pts]
    lo, hi = min(r), max(r)
    uv = (o.data.uv_layers[0] if o.data.uv_layers else o.data.uv_layers.new(name="UVMap")).data
    for f in o.data.polygons:
        ang = [math.atan2(pts[o.data.loops[l].vertex_index].dot(w), pts[o.data.loops[l].vertex_index].dot(u)) / math.tau for l in f.loop_indices]
        for l, t in zip(f.loop_indices, ang):
            t = t + 1 if max(ang) - t > .5 else t
            uv[l].uv = ((r[o.data.loops[l].vertex_index] - lo) / (hi - lo), t)


def stage_anim(J):
    if not J.arm_exists:
        return {}
    J.open(tex=False)
    for o in J.meshes:
        bpy.data.objects.remove(o)
    arm = J.arm
    arm.data.transform(Matrix.Scale(CM, 4))
    sc, res = bpy.context.scene, {}
    sc.render.fps = 30
    for n, c in J.m.clips.items():
        act, last = rig.bake(arm, J.m, n, CM)
        sc.frame_start, sc.frame_end = 0, last
        out = J.dir / "Animations" / f"A_{J.N}_{n}.fbx"
        fbx([arm], out, anim=True, types=("ARMATURE",))
        res[n] = {"file": out.name, "frames": last, "fps": 30, "seconds": round(last / 30, 3), "loop": c["loop"], "use": c["use"]}
    return {"clips": res}


def stage_collision(J):
    if not J.arm_exists:
        return {}
    J.open(tex=False)
    for o in J.meshes:
        bpy.data.objects.remove(o)
    res = {}
    bones = []
    for c in J.m.collision:
        if not c["module"] and c["bone"] not in bones:
            bones.append(c["bone"])
    fixed = [b for b in bones if b in ("Root", "Fuselage")]
    groups = ([("", fixed, Matrix())] if fixed else []) + [("_" + b, [b], J.m.stance_matrix() @ Matrix.Translation(J.m.bones[b]["head"])) for b in bones if b not in fixed]
    for suf, bs, piv in groups:
        stem = f"SM_{J.N}_Collision{suf}"
        ps = [p for b in bs for p in pieces(J.m, b)]
        hs = [hull(f"UCX_{stem}_{i:02d}", [CM * (piv.inverted() @ p) for p in pts]) for i, (c, pts) in enumerate(ps)]
        vis = [kit.copy(h) for h in hs]
        body = kit.join(vis, stem)
        body.data.uv_layers.new(name="UVMap")
        fbx([body, *hs], J.dir / "Collision" / f"{stem}.fbx", types=("MESH",))
        res[stem] = {"bone": bs[0] if suf else "Root", "pivot_ue_cm": model.ue_loc(piv.translation), "pieces": [{"name": h.name, "part": c["name"], "use": c["use"]} for h, (c, _) in zip(hs, ps)]}
        for o in [body, *hs]:
            bpy.data.objects.remove(o)
    return {"collision": res}


def stage_glb(J):
    size = 1024
    clips = J.m.clips if J.arm_exists else {}
    tmp = paths.CACHE / f"web_{J.key}"
    tmp.mkdir(parents=True, exist_ok=True)
    out = paths.SHARED / "PreviewGallery" / "models"
    out.mkdir(parents=True, exist_ok=True)
    J.open()
    for mt in bpy.data.materials:                        # blended glass for the web
        if mt.name.startswith("M_Glass"):
            nt = mt.node_tree
            nt.nodes.clear()
            b, o = nt.nodes.new("ShaderNodeBsdfPrincipled"), nt.nodes.new("ShaderNodeOutputMaterial")
            b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Alpha"].default_value = (.02, .026, .026, 1), .04, .28
            nt.links.new(b.outputs[0], o.inputs[0])
            mt.surface_render_method = "BLENDED"
    for im in bpy.data.images:
        f = Path(bpy.path.abspath(im.filepath)) if im.filepath else None
        if not f or f.suffix != ".png" or not f.exists():
            continue
        a = Image.open(f).convert("RGB").resize((size, size), Image.BOX)
        q = tmp / (f.stem + ".jpg")
        if "_Normal" in f.stem:
            v = np.asarray(a, np.float32) / 127.5 - 1
            a = Image.fromarray(np.uint8(np.clip((v / np.linalg.norm(v, axis=2, keepdims=True) + 1) * 127.5 + .5, 0, 255)))
        a.save(q, quality=84, subsampling=0)
        im.filepath = str(q)
        im.reload()
    for o in J.meshes:
        for k in [k for k in o.keys() if k not in ("part", "module", "fx", "bone")]:
            del o[k]
        if not J.arm:
            continue
    if J.arm:
        for n in clips:
            rig.bake(J.arm, J.m, n)
        J.arm.animation_data_clear()
        ad = J.arm.animation_data_create()
        for n in clips:                                  # one track per clip; the exporter names each animation after its track
            tr = ad.nla_tracks.new()
            tr.name = n
            st = tr.strips.new(n, 0, bpy.data.actions[n])
            st.name = n
            tr.mute = True
        rig.pose(J.arm, J.m, {})
    for o in list(bpy.data.objects):
        if o.type == "EMPTY":
            bpy.data.objects.remove(o)
    glb = out / f"{J.key}.glb"
    bpy.context.scene.render.fps = 30                    # key times are written in seconds of this rate
    bpy.ops.export_scene.gltf(filepath=str(glb), export_yup=True, export_skins=True, export_apply=False, export_extras=True, export_tangents=False, export_image_format="AUTO", export_vertex_color="NONE",
                              export_animations=bool(clips), export_animation_mode="NLA_TRACKS", export_optimize_animation_size=True, export_force_sampling=True, export_frame_step=1, export_bake_animation=False)
    return {"glb": {"file": glb.name, "mb": round(glb.stat().st_size / 1e6, 1)}}


def stage_docs(J):
    """Manifest with every attachment point, bone, module, configuration and clip, in Unreal units."""
    m, S = J.m, J.m.stance_matrix()
    J.open(tex=False)
    rest = {b.name: b.matrix_local.copy() for b in J.arm.data.bones} if J.arm else {}
    socks = []
    for n, s in m.sockets.items():
        w = m.socket_matrix(n)
        rel = rest[s["parent"]].inverted() @ w if s["parent"] in rest else w
        socks.append({"name": n, "bone": s["parent"], "use": s["use"], "location_cm": model.ue_loc(w.translation), "rotation_rpy_deg": model.ue_rot(w), "bone_relative_location_cm": model.ue_loc(rel.translation), "bone_relative_rotation_rpy_deg": model.ue_rot(rel)})
    bones = [{"name": n, "parent": b["parent"], "head_cm": model.ue_loc(S @ Vector(b["head"])) if n != "Root" else [0, 0, 0], "axis": [round(v, 4) + 0.0 for v in (lambda a: (a.x, -a.y, a.z))(S.to_3x3() @ Vector(b["axis"]))]} for n, b in m.bones.items()]
    sets = {}
    for s, d in m.sets.items():
        own = d["owner"]
        f = sorted(paths.textures(own).glob(f"T_{paths.NAME[own]}_{s}_*.png"))
        info = paths.CACHE / f"ao_{own}" / f"{s}.json"
        sets[textured.material_name(own, s)] = {"use": d["use"], "folder": str(paths.textures(own).relative_to(paths.ROOT)), "files": [x.name for x in f], **(json.loads(info.read_text()) if info.exists() else {})}
    doc = {"asset": J.N, "title": m.title, "units": "Unreal: centimetres, X forward, Y right, Z up; rotations are roll, pitch, yaw in degrees", "ground_stance_nose_up_deg": m.stance,
           "dimensions_m": m.dims, "bones": bones, "channels": {n: {"drives": [[d[0], d[1], d[3]] for d in c["drives"]], "min": c["lo"], "max": c["hi"]} for n, c in m.channels.items()}, "attach_points": socks,
           "modules": m.modules, "configurations": m.configs, "materials": sets, "clips": {n: {k: c[k] for k in ("seconds", "loop", "use")} for n, c in m.clips.items()}}
    d = J.dir / "Documentation"
    d.mkdir(parents=True, exist_ok=True)
    old = d / f"{J.N}_manifest.json"
    prev = json.loads(old.read_text()) if old.exists() else {}
    doc["export"] = prev.get("export", {})
    old.write_text(json.dumps(doc, indent=1))
    with open(d / f"{J.N}_AttachPoints.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Name", "ParentBone", "X_cm", "Y_cm", "Z_cm", "Roll", "Pitch", "Yaw", "RelX_cm", "RelY_cm", "RelZ_cm", "RelRoll", "RelPitch", "RelYaw", "Purpose"])
        for s in socks:
            w.writerow([s["name"], s["bone"], *s["location_cm"], *s["rotation_rpy_deg"], *s["bone_relative_location_cm"], *s["bone_relative_rotation_rpy_deg"], s["use"]])
    md = J.dir / "Materials"
    md.mkdir(exist_ok=True)
    (md / f"{J.N}_materials.json").write_text(json.dumps(sets, indent=1))


STAGES = {"blend": stage_blend, "sk": stage_sk, "lod": stage_lod, "modules": stage_modules, "anim": stage_anim, "collision": stage_collision, "glb": stage_glb, "docs": stage_docs}


def main(key, what="all"):
    J = Job(key)
    J.arm_exists = len(J.m.bones) > 1
    todo = list(STAGES) if what == "all" else what.split(",")
    res = {}
    for s in todo:
        if s in ("sk", "lod") and not J.arm_exists:
            continue
        t = time.time()
        res.update(STAGES[s](J) or {})
        print(f"  {key} {s}: {time.time() - t:.0f} s", flush=True)
    f = paths.CACHE / f"export_{key}"
    f.mkdir(exist_ok=True)
    for k, v in res.items():
        (f / f"{k}.json").write_text(json.dumps(v))
    man = J.dir / "Documentation" / f"{J.N}_manifest.json"
    if "docs" in todo or what == "all":
        d = json.loads(man.read_text())
        d["export"] = {x.stem: json.loads(x.read_text()) for x in sorted(f.glob("*.json"))}
        man.write_text(json.dumps(d, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])
