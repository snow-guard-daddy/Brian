"""Read-only access to shared/helo_spec.json."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC_PATH = ROOT / "shared" / "helo_spec.json"


class Aircraft:
    def __init__(self, key):
        spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
        self.key, self.spec, self.raw = key, spec, spec["aircraft"][key]
        self.bones = {b["name"]: b for b in self.raw["bones"]}
        self.parts = {p["name"]: p for p in self.raw["parts"]}
        self.lights = {l["name"]: l for l in self.raw["lights"]}

    def dim(self, name):
        return self.raw["dimensions"][name]["value"]

    def head(self, bone):
        return tuple(self.bones[bone]["head"])

    def axis(self, bone, i=0):
        return tuple(self.bones[bone]["dofs"][i]["axis"])
