#!/usr/bin/env python3
"""Bake and paint every texture set of one aircraft.

    python texture.py uh60m                     every set at full size
    python texture.py uh60m hull,tail 2048      some sets, as a quick draft

Reads export/blend/<aircraft>.blend and writes export/textures/<aircraft>/<prefix><set>_<channel>.png:
basecolor (sRGB), normal (OpenGL, +Y up), orm (occlusion, roughness, metallic), emissive (sRGB), heatmask.
Occlusion is cached in blender/.cache and rebaked when the .blend is newer.
"""
import importlib
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
CACHE, OUT = HERE / ".cache", HERE.parent / "export"
JOBS = 3            # sets painted at once; each needs about 3 GB


def scene(key):
    import bpy
    from common import gbuffer
    from common.spec import Aircraft
    bpy.ops.wm.open_mainfile(filepath=str(OUT / "blend" / f"{key}.blend"))
    ac, sets = Aircraft(key), {}
    for o in sorted((o for o in bpy.data.objects if o.type == "MESH"), key=lambda o: o.name):
        gbuffer.triangulate(o)
        sets.setdefault(o["texture_set"], []).append(o)
    sets.pop("fx", None), sets.pop("glass", None)      # clear and blended materials need no textures
    return ac, sets


def occlusion(key):
    from common import gbuffer
    ac, sets = scene(key)
    d = CACHE / key
    d.mkdir(parents=True, exist_ok=True)
    skip = lambda p: p["render"] in ("fx", "glass") or "blade" in p["name"] or (p.get("optional") and p["optional"] not in ac.raw["default_options"])
    import bpy
    solid = {o for o in bpy.data.objects if o.type == "MESH" and not skip(ac.parts[o.name])}
    gbuffer.bake_ao(sets, solid, d)


def paint(key, name, size=None):
    import numpy as np
    from PIL import Image
    from common import gbuffer
    from common.canvas import Canvas, fill
    t0 = time.time()
    ac, sets = scene(key)
    n = int(size or ac.spec["textures"]["resolution"])
    g = gbuffer.rasterise(sets[name], n)
    im = np.nan_to_num(np.load(CACHE / key / f"ao_{name}.npy").astype(np.float32))
    im = np.asarray(Image.fromarray(im).resize((n, n), Image.BILINEAR))
    c = Canvas(ac, g, np.clip(im.ravel()[g["idx"]], 0, 1))
    liv = importlib.import_module("livery_" + key)
    liv.paint(c)
    c.weather()
    liv.late(c)
    c.joints()
    out = OUT / "textures" / key
    out.mkdir(parents=True, exist_ok=True)
    enc = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-8) ** (1 / 2.4) - .055)

    def save(ch, a, empty, unit=False):
        a = fill(g["idx"], n, a, empty)
        if unit:                                # averaging in the padding shortens normals
            a /= np.linalg.norm(a, axis=2, keepdims=True)
            a = a * .5 + .5
        Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8).squeeze()).save(out / f"{ac.raw['part_prefix']}{name}_{ch}.png", compress_level=6)

    save("basecolor", enc(np.clip(c.col, 0, 1)), (.2, .2, .2))
    save("normal", c.normal(), (0, 0, 1), unit=True)
    orm = np.stack([c.ao, np.clip(c.rough, .04, 1), np.clip(c.metal, 0, 1)], -1)
    save("orm", np.round(orm * 63.75) / 63.75, (1, .6, 0))            # steps of 4 in 255: invisible, and halves the file
    if c.emis.any():
        save("emissive", enc(np.clip(c.emis, 0, 1)), (0, 0, 0))
    save("heatmask", c.heat[:, None], (.5,))
    print(f"  {key} {name}: {len(g['idx']) / n / n:.0%} covered, {g['density']:.0f} px/m, {time.time() - t0:.0f} s", flush=True)


def main(key, sets=None, size=None):
    t0, src = time.time(), OUT / "blend" / f"{key}.blend"
    run = lambda *a: subprocess.Popen([sys.executable, __file__, "--job", key, *a], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    done = CACHE / key / "done"
    if not done.exists() or done.stat().st_mtime < src.stat().st_mtime:
        j = run("occlusion")
        text = j.communicate()[0]
        if j.returncode:
            sys.exit(text[-3000:])
        done.touch()
        print(f"  occlusion baked, {time.time() - t0:.0f} s", flush=True)
    names = (sets if sets not in (None, "all") else "hull,tail,upper,stores,mechanical,rotors,interior").split(",")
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
        occlusion(a[1]) if a[2] == "occlusion" else paint(*a[1:])
    else:
        main(*a)
