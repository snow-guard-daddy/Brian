"""Swap placeholder materials for the painted texture sets."""
import bpy

from fc import materials, paths

LENS_GLOW = 1.2


def _tex(nt, path, data):
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(str(path), check_existing=True)
    t.image.colorspace_settings.name = "Non-Color" if data else "sRGB"
    return t


def _occlusion_group():
    """The Blender glTF exporter finds the occlusion texture through a node group with this exact name."""
    g = bpy.data.node_groups.get("glTF Material Output")
    if not g:
        g = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
        g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    return g


def surface(name, folder, stem, scheme, glow):
    m, nt, b = materials.principled(name)
    link, f = nt.links.new, lambda ch: folder / f"{stem}_{ch}.png"
    base = f("BaseColor_" + scheme)
    link(_tex(nt, base if base.exists() else f("BaseColor"), False).outputs["Color"], b.inputs["Base Color"])
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    link(_tex(nt, f("ORM"), True).outputs["Color"], sep.inputs["Color"])
    link(sep.outputs["Green"], b.inputs["Roughness"]), link(sep.outputs["Blue"], b.inputs["Metallic"])
    occ = nt.nodes.new("ShaderNodeGroup")
    occ.node_tree = _occlusion_group()
    link(sep.outputs["Red"], occ.inputs["Occlusion"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    link(_tex(nt, f("Normal"), True).outputs["Color"], nm.inputs["Color"]), link(nm.outputs["Normal"], b.inputs["Normal"])
    if f("Emissive").exists():
        link(_tex(nt, f("Emissive"), False).outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = glow
    return m


def material_name(key, s):
    return f"M_{paths.NAME[key]}_{s}"


def apply(objs, asset, scheme="OliveDrab", glow=LENS_GLOW):
    """One material per texture set. Glass and rotor blur keep their own."""
    for o in objs:
        s, key = o["set"], o.get("owner", asset)
        folder = paths.textures(key)
        if s in ("glass", "fx"):
            continue
        stem = f"T_{paths.NAME[key]}_{s}"
        if not (folder / f"{stem}_ORM.png").exists():
            continue
        n = material_name(key, s)
        mat = bpy.data.materials.get(n) or surface(n, folder, stem, scheme, glow)
        o.data.materials.clear()
        o.data.materials.append(mat)
        o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons))
        o.data.update()
