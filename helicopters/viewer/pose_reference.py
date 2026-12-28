#!/usr/bin/env python3
"""Pose both helicopters in Blender and write down where every bone ends up, so check.js can compare the viewer with it.

    python pose_reference.py        needs bpy; writes viewer/pose_reference.json
"""
import json
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "blender"))
from common import rig                  # noqa: E402
from common.spec import Aircraft        # noqa: E402

FRACTIONS = {"mixed": (.55, .3, -.4), "low": (-.5, -.35, .25), "high": (.9, .8, .7)}


def channels(ac, f):
    """A pose that moves every channel, spread over its range."""
    out, k = {}, 0
    for b in ac.bones.values():
        for d in b["dofs"]:
            c = d["channel"]
            if c in out:
                continue
            if d["type"] == "spin":
                out[c] = 38 + 71 * k
            elif c.endswith("_pitch") and c.startswith("main_blade"):
                continue                 # comes from the swashplate
            else:
                v = f[k % 3]
                if c.startswith(("main_blade", "swash")):
                    v *= .4              # stay where the pitch links can reach
                out[c] = v * (d["max"] if v > 0 else -d["min"])
            k += 1
    return out


def main():
    res = {}
    for key in ("uh60m", "ah64e"):
        bpy.ops.wm.open_mainfile(filepath=str(ROOT / "export" / "blend" / f"{key}.blend"))
        ac = Aircraft(key)
        arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
        res[key] = {}
        for name, f in FRACTIONS.items():
            rig.reset(arm)
            ch = channels(ac, f)
            for c, v in ch.items():
                rig.drive(arm, ac, c, v)
            pitch = rig.solve_links(arm, ac)
            bones = {}
            for b in arm.pose.bones:
                h, y, z = b.matrix.translation, b.matrix.col[1], b.matrix.col[2]
                bones[b.name] = [round(x, 6) for v in (h, y, z) for x in (v[0], v[2], -v[1])]        # glTF axes: head, local Y, local Z
            res[key][name] = {"channels": ch, "blade_pitch": [pitch[i] for i in sorted(pitch)], "bones": bones}
    out = ROOT / "viewer" / "pose_reference.json"
    out.write_text(json.dumps(res, separators=(",", ":")))
    print(f"wrote {out.name}, {out.stat().st_size / 1000:.0f} kB; blade pitch", {k: {n: [round(x, 1) for x in p["blade_pitch"]] for n, p in v.items()} for k, v in res.items()})


main()
