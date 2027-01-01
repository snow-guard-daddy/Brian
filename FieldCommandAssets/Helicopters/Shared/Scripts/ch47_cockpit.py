"""CH-47F cockpit: five-display panel, centre console, overhead panel, crew seats, controls, breaker panels, folding jump seat."""
import math

import numpy as np
from mathutils import Matrix, Vector

import ch47_dims as D
from fc import instruments as I
from fc import kit as K
from fc.canvas import BLACK, DUST, WHITE_INK, YELLOW_INK, fbm, lin, smooth
from fc.model import BARE, CUSHION, DARK, GREEN, REDPAINT, RUBBER, SEAL, WEB, WHITE, YELLOW

V, R = Vector, K.round_poly
AZ, PZ = D.COCKPIT_FLOOR_Z, 1.32                     # aisle floor, raised heel platforms of the pilots
SY = abs(D.EYE_PILOT[1])
SO = V((D.EYE_PILOT[0] - .47, 0, D.EYE_PILOT[2] - .78 - 1.08))       # moves the shared crew seat here, eyes .78 above the cushion
SX, SZ = .36 + SO.x, 1.08 + SO.z                     # cushion centre and top
SIDES = {"": -1, "_Copilot": 1}
CYC = (6.640, PZ + .045)                             # cyclic pivot
COL = {-1: (6.300, -.238, 1.560), 1: (6.300, .826, 1.560)}     # thrust lever pivots, on each pilot's left
PED = (6.930, .092, 1.372)                           # pedal pivots: x, half spacing, z
STEP_X, AISLE_Y, CON_Y = 6.228, .300, .168           # riser between aisle and platform, aisle half width, console half width


def hw(x, z):
    """Clear half width inside the shell. Its stations lean back with the windscreen."""
    try:
        import ch47_airframe as A
        s = x
        for _ in range(4):
            s = x + A.lean(s) * (z - A.LEAN_Z)
        return max(0, A.half_width(min(s, 7.72), z) - A.SKIN)
    except Exception:
        return float(np.interp(x, [5.7, 6.6, 7.2, 7.6], [1.2, 1.12, .95, .5]))


def roof(x):
    """Inside of the roof near the centreline, measured on the finished shell."""
    return float(np.interp(x, [5.75, 5.90, 6.05, 6.20, 6.35, 6.50, 6.65, 6.72, 6.80, 6.86], [3.153, 3.138, 3.120, 3.102, 3.079, 3.053, 3.030, 3.005, 2.936, 2.861]))


def sill(y):
    """x of the inside of the windscreen sill at height 2.40, measured on the finished shell."""
    return float(np.interp(abs(y), [0, .2, .4, .6, .7, .8, .85, .9, .95, 1.0], [7.077, 7.067, 7.041, 6.992, 6.970, 6.936, 6.930, 6.910, 6.887, 6.862]))


def shoulder(y):
    """Height of the instrument panel at y: its upper corners are cut off under the narrowing nose."""
    return float(np.interp(abs(y), [0, .55, .675, .700, .900], [M_H, M_H, M_H - .001, .332, .228]))


# ================================================================ what the instruments show
G, A_, W_, C_, RD = I.GRN, I.AMBER, I.WHT, I.CYAN, I.REDC
HELI = {
    "fly": (118, 2360, 84, 61, 1.5, 2.0, 80, 640), "course": 97, "wpt": "PZ OTTER", "route": ("RP 2", "RP 3", "PZ OTTER"),
    "eng_title": "ENGINES  /  DRIVE TRAIN",
    "eng": [("TORQUE", "%", (62, 61), 0, 130, ((100, G), (123, A_), (130, RD))), ("PTIT", "°C", (728, 735), 0, 1000, ((816, G), (900, A_), (1000, RD))),
            ("NG", "%", (91.2, 90.8), 0, 120, ((105, G), (111, A_), (120, RD))), ("NR", "%", (100,), 0, 120, ((96, A_), (102, G), (120, RD)))],
    "small": [("ENGINE          1      2", (("OIL PSI", 62, 64), ("OIL °C", 88, 91), ("FUEL PPH", 1290, 1275), ("CHIP", "OK", "OK"), ("ANTI ICE", "OFF", "OFF")), 2, 74), ("XMSN          PSI     °C", (("FWD", 54, 88), ("AFT", 52, 92), ("COMB", 58, 84), ("ENG 1", 48, 79), ("ENG 2", 49, 81)), 78, 72), ("HYDRAULICS        PSI", (("FLT CONTR 1", 3010), ("FLT CONTR 2", 2990), ("UTILITY", 3020)), 2, 74, 40), ("HOOK LOAD         LB", (("FWD", 4200), ("MID", 0), ("AFT", 4350)), 78, 72, 40)],
    "cas": (("AFCS  BOTH", G), ("HOOKS ARMED", A_), ("PITOT HEAT ON", W_), ("APU OFF", W_), ("CABIN DOOR OPEN", A_), ("RAMP UP", W_)),
    "sys_title": "HYD  /  ELEC  /  CARGO",
    "sys": [("HYDRAULICS", (("FLT CONTR 1", "3010 PSI", G), ("FLT CONTR 2", "2990 PSI", G), ("UTILITY", "3020 PSI", G)))],
}
CDU_NAV = (("ACT RTE  OTTER 1", "1/2", W_), ("RP 1", "1402Z", G), ("BRG 084", "DTG 6.2", W_), ("RP 2", "1406Z", G), ("BRG 097", "DTG 12.4", W_), ("RP 3", "1411Z", G), ("BRG 121", "DTG 18.9", W_), ("PZ OTTER", "1418Z", I.MAG), ("SCRATCH", "MGRS", W_), ("[38S MB 51203377]", "", C_))
CDU_PERF = (("PERFORMANCE", "1/2", W_), ("GROSS WT", "38420 LB", G), ("SLING LOAD", "FWD + AFT", W_), ("CARGO", "8550 LB", G), ("TQ AVAIL OGE", "DUAL", W_), ("TQ HOVER", "78 %", G), ("VNE", "BEST RNG", W_), ("150 KIAS", "128 KIAS", G), ("PRESS ALT", "OAT", W_), ("[2400 FT]", "+18 C", C_))
CAUT = [("ENG 1\nFAIL", RD), ("ENG 2\nFAIL", RD), ("XMSN OIL\nPRESS", RD), ("LOW\nRPM", RD), ("ENG 1\nCHIP", A_), ("ENG 2\nCHIP", A_), ("XMSN\nCHIP", A_), ("XMSN\nHOT", A_), ("HYD\nFLT CONT", A_), ("L FUEL\nLOW", A_), ("R FUEL\nLOW", A_), ("APU\nON", G)]

M_ORG, M_TILT, M_W, M_H = (6.926, 0, 2.034), 8.0, 1.800, .357
CA0, CA1 = V((6.711, 0, 1.841)), V((6.912, 0, 2.024))         # steep upper part of the centre console
CB0, CB1 = V((6.238, 0, 1.722)), V((6.707, 0, 1.838))         # long lower part


def plate(b, u, v, w, h, mat=0, q=.003, r=.002):
    b.face.raised(I.rrect(w, h, r, 1, u, v), [(0, -q), (0, -.0005), (.0005, 0)], mat, b.M)


class Board(I.Board):
    legend = 1.4


def boards():
    out = [main_panel(), console_top(), console_low(), console_aft(), overhead_board(), breakers(1), breakers(-1), side_panel(1), side_panel(-1)]
    return {b.name: b for b in out}


def main_panel():
    t = math.radians(M_TILT)
    b = Board("Panel", M_ORG, (0, -1, 0), (math.sin(t), 0, math.cos(t)), M_W, M_H)
    # face sheet, left out behind the displays
    plate(b, 0, .0500, M_W, .100)
    plate(b, 0, .3480, 1.350, .018)
    for s in (1, -1):
        plate(b, s * .2180, .2235, .240, .246), b.face.raised([(s * u, v) for u, v in ((.700, .1005), (.900, .1005), (.900, .2280), (.700, .3320))[::s]], [(0, -.003), (0, -.0005), (.0005, 0)], 0, b.M)
    b.solid.raised(I.rrect(1.398, .240, .001, 1, 0, .2205), [(0, -.012), (0, -.0045)], 0, b.M)
    pages = {-.6080: I.flight_page(152, 203, HELI, 1), -.4265: I.fuel_page(152, 203, HELI), 0: I.engine_page(152, 203, HELI), .4265: I.map_page(152, 203, HELI, 6), .6080: I.flight_page(152, 203, HELI)}
    for u, pg in pages.items():
        b.display(u, .2235, .152, .2032, pg, glow=.7 if u == .4265 else .8)
    # between pilot's displays and the centre: standby flight display and clock
    u = .2180
    b.screen(u, .272, .078, .078, stby_page, .8, rim=.010, t=.012)
    for k, t_ in enumerate(("CAGE", "BARO", "HP/IN")):
        b.label(u - .028 + k * .028, .2200, t_, .0020)
    b.label(u, .3240, "STANDBY FLIGHT DISPLAY", .0022)
    b.gauge(u - .058, .165, .0285, I.clock(24.8), needles=[(2.53, .55, .10), (6.4, .80, .07)], knob=True)
    b.gauge(u + .058, .165, .0285, I.simple(24.8, 0, 120, 20, 5, "ROTOR", "% RPM", (96, 102), (102, 106), 106), 100)
    b.label(u - .058, .2060, "CLOCK", .0021).label(u + .058, .2060, "STBY NR", .0021)
    b.label(u, .1180, "RADIO CALL  08-08047", .0036, f="bold")
    # copilot's side: fire handles on a hazard plate
    u = -.2180
    b.hazard(u, .2870, .216, .092, .009)
    b.fill(u, .3190, .130, .0125, (16, 16, 16)), b.label(u, .3190, "FIRE EMERGENCY", .0050, (235, 190, 40), f="bold")
    for e, n in ((-1, "ENG 1"), (1, "ENG 2")):
        x = u + e * .058
        b.fill(x, .2560, .044, .0100, (16, 16, 16)), b.label(x, .2560, n + "  PULL", .0032, (235, 190, 40), f="bold")
        b.solid.turn([(.011, 0), (.011, .010), (.008, .012), (.008, .026)], 14, DARK, b.M, x, .2850)
        b.solid.raised(I.rrect(.086, .0200, .0060, 2, x, .2850), [(.0030, .024), (0, .027), (0, .037), (.0030, .040)], REDPAINT, b.M)
        b.face.raised(I.rrect(.050, .0110, .001, 1, x, .2850), [(0, .0396), (0, .0406)], 9, b.M)
        b.art.append((x, .2850, .050, .0110, I.annunciator(50, 11, (("FIRE PULL", RD),), 1), .25, .3))
    b.label(u, .2270, "AGENT DISCHARGE", .0024)
    b.selector(u, .1960, .0100, 0, 0, .016)
    b.label(u - .030, .1960, "BTL 1", .0024).label(u + .030, .1960, "BTL 2", .0024).label(u, .2145, "OFF", .0022)
    b.button(u - .078, .1960, .017, .014, "TEST", w0=0, size=.0026).label(u - .078, .2095, "FIRE DET", .0021)
    b.lamp(u + .078, .1960, REDPAINT, .0050, 0).label(u + .078, .2095, "APU FIRE", .0021)
    b.lights(u, .1420, .212, .044, I.annunciator(212, 44, CAUT, 6, ("APU\nON",)), glow=.6)
    # above the displays: master caution for each pilot, and glare-shield lip screws
    for s in (1, -1):
        b.lights(s * .5175, .3480, .150, .0125, I.annunciator(150, 13, (("MASTER CAUTION", A_), ("ENG OUT", RD), ("LOW RPM", RD)), 3), glow=.10, t=.003)
    for u in (-.885, -.660, -.325, -.110, .110, .325, .660, .885):
        b.screw(u, .3480 if abs(u) < .8 else .1880, 0, .0034), b.screw(u, .0080, 0, .0034)
    # lower strip under the displays
    for s in (1, -1):
        c = s * .5175
        b.knob(c - .170, .050, .0085, .015, 0, a=-40).label(c - .170, .0680, "HDG", .0023).knob(c - .125, .050, .0085, .015, 0, a=60).label(c - .125, .0680, "CRS", .0023)
        for k, t_ in enumerate(("PILOT", "NVG", "EGI", "RA")):
            b.toggle(c - .075 + k * .032, .050, (1, -1, 1, 1)[k], 0, .9).label(c - .075 + k * .032, .0690, t_, .0022).label(c - .075 + k * .032, .0315, ("CPLT", "OFF", "2", "OFF")[k], .0020)
        for k, t_ in enumerate(("PNL", "MFD", "FLOOD")):
            b.knob(c + .070 + k * .038, .050, .0065, .012, 0, a=-90 + 70 * k + s * 20).label(c + .070 + k * .038, .0680, t_, .0022)
        b.label(c + .108, .0310, "LIGHTING", .0022).line([(c + .062, .0360), (c + .154, .0360)], .0004)
        b.line([(c - .185, .0860), (c + .165, .0860)], .0004).label(c - .010, .0905, "PILOT" if s > 0 else "COPILOT", .0024)
        # outer ends: air outlet, call plate, check list
        e = s * .8060
        b.solid.turn([(.041, 0), (.041, .006), (.038, .009), (.034, .009), (.031, .002), (.027, .001), (.022, .010), (.012, .014)], 26, [SEAL, SEAL, SEAL, SEAL, SEAL, SEAL, DARK, DARK], b.M, e, .0480)
        for k in (-1, 0, 1):
            b.solid.raised(I.rrect(.038, .0022, 0, 0, e, .0480 + k * .009), [(0, .012), (0, .0165)], SEAL, b.M)
        b.label(e, .0945, "PULL FOR AIR", .0026)
        b.fill(e - s * .012, .1700, .122, .108, (22, 23, 24), .001, (150, 150, 145))
        rows = ("BEFORE LANDING", "1  AFCS ......... BOTH", "2  CRUISE GUIDE .. GRN", "3  PARK BRAKE .... SET", "4  SWIVEL LOCK .. LOCK", "5  FUEL ....... CHECK", "6  CREW ....... READY") if s > 0 else ("BEFORE TAKEOFF", "1  ENG COND ..... FLT", "2  NR ......... 100 %", "3  AFCS ........ BOTH", "4  HYD ....... NORMAL", "5  CAUTIONS ..... OUT", "6  CREW ....... READY")
        for k, t_ in enumerate(rows):
            b.label(e - s * .012 if k == 0 else e - s * .012 - .055, .2150 - k * .0148, t_, .0036 if k == 0 else .0030, anchor="mm" if k == 0 else "lm", f="bold" if k == 0 else "mono")
        b.lamp(s * .7350, .2700, GREEN, .0045, 0).label(s * .7350, .2850, "PITOT HEAT", .0022).toggle(s * .7850, .2470, 1, 0, .9).label(s * .7850, .2620, "STATIC", .0021)
    # centre of the strip: parking brake, heading hold, swivel lock
    b.solid.turn([(.012, 0), (.012, .004), (.007, .006), (.007, .020), (.015, .024), (.015, .034), (.011, .037)], 16, [BARE, BARE, BARE, BARE, SEAL, SEAL, SEAL], b.M, .060, .046)
    b.label(.060, .0720, "PARKING BRAKE", .0024).label(.060, .0215, "PULL TO SET", .0021)
    b.toggle(-.070, .048, 1, 0).label(-.070, .0690, "HDG HOLD", .0023).label(-.070, .0290, "OFF", .0021)
    b.guard(-.030, .048, w=0).label(-.030, .0720, "SWVL UNLK", .0021)
    b.lamp(.012, .048, GREEN, .0042, 0).label(.012, .0650, "LOCKED", .0021)
    return b


def console_top():
    d = CA1 - CA0
    q = Board("ConsoleUpper", CA0, (0, -1, 0), d, .330, d.length)
    L = d.length
    plate(q, 0, L / 2, .330, L)
    q.cdu(-.0820, L - .150, CDU_PERF, "PERF", "CDU 1"), q.cdu(.0820, L - .150, CDU_NAV, "FLIGHT PLAN", "CDU 2")
    # AFCS and cargo hook heads
    q.plate(-.0820, .0640, .160, .118), q.plate(.0820, .0640, .160, .118)
    q.label(-.0820, .1160, "AUTOMATIC FLIGHT CONTROL SYSTEM", .0024)
    q.selector(-.1100, .0720, .0110, 40, h=.017)
    for a, t_ in ((-75, "OFF"), (-35, "NO 1"), (5, "BOTH"), (45, "NO 2")):
        x, y = -.1100 + .0225 * math.sin(math.radians(a)), .0720 + .0225 * math.cos(math.radians(a))
        q.label(x, y, t_, .0021)
    for k, t_ in enumerate(("HDG\nSEL", "ALT\nHOLD", "RAD\nALT", "HVR\nHOLD")):
        q.button(-.0600 + (k % 2) * .0230, .0860 - (k // 2) * .0190, .0200, .0155, t_, size=.0021, c=G if k == 1 else I.INK)
    for k, (t_, p) in enumerate((("FWD CYC", 0), ("AFT CYC", 0), ("TRIM AUTO", 1))):
        q.toggle(-.1290 + k * .0300, .0270, p, size=.85).label(-.1290 + k * .0300, .0440, t_, .0019)
    q.label(-.0990, .0110, "CYCLIC TRIM   EXT / RET", .0020)
    q.toggle(-.0310, .0270, 1, size=.85).label(-.0310, .0440, "MODE", .0019).label(-.0310, .0110, "MAN", .0019)
    q.label(.0820, .1160, "CARGO HOOKS", .0024)
    q.selector(.0500, .0740, .0105, -40, h=.017)
    for a, t_ in ((-90, "FWD"), (-45, "MID"), (0, "AFT"), (45, "TAN"), (90, "ALL")):
        q.label(.0500 + .0225 * math.sin(math.radians(a)), .0740 + .0215 * math.cos(math.radians(a)), t_, .0021)
    q.guard(.1080, .0780, True).label(.1080, .1040, "MSTR ARM", .0020)
    q.guard(.1400, .0780).label(.1400, .1040, "EMER REL", .0020, A_)
    for k, t_ in enumerate(("FWD", "MID", "AFT")):
        q.lamp(.0300 + k * .0200, .0270, (GREEN, WHITE, GREEN)[k], .0036).label(.0300 + k * .0200, .0380, t_, .0020)
    q.label(.0500, .0130, "HOOK OPEN", .0021)
    q.hazard(.1240, .0400, .062, .0050, .004)
    q.toggle(.1080, .0230, -1, size=.85).label(.1080, .0085, "WINCH", .0019).guard(.1400, .0240).label(.1400, .0050, "CABLE CUT", .0018)
    return q


ECL_V, ECL_U = .4260, (-.0225, .0225)


def console_low():
    d = CB1 - CB0
    q = Board("ConsoleLower", CB0, (0, -1, 0), d, .330, d.length)
    L = d.length
    plate(q, 0, L / 2, .330, L)
    # engine condition levers between hazard stripes; slots are painted, levers stand on their own bones
    q.plate(0, ECL_V, .098, .118)
    q.label(0, .4785, "ENG COND", .0028, f="bold")
    q.hazard(0, .3735, .090, .0090, .005)
    for u in ECL_U:
        q.fill(u, ECL_V, .0072, .080, (3, 3, 3), .003)
        q.solid.strip([[(x, y, w) for x, y in I.rrect(a, b_, .003, 2, u, ECL_V)] for a, b_, w in ((.0150, .088, .002), (.0140, .087, .0045), (.0085, .0815, .0045), (.0080, .081, .0021))], DARK, q.M, cap=False)
    for v, t_ in ((.4600, "FLT"), (.4240, "GND"), (.3900, "STOP")):
        q.label(0, v, t_, .0024), q.line([(-.0145, v), (-.0090, v)], .0004), q.line([(.0090, v), (.0145, v)], .0004)
    q.plate(-.1070, ECL_V, .112, .118), q.plate(.1070, ECL_V, .112, .118)
    q.label(-.1070, .4785, "ENGINE START", .0024)
    q.toggle(-.1380, .4450, 0).label(-.1380, .4635, "ENG 1", .0021).label(-.1380, .4265, "MOTOR", .0020), q.toggle(-.1070, .4450, 0).label(-.1070, .4635, "ENG 2", .0021).label(-.1070, .4265, "MOTOR", .0020)
    q.guard(-.0750, .4430).label(-.0750, .4680, "EMER PWR", .0020)
    for k, t_ in enumerate(("FADEC 1", "FADEC 2", "OSPD", "LOAD SHR")):
        q.toggle(-.1420 + k * .0235, .3950, (1, 1, 0, 1)[k], size=.8).label(-.1420 + k * .0235, .4090, t_, .0018).label(-.1420 + k * .0235, .3790, ("REV", "REV", "TEST", "PTIT")[k], .0018)
    q.label(.1070, .4785, "APU  /  RAMP", .0024)
    q.toggle(.0750, .4450, 1).label(.0750, .4635, "APU RUN", .0021).label(.0750, .4265, "OFF", .0020), q.lamp(.1070, .4450, GREEN, .0042).label(.1070, .4635, "APU ON", .0021), q.guard(.1390, .4430).label(.1390, .4680, "APU EMER", .0020)
    q.toggle(.0750, .3950, 0).label(.0750, .4125, "RAMP DN", .0021).label(.0750, .3775, "UP", .0020), q.toggle(.1070, .3950, 1).label(.1070, .4125, "RAMP PWR", .0021).label(.1070, .3775, "OFF", .0020), q.knob(.1390, .3950, .0080, .013, a=30).label(.1390, .4125, "HEAT", .0021)
    # intercom heads, both sides
    for s, n in ((-1, "COPILOT ICS"), (1, "PILOT ICS")):
        q.ics(s * .0820, .3330, n, .160, .058)
    # radios and transponder
    q.radio(-.0820, .2680, "V/UHF 1", "243.000", .160, .064), q.radio(.0820, .2680, "FM 1", " 38.650", .160, .064)
    q.radio(-.0820, .2005, "HF", " 8.9640", .160, .064)
    q.plate(.0820, .2005, .160, .064).label(.0820, .2260, "TRANSPONDER", .0023)
    q.screen(.0600, .2100, .056, .0140, I.lcd(56, 14, ("1  4021  C",), A_, (14, 8, 0), 5.6), .9)
    for k, t_ in enumerate(("M1", "M2", "M3A", "MC", "M4", "S")):
        q.button(.0170 + k * .0170, .1840, .0140, .0095, t_, size=.0023)
    q.selector(.1330, .2060, .0085, 35).label(.1330, .1880, "MASTER", .0021)
    # steering knob and lights
    q.plate(-.0820, .1130, .160, .102).label(-.0820, .1555, "STEERING CONTROL", .0024)
    q.solid.turn([(.0370, .002), (.0370, .0045), (.0325, .0065), (.0300, .0075)], 32, SEAL, q.M, -.0820, .1010)
    q.solid.turn([(.0285, .007), (.0285, .030), (.0262, .033)], 40, SEAL, q.M, -.0820, .1010, knurl=.045, knurled=(0, 1, 2))
    q.marks.raised(I.rrect(.0020, .0200, 0, 0, -.0820, .1150), [(0, .0328), (0, .0334)], 0, q.M)
    q.label(-.1320, .1330, "LEFT", .0024).label(-.0320, .1330, "RIGHT", .0024).toggle(-.1450, .1010, -1).label(-.1450, .1170, "PWR", .0022).label(-.1450, .0830, "OFF", .0021).lamp(-.0180, .1010, YELLOW, .0040).label(-.0180, .1130, "SWVL", .0021)
    q.plate(.0820, .1130, .160, .102).label(.0820, .1555, "SURVIVABILITY  /  LIGHTS", .0024)
    q.screen(.0470, .1330, .062, .0190, I.lcd(62, 19, ("FLARE 60  CHAFF 30", "MWS OPER"), A_, (14, 8, 0), 3.5, "disp"), .9)
    q.guard(.1080, .1300).label(.1080, .1090, "JETTISON", .0020, A_), q.selector(.1400, .1300, .0080, -45).label(.1400, .1110, "MODE", .0021)
    for k, t_ in enumerate(("FORM", "POSN", "A/COLL", "LDG", "CABIN")):
        q.toggle(.0200 + k * .0300, .0860, (0, 1, 1, -1, 1)[k], size=.9).label(.0200 + k * .0300, .1010, t_, .0021).label(.0200 + k * .0300, .0695, "OFF", .0019)
    # aft end: stowage lid with two finger latches
    q.plate(0, .0290, .324, .050).label(0, .0290, "CHECKLISTS  -  DO NOT STAND ON CONSOLE", .0036, (214, 176, 50), f="bold")
    for s in (1, -1):
        q.solid.raised(I.rrect(.020, .012, .003, 1, s * .125, .0290), [(0, .002), (0, .005), (.001, .006)], BARE, q.M)
    return q


def console_aft():
    h = CB0.z - AZ - .016
    j = Board("ConsoleAft", (STEP_X + .0045, 0, AZ + .010), (0, -1, 0), (0, 0, 1), .330, h)
    plate(j, 0, h / 2, .330, h)
    j.plate(0, h - .034, .300, .050)
    for i, t_ in enumerate(("CREW CHIEF", "TROOP CMDR", "SPARE", "HEADSET")):
        u = -.105 + i * .070
        j.solid.turn([(.0092, .002), (.0092, .005), (.0066, .0056), (.0050, .0056), (.0046, .0022)], 14, BARE, j.M, u, h - .036)
        j.label(u, h - .018, t_, .0025), j.label(u, h - .051, "ICS", .0021)
    j.fill(0, h - .150, .250, .110, (180, 146, 36), .002)
    for k, (t_, s_) in enumerate((("OPERATING LIMITS", .0050), ("MAX GROSS WEIGHT  50000 LB", .0036), ("MAX AIRSPEED  170 KIAS", .0036), ("TANDEM HOOK LOAD  25000 LB", .0036), ("CENTER HOOK LOAD  26000 LB", .0036), ("THIS AIRCRAFT MUST BE OPERATED IN", .0027), ("COMPLIANCE WITH THE OPERATOR'S MANUAL", .0027))):
        j.label(0, h - .110 - k * .0140, t_, s_, (18, 18, 16), f="bold")
    j.solid.raised(I.rrect(.270, .230, .006, 2, 0, .205), [(0, 0), (0, .003), (.0012, .0045)], 0, j.M)       # hinged stowage door
    for u in (-.09, .09):
        j.solid.turn([(.0110, .004), (.0110, .007), (.0090, .008)], 14, BARE, j.M, u, .305)
        j.solid.raised(I.rrect(.0170, .0040, .001, 1, u, .305), [(0, .007), (0, .0105)], BARE, j.M)
    j.label(0, .270, "FLIGHT MANUALS", .0060, (205, 203, 192), f="bold").label(0, .255, "MAX 10 LB", .0036, (205, 203, 192))
    for u in (-.150, .150):
        for v in (.015, .10, .33, h - .080, h - .2):
            j.screw(u, v, 0, .0040)
    j.hazard(0, .0220, .320, .018, .012)
    return j


O_ORG, O_END = V((6.800, 0, 2.866)), V((6.200, 0, 2.962))


def overhead_board():
    d = O_END - O_ORG
    o = Board("Overhead", O_ORG, (0, -1, 0), d, .500, d.length)
    L = d.length
    plate(o, 0, L / 2, .500, L)

    def bank(u, v, w, h, title, items, cols=None, lamps=()):
        """A framed group of switches: (legend, lower legend, position or 'g' guarded, 'k' knob, 's' selector)."""
        o.plate(u, v, w, h)
        o.label(u, v + h / 2 - .0048, title, .0026, f="bold")
        cols = cols or len(items)
        rows = math.ceil(len(items) / cols)
        for i, (a, b, p) in enumerate(items):
            x = u + w * ((i % cols + .5) / cols - .5) * .92
            y = v + (h - .010) * (.5 - (i // cols + .5) / rows) - .0058
            if p == "k":
                o.knob(x, y, .0072, .012, a=(i * 77 + u * 900) % 280 - 140)
            elif p == "s":
                o.selector(x, y, .0085, (i * 60) % 120 - 60)
            elif p == "g":
                o.guard(x, y)
            elif p == "l":
                o.lamp(x, y, GREEN, .0040)
            else:
                o.toggle(x, y, p)
            o.label(x, y + (.0175 if p not in ("g",) else .0225), a, .0021)
            if b:
                o.label(x, y - (.0170 if p != "g" else .0215), b, .0020)
    # from the windscreen aft
    bank(-.166, .0520, .156, .092, "LEFT WIPER / LIGHTS", (("WIPER", "PARK", "s"), ("PNL", "", "k"), ("FLOOD", "", "k"), ("NVG", "OFF", -1), ("DOME", "RED", 1), ("SPOT", "OFF", -1)), 3)
    bank(0, .0520, .164, .092, "ANTI-ICE / DEICE", (("PITOT", "OFF", 1), ("ENG 1", "OFF", -1), ("ENG 2", "OFF", -1), ("W/S LEFT", "OFF", -1), ("W/S CTR", "OFF", -1), ("W/S RIGHT", "OFF", -1)), 3)
    bank(.166, .0520, .156, .092, "RIGHT WIPER / LIGHTS", (("WIPER", "PARK", "s"), ("PNL", "", "k"), ("FLOOD", "", "k"), ("SRCH LT", "STOW", -1), ("LDG LT", "OFF", 1), ("OVHD", "", "k")), 3)
    # hydraulics and electrics
    bank(-.125, .1600, .238, .112, "HYDRAULICS", (("FLT CONTR", "NO 1 / NO 2", 0), ("PTU 1", "OFF", -1), ("PTU 2", "OFF", -1), ("UTIL RSVR", "OPEN", "g"), ("STEER", "OFF", 1), ("RAMP ISO", "OFF", 1), ("BRAKE", "OFF", 1), ("PWR XFER", "OFF", -1)), 4)
    bank(.125, .1600, .238, .112, "ELECTRICAL", (("GEN 1", "OFF", 1), ("GEN 2", "OFF", 1), ("APU GEN", "OFF", 0), ("BATT", "OFF", 1), ("EXT PWR", "RESET", -1), ("BUS TIE", "RESET", "g"), ("GEN 1 ON", "", "l"), ("GEN 2 ON", "", "l")), 4)
    # fuel: a flow diagram joins the switches
    o.plate(0, .3010, .488, .160).label(0, .3750, "FUEL CONTROL", .0032, f="bold")
    for s in (1, -1):
        n = "R" if s > 0 else "L"
        o.line([(s * .058, .3080), (s * .210, .3080)], .0016, (190, 190, 180)), o.line([(s * .058, .3080), (s * .058, .2380)], .0016, (190, 190, 180))
        for k, t_ in enumerate(("FWD AUX", "MAIN FWD", "MAIN AFT", "AFT AUX")):
            x = s * (.210 - k * .042)
            o.line([(x, .3080), (x, .3400)], .0016, (190, 190, 180))
            o.toggle(x, .3400, 1).label(x, .3580, t_, .0021).label(x + .0085, .3240, "OFF", .0020)
        o.fill(s * .165, .2620, .064, .0170, (24, 26, 26), .002, (200, 200, 190)), o.label(s * .165, .2620, ("NO 2" if s > 0 else "NO 1") + " ENGINE", .0028)
        o.line([(s * .058, .2620), (s * .133, .2620)], .0016, (190, 190, 180))
        o.guard(s * .095, .2820 - .020).label(s * .095, .2400, "VALVE", .0021)
    o.selector(0, .3000, .0120, 90, h=.018).label(0, .3240, "XFEED OPEN", .0023).label(0, .2790, "SHUT", .0022), o.line([(-.058, .3000), (-.018, .3000)], .0016, (190, 190, 180)), o.line([(.018, .3000), (.058, .3000)], .0016, (190, 190, 180))
    o.toggle(-.022, .2450, -1).label(-.022, .2620, "REFUEL", .0021), o.lamp(.022, .2450, WHITE, .0040).label(.022, .2620, "VALVE", .0021)
    # heating, emergency, troop warning
    bank(-.166, .4560, .156, .130, "COMPARTMENT HEAT", (("HEATER", "OFF", -1), ("VENT BLWR", "OFF", -1), ("TEMP", "", "k"), ("EMER EXIT", "OFF", 0), ("ECS", "OFF", 1), ("AIR", "", "s")), 3)
    bank(0, .4560, .164, .130, "TROOP WARNING", (("ALARM", "OFF", "g"), ("JUMP LT", "RED", 0), ("SMOKING", "OFF", -1), ("CARGO LT", "", "k"), ("RAMP LT", "OFF", 1), ("BAY LT", "OFF", -1)), 3)
    bank(.166, .4560, .156, .130, "NAV / FORMATION", (("POSN", "DIM", 1), ("A/C TOP", "OFF", 1), ("A/C BOT", "OFF", 1), ("FORM", "", "k"), ("IR MODE", "OFF", -1), ("TIP LT", "", "k")), 3)
    o.fill(0, .5680, .480, .060, (24, 25, 26), .002)
    for k in range(6):
        o.breaker(-.205 + k * .0300, .5720, ("BATT", "GEN 1", "GEN 2", "APU", "UTIL", "HTR")[k], ("50", "35", "35", "20", "10", "15")[k], w=0)
    o.label(.110, .5780, "EMERGENCY LIGHTS ARM BEFORE FLIGHT", .0032).label(.110, .5620, "CB PANELS NO 1 AND NO 2 BEHIND SEATS", .0032)
    for u in (-.243, .243):
        for v in (.106, .218, .386, .528, .600):
            o.screw(u, v, 0, .0034)
    return o


CB_NAMES = "ENG 1 START,ENG 2 START,FADEC 1 PRI,FADEC 2 PRI,FADEC 1 REV,FADEC 2 REV,FUEL QTY L,FUEL QTY R,PUMP L FWD,PUMP L AFT,PUMP R FWD,PUMP R AFT,XFEED,HYD 1,HYD 2,UTIL HYD,PTU 1,PTU 2,AFCS 1,AFCS 2,CYC TRIM FWD,CYC TRIM AFT,DCP 1,DCP 2,GEN 1 CONT,GEN 2 CONT,APU CONT,BATT CHG,DC XTIE,XFMR 1,XFMR 2,INV,MFD 1,MFD 2,MFD 3,MFD 4,MFD 5,CDU 1,CDU 2,EGI 1,EGI 2,RAD ALT,V/UHF 1,FM 1,HF,IFF,ICS,SATCOM,HOOK FWD,HOOK MID,HOOK AFT,WINCH,CABLE CUT,RAMP,CMWS,DISP,PITOT L,PITOT R,W/S HTR,WIPER,LDG LT L,LDG LT R,FORM LT,DOME LT".split(",")


def breakers(s):
    """Power distribution panels on the bulkhead behind the seats, facing forward."""
    b = Board("BreakersLeft" if s > 0 else "BreakersRight", (5.7205, s * .755, 1.960), (0, 1, 0), (0, 0, 1), .560, .640)
    plate(b, 0, .320, .560, .640)
    b.label(0, .622, f"NO {1 if s > 0 else 2} POWER DISTRIBUTION PANEL", .0062, f="bold")
    rnd = np.random.default_rng(11 + s)
    k = 0
    for g, (rows, title) in enumerate(((3, "ENGINE - FUEL - HYDRAULIC"), (3, "ELECTRICAL - AVIONICS"), (2, "CARGO - LIGHTING"))):
        top = .596 - (0, .215, .430)[g]
        b.line([(-.262, top), (.262, top)], .0008).label(-.262, top - .0065, title, .0034, anchor="lm")
        for j in range(rows):
            for i in range(8):
                if g == 2 and j == 1 and i > 5:
                    continue
                n = CB_NAMES[(k if s > 0 else 63 - k) % 64]
                k += 1
                b.breaker(-.2310 + i * .0660, top - .032 - j * .0580, n, ("2", "3", "5", "5", "7½", "10", "15", "20")[rnd.integers(8)], popped=(s, k) in ((1, 13), (-1, 38)), w=0, size=.0029, lite=True)
    for u in (-.270, .270):
        for v in (.010, .215, .425, .630):
            b.screw(u, v, 0, .0042)
    b.label(.190, .0180, "DANGER 115/200 V AC", .0040, (228, 90, 60), f="bold")
    return b


def side_panel(s):
    """Small ledge panel outboard of each seat: oxygen-mask cord jack, spotlight dimmer, map pocket label."""
    o = V((5.905, s * .985, PZ + .3745))
    b = Board("SideLeft" if s > 0 else "SideRight", o, (0, -1, 0), (1, 0, 0), .150, .230)
    plate(b, 0, .115, .150, .230)
    b.ics(0, .190, "AUX ICS", .144, .062, slim=True)
    b.plate(0, .120, .144, .066).label(0, .1450, "UTILITY LIGHT", .0024)
    b.knob(-.040, .1180, .0085, .014, a=20).label(-.040, .1000, "DIM", .0022).toggle(.0, .1180, 1).label(0, .1000, "WHITE", .0021).toggle(.040, .1180, -1).label(.040, .1000, "HTR", .0021)
    b.label(0, .0620, "DATA LOADER", .0026).screen(0, .0400, .080, .0160, I.lcd(80, 16, ("CARD 1 LOADED",), G, (4, 12, 6), 5.2), .7)
    return b


def stby_page():
    p = I.Pic(78, 78, 5)
    I._horizon(p, 0, 0, 78, 78, 1.5, 2, 1.25)
    p.rect(0, 0, 15, 78, (10, 12, 14)), p.rect(61, 0, 78, 78, (10, 12, 14))
    I._tape(p, 1, 6, 13, 66, 118, 10, .9, "l", W_), I._tape(p, 62, 6, 15, 66, 2360, 50, 5, "r", W_)
    for a in (-60, -30, -20, -10, 0, 10, 20, 30, 60):
        p.line([I.pol(38, 39, 26, a), I.pol(38, 39, 28.5 if a % 30 == 0 else 27.5, a)], W_, .4)
    for e in (-1, 1):
        p.line([(38 + e * 14, 39), (38 + e * 6, 39), (38 + e * 6, 41.5)], I.YEL, 1.2)
    p.circ(38, 39, .8, I.YEL)
    p.rect(26, 71, 50, 78, (0, 0, 0)), p.text(38, 74.6, "084°", 3.4, G, f="disp"), p.text(38, 4, "29.92", 2.8, C_, f="disp")
    return p.done()


# ================================================================ description
def spec(m):
    m.texset("panel", 4096, "Instrument panel, centre console, overhead panel, breaker panels: displays, legends", ao_dist=.4)
    m.texset("cockpit", 4096, "Cockpit seats, controls, floor, trim, jump seat", ao_dist=.6)
    m.dim("Pilot eye point above the cabin floor", D.EYE_PILOT[2] - AZ, "set for a view over the nose; heel platforms 0.30 m above the aisle", "estimate")
    for sfx, s in SIDES.items():
        n = "Pilot" if s < 0 else "Copilot"
        m.bone("Control_Cyclic" + sfx, "Fuselage", (CYC[0], s * SY, CYC[1]), (0, 1, 0), .2)
        m.bone("Control_Collective" + sfx, "Fuselage", COL[s], (0, -1, 0), .2)
        for side, e in (("Left", 1), ("Right", -1)):
            m.bone(f"Pedal_{side}{sfx}", "Fuselage", (PED[0], s * SY + e * PED[1], PED[2]), (0, 1, 0), .08)
        sit = V((.372, s * SY, 1.165)) + SO
        m.socket(n, sit, (0, 0, 0), "Fuselage", f"{n} hip point, facing forward")
        m.socket(n + "Camera", D.EYE_PILOT if s < 0 else D.EYE_COPILOT, (0, 0, 0), "Fuselage", f"{n} first-person eye point")
        m.socket(n + "_Entry", (5.86, s * .13, AZ), (0, 0, 0), "Fuselage", f"Standing point in the aisle before climbing into the {n.lower()} seat")
        m.socket(n + "_Exit", (5.45, s * .13, AZ), (0, 0, 180), "Fuselage", f"Where the {n.lower()} stands after leaving, facing aft")
        m.socket(n + "Hand_Cyclic", (CYC[0] - .012, s * SY, 2.020), (0, 0, 0), "Control_Cyclic" + sfx, f"{n} right hand on the stick grip")
        x, y, z = COL[s]
        m.socket(n + "Hand_Collective", (x + .245, y, z + .385), (0, 0, 0), "Control_Collective" + sfx, f"{n} left hand on the thrust lever grip")
        for side, e, t in (("Left", 1, "L"), ("Right", -1, "R")):
            m.socket(f"{n}Foot_{t}", (PED[0] - .035, s * SY + e * PED[1], PED[2] + .120), (0, -34, 0), f"Pedal_{side}{sfx}", f"{n} {side.lower()} foot on the pedal")
    for k, u in enumerate(ECL_U):
        m.bone(f"Lever_EngineCondition_{k + 1}", "Fuselage", ecl_pivot(u), (0, 1, 0), .05)
    m.bone("Seat_Jump", "Fuselage", (JS[0], JS[1], JS[2]), (1, 0, 0), .2)
    m.bone("Seat_Jump_Back", "Seat_Jump", (JS[0] - JSX / 2 + .004, JS[1] + .062, JS[2] + .02), (0, 0, 1), .2)
    rot = lambda b, ax, g=1: (b, "rot", ax, g)
    m.channel("cyclic_pitch", *[rot("Control_Cyclic" + s, (0, 1, 0)) for s in SIDES], lo=-9, hi=9)              # + = stick forward
    m.channel("cyclic_roll", *[rot("Control_Cyclic" + s, (1, 0, 0)) for s in SIDES], lo=-8, hi=8)               # + = stick right
    m.channel("collective", *[rot("Control_Collective" + s, None, .20) for s in SIDES], lo=0, hi=100, unit="percent")
    m.channel("pedals", *[rot(f"Pedal_{e}{s}", None, g) for s in SIDES for e, g in (("Left", -13), ("Right", 13))], lo=-1, hi=1, unit="ratio")     # + = right pedal forward
    m.channel("engine_condition_1", rot("Lever_EngineCondition_1", None, .60), lo=0, hi=100, unit="percent")    # 0 stop, 50 ground, 100 flight
    m.channel("engine_condition_2", rot("Lever_EngineCondition_2", None, .60), lo=0, hi=100, unit="percent")
    m.channel("jump_seat", rot("Seat_Jump", None, 1), lo=0, hi=90)              # 0 = pan stowed upright beside the aisle, 90 = level
    m.channel("jump_seat_back", rot("Seat_Jump_Back", None, 1), lo=0, hi=90)    # raise the back only once the pan is down
    m.socket("PanelLight", (6.93, 0, 2.385), (0, 60, 0), "Fuselage", "Soft light under the glare shield, shining down the instrument panel")
    m.socket("CockpitDomeLight", (6.02, 0, 3.02), (0, 90, 0), "Fuselage", "Cockpit dome light, shining down")
    m.socket("JumpSeat_Mount", JS, (0, 0, 0), "Fuselage", "pivot of the jump seat module")
    m.module("Jump_Seat", "JumpSeat_Mount", "folding troop commander's seat in the walk-through. In no standard configuration: even folded it leaves too little room for a player to walk into the cockpit")
    m.socket("JumpSeat", (5.90, .10, 1.62), (0, 0, 0), "Fuselage", "Hip point on the unfolded jump seat, facing forward")
    m.socket("Cockpit_Interact_Console", (6.20, 0, 1.90), (0, 0, 0), "Fuselage", "Centre console and radios")
    m.socket("Cockpit_Interact_Overhead", (6.45, 0, 2.86), (0, 0, 0), "Fuselage", "Overhead panel: start, fuel, electrics")
    m.socket("Cockpit_Interact_Breakers_L", (5.80, .75, 2.30), (0, 0, 180), "Fuselage", "Circuit breakers, left"), m.socket("Cockpit_Interact_Breakers_R", (5.80, -.75, 2.30), (0, 0, 180), "Fuselage", "Circuit breakers, right")
    m.module("Seat_Pilot", "Seat_Pilot_Mount", "Removable pilot seat"), m.module("Seat_Copilot", "Seat_Copilot_Mount", "Removable copilot seat")
    for c in m.configs.values():                                 # the crew seats belong to every configuration of the hold
        c["modules"] += [n for n in ("Seat_Pilot", "Seat_Copilot") if n not in c["modules"]]
    for n, s in (("Pilot", -1), ("Copilot", 1)):
        m.socket(f"Seat_{n}_Mount", (SX - .05, s * SY, PZ), (0, 0, 0), "Fuselage", f"{n} seat rails on the heel platform")

    def check(t):
        q = min(max((t - .1) / 1.5, 0), 1)
        k = math.sin(math.pi * q) ** .5 if 0 < q < 1 else 0
        c = math.sin(math.pi * min(max((t - 1.7) / 1.1, 0), 1)) ** 2
        p = math.sin(math.tau * min(max((t - 2.9) / 1.0, 0), 1))
        return {"cyclic_pitch": 8 * k * math.cos(math.tau * q), "cyclic_roll": 7 * k * math.sin(math.tau * q), "collective": 100 * c, "pedals": p}
    m.clip("Controls_Check", 4, check, use="Cyclic circle, thrust lever up and down, pedals left and right")
    e = lambda x: min(1, max(0, x)) ** 2 * (3 - 2 * min(1, max(0, x)))
    m.clip("JumpSeat_Unfold", 1.2, lambda t: {"jump_seat": 90 * e(t / .65), "jump_seat_back": 90 * e((t - .60) / .6)}, use="Jump seat swings into the walk-through")


JS, JSX = (5.935, .205, 1.475), .360                 # jump seat hinge line (middle), length along x


def ecl_pivot(u):
    """Lever pivot under the slot, in the level frame."""
    b = I.frame(CB0, (0, -1, 0), CB1 - CB0)
    p = b @ np.array([u, ECL_V, -.030, 1])
    return tuple(p[:3])


# ================================================================ geometry
def build(m):
    B = boards()
    floor(m), nose_bay(m), console(m, B), panel(m, B), overhead(m, B), rear(m, B), sides(m, B), fittings(m), jump_seat(m)
    for sfx, s in SIDES.items():
        crew_seat(m, s), cyclic(m, s, sfx), thrust(m, s, sfx), pedals(m, s, sfx)


def floor(m):
    o = [K.plate([(5.7105, -AISLE_Y), (STEP_X, -AISLE_Y), (STEP_X, AISLE_Y), (5.7105, AISLE_Y)], "xy", AZ - .008, .018, .002, 0)]
    xs = np.linspace(5.712, 7.050, 26)
    tr = []
    for s in (1, -1):
        out = [(x, min(1.17, hw(x, PZ - .02) - .026)) for x in xs]
        inn = [(7.050, CON_Y + .004), (STEP_X, CON_Y + .004), (STEP_X, AISLE_Y), (5.712, AISLE_Y)]
        o.append(K.plate([(x, s * y) for x, y in out + inn][::s], "xy", PZ - .012, .024, .002, 0))
        # risers beside the aisle, with a worn metal nosing and kick strips
        tr.append(I.box(((5.712 + STEP_X) / 2, s * (AISLE_Y + .004), (AZ + PZ) / 2 - .012), (STEP_X - 5.712, .006, PZ - AZ - .024), 0, 0))
        tr.append(I.box((STEP_X + .004, s * (AISLE_Y + CON_Y) / 2, (AZ + PZ) / 2 - .012), (.006, AISLE_Y - CON_Y, PZ - AZ - .024), 0, 0))
        tr.append(K.sweep([(-.012, -.003), (.016, -.003), (.016, .0025), (-.012, .0025)], [(5.712, s * (AISLE_Y + .004), PZ + .0005), (STEP_X + .004, s * (AISLE_Y + .004), PZ + .0005), (STEP_X + .004, s * (CON_Y + .004), PZ + .0005)], BARE))
        for x in (5.80, 6.02):                                   # access doors for the control runs under the platform
            tr.append(I.box((x + .02, s * (AISLE_Y - .0005), AZ + .15), (.17, .006, .17), .002, 0))
            tr += I.bolts([(x + .02 + a * .070, s * (AISLE_Y - .003), AZ + .15 + b * .070) for a in (1, -1) for b in (1, -1)], (0, -s, 0), .0045, .003)
        # seat rails
        for e in (1, -1):
            y = s * SY + e * .165
            tr += [I.box((6.29, y, PZ + .006), (.62, .046, .012), .002, BARE), I.box((6.29, y, PZ + .017), (.62, .022, .014), .003, BARE)]
            tr += I.bolts([(x, y + k * .017, PZ + .012) for x in (6.02, 6.20, 6.38, 6.56) for k in (1, -1)], (0, 0, 1), .0042, .003, DARK)
        tr.append(I.box((6.93, s * SY, PZ - .034), (.15, .46, .026), .003, 0))
    m.part("Ck_Floor", o, "Fuselage", "floor", "cockpit"), m.part("Ck_FloorTrim", tr, "Fuselage", "metal_dark", "cockpit")
    # sill trim: a rounded tray where the platform meets the hull, with the cables in it
    t, w = [], []
    for s in (1, -1):
        L = []
        for x in np.linspace(7.02, 5.72, 24):
            y0, y1 = min(1.15, hw(x, PZ) - .020), hw(x, PZ + .10) - .008
            sec = [(y0 - .075, PZ + .001), (y0 - .070, PZ + .020), (y1 - .048, PZ + .085), (y1 - .030, PZ + .100), (y1, PZ + .100), (y0, PZ + .001)]
            L.append([(x, s * y, z) for y, z in sec])
        t.append(K.loft(L, 0))
        for x in (6.86, 6.52, 6.18, 5.88):
            y1 = hw(x, PZ + .10) - .008
            t.append(I.box((x, s * (y1 - .058), PZ + .092), (.05, .030, .016), .003, DARK, Matrix.Rotation(-s * .85, 3, "X")))
        for r, dd in ((.0070, 0), (.0050, .013)):
            w.append(I.cable([(x, s * (hw(x, PZ + .10) - .068 - dd), PZ + .082 - dd * .8) for x in np.linspace(7.00, 5.74, 8)], r, 5, SEAL, 13))
    m.part("Ck_SillTrim", t, "Fuselage", "interior", "cockpit"), m.part("Ck_SillWiring", w, "Fuselage", "rubber", "cockpit", lod=1)


def belly(x, y):
    """Inside of the bottom skin ahead of the platforms, measured on the finished shell."""
    ys = [0, .3, .5, .7, .9]
    r = [np.interp(abs(y), ys, z) for z in ([1.093, 1.097, 1.116, 1.168, 1.289], [1.138, 1.144, 1.169, 1.232, 1.382], [1.207, 1.212, 1.232, 1.301, 1.469])]
    return float(np.interp(x, [7.05, 7.20, 7.40], r))


def nose_bay(m):
    """What shows through the chin windows from outside: the closed front of the platforms, its stiffeners, pipes and the avionics on the centreline."""
    x0, zt = 7.050, PZ - .012
    ys = np.linspace(-.900, .900, 25)
    o = [K.prism([(-.905, zt), *[(y, belly(x0, y) + .002) for y in ys], (.905, zt)], "yz", x0 - .006, x0, 0)]
    # angle along the platform's front edge, lower flange on the skin, vertical stiffeners
    o += [I.box((x0 + .0015, 0, zt - .010), (.004, 1.810, .046), .001, BARE), I.box((x0 - .010, 0, zt + .0145), (.027, 1.810, .0035), .001, BARE)]
    o.append(K.pipe([(x0 + .008, y, belly(x0, y) + .012) for y in ys], .0080, 6, 0))
    rib = [y * s for y in (.115, .325, .515, .680, .800) for s in (1, -1)]
    for y in rib:
        z0 = belly(x0, y) + .012
        o.append(I.box((x0 + .009, y, (zt + z0) / 2 - .014), (.020, .004, zt - z0 - .030), .001, 0)), o.append(I.box((x0 + .019, y + .008, (zt + z0) / 2 - .014), (.003, .018, zt - z0 - .030), .001, 0))
    o += I.bolts([(x0 + .0032, y, zt - .022) for y in np.arange(-.86, .87, .0860)], (1, 0, 0), .0042, .003)
    for y, r in ((.220, .052), (.420, .050), (.598, .040), (.740, .026)):          # flanged lightening holes
        for s in (1, -1):
            zc = (zt - .034 + belly(x0, y)) / 2 + .006
            o += [K.lathe([(r + .010, -.001), (r + .006, .003), (r, .0035), (r - .006, .0004)], (x0, s * y, zc), (1, 0, 0), 24, 0), K.cyl((x0 - .001, s * y, zc), (x0 + .0006, s * y, zc), r - .004, seg=24, mat=SEAL)]
    m.part("Ck_NoseFrame", o, "Fuselage", "metal_dark", "cockpit")
    # avionics rack between the windows: tray, two boxes with handles and connectors, looms
    b, w = [], []
    zb = 1.262
    b += [I.box((7.205, 0, zb - .006), (.290, .400, .010), .002, 0), *[I.box((x, y, (belly(x, y) + zb - .010) / 2), (.022, .012, zb - .008 - belly(x, y)), .002, 0) for x in (7.085, 7.325) for y in (.180, -.180)]]
    for y, h, wd in ((.098, .165, .170), (-.098, .130, .180)):
        b.append(I.box((7.200, y, zb + h / 2), (.240, wd, h), .005, DARK, None, 2))
        b += [I.box((7.200, y, zb + h * q), (.243, wd + .003, .003), .0005, DARK) for q in (.30, .72)]
        b.append(K.pipe([(7.318, y - .045, zb + h * .55), (7.342, y - .045, zb + h * .55), (7.342, y + .045, zb + h * .55), (7.318, y + .045, zb + h * .55)], .0045, 8, BARE))
        for k in (-1, 0, 1):
            q = V((7.318, y + k * .048, zb + .030))
            b.append(K.cyl(q, q + V((.022, 0, 0)), .0115, seg=12, mat=BARE, bev=.002))
            w.append(I.cable([q + V((.020, 0, 0)), q + V((.046, 0, -.006)), (7.366, y * .6 + k * .02, zb - .010), (7.300, k * .030 + y * .3, zb - .030), (7.120, k * .030 + y * .3, zb - .034), (x0, k * .030 + y * .3, zb - .030)], (.0055, .0042, .0062)[k + 1], 5, SEAL, 9))
    m.part("Ck_NoseAvionics", b, "Fuselage", "metal_dark", "cockpit", lod=2)
    # brake and heater lines crossing the web in clamps
    for k, (r, z) in enumerate(((.0050, zt - .052), (.0050, zt - .068), (.0085, zt - .088))):
        for s in (1, -1):
            e = (.86, .82, .70)[k]
            w.append(I.cable([(x0 + .030, s * .205, z), (x0 + .030, s * .40, z), (x0 + .030, s * (e - .06), z), (x0 + .024, s * e, z + .020), (x0 + .004, s * (e + .018), z + .030)], r, 7, (BARE, BARE, SEAL)[k], 9))
    c = [I.box((x0 + .029, s * y, zt - .070), (.012, .012, .056), .003, DARK) for y in (.327, .517, .682) for s in (1, -1)]
    m.part("Ck_NoseLines", [*w, *c], "Fuselage", "rubber", "cockpit", lod=1)


def console(m, B):
    up, lo = B["ConsoleUpper"], B["ConsoleLower"]
    a, b, c, d = (V(q) for q in (lo.at(0, 0, -.0035), lo.at(0, lo.h, -.0035), up.at(0, 0, -.0035), up.at(0, up.h, -.0035)))
    poly = [(STEP_X + .008, AZ + .001), (STEP_X + .008, a.z), (b.x, b.z), (c.x, c.z), (d.x, d.z), (7.075, d.z + .004), (7.075, PZ - .022), (6.90, AZ + .10), (6.70, AZ + .001)]
    body = K.bevel(K.prism(poly, "xz", -CON_Y + .001, CON_Y - .001, 0), .004, 2, 25)
    o = [body]
    for s in (1, -1):
        y = s * CON_Y
        o.append(I.box((6.47, y, CB0.z + .012), (.44, .006, .030), .002, BARE, I._rot_y(-13.6)))                    # rail along the top edge
        o += I.bolts([(6.28 + k * .085, y + s * .002, CB0.z + .012 - .002 + (k * .085 - .19) * .242) for k in range(6)], (0, s, 0), .0040, .003, DARK)
        for x, z, w, h in ((6.42, 1.545, .26, .16), (6.86, 1.62, .20, .24)):
            o.append(I.box((x, y, z), (w, .006, h), .002, 0)), o.extend(I.bolts([(x + i * (w / 2 - .014), y + s * .003, z + j * (h / 2 - .014)) for i in (1, 0, -1) for j in (1, -1)], (0, s, 0), .0042, .003, DARK))
        for k in range(6):                                       # cooling louvres
            o.append(I.box((6.80 + k * .024, y + s * .001, 1.86), (.010, .005, .085), .001, SEAL))
        o.append(I.box((6.62, y + s * .002, PZ + .018), (.86, .006, .034), .001, BARE))
    o.append(I.box((STEP_X + .001, 0, CB0.z - .0015), (.020, .330, .014), .004, BARE))
    m.part("Ck_Console", o, "Fuselage", "metal_dark", "panel")["uv_scale"] = .34
    for n in ("ConsoleUpper", "ConsoleLower", "ConsoleAft"):
        B[n].build(m, prefix="Ck_", scale=1.3 if n == "ConsoleAft" else 2.6, solid_scale=.8)
    # map pocket on the copilot's side of the console, book in it
    q = [I.box((6.46, .188, 1.440), (.250, .004, .150), .002, 0), I.box((6.336, .178, 1.440), (.004, .022, .150), .001, 0), I.box((6.584, .178, 1.440), (.004, .022, .150), .001, 0), I.box((6.46, .178, 1.367), (.250, .022, .004), .001, 0)]
    m.part("Ck_MapPocket", q, "Fuselage", "metal_dark", "cockpit", lod=2)
    m.part("Ck_Books", [I.box((6.44, .1770, 1.485), (.180, .010, .190), .002, 0), I.box((6.50, .1845 - .0025, 1.470), (.100, .0035, .200), .001, YELLOW, I._rot_y(4))], "Fuselage", "white", "cockpit", lod=1)
    for k, u in enumerate(ECL_U):                               # engine condition levers, in the STOP position at rest
        p = V(ecl_pivot(u))
        dv = (V((CB1 - CB0)).normalized() * -.036 + V(lo.M[:3, 2]) * .062)
        g = I.Mesh()
        M = I.basis_at(p + dv, dv, (1, 0, .2))
        g.raised(I.rrect(.0240, .0150, .004, 2), [(.004, -.004), (0, 0), (0, .028), (.003, .032)], 0, M)
        for j in range(4):
            g.raised(I.rrect(.0244, .0016, 0, 0, 0, -.0054 + j * .0036), [(0, .024), (0, .0332)], SEAL, M)
        m.part(f"Ck_EngineCondition_{k + 1}", [g.obj(), K.cyl(p + dv * .2, p + dv * 1.02, .0040, seg=10, mat=BARE, bev=.001)], f"Lever_EngineCondition_{k + 1}", "white", "cockpit")


def panel(m, B):
    P = B["Panel"]
    up, out = V(P.M[:3, 1]), V(P.M[:3, 2])
    o = []
    # structure behind the face, side closures and lower edge roll
    f = lambda v, d: (V(P.M[:3, 3]) + up * v - out * d)
    L = []
    for y in (-.899, -.80, -.70, -.62, -.55, 0, .55, .62, .70, .80, .899):
        t = shoulder(y) - .002
        L.append([(p.x, y, p.z) for p in (f(0, .0045), f(t, .0045), f(t, .009), f(t - .09, .045), f(0, .055))])
    o.append(K.loft(L, 0))
    e = f(0, .006)
    o.append(K.cyl((e.x + .010, -M_W / 2, e.z - .004), (e.x + .010, M_W / 2, e.z - .004), .010, seg=12, mat=0, bev=.003))
    for s in (1, -1):
        L = []
        for k in np.linspace(0, 1, 9):                            # fillets from the panel's ends onto the slanted window post
            p, z = f(k * .226, .003), 2.020 + k * .258
            xp, y1 = 6.878 - .45 * (z - 2.24) - .016, float(np.interp(z, [2.02, 2.10, 2.20, 2.28], [1.140, 1.140, 1.125, 1.060]))
            L.append([(p.x, s * .898, p.z), (xp, s * y1, z), (xp + .012, s * y1, z), (p.x + .012, s * .898, p.z)])
        o.append(K.loft(L, 0))
        # brackets down to the console and the heel platform
        for y in (.200, .880):
            a = f(.004, .030)
            o.append(K.pipe([(a.x, s * y, a.z), (a.x + .012, s * y, a.z - .12), (a.x + .070, s * (y - .02 if y > .5 else y), PZ + .02 if y < .5 else 1.70)] if y < .5 else [(a.x, s * y, a.z), (a.x + .05, s * (y + .02), 1.88), (a.x + .06, s * (hw(a.x + .06, 1.74) - .012), 1.74)], .011, 10, 0))
    # equipment boxes on the forward side, seen from the chin windows
    rnd = np.random.default_rng(8)
    w, bx = [], []
    for y in (-.6080, -.4265, 0, .4265, .6080):
        c = f(.170 if y else .225, .085)
        bx.append(I.box((c.x, -y, c.z), (.075, .160, .145 if y else .200), .005, DARK, I._rot_y(M_TILT)))
        for k in range(3):
            q = V((c.x + .040, -y - .05 + k * .05, c.z - .045))
            bx.append(K.cyl(q, q + V((.018, 0, -.004)), .011, seg=10, mat=BARE, bev=.002))
            j = rnd.uniform(-1, 1, 4) * .016
            t = 1 if -y > .1 else -1 if -y < -.1 else (1 if k else -1)
            w.append(I.cable([q + V((.018, 0, -.004)), q + V((.036, j[0], -.040)), (6.985 + j[1], -y + j[2] - t * .03, 2.02), (7.030, t * (.130 + .012 * k), 1.80 + j[3]), (7.020, t * (.125 + .012 * k), 1.55)], (.0050, .0065, .0042)[k], 6, (SEAL, SEAL, WEB)[k], 9))
    m.part("Ck_PanelFrame", o, "Fuselage", "metal_dark", "panel")["uv_scale"] = 0.34
    m.part("Ck_PanelBoxes", bx, "Fuselage", "metal_dark", "cockpit", lod=1), m.part("Ck_PanelLooms", w, "Fuselage", "rubber", "cockpit", lod=1)
    P.build(m, prefix="Ck_", scale=2.7, solid_scale=.8)
    # glare shield: padded shelf from the lip to the windscreen sill
    L, lip = [], []
    for y in np.linspace(-.96, .96, 41):
        a = abs(y)
        xf = sill(y) - .003
        xl, zl, zf = min(6.925, xf - .030), 2.411 - .012 * float(smooth(.80, .96, np.array(a))), 2.398 - .010 * a * a
        L.append([(xl, y, zl), ((xl + xf) / 2, y, (zl + zf) / 2 + .002), (xf, y, zf), (xf, y, zf - .006), ((xl + xf) / 2, y, (zl + zf) / 2 - .006), (xl, y, zl - .007)])
        lip.append((xl, y, zl - .0035))
    g = [K.loft(L, 0), K.pipe(lip[::1], .0072, 9, RUBBER)]
    g += I.bolts([((sill(y) + 6.922) / 2, y, 2.4015 - .005 * y * y) for y in (-.62, -.46, -.30, 0, .30, .46, .62)], (0, 0, 1), .0055, .0060, DARK)
    m.part("Ck_GlareShield", g, "Fuselage", "metal_dark", "panel")["uv_scale"] = 0.42


def overhead(m, B):
    P = B["Overhead"]
    a, b = V(P.at(0, 0, -.0035)), V(P.at(0, P.h, -.0035))
    o = [K.bevel(K.prism([(a.x, a.z), (b.x, b.z), (b.x - .006, b.z + .066), (a.x + .004, a.z + .054)], "xz", -.2480, .2480, 0), .008, 2, 30)]
    for s in (1, -1):
        for x in (6.72, 6.30):
            z0, z1 = 2.985, roof(x) - .004
            o += [I.box((x, s * .205, (z0 + z1) / 2), (.030, .060, z1 - z0), .004, BARE), I.box((x, s * .205, z1 - .004), (.080, .080, .008), .002, BARE), *I.bolts([(x + i * .028, s * .205 + j * .028, z1 - .008) for i in (1, -1) for j in (1, -1)], (0, 0, -1), .005, .004)]
        o += I.bolts([(x, s * .2480, a.z + .035 + (a.x - x) * .16) for x in (6.74, 6.60, 6.45, 6.28)], (0, s, 0), .0045, .003, DARK)
        for k in range(8):
            o.append(I.box((6.40 + k * .018, s * .2482, 2.965), (.008, .004, .040), .001, SEAL))
    m.part("Ck_OverheadBox", o, "Fuselage", "metal_dark", "panel")["uv_scale"] = 0.40
    P.build(m, prefix="Ck_", scale=1.8, solid_scale=.8)
    w = []
    for k, (y, r) in enumerate(((.10, .009), (.075, .007), (.055, .006), (-.09, .008), (-.066, .006), (-.13, .005))):
        w.append(I.cable([(6.215, y, 3.005), (6.12, y * 1.05, 3.055), (5.96, y * 1.3, 3.100), (5.80, y * 1.9 + math.copysign(.02, y), 3.10), (5.722, y * 2.3 + math.copysign(.05, y), 3.02), (5.728, y * 2.5 + math.copysign(.22, y), 2.70)], r, 6, SEAL, 14))
    w += [I.box((6.05, s * .10, 3.088), (.022, .12, .020), .004, DARK) for s in (1, -1)]
    m.part("Ck_OverheadLoom", w, "Fuselage", "rubber", "cockpit", lod=1)


def rear(m, B):
    """Bulkhead face behind the seats with the two breaker panels, insulation and stowage."""
    x0 = 5.700
    o = []
    for s in (1, -1):
        zs = np.linspace(PZ, 2.98, 22)
        out = [(min(1.20, hw(x0 + .01, z) - .014), z) for z in zs]
        poly = [(.432, PZ), *out, (.432, 2.98)]
        o.append(K.prism([(s * y, z) for y, z in poly][::s], "yz", x0 - .006, x0 + .006, 0))
        o.append(I.box((x0 + .014, s * .450, (PZ + 2.98) / 2), (.028, .034, 2.98 - PZ), .004, 0))
        o += [I.box((x0 + .010, s * .755, z), (.020, .600, .026), .004, 0) for z in (1.930, 2.632)] + [I.box((x0 + .010, s * (.755 + e * .296), 2.281), (.020, .026, .690), .004, 0) for e in (1, -1)]
        B["BreakersLeft" if s > 0 else "BreakersRight"].build(m, prefix="Ck_", scale=1.2, solid_scale=.7)
        # grab handle at the walk-through
        h = [(x0 + .028, s * .452, 2.10), (x0 + .075, s * .440, 2.13), (x0 + .080, s * .438, 2.22), (x0 + .080, s * .438, 2.36), (x0 + .075, s * .440, 2.45), (x0 + .028, s * .452, 2.48)]
        o.append(K.pipe(h, .0105, 10, YELLOW))
        o += [K.cyl((x0 + .026, s * .452, z), (x0 + .034, s * .452, z), .020, seg=12, mat=YELLOW, bev=.002) for z in (2.10, 2.48)]
    m.part("Ck_Bulkhead", o, "Fuselage", "interior", "cockpit")
    # quilted blankets below the breaker panels
    q = []
    for s in (1, -1):
        q += I.cushion(.640, .520, .024, lambda u, v, h, s=s: (x0 + .008 + h, s * .775 + u, 1.640 + v), (.2, .4, .6, .8), (.2, .4, .6, .8), .004, .020, .009, .01, 0, 0)
    m.part("Ck_Blankets", q, "Fuselage", "liner", "cockpit", sharp=60)


def sides(m, B):
    o = []
    for s in (1, -1):
        c = V((6.020, s * .985, PZ + .186))
        o.append(K.bevel(K.prism(R([(5.900, PZ + .001), (6.140, PZ + .001), (6.140, PZ + .371), (5.900, PZ + .371)], .006), "xz", s * .985 - .0755, s * .985 + .0755, 0), .003, 2, 40))
        o.append(I.box((6.1415, s * .985, PZ + .165), (.004, .118, .220), .002, 0)), o.append(K.pipe([(6.143, s * .955, PZ + .235), (6.165, s * .955, PZ + .235), (6.165, s * 1.015, PZ + .235), (6.143, s * 1.015, PZ + .235)], .0045, 8, BARE))
        o += I.bolts([(6.144, s * .985 + a * .050, PZ + .165 + b * .098) for a in (1, -1) for b in (1, -1)], (1, 0, 0), .0045, .003)
        B["SideLeft" if s > 0 else "SideRight"].build(m, prefix="Ck_", scale=1.6)
    m.part("Ck_SideBoxes", o, "Fuselage", "metal_dark", "cockpit")


def compass_board():
    cx, cz = 6.872, 2.772
    b = Board("Compass", (cx - .036, 0, cz - .028), (0, -1, 0), (0, 0, 1), .060, .056)
    I.compass(b)
    return b, cx, cz


def fittings(m):
    # compass under the windscreen header, on the centreline
    b, cx, cz = compass_board()
    c = V((cx, 0, cz))
    b.build(m, more=[K.pipe([c + V((0, 0, .026)), c + V((-.006, 0, .050)), c + V((-.014, 0, .088))], .0065, 8, DARK), I.box(c + V((-.013, 0, .089)), (.040, .040, .007), .002, DARK, I._rot_y(48))], lod=2, prefix="Ck_")
    # fire extinguisher on the aisle side behind the copilot, crash axe opposite, first-aid kit, lights
    bt = V((5.790, .405, PZ + .012))
    m.part("Ck_Extinguisher", I.extinguisher(bt), "Fuselage", "red", "cockpit", lod=2)
    m.part("Ck_ExtinguisherBracket", I.extinguisher_bracket(bt, .055), "Fuselage", "metal_dark", "cockpit", lod=1)
    ax = V((5.722, -.560, 1.620))
    blade = K.plate(R([(0, .020), (.060, .035), (.066, -.050), (0, -.020), (-.030, -.012), (-.075, -.004), (-.075, .004), (-.030, .016)], .003), "yz", 0, .012, .003, 0)
    K.transform(blade, Matrix.Translation(ax + V((.028, 0, .155))))
    m.part("Ck_CrashAxe", [blade, K.cyl(ax + V((.028, 0, -.165)), ax + V((.028, 0, .172)), .0125, seg=12, mat=YELLOW, bev=.003), K.cyl(ax + V((.028, 0, -.170)), ax + V((.028, 0, -.060)), .0145, seg=12, mat=RUBBER, bev=.003), I.box(ax + V((.012, 0, .105)), (.034, .050, .030), .004, DARK), I.box(ax + V((.012, 0, -.080)), (.034, .050, .030), .004, DARK)], "Fuselage", "red", "cockpit", lod=2)
    k = V((5.775, -.985, 1.480))
    m.part("Ck_FirstAid", [K.superbox(k, (.095, .250, .180), 7, 0, seg=28), *[I.ribbon([k + V((-.02, y, .091)), k + V((.036, y, .092)), k + V((.051, y, .02)), k + V((.050, y, -.055))], [(0, 0, 1), (.5, 0, .9), (1, 0, 0), (1, 0, 0)], .025, .002, WEB, 12) for y in (-.055, .055)]], "Fuselage", "tarp", "cockpit", lod=1)
    # utility lights on coiled cords beside each pilot, dome light, cooling fans at the chin windows, brake lines
    o = []
    for s in (1, -1):
        a = V((5.742, s * 1.020, 2.720))
        o += [I.box(a, (.030, .040, .060), .004, DARK), K.cyl(a + V((.014, 0, .010)), a + V((.090, 0, -.006)), .0135, .0155, seg=14, mat=0, bev=.003), K.cyl(a + V((.0885, 0, -.0057)), a + V((.0915, 0, -.0063)), .0125, seg=14, mat=WHITE, bev=.0005)]
        o.append(I.coil([a + V((.006, 0, -.020)), a + V((.040, -s * .010, -.120)), a + V((.028, -s * .030, -.210)), a + V((.008, -s * .040, -.085))], .0023, .0070, 15, SEAL, 4, 5))
        # air-conditioning duct along the platform edge to the panel outlet
        x1 = 7.000
        o.append(I.hose([(6.955, s * .806, 2.082), (7.035, s * .812, 2.020), (7.060, s * .800, 1.850), (7.040, s * .760, 1.640), (7.010, s * .720, 1.440), (7.000, s * .700, PZ + .01)], .030, 9, SEAL, .025))
        for j, (y, z) in enumerate(((.905, 1.80), (.870, 1.71))):
            yy = min(y, hw(7.06, z) - .055)
            o.append(K.lathe([(.040, 0), (.040, .010), (.034, .013), (.030, .006), (.012, .006), (.010, .012), (0, .012)], (7.050, s * yy, z), (1, 0, -.1), 20, DARK if j else BARE))
            o.append(K.cyl((7.052, s * yy, z), (6.985, s * yy, z), .006, seg=8, mat=DARK, bev=.001)), o.append(I.box((6.990, s * (yy + .012), z), (.024, .050, .024), .004, DARK))
            o.append(K.pipe([(6.990, s * (yy + .03), z), (6.985, s * (hw(6.985, z - .02) - .006), z - .02)], .006, 8, DARK))
    m.part("Ck_Utility", o, "Fuselage", "metal_dark", "cockpit", lod=1)
    d = [K.lathe([(.048, 0), (.044, .014), (.032, .018), (.030, .010), (0, .010)], (6.02, 0, roof(6.02) - .002), (0, 0, -1), 22, 0), K.lathe([(.0305, .008), (.022, .017), (0, .020)], (6.02, 0, roof(6.02) - .002), (0, 0, -1), 18, WHITE)]
    m.part("Ck_DomeLight", d, "Fuselage", "metal_dark", "cockpit", lod=1)


# ---------------------------------------------------------------- seats
def moved(objs, s=1.0):
    T = Matrix.Translation(SO)
    out = []
    for o in objs:
        out += moved(o) if isinstance(o, (list, tuple)) else [K.transform(o, T)]
    return out


def crew_seat(m, s):
    n = "Seat_Pilot" if s < 0 else "Seat_Copilot"
    y0 = s * SY
    part = lambda nm, objs, mat, **k: m.part(n + "_" + nm, objs, "Fuselage", mat, "cockpit", module=n, **k)
    hip = [(.085, .985), (.470, .985), (.505, 1.035), (.475, 1.095), (.320, 1.125), (.250, 1.190), (.215, 1.330), (.200, 1.480), (.225, 1.640), (.170, 1.700), (.090, 1.690)]
    low = [(.085, .985), (.470, .985), (.505, 1.035), (.475, 1.090), (.300, 1.115), (.210, 1.170), (.180, 1.300), (.150, 1.400), (.095, 1.410)]
    part("Shell", moved(I.seat_shell(s, y0, hip, low, .2360)), "metal_dark")
    # base: two A-frames on rail carriages, crash struts, height and tilt handles, armrest
    f = []
    c = lambda x, y, z: V((x, y, z)) + SO
    for e in (1, -1):
        y, yr = y0 + e * .125, y0 + e * .165
        rr = SO.y + yr
        for x in (6.115, 6.470):
            f += [I.box((x, yr, PZ + .040), (.105, .052, .034), .005, DARK), *I.bolts([(x + k * .036, yr, PZ + .057) for k in (1, -1)], (0, 0, 1), .0055, .004)]
        top_b, top_f = V((6.045, y, SZ + .290)), V((6.440, y, SZ - .100))
        f += [K.cyl((6.105, yr, PZ + .050), top_b, .0170, seg=14, mat=0, bev=.003), K.cyl((6.465, yr, PZ + .050), V((6.105, y, SZ - .10)), .0135, seg=12, mat=0, bev=.003), K.cyl((6.480, yr, PZ + .050), top_f, .0125, seg=12, mat=0, bev=.002)]
        f += [K.pipe([V((6.060, y, SZ - .105)), V((6.10, y, SZ - .103)), V((6.450, y, SZ - .098)), V((6.480, y, SZ - .082))], .0125, 12, 0)]
        a, b = V((6.040, y + e * .030, SZ + .320)), V((6.330, yr, PZ + .075))                    # energy absorber
        f += [K.cyl(a, a.lerp(b, .55), .0160, seg=14, mat=DARK, bev=.003), K.cyl(a.lerp(b, .53), b, .0090, seg=12, mat=BARE, bev=.001), K.cyl(a.lerp(b, .51), a.lerp(b, .56), .0190, seg=14, mat=BARE, bev=.003), I.box(b, (.040, .030, .040), .005, DARK), I.box(a, (.050, .036, .046), .006, DARK)]
        f += [I.box((6.052, y, z), (.040, .040, .050), .005, DARK) for z in (SZ - .050, SZ + .290, SZ + .430)] + [K.cyl((6.045, y, SZ - .09), (6.020, y, SZ + .500), .0110, seg=12, mat=BARE, bev=.002)]
    f += [K.cyl((x, y0 - .165, PZ + .062), (x, y0 + .165, PZ + .062), .0095, seg=10, mat=0, bev=.002) for x in (6.115, 6.470)] + [K.cyl((6.060, y0 - .125, z), (6.060, y0 + .125, z), .0105, seg=10, mat=0, bev=.002) for z in (SZ - .065, SZ + .270)]
    for k, (z, L) in enumerate(((SZ - .125, .10), (SZ - .165, .07))):                         # adjusting handles with ball ends on the aisle side
        y = y0 - s * .200
        f += [K.pipe([(6.30, y0 - s * .125, z), (6.33, y, z), (6.33 + L, y, z + .012)], .0060, 8, BARE), K.ellipsoid((6.335 + L, y, z + .012), (.015, .014, .014), 12, RUBBER)]
    r = V((.082, y0, 1.560)) + SO
    f += [I.box(r, (.040, .085, .060), .008, DARK), K.cyl(r - V((0, .050, 0)), r + V((0, .050, 0)), .022, seg=16, mat=DARK, bev=.003)]
    # folding armrest on the inner side, padded
    y = y0 - s * .252
    f += [K.cyl((6.150, y - .016, SZ + .235), (6.150, y + .016, SZ + .235), .018, seg=12, mat=DARK, bev=.003), I.box((6.285, y, SZ + .238), (.270, .044, .030), .010, CUSHION, None, 2)] if s > 0 else []
    part("Frame", f, "metal_dark", lod=2)
    part("Cushions", moved(I.seat_cushions(y0)), "cushion", sharp=60)
    part("Harness", moved(I.harness(s, y0, (.330, .020) if s < 0 else (.262, -.016), 3.1 * s)), "webbing", lod=1, sharp=50)


def jump_seat(m):
    """Troop commander's seat: pan folds up against the copilot's side of the aisle, back folds onto the pan. Modelled stowed."""
    x, y, z = JS
    h = .335
    f = [K.pipe([(x - JSX / 2, y, z + .004), (x - JSX / 2, y, z + h), (x + JSX / 2, y, z + h), (x + JSX / 2, y, z + .004)], .0115, 10, 0), K.cyl((x - JSX / 2 - .02, y, z), (x + JSX / 2 + .02, y, z), .0125, seg=12, mat=0, bev=.002)]
    f += [K.cyl((x + k * .09, y, z + .01), (x + k * .09, y, z + h - .006), .0085, seg=10, mat=0, bev=.001) for k in (-1, 0, 1)]
    c = I.cushion(JSX - .012, h - .020, .040, lambda u, v, t: (x - u, y + .010 + t, z + h / 2 + .006 + v), (.5,), (), .006, .018, .005, .05, CUSHION)
    m.part("Ck_JumpSeat", [*f, *c], "Seat_Jump", "metal_dark", "cockpit", module="Jump_Seat")
    xb, yb = x - JSX / 2 + .004, y + .062
    b = [K.pipe([(xb, yb, z + .030), (xb + .365, yb, z + .030), (xb + .365, yb, z + h - .020), (xb, yb, z + h - .020)], .0095, 10, 0), K.cyl((xb, yb, z + .012), (xb, yb, z + h - .004), .0105, seg=10, mat=0, bev=.002)]
    # the back's sitting side faces the pan while it is folded
    b += I.cushion(.330, h - .080, .026, lambda u, v, t: (xb + .185 - u, yb + .012 - t, z + h / 2 + .004 - v), (.33, .66), (), .003, .016, .004, .05, CUSHION, 0)
    m.part("Ck_JumpSeatBack", b, "Seat_Jump_Back", "metal_dark", "cockpit", module="Jump_Seat")
    # fixed post brackets on the riser and platform edge
    g = []
    for k in (-1, 1):
        px = x + k * (JSX / 2 + .014)
        g += [I.box((px, (y + .300) / 2 + .004, (z + PZ) / 2 + .002), (.010, .034, .200), .003, 0, Matrix.Rotation(math.radians(-32), 3, "X"))]
        g += [K.cyl((px - .012, y, z), (px + .012, y, z), .021, seg=14, mat=DARK, bev=.003), I.box((px, .291, PZ - .045), (.040, .010, .100), .003, 0), *I.bolts([(px, .286, PZ - .045 + q * .032) for q in (1, -1)], (0, -1, 0), .006, .004)]
    g.append(K.cyl((x - JSX / 2 - .014, y + .052, z - .072), (x + JSX / 2 + .014, y + .052, z - .072), .009, seg=10, mat=0, bev=.002))
    m.part("Ck_JumpSeatMount", g, "Fuselage", "metal_dark", "cockpit", module="Jump_Seat")


# ---------------------------------------------------------------- controls
def cyclic(m, s, sfx):
    y = s * SY
    B = "Control_Cyclic" + sfx
    x, z = CYC
    top = V((x - .016, y, 1.938))
    path = K.spline([(x, y, z - .012), (x + .018, y, z + .12), (x + .034, y, z + .30), (x + .018, y, z + .47), tuple(top)], 20)
    o = [K.pipe(path, .0135, 12, 0), I.stick_grip(top, (-.10, 0, 1), (1, 0, .10), .96, thumb=1), K.ellipsoid((x, y, z), (.024, .024, .024), 14, DARK)]
    w = [top + V((.016, .010, .002)), top + V((.034, .012, -.025)), V((x + .046, y + .012, z + .43)), V((x + .052, y + .010, z + .28)), V((x + .036, y + .013, z + .13))]
    o.append(I.cable(w, .0034, 7, SEAL, 18))
    for zz in (z + .47, z + .36, z + .22):
        q = min(path, key=lambda p: abs(p.z - zz))
        o += [K.cyl(q - V((0, 0, .004)), q + V((0, 0, .004)), .0168, seg=12, mat=SEAL, bev=.001), I.box(q + V((.017, .010, 0)), (.014, .008, .007), .002, SEAL)]
    m.part("Ck_Cyclic" + sfx, o, B, "metal_dark", "panel")
    b = [I.box((x, y, PZ + .008), (.170, .150, .016), .004, 0), I.boot((x, y, PZ + .016), (0, 0, 1), .058, .020, .105, 6, 20)] + I.bolts([(x + a * .073, y + e * .063, PZ + .016) for a in (1, -1) for e in (1, -1)], (0, 0, 1), .0055, .004)
    m.part("Ck_CyclicBoot" + sfx, b, "Fuselage", "metal_dark", "cockpit", lod=2)


def thrust(m, s, sfx):
    """Thrust control lever: cranked arm, thick level grip with the brake trigger, broad switch head in front."""
    x, y, z = COL[s]
    B = "Control_Collective" + sfx
    p = V((x, y, z))
    a = p + V((.150, 0, .200))
    g0, g1 = p + V((.175, 0, .372)), p + V((.315, 0, .396))                        # grip, rear to front
    o = [K.pipe(K.spline([p, p + V((.075, 0, .100)), a, p + V((.262, 0, .300)), p + V((.300, 0, .352)), p + V((.312, 0, .385))], 16), .0150, 12, 0), K.cyl(p - V((0, .030, 0)), p + V((0, .030, 0)), .030, seg=18, mat=DARK, bev=.004)]
    d = (g1 - g0).normalized()
    o += [K.cyl(g0, g1, .0215, seg=20, mat=SEAL, bev=.004), K.cyl(g0 - d * .004, g0 + d * .006, .0245, seg=20, mat=DARK, bev=.003), K.cyl(g1 - d * .008, g1 + d * .002, .0245, seg=20, mat=DARK, bev=.003)]
    g = I.Mesh()
    up = V((-d.z, 0, d.x))
    T = I.handle_box(g, g1 + d * .040 + up * .006, d, up, .118, .078, .044)
    A = lambda u, v: T @ I.tilt(u, v, 0)
    g.turn([(.0130, 0), (.0130, .003), (.0050, .0040), (.0050, .0080), (.0100, .0090), (.0100, .0115), (.0060, .0125)], 14, SEAL, A(-.004, .012), knurl=.1, knurled=(4, 5))           # search-light hat
    for k, u in enumerate((-.042, -.026)):                                         # guarded red release switches
        g.raised(I.rrect(.0110, .0260, .002, 1), [(0, 0), (0, .009), (.0014, .011)], REDPAINT, A(u, .010) @ I.tilt(0, 0, 0, 8 * k))
    for k, (u, v) in enumerate(((.026, .016), (.044, .016), (.026, -.012), (.044, -.012), (-.034, -.024), (-.008, -.020))):
        g.turn([(.0048, 0), (.0048, .0016), (.0030, .0020), (.0030, .0044)], 6, BARE, A(u, v)), g.turn([(.0013, 0), (.0024, .012), (.0013, .014)], 7, BARE if k % 3 else REDPAINT, A(u, v) @ I.tilt(0, 0, .003, (17, -17, 0)[k % 3]))
    o.append(g.obj())
    # brake trigger under the grip
    c = g0.lerp(g1, .62) - up * .024
    o.append(I.box(c, (.050, .014, .008), .003, REDPAINT, I._rot_y(-10)))
    o.append(I.cable([g1 + d * .02 - up * .018, g1 - d * .02 - up * .040, a + V((.045, .012, .030)), a + V((.018, .014, -.03)), p + V((.045, .016, .045))], .0045, 7, SEAL, 16))
    m.part("Ck_Collective" + sfx, o, B, "metal_dark", "panel")
    # floor quadrant with a pleated leather gaiter
    b = []
    for e in (1, -1):
        b.append(K.plate(R([(x - .090, PZ), (x + .110, PZ), (x + .060, z + .030), (x - .040, z + .030)], [.004, .004, .03, .03], 4), "xz", y + e * .038, .008, .002, 0))
    b += [K.cyl(p - V((0, .052, 0)), p + V((0, .052, 0)), .010, seg=12, mat=BARE, bev=.002), I.box((x + .010, y, PZ + .006), (.260, .100, .012), .003, 0), *I.bolts([(x + .010 + i * .115, y + j * .036, PZ + .012) for i in (1, -1) for j in (1, -1)], (0, 0, 1), .0055, .004)]
    b.append(I.boot(p + V((.030, 0, .034)), (.60, 0, .80), .043, .020, .085, 4, 18, CUSHION, False))
    m.part("Ck_ThrustMount" + sfx, b, "Fuselage", "metal_dark", "cockpit", lod=2)


def pedals(m, s, sfx):
    y0 = s * SY
    f = []
    for side, e in (("Left", 1), ("Right", -1)):
        y = y0 + e * PED[1]
        g = I.Mesh()
        o = I.pedal(g, (PED[0] - .022, y, PED[2] + .117), (PED[0], y, PED[2]), .094, .118, 34)
        # toe-brake cylinder behind the plate
        o += [K.cyl((PED[0] - .004, y + .026 * e, PED[2] + .112), (PED[0] + .006, y + .014 * e, PED[2] + .004), .0085, seg=10, mat=DARK, bev=.002)]
        m.part(f"Ck_Pedal_{side}{sfx}", [g.obj(), *o], f"Pedal_{side}{sfx}", "metal_bare", "cockpit", lod=2)
        for k in range(2):                                     # brake lines and shut-off fittings
            f.append(I.cable([(PED[0] + .004, y + .014 * e, PED[2] + .016), (PED[0] + .085, y + .025 * e, PED[2] + .055 + .02 * k), (PED[0] + .100, y0 - s * (.18 + .02 * k), PED[2] - .010), (PED[0] + .060, y0 - s * (.300 + .02 * k), PZ + .012)], .0038, 6, SEAL, 12))
    f.append(K.cyl((PED[0], y0 - .165, PED[2]), (PED[0], y0 + .165, PED[2]), .0110, seg=12, mat=BARE, bev=.002))
    for k in (-.150, 0, .150):
        f += [I.box((PED[0], y0 + k, PZ + .026), (.050, .016, .066), .004, 0), I.box((PED[0], y0 + k, PZ + .003), (.095, .034, .008), .002, 0), *I.bolts([(PED[0] + a * .036, y0 + k, PZ + .007) for a in (1, -1)], (0, 0, 1), .005, .004)]
    f += [I.box((6.80, y0, PZ + .014), (.050, .34, .024), .005, BARE)]                     # heel bar
    m.part("Ck_PedalFrame" + sfx, f, "Fuselage", "metal_dark", "cockpit", lod=1)


# ================================================================ paint
def paint(c):
    if c.set == "panel":
        # dark grey instrument panel, black control heads; under the lettering, so before the boards' artwork
        c.blend(c.at("Ck_Panel_Face", "Ck_Panel", mat="plastic"), lin("5b5f61"), .85, .66), c.blend(c.at("Ck_Overhead_Face", "Ck_Overhead", mat="plastic"), lin("404446"), .8, .66)
        for b in [*boards().values(), compass_board()[0]]:
            b.paint(c, ppm=3.0 if b.name not in ("BreakersLeft", "BreakersRight") else 2.0, prefix="Ck_")
        look(c)
        return
    if c.set != "cockpit":
        return
    P = c.P
    i = c.at("Ck_Floor", mat="floor", where=lambda P, N: N[:, 2] > .7)
    c.plane(i, "x", [5.98, 6.74], rivets=.045), c.plane(i, "y", [-.72, .72], rivets=.045, seam=False)
    if len(i):
        q = P[i]
        low = q[:, 2] < 1.25 + .06
        for s in (1, -1):
            j = i[(np.abs(s * q[:, 1] - SY) < .19) & (q[:, 0] > 6.70) & (q[:, 0] < 6.88)]
            c.blend(j, lin("20211f"), .93, .92, 0), c.h.__setitem__(j, c.h[j] + .0005 * smooth(.45, .75, fbm(P[j], 420, 2, 71)))
        j = i[(np.abs(q[:, 1]) < .24) & (q[:, 0] < 6.20)]
        c.blend(j, lin("20211f"), .93, .92, 0)
    i = c.at("Ck_FloorTrim", mat="metal_dark")
    c.blend(i, lin("4a4d4d"), .7, .6)
    for s, v in ((1, "right"), (-1, "left")):
        c.text(i, ["WATCH YOUR STEP"], (5.97, 1.30), .022, view=v, colour=YELLOW_INK), c.text(i, ["CONTROL RODS", "INSPECT DAILY"], (5.93, 1.17), .010, view=v, colour=WHITE_INK)
    i = c.at("Ck_Bulkhead", mat="interior")
    c.plane(i, "z", [1.90, 2.66], rivets=.034, seam=False), c.plane(i, "y", [-.50, .50, -1.10, 1.10], rivets=.034, seam=False)
    i = c.at("Seat_*_Shell", mat="metal_dark")
    c.blend(i, lin("44484a"), .75, .60)
    for s, v in ((1, "left"), (-1, "right")):
        c.text(i[c.P[i, 1] * s > 0], ["ARMOR", "DO NOT DRILL"], (6.24, SZ - .010), .011, view=v, colour=WHITE_INK)
    c.blend(c.at("Seat_*_Cushions", mat="cushion"), lin("55584f"), .85)
    c.blend(c.at("Ck_JumpSeat*", mat="cushion"), lin("8a3a17"), .8)            # orange-brown canvas, as on the older seats
    c.blend(c.at("Ck_Extinguisher", mat="red"), lin("8e1d14"), .5)
    i = c.at("Ck_FirstAid", mat="tarp", where=lambda P, N: N[:, 0] > .5)
    if len(i):
        z0 = float(P[i, 2].mean())
        c.image(i, I.cross(), (-.985, z0 + .012), (.075, .075), "fwd", lin("8e1d14")), c.text(i, ["FIRST AID"], (-.985, z0 - .052), .014, view="fwd", colour=BLACK)
    i = c.at("Ck_Books", mat="white")
    c.blend(i, lin("8a8f86"), .8)


def look(c):
    """Console, hood and control finishes in the panel set."""
    P = c.P
    i = c.at("Ck_Console", mat="metal_dark")
    c.blend(i, lin("3a3d3e"), .8, .6)
    c.text(i, ["AVIONICS COOLING", "KEEP CLEAR"], (6.86, 1.62), .013, view="left", colour=WHITE_INK), c.text(i, ["AVIONICS COOLING", "KEEP CLEAR"], (6.86, 1.62), .013, view="right", colour=WHITE_INK)
    c.blend(c.at("Ck_PanelFrame", mat="metal_dark"), lin("5b5f61"), .85, .66), c.blend(c.at("Ck_OverheadBox", mat="metal_dark"), lin("404446"), .8, .64)
    i = c.at("Ck_GlareShield", mat="metal_dark")
    c.blend(i, lin("1b1c1c"), .9, .93)
    if len(i):
        c.h[i] += .0004 * fbm(P[i], 700, 2, 77)
        c.plane(i, "y", [-.62, -.22, .22, .62], rivets=0)


def late(c):
    P, N = c.P, c.N
    if c.set == "panel":
        i = c.at("Ck_Console", mat="metal_dark", where=lambda P, N: np.abs(N[:, 1]) > .8)
        c.blend(i, lin("8b8a84"), .5 * smooth(.62, .74, fbm(P[i], (9, 30, 26), 4, 85)) * smooth(1.75, 1.35, P[i, 2]), .6)
        i = c.at("Ck_Cyclic*", "Ck_Collective*", mat=["metal_dark", "seal"], where=lambda P, N: P[:, 2] > 1.8)
        c.blend(i, lin("55544f"), .35 * smooth(.5, .7, fbm(P[i], 60, 3, 88)), .34)
    if c.set != "cockpit":
        return
    i = c.at("Ck_Floor", mat="floor")
    c.footwear(i, [(5.70, 0), (6.20, 0)], .20, .7)
    for s in (1, -1):
        c.footwear(i, [(6.10, s * .24), (6.40, s * .24), (6.85, s * .45)], .13, .6)
    i = c.at("Ck_FloorTrim", mat="metal_dark", where=lambda P, N: np.abs(N[:, 2]) < .5)
    c.blend(i, lin("8b8a84"), .55 * smooth(.58, .72, fbm(P[i], (10, 26, 26), 4, 85)), .6)
    i = c.at("Ck_Pedal_*", mat="metal_bare")
    c.blend(i, lin("262625"), .75 * smooth(.60, .42, fbm(P[i], 34, 3, 83)), .6, .1), c.blend(i, DUST, .35 * smooth(.45, .75, fbm(P[i], 20, 4, 84)), .85, 0)
    i = c.at("Seat_*_Cushions", mat="cushion")
    if len(i):
        d = np.minimum(np.hypot((P[i, 0] - SX + .04) / 1.2, np.abs(P[i, 1]) - SY), np.hypot((P[i, 2] - SZ - .28) / 1.5, np.abs(P[i, 1]) - SY))
        c.blend(i, lin("7e7d70"), .42 * smooth(.20, .02, d) * smooth(.25, .7, fbm(P[i], 9, 4, 86)), .95), c.blend(i, lin("5f513c"), .18 * smooth(.60, .76, fbm(P[i], 14, 4, 87)))



# ================================================================ views (ground frame: the aircraft sits 2.5 degrees nose-up)
def _g(p):
    a = math.radians(-D.STANCE)
    x, y, z = p
    return (x * math.cos(a) + z * math.sin(a), y, -x * math.sin(a) + z * math.cos(a))


E, F_ = D.EYE_PILOT, D.EYE_COPILOT
_h = {"ground": True, "exposure": 2.4}


def _v(p, t, mm, o=None, **k):
    return (_g(p), _g(t), mm, o, {**_h, **k})


_cut = ["Shell", "Skin", "Glass", "Door_", "Hull", "Nose", "Pylon", "Mast", "Rotor", "Blade", "Hub"]
VIEWS = {
    "ck_pilot": _v(E, (7.0, -.28, 2.20), 24), "ck_ahead": _v(E, (8.4, -.45, 2.45), 24), "ck_copilot": _v(F_, (7.0, .25, 2.10), 24), "ck_center": _v((6.20, 0, 2.60), (7.0, 0, 2.12), 20),
    "ck_panel": _v((6.50, -.30, 2.42), (6.98, -.40, 2.20), 24), "ck_eicas": _v((6.62, 0, 2.38), (6.98, 0, 2.20), 26), "ck_ped": _v((6.35, 0, 2.38), (6.60, 0, 1.84), 24), "ck_ped2": _v((6.12, 0, 2.20), (6.42, 0, 1.76), 26),
    "ck_over": _v((6.35, -.25, 2.60), (6.52, 0, 2.92), 18), "ck_seat": _v((6.78, .30, 2.40), (6.24, -.52, 1.78), 20), "ck_seat2": _v((6.90, -.30, 2.42), (6.25, .52, 1.85), 22), "ck_aisle": _v((5.45, -.05, 2.55), (6.8, 0, 1.95), 18),
    "ck_rear": _v((6.75, 0, 2.55), (5.72, .20, 2.05), 16), "ck_feet": _v((6.42, -.53, 2.30), (6.92, -.52, 1.42), 22), "ck_down": _v(E, (6.60, -.50, 1.80), 20), "ck_jump": _v((6.12, -.25, 2.35), (5.85, .15, 1.60), 18, pose={"jump_seat": 90, "jump_seat_back": 90}),
    "ck_side": _v((6.35, -5.0, 2.05), (6.35, 0, 2.05), 50, 2.4, hide=_cut), "ck_top": _v((6.4, 0, 7.0), (6.4, 0, 1.0), 50, 2.6, hide=[*_cut, "Overhead", "Cab_"]), "ck_nose": _v((9.6, 1.5, 2.1), (6.9, .3, 1.9), 40), "ck_chin": _v((8.55, 1.05, 1.45), (7.05, .42, 1.55), 35),
}
PARKED = {}
