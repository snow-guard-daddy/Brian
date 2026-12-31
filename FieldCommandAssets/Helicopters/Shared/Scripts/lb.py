"""Little Bird: the airframe the MH-6 and AH-6 share. Sub-modules: lb_airframe, lb_cockpit."""
import importlib

import lb_dims as D
from fc.model import Model


def subs(m=None):
    out = []
    for s in D.SUBMODULES:
        if m is not None and getattr(m, "only", None) and s not in m.only:
            continue
        try:
            out.append(importlib.import_module("lb_" + s))
        except ModuleNotFoundError as e:
            if e.name != "lb_" + s:
                raise
    return out


def spec(m=None):
    m = m or Model("lb", "LB_", "Little Bird airframe")
    m.stance, mine, m.owner = D.STANCE, m.owner, "lb"
    m.bone("Fuselage", "Root", (0, 0, 1.3), (1, 0, 0), .5)
    for s in subs():
        s.spec(m)
    m.owner = mine
    return m


def build(m):
    for s in subs(m):
        s.build(m)


VIEWS, PARKED = {}, {}
for _s in subs():
    VIEWS.update(getattr(_s, "VIEWS", {})), PARKED.update(getattr(_s, "PARKED", {}))
