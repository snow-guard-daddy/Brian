"""CH-47F: agreed shape and position of everything two sub-modules share. Level body frame, metres: +X forward, +Y left, +Z up.
x = 0 is midway between the rotor hubs. On the ground the aircraft sits 2.5 degrees nose-up; build.py applies that at the end.
Sources: Boeing and Vertipedia CH-47D/F figures; the Vertipedia three-view, measured at 18.68 mm per pixel along and 17.7 mm per pixel up."""
STANCE = 2.5
HUB_FRONT, HUB_REAR = (5.93, 0, 4.50), (-5.93, 0, 6.03)        # blade-root plane; total height 5.8 m on the ground
MAST_TILT_FRONT, MAST_TILT_REAR = 9.0, 4.0                      # forward tilt of the rotor shafts, degrees
ROTOR_R, CHORD, TWIST, BLADES, RPM = 9.145, .813, -12.0, 3, 225
NOSE_X, TAIL_X = 7.95, -7.93                                     # fuselage 15.88 m
# Constant section between x = 4.6 and x = -4.1
HALF_W, BELLY_Z, ROOF_Z, TUNNEL_Z = 1.28, .80, 3.24, 3.41       # tunnel: drive-shaft fairing along the roof, half width .30
# Cabin clear space (the inner faces of the lining)
CABIN_X = (5.08, -4.12)                                          # cockpit bulkhead side, ramp hinge
CABIN_HALF_W, FLOOR_Z, CEIL_Z = 1.145, 1.02, 3.00
WALL_X = 5.70                                                    # cockpit bulkhead with the walk-through; between it and 5.08 is the companionway (electronics racks)
AISLE_HALF_W = .36                                               # walk-through opening and gap between the pilots' seats and pedestal
WINDOWS_L, WINDOWS_R = (4.88, 2.85, .76, -1.37, -3.43), (2.85, .76, -1.37, -3.43)
WINDOW_Z, WINDOW_R = 2.32, .225                                  # clear glass radius of the round windows
DOOR_X, DOOR_Z = (5.22, 4.36), (1.04, 2.76)                      # right-hand cabin door opening (y < 0): upper hatch swings in and up, lower half is the airstair
# Ramp: hinge line across the floor's aft end
RAMP_HINGE, RAMP_LEN, RAMP_HALF_W = (-4.12, 0, 1.02), 2.35, 1.12
RAMP_CLOSED_DEG = 16.0                                           # slope of the ramp's inner floor when shut, rising aft. Channel "ramp": 0 = shut, positive = lowered
RAMP_DOWN_DEG = 28.28                                            # fully lowered: tip just on the ground (tuned by ch47_cabin)
CARGO_DOOR_TOP = (-7.72, 2.62)                                   # x, z of the top edge of the rear opening
# Fuselage underside aft of the hinge is the ramp's outer skin; the sides narrow from HALF_W at x = -4.6 to .95 at the tail
SPONSON = dict(x=(3.55, -5.35), half_w=1.89, z=(.80, 2.08))      # fuel pods along both sides
GEAR_F, GEAR_R, WHEEL_R = (2.12, 1.60), (-4.73, 1.70), .33       # x, y of the wheel posts; wheel centres are WHEEL_R above the ground
ENGINE_L = dict(x=(-3.60, -6.25), y=1.30, z=3.47, r=.36)         # mirrored on the right
PYLON_F = dict(x=(6.77, 4.17)); PYLON_R = dict(x=(-3.09, -8.02)) # base extents
EYE_PILOT, EYE_COPILOT = (6.42, -.53, 2.55), (6.42, .53, 2.55)   # pilot sits on the right
COCKPIT_FLOOR_Z = 1.02
SUBMODULES = ("airframe", "cabin", "cockpit")
