"""CH-47F hold: shell, ramp, troop seats and cargo gear. Geometry lives in the ch47_cabin_*.py helpers."""
import importlib

from ch47_cabin_base import D, FZ, chop, tuck

_PARTS = [importlib.import_module("ch47_cabin_" + n) for n in ("shell", "ramp", "seats", "gear")]
R = importlib.import_module("ch47_cabin_ramp")
P = importlib.import_module("ch47_cabin_paint")


def spec(m):
    m.texset("cabin", 4096, "Hold floor, ceiling, service trough", .7)
    m.texset("liner", 4096, "Hold walls: frames, blankets, trim, door frame", .7)
    m.texset("cabin_gear", 4096, "Seats, belts, boxes, pipes, wiring, companionway racks, cargo gear", .7)
    m.texset("ramp", 4096, "Ramp, cargo door, loading flaps, rams, bay above the ramp", .7)
    for p in _PARTS:
        if hasattr(p, "spec"):
            p.spec(m)


# texel density relative to the rest of the set: more where the player reads, less where he never looks closely
SCALE = {"Cab_WallGear": 2.1, "Cab_SoftGear": 1.7, "Cab_DomeLights": 1.3, "Cab_Services": .6, "Cab_Wiring": .6, "Cab_Clamps": .6, "RampBay_Lines": .6, "RampBay_Hydraulics": .9, "RollerRails": .6,
         "RollerRollers": .6, "Litter_Rack": .7, "Cargo_ChainsReady": .7, "Cargo_ChainsTight": .7, "Cab_HeaterDuct": .8, "RampBay_Skin": .8, "Cab_FloorRings": .8, "Cab_Structure_L": .75, "Cab_Structure_R": .75}


def build(m):
    n = len(m.objs)
    for p in _PARTS:
        p.build(m)
    for o in m.objs[n:]:
        chop(o)
        t = o["part"]
        if t.startswith(("Cab_", "RampBay", "Ramp_HingeF")):
            tuck(o)
        o["uv_scale"] = SCALE.get(t, (.6 if t.endswith("Leg") else 1.0) if t.startswith("Seat_") else 1.0)


def paint(c):
    P.paint(c)


def late(c):
    P.late(c)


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
E1 = {"exposure": 1.0}
VIEWS.update({
    "cab_blanket": ((.9, -.15, 2.35), (1.75, 1.15, 2.1), 30, None, E1), "cab_seat": ((2.0, .0, 2.1), (2.6, .9, 1.55), 32, None, E1), "cab_belt": ((1.55, .30, 1.95), (1.55, .80, 1.45), 32, None, E1),
    "cab_ctl": ((-3.1, .25, 2.45), (-3.95, -1.14, 2.15), 32, None, E1), "cab_panel": ((-2.2, -.2, 2.4), (-2.40, -1.14, 2.34), 32, None, E1),
    "cab_hinge": ((-3.6, .55, 1.75), (-4.25, .85, 1.0), 28, None, {"pose": DOWN, "exposure": 1.0}), "cab_bay": ((-4.0, 0, 1.95), (-5.6, .1, 2.95), 18, None, {"pose": DOWN, "exposure": 1.0}),
    "cab_cargo": ((-3.6, -.3, E), (3.5, 0, 1.5), 20, None, {"config": "A_HeavyCargo", "exposure": 1.2}), "cab_mixed": ((-3.7, .2, E), (3.5, 0, 1.5), 20, None, {"config": "C_Mixed", "exposure": 1.2}),
    "cab_medevac": ((.4, -.4, E), (-3.2, .6, 1.8), 20, None, {"config": "D_Medevac", "exposure": 1.2}), "cab_folded": ((-3.7, 0, E), (3.5, 0, 1.6), 20, None, {"pose": {"seats_l": 87, "seats_r": 87}, "exposure": 1.2}),
    "cab_winch": ((3.3, -.1, 2.0), (4.2, -.95, 1.2), 28, None, E1), "cab_tie": ((-1.2, .35, 1.75), (-1.75, .72, 1.02), 32, None, {"config": "A_HeavyCargo", "exposure": 1.0}),
})
VIEWS["cab_lip"] = ((-9.3, 2.6, 1.5), (-6.7, .9, 1.7), 40, None, {"pose": DOWN})
VIEWS["cab_pipes"] = ((-3.2, .35, 1.75), (-3.9, 1.15, 1.25), 28, None, {"exposure": 1.0})
VIEWS["cab_corner"] = ((6.6, 3.6, 1.0), (5.3, 1.0, 2.0), 32, None, {})
PARKED = {}
