"""Preview materials. Names match the 'material' field in the spec; Phase 3 replaces them with baked textures."""
import bpy

# name: (base colour linear RGB, metallic, roughness)
PALETTE = {
    "paint_olive": ((0.036, 0.040, 0.027), 0.0, 0.62),
    "paint_green": ((0.040, 0.047, 0.032), 0.0, 0.62),
    "metal_dark": ((0.030, 0.031, 0.032), 0.6, 0.48),
    "metal_bare": ((0.42, 0.41, 0.39), 1.0, 0.34),
    "rotor_blade": ((0.016, 0.017, 0.016), 0.0, 0.55),
    "rubber": ((0.012, 0.012, 0.012), 0.0, 0.82),
    "exhaust_metal": ((0.050, 0.047, 0.042), 0.5, 0.66),
    "interior_dark": ((0.030, 0.031, 0.031), 0.0, 0.75),
    "crew": ((0.075, 0.078, 0.050), 0.0, 0.88),
    "seal_black": ((0.008, 0.008, 0.008), 0.0, 0.7),
    "marking_yellow": ((0.62, 0.36, 0.02), 0.0, 0.55),
}
# Tint per surface crossed; every pane has two surfaces.
GLASS = {"glass_cockpit": (0.92, 0.95, 0.94), "glass_cabin": (0.84, 0.88, 0.87), "glass_sensor": (0.50, 0.57, 0.60)}
LENS = {"lens_red": (0.8, 0.02, 0.01), "lens_green": (0.02, 0.55, 0.10), "lens_white": (0.8, 0.8, 0.75)}


def _principled(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree, next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def get(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m, nt, b = _principled(name)
    if name in GLASS:
        # Thin pane for offline renders: tinted see-through plus a Fresnel reflection, no refraction noise.
        # Phase 3 exports its own engine glass material; only the slot name matters to glTF and Unreal.
        tr, gl = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeBsdfAnisotropic")
        fr, mix = nt.nodes.new("ShaderNodeFresnel"), nt.nodes.new("ShaderNodeMixShader")
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        tr.inputs["Color"].default_value = (*GLASS[name], 1)
        gl.inputs["Roughness"].default_value = 0.02
        fr.inputs["IOR"].default_value = 1.5
        nt.links.new(fr.outputs["Fac"], mix.inputs[0])
        nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
        nt.links.new(gl.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
        nt.nodes.remove(b)
    elif name in LENS:
        b.inputs["Base Color"].default_value = (*LENS[name], 1)
        b.inputs["Roughness"].default_value = 0.15
        b.inputs["Emission Color"].default_value = (*LENS[name], 1)
        b.inputs["Emission Strength"].default_value = 0.6
    elif name == "rotor_blur":
        b.inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1)
        b.inputs["Alpha"].default_value = 0.12
    else:
        col, metal, rough = PALETTE[name]
        b.inputs["Metallic"].default_value = metal
        # Low-frequency tone variation and fine roughness breakup, so nothing reads as flat plastic.
        co = nt.nodes.new("ShaderNodeTexCoord")
        n1, n2 = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexNoise")
        n1.inputs["Scale"].default_value, n1.inputs["Detail"].default_value = 1.7, 6
        n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value = 24, 4
        ramp, rr = nt.nodes.new("ShaderNodeMapRange"), nt.nodes.new("ShaderNodeMapRange")
        ramp.inputs["To Min"].default_value, ramp.inputs["To Max"].default_value = 0.72, 1.28
        rr.inputs["To Min"].default_value, rr.inputs["To Max"].default_value = max(0.05, rough - 0.10), min(1, rough + 0.10)
        mul = nt.nodes.new("ShaderNodeVectorMath")
        mul.operation = "SCALE"
        mul.inputs[0].default_value = col
        for n in (n1, n2):
            nt.links.new(co.outputs["Object"], n.inputs["Vector"])
        nt.links.new(n1.outputs["Fac"], ramp.inputs["Value"])
        nt.links.new(n2.outputs["Fac"], rr.inputs["Value"])
        nt.links.new(ramp.outputs["Result"], mul.inputs["Scale"])
        nt.links.new(mul.outputs["Vector"], b.inputs["Base Color"])
        nt.links.new(rr.outputs["Result"], b.inputs["Roughness"])
    return m


def assign(ob, names):
    """Replace material slots; names[i] is used by faces with material_index i."""
    idx = [p.material_index for p in ob.data.polygons]
    ob.data.materials.clear()
    for n in names:
        ob.data.materials.append(get(n))
    ob.data.polygons.foreach_set("material_index", [min(i, len(names) - 1) for i in idx])
    # Drop slots nobody uses
    used = sorted({p.material_index for p in ob.data.polygons})
    keep = [names[i] for i in used]
    remap = {o: n for n, o in enumerate(used)}
    idx = [remap[p.material_index] for p in ob.data.polygons]
    ob.data.materials.clear()
    for n in keep:
        ob.data.materials.append(get(n))
    ob.data.polygons.foreach_set("material_index", idx)
    ob.data.update()
