#!/usr/bin/env python3
"""Write HELICOPTER_INTEGRATION_HANDOFF.md from the exported manifests, so every number in it comes from the files:  python handoff.py

The fixed text is in handoff_text.md; lines like @@mh6@@ are replaced by the generated chapters.
"""
import json
import re
from pathlib import Path

from PIL import Image

from fc import paths

KEYS = ("mh6", "ah6", "ch47", "cargo")
FAMILY = {"mh6": ("mh6", "lb"), "ah6": ("ah6", "lb"), "ch47": ("ch47",), "cargo": ("cargo",)}


def table(head, rows):
    esc = lambda v: str(v).replace("|", "/").replace("\n", " ")
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(esc(v) for v in r) + " |" for r in rows)])


def nums(v, d=1):
    return ", ".join(f"{x:.{d}f}".replace("-0.0", "0.0") if abs(x) < .05 else f"{x:.{d}f}" for x in v)


def tree(bones):
    kids = {}
    for b in bones:
        kids.setdefault(b["parent"], []).append(b)
    out = []

    def walk(p, d):
        for b in kids.get(p, []):
            ax = "" if b["name"] == "Root" else f"  pivot ({nums(b['head_cm'])})  axis ({nums(b['axis'], 2)})"
            out.append("  " * d + b["name"] + ax)
            walk(b["name"], d + 1)
    walk(None, 0)
    return "```\n" + "\n".join(out) + "\n```"


def bc(path):
    """Unreal memory of one texture with mips: one byte per pixel (BC5 or BC7) and a third for the mips."""
    w, h = Image.open(path).size
    return w * h * 4 / 3


def chapter(key):
    N, folder = paths.NAME[key], paths.ROOT / paths.FOLDER[key]
    man = json.loads((folder / "Documentation" / f"{N}_manifest.json").read_text())
    ex, F, L = man["export"], paths.FOLDER[key], []
    add = L.append
    add(f"## {man['title']}\n")
    add(f"Folder `{F}/`. Complete data: `Documentation/{N}_manifest.json`, all attachment points also in `Documentation/{N}_AttachPoints.csv`. Editable source: `Blender/{N}_Source.blend`.\n")
    add("### Dimensions\n")
    add(table(["What", "Metres", "Source", "Confidence"], [(n, f"{d['value']:.3f}".rstrip("0").rstrip("."), d["source"], d["conf"]) for n, d in man["dimensions_m"].items()]) + "\n")
    if "SK" in ex:
        add("### Airframe mesh and levels of detail\n")
        rows = [(f"`Meshes/{ex['SK'][0]}`", "LOD0", f"{ex['SK'][1]:,}", ex["SK"][2])] + [(f"`LODs/{ex[f'SK_LOD{i}'][0]}`", f"LOD{i}", f"{ex[f'SK_LOD{i}'][1]:,}", ex[f"SK_LOD{i}"][2]) for i in (1, 2, 3)]
        add(table(["File", "Level", "Triangles", "Material slots"], rows) + "\n")
        add("All four files hold the same skeleton. Doors, seats, stores and other removable parts are not in them: those are the modules below.\n")
        add("### Skeleton\n")
        add("Pivots in cm from the ground origin, Unreal axes. The axis is what the bone turns about or slides along. It is the bone's local Y in the FBX.\n")
        add(tree(man["bones"]) + "\n")
        add("### Controls\n")
        add("How the clips drive the bones. Use this if you pose bones by code instead of playing a clip. The value is multiplied by the ratio. `rot` is degrees about the axis, `loc` is metres along it.\n")
        add(table(["Control", "Moves", "Range"], [(n, ", ".join(f"{b} {k} x{r:g}" if isinstance(r, (int, float)) else f"{b} {k}" for b, k, r in c["drives"][:8]) + (f" and {len(c['drives']) - 8} more" if len(c["drives"]) > 8 else ""), f"{c['min']} to {c['max']}" if c["min"] is not None else "free") for n, c in man["channels"].items()]) + "\n")
    if ex.get("clips"):
        add("### Animation clips\n")
        add(f"In `Animations/`, one file per clip, skeleton only, 30 frames per second.\n")
        add(table(["File", "Frames", "Seconds", "Loop", "What happens"], [(f"`{c['file']}`", c["frames"], c["seconds"], "yes" if c["loop"] else "no", c["use"]) for c in ex["clips"].values()]) + "\n")
    add("### Removable parts\n")
    add("Static meshes, each with its own simple collision. Lighter versions are in `LODs/` as `_LOD1` and `_LOD2`. Attach each file to the attachment point or bone named here, with no offset.\n")
    rows = []
    for stem, r in ex.get("modules", {}).items():
        rows.append((f"`{r['folder']}/{stem}`", f"socket `{r['socket']}`" if r["socket"] else f"bone `{r['bone']}`, keep world rotation at rest", " / ".join(f"{t:,}" for t in r["tris"]), " x ".join(f"{v:.0f}" for v in r["size_cm"]), man["modules"][r["module"]]["use"] if r["module"] in man["modules"] else "rotor blur disc"))
    add(table(["File", "Attach to", "Triangles LOD 0/1/2", "Size cm", "What it is"], rows) + "\n")
    if man["configurations"]:
        add("### Configurations\n")
        add(table(["Name", "Parts fitted", "Use"], [(n, ", ".join(c["modules"]) if len(c["modules"]) < 14 else ", ".join(c["modules"][:12]) + f" and {len(c['modules']) - 12} more (see manifest)", c["use"]) for n, c in man["configurations"].items()]) + "\n")
    add("### Attachment points\n")
    add("Position in cm and rotation as roll, pitch, yaw in degrees, both from the ground origin in Unreal axes with everything at rest. The CSV also has each one relative to its bone, which is what a socket on the skeleton needs.\n")
    pts = man["attach_points"]
    if key == "cargo":
        pts = [p for p in pts if not re.search(r"_Tie_|_Base$|_Lift$", p["name"])]
        add("In this set the positions are only the layout grid of the source file. What matters is the pivot described in the last column. Lashing, lifting and floor points of each load are in the CSV.\n")
    add(table(["Name", "Bone", "Position", "Rotation", "Purpose"], [(f"`{p['name']}`", p["bone"], nums(p["location_cm"]), nums(p["rotation_rpy_deg"]), p["use"]) for p in pts]) + "\n")
    if ex.get("collision"):
        add("### Collision of the airframe\n")
        for stem, c in ex["collision"].items():
            uses = {}
            for p in c["pieces"]:
                uses.setdefault(p["use"] or p["part"], 0)
                uses[p["use"] or p["part"]] += 1
            add(f"- `Collision/{stem}.fbx`, on bone `{c['bone']}`, {len(c['pieces'])} convex pieces: " + ", ".join(f"{u} ({k})" if k > 1 else u for u, k in uses.items()))
        add("")
    add("### Materials and textures\n")
    rows, total = [], 0
    for mat, s in man["materials"].items():
        sets = [f for f in s["files"]]
        d = paths.ROOT / s["folder"]
        one = [f for f in sets if "BaseColor_" not in f or f.endswith("_OliveDrab.png")]
        mem = sum(bc(d / f) for f in one if not f.endswith(("_Tint.png",)))
        total += mem
        size = Image.open(d / sets[0]).size[0] if sets else 0
        rows.append((f"`{mat}`", f"`{s['folder']}/`", size, ", ".join(sorted({f.split('_', 2)[2].removesuffix('.png').split('_', 1)[-1] for f in sets})), f"{mem / 1e6:.0f}", s["use"]))
    add(table(["Material slot", "Texture folder", "Pixels", "Maps", "MB in memory", "Used on"], rows) + "\n")
    add(f"Memory is an estimate for one paint scheme with block compression at one byte per pixel plus mips, without the optional tint maps: about {total / 1e6:.0f} MB for this asset at full size. `M_Glass`, `M_Glass_Dark` and `M_RotorBlur` have no textures; see the material chapter.\n")
    return "\n".join(L)



def results():
    rows = []
    for k in KEYS:
        f = paths.ROOT / paths.FOLDER[k] / "Documentation" / f"{paths.NAME[k]}_ExportCheck.json"
        if f.exists():
            r = json.loads(f.read_text())
            rows.append((paths.NAME[k], f"{r['checks']:,}", len(r["failed"]), r["largest_animation_error_cm_or_deg"] or "none animated"))
        else:
            rows.append((paths.NAME[k], "not run", "", ""))
    return table(["Asset", "Checks", "Failed", "Largest animation error (cm or degrees)"], rows)


def main():
    t = (Path(__file__).resolve().parent / "handoff_text.md").read_text()
    for k in KEYS:
        f = paths.ROOT / paths.FOLDER[k] / "Documentation" / f"{paths.NAME[k]}_manifest.json"
        t = t.replace(f"@@{k}@@", chapter(k) if f.exists() else f"## {k}\n\nNot exported yet.\n")
    t = t.replace("@@results@@", results())
    out = paths.ROOT / "HELICOPTER_INTEGRATION_HANDOFF.md"
    out.write_text(t)
    print(f"{out.name}: {len(t.splitlines()):,} lines, {len(t) / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
