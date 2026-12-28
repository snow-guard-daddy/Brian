#!/usr/bin/env python3
"""Put the textures on a built helicopter and export it.

    python export.py uh60m            textured .blend, .glb and both .fbx files
    python export.py uh60m blend      only the textured .blend

Writes, under export/:
  blend/<aircraft>_textured.blend     the model with its 4K textures; every other file comes from this one
  glb/<aircraft>.glb                  everything in one file with 2K textures, for the Three.js viewer
  fbx/SK_<aircraft>.fbx               armature and moving parts, for an Unreal skeletal mesh
  fbx/SM_<aircraft>.fbx               fixed parts as separate meshes, for Unreal static meshes
"""
import json
import struct
import sys
import tempfile
import time
from pathlib import Path

import bpy
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import textured            # noqa: E402
from common.spec import Aircraft      # noqa: E402

OUT = HERE.parent / "export"
GLB_SIZE = 2048


def small_textures(src, dst):
    """2K copies for the web. Normals and lights stay lossless."""
    for f in src.glob("*.png"):
        im = Image.open(f)
        ch = f.stem.rpartition("_")[2]
        size = GLB_SIZE // 2 if ch == "heatmask" else GLB_SIZE
        im = im.resize((size, size), Image.BOX)
        if ch == "normal":
            v = np.asarray(im, np.float32) / 127.5 - 1
            im = Image.fromarray(np.uint8(np.clip((v / np.linalg.norm(v, axis=2, keepdims=True) + 1) * 127.5 + .5, 0, 255)))
        if ch in ("normal", "emissive"):
            im.save(dst / f"{f.stem}.png", optimize=True)
        else:
            im.save(dst / f"{f.stem}.jpg", quality=88, subsampling=0)


def add_heatmasks(glb, folder, pre):
    """glTF has no slot for a heat mask. Append them as ordinary textures and point to each from its material's extras."""
    b = glb.read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    j, blob = json.loads(b[20:20 + n]), bytearray(b[28 + n:])
    views, made = j["bufferViews"], {}
    for m in j["materials"]:
        s = m["name"].partition("_light_")[0]
        f = folder / f"{s}_heatmask.jpg"
        if not f.exists():
            continue
        if s not in made:
            blob += b"\0" * (-len(blob) % 4)
            data = f.read_bytes()
            views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)})
            blob += data
            j["images"].append({"bufferView": len(views) - 1, "mimeType": "image/jpeg", "name": f.stem})
            j["textures"].append({"sampler": 0, "source": len(j["images"]) - 1})
            made[s] = len(j["textures"]) - 1
        m.setdefault("extras", {})["heatmask_texture"] = made[s]
    blob += b"\0" * (-len(blob) % 4)
    j["buffers"][0]["byteLength"] = len(blob)
    t = json.dumps(j, separators=(",", ":")).encode()
    t += b" " * (-len(t) % 4)
    glb.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(t) + len(blob)) + struct.pack("<I4s", len(t), b"JSON") + t + struct.pack("<I4s", len(blob), b"BIN\0") + blob)


def tag(ac, meshes):
    for o in meshes:
        p = ac.parts[o.name]
        for k in [k for k in o.keys() if k not in ("render_class", "texture_set")]:
            del o[k]
        o["heat_off"], o["heat_idle"], o["heat_flight"], o["heat_tau_s"] = (float(p["heat"][k]) for k in ("off", "idle", "flight", "tau_s"))
        if p.get("optional"):
            o["optional"], o["shown_by_default"] = p["optional"], p["optional"] in ac.raw["default_options"]


def heat_colours(ac, meshes):
    """Vertex colour R, G, B = part heat off, idle, in flight. A skeletal mesh merges its parts, so each vertex carries its own values."""
    for o in meshes:
        h = ac.parts[o.name]["heat"]
        a = o.data.color_attributes.new("heat", "FLOAT_COLOR", "CORNER")
        a.data.foreach_set("color", np.tile(np.array([h["off"], h["idle"], h["flight"], 1], np.float32), len(o.data.loops)))
        o.data.color_attributes.active_color = a


def main(key, what="all"):
    t0 = time.time()
    ac, pre = Aircraft(key), None
    pre = ac.raw["part_prefix"]
    tex = OUT / "textures" / key
    bpy.ops.wm.open_mainfile(filepath=str(OUT / "blend" / f"{key}.blend"))
    textured.apply(ac, tex)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    tag(ac, meshes)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    out = OUT / "blend" / f"{key}_textured.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_mainfile(compress=True)
    print(f"  saved {out.name}, {time.time() - t0:.0f} s", flush=True)
    if what == "blend":
        return
    for d in ("glb", "fbx"):
        (OUT / d).mkdir(exist_ok=True)
    for o in bpy.data.objects:
        o.hide_viewport = o.hide_render = False
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")

    # FBX first: it needs the heat vertex colours, which glTF viewers would multiply into the paint
    heat_colours(ac, meshes)
    moving = [o for o in meshes if ac.parts[o.name]["bone"] != "root"]
    fixed = [o for o in meshes if o not in moving]
    for name, obs in (("SK", [arm, *moving]), ("SM", fixed)):
        bpy.ops.object.select_all(action="DESELECT")
        for o in obs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = obs[0]
        bpy.ops.export_scene.fbx(filepath=str(OUT / "fbx" / f"{name}_{key}.fbx"), use_selection=True, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False, bake_anim=False,
                                 mesh_smooth_type="FACE", apply_scale_options="FBX_SCALE_UNITS", use_tspace=True, colors_type="LINEAR", path_mode="STRIP")
    for o in meshes:
        o.data.color_attributes.remove(o.data.color_attributes["heat"])

    # glTF: same scene, with 2K textures and blended glass
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        small_textures(tex, tmp)
        for im in bpy.data.images:
            f = next(iter(tmp.glob(Path(im.filepath).stem + ".*")), None) if im.filepath else None
            if f:
                im.filepath = str(f)
                im.reload()
        for n in textured.GLASS:
            old = bpy.data.materials.get(n)
            if old:
                old.name = n + "_render"
                old.user_remap(textured.glass(n))
        glb = OUT / "glb" / f"{key}.glb"
        bpy.ops.export_scene.gltf(filepath=str(glb), export_yup=True, export_skins=True, export_apply=False, export_extras=True, export_tangents=False, export_image_format="AUTO", export_vertex_color="NONE")
        add_heatmasks(glb, tmp, pre)
    print(f"exported {key} in {time.time() - t0:.0f} s: " + ", ".join(f"{f.name} {f.stat().st_size / 1e6:.1f} MB" for f in (glb, OUT / "fbx" / f"SK_{key}.fbx", OUT / "fbx" / f"SM_{key}.fbx")))


if __name__ == "__main__":
    main(*(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]))
