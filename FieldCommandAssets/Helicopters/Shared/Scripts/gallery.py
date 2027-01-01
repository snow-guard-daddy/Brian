#!/usr/bin/env python3
"""Build the preview gallery from the exported manifests, GLB models and pictures:  python gallery.py <folder with node_modules: three, esbuild>

Writes Shared/PreviewGallery/index.html (opens from disk, no server, no network) and models/<key>.js beside each models/<key>.glb.
"""
import base64
import html
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fc import paths  # noqa: E402

G = HERE / "gallery"
OUT = paths.SHARED / "PreviewGallery"
TITLE = {"mh6": "MH-6 Little Bird", "ah6": "AH-6 Killer Egg", "ch47": "CH-47 Chinook", "cargo": "Air cargo"}
LEAD = {"mh6": "Light transport. Two crew, four soldiers on the outside benches.", "ah6": "Light attack. The same airframe with guns, rockets, guided weapons and armour, all removable.",
        "ch47": "Heavy transport. Tandem rotors, a walk-in hold and a working rear ramp.", "cargo": "Seven resources in three load sizes and as sling loads, with pallets, nets, straps and the container."}
CAM = {"mh6": dict(pos=(6.6, 2.1, -5.4), at=(-.8, 1.25, 0)), "ah6": dict(pos=(6.4, 1.9, -5.2), at=(-.8, 1.15, 0)), "ch47": dict(pos=(15, 5.2, -14), at=(0, 2.6, 0)), "cargo": dict(pos=(20, 11, -1), at=(5.5, 0, 9.5))}


def b64(p):
    return base64.b64encode(p.read_bytes()).decode()


def eye(man, name):
    """Attachment point as a three.js camera: (x, z, -y) of the ground frame, metres, plus a point ahead."""
    p = next((a for a in man["attach_points"] if a["name"] == name), None)
    if not p:
        return None
    x, y, z = (v / 100 for v in p["location_cm"])
    return dict(pos=(x, z, y), at=(x + 1, z - .16, y - .02 * (1 if y > 0 else -1)))


def facts(key, man):
    ex, out = man["export"], []
    for n in ("Overall length", "Fuselage length", "Main rotor diameter", "Rotor diameter", "Height", "Cabin length"):
        d = next((d for d in man["dimensions_m"] if d.get("name", "").startswith(n)), None) if isinstance(man["dimensions_m"], list) else man["dimensions_m"].get(n)
        if d:
            v = d["value"] if isinstance(d, dict) else d[0]
            out.append((n, f"{v:.2f} m"))
    if "SK" in ex:
        out.append(("Airframe triangles", " / ".join(f"{ex[k][1]:,}" for k in ("SK", "SK_LOD1", "SK_LOD2", "SK_LOD3") if k in ex) + " (LOD 0 to 3)"))
    out += [("Removable parts", f"{len(man['modules'])}"), ("Attachment points", f"{len(man['attach_points'])}")]
    if len(man["bones"]) > 1:
        out += [("Bones", f"{len(man['bones'])}"), ("Animation clips", f"{len(man['clips'])}")]
    return out


def nice(stem, N):
    t = stem.removeprefix(N + "_")
    n, _, r = t.partition("_")
    return (r if n.isdigit() else t).replace("_", " ").replace("ThreeQuarter", "three quarter")


def main(nm):
    nm = Path(nm)
    r = subprocess.run([str(nm / "node_modules/.bin/esbuild"), str(G / "viewer.js"), "--bundle", "--minify", "--format=iife", "--target=es2020"], capture_output=True, text=True, env={"NODE_PATH": str(nm / "node_modules"), "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/node22/bin"})
    if r.returncode:
        sys.exit(r.stderr)
    js = r.stdout.replace("</script", "<\\/script")
    data, sect = {}, []
    for key in ("mh6", "ah6", "ch47", "cargo"):
        N, folder = paths.NAME[key], paths.ROOT / paths.FOLDER[key]
        f = folder / "Documentation" / f"{N}_manifest.json"
        glb = OUT / "models" / f"{key}.glb"
        if not f.exists() or not glb.exists():
            print("skipped", key)
            continue
        man = json.loads(f.read_text())
        (OUT / "models" / f"{key}.js").write_text(f'(window.FC_MODELS=window.FC_MODELS||{{}})["{key}"]="{b64(glb)}";')
        data[key] = dict(title=TITLE[key], configs={n: {k: c[k] for k in ("modules", "use")} for n, c in man["configurations"].items()}, clips={n: {k: c[k] for k in ("loop", "use")} for n, c in man["clips"].items()},
                         facts=facts(key, man), camera=CAM[key], seat=eye(man, "PilotCamera"), grid=key == "cargo")
        rel = f"../../{paths.FOLDER[key]}/Renders"
        pics = sorted((folder / "Renders").glob("*.jpg"))
        vid = folder / "Renders" / f"{N}_Turntable.mp4"
        figs = "".join(f'<figure><a href="{rel}/{p.name}" data-t="{html.escape(TITLE[key])}: {html.escape(nice(p.stem, N))}"><img loading="lazy" src="{rel}/{p.name}" alt="{html.escape(TITLE[key])}, {html.escape(nice(p.stem, N))}"></a><figcaption>{html.escape(nice(p.stem, N))}</figcaption></figure>' for p in pics)
        v = f'<video controls muted loop playsinline preload="metadata" src="{rel}/{vid.name}" aria-label="{TITLE[key]} turntable"></video>' if vid.exists() else ""
        sect.append(f'<section class="band" id="{key}-pictures"><h2>{TITLE[key]}</h2><p>{LEAD[key]}</p>{v}<div class="grid">{figs}</div></section>')
    comp = sorted((OUT / "renders").glob("*.jpg"))
    first = "".join(f'<figure class="wide"><a href="renders/{p.name}" data-t="{nice(p.stem, "")}"><img src="renders/{p.name}" alt="{nice(p.stem, "")}"></a><figcaption>{nice(p.stem, "")}</figcaption></figure>' for p in comp)
    if first:
        sect.insert(0, f'<section class="band" id="scale"><h2>All three at true scale</h2><div class="grid">{first}</div></section>')
    page = (G / "page.html").read_text()
    for a, b in {"@@B4@@": b64(G / "barlow-latin-400-normal.woff2"), "@@B6@@": b64(G / "barlow-latin-600-normal.woff2"), "@@BC@@": b64(G / "barlow-condensed-latin-600-normal.woff2"), "@@SECTIONS@@": "\n".join(sect),
                 "@@DATA@@": json.dumps(data).replace("</", "<\\/"), "@@JS@@": js}.items():
        page = page.replace(a, b)
    (OUT / "index.html").write_text(page)
    print(f"gallery: {', '.join(data)}; page {len(page) / 1e6:.1f} MB")


if __name__ == "__main__":
    main(sys.argv[1])
