#!/usr/bin/env python3
"""Paint the texture sets of one asset.

    python texture.py mh6                  every set, full size
    python texture.py mh6 hull,panel 2048  some sets, quick draft

Per set, in the asset's Textures folder (FC_FINAL=1) or in $FC_CACHE/tex (drafts):
  T_<asset>_<set>_BaseColor_<scheme>.png   sRGB, one per paint scheme (only one if the set has no paint)
  T_<asset>_<set>_Normal.png               OpenGL (+Y up): turn on Flip Green Channel in Unreal
  T_<asset>_<set>_ORM.png                  occlusion, roughness, metallic (linear)
  T_<asset>_<set>_Emissive.png             sRGB, only where something glows
  T_<asset>_<set>_Tint.png                 RGBA linear for any faction colour: colour = RGB + A * paint + Mask.G * marking
  T_<asset>_<set>_Mask.png                 linear: R paint amount, G marking amount, B dust and grime
"""
import importlib
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fc import paths            # noqa: E402

JOBS = 3


def scene(key, tri=True):
    import bpy
    from fc import gbuffer
    bpy.ops.wm.open_mainfile(filepath=str(paths.work_blend(key)))
    m, sets = importlib.import_module(key).spec(), {}      # sets of a shared base airframe belong to the base
    for o in sorted((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: o.name):
        if tri:
            gbuffer.triangulate(o)
        if o.get("owner", key) == key:
            sets.setdefault(o["set"], []).append(o)
    sets.pop("fx", None), sets.pop("glass", None)
    return m, sets


def occlusion(key, only=None):
    import bpy
    from fc import gbuffer
    m, sets = scene(key)
    if only:
        sets = {k: v for k, v in sets.items() if k in only.split(",")}
    out = paths.CACHE / f"ao_{key}"
    out.mkdir(parents=True, exist_ok=True)
    first = next(iter(m.configs.values()))["modules"] if m.configs else list(m.modules)
    solid = {o for o in bpy.data.objects if o.type == "MESH" and o["set"] not in ("fx", "glass") and "Blade" not in o["part"] and (not o["module"] or o["module"] in first)}
    gbuffer.bake_ao(sets, solid, out, n=1024, samples=48, distance=max(s["ao"] for s in m.sets.values()))


def paint(key, name, size=None):
    import numpy as np
    from PIL import Image
    from fc import gbuffer, uv
    from fc.canvas import SCHEMES, Canvas, fill
    t0 = time.time()
    m, sets = scene(key, False)
    layout = uv.fingerprint(sets[name])
    for o in sets[name]:
        gbuffer.triangulate(o)
    n = int(size or m.sets[name]["size"])
    g = gbuffer.rasterise(sets[name], n)
    im = np.nan_to_num(np.load(paths.CACHE / f"ao_{key}" / f"ao_{name}.npy").astype(np.float32))
    im = np.asarray(Image.fromarray(im).resize((n, n), Image.BILINEAR))
    c = Canvas(m, g, np.clip(im.ravel()[g["idx"]], 0, 1))
    c.set = name
    liv = importlib.import_module(key + "_paint")
    liv.paint(c)
    c.weather(**getattr(liv, "WEATHER", {}))
    liv.late(c)
    c.joints()
    paths.claim(key)
    out = paths.textures(key)
    out.mkdir(parents=True, exist_ok=True)
    stem = f"T_{paths.NAME[key]}_{name}"
    enc = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-8) ** (1 / 2.4) - .055)

    def save(ch, a, empty, unit=False):
        a = fill(g["idx"], n, a, empty)
        if unit:                                # averaging in the padding shortens normals
            a /= np.linalg.norm(a, axis=2, keepdims=True)
            a = a * .5 + .5
        Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8).squeeze()).save(out / f"{stem}_{ch}.png", compress_level=6)

    painted = c.col[:, 3:].max() > .02
    for s in SCHEMES if painted else ["OliveDrab"]:
        save("BaseColor" + ("_" + s if painted else ""), enc(c.colours(s)), (.2, .2, .2))
    save("Normal", c.normal(), (0, 0, 1), unit=True)
    orm = np.stack([c.ao, np.clip(c.rough, .04, 1), np.clip(c.metal, 0, 1)], -1)
    save("ORM", np.round(orm * 63.75) / 63.75, (1, .6, 0))
    if c.emis.max() > .02:
        save("Emissive", enc(np.clip(c.emis, 0, 1)), (0, 0, 0))
    if painted:
        save("Tint", c.col[:, :4], (0, 0, 0, 1))
        save("Mask", np.round(np.stack([c.col[:, 3], c.col[:, 4], c.dirt], -1) * 63.75) / 63.75, (1, 0, 0))
    (paths.CACHE / f"ao_{key}" / f"{name}.json").write_text(json.dumps({"layout": layout, "density_px_per_m": round(g["density"]), "size": n, "covered": round(len(g["idx"]) / n / n, 3), "painted": bool(painted), "emissive": bool(c.emis.max() > .02)}))
    print(f"  {key} {name}: {len(g['idx']) / n / n:.0%} covered, {g['density']:.0f} px/m, {time.time() - t0:.0f} s", flush=True)


def main(key, sets=None, size=None):
    t0 = time.time()
    run = lambda *a: subprocess.Popen([sys.executable, __file__, "--job", key, *a], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    done = paths.CACHE / f"ao_{key}" / "done"
    if not done.exists() or done.stat().st_mtime < paths.work_blend(key).stat().st_mtime:
        j = run("occlusion", *([sets] if sets not in (None, "all") else []))      # some sets only: the others keep their earlier bake
        text = j.communicate()[0]
        if j.returncode:
            sys.exit(text[-3000:])
        done.touch()
        print(f"  occlusion baked, {time.time() - t0:.0f} s", flush=True)
    import bpy                                          # noqa: F401  the asset modules need Blender's bmesh and mathutils
    m = importlib.import_module(key).spec()
    names = [s for s, d in m.sets.items() if d["owner"] == key] if sets in (None, "all") else sets.split(",")
    live, bad = [], 0
    while names or live:
        while names and len(live) < JOBS:
            live.append(run(names.pop(0), *([size] if size else [])))
        j = live.pop(0)
        text = j.communicate()[0]
        print("\n".join(l for l in text.splitlines() if l.startswith("  " + key)) if not j.returncode else text[-3000:], flush=True)
        bad += bool(j.returncode)
    print(f"textured {key} in {time.time() - t0:.0f} s" if not bad else f"{bad} set(s) failed")
    sys.exit(bool(bad))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "--job":
        big = int(a[3]) >= 4096 if len(a) > 3 and a[3].isdigit() else True
        with paths.slot("heavy" if big else "light", 3):
            occlusion(a[1], *a[3:]) if a[2] == "occlusion" else paint(*a[1:])
    else:
        main(*a)
