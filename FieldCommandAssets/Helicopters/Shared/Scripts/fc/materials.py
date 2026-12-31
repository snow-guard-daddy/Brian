"""Preview materials, used until a texture set is painted. Colours are linear RGB."""
import bpy

from fc.model import SLOTS

PALETTE = {
    "paint": ((.040, .044, .030), 0, .62), "paint_dark": ((.022, .023, .022), 0, .6), "interior": ((.085, .090, .088), 0, .66), "seal": ((.010, .010, .010), 0, .7),
    "metal_dark": ((.034, .035, .036), .6, .46), "metal_bare": ((.42, .41, .39), 1, .34), "webbing": ((.075, .073, .045), 0, .92), "screen": ((.006, .008, .009), 0, .12),
    "yellow": ((.55, .32, .02), 0, .55), "rubber": ((.014, .014, .014), 0, .85), "wood": ((.36, .23, .12), 0, .8), "cushion": ((.022, .023, .021), 0, .9),
    "red": ((.36, .02, .015), 0, .5), "copper": ((.45, .24, .10), 1, .4), "blade": ((.016, .017, .016), 0, .55), "exhaust": ((.07, .06, .05), .7, .55), "floor": ((.06, .062, .06), .3, .55),
    "steel": ((.20, .20, .20), 1, .42), "aluminum": ((.60, .61, .62), 1, .30), "tarp": ((.060, .065, .040), 0, .85), "cardboard": ((.30, .19, .10), 0, .9), "plastic": ((.03, .032, .033), 0, .45),
    "liner": ((.13, .135, .125), 0, .9), "mannequin": ((.35, .33, .30), 0, .8), "crate": ((.050, .055, .034), 0, .7), "blue": ((.03, .09, .22), 0, .45), "white": ((.7, .7, .68), 0, .5),
}
GLASS = {"glass": (.93, .955, .945), "glass_dark": (.55, .60, .62)}
LENS = {"lens_red": (.75, .02, .01), "lens_green": (.02, .5, .1), "lens_white": (.75, .75, .7)}


def principled(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree, next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def get(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, nt, b = principled(name)
    if name in GLASS:                 # thin pane: tinted see-through plus a Fresnel reflection, no refraction
        tr, gl = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfAnisotropic")
        fr, mix = nt.nodes.new("ShaderNodeFresnel"), nt.nodes.new("ShaderNodeMixShader")
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        tr.inputs["Color"].default_value, gl.inputs["Roughness"].default_value, fr.inputs["IOR"].default_value = (*GLASS[name], 1), .02, 1.45
        for a, c in ((fr.outputs["Fac"], mix.inputs[0]), (tr.outputs["BSDF"], mix.inputs[1]), (gl.outputs["BSDF"], mix.inputs[2]), (mix.outputs["Shader"], out.inputs["Surface"])):
            nt.links.new(a, c)
        # Seen from inside the pane, Blender inverts the index and grazing views turn into black mirrors. Undo that on back faces.
        ge, mr = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value, mr.inputs["To Max"].default_value = 1.45, 1 / 1.45
        nt.links.new(ge.outputs["Backfacing"], mr.inputs["Value"]), nt.links.new(mr.outputs["Result"], fr.inputs["IOR"])
        nt.nodes.remove(b)
    elif name in LENS:
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (*LENS[name], 1), .12
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = (*LENS[name], 1), .15
    elif name == "rotor_blur":
        b.inputs["Base Color"].default_value, b.inputs["Alpha"].default_value = (.02, .02, .02, 1), .12
    else:
        col, metal, rough = PALETTE[name]
        b.inputs["Base Color"].default_value, b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = (*col, 1), metal, rough
    return m


def assign(ob, main):
    """Turn face indices into named material slots and drop the unused ones."""
    names = [main, *SLOTS[1:]]
    idx = [p.material_index for p in ob.data.polygons]
    used = sorted(set(idx))
    ob.data.materials.clear()
    for i in used:
        ob.data.materials.append(get(names[i]))
    at = {u: j for j, u in enumerate(used)}
    ob.data.polygons.foreach_set("material_index", [at[i] for i in idx])
    ob.data.update()
