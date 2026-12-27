"""Assemble the UH-60M: returns {part name: object}."""
import uh60m_airframe as A
import uh60m_moving as M


def build(ac):
    p = {}
    fus, glass = A.fuselage(ac)
    p["fuselage"], p["cockpit_glass"], p["cabin_glass"] = fus, glass["cockpit"], glass["cabin"]
    p["interior"], p["crew"], p["transmission_fairing"], p["apu_exhaust"] = A.interior(), A.crew(), A.transmission_fairing(ac), A.apu()
    for n in ("fuselage", "cockpit_glass", "interior", "crew"):
        A.trim_nose(p[n])
    p["tail_boom"], p["tail_pylon"], p["intermediate_gearbox"], p["tail_gearbox"] = A.tail_boom(ac), A.tail_pylon(ac), A.intermediate_gearbox(), A.tail_gearbox(ac)
    for side, s in (("l", 1), ("r", -1)):
        p[f"engine_cowl_{side}"], p[f"engine_inlet_{side}"], p[f"exhaust_{side}"] = A.engine(s)
        p[f"esss_wing_{side}"], p[f"esss_pylon_{side}"] = A.esss(s)
        p[f"cabin_door_{side}"], p[f"cabin_door_glass_{side}"] = A.cabin_door(s)
        p[f"gear_main_{side}"] = M.gear_main(ac, s)
        p[f"wheel_main_{side}"] = M.tyre(ac.head(f"wheel_main_{side}"), ac.dim("main_wheel_radius"), .24, s)
    p["main_rotor_hub"], p["swashplate_fixed"], p["swashplate_rotating"] = M.main_hub(ac), M.swash_fixed(ac), M.swash_rotating(ac)
    p["tail_rotor_hub"], p["stabilator"] = M.tail_hub(ac), M.stabilator(ac)
    for i in range(1, 5):
        p[f"main_blade_{i}"], p[f"main_pitch_link_{i}"], p[f"tail_blade_{i}"] = M.main_blade(ac, i), M.pitch_link(ac, i), M.tail_blade(ac, i)
    p["gear_tail"], p["gear_tail_fork"] = M.gear_tail(ac), M.gear_tail_fork(ac)
    p["wheel_tail"] = M.tyre(ac.head("wheel_tail"), ac.dim("tail_wheel_radius"), .15, 1, tread=2)
    p["main_rotor_blur"] = M.blur_disc(ac.head("main_rotor_hub"), ac.axis("main_rotor_hub"), 1.2, ac.dim("main_rotor_diameter") / 2)
    p["tail_rotor_blur"] = M.blur_disc(ac.head("tail_rotor_hub"), ac.axis("tail_rotor_hub"), .3, ac.dim("tail_rotor_diameter") / 2)
    return p
