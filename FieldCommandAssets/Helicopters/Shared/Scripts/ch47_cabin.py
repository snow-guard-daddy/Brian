"""CH-47F hold: shell, ramp, troop seats and cargo gear. Geometry lives in the ch47_cabin_*.py helpers."""
import importlib

from ch47_cabin_base import D, FZ

_PARTS = [importlib.import_module("ch47_cabin_" + n) for n in ("shell", "ramp", "seats", "gear")]


R = importlib.import_module("ch47_cabin_ramp")


def spec(m):
    m.texset("cabin", 4096, "Hold floor, ceiling, service trough", .7)
    m.texset("liner", 4096, "Hold walls: frames, blankets, trim, door frame", .7)
    m.texset("cabin_gear", 4096, "Seats, belts, boxes, pipes, wiring, companionway racks, cargo gear", .7)
    m.texset("ramp", 4096, "Ramp, cargo door, loading flaps, rams, bay above the ramp", .7)
    for p in _PARTS:
        if hasattr(p, "spec"):
            p.spec(m)


def build(m):
    for p in _PARTS:
        p.build(m)


def paint(c):
    pass


E = FZ + 1.65
VIEWS = {
    "cab_fwd": ((-3.9, .1, E - .1), (5, 0, 1.75), 20, None, {"exposure": 1.2}),
    "cab_aft": ((5.0, 0, E), (-5, 0, 1.7), 20, None, {"exposure": 1.2}),
    "cab_wall_l": ((1.6, -.75, 2.3), (.9, 1.1, 1.9), 20, None, {"exposure": 1.2}),
    "cab_wall_r": ((3.2, .75, 2.4), (4.2, -1.1, 1.9), 18, None, {"exposure": 1.2}),
    "cab_floor": ((1.2, .1, E), (-.4, -.1, 1.02), 20, None, {"exposure": 1.2}),
    "cab_ceiling": ((-1.0, -.3, 2.0), (1.6, .1, 3.05), 18, None, {"exposure": 1.2}),
    "cab_racks": ((3.6, 0, E), (5.4, .15, 2.0), 20, None, {"exposure": 1.2}),
}
DOWN = {"ramp": D.RAMP_DOWN_DEG, "ramp_door": R.DOOR_TURN, "ramp_toe": R.TOE_DOWN}
VIEWS.update({
    "cab_ramp_out": ((-12.2, 2.6, 1.7), (-5.5, 0, 1.3), 32, None, {"pose": DOWN}),
    "cab_ramp_shut": ((-11.5, 3.2, 1.0), (-5.8, 0, 1.6), 38, None, {}),
    "cab_ramp_top": ((-3.0, .5, E), (-5.8, -.2, .6), 22, None, {"pose": DOWN, "exposure": 1.0}),
    "cab_ramp_in": ((-3.0, 0, E), (-6.5, 0, 1.6), 22, None, {"exposure": 1.2}),
    "cab_ram": ((-4.0, -.1, 2.3), (-5.0, 1.1, 1.7), 24, None, {"pose": DOWN, "exposure": 1.0}),
    "cab_side": ((-5.8, 9, 1.4), (-5.8, 0, 1.4), 50, 4.6, {"pose": DOWN}),
    "cab_side_shut": ((-5.8, 9, 1.4), (-5.8, 0, 1.4), 50, 4.6, {}),
    "cab_side_level": ((-5.8, 9, 1.4), (-5.8, 0, 1.4), 50, 4.6, {"pose": {"ramp": R.CLOSED, "ramp_door": R.DOOR_TURN}}),
    "cab_enter": ((-7.9, 0, 1.9), (0, 0, 1.9), 22, None, {"pose": DOWN, "exposure": 1.0}),
})
PARKED = {}
