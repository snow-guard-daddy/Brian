"""Assemble the AH-64E: returns {part name: list of pieces}."""
import ah64e_airframe as A
import ah64e_moving as M
from common import shapes


def build(ac):
    p = {}
    p["fuselage"], p["canopy_glass"] = A.fuselage(ac)
    p["interior"], p["crew"], p["transmission_fairing"] = A.interior(), A.crew(), A.transmission_fairing(ac)
    p["tail_boom"], p["fin"], p["intermediate_gearbox"], p["tail_gearbox"] = A.tail_boom(ac), A.fin(ac), A.intermediate_gearbox(), A.tail_gearbox(ac)
    for side, s in (("l", 1), ("r", -1)):
        p[f"avionics_bay_{side}"], p[f"stub_wing_{side}"] = A.avionics_bay(ac, s), A.stub_wing(ac, s)
        p[f"engine_cowl_{side}"], p[f"engine_inlet_{side}"], p[f"exhaust_{side}"] = A.engine(ac, s)
        p[f"gear_main_{side}"] = M.gear_main(ac, s)
        p[f"wheel_main_{side}"] = shapes.tyre(ac.head(f"wheel_main_{side}"), ac.dim("main_wheel_radius"), .23, s)
    for i in range(1, 5):
        p[f"pylon_{i}"] = A.pylon(ac, i)
        p[f"main_blade_{i}"], p[f"main_pitch_link_{i}"], p[f"tail_blade_{i}"] = M.main_blade(ac, i), M.pitch_link(ac, i), M.tail_blade(ac, i)
    p["rocket_pod_1"], p["hellfire_launcher_2"], p["hellfire_launcher_3"], p["rocket_pod_4"] = A.rocket_pod(ac, 1), A.hellfire_launcher(ac, 2), A.hellfire_launcher(ac, 3), A.rocket_pod(ac, 4)
    p["mast_static"], p["longbow_radome"], p["air_data_sensor"] = A.mast_static(ac), A.longbow_radome(ac), A.air_data_sensor(ac)
    p["main_rotor_hub"], p["swashplate_fixed"], p["swashplate_rotating"] = M.main_hub(ac), M.swash_fixed(ac), M.swash_rotating(ac)
    p["tail_rotor_hub"], p["tail_teeter_a"], p["tail_teeter_b"] = M.tail_hub(ac), M.tail_teeter(ac, "a"), M.tail_teeter(ac, "b")
    p["stabilator"], p["gear_tail"], p["gear_tail_fork"] = M.stabilator(ac), M.gear_tail(ac), M.gear_tail_fork(ac)
    p["wheel_tail"] = shapes.tyre(ac.head("wheel_tail"), ac.dim("tail_wheel_radius"), .14, 1, tread=2)
    p["gun_turret"], p["gun_m230"] = M.gun_turret(ac), M.gun_m230(ac)
    p["tads_turret"], p["tads_sensor"], p["tads_glass"] = M.tads_turret(ac), M.tads_sensor(ac), M.tads_glass(ac)
    p["pnvs_turret"], p["pnvs_sensor"], p["pnvs_glass"] = M.pnvs_turret(ac), M.pnvs_sensor(ac), M.pnvs_glass(ac)
    p["main_rotor_blur"] = shapes.blur_disc(ac.head("main_rotor_hub"), ac.axis("main_rotor_hub"), 1.2, ac.dim("main_rotor_diameter") / 2)
    p["tail_rotor_blur"] = shapes.blur_disc(ac.head("tail_rotor_hub"), ac.axis("tail_rotor_hub"), .25, ac.dim("tail_rotor_diameter") / 2)
    return p
