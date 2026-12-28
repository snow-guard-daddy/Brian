#!/usr/bin/env python3
"""Validate helo_spec.json: schema, rig/part consistency, and geometry against published dimensions.

Usage:  python validate_spec.py [--report] [path/to/helo_spec.json]
Needs:  pip install jsonschema
"""
import argparse
import json
import math
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

HERE = Path(__file__).resolve().parent
COMMON_BONES = (
    ["root", "swashplate_fixed", "swashplate_rotating", "main_rotor_hub", "tail_rotor_hub", "stabilator",
     "gear_main_l", "gear_main_r", "wheel_main_l", "wheel_main_r", "gear_tail", "gear_tail_swivel", "wheel_tail"]
    + [f"main_blade_{i}_{j}" for i in range(1, 5) for j in ("flap", "lag", "pitch")]
    + [f"main_pitch_link_{i}" for i in range(1, 5)]
    + [f"tail_blade_{i}" for i in range(1, 5)]
)


def geometry_checks(ac):
    """Yield (label, computed, published, tolerance) with everything in metres or degrees."""
    dim = {k: v["value"] for k, v in ac["dimensions"].items()}
    bone = {b["name"]: b for b in ac["bones"]}
    head = {n: b["head"] for n, b in bone.items()}
    hub, tail = head["main_rotor_hub"], head["tail_rotor_hub"]
    r_main, r_tail = dim["main_rotor_diameter"] / 2, dim["tail_rotor_diameter"] / 2
    shaft = bone["main_rotor_hub"]["dofs"][0]["axis"]
    tail_axis = bone["tail_rotor_hub"]["dofs"][0]["axis"]
    disc_rise = r_tail * math.sqrt(max(0.0, 1 - tail_axis[2] ** 2))

    yield "overall length", (hub[0] + r_main) - (tail[0] - r_tail), dim["overall_length"], 0.10
    yield "wheelbase", head["wheel_main_l"][0] - head["wheel_tail"][0], dim["wheelbase"], 0.01
    yield "wheel track", head["wheel_main_l"][1] - head["wheel_main_r"][1], dim["wheel_track"], 0.01
    yield "main wheel on ground", head["wheel_main_l"][2], dim["main_wheel_radius"], 0.01
    yield "main rotor hub height", hub[2], dim["main_rotor_hub_height"], 0.01
    yield "shaft tilt (deg)", math.degrees(math.atan2(shaft[0], shaft[2])), dim["main_rotor_shaft_tilt"], 0.05
    yield "tail rotor cant (deg)", math.degrees(math.asin(tail_axis[2])), dim["tail_rotor_cant"], 0.05
    # Tip height is quoted from the ground under the tail, which is offset from z=0 by the static ground slope.
    drop = head["wheel_tail"][2] - dim["tail_wheel_radius"]
    base = head["wheel_main_l"][0] - head["wheel_tail"][0]
    ground = drop * (head["wheel_main_l"][0] - tail[0]) / base
    yield "tail rotor tip height", tail[2] + disc_rise - ground, dim["tail_rotor_tip_height"], 0.05
    if "tail_rotor_tip_clearance" in dim:
        yield "tail rotor tip clearance", tail[2] - disc_rise - ground, dim["tail_rotor_tip_clearance"], 0.05
    yield "flap hinge offset", math.dist(head["main_blade_1_flap"], hub), dim["main_rotor_hinge_offset"], 0.005
    spacing = sorted(bone[f"tail_blade_{i}"]["azimuth_deg"] for i in range(1, 5))
    yield "tail blade spacing (deg, worst error)", max(abs(a - b) for a, b in zip(spacing, dim["tail_rotor_blade_spacing"])), 0, 0.01


def aircraft_errors(key, ac, sources):
    err = []
    bones = {}
    for b in ac["bones"]:
        n = b["name"]
        if n in bones:
            err.append(f"duplicate bone '{n}'")
        if b["parent"] is None:
            if n != "root":
                err.append(f"bone '{n}' has no parent; only 'root' may")
        elif b["parent"] not in bones:
            err.append(f"bone '{n}': parent '{b['parent']}' is missing or listed after it")
        bones[n] = b
        for d in b["dofs"]:
            if abs(math.hypot(*d["axis"]) - 1) > 1e-3:
                err.append(f"{n}.{d['channel']}: axis is not unit length")
            if d["type"] == "spin":
                if d["min"] is not None or d["max"] is not None:
                    err.append(f"{n}.{d['channel']}: spin channels must have null limits")
            elif d["min"] is None or d["max"] is None:
                err.append(f"{n}.{d['channel']}: missing limits")
            elif not d["min"] <= d["rest"] <= d["max"]:
                err.append(f"{n}.{d['channel']}: rest {d['rest']} is outside [{d['min']}, {d['max']}]")
    err += [f"required bone '{n}' is missing" for n in COMMON_BONES if n not in bones]
    err += [f"bone '{b['name']}' aims at unknown bone '{b['aim_at']}'" for b in ac["bones"] if b.get("aim_at", "root") not in bones]
    for b in ac["bones"]:
        if ("aim_at" in b) != ("aim_point" in b):
            err.append(f"bone '{b['name']}' needs both aim_at and aim_point, or neither")
        elif "aim_point" in b and not 0.05 < math.dist(b["head"], b["aim_point"]) < 1.5:
            err.append(f"bone '{b['name']}' aim_point is not a believable link length away")

    for n, b in bones.items():
        if n.endswith("_l"):
            twin = bones.get(n[:-2] + "_r")
            if twin is None:
                err.append(f"bone '{n}' has no right-hand twin")
            elif math.dist(b["head"], [twin["head"][0], -twin["head"][1], twin["head"][2]]) > 1e-4 or b["head"][1] <= 0:
                err.append(f"bones '{n}' and '{twin['name']}' are not mirrored with left at +Y")

    names = set()
    for p in ac["parts"]:
        if p["name"] in names:
            err.append(f"duplicate part '{p['name']}'")
        names.add(p["name"])
        if not p["name"].startswith(ac["part_prefix"]):
            err.append(f"part '{p['name']}' lacks prefix '{ac['part_prefix']}'")
        if p["bone"] not in bones:
            err.append(f"part '{p['name']}': unknown bone '{p['bone']}'")
        if p["render"] == "static_nanite" and p["bone"] != "root":
            err.append(f"part '{p['name']}' is static but attached to moving bone '{p['bone']}'")
        if p["render"] == "skeletal" and p["bone"] == "root":
            err.append(f"part '{p['name']}' is skeletal but attached to 'root'")
    groups = {p["optional"] for p in ac["parts"] if "optional" in p}
    err += [f"default option '{o}' matches no optional part" for o in ac.get("default_options", []) if o not in groups]
    names = set()
    for light in ac["lights"]:
        if light["name"] in names:
            err.append(f"duplicate light '{light['name']}'")
        names.add(light["name"])
        if light["bone"] not in bones:
            err.append(f"light '{light['name']}': unknown bone '{light['bone']}'")
        if light.get("src", "none") not in sources:
            err.append(f"light '{light['name']}': unknown source '{light['src']}'")

    for group in ("dimensions", "flight"):
        for n, v in ac[group].items():
            if v["src"] not in sources:
                err.append(f"{group}.{n}: unknown source '{v['src']}'")
            elif v["src"] == "none" and v["conf"] != "estimate":
                err.append(f"{group}.{n}: claims '{v['conf']}' without a source")
    if not err:
        for label, got, want, tol in geometry_checks(ac):
            if abs(got - want) > tol:
                err.append(f"geometry: {label} is {got:.3f}, expected {want:.3f} +/- {tol}")
    return [f"{key}: {e}" for e in err]


def validate(spec):
    schema = json.loads((HERE / "helo_spec.schema.json").read_text(encoding="utf-8"))
    err = [f"schema: {'/'.join(map(str, e.absolute_path)) or '(root)'}: {e.message[:200]}"
           for e in Draft202012Validator(schema).iter_errors(spec)]
    if err:
        return err
    for key, ac in spec["aircraft"].items():
        err += aircraft_errors(key, ac, spec["sources"])
    return err


def report(spec):
    for key, ac in spec["aircraft"].items():
        print(f"\n{ac['display_name']} ({key}): {len(ac['bones'])} bones, {len(ac['parts'])} parts, {len(ac['lights'])} lights")
        print("  Geometry computed from bone positions vs published dimension")
        for label, got, want, tol in geometry_checks(ac):
            print(f"    {label:<40}{got:>9.3f}{want:>9.3f}   within {tol}")
        print("  Estimates to confirm or tune")
        for group in ("dimensions", "flight"):
            for n, v in ac[group].items():
                if v["conf"] == "estimate":
                    print(f"    {group}.{n} = {v['value']} {v['unit']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", nargs="?", default=HERE / "helo_spec.json", type=Path)
    ap.add_argument("--report", action="store_true", help="also print geometry checks and open estimates")
    args = ap.parse_args()
    spec = json.loads(args.path.read_text(encoding="utf-8"))
    errors = validate(spec)
    for e in errors:
        print("ERROR", e)
    if errors:
        print(f"FAILED: {len(errors)} error(s)")
        return 1
    if args.report:
        report(spec)
    print("OK: spec is valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
