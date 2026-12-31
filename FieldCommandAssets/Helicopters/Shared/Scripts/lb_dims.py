"""MH-6 / AH-6 Little Bird: agreed shape and position of everything two sub-modules share. Metres: +X forward, +Y left, +Z up.
Origin on the ground under the main rotor hub.
Sources: Vertipedia MD 530F and OH-6A sheets, GlobalAir MD 530F sheet; proportions measured from the Vertipedia MH-6 and AH-6 photographs."""
STANCE = 0.0
HUB, ROTOR_R, CHORD, BLADES, RPM = (0, 0, 2.50), 4.18, .171, 6, 477
TAIL_HUB, TAIL_R, TAIL_CHORD, TAIL_BLADES, TAIL_RPM = (-4.95, .34, 1.86), .72, .125, 4, 2848    # tail rotor on the left, pushing
NOSE_X, BELLY_Z, ROOF_Z, HALF_W = 1.82, .60, 2.05, .71           # egg-shaped cabin; widest at x = .25, z = 1.24
# Clear space inside
FLOOR_Z = .80                                                     # cockpit and cabin floor, flat from x = 1.35 to x = -.75, half width .55 in the cockpit, .60 aft
CEIL_Z = 1.95
BULKHEAD_X = .02                                                  # seat bulkhead between cockpit and cabin; seat backs lean on it. It carries the mast load up to the rotor
CABIN_AFT_X = -.80                                                # firewall; the engine bay is behind it
SEAT_REF = (.36, .33, 1.02)                                       # copilot (left) seat cushion top, centre; pilot is mirrored on the right (y < 0)
EYE_PILOT, EYE_COPILOT = (.47, -.33, 1.80), (.47, .33, 1.80)
PANEL_X = (1.02, 1.20)                                            # instrument console: face about x = 1.02, body forward of it, half width .23, top z = 1.50, stands on the floor on the centreline
NOSE_BOX = dict(x=1.45, half_w=.17, z=(.80, 1.48))                # solid nose fairing between the lower windows; the airframe module models it
DOOR_F = dict(x=(.95, .08), z=(.93, 1.88))                        # front door openings on both sides (rounded)
DOOR_R = dict(x=(.00, -.76), z=(.86, 1.76))                       # rear door openings on both sides
SUBMODULES = ("airframe", "cockpit")
