"""Cameras and staging of every review picture. Metres, +X forward, +Y left, +Z up."""
C = (-1.0, 0, 1.35)
PAX = [(f"Passenger_{s}_{e}", "sit_bench") for s in ("Left", "Right") for e in ("Front", "Rear")]
CREW = [("Pilot", "sit_pilot"), ("Copilot", "sit_pilot")]
EYE = (.505, -.33, 1.655)


def little_bird(cfg):
    o = dict(config=cfg)
    return {
        "01_Front": dict(cam=(30, 0, 1.5), at=(0, 0, 1.45), ortho=9.0, **o), "02_Rear": dict(cam=(-32, 0, 1.5), at=(0, 0, 1.45), ortho=9.0, sun=20, **o),
        "03_Left": dict(cam=(-1.5, 30, 1.4), at=(-1.5, 0, 1.4), ortho=10.4, sun=290, **o), "04_Right": dict(cam=(-1.5, -30, 1.4), at=(-1.5, 0, 1.4), ortho=10.4, sun=110, **o),
        "05_Top": dict(cam=(-1.2, 0, 30), at=(-1.2, 0, 0), ortho=16.5, **o), "06_Bottom": dict(cam=(-1.2, 0, -30), at=(-1.2, 0, 0), ortho=16.5, ground=False, exposure=1.0, **o),
        "07_Front_ThreeQuarter": dict(cam=(6.4, 5.0, 1.9), at=(-.7, 0, 1.35), mm=46, **o), "08_Rear_ThreeQuarter": dict(cam=(-8.6, 5.2, 2.7), at=(-1.6, 0, 1.4), mm=48, sun=330, **o),
        "09_Cockpit_Exterior": dict(cam=(3.3, 1.7, 1.75), at=(.7, 0, 1.42), mm=48, **o), "10_Pilot_View": dict(cam=EYE, at=(EYE[0] + 1, EYE[1] + .10, EYE[2] - .24), mm=19, exposure=.8, **o),
        "11_Interior": dict(cam=(.05, 1.05, 1.80), at=(.75, -.20, 1.25), mm=24, exposure=1.0, hide=["Door_Left*", "Bench*Left*"], **o),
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
       "18_Exploded": dict(cam=(6.6, 5.6, 4.4), at=(-.6, 0, 1.35), mm=38, config=None, explode={**EXPL, "Bench_Left": (0, 1.05, -.1), "Bench_Right": (0, -1.05, -.1), "Rack_*Left": (0, 1.9, 0), "Rack_*Right": (0, -1.9, 0)}),
       "19_Four_Passengers": dict(cam=(4.6, 4.4, 1.55), at=(-.1, .2, 1.15), mm=46, config="Transport", figures=PAX + CREW),
       "20_Benches": dict(cam=(1.9, 3.1, 1.65), at=(.05, .85, .85), mm=42, config="Transport"),
       "21_Passengers_Front": dict(cam=(6.5, 0, 1.35), at=(0, 0, 1.25), mm=52, config="Transport", figures=PAX + CREW)}
AH6 = {**a,
       "18_Exploded": dict(cam=(6.6, 5.6, 4.0), at=(-.6, 0, 1.15), mm=38, config="Mixed", explode={**EXPL, "Gun*_Left": (.45, .55, -.25), "Gun*_Right": (.45, -.55, -.25), "RocketPod_Right": (0, -1.1, 0), "MissileRack_Left": (0, 1.1, 0), "Armor_Left": (.4, .75, .2), "Armor_Right": (.4, -.75, .2), "Sensor*": (.55, 0, -.12), "Ammo*": (-.35, 1.0, .75)}),
       "19_Config_Clean": dict(cam=(5.6, 4.6, 1.55), at=(-.4, 0, 1.3), mm=46, config="Clean"), "20_Config_Gun": dict(cam=(5.6, 4.6, 1.55), at=(-.4, 0, 1.3), mm=46, config="Gun"), "21_Config_Mixed": dict(cam=(5.6, 4.6, 1.55), at=(-.4, 0, 1.3), mm=46, config="Mixed"),
       "22_Weapons_Left": dict(cam=(2.4, 2.9, 1.15), at=(.0, 1.0, .75), mm=46, config="Mixed"), "23_Weapons_Right": dict(cam=(2.2, -2.9, 1.15), at=(.0, -1.0, .75), mm=46, config="Mixed", sun=120)}
SHOTS = {"mh6": MH6, "ah6": AH6}
TURN = {"mh6": dict(at=(-1.1, 0, 1.25), r=10.2, h=1.5, mm=42, config="Transport"), "ah6": dict(at=(-1.1, 0, 1.25), r=10.2, h=1.5, mm=42, config="Mixed")}
