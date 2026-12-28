#!/usr/bin/env python3
"""Check the textures and exported files of one aircraft against shared/helo_spec.json.

    python check_export.py uh60m             every group, in parallel
    python check_export.py uh60m textures    one group: textures, glb, fbx
"""
import json
import struct
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = HERE.parent / "export"
GROUPS = ("textures", "glb", "fbx")
SETS = ("hull", "tail", "upper", "stores", "mechanical", "rotors", "interior")
results = []


def ok(cond, name, detail=""):
    results.append(bool(cond))
    print(f"  {'pass' if cond else 'FAIL'}  {name}{'  ' + str(detail) if detail else ''}")


def spec(key):
    d = json.loads((HERE.parent / "shared" / "helo_spec.json").read_text())
    return d, d["aircraft"][key]


def textures(key):
    import numpy as np
    from PIL import Image
    d, ac = spec(key)
    n, pre = d["textures"]["resolution"], ac["part_prefix"]
    lit = set()
    for s in SETS:
        im = {}
        for ch in d["textures"]["channels"]:
            f = OUT / "textures" / key / f"{pre}{s}_{ch}.png"
            if f.exists():
                im[ch] = Image.open(f)
        need = {c for c in d["textures"]["channels"] if c != "emissive"}
        ok(need <= set(im) and all(i.size == (n, n) for i in im.values()), f"{s}: every channel present at {n} px", sorted(need - set(im)))
        small = {c: np.asarray(i.reduce(4) if c != "normal" else i.crop((0, 0, n, n)).resize((n // 4, n // 4), Image.NEAREST)).astype(np.float32) / 255 for c, i in im.items()}
        b = small["basecolor"]
        lin = np.where(b <= .04045, b / 12.92, ((b + .055) / 1.055) ** 2.4)
        ok(.008 < np.median(lin) < .5 and lin.max() < .95, f"{s}: base colour inside the physical range", f"median {np.median(lin):.3f}, max {lin.max():.2f}")
        ok(b.std() > .01, f"{s}: base colour is not flat", f"spread {b.std():.3f}")
        v = small["normal"] * 2 - 1
        L = np.linalg.norm(v, axis=2)
        ok(np.abs(L - 1).max() < .03 and v[..., 2].min() > .3, f"{s}: normals are unit length and face outward", f"steepest {np.degrees(np.arccos(np.clip((v[..., 2] / L).min(), -1, 1))):.0f} deg")
        ok(abs(v[..., 0].mean()) < .01 and abs(v[..., 1].mean()) < .01, f"{s}: normals have no overall tilt")
        r, m = small["orm"][..., 1], small["orm"][..., 2]
        ok(r.min() > .02 and r.max() <= 1, f"{s}: roughness range", f"{r.min():.2f} to {r.max():.2f}")
        ok(m.max() > .8 or s in ("interior", "stores"), f"{s}: has worn bare metal", f"max metallic {m.max():.2f}")
        if "emissive" in im:
            lit.add(s)
    ok({"hull", "tail", "interior"} & lit and len(lit) >= 3, "lights and cockpit displays glow", sorted(lit))


def read_glb(path):
    b = path.read_bytes()
    n = struct.unpack_from("<I", b, 12)[0]
    return json.loads(b[20:20 + n]), b[28 + n:], len(b), struct.unpack_from("<I", b, 8)[0]


def glb(key):
    import numpy as np
    from io import BytesIO
    from PIL import Image
    d, ac = spec(key)
    pre = ac["part_prefix"]
    j, blob, size, stated = read_glb(OUT / "glb" / f"{key}.glb")
    parts, bones = {p["name"]: p for p in ac["parts"]}, {b["name"]: b for b in ac["bones"]}
    nodes = {n["name"]: i for i, n in enumerate(j["nodes"])}
    ok(size == stated and size < 60e6, "file is complete", f"{size / 1e6:.1f} MB")
    ok(set(parts) <= set(nodes), "every part is a named node", sorted(set(parts) - set(nodes))[:4])
    ok(set(bones) <= set(nodes), "every bone is a named node", sorted(set(bones) - set(nodes))[:4])
    bad = [p for p in parts if any(abs(j["nodes"][nodes[p]].get("extras", {}).get(f"heat_{s}", -1) - parts[p]["heat"][s]) > 1e-5 for s in ("off", "idle", "flight"))]
    ok(not bad, "every part carries its heat values", bad[:4])
    opt = [p for p in parts if parts[p].get("optional") and j["nodes"][nodes[p]].get("extras", {}).get("optional") != parts[p]["optional"]]
    ok(not opt, "optional parts are tagged", opt[:4])
    # World position of each joint: walk the node tree
    parent = {c: i for i, n in enumerate(j["nodes"]) for c in n.get("children", [])}

    def local(n):
        if "matrix" in n:
            return np.array(n["matrix"]).reshape(4, 4).T
        x, y, z, w = n.get("rotation", (0, 0, 0, 1))
        m = np.eye(4)
        m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(n.get("scale", (1, 1, 1)))
        m[:3, 3] = n.get("translation", (0, 0, 0))
        return m

    def world(i):
        m = local(j["nodes"][i])
        while i in parent:
            i = parent[i]
            m = local(j["nodes"][i]) @ m
        return m
    worst = max(np.abs(world(nodes[b])[:3, 3] - np.array([h[0], h[2], -h[1]])).max() for b, h in ((b, bones[b]["head"]) for b in bones))
    ok(worst < 1e-3, "every bone sits at (x, z, -y) of its spec position", f"worst {worst * 1000:.2f} mm")
    # Local +Y of each bone is still the motion axis
    off = [b for b in bones if bones[b].get("dofs") and b != "swashplate_fixed" and not bones[b].get("aim_at")
           and np.dot(world(nodes[b])[:3, 1], (lambda a: (a[0], a[2], -a[1]))(np.array(bones[b]["dofs"][0]["axis"]) / np.linalg.norm(bones[b]["dofs"][0]["axis"]))) < .9999]
    ok(not off, "bone local +Y is still the motion axis", off[:4])
    mats = {m["name"]: m for m in j["materials"]}
    ok({pre + s for s in SETS} <= set(mats), "one material per texture set", f"{len(mats)} materials")
    ok({m for m in mats if m.startswith("glass")} and all(mats[m].get("alphaMode") == "BLEND" for m in mats if m.startswith("glass")), "glass is blended")
    full = [pre + s for s in SETS if not ("baseColorTexture" in mats[pre + s]["pbrMetallicRoughness"] and "metallicRoughnessTexture" in mats[pre + s]["pbrMetallicRoughness"] and "normalTexture" in mats[pre + s] and "occlusionTexture" in mats[pre + s] and "heatmask_texture" in mats[pre + s].get("extras", {}))]
    ok(not full, "colour, roughness, normal, occlusion and heat mask are all linked", full)
    kinds = {m.partition("_light_")[2] for m in mats if "_light_" in m}
    ok(kinds == {l["kind"] for l in ac["lights"]}, "each kind of light has its own material", sorted(kinds))
    glow = {m for m in mats if "emissiveTexture" in mats[m]}
    ok(glow == {m for m in mats if "_light_" in m or m == pre + "interior"}, "only lights and cockpit displays can glow", sorted(glow ^ {m for m in mats if "_light_" in m or m == pre + "interior"}))
    ok(not [m for m in mats if m.startswith(("paint", "metal", "lens", "interior_dark", "seal", "rubber"))], "no placeholder materials left")
    bad = []
    for im in j["images"]:
        v = j["bufferViews"][im["bufferView"]]
        i = Image.open(BytesIO(blob[v["byteOffset"]:v["byteOffset"] + v["byteLength"]]))
        i.load()
        if i.size[0] not in (1024, 2048):
            bad.append((im["name"], i.size))
    ok(not bad, "every embedded image opens", f"{len(j['images'])} images" if not bad else bad)
    ok(all("NORMAL" in p["attributes"] and "TEXCOORD_0" in p["attributes"] and "COLOR_0" not in p["attributes"] for m in j["meshes"] for p in m["primitives"]), "meshes have normals and UVs, and no stray vertex colours")
    tris = sum(j["accessors"][p["indices"]]["count"] // 3 for m in j["meshes"] for p in m["primitives"])
    print(f"  info  {tris:,} triangles, {sum(len(m['primitives']) for m in j['meshes'])} draw calls")


def fbx(key):
    import bpy
    import numpy as np
    d, ac = spec(key)
    parts, bones = {p["name"]: p for p in ac["parts"]}, {b["name"]: b for b in ac["bones"]}
    moving = {p for p in parts if parts[p]["bone"] != "root"}
    for kind, want in (("SK", moving), ("SM", set(parts) - moving)):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        f = OUT / "fbx" / f"{kind}_{key}.fbx"
        bpy.ops.import_scene.fbx(filepath=str(f), colors_type="LINEAR")
        me = {o.name: o for o in bpy.data.objects if o.type == "MESH"}
        ok(set(me) == want, f"{kind}: holds exactly its own parts", f"{len(me)} parts, {f.stat().st_size / 1e6:.1f} MB")
        co = lambda o: np.array([o.matrix_world @ v.co for v in o.data.vertices])
        big = "main_blade_1" if kind == "SK" else "fuselage"
        v = co(me[ac["part_prefix"] + big])
        if kind == "SK":
            ok(abs(v[:, 0].min() + ac["dimensions"]["main_rotor_diameter"]["value"] / 2) < .03, "SK: blade tip where the spec puts it", f"x {v[:, 0].min():.3f} m")
            arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
            a = arms[0]
            ok(len(arms) == 1 and {b.name for b in a.data.bones} == set(bones), "SK: every spec bone, nothing extra", f"{len(a.data.bones)} bones")
            worst = max((a.matrix_world @ b.head_local - __import__("mathutils").Vector(bones[b.name]["head"])).length for b in a.data.bones)
            ok(worst < 1e-3, "SK: bones at their spec positions", f"worst {worst * 1000:.2f} mm")
            loose = [n for n, o in me.items() if {o.vertex_groups[g.group].name for x in o.data.vertices for g in x.groups} != {parts[n]["bone"]}]
            ok(not loose, "SK: each part follows its own bone only", loose[:4])
        else:
            want_x = ac["dimensions"]["nose_x"]["value"]
            ok(v[:, 0].max() < want_x + .05 and v[:, 0].max() > want_x - .8, "SM: fuselage faces +X at true scale", f"nose at x {v[:, 0].max():.3f} m")
            ok(abs(v[:, 1].mean()) < .05 and v[:, 2].min() > .3, "SM: upright and centred")
        wrong = []
        for n, o in me.items():
            h, c = parts[n]["heat"], o.data.color_attributes
            if not c or np.abs(np.array(c[0].data[0].color[:3]) - np.array([h["off"], h["idle"], h["flight"]])).max() > .006:
                wrong.append(n)
        ok(not wrong, f"{kind}: vertex colours carry the heat values", wrong[:4])
        ok(all(len(p.vertices) == 3 for o in me.values() for p in o.data.polygons), f"{kind}: triangulated")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 1:
        jobs = [(g, subprocess.Popen([sys.executable, __file__, a[0], g], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)) for g in GROUPS]
        bad = 0
        for g, j in jobs:
            text = j.communicate()[0]
            lines = [l for l in text.splitlines() if l.startswith("  ")]
            print(g + "\n" + "\n".join(lines if j.returncode in (0, 1) and lines else text.splitlines()[-12:]))
            bad += bool(j.returncode)
        print("ALL EXPORT CHECKS PASSED" if not bad else f"{bad} group(s) with failures")
        sys.exit(bool(bad))
    globals()[a[1]](a[0])
    sys.stdout.flush()
    sys.exit(not all(results))
