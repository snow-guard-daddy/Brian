"""Replace the placeholder materials with one textured material per texture set."""
import bpy

from common import materials
from common.gbuffer import triangulate

STRENGTH = {"nav": 2, "strobe": 2.5, "formation": 1.5, "searchlight": 0}     # emissive multiplier; the searchlight starts switched off
GLASS = {"glass_cockpit": ((.020, .026, .028), .34), "glass_cabin": ((.014, .018, .019), .42), "glass_sensor": ((.006, .010, .013), .80)}   # colour, opacity for real-time engines


def _occlusion_group():
    """The Blender glTF exporter finds the occlusion texture through a node group with this exact name."""
    g = bpy.data.node_groups.get("glTF Material Output")
    if not g:
        g = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
        g.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    return g


def _image(path, data):
    im = bpy.data.images.load(str(path), check_existing=True)
    im.colorspace_settings.name = "Non-Color" if data else "sRGB"
    return im


def surface(name, tex, strength=0.0):
    """tex(channel) returns a file path. Only lights and the cockpit get the emissive texture (strength above 0 or a light):
    at a distance textures blur, and the glow would leak onto neighbouring paint."""
    m, nt, b = materials._principled(name)
    node = lambda ch, data: _tex(nt, _image(tex(ch), data))
    link = nt.links.new
    link(node("basecolor", False).outputs["Color"], b.inputs["Base Color"])
    orm, sep = node("orm", True), nt.nodes.new("ShaderNodeSeparateColor")
    link(orm.outputs["Color"], sep.inputs["Color"])
    link(sep.outputs["Green"], b.inputs["Roughness"])
    link(sep.outputs["Blue"], b.inputs["Metallic"])
    occ = nt.nodes.new("ShaderNodeGroup")
    occ.node_tree = _occlusion_group()
    link(sep.outputs["Red"], occ.inputs["Occlusion"])
    nm = nt.nodes.new("ShaderNodeNormalMap")
    link(node("normal", True).outputs["Color"], nm.inputs["Color"])
    link(nm.outputs["Normal"], b.inputs["Normal"])
    if tex("emissive").exists() and ("_light_" in name or strength):
        link(node("emissive", False).outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = strength
    return m


def _tex(nt, im):
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = im
    return t


def glass(name):
    """Alpha-blended glass for glTF and as a guide for the Unreal material."""
    col, a = GLASS[name]
    m, nt, b = materials._principled(name)
    b.inputs["Base Color"].default_value, b.inputs["Alpha"].default_value, b.inputs["Roughness"].default_value = (*col, 1), a, .04
    return m


def apply(ac, folder):
    """Every opaque part ends up with one material named after its texture set, plus one per kind of light it carries."""
    from mathutils import Vector
    pre = ac.raw["part_prefix"]
    for o in [o for o in bpy.data.objects if o.type == "MESH"]:
        triangulate(o)
        s, me = o["texture_set"], o.data
        if s in ("glass", "fx"):
            continue
        names, idx = [], []
        slots = [m.name for m in me.materials]
        for p in me.polygons:
            n = pre + s
            if slots[p.material_index].startswith("lens_"):
                near = sorted(((Vector(l["pos"]) - p.center).length, l["kind"]) for l in ac.lights.values())
                if near[0][0] < .30:
                    n += "_light_" + near[0][1]
            if n not in names:
                names.append(n)
            idx.append(names.index(n))
        me.materials.clear()
        for n in names:
            kind = n.partition("_light_")[2]
            me.materials.append(bpy.data.materials.get(n) or surface(n, lambda ch: folder / f"{pre}{s}_{ch}.png", STRENGTH.get(kind, 1.0 if s == "interior" else 0.0)))
        me.polygons.foreach_set("material_index", idx)
        me.update()
