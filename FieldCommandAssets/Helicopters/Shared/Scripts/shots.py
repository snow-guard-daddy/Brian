"""Cameras and staging of every review picture. Metres, +X forward, +Y left, +Z up."""
C = (-1.0, 0, 1.35)
PAX = [(f"Passenger_{s}_{e}", "sit_bench") for s in ("Left", "Right") for e in ("Front", "Rear")]
CREW = [("Pilot", "sit_pilot_low"), ("Copilot", "sit_pilot_low")]
EYE = (.47, -.33, 1.80)


def little_bird(cfg):
    o = dict(config=cfg)
    return {
        "01_Front": dict(cam=(30, 0, 1.5), at=(0, 0, 1.5), ortho=9.0, exposure=1.1, **o), "02_Rear": dict(cam=(-32, 0, 1.5), at=(0, 0, 1.5), ortho=9.0, sun=20, exposure=1.1, **o),
        "03_Left": dict(cam=(-.75, 30, 1.4), at=(-.75, 0, 1.4), ortho=10.7, sun=290, **o), "04_Right": dict(cam=(-.75, -30, 1.4), at=(-.75, 0, 1.4), ortho=10.7, sun=110, **o),
        "05_Top": dict(cam=(-.75, 0, 30), at=(-.75, 0, 0), ortho=15.6, **o), "06_Bottom": dict(cam=(-.75, 0, -30), at=(-.75, 0, 0), ortho=15.6, ground=False, exposure=1.0, lamps=[(3, 5, -9, 2600, 6, 1)], **o),
        "07_Front_ThreeQuarter": dict(cam=(6.4, 5.0, 1.9), at=(-.7, 0, 1.35), mm=46, **o), "08_Rear_ThreeQuarter": dict(cam=(-8.6, 5.2, 2.7), at=(-2.1, 0, 1.52), mm=39, sun=330, **o),
        "09_Cockpit_Exterior": dict(cam=(3.3, 1.7, 1.75), at=(.7, 0, 1.42), mm=48, **o), "10_Pilot_View": dict(cam=EYE, at=(EYE[0] + 1, EYE[1] + .10, EYE[2] - .34), mm=19, exposure=.8, **o),
        "11_Interior": dict(cam=(.44, .86, 1.74), at=(.92, -.16, 1.22), mm=20, exposure=1.0, hide=["Door_Left*", "Bench*Left*"], **o),
        "12_Rotor": dict(cam=(1.7, 1.5, 3.05), at=(-.02, 0, 2.52), mm=60, **o), "13_Engine": dict(cam=(-2.9, 2.5, 1.35), at=(-1.05, 0, 1.45), mm=50, sun=300, **{**o, "pose": {}}),
        "14_Landing_Gear": dict(cam=(2.9, 2.7, .75), at=(.1, .55, .42), mm=48, **o),
        "15_Human_Scale": dict(cam=(5.6, 6.6, 1.7), at=(-.6, .4, 1.25), mm=46, figures=[((1.3, 2.15, 0, 200), "stand"), ((-1.6, 1.9, 0, 40), "stand"), *CREW], **o),
        "16_Operational": dict(cam=(6.0, -4.6, 1.35), at=(-.6, 0, 1.35), mm=46, sun=120, figures=CREW, **o),
        "17_Wireframe": dict(cam=(6.4, 5.0, 1.9), at=(-.7, 0, 1.35), mm=46, wire=True, **o),
    }


EXPL = {"Door_Left": (.45, 1.2, 0), "Door_Right": (.45, -1.2, 0), "Door_Left_Rear": (-.35, 1.2, 0), "Door_Right_Rear": (-.35, -1.2, 0), "Blade_Main*": (0, 0, .95), "*Hub*": (0, 0, .95), "Rotor_Main*": (0, 0, .95), "Swash*": (0, 0, .55),
        "Rotor_Tail*": (0, .55, 0), "Blade_Tail*": (0, .55, 0), "EngineDoor_Left*": (-.35, .75, -.1), "EngineDoor_Right*": (-.35, -.75, -.1), "Seat_Pilot": (.15, -.95, .75), "Seat_Copilot": (.15, .95, .75), "Nose*": (.55, 0, 0), "WireCutter_Lower": (.5, 0, -.35)}
m, a = little_bird("Transport"), little_bird("Mixed")
MH6 = {**m,
       "18_Exploded": dict(cam=(7.6, 6.4, 4.3), at=(-.5, 0, 1.75), mm=36, config=None, explode={**EXPL, "Bench_Left": (0, 1.05, -.1), "Bench_Right": (0, -1.05, -.1), "Rack_*Left": (0, 1.9, 0), "Rack_*Right": (0, -1.9, 0)}),
       "19_Four_Passengers": dict(cam=(4.6, 4.4, 1.55), at=(-.1, .2, 1.15), mm=46, config="Transport", figures=PAX + CREW),
       "20_Benches": dict(cam=(1.9, 3.1, 1.65), at=(.05, .85, .85), mm=42, config="Transport"),
       "21_Passengers_Front": dict(cam=(6.5, 0, 1.35), at=(0, 0, 1.25), mm=52, config="Transport", figures=PAX + CREW)}
AH6 = {**a,
       "18_Exploded": dict(cam=(7.6, 6.4, 4.1), at=(-.5, 0, 1.65), mm=36, config="Mixed", explode={**EXPL, "Gun*_Left": (.45, .55, -.25), "Gun*_Right": (.45, -.55, -.25), "RocketPod_Right": (0, -1.1, 0), "MissileRack_Left": (0, 1.1, 0), "Armor_Left": (.4, .75, .2), "Armor_Right": (.4, -.75, .2), "Sensor*": (.55, 0, -.12), "Ammo*": (-.35, 1.0, .75)}),
       "19_Config_Clean": dict(cam=(5.6, 4.6, 1.55), at=(-.4, 0, 1.3), mm=46, config="Clean"), "20_Config_Gun": dict(cam=(5.6, 4.6, 1.55), at=(-.4, 0, 1.3), mm=46, config="Gun"), "21_Config_Mixed": dict(cam=(5.6, 4.6, 1.55), at=(-.4, 0, 1.3), mm=46, config="Mixed"),
       "22_Weapons_Left": dict(cam=(2.4, 2.9, 1.15), at=(.0, 1.0, .75), mm=46, config="Mixed"), "23_Weapons_Right": dict(cam=(2.2, -2.9, 1.15), at=(.0, -1.0, .75), mm=46, config="Mixed", sun=120)}
OPEN = {"ramp": 28.28, "ramp_door": 23.85, "ramp_toe": 185.28}
CLOSED = {"ramp": 0, "ramp_door": 0, "ramp_toe": 0}
CREW47 = [("Pilot", "sit_pilot"), ("Copilot", "sit_pilot")]
SEATED = [(f"Passenger_{i:02d}", "sit") for i in range(1, 25)]
WORK = [(3.6, 0, 2.85, 45, .5), (1.2, 0, 2.75, 45, .5), (-1.4, 0, 2.65, 45, .5), (-3.2, 0, 2.6, 45, .5)]      # stand-ins for the seven dome lights
EYE47 = (6.42 - .11, -.53, 2.83)
B, A, X = dict(config="B_Personnel"), dict(config="A_HeavyCargo"), dict(config="C_Mixed")
CH47 = {
    "01_Front": dict(cam=(60, 0, 2.9), at=(0, 0, 2.9), ortho=21.5, **B), "02_Rear": dict(cam=(-60, 0, 2.9), at=(0, 0, 2.9), ortho=21.5, sun=20, **B),
    "03_Left": dict(cam=(0, 60, 2.6), at=(0, 0, 2.6), ortho=31.5, sun=290, **B), "04_Right": dict(cam=(0, -60, 2.6), at=(0, 0, 2.6), ortho=31.5, sun=110, **B),
    "05_Top": dict(cam=(0, 0, 60), at=(0, 0, 0), ortho=34, **B), "06_Bottom": dict(cam=(0, 0, -60), at=(0, 0, 0), ortho=34, ground=False, exposure=1.0, lamps=[(4, 8, -18, 10000, 12, 1)], **B),
    "07_Front_ThreeQuarter": dict(cam=(19.5, 12.5, 3.2), at=(.4, 0, 2.7), mm=46, **B), "08_Rear_ThreeQuarter": dict(cam=(-20, 12, 4.6), at=(-1.2, 0, 2.7), mm=46, sun=330, **B),
    "09_Cockpit_Exterior": dict(cam=(12.3, 3.6, 2.6), at=(6.7, 0, 2.45), mm=50, **B), "10_Pilot_View": dict(cam=EYE47, at=(EYE47[0] + 1, EYE47[1] + .22, EYE47[2] - .30), mm=17, exposure=.8, **B),
    "11_Interior": dict(cam=(-3.75, -.25, 2.45), at=(2.5, .1, 1.85), mm=20, exposure=1.0, lamps=WORK, pose=OPEN, **B),
    "12_Rotor_Front": dict(cam=(9.6, 3.4, 6.1), at=(5.72, 0, 4.72), mm=55, **B), "13_Engine": dict(cam=(-1.6, 5.4, 3.6), at=(-4.95, 1.2, 3.2), mm=48, **B),
    "14_Landing_Gear": dict(cam=(5.2, 5.2, .75), at=(2.1, 1.7, .72), mm=50, **B),
    "15_Human_Scale": dict(cam=(15.5, 13.5, 2.0), at=(1.6, 1.2, 2.3), mm=42, figures=[((7.4, 3.6, 0, 200), "stand"), ((2.0, 3.7, 0, -60), "stand"), ((.9, 3.9, 0, 100), "stand"), *CREW47], **B),
    "16_Operational": dict(cam=(18, -14.5, 1.9), at=(.2, 0, 2.7), mm=44, sun=120, figures=CREW47, **B),
    "17_Wireframe": dict(cam=(19.5, 12.5, 3.2), at=(.4, 0, 2.7), mm=46, wire=True, **B),
    "18_Exploded": dict(cam=(20, 20, 8.5), at=(-.2, 0, 3.6), mm=33, pose={"rotor": 40}, config="B_Personnel", explode={"Blade_Front*": (.0, 0, 2.2), "Hub_Front*": (0, 0, 2.2), "Rotor_Front*": (0, 0, 2.2), "Blade_Rear*": (0, 0, 2.0), "Hub_Rear*": (0, 0, 2.0), "Rotor_Rear*": (0, 0, 2.0), "Engine_L*": (0, 1.8, .4), "Engine_R*": (0, -1.8, .4),
                        "Ramp*": (-2.6, 0, 0), "Seat_L*": (0, 3.4, -.6), "Seat_R*": (0, -3.4, -.6), "Door_Left_Cockpit*": (.3, 1.3, 0), "Door_Right_Cockpit*": (.3, -1.3, 0), "Door_Right*": (0, -1.6, 0), "Wheel*": (0, 0, -.0), "Stowage*": (0, 3.6, 0)}),
    "19_Ramp_Closed": dict(cam=(-13.5, 5.2, 2.2), at=(-6.0, 0, 1.7), mm=44, sun=270, exposure=.8, lamps=WORK, pose=CLOSED, **B),
    "20_Ramp_Partial": dict(cam=(-13.5, 5.2, 2.2), at=(-6.0, 0, 1.7), mm=44, sun=270, exposure=.8, lamps=WORK, pose={"ramp": 16, "ramp_door": 23.85, "ramp_toe": 0}, **B),
    "21_Ramp_Deployed": dict(cam=(-13.5, 5.2, 2.2), at=(-6.0, 0, 1.7), mm=44, sun=270, exposure=.8, lamps=WORK, pose=OPEN, **B),
    "22_Cargo_Interior": dict(cam=(-3.75, .25, 2.45), at=(2.5, -.1, 1.75), mm=20, exposure=1.0, lamps=WORK, pose=OPEN, **A),
    "23_Troop_Interior": dict(cam=(4.75, 0, 2.55), at=(-1.5, 0, 1.75), mm=20, exposure=1.0, lamps=WORK, pose=OPEN, figures=SEATED[:10] + SEATED[12:22], **B),
    "24_Fully_Occupied": dict(cam=(-3.6, 0, 2.5), at=(3.0, 0, 1.75), mm=20, exposure=1.0, lamps=WORK, pose=OPEN, figures=SEATED, **B),
    "25_Internal_Cargo": dict(cam=(-10.4, .25, 1.75), at=(-1.0, 0, 1.6), mm=40, sun=20, exposure=1.1, lamps=[*WORK, (-9.6, .9, 2.6, 260, 1.0, "fwd")], pose=OPEN, cargo=[("Cargo_Food_100", "CargoLarge_01_OnRollers"), ("Cargo_Electronics_100", "CargoLarge_02_OnRollers"), ("Cargo_Oil_100", "CargoLarge_03_OnRollers")], **A),
    "26_Mixed_Load": dict(cam=(-3.7, -.3, 2.5), at=(2.6, .1, 1.6), mm=20, exposure=1.0, lamps=WORK, pose=OPEN, cargo=[("Cargo_Fuel_66", "Cargo_02")], figures=SEATED[:6] + SEATED[12:18], **X),
    "27_External_Cargo": dict(cam=(19, 14, .6), at=(.2, 0, 1.0), mm=36, ground=False, clip=("Rotor_Operating", 0), pose={"susp_front": -.10, "susp_rear": -.10}, cargo=[("Cargo_Steel_Sling", "CargoHook_Centre")], figures=CREW47, **B),
    "28_Rotor_Rear": dict(cam=(-1.9, 3.6, 7.4), at=(-6.2, 0, 5.75), mm=52, **B),
    "29_Both_Rotors": dict(cam=(16, 17, 12), at=(0, 0, 3.9), mm=36, pose={"rotor": 40}, **B),
}
CARGO = {}
for _i, _r in enumerate(("ConstructionMaterials", "Steel", "Aluminum", "Food", "Oil", "Fuel", "Electronics")):
    _y = -3.4 * _i
    CARGO[f"{_i + 1:02d}_{_r}"] = dict(cam=(8.3, _y + 6.2, 2.4), at=(3.75, _y, .50), mm=39, config=_r)
    CARGO[f"{_i + 8:02d}_{_r}_Sling"] = dict(cam=(9.2 + 5.2, _y + 4.0, 1.9), at=(9.2, _y, 1.95), mm=35, config=_r)
CARGO["15_Equipment"] = dict(cam=(12.6, -2.6, 4.6), at=(4.7, 6.9, .45), mm=36, config="Equipment")
CARGO["17_Ratchet_Strap"] = dict(cam=(5.3, 12.9, 1.1), at=(3.95, 11.2, .03), mm=34, config="Equipment")
CARGO["18_Chain_Binder"] = dict(cam=(8.3, 12.7, 1.0), at=(7.5, 11.2, .03), mm=32, config="Equipment")
CARGO["16_All"] = dict(cam=(20, 6, 8), at=(5.6, -8.0, .2), mm=32, config="All")
_L = [("mh6", "Transport", (9.5, 13.0, 0, 0)), ("ah6", "Mixed", (9.5, -13.0, 0, 0))]
COMPARE = {"All_Three_Same_Scale": dict(asset="ch47", cam=(33, 0, 6.0), at=(0, 0, 2.2), mm=34, extra=_L, figures=[((11.5, 9.6, 0, 0), "stand"), ((11.5, -9.6, 0, 0), "stand"), ((11.5, 3.0, 0, 0), "stand")], aspect=.46, **B),
           "All_Three_Side": dict(asset="ch47", cam=(0, 90, 2.9), at=(-1.0, 0, 2.9), ortho=54, sun=290, extra=[("mh6", "Transport", (18.5, 0, 0, 0)), ("ah6", "Mixed", (-20.5, 0, 0, 0))], aspect=.27, **B)}
SHOTS = {"mh6": MH6, "ah6": AH6, "ch47": CH47, "cargo": CARGO, "compare": COMPARE}
TURN = {"mh6": dict(at=(-1.1, 0, 1.25), r=10.2, h=1.5, mm=42, config="Transport"), "ah6": dict(at=(-1.1, 0, 1.25), r=10.2, h=1.5, mm=42, config="Mixed"), "ch47": dict(at=(0, 0, 2.4), r=29, h=4.0, mm=44, config="B_Personnel")}
