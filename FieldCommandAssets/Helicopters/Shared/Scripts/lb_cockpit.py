"""Little Bird cockpit and small rear cabin: console, displays, seats, controls, bulkhead and stowage. Shared by the MH-6 and AH-6."""
import math

import numpy as np
from mathutils import Matrix, Vector

import lb_dims as D
from fc import instruments as I
from fc import kit as K
from fc.canvas import BLACK, DUST, WHITE_INK, YELLOW_INK, fbm, lin, smooth
from fc.model import BARE, COPPER, CUSHION, DARK, INTERIOR, REDPAINT, RUBBER, SEAL, WEB, WHITE, YELLOW

FZ, BX, AX = D.FLOOR_Z, D.BULKHEAD_X, D.CABIN_AFT_X
SX, SY, SZ = D.SEAT_REF
SIDES = {"": -1, "_Copilot": 1}                     # pilot sits on the right (y < 0)
V, R = Vector, K.round_poly
CYC_X, CYC_Z = .690, .850                            # cyclic pivot
COL = {-1: (.085, -.068, .905), 1: (.085, .591, .945)}       # collective pivots: each on its pilot's left
PED = (1.150, .245, .375, .874)                      # pedal pivots: x, inner y, outer y, z


def hw(x, z):
    """Clear half width inside the shell."""
    try:
        from lb_airframe import inner_half_width
        return inner_half_width(x, z)
    except Exception:
        q = 1 - (x / (1.95 if x > 0 else 2.2)) ** 2 - ((z - 1.32) / .70) ** 2
        return .67 * math.sqrt(max(q, 0))


# ================================================================ what the instruments show
G, A_, W_, C_ = I.GRN, I.AMBER, I.WHT, I.CYAN
HELI = {
    "fly": (84, 1240, 27, 62, 2.0, -3.0, -120, 385), "course": 41, "wpt": "LZ HAWK", "route": ("CP 4", "CP 5", "LZ HAWK"),
    "eng_title": "ENGINE  /  XMSN",
    "eng": [("TORQUE", "%", (62,), 0, 110, ((80, G), (100, A_), (110, I.REDC))), ("TOT", "°C", (641,), 0, 900, ((693, G), (779, A_), (900, I.REDC))),
            ("NG", "%", (91.4,), 0, 110, ((102, G), (105, A_), (110, I.REDC))), ("NP / NR", "%", (100, 100), 0, 120, ((97, A_), (103, G), (120, I.REDC)))],
    "small": [("ENGINE", (("OIL PSI", 118), ("OIL °C", 84), ("FUEL PPH", 212), ("ANTI ICE", "OFF")), 2, 72), ("TRANSMISSION", (("OIL PSI", 46), ("OIL °C", 88), ("FUEL LB", 402), ("END", "1:52")), 77, 72)],
    "cas": (("PITOT HEAT OFF", W_), ("RE-IGN ARMED", G), ("PARTICLE SEP ON", G), ("BINGO SET 120 LB", W_)),
    "sys_title": "SYSTEM STATUS",
    "sys": [("ELECTRICAL", (("BATTERY", "24.6 V", G), ("DC GEN", "28.1 V   74 A", G), ("INVERTER", "115 V", G))), ("COMM", (("1  ARC-231", "UHF 243.000", G), ("2  FM", "VHF 38.650", G), ("3  SATCOM", "STBY", W_), ("IFF", "NORM  4 / 1200", G))),
            ("NAV", (("EGI 1", "ALIGNED", G), ("EGI 2", "ALIGNED", G), ("RADAR ALT", "385 FT", G))), ("MISSION", (("ASE", "ARMED", A_), ("CMDS  FLARE", "30", G), ("FLIR", "OPER", G), ("LASER", "SAFE", G))), ("FUEL", (("MAIN", "402 LB", G), ("AUX", "NOT FITTED", I.GREY)))],
}
CDU_NAV = (("ACT RTE  FALCON 2", "1/2", W_), ("CP 3", "0818Z", G), ("BRG 027", "DTG 4.1", W_), ("CP 4", "0821Z", G), ("BRG 041", "DTG 8.0", W_), ("CP 5", "0824Z", G), ("BRG 352", "DTG 12.4", W_), ("LZ HAWK", "0829Z", I.MAG), ("SCRATCH", "MGRS", W_), ("[38S MB 44178802]", "", C_))
CDU_COM = (("COMM  PRESETS", "1/3", W_), ("1 FLT LEAD", "243.000", G), ("UHF", "CIPHER", W_), ("2 GND CTRL", "38.650", G), ("FM", "PLAIN", W_), ("3 TOWER", "126.200", G), ("VHF", "PLAIN", W_), ("4 MEDEVAC", "41.800", G), ("SQUELCH", "VOL 60", W_), ("[               ]", "", C_))
CAS = [("ENGINE\nOUT", I.REDC), ("XMSN OIL\nPRESS", I.REDC), ("XMSN OIL\nTEMP", I.REDC), ("BATT\nTEMP", I.REDC), ("LOW\nROTOR", I.REDC), ("MASTER\nCAUTION", I.AMBER), ("FUEL\nLOW", I.AMBER), ("ENG\nCHIP", I.AMBER), ("XMSN\nCHIP", I.AMBER), ("T/R\nCHIP", I.AMBER), ("GEN\nOUT", I.AMBER), ("RE-IGN\nARMED", I.GRN)]

P_ORG, P_TILT, P_H, P_W = (1.005, 0, 1.118), 14.0, .385, .460


def boards():
    """Every instrument board of this cockpit, hardware and artwork together."""
    t = math.radians(P_TILT)
    b = I.Board("Panel", P_ORG, (0, -1, 0), (math.sin(t), 0, math.cos(t)), P_W, P_H)
    # skin of the panel, split round the big displays so no texels are wasted under them
    plate = lambda b, u, v, w, h, mat=0, q=.003, r=.002: b.face.raised(I.rrect(w, h, r, 1, u, v), [(0, -q), (0, -.0005), (.0005, 0)], mat, b.M)
    plate(b, 0, .0515, P_W, .103)
    plate(b, 0, .3655, P_W, .039)
    b.solid.raised(I.rrect(P_W, .245, .001, 1, 0, .2245), [(0, -.003), (0, -.0006)], 0, b.M)
    pages = (I.flight_page(152, 203, HELI, 1), I.flight_page(152, 203, HELI))
    b.display(.111, .2245, .152, .2032, I.flight_page(152, 203, HELI), glow=.8)
    b.display(-.111, .2245, .152, .2032, I.split_page(I.engine_page(152, 95, HELI, False), I.map_page(152, 108, HELI, keys=False)), glow=.75)
    r = .0290
    row = [("ASI", I.airspeed(r * 870), 84), ("ATT", I.attitude(r * 870, 2, 3), None), ("ALT", I.altimeter(r * 870), 2.4), ("TOT", I.simple(r * 870, 0, 900, 100, 50, "TOT", "°C x100", (300, 693), (693, 779), 779, div=100), 641),
           ("NR", None, None), ("TQ", I.simple(r * 870, 0, 120, 20, 5, "TORQUE", "%", (0, 80), (80, 100), 100), 62)]
    nr = I.simple(r * 870, 0, 120, 20, 5, "NR   NP", "% RPM", (97, 103), (90, 97), 104)
    for i, (n, art, v) in enumerate(row):
        u = -.1875 + i * .075
        if n == "NR":
            b.gauge(u, .050, r, nr, needles=[(100, .82, .075), (100.5, .55, .11)])
        elif n == "ALT":
            b.gauge(u, .050, r, art, needles=[(2.4, .84, .06), (.124, .50, .13)], knob=True)
        elif n == "ATT":
            b.gauge(u, .050, r, art, dome=.0035, knob=True)
        else:
            b.gauge(u, .050, r, art, v)
        b.label(u, .0932, {"ASI": "AIRSPEED", "ATT": "STBY HORIZON", "ALT": "ALTIMETER", "TOT": "TURBINE TEMP", "NR": "ROTOR / TURBINE", "TQ": "ENG TORQUE"}[n], .0021)
    plate(b, 0, .2245, .0430, .2440)                            # strip between the displays
    b.button(0, .3240, .030, .020, "MSTR\nCAUT", w0=0, size=.0036, c=I.AMBER).label(0, .3405, "PUSH RESET", .0020)
    b.toggle(0, .2830, 1, 0).label(0, .3010, "NVG", .0023).label(0, .2650, "DAY", .0021)
    b.toggle(0, .2360, -1, 0).label(0, .2540, "SRCH IR", .0023).label(0, .2180, "OFF", .0021)
    b.knob(0, .1890, .0085, .014, a=30).label(0, .2060, "DISPLAY", .0023).label(0, .1745, "BRT", .0021)
    b.knob(0, .1420, .0070, .013, a=-60).label(0, .1570, "BARO", .0023).label(0, .1280, "IN HG", .0021)
    for v in (.1100, .3420):
        for u in (-.0175, .0175):
            b.screw(u, v, 0, .0024)
    b.lights(0, .3665, .372, .0250, I.annunciator(372, 25, CAS, 6, ("RE-IGN\nARMED",)), glow=.7)
    b.lamp(-.206, .3665, REDPAINT, .0045, 0).label(-.206, .3790, "ENG OUT", .0019)
    b.button(.207, .3665, .015, .012, "TEST", w0=0, size=.0024).label(.207, .3790, "LAMPS", .0019)
    for u in (-.223, .223):
        for v in (.012, .087):
            b.screw(u, v, 0, .0032)

    # Sloping pedestal: two control display units, radios, switches
    a, z = V((.735, 0, .985)), V((1.000, 0, 1.107))
    d = (z - a)
    q = I.Board("Pedestal", a, (0, -1, 0), d, .300, d.length)
    L = d.length
    plate(q, 0, L / 2, .300, L)
    for s, rows, title in ((-1, CDU_COM, "RADIO"), (1, CDU_NAV, "FLIGHT PLAN")):
        u, v0 = s * .0745, L - .148
        q.cdu(u, v0, rows, title, "CDU 1" if s < 0 else "CDU 2")
    # switch row
    q.plate(0, .1175, .296, .046)
    sw = (("BATT", 1, 0), ("GEN", 1, 0), ("AVNCS", 1, 0), ("RE-IGN", 1, 0), ("ENG A/I", -1, 0), ("PITOT", -1, 0), ("PART SEP", 1, 0), ("FUEL VLV", 1, 1))
    for i, (t_, p, g) in enumerate(sw):
        u = -.1195 + i * .0341
        if g:
            q.guard(u, .1175)
        else:
            q.toggle(u, .1175, p)
        q.label(u, .1345, t_, .0021).label(u, .1010, "OFF", .0019)
    # intercom and radio heads
    q.ics(-.0745, .0635, "INTERCOM"), q.radio(.0745, .0635, "VHF / UHF", "243.000")
    # lowest strip: light dimmers, searchlight, countermeasures
    q.plate(0, .0170, .296, .032, .002)
    for i, t_ in enumerate(("PANEL", "CDU", "FLOOD", "NVG", "POSN", "STROBE")):
        q.knob(-.1220 + i * .0275, .0135, .0060, .011, a=-120 + i * 47).label(-.1220 + i * .0275, .0280, t_, .0020)
    q.guard(.0660, .0165).label(.0660, .0050, "", .002)
    q.label(.0870, .0230, "FLARE\nDISPENSE", .0021, I.AMBER, "lm")
    q.toggle(.1280, .0165, -1, size=.8).label(.1280, .0290, "ARM", .0020).label(.1280, .0045, "SAFE", .0020)

    # Aft face of the pedestal: jacks, placard, map pocket behind it
    j = I.Board("PedestalAft", (.735, 0, FZ + .012), (0, -1, 0), (0, 0, 1), .300, .168)
    plate(j, 0, .084, .300, .168)
    j.plate(0, .137, .280, .044)
    for i, t_ in enumerate(("PILOT", "COPILOT", "CREW 3", "CREW 4")):
        u = (.105, -.105, .040, -.040)[i]
        j.solid.turn([(.0092, .002), (.0092, .005), (.0066, .0056), (.0050, .0056), (.0046, .0022)], 14, BARE, j.M, u, .1330)
        j.label(u, .1505, t_, .0024).label(u, .1200, "ICS", .0020)
    j.fill(0, .072, .180, .050, (180, 146, 36), .001)
    j.label(0, .0880, "OPERATING LIMITS", .0034, (18, 18, 16), f="bold")
    for i, t_ in enumerate(("VNE 152 KIAS  -  DOORS OFF 130 KIAS", "MAX GROSS WEIGHT 3950 LB", "NO AEROBATIC MANEUVERS")):
        j.label(0, .0770 - i * .0085, t_, .0028, (18, 18, 16))
    for u in (-.14, .14):
        for v in (.01, .055, .10):
            j.screw(u, v, 0, .0036)

    # Overhead: circuit breakers and start switches, hung from the windscreen centre post
    o0, o1 = V((.835, 0, 1.862)), V((.615, 0, 1.952))
    o = I.Board("Overhead", o0, (0, -1, 0), o1 - o0, .236, (o1 - o0).length)
    OL = (o1 - o0).length
    plate(o, 0, OL / 2, .236, OL)
    names = ("BATT BUS", "START", "IGN", "FUEL QTY", "ENG INST", "CAUTION", "GEN FLD", "INV", "PITOT", "MFD 1", "MFD 2", "CDU 1", "CDU 2", "EGI 1", "EGI 2", "UHF", "FM", "ICS", "IFF", "FLIR", "RAD ALT", "FLOOD", "POSN LT", "LDG LT")
    amps = "5 15 5 3 5 5 7½ 10 15 7½ 7½ 5 5 5 5 7½ 10 3 5 20 2 5 5 15".split()
    for i, (n, am) in enumerate(zip(names, amps)):
        o.breaker(-.0920 + (i % 8) * .0263, OL - .024 - (i // 8) * .0300, n, am, popped=i == 19, w=0)
    o.line([(-.108, OL - .1000), (.108, OL - .1000)], .0005)
    o.label(0, OL - .0070, "CIRCUIT BREAKERS", .0024)
    o.plate(0, .0660, .228, .058)
    for i, (t_, u_, p) in enumerate((("FUEL PUMP", "OFF", 1), ("LDG LIGHT", "OFF", -1), ("POSN LT", "OFF", 1), ("ANTI COLL", "OFF", 1), ("IR LT", "OFF", -1))):
        o.toggle(-.0880 + i * .0320, .0640, p).label(-.0880 + i * .0320, .0850, t_, .0020).label(-.0880 + i * .0320, .0470, u_, .0019)
    o.guard(.0840, .0640).label(.0840, .0870, "ROTOR BRAKE", .0019).hazard(.0840, .0420, .040, .005, .003)
    o.lamp(-.070, .0190, WHITE, .0060, 0).knob(-.035, .0190, .0070, .011, 0, a=20).label(-.035, .0330, "MAP LIGHT", .0020)
    o.label(.045, .0240, "ENGINE START:", .0022).label(.045, .0165, "PRESS UNTIL NG 58 %", .0021).label(.045, .0095, "TOT MAX 927 °C - 1 SEC", .0021)
    return {x.name: x for x in (b, q, j, o)}


# ================================================================ description
def pedal_y(s, e):
    """The outer pedal stands a little closer in, clear of the narrowing hull."""
    return s * SY + e * (.050 if e == s else .080)


def spec(m):
    m.texset("panel", 4096, "Instrument panel, pedestal, overhead breakers: dials, displays, legends", ao_dist=.4)
    m.texset("cockpit", 4096, "Cockpit and rear cabin: seats, controls, floor, bulkhead, inside of shell and doors", ao_dist=.6)
    m.dim("Pilot eye point above the floor", D.EYE_PILOT[2] - FZ, "standard seated eye height for a 1.80 m pilot", "derived")
    m.dim("Multifunction display glass", .2032, "6 by 8 inch display units", "derived")
    for sfx, s in SIDES.items():
        n = "Pilot" if s < 0 else "Copilot"
        m.bone("Control_Cyclic" + sfx, "Fuselage", (CYC_X, s * SY, CYC_Z), (0, 1, 0), .15)
        m.bone("Control_Collective" + sfx, "Fuselage", COL[s], (0, -1, 0), .15)
        for side, e in (("Left", 1), ("Right", -1)):
            y = pedal_y(s, e)
            m.bone(f"Pedal_{side}{sfx}", "Fuselage", (PED[0], y, PED[3]), (0, 1, 0), .08)
        m.socket("Seat_%s_Mount" % n, (BX + .012, s * SY, SZ - .06), (0, 0, 0), "Fuselage", f"{n} seat hangs here: on the guide tubes of the bulkhead")
        m.module("Seat_" + n, f"Seat_{n}_Mount", f"Removable {n.lower()} seat with armour, struts and harness")
        m.socket(n, (.372, s * SY, SZ + .085), (0, 0, 0), "Fuselage", f"{n} hip point, facing forward")
        m.socket(n + "Camera", D.EYE_PILOT if s < 0 else D.EYE_COPILOT, (0, 0, 0), "Fuselage", f"{n} first-person eye point")
        m.socket(n + "_Entry", (.55, s * 1.35, 0), (0, 0, -90 * s), "Root", f"Standing point outside the {n.lower()} door, facing the seat")
        m.socket(n + "_Exit", (.45, s * 1.45, 0), (0, 0, 90 * s), "Root", f"Where the {n.lower()} stands after leaving, facing away")
        m.socket(n + "Hand_Cyclic", (CYC_X - .012, s * SY, 1.250), (0, 0, 0), "Control_Cyclic" + sfx, f"{n} right hand on the stick grip")
        x, y, z = COL[s]
        m.socket(n + "Hand_Collective", (x + .345, y, z + .118), (0, -17, 0), "Control_Collective" + sfx, f"{n} left hand on the twist grip")
        for side, e, t in (("Left", 1, "L"), ("Right", -1, "R")):
            m.socket(f"{n}Foot_{t}", (PED[0] - .035, pedal_y(s, e), .965), (0, -34, 0), f"Pedal_{side}{sfx}", f"{n} {side.lower()} foot on the pedal")
    rot = lambda b, ax, g=1: (b, "rot", ax, g)
    m.channel("cyclic_pitch", *[rot("Control_Cyclic" + s, (0, 1, 0)) for s in SIDES], lo=-11, hi=11)             # + = stick forward
    m.channel("cyclic_roll", *[rot("Control_Cyclic" + s, (1, 0, 0)) for s in SIDES], lo=-10, hi=10)              # + = stick right
    m.channel("collective", *[rot("Control_Collective" + s, None, .22) for s in SIDES], lo=0, hi=100, unit="percent")
    m.channel("pedals", *[rot(f"Pedal_{e}{s}", None, g) for s in SIDES for e, g in (("Left", -13), ("Right", 13))], lo=-1, hi=1, unit="ratio")     # + = right pedal forward
    m.module("Bench_Rear", "Bench_Rear_Mount", "Removable folding bench for two in the rear cabin")
    m.socket("Bench_Rear_Mount", (AX + .02, 0, 1.06), (0, 0, 0), "Fuselage", "Folding rear bench, hinged on the aft wall")
    m.socket("PanelLight", (.93, 0, 1.485), (0, 60, 0), "Fuselage", "Soft light under the glare shield, shining down the instrument panel")
    m.socket("CabinLight", (-.40, 0, 1.90), (0, 90, 0), "Fuselage", "Rear cabin dome light, shining down")
    m.socket("Cabin_Interact_Console", (.80, 0, 1.12), (0, 0, 180), "Fuselage", "Avionics and radios")
    m.socket("Cabin_Interact_Overhead", (.72, 0, 1.90), (0, 0, 180), "Fuselage", "Start switches and circuit breakers")
    m.socket("Cabin_Interact_Ammo", (-.34, 0, FZ), (0, 0, 0), "Fuselage", "Clear floor between the tie-downs: ammunition boxes or cargo")
    for side, s in (("L", 1), ("R", -1)):
        m.socket("Cabin_Seat_" + side, (AX + .23, s * .24, 1.19), (0, 0, 0), "Fuselage", "Passenger hip point on the rear bench")

    def check(t):
        a = math.tau * min(max((t - .1) / 1.5, 0), 1)
        k = math.sin(math.pi * min(max((t - .1) / 1.5, 0), 1)) ** .5 if .1 < t < 1.6 else 0
        c = math.sin(math.pi * min(max((t - 1.7) / 1.1, 0), 1)) ** 2
        p = math.sin(math.tau * min(max((t - 2.9) / 1.0, 0), 1))
        return {"cyclic_pitch": 9 * k * math.cos(a), "cyclic_roll": 8 * k * math.sin(a), "collective": 100 * c, "pedals": p}
    m.clip("Controls_Check", 4, check, use="Cyclic circle, collective up and down, pedals left and right")


# ================================================================ geometry
def build(m):
    floor(m), console(m), overhead(m), bulkhead(m), cabin(m), fittings(m)
    for sfx, s in SIDES.items():
        seat(m, s), cyclic(m, s, sfx), collective(m, s, sfx), pedals(m, s, sfx)


def floor(m):
    xs = np.linspace(1.285, AX + .012, 34)
    edge = [(x, min(.565 if x > BX else .605, hw(x, FZ - .012) - .006)) for x in xs]
    o = []
    for a, b in ((BX + .014, 9), (-9, BX - .014)):
        e = [(x, y) for x, y in edge if a <= x <= b]
        o.append(K.plate([*e, *[(x, -y) for x, y in reversed(e)]], "xy", FZ - .009, .018, .002, 0))
        I.cull(o[-1], (0, 0, -1))
    # seat tracks and the hinged battery hatch frame stand proud; everything flatter is painted
    for s in (1, -1):
        for x in (.60, .68):
            o.append(I.box((x, s * SY, FZ + .003), (.030, .30, .006), .002, BARE))
    m.part("Floor", o, "Fuselage", "floor", "cockpit")
    # avionics boxes under the seats
    b = []
    for s in (1, -1):
        c = V((.300, s * SY, FZ + .044))
        b.append(I.box(c, (.40, .36, .084), .008, 0, seg=2))
        for k in range(5):
            b.append(I.box(c + V((.2005, (k - 2) * .052, .006)), (.004, .038, .040), .0015, DARK))
        for e in (1, -1):
            b.append(K.pipe([c + V((.200, e * .155, -.02)), c + V((.224, e * .155, -.02)), c + V((.224, e * .155, .024)), c + V((.200, e * .155, .024))], .0045, 8, BARE))
        b += I.bolts([c + V((.201, e * .172, z)) for e in (1, -1) for z in (-.032, .032)], (1, 0, 0), .0045, .003)
        for e in (1, -1):
            b.append(I.box((.30, s * SY + e * .187, FZ + .008), (.36, .026, .005), .001, BARE)), b.append(I.box((.30, s * SY + e * .1815, FZ + .024), (.36, .004, .034), .001, BARE))
    m.part("UnderSeatBoxes", b, "Fuselage", "metal_dark", "cockpit", lod=2)
    # sill trays along both sides, carrying the wiring and the door-seal trim
    t = []
    for s in (1, -1):
        L = []
        for x in np.linspace(1.105, AX + .02, 30):
            y0, zt = min(.562 if x > BX else .600, hw(x, FZ - .01) - .012), .905
            y1 = hw(x, zt) - .012
            sec = [(y0 - .010, FZ + .002), (y0 - .006, FZ + .030), (y1 - .052, zt - .018), (y1 - .036, zt), (y1, zt), (y1 - .004, zt - .012), (y1 - .03, zt - .02), (y0 + .004, FZ + .002)]
            L.append([(x, s * y, z) for y, z in sec])
        t.append(I.cull(K.loft(L, 0), (0, s * .8, -.6), .45))
        for x in (.92, .52, .16, -.14, -.46, -.70):
            y1 = hw(x, .905) - .012
            t.append(I.box((x, s * (y1 - .050), .892), (.05, .032, .020), .003, DARK, Matrix.Rotation(-s * .7, 3, "X")))
    m.part("SillTrays", t, "Fuselage", "interior", "cockpit")
    w = []
    for s in (1, -1):
        for k, (r, d) in enumerate(((.0065, 0), (.0045, .013), (.0035, .022))):
            w.append(I.cable([(x, s * (hw(x, .905) - .070 - d), .892 - d * .62) for x in np.linspace(1.10, -.74, 9)], r, 5, SEAL, 20))
    m.part("SillWiring", w, "Fuselage", "rubber", "cockpit", lod=1)


def console(m):
    B = boards()
    t = math.radians(P_TILT)
    up, out = V((math.sin(t), 0, math.cos(t))), V((-math.cos(t), 0, math.sin(t)))
    o = V(P_ORG)
    # upper box behind the instrument panel
    f = lambda v, d: tuple((o + up * v - out * d)[i] for i in (0, 2))
    sec = [f(0, .0035), f(P_H, .0035), (1.198, f(P_H, 0)[1] - .004), (1.198, 1.150), (1.150, 1.072), (1.028, 1.072)]
    body = K.bevel(K.prism(sec, "xz", -.2285, .2285, 0), .005, 2, 30)
    # lower pedestal
    P = B["Pedestal"]
    a, b = V(P.at(0, 0, -.0035)), V(P.at(0, P.h, -.0035))
    low = K.bevel(K.prism([(.7385, FZ + .001), (.7385, a.z), (b.x, b.z), (1.150, 1.085), (1.150, FZ + .001)], "xz", -.1485, .1485, 0), .004, 2, 30)
    x = [body, low]
    for s in (1, -1):                                # side skins with stiffeners, screws, a drip rail and kick strip
        x += [I.box((.945, s * .1500, FZ + .012), (.40, .004, .022), .001, BARE)]
        x += I.bolts([(px, s * .1485, pz) for px in (.76, .86, .96, 1.06, 1.135) for pz in (.845, .955)] + [(1.02, s * .1485, 1.045), (1.12, s * .1485, 1.045)], (0, s, 0), .0040, .0026, DARK)
        x += I.bolts([(px, s * .2285, pz) for px, pz in ((1.045, 1.10), (1.17, 1.13), (1.115, 1.33), (1.185, 1.33), (1.135, 1.455), (1.185, 1.455))], (0, s, 0), .0040, .0026, DARK)
        x.append(K.plate(R([(.80, .870), (.80, .935), (.94, .935), (.94, .870)], .010), "xz", s * .1500, .004, .001, DARK))
        for k in range(5):
            x.append(I.box((.825 + k * .0225, s * .1530, .9025), (.006, .003, .046), .001, SEAL))
        x.append(I.box((1.110, s * .189, 1.066), (.080, .075, .012), .003, 0))
    m.part("Console", x, "Fuselage", "plastic", "panel")
    for n in ("Panel", "Pedestal", "PedestalAft"):
        B[n].build(m)
    hood(m), looms(m)


def hood(m):
    """Glare shield: a deep fabric-covered visor that wraps the top and sides of the panel."""
    L, rim = [], []
    st = ((1.206, .238, 1.500, 1.140), (1.150, .243, 1.508, 1.175), (1.100, .248, 1.513, 1.240), (1.050, .252, 1.517, 1.335), (1.012, .254, 1.518, 1.425))
    out_ = []
    for x, h, top, bot in st:
        c = R([(-h, bot), (-h, top), (h, top), (h, bot)], [0, .050, .050, 0], 6)
        c = [(y, z + .010 * (1 - (y / h) ** 2) * (z > top - .03)) for y, z in c]
        inner = [(y * (1 - .0055 / h) if abs(y) > h - .05 else y, z - (.0055 if z > bot + .001 else 0) * min(1, max(0, (z - top + .055) / .03))) for y, z in c]
        L.append([(x, y, z) for y, z in c] + [(x, y, z) for y, z in reversed(inner)])
        out_.append(c)
    o = [K.loft(L, 0)]
    x = st[-1][0]                                    # padded edge roll towards the crew
    o.append(K.pipe([(x - .001, y, z - .0025) for y, z in out_[-1]], .0068, 10, RUBBER))
    for s in (1, -1):
        o.append(K.pipe([(q[0], s * (q[1] - .003), q[3] + .001) for q in st], .0050, 8, RUBBER))
        o += I.bolts([(1.185, s * .2385, z) for z in (1.20, 1.31, 1.42)], (0, s, 0), .0050, .003, DARK)
    m.part("GlareShield", o, "Fuselage", "metal_dark", "panel")


def looms(m):
    """Connectors, cable bundles and air hoses on the forward side of the console, seen through the nose glass."""
    rnd = np.random.default_rng(5)
    o, w = [], []
    for i, (y, z, a, b) in enumerate(((-.115, 1.36, .17, .19), (.115, 1.36, .17, .19), (0, 1.205, .36, .085))):
        o.append(I.box((1.207, y, z), (.030, a, b), .004, 0))
        for k in range(4):
            c = V((1.222, y + a * (-.36 + .24 * k), z - b * .30))
            o += [K.cyl(c, c + V((.018, 0, 0)), .0095, seg=12, mat=BARE, bev=.002), K.cyl(c + V((.016, 0, 0)), c + V((.034, 0, 0)), .0080, seg=12, mat=DARK, bev=.002)]
            t = 1 if y > 0 or (y == 0 and k > 1) else -1
            j = rnd.uniform(-1, 1, 6) * .012
            w.append(I.cable([c + V((.030, 0, 0)), c + V((.058, j[0], -.022)), (1.262 + j[1], c.y * .7 + t * .02, c.z - .10), (1.248 + j[2], t * (.090 + .008 * k), 1.04 + j[3]), (1.190 + j[4], t * (.110 + .007 * k), .93), (1.166, t * (.112 + .008 * k), FZ + .035)], (.0042, .0055, .0036, .0048)[k], 6, (SEAL, WEB, SEAL, SEAL)[(i + k) % 4], 14))
        o += [I.box((1.222, y + a * .28, z + b * .22), (.004, a * .32, b * .22), .001, BARE)]
    for t in (-1, 1):
        for z, x in ((1.045, 1.248), (.965, 1.205)):
            o.append(I.box((x, t * .112, z), (.040, .058, .010), .004, BARE if z > 1 else SEAL, Matrix.Rotation(.5, 3, "Y")))
        o.append(I.box((1.166, t * .124, FZ + .018), (.040, .064, .034), .004, 0))
    m.part("ConsoleRear", o, "Fuselage", "metal_dark", "cockpit", lod=1), m.part("ConsoleLooms", w, "Fuselage", "rubber", "cockpit", lod=1)
    h = [I.hose([(1.205, s * .195, 1.115), (1.27, s * .200, 1.10), (1.36, s * .155, 1.16), (1.44, s * .125, 1.235), (1.50, s * .120, 1.24)], .021, 9, SEAL, .017) for s in (1, -1)]
    h += [K.cyl((1.190, s * .195, 1.120), (1.214, s * .195, 1.114), .024, seg=16, mat=BARE, bev=.002) for s in (1, -1)]
    m.part("AirHoses", h, "Fuselage", "rubber", "cockpit", lod=1)


def overhead(m):
    B = boards()["Overhead"]
    a, b = V(B.at(0, 0, -.0035)), V(B.at(0, B.h, -.0035))
    from lb_airframe import extent
    top = lambda x: 1.24 + extent(x, -.024)[1]
    z1, z0 = top(b.x) - .012, top(a.x) - .012
    o = [K.bevel(K.prism([(a.x, a.z), (b.x, b.z), (b.x - .004, min(z1, b.z + .040)), (a.x + .004, min(z0, a.z + .070))], "xz", -.1165, .1165, 0), .005, 2, 30)]
    for x in (.655, .800):                                       # hangers up to the centre post
        zt = top(x) + .002
        zb = a.z + (b.z - a.z) * (x - a.x) / (b.x - a.x) + .014      # stay above the panel's face
        if zt > zb:
            o.append(I.box((x, 0, (zt + zb) / 2), (.024, .050, zt - zb), .003, BARE))
    o += I.bolts([(x, s * .1165, z) for s in (1, -1) for x, z in ((.66, 1.950), (.80, 1.905))], (0, 1, 0), .004, .005, DARK)
    m.part("OverheadBox", o, "Fuselage", "plastic", "panel")
    B.build(m)
    # wiring along the centre post back to the bulkhead
    w = [I.cable([(.62, y, 1.975), (.50, y * .9, top(.50) - .012), (.30, y * .9, top(.30) - .014), (.14, y * 1.2, top(.14) - .02), (.06, y * 1.5, 1.93)], r, 7, SEAL, 16) for y, r in ((.030, .0045), (.040, .0035), (-.034, .005))]
    for x in (.52, .34, .18):
        w.append(I.box((x, 0, top(x) - .012), (.014, .096, .012), .003, DARK))
    m.part("OverheadLoom", w, "Fuselage", "rubber", "cockpit", lod=1)


def bulkhead(m):
    """Seat bulkhead: a pressed lower panel, side posts and the box beam that carries the rotor mast."""
    z1 = 1.965
    zs = np.linspace(FZ + .002, z1, 30)
    prof = [(hw(BX, z) - .010, z) for z in zs]
    outer = [*prof, *[(-y, z) for y, z in reversed(prof)]]
    p = K.prism(outer, "yz", BX - .011, BX + .011, 0)
    # upper openings either side of the mast box, lightening holes below
    op = R([(.205, 1.300), (.205, 1.900), (.330, 1.850), (.480, 1.690), (.575, 1.480), (.585, 1.300)], [.03, .04, .08, .12, .08, .04], 3)
    for s in (1, -1):
        p = K.boolean(p, K.prism([(s * y, z) for y, z in op], "yz", BX - .1, BX + .1, 0))
        for y, z, r in ((.300, 1.085, .070), (.470, 1.085, .052), (.360, .925, .040)):
            p = K.boolean(p, K.cyl((BX - .1, s * y, z), (BX + .1, s * y, z), r, seg=24, bev=0, mat=0))
    o = [K.bevel(p, .0015, 1, 40)]
    for s in (1, -1):
        ring = [(BX + .011, s * y, z) for y, z in op]
        o.append(K.sweep([(-.007, -.002), (.007, -.002), (.007, .005), (-.007, .005)], ring, 0, (1, 0, 0), closed=True))
        for y, z, r in ((.300, 1.085, .070), (.470, 1.085, .052), (.360, .925, .040)):       # flanged holes
            o.append(K.lathe([(r + .012, 0), (r + .001, .009), (r - .004, .009), (r - .004, -.012), (r + .001, -.012)], (BX + .010, s * y, z), (1, 0, 0), 24, 0))
        for y in (.165, .575):                         # vertical hat stiffeners below the opening
            o.append(I.box((BX + .016, s * y, 1.05), (.012, .030, .47), .004, 0))
        o.append(I.box((BX + .018, s * .37, 1.272), (.016, .42, .034), .004, 0))
        # seat guide tubes with top and bottom fittings
        for e in (1, -1):
            y = s * SY + e * .125
            o += [K.cyl((BX + .040, y, .850), (BX + .040, y, 1.550), .0125, seg=14, mat=BARE, bev=.002)]
            for z, zz in ((.855, .045), (1.255, .035), (1.535, .036)):
                o += [I.box((BX + .026, y, z), (.036, .044, zz), .005, DARK)]
            o.append(I.box((BX + .014, y, 1.46), (.014, .046 if abs(y) < .30 else .040, .40), .004, 0))
    m.part("Bulkhead", o, "Fuselage", "interior", "cockpit")
    # mast support: tapered box on the centreline with diagonal struts to the floor corners
    q = []
    box_ = [(-.150, FZ + .002), (.012, FZ + .002), (.012, 1.60), (.035, 1.97), (-.215, 1.97), (-.150, 1.60)]
    q.append(K.bevel(K.prism([(x + BX - .012, z) for x, z in box_], "xz", -.135, .135, 0), .010, 2, 30))
    for z in (1.02, 1.30, 1.58):                       # access covers in the control-tube tunnel
        q.append(I.box((BX + .0025, 0, z + .02), (.006, .190, .225 if z < 1.5 else .200), .002, 0))
        q += I.bolts([(BX + .006, y, z + .02 + e * (.100 if z < 1.5 else .088)) for y in (-.082, 0, .082) for e in (1, -1)], (1, 0, 0), .0040, .0026, DARK)
        q.append(I.box((BX - .1635, 0, z + .02), (.006, .190, .210), .002, 0))
        q += I.bolts([(BX - .1665, y, z + .02 + e * .092) for y in (-.082, 0, .082) for e in (1, -1)], (-1, 0, 0), .0040, .0026, DARK)
    for s in (1, -1):                                  # forged struts spreading the mast load, with clevis ends
        a, b = V((BX - .115, s * .120, 1.90)), V((BX - .055, s * .555, 1.215))
        q += [K.cyl(a.lerp(b, .05), a.lerp(b, .95), .019, seg=16, mat=0, bev=.003), K.cyl(a.lerp(b, .02), a.lerp(b, .11), .025, .021, seg=16, mat=BARE), K.cyl(a.lerp(b, .98), a.lerp(b, .89), .025, .021, seg=16, mat=BARE)]
        q += [I.box(b + V((.012, s * .004, -.018)), (.060, .050, .090), .006, 0), K.cyl(b - V((.040, 0, 0)), b + V((.045, 0, 0)), .009, seg=10, mat=BARE, bev=.002), I.box(a + V((0, -s * .004, .015)), (.060, .050, .070), .006, 0), K.cyl(a - V((.040, 0, 0)), a + V((.040, 0, 0)), .009, seg=10, mat=BARE, bev=.002)]
        a, b = V((BX - .165, s * .118, 1.60)), V((BX - .060, s * .545, .860))
        q += [K.cyl(a.lerp(b, .04), a.lerp(b, .96), .013, seg=12, mat=0, bev=.003), I.box(b, (.050, .040, .060), .005, 0), I.box(a, (.040, .040, .060), .005, 0)]
    q += [I.box((BX - .10, 0, 1.952), (.235, .330, .022), .005, 0), *I.bolts([(BX - .10 + x, y, 1.941) for x in (-.09, .09) for y in (-.145, -.05, .05, .145)], (0, 0, -1), .007, .006)]
    m.part("MastSupport", q, "Fuselage", "interior", "cockpit")


def cabin(m):
    """Rear cabin: quilted aft wall, bench, tie-downs, ammunition space."""
    # firewall blanket: a quilt following the shell outline, buttoned on a diamond pattern
    x0, hy, hz, zc = AX + .010, .575, .505, 1.330
    n, k = 38, 34
    v, idx = [], {}
    for j in range(k + 1):
        for i in range(n + 1):
            y, z = -hy + 2 * hy * i / n, zc - hz + 2 * hz * j / k
            lim = hw(AX + .02, z) - .010
            y = max(-lim, min(lim, y))
            a, b = ((y + z) / .088) % 1, ((y - z) / .088) % 1
            d = min(min(a, 1 - a), min(b, 1 - b)) * .088
            e = min(1, max(0, (lim - abs(y)) / .03), max(0, (zc + hz - z) / .03), max(0, (z - zc + hz) / .03))
            v.append((x0 + .003 + .013 * e * (1 - math.exp(-(d / .012) ** 1.3)), y, z)), idx.setdefault((i, j), len(v) - 1)
    f = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(k) for i in range(n)]
    q = I.Mesh()
    q.add(v, f, 0)
    m.part("QuiltAft", [q.obj()], "Fuselage", "liner", "cockpit", sharp=60)
    o = []
    for s in (1, -1):                                  # retaining strips and turn buttons along the wall
        pts = [(x0 + .010, s * (hw(AX + .02, z) - .014), z) for z in np.linspace(.90, 1.80, 14)]
        o.append(K.sweep([(-.009, -.002), (.009, -.002), (.009, .003), (-.009, .003)], pts, 0, (1, 0, 0)))
    o += [I.box((x0 + .016, 0, zc - hz + .006), (.012, 2 * (hw(AX + .02, .835) - .02), .022), .003, 0)]
    o += [K.lathe([(.011, -.016), (.011, .001), (.009, .004), (0, .006)], (x0 + .004, i * .176 - .088 * (j % 2), .968 + j * .088), (1, 0, 0), 8, BARE) for j in range(9) for i in range(-3, 4) if (i, j) != (0, 8) and abs(i * .176 - .088 * (j % 2)) < hw(AX + .02, .968 + j * .088) - .04]
    # floor tie-down rings in dished pans
    for x, y in ((-.115, .26), (-.115, -.26), (-.52, .26), (-.52, -.26), (-.32, .49), (-.32, -.49)):
        o.append(K.lathe([(0, .0006), (.022, .0006), (.030, .0030), (.036, .0030), (.036, 0)], (x, y, FZ), (0, 0, 1), 14, BARE))
        o.append(K.cyl((x, y - .016, FZ + .006), (x, y + .016, FZ + .006), .0042, seg=8, mat=DARK, bev=.001))
        o.append(K.pipe([V((x + .017 + .015 * math.cos(a), y + .015 * math.sin(a), FZ + .007 + .003 * math.cos(a))) for a in np.linspace(math.pi * 1.0, math.pi * 2.93, 10)], .0032, 5, BARE))
    m.part("CabinFittings", o, "Fuselage", "metal_dark", "cockpit", lod=1)
    # ammunition space: two rails, a stop angle and a cargo strap with ratchet lying ready
    r = []
    for y in (.155, -.155):
        r += [I.box((-.32, y, FZ + .006), (.44, .030, .012), .003, 0), I.box((-.32, y + math.copysign(.0125, y), FZ + .022), (.44, .005, .034), .0015, 0)]
        r += I.bolts([(x, y - math.copysign(.004, y), FZ + .012) for x in (-.50, -.38, -.26, -.14)], (0, 0, 1), .005, .003)
    r.append(I.box((-.535, 0, FZ + .016), (.006, .300, .030), .002, 0))
    m.part("AmmoRails", r, "Fuselage", "metal_dark", "cockpit", lod=2)
    st = [I.ribbon([(-.13, .155, FZ + .040), (-.14, .08, FZ + .052), (-.19, .02, FZ + .006), (-.25, -.05, FZ + .006), (-.24, -.10, FZ + .014), (-.20, -.155, FZ + .042)], [(0, 0, 1)] * 6, .038, .0022, 0, 26, .004, 1.0)]
    b = I.Mesh()
    I.adjuster(b, (-.215, -.010, FZ + .006), (0, 0, 1), (-.65, -.75, 0), .038)
    m.part("CargoStrap", [*st, b.obj()], "Fuselage", "webbing", "cockpit", lod=1)
    bench(m)


def bench(m):
    """Folding bench for two: sling seat on a tube frame, hinged at the aft wall."""
    x0, x1, z, w = AX + .055, AX + .425, 1.085, .505
    o = []
    for x in (x0, x1):
        o.append(K.cyl((x, -w, z), (x, w, z), .0135, seg=14, mat=0, bev=.003))
    for y in (-w + .02, 0, w - .02):
        o.append(K.cyl((x0, y, z), (x1, y, z), .011, seg=12, mat=0, bev=.002))
    for s in (1, -1):
        o.append(K.pipe([(x1 - .01, s * (w - .06), z - .004), (x1 + .012, s * (w - .055), FZ + .06), (x1 + .010, s * (w - .055), FZ + .008)], .0105, 12, 0))
        o.append(K.cyl((x1 + .010, s * (w - .055), FZ + .0005), (x1 + .010, s * (w - .055), FZ + .010), .022, seg=16, mat=DARK, bev=.003))
        o.append(K.cyl((x1 + .006, s * (w - .058), z - .11), (x0 + .02, s * (w - .058), z - .012), .0065, seg=10, mat=BARE, bev=.001))      # folding brace
        for y in (.12, w - .05):
            o += [I.box((AX + .035, s * y, z), (.036, .036, .050), .005, DARK), K.cyl((x0, s * y - .024, z), (x0, s * y + .024, z), .018, seg=14, mat=DARK, bev=.002)]
        o.append(I.box((x1 + .004, s * (w - .060), z - .11), (.022, .022, .030), .004, DARK))
    for s in (1, -1):
        o += [K.pipe([(AX + .048, s * .055, 1.13), (AX + .048, s * .055, 1.565), (AX + .048, s * .085, 1.595), (AX + .048, s * .375, 1.595), (AX + .048, s * .405, 1.565), (AX + .048, s * .405, 1.13)], .0095, 10, 0)]
        o += [I.box((AX + .040, s * y, 1.13), (.034, .030, .030), .004, DARK) for y in (.055, .405)]
    m.part("BenchFrame", o, "Fuselage", "metal_dark", "cockpit", module="Bench_Rear")
    c = []
    for s in (1, -1):
        yc = s * .248
        c += I.cushion(.468, .372, .052, lambda u, v, h, yc=yc: (AX + .240 - v, yc + u if True else 0, z + .012 + h - .012 * math.exp(-(v / .10) ** 2 - (u / .12) ** 2)), (.33, .66), (.5,), .008, .022, .006, .05, 0, .0026)
        c += I.cushion(.318, .420, .030, lambda u, v, h, s=s: (AX + .056 + h - .010 * (1 - (v / .21) ** 2), s * .230 - u, 1.370 + v), (.25, .5, .75), (), .006, .020, .005, .05, 0, .0024)
    m.part("BenchCushions", c, "Fuselage", "cushion", "cockpit", module="Bench_Rear", sharp=60)
    b, w_ = I.Mesh(), []
    for s in (1, -1):
        c0 = V((AX + .270, s * .250, z + .075))
        for e in (1, -1):
            w_.append(I.ribbon([(AX + .070, s * .248 + e * .225, z + .010), (AX + .110, s * .248 + e * .205, z + .076), (AX + .200, s * .248 + e * .130, z + .078), tuple(c0 + V((.004 * e, e * .035, 0)))], [(.3, e * .9, .4), (-.2, e * .4, .9), (0, 0, 1), (0, 0, 1)], .046, .0022, 0, 18, .003, s + e))
        M = I.basis_at(c0 + V((0, 0, .001)), (0, 0, 1), (1, 0, 0))
        b.raised(I.rrect(.075, .052, .008, 2), [(0, 0), (0, .010), (.002, .013)], BARE, M), b.raised(I.rrect(.046, .040, .005, 2), [(0, .013), (.001, .018)], DARK, M)
    m.part("BenchBelts", [*w_, b.obj()], "Fuselage", "webbing", "cockpit", module="Bench_Rear", lod=1)


def lowered(objs, dx=0.0):
    """The shared seat is drawn with its cushion top at 1.08; bring it to this aircraft's seat height."""
    T = Matrix.Translation((dx, 0, SZ - 1.08))
    return [q for o in objs for q in (lowered(o, dx) if isinstance(o, (list, tuple)) else [K.transform(o, T)])]


def seat(m, s):
    n = "Seat_Pilot" if s < 0 else "Seat_Copilot"
    y0 = s * SY
    part = lambda nm, objs, mat, **k: m.part(n + "_" + nm, objs, "Fuselage", mat, k.pop("set", "cockpit"), module=n, **k)
    out = [(.075, .990), (.500, .990), (.530, 1.045), (.500, 1.095), (.330, 1.130), (.250, 1.300), (.225, 1.470), (.155, 1.540), (.085, 1.520)]
    inn = [(.085, .990), (.470, .990), (.500, 1.040), (.470, 1.085), (.300, 1.110), (.200, 1.150), (.105, 1.155)]
    part("Shell", lowered(I.seat_shell(s, y0, out, inn), .012), "metal_dark")
    # frame: sliders on the guide tubes, side tubes, energy-absorbing struts, adjusting lever
    f, legs = [], []
    for e in (1, -1):
        y = y0 + e * .125
        for z in (1.02, 1.500):
            f += [K.cyl((BX + .040, y, z - .030), (BX + .040, y, z + .030), .021, seg=16, mat=DARK, bev=.003), I.box((BX + .066, y, z), (.040, .026, .040), .004, DARK)]
        f += [K.pipe([(BX + .070, y, 1.02), (.150, y, .975), (.520, y, .982), (.545, y, .995)], .0125, 12, 0)]
        legs += [K.cyl((.520, y, SZ - .096), (.612, y, FZ + .024), .0105, seg=12, mat=0, bev=.002), I.box((.614, y, FZ + .015), (.040, .030, .022), .004, DARK), K.cyl((.614, y - .020, FZ + .022), (.614, y + .020, FZ + .022), .005, seg=8, mat=BARE, bev=.001)]
        a, b = V((BX + .072, y + e * .028, 1.470)), V((.245, y + e * .028, .990))      # crash strut: cylinder, polished rod, end fittings
        f += [K.cyl(a, a.lerp(b, .58), .0145, seg=14, mat=0, bev=.003), K.cyl(a.lerp(b, .56), b, .0085, seg=12, mat=BARE, bev=.001), K.cyl(a.lerp(b, .54), a.lerp(b, .59), .0175, seg=14, mat=DARK, bev=.003)]
        f += [K.cyl(q - V((0, .034 * (e > 0) + .008, 0)), q + V((0, .034 * (e < 0) + .008, 0)), .008, seg=10, mat=BARE, bev=.001) for q in (a, b)]
    f += [K.cyl((.150, y0 - .125, .975), (.150, y0 + .125, .975), .010, seg=12, mat=0, bev=.002), K.cyl((.500, y0 - .125, .982), (.500, y0 + .125, .982), .010, seg=12, mat=0, bev=.002)]
    f += [K.pipe([(.36, y0 - s * .150, .982), (.44, y0 - s * .165, .978), (.525, y0 - s * .170, .978)], .0055, 8, BARE), K.cyl((.505, y0 - s * .170, .978), (.548, y0 - s * .170, .978), .0085, seg=10, mat=RUBBER, bev=.003)]
    f += [I.box((BX + .062, y0, 1.560), (.040, .085, .060), .008, DARK), K.cyl((BX + .062, y0 - .050, 1.560), (BX + .062, y0 + .050, 1.560), .022, seg=16, mat=DARK, bev=.003)]      # inertia reel
    part("Frame", [*lowered(f), *legs], "metal_dark", lod=2)
    part("Cushions", lowered(I.seat_cushions(y0), .012), "cushion", sharp=60)
    part("Harness", lowered(I.harness(s, y0, (.318, .012) if s < 0 else (.292, -.006), s), .012), "webbing", lod=1, sharp=50)


def cyclic(m, s, sfx):
    y = s * SY
    B = "Control_Cyclic" + sfx
    top = V((CYC_X - .014, y, 1.168))
    path = K.spline([(CYC_X, y, CYC_Z - .012), (CYC_X + .012, y, .94), (CYC_X + .016, y, 1.05), (CYC_X, y, 1.13), tuple(top)], 18)
    o = [K.pipe(path, .0115, 12, 0), I.stick_grip(top, (-.10, 0, 1), (1, 0, .10), .92, thumb=1)]
    o += [K.cyl((CYC_X - .001, y, CYC_Z + .055), (CYC_X + .006, y, CYC_Z + .085), .0165, seg=12, mat=BARE, bev=.003), K.ellipsoid((CYC_X, y, CYC_Z), (.020, .020, .020), 14, DARK)]
    w = I.cable([top + V((.015, .010, .002)), top + V((.030, .012, -.02)), (CYC_X + .034, y + .012, 1.06), (CYC_X + .030, y + .008, .97), (CYC_X + .018, y + .012, .905)], .0032, 7, SEAL, 18)
    for z in (1.085, .985):
        q = min(path, key=lambda p: abs(p.z - z))
        o.append(K.cyl(q - V((0, 0, .004)), q + V((0, 0, .004)), .0148, seg=12, mat=SEAL, bev=.001))
        o.append(I.box(q + V((.016, .009, 0)), (.014, .008, .007), .002, SEAL))
    m.part("Cyclic" + sfx, [*o, w], B, "metal_dark", "panel")
    # gimbal housing and boot stay with the floor
    b = [I.box((CYC_X, y, FZ + .008), (.150, .130, .016), .004, 0), I.boot((CYC_X, y, FZ + .016), (0, 0, 1), .050, .017, .082, 5, 20)]
    b += I.bolts([(CYC_X + a * .064, y + e * .054, FZ + .016) for a in (1, -1) for e in (1, -1)], (0, 0, 1), .005, .003)
    m.part("CyclicBoot" + sfx, b, "Fuselage", "metal_dark", "cockpit", lod=2)


def collective(m, s, sfx):
    x, y, z = COL[s]
    B = "Control_Collective" + sfx
    d = V((.955, 0, .297)).normalized()
    p = V((x, y, z))
    at = lambda q: p + d * q
    hb = .030 if s < 0 else .017
    g = I.Mesh()
    I.twist_grip(g, at(.300), at(.408), .0165)
    up = V((-d.z, 0, d.x))
    T = I.handle_box(g, at(.446), d, up, .052, .070, .036)
    A = lambda u, v: T @ I.tilt(u, v, 0)
    if True:
        g.turn([(.0062, 0), (.0062, .003), (.0030, .0036), (.0030, .0072), (.0052, .0080), (.0052, .0098), (.0032, .0104)], 12, SEAL, A(-.012, .018))
        g.turn([(.0052, 0), (.0052, .004), (.0042, .0048)], 12, REDPAINT if s < 0 else SEAL, A(.012, .020))
        for k, (u, v) in enumerate(((-.014, -.004), (.014, -.002), (0, -.020))):
            g.turn([(.0048, 0), (.0048, .0016), (.0030, .0020), (.0030, .0044)], 6, BARE, A(u, v))
            g.turn([(.0013, 0), (.0022, .011), (.0013, .013)], 7, BARE, A(u, v) @ I.tilt(0, 0, .003, (17, -17, 17)[k]))
        g.raised(I.rrect(.007, .0016, .0004, 1, 0, .006), [(0, 0), (0, .0004)], BARE, A(0, 0))
    o = [K.cyl(p, at(.302), .0115, seg=14, mat=0, bev=.002), K.cyl(at(.404), at(.420), .0135, seg=14, mat=BARE, bev=.002), g.obj(), K.cyl(p - V((0, hb, 0)), p + V((0, hb, 0)), .022, seg=18, mat=DARK, bev=.003), K.cyl(at(.085), at(.115), .0195, seg=16, mat=DARK, bev=.003), K.cyl(at(.24), at(.262), .0165, seg=14, mat=SEAL, bev=.002)]
    o.append(K.cyl(at(.10) - V((0, .021, 0)), at(.10) + V((0, .024, 0)), .0060, seg=10, mat=BARE, bev=.001))
    o.append(K.cyl(at(.10) + V((0, .019, 0)), at(.10) + V((0, .032, 0)), .0135, seg=12, mat=SEAL, bev=.003))                # friction knob
    o.append(I.cable([at(.424) + V((0, .015, -.016)), at(.36) + V((0, .024, -.018)), at(.22) + V((0, .020, -.016)), at(.12) + V((0, .022, -.012)), at(.03) + V((0, .016, .012))], .0036, 7, SEAL, 16))
    m.part("Collective" + sfx, o, B, "metal_dark", "panel")
    # fixed bracket and stop quadrant
    h = z - FZ
    q = [I.box((x, y + e * (hb + .009), FZ + h * .60), (.060, .010, h * 1.12), .003, 0) for e in (1, -1)] + [I.box((x, y, FZ + .006), (.090, 2 * hb + .050, .012), .003, 0), K.cyl(p - V((0, hb + .020, 0)), p + V((0, hb + .018, 0)), .0085, seg=12, mat=BARE, bev=.002)]
    q += I.bolts([(x + a * .036, y + e * .030, FZ + .012) for a in (1, -1) for e in (1, -1)], (0, 0, 1), .005, .003)
    m.part("CollectiveMount" + sfx, q, "Fuselage", "metal_dark", "cockpit", lod=2)


def pedals(m, s, sfx):
    for side, e in (("Left", 1), ("Right", -1)):
        y = pedal_y(s, e)
        g = I.Mesh()
        o = I.pedal(g, (PED[0] - .022, y, .962), (PED[0], y, PED[3]), .086, .108, 34)
        m.part(f"Pedal_{side}{sfx}", [g.obj(), *o], f"Pedal_{side}{sfx}", "metal_bare", "cockpit", lod=2)
    y = s * SY
    ym = min(.148, hw(PED[0], PED[3]) - abs(y) - .006)
    f = [K.cyl((PED[0], y - s * .135, PED[3]), (PED[0], y + s * ym, PED[3]), .0095, seg=12, mat=BARE, bev=.002)]
    for k in (-s * .125, 0, s * (ym - .012)):
        f += [I.box((PED[0], y + k, FZ + .024), (.044, .014, .062), .004, 0), I.box((PED[0], y + k, FZ + .003), (.080, .030, .007), .002, 0), *I.bolts([(PED[0] + a * .030, y + k, FZ + .006) for a in (1, -1)], (0, 0, 1), .0045, .003)]
    f += [K.cyl((PED[0] + .010, y, FZ + .030), (PED[0] - .150, s * .165, FZ + .022), .0065, seg=10, mat=BARE, bev=.001)]             # push-pull tube into the pedestal
    m.part("PedalFrame" + sfx, f, "Fuselage", "metal_dark", "cockpit", lod=1)


def compass_board():
    from lb_airframe import extent
    cx = 1.085
    cz = 1.24 + extent(cx, -.024)[1] - .062
    b = I.Board("Compass", (cx - .036, 0, cz - .028), (0, -1, 0), (0, 0, 1), .060, .056)
    I.compass(b)
    return b, (cx, 0, cz)


def fittings(m):
    """Compass, extinguisher, lights, first-aid kit, map case, cords, checklist."""
    from lb_airframe import extent
    zt = lambda x: 1.24 + extent(x, -.024)[1]
    # magnetic compass on the windscreen centre post
    b, (cx, _, cz) = compass_board()
    c = V((cx, 0, cz))
    more = [K.pipe([c + V((.012, 0, .024)), c + V((.020, 0, .050)), (cx + .012, 0, zt(cx + .012) + .001)], .0060, 10, DARK), I.box((cx + .010, 0, zt(cx + .010) - .004), (.040, .036, .008), .002, DARK, Matrix.Rotation(.75, 3, "Y"))]
    b.build(m, more=more, lod=2)
    # fire extinguisher on the front of the console, where it is seen through the nose glass
    e = V((-.055, .420, FZ + .245))
    # on the aft side of the seat bulkhead, left: clear of feet, reachable from both doors
    b0 = e - V((0, 0, .165))
    m.part("Extinguisher", I.extinguisher(b0), "Fuselage", "red", "cockpit", lod=2)
    m.part("ExtinguisherBracket", I.extinguisher_bracket(b0, .058), "Fuselage", "metal_dark", "cockpit", lod=1)
    # first-aid pouch on the right-hand aft side of the bulkhead
    k = V((BX - .058, -.400, 1.125))
    f = [K.superbox(k, (.085, .235, .165), 7, 0, seg=32), I.ribbon([k + V((.02, -.05, .083)), k + V((-.034, -.05, .084)), k + V((-.046, -.05, .02)), k + V((-.045, -.05, -.05))], [(0, 0, 1), (-.5, 0, .9), (-1, 0, 0), (-1, 0, 0)], .025, .002, WEB, 12), I.ribbon([k + V((.02, .05, .083)), k + V((-.034, .05, .084)), k + V((-.046, .05, .02)), k + V((-.045, .05, -.05))], [(0, 0, 1), (-.5, 0, .9), (-1, 0, 0), (-1, 0, 0)], .025, .002, WEB, 12)]
    m.part("FirstAidPouch", f, "Fuselage", "tarp", "cockpit", lod=1)
    # map case with checklists between the pedestal and the pilot's seat
    q = [I.box((.700, s * .075, FZ + .096), (.052, .125, .155), .004, 0) for s in (1,)] + [I.box((.676, .075, FZ + .100), (.003, .110, .090), .001, DARK)]
    m.part("MapCase", q, "Fuselage", "metal_dark", "cockpit", lod=2)
    pg = [I.box((.700 + dx, .075 + dy, FZ + .178 + dz), (.006, w, .080), .001, 0, Matrix.Rotation(r, 3, "X")) for dx, dy, dz, w, r in ((-.014, -.004, .006, .100, .03), (-.003, .006, -.002, .106, -.02), (.009, -.002, .012, .096, .05))]
    m.part("Checklists", pg, "Fuselage", "white", "cockpit", lod=1)
    # gooseneck map light on the mast box, headset cords with plugs
    l = [I.box((BX + .014, -.085, 1.755), (.012, .040, .050), .003, DARK), K.pipe(K.spline([(BX + .016, -.085, 1.765), (.060, -.082, 1.800), (.120, -.080, 1.835), (.185, -.082, 1.825)], 16), .0048, 8, BARE), K.cyl((.180, -.082, 1.828), (.228, -.086, 1.806), .0115, .0140, seg=14, mat=0, bev=.003), K.cyl((.2275, -.086, 1.8062), (.2300, -.0862, 1.8050), .0110, seg=14, mat=WHITE, bev=.0008)]
    m.part("MapLight", l, "Fuselage", "metal_dark", "cockpit", lod=1)
    h = []
    for s in (1, -1):
        a = V((BX + .012, s * .178, 1.620))
        h += [I.box(a, (.020, .040, .055), .004, 0), K.cyl(a + V((.008, 0, -.008)), a + V((.026, 0, -.008)), .0085, seg=12, mat=BARE, bev=.002), K.cyl(a + V((.022, 0, -.008)), a + V((.056, 0, -.012)), .0065, seg=10, mat=SEAL, bev=.002)]
        h.append(I.coil([a + V((.054, 0, -.012)), a + V((.070, s * .004, -.080)), a + V((.050, s * .008, -.190)), a + V((.034, -s * .008, -.120)), a + V((.028, -s * .014, -.020))], .0021, .0060, 18, SEAL, 4, 6))
        h.append(K.pipe([a + V((.012, -s * .014, -.012)), a + V((.030, -s * .014, -.014)), a + V((.030, -s * .014, -.026))], .0026, 6, BARE))
    m.part("IntercomCords", h, "Fuselage", "plastic", "cockpit", lod=0)
    # dome light, grab handles on the door posts, vent ball outlets
    g = [K.lathe([(0, 0), (.040, 0), (.044, .004), (.040, .014), (.030, .018), (.028, .010), (0, .010)], (-.40, 0, zt(-.40) - .004), (0, 0, -1), 24, 0), K.lathe([(0, .008), (.0285, .008), (.022, .017), (0, .020)], (-.40, 0, zt(-.40) - .004), (0, 0, -1), 20, WHITE)]
    for s in (1, -1):
        y = hw(BX, 1.40) - .022
        g.append(K.pipe([(BX + .010, s * y, 1.32), (BX + .050, s * (y - .008), 1.34), (BX + .054, s * (y - .014), 1.42), (BX + .050, s * (y - .014), 1.50), (BX + .010, s * (hw(BX, 1.52) - .022), 1.52)], .0085, 10, 0))
    m.part("CabinTrim", g, "Fuselage", "metal_dark", "cockpit", lod=1)


# ================================================================ paint
def paint(c):
    if c.set == "panel":
        for b in [*boards().values(), compass_board()[0]]:
            b.paint(c)
        look(c)
        return
    if c.set != "cockpit":
        return
    P = c.P
    # floor: rib lines, non-skid pads, tie-down legends
    i = c.at("Floor", mat="floor", where=lambda P, N: N[:, 2] > .7)
    c.plane(i, "y", [-.30, .30], rivets=.045), c.plane(i, "x", [.62, -.42], rivets=.045)
    c.outline(i, [(.62, -.14), (.62, .14), (.14, .14), (.14, -.14)], "top", rivets=.05)
    if len(i):
        q = P[i]
        for s in (1, -1):
            for x0, x1, y0, y1 in ((.74, 1.12, .18, .52), (-.74, -.60, .06, .50), (-.06, -.10, .2, .2)):
                w = (q[:, 0] > x0) & (q[:, 0] < x1) & (s * q[:, 1] > y0) & (s * q[:, 1] < y1)
                j = i[w]
                g = fbm(P[j], 420, 2, 71)
                c.blend(j, lin("20211f"), .93, .92, 0)
                c.h[j] += .0005 * smooth(.45, .75, g)
        c.text(i, ["AMMO BOX", "7.62 MM"], (-.32, 0), .030, view="top", colour=WHITE_INK, alpha=.8)
        c.text(i, ["NO STEP"], (.66, 0), .014, view="top", colour=YELLOW_INK)
        for s in (1, -1):
            c.text(i, ["TIE DOWN 500 LB"], (-.165, s * .26), .010, view="top", colour=YELLOW_INK)
    # inside of the shell and doors: sheet-metal frames, rivets, warning labels
    i = c.at("Shell_inner")
    c.blend(i, lin("50534f"), .8)
    c.plane(i, "x", [-.70, -.42, -.10, .08, .30], rivets=.030), c.plane(i, "z", [.98, 1.90], rivets=.034, seam=False), c.plane(i, "y", [-.20, .20], rivets=.034, seam=False)
    i = c.at("Door_*_inner")
    c.blend(i, lin("50534f"), .8)
    c.outline(i, [(.20, .97), (.86, .97), (.86, 1.005), (.20, 1.005)], rivets=.03), c.plane(i, "z", [1.00], rivets=.034, seam=False)
    for s, v in ((1, "right"), (-1, "left")):
        k = i[P[i, 1] * s > 0]
        c.text(k, ["PULL TO LATCH"], (.42, .982), .010, view=v, colour=YELLOW_INK), c.text(k, ["EMERGENCY EXIT", "LIFT HANDLE - PUSH OUT"], (-.35, 1.10), .011, view=v, colour=YELLOW_INK)
    # bulkhead lettering and rivets
    i = c.at("Bulkhead", mat="interior", where=lambda P, N: np.abs(N[:, 0]) > .8)
    c.plane(i, "z", [1.235], rivets=.032), c.plane(i, "y", [-.60, -.145, .145, .60], rivets=.032, seam=False)
    i = c.at("MastSupport", mat="interior")
    c.plane(i, "y", [-.118, .118], rivets=.030, seam=False), c.plane(i, "z", [.84, 1.74, 1.93], rivets=.030, seam=False)
    f = c.at("MastSupport", mat="interior", where=lambda P, N: N[:, 0] < -.8)
    c.text(f, ["CONTROL TUBES", "KEEP CLEAR"], (0, 1.32), .017, view="aft", colour=lin("a3271a"), alpha=.9)
    f = c.at("MastSupport", mat="interior", where=lambda P, N: N[:, 0] > .8)
    c.text(f, ["CONTROL ACCESS", "TORQUE 25 IN-LB"], (0, 1.600), .0095, view="fwd", colour=BLACK)
    # placards
    i = c.at("UnderSeatBoxes", mat="metal_dark", where=lambda P, N: N[:, 0] > .8)
    c.text(i, ["BATTERY 24 V"], (.33, FZ + .100), .012, view="fwd", colour=WHITE_INK), c.text(i, ["RADIO RACK"], (-.33, FZ + .100), .012, view="fwd", colour=WHITE_INK)
    i = c.at("Extinguisher", mat="red")
    c.text(i, ["FIRE", "EXTINGUISHER"], (.420, FZ + .235), .011, view="aft", colour=WHITE_INK), c.text(i, ["HALON 1301", "PULL PIN AIM", "SQUEEZE"], (.420, FZ + .175), .006, view="aft", colour=WHITE_INK)
    i = c.at("FirstAidPouch", mat="tarp", where=lambda P, N: N[:, 0] < -.5)
    c.image(i, I.cross(), (-.400, 1.140), (.070, .070), "aft", lin("8e1d14"))
    c.text(i, ["FIRST AID"], (-.400, 1.080), .013, view="aft", colour=BLACK)
    i = c.at("Checklists", mat="white")
    c.blend(i, lin("c9c4ae"), .8), c.blend(c.at("Checklists", where=lambda P, N: P[:, 2] > FZ + .205), lin("a8241a"), .85)
    i = c.at("MapCase", where=lambda P, N: N[:, 0] < -.8)
    c.text(i, ["CHECKLISTS"], (.075, FZ + .050), .010, view="aft", colour=WHITE_INK)
    # seats: armour plates darker than the frame, stencil on the outboard side
    i = c.at("Seat_*_Shell", mat="metal_dark")
    c.blend(i, lin("3b3d3b"), .75, .60)
    for s, v in ((1, "left"), (-1, "right")):
        c.text(i[c.P[i, 1] * s > 0], ["ARMOR", "DO NOT DRILL"], (.300, 1.055), .010, view=v, colour=WHITE_INK)
    i = c.at("Seat_*_Cushions", "BenchCushions", mat=["cushion", "seal"])
    c.blend(i, lin("34362f"), .75)
    seams(c)



def seams(c):
    """Stitching: a dashed light thread either side of each seam groove."""


def look(c):
    """Console, hood and control finishes in the panel set."""
    P = c.P
    # hood fabric, boots
    i = c.at("GlareShield", mat="metal_dark")
    c.blend(i, lin("1b1c1c"), .9, .93)
    if len(i):
        c.h[i] += .0004 * fbm(P[i], 700, 2, 77)
    i = c.at("Console", mat="plastic")
    c.blend(i, lin("26282a"), .85, .62)


def late(c):
    P, N = c.P, c.N
    if c.set == "panel":
        i = c.at("Console", where=lambda P, N: (P[:, 2] < 1.02) & (np.abs(N[:, 1]) > .8))
        c.blend(i, lin("7c7a73"), .5 * smooth(.60, .74, fbm(P[i], (9, 30, 26), 4, 85)) * smooth(1.04, .84, P[i, 2]), .6)
        i = c.at("Cyclic*", "Collective*", mat=["metal_dark", "plastic"], where=lambda P, N: P[:, 2] > 1.0)
        c.blend(i, lin("55544f"), .35 * smooth(.5, .7, fbm(P[i], 60, 3, 88)), .34)
    if c.set != "cockpit":
        return
    # boots drag dirt in through the doors, wear the pedals and scuff the panels nearby
    i = c.at("Floor", mat="floor")
    for s in (1, -1):
        c.footwear(i, [(.60, s * .54), (.80, s * .34), (1.08, s * .33)], .16, .55), c.footwear(i, [(-.36, s * .58), (-.36, s * .30)], .18, .55)
    for s in (1, -1):
        j = c.at("Floor", "SillTrays", where=lambda P, N: (np.hypot((P[:, 0] - .55) / 1.6, P[:, 1] - s * .56) < .20))
        if len(j):
            c.blend(j, DUST, .42 * smooth(.35, .75, fbm(P[j], 16, 4, 81)) * np.clip(N[j, 2] + .3, 0, 1), .9)
        k = c.at("SillTrays", where=lambda P, N: (np.abs(P[:, 0] - .52) < .38) & (s * P[:, 1] > .3) & (P[:, 2] > .86))
        c.blend(k, lin("a5a49d"), .65 * smooth(.50, .68, fbm(P[k], (18, 40, 40), 4, 82)), .42, .8)
    i = c.at("Pedal_*", mat="metal_bare")
    c.blend(i, lin("262625"), .75 * smooth(.60, .42, fbm(P[i], 34, 3, 83)), .6, .1)
    c.blend(i, DUST, .35 * smooth(.45, .75, fbm(P[i], 20, 4, 84)), .85, 0)
    # cushions fade where men sit and grey along the edges
    i = c.at("Seat_*_Cushions", mat="cushion")
    if len(i):
        d = np.minimum(np.hypot((P[i, 0] - .32) / 1.2, np.abs(P[i, 1]) - SY), np.hypot((P[i, 2] - SZ - .28) / 1.5, np.abs(P[i, 1]) - SY))
        c.blend(i, lin("66675c"), .42 * smooth(.20, .02, d) * smooth(.25, .7, fbm(P[i], 9, 4, 86)), .95)
        c.blend(i, lin("8a7c66"), .16 * smooth(.60, .76, fbm(P[i], 14, 4, 87)))



# ================================================================ views
E, F_ = D.EYE_PILOT, D.EYE_COPILOT
_h = {"ground": True, "exposure": 2.3}
VIEWS = {
    "ck_pilot": (E, (1.15, -.13, 1.34), 24, None, _h), "ck_ahead": (E, (3.2, -.30, 1.62), 24, None, _h), "ck_copilot": (F_, (1.10, .10, 1.25), 24, None, _h),
    "ck_panel": ((.62, -.03, 1.52), (1.05, 0, 1.29), 32, None, _h), "ck_ped": ((.60, -.04, 1.42), (.87, 0, 1.05), 32, None, _h), "ck_gauges": ((.74, -.09, 1.33), (1.02, -.09, 1.17), 40, None, _h),
    "ck_seat": ((1.02, -.62, 1.62), (.25, -.30, 1.18), 30, None, {**_h, "hide": ["Door_", "Glass_", "Shell", "Nose"]}), "ck_seat2": ((.95, .02, 1.70), (.22, .34, 1.20), 30, None, _h),
    "ck_over": ((.42, -.20, 1.70), (.72, 0, 1.91), 28, None, _h), "ck_side": ((.25, 3.2, 1.35), (.25, 0, 1.35), 50, 2.4, {**_h, "hide": ["Door_", "Shell"]}),
    "ck_side_r": ((.45, -2.2, 1.45), (.30, 0, 1.25), 45, None, {**_h, "hide": ["Door_"]}), "ck_rear": ((-.10, -1.55, 1.55), (-.40, .1, 1.22), 30, None, {**_h, "hide": ["Door_"]}),
    "ck_aft": ((-.10, .34, 1.62), (-.66, -.08, 1.08), 18, None, _h), "ck_bulk": ((-.74, .30, 1.62), (.02, -.05, 1.25), 18, None, _h),
    "ck_nose": ((2.30, .60, 1.55), (1.15, 0, 1.18), 40, None, _h), "ck_top": ((.25, 0, 4.5), (.25, 0, 1), 50, 2.3, {**_h, "hide": ["Shell", "Glass", "Glazing", "Mast", "Rotor", "Blade", "Hub", "Overhead", "Intake"]}),
    "ck_feet": ((.62, -.33, 1.42), (1.15, -.31, .92), 26, None, _h), "ck_down": (E, (.62, -.30, 1.05), 20, None, _h),
}
PARKED = {}
