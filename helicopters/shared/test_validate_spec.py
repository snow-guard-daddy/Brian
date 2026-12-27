"""Run:  python -m unittest test_validate_spec -v   (from this folder)"""
import copy
import json
import unittest
from pathlib import Path

from validate_spec import validate

SPEC = json.loads((Path(__file__).parent / "helo_spec.json").read_text(encoding="utf-8"))


def bone(spec, ac, name):
    return next(b for b in spec["aircraft"][ac]["bones"] if b["name"] == name)


class ValidateSpec(unittest.TestCase):
    def broken(self, mutate, expect):
        spec = copy.deepcopy(SPEC)
        mutate(spec)
        errors = validate(spec)
        self.assertTrue(any(expect in e for e in errors), f"wanted '{expect}', got {errors}")

    def test_shipped_spec_is_valid(self):
        self.assertEqual(validate(SPEC), [])

    def test_link_target_must_be_complete_and_plausible(self):
        self.broken(lambda s: bone(s, "uh60m", "main_pitch_link_1").pop("aim_point"), "both aim_at and aim_point")
        self.broken(lambda s: bone(s, "ah64e", "main_pitch_link_2").update(aim_point=[9, 9, 9]), "believable link length")

    def test_aircraft_share_common_channels(self):
        chans = [{d["channel"] for b in a["bones"] for d in b["dofs"]} for a in SPEC["aircraft"].values()]
        shared = {"main_rotor_spin", "tail_rotor_spin", "swash_pitch", "swash_roll", "stabilator", "main_blade_1_flap"}
        self.assertTrue(all(shared <= c for c in chans))

    def test_positive_direction_of_each_channel(self):
        """Move a point on each part by a small positive amount and check it goes the documented way."""
        up, down, aft, fwd, left = (0, 0, 1), (0, 0, -1), (-1, 0, 0), (1, 0, 0), (0, 1, 0)
        cases = {  # bone: (point relative to the bone, expected direction)
            "stabilator": (aft, down), "gear_main_l": (aft, up), "gear_main_r": (aft, up), "gear_tail": (aft, up),
            "wheel_main_l": (up, fwd), "wheel_tail": (up, fwd), "tail_rotor_hub": (up, aft),
            "main_blade_1_flap": (aft, up), "main_blade_1_lag": (aft, left), "main_blade_3_flap": (fwd, up),
            "gun_pitch": (fwd, up), "gun_yaw": (fwd, left), "tads_pitch": (fwd, up), "tads_yaw": (fwd, left),
            "pnvs_pitch": (fwd, up), "pnvs_yaw": (fwd, left),
        }
        for ac in SPEC["aircraft"]:
            names = {b["name"] for b in SPEC["aircraft"][ac]["bones"]}
            for name in cases.keys() & names:
                (px, py, pz), want = cases[name]
                x, y, z = bone(SPEC, ac, name)["dofs"][0]["axis"]
                move = (y * pz - z * py, z * px - x * pz, x * py - y * px)
                self.assertGreater(sum(m * w for m, w in zip(move, want)), 0.9, f"{ac}.{name}")

    def test_heat_out_of_range(self):
        self.broken(lambda s: s["aircraft"]["uh60m"]["parts"][0]["heat"].update(flight=1.5), "schema")

    def test_unknown_parent(self):
        self.broken(lambda s: bone(s, "uh60m", "stabilator").update(parent="nope"), "missing or listed after")

    def test_unknown_part_bone(self):
        self.broken(lambda s: s["aircraft"]["ah64e"]["parts"][0].update(bone="nope"), "unknown bone")

    def test_duplicate_part(self):
        self.broken(lambda s: s["aircraft"]["uh60m"]["parts"].append(s["aircraft"]["uh60m"]["parts"][0]), "duplicate part")

    def test_rest_outside_limits(self):
        self.broken(lambda s: bone(s, "ah64e", "gun_yaw")["dofs"][0].update(rest=120), "is outside")

    def test_unsourced_claim(self):
        self.broken(lambda s: s["aircraft"]["ah64e"]["dimensions"]["radome_diameter"].update(conf="published"), "without a source")

    def test_mirroring(self):
        self.broken(lambda s: bone(s, "uh60m", "wheel_main_r")["head"].__setitem__(0, 9.0), "not mirrored")

    def test_tail_rotor_moved(self):
        self.broken(lambda s: bone(s, "uh60m", "tail_rotor_hub")["head"].__setitem__(0, -8.0), "overall length")

    def test_scissor_angle_lost(self):
        self.broken(lambda s: bone(s, "ah64e", "tail_blade_3").update(azimuth_deg=90), "blade spacing")


if __name__ == "__main__":
    unittest.main()
