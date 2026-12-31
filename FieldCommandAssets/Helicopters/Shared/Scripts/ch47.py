"""CH-47F Chinook, heavy transport. Sub-modules: ch47_airframe (outside, rotors, engines, gear), ch47_cabin (hold, ramp, seats, cargo gear), ch47_cockpit."""
import importlib

import ch47_dims as D
from fc.model import Model


def subs(m=None):
    out = []
    for s in D.SUBMODULES:
        if m is not None and getattr(m, "only", None) and s not in m.only:
            continue
        try:
            out.append(importlib.import_module("ch47_" + s))
        except ModuleNotFoundError as e:
            if e.name != "ch47_" + s:
                raise
    return out


def spec():
    m = Model("ch47", "CH47_", "CH-47F Chinook")
    m.stance = D.STANCE
    m.bone("Fuselage", "Root", (0, 0, 2.1), (1, 0, 0), .8)
    for s in subs():
        s.spec(m)
    return m


def build(m):
    for s in subs(m):
        s.build(m)


VIEWS, PARKED = {}, {}
for _s in subs():
    VIEWS.update(getattr(_s, "VIEWS", {})), PARKED.update(getattr(_s, "PARKED", {}))
