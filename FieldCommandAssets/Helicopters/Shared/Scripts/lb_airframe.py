"""Little Bird outside: egg-shaped cabin shell, glazing, doors, mast fairing, engine bay, tail, skids and rotors. Shared by the MH-6 and AH-6."""
import math

import numpy as np
from mathutils import Matrix, Vector

import lb_dims as D
from fc import kit as K
from fc.model import BARE, DARK, GREEN, INTERIOR, RED, RUBBER, SEAL, WHITE, YELLOW, COPPER
from fc.shapes import basis, blade_antenna, blur_disc

X0, Z0 = .25, 1.24                       # widest point of the egg
FWD = D.NOSE_X - X0
SKIN = .020


# ---------------------------------------------------------------- shape
_AX = [X0, -.30, -.80, -1.20, -1.50, -1.70]
_TOP, _BOT, _WID = [.810, .800, .665, .440, .240, .130], [.640, .630, .535, .395, .270, .175], [.710, .700, .615, .450, .290, .175]


def extent(x, off=0.0):
    """Half width, height above and height below Z0 of the cabin outline at station x."""
    if x >= X0:
        e = math.sqrt(max(0, 1 - ((x - X0) / (FWD + off)) ** 2))
        return (_WID[0] + off) * e, (_TOP[0] + off) * e, (_BOT[0] + off) * e
    return tuple(float(K.pchip(_AX, c, x)) + off for c in (_WID, _TOP, _BOT))


def half_width(x, z, off=0.0):
    w, u, d = extent(x, off)
    h, n = (u, 2.15) if z > Z0 else (d, 2.35)
    q = abs(z - Z0) / max(h, 1e-6)
    return 0.0 if q >= 1 else w * (1 - q ** n) ** (1 / n)


def inner_half_width(x, z):
    """Half width of the clear space inside the shell. The cockpit module fits its parts to this."""
    return half_width(x, z, -SKIN - .004)


def egg(off=0.0, x0=-1.70, mat=0, count=120, n=46):
    fw = [X0 + (FWD + off) * math.sin(a) for a in np.linspace(math.pi / 2 - .012, 0, n)]
    xs = fw + list(np.linspace(X0, x0, 34))[1:]
    loops = []
    for x in xs:
        w, u, d = extent(x, off)
        loops.append([(x, y, z) for y, z in K.section(w, u, d, Z0, 2.15, 2.35, count)])
    return K.loft(loops, mat, name="egg")


def layer(outer, inner, mat=0, x0=-1.70):
    """Thin shell between two offsets of the cabin surface."""
    a = egg(outer, x0, mat)
    b = egg(inner, x0 - .05 if inner < outer else x0, mat)
    return K.boolean(a, b)


def side_prism(poly, y0, y1, mat=SEAL):
    return K.prism(poly, "xz", y0, y1, mat)


R = K.round_poly


def soft(poly, n=4):
    """Corner cutting: turns a coarse outline into one smooth curve."""
    p = np.array(poly, float)
    for _ in range(n):
        q = np.roll(p, -1, 0)
        p = np.stack([p * .75 + q * .25, p * .25 + q * .75], 1).reshape(-1, 2)
    return [tuple(v) for v in p]


DOOR_F = soft([(.10, .92), (.045, 1.18), (.055, 1.55), (.14, 1.80), (.33, 1.925), (.60, 1.905), (.86, 1.70), (.985, 1.42), (1.005, 1.12), (.965, .92), (.86, .92), (.22, .92)])
WIN_F = soft([(.165, 1.06), (.125, 1.24), (.135, 1.54), (.215, 1.755), (.375, 1.86), (.57, 1.84), (.785, 1.655), (.90, 1.39), (.915, 1.13), (.86, 1.025), (.70, 1.01), (.28, 1.01)])
DOOR_A = soft([(-.71, .86), (-.755, 1.05), (-.765, 1.50), (-.70, 1.72), (-.50, 1.785), (-.18, 1.815), (-.02, 1.70), (.018, 1.45), (.038, 1.05), (.036, .86), (-.06, .86), (-.60, .86)])
WIN_A = soft([(-.625, 1.23), (-.65, 1.36), (-.64, 1.58), (-.56, 1.69), (-.40, 1.715), (-.20, 1.73), (-.085, 1.64), (-.055, 1.42), (-.055, 1.27), (-.10, 1.23), (-.20, 1.23), (-.55, 1.23)])
PANE_UP = R([(1.075, 1.53), (1.035, 1.66), (.87, 1.835), (.60, 1.955), (.36, 2.01), (.30, 2.03), (.30, 2.3), (2.1, 2.3), (2.1, 1.53)], [.03, .2, .3, .3, .05, 0, 0, 0, 0], 8)
PANE_LO = R([(1.09, 1.475), (1.105, 1.10), (1.17, .87), (1.32, .755), (1.55, .74), (2.1, .74), (2.1, 1.475)], [.03, .3, .2, .15, .2, 0, 0], 8)
NOSE_HW = .165

AXES = {"Left": 1, "Right": -1}


def spec(m):
    d = m.dim
    d("Main rotor diameter", 2 * D.ROTOR_R, "Vertipedia MD 530F: 8.38 m (rounded to 8.36)")
    d("Tail rotor diameter", 2 * D.TAIL_R, "MH-6M four-blade tail rotor, scaled from the MH-6 photo", "estimate")
    d("Overall length, rotors turning", D.ROTOR_R - D.TAIL_HUB[0] + D.TAIL_R, "GlobalAir MD 530F: 9.94 m; MH-6M listed 9.80 to 9.94 m", "derived")
    d("Cabin width outside", 2 * D.HALF_W, "4 ft 6 in inside (GlobalAir) plus structure; matches the AH-6 front photo", "derived")
    d("Height over rotor hub", 2.62, "GlobalAir MD 530F: 2.67 m; MH-6M about 2.6 m", "derived")
    d("Skid track", 1.92, "measured from the AH-6 front photo", "estimate")
    d("Blade chord", D.CHORD, "Vertipedia MD 530F", "published")
    m.texset("hull", 4096, "Cabin shell, doors, nose, engine doors")
    m.texset("tail", 4096, "Boom, fins, tailplane, mast fairing, skids and struts")
    m.texset("rotor", 4096, "Main and tail rotor, hub, controls")
    m.texset("engine", 2048, "Engine bay, exhaust and small hardware")
    m.texset("cockpit", 4096, "Cockpit and cabin")          # lb_cockpit declares it again with its own description
    b = m.bone
    b("Rotor_Main", "Fuselage", D.HUB, (0, 0, 1), .3)
    for i in range(D.BLADES):
        a = math.tau * i / D.BLADES
        b(f"Blade_Main_{i + 1}", "Rotor_Main", Vector(D.HUB) + Vector((math.cos(a), math.sin(a), 0)) * .13, (math.cos(a), math.sin(a), 0), .4)
    b("Swashplate_Fixed", "Fuselage", (0, 0, 2.235), (0, 0, 1), .08)
    b("Swashplate_Rotating", "Rotor_Main", (0, 0, 2.27), (0, 0, 1), .08)
    b("Rotor_Tail", "Fuselage", D.TAIL_HUB, (0, 1, 0), .15)
    for i in range(D.TAIL_BLADES):
        v = tail_dir(i)
        b(f"Blade_Tail_{i + 1}", "Rotor_Tail", Vector(D.TAIL_HUB) + Vector(v) * .05 + Vector((0, tail_step(i), 0)), v, .15)
    for side, s in AXES.items():
        b(f"Door_{side}", "Fuselage", (.985, s * (half_width(.985, 1.35) + .004), 1.35), (0, 0, 1), .2)
        b(f"Door_{side}_Rear", "Fuselage", (.026, s * (half_width(.026, 1.35) + .004), 1.35), (0, 0, 1), .2)
        b(f"EngineDoor_{side}", "Fuselage", (-1.20, s * .43, 1.36), (1, 0, 0), .2)
        m.channel(f"door_{side.lower()}", (f"Door_{side}", "rot", None, -s), lo=0, hi=105)
        m.channel(f"door_{side.lower()}_rear", (f"Door_{side}_Rear", "rot", None, -s), lo=0, hi=110)
        m.channel(f"engine_door_{side.lower()}", (f"EngineDoor_{side}", "rot", None, s), lo=0, hi=100)
        for n, rear in ((f"Door_{side}", ""), (f"Door_{side}_Rear", " rear")):
            m.socket(n + "_Mount", m.bones[n]["head"], (0, 0, 0), n, f"{side}{rear} door hinge: the door module attaches here and swings with the bone")
            m.module(n, n + "_Mount", f"Removable {side.lower()}{rear or ' front'} door")
    m.socket("WireCutter_Mount", (1.30, 0, .68), (0, 0, 0), "Fuselage", "Lower wire-strike cutter under the nose")
    m.module("WireCutter_Lower", "WireCutter_Mount", "Lower wire-strike cutter. Take it off when a sensor ball is fitted")
    m.channel("rotor", ("Rotor_Main", "rot", None, 1), unit="deg")
    m.channel("rotor_tail", ("Rotor_Tail", "rot", None, 1), unit="deg")
    m.channel("blade_pitch", *[(f"Blade_Main_{i + 1}", "rot", None, 1) for i in range(D.BLADES)], ("Swashplate_Fixed", "loc", None, .0017), ("Swashplate_Rotating", "loc", None, .0017), lo=-2, hi=12)
    m.channel("tail_pitch", *[(f"Blade_Tail_{i + 1}", "rot", None, 1) for i in range(D.TAIL_BLADES)], lo=-12, hi=20)
    so = m.socket
    so("NavLight_L", (-.835, half_width(-.835, 1.05) + .03, 1.05), (0, 0, 90), "Fuselage", "Red navigation light"), so("NavLight_R", (-.835, -half_width(-.835, 1.05) - .03, 1.05), (0, 0, -90), "Fuselage", "Green navigation light")
    so("NavLight_Tail", (-4.93, 0, 2.90), (0, 0, 180), "Fuselage", "White tail light"), so("AntiCollision_Tail", (-4.585, 0, 1.43), (0, 0, 180), "Fuselage", "Red flashing beacon")
    so("LandingLight", (1.90, 0, .97), (0, 12, 0), "Fuselage", "Landing light beam origin, pointing forward and down")
    so("Engine_Exhaust", (-1.90, 0, 1.17), (0, 0, 180), "Fuselage", "Exhaust heat haze and smoke, pointing aft"), so("Engine_Intake", (.30, 0, 2.15), (0, 0, 0), "Fuselage", "Air intake")
    so("RotorWash", (0, 0, 0), (0, 0, 0), "Root", "Rotor wash dust, on the ground under the main rotor"), so("Audio_Rotor_Main", D.HUB, (0, 0, 0), "Fuselage", "Main rotor sound")
    so("Audio_Rotor_Tail", D.TAIL_HUB, (0, 0, 0), "Fuselage", "Tail rotor sound"), so("Audio_Engine", (-1.10, 0, 1.25), (0, 0, 0), "Fuselage", "Engine sound"), so("Audio_Cockpit", (.5, 0, 1.6), (0, 0, 0), "Fuselage", "Cockpit interior sound")
    so("ThirdPersonCamera", (-9.5, 0, 4.2), (0, 12, 0), "Root", "Reference position for the chase camera"), so("SkidContact_FL", (1.5, .96, 0), (0, 0, 0), "Root", "Skid ground contact"), so("SkidContact_FR", (1.5, -.96, 0), (0, 0, 0), "Root", "Skid ground contact")
    so("SkidContact_RL", (-.60, .96, 0), (0, 0, 0), "Root", "Skid ground contact"), so("SkidContact_RR", (-.60, -.96, 0), (0, 0, 0), "Root", "Skid ground contact")
    so("Maintenance_Engine", (-1.45, .95, 0), (0, 0, -90), "Root", "Standing point for engine work, facing the engine door"), so("Maintenance_Rotor", (-.35, .95, 0), (0, 0, -90), "Root", "Standing point for rotor head work"), so("Maintenance_TailRotor", (-4.95, 1.25, 0), (0, 0, -90), "Root", "Standing point at the tail rotor")
    so("Maintenance_Fuel", (-.95, -1.15, 0), (0, 0, 90), "Root", "Refuelling point, right side")
    W, WT = 2700.0, 2400.0            # degrees per second of the authored full-speed loops (450 rpm main)
    ramp_ = lambda t, T: T * (lambda x: x ** 3 - x ** 4 / 2)(min(t / T, 1))       # integral of a smooth start
    m.clip("Rotor_Startup", 12, lambda t: {"rotor": W * ramp_(t, 12), "rotor_tail": WT * ramp_(t, 12)}, use="Standstill to full speed; ends in phase with Rotor_Operating")
    m.clip("Rotor_Idle", 4 / 3, lambda t: {"rotor": 1350 * t, "rotor_tail": 1890 * t}, True, "Ground idle loop, half speed")
    m.clip("Rotor_Operating", 1.2, lambda t: {"rotor": W * t, "rotor_tail": WT * t, "blade_pitch": 5}, True, "Flight speed loop; pair with the blur meshes")
    m.clip("Rotor_Shutdown", 16, lambda t: {"rotor": W * (16 / 2 - ramp_(16 - t, 16)), "rotor_tail": WT * (16 / 2 - ramp_(16 - t, 16))}, use="Full speed to standstill")
    for side in ("left", "right"):
        S = side.title()
        for r, ch in (("", f"door_{side}"), ("_Rear", f"door_{side}_rear")):
            m.clip(f"Door_{S}{r}_Open", 1, lambda t, c=ch: {c: 100 * ease(t)}, use=f"{S} {'rear ' if r else 'front '}door opens")
            m.clip(f"Door_{S}{r}_Close", 1, lambda t, c=ch: {c: 100 * ease(1 - t)}, use=f"{S} {'rear ' if r else 'front '}door closes")
    m.clip("EngineDoors_Open", 1.5, lambda t: {"engine_door_left": 95 * ease(t / 1.5), "engine_door_right": 95 * ease(t / 1.5)}, use="Engine bay doors open for maintenance")
    collision(m)


def ease(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def tail_dir(i):
    """Two crossed two-blade rotors, 'scissor' spaced as on the MH-6M."""
    a = math.radians([90, 270, 35, 215][i])
    return (math.cos(a), 0, math.sin(a))


def tail_step(i):
    return .028 if i < 2 else -.028


# ---------------------------------------------------------------- parts
def build(m):
    shell(m), doors(m), nose(m), mast_fairing(m), engine(m), tail(m), skids(m), main_rotor(m), tail_rotor(m), hardware(m)


def both(f):
    a = f()
    return [a, K.mirror_y(a)]


def frame_strip(poly_out, poly_in, y0, y1, hi=.0035, lo=-.006, mat=0):
    """Riveted retainer strip lying on the shell round an opening."""
    s = layer(hi, lo, mat)
    s = K.boolean(s, side_prism(poly_out, y0, y1, mat), "INTERSECT")
    return K.boolean(s, side_prism(poly_in, y0 - .01, y1 + .01, mat))


def shell(m):
    hull = egg(0)
    fair = boom_fairing()
    hull = K.boolean(hull, fair, "UNION")
    inner = egg(-SKIN, -.82, INTERIOR)
    inner = K.boolean(inner, K.box((.2, 0, 1.3), (2.04, 2, 2), 0, INTERIOR), "INTERSECT", True) if False else inner
    hull = K.boolean(hull, inner)
    # engine bay behind the firewall
    bay = egg(-.026, -1.72, DARK)
    bay = K.boolean(bay, K.box((-1.33, 0, 1.12), (.94, 2, .74), 0, DARK), "INTERSECT")
    hull = K.boolean(hull, bay)
    for s in (1, -1):
        for poly in (DOOR_F, DOOR_A):
            hull = K.boolean(hull, side_prism(poly, .2 * s, 1.0 * s) if s > 0 else side_prism(poly, -1.0, -.2))
        for poly, y in ((PANE_UP, .030), (PANE_LO, NOSE_HW + .012)):
            hull = K.boolean(hull, side_prism(poly, y, 1) if s > 0 else side_prism(poly, -1, -y))
        hull = K.boolean(hull, engine_door_cutter(s, 0))
    # exhaust outlet
    hull = K.boolean(hull, K.cyl((-1.40, 0, 1.17), (-1.80, 0, 1.17), .150, seg=48, mat=SEAL, bev=0))
    m.part("Shell", hull, "Fuselage", inner="cockpit")
    # retainer strips round the panes, with the screws painted on
    st = []
    for s in (1, -1):
        lo, hi = (.004, 1) if s > 0 else (-1, -.004)
        for poly, y in ((PANE_UP, .030), (PANE_LO, NOSE_HW + .012)):
            a = frame_strip(K.offset_poly(poly, .024), K.offset_poly(poly, -.007), lo, hi)
            keep = side_prism([(.33, .6), (2.2, .6), (2.2, 2.3), (.33, 2.3)], (y - .0245) if s > 0 else -1, 1 if s > 0 else -(y - .0245), 0)
            st.append(K.boolean(a, keep, "INTERSECT"))
        # inner edge of the strip along the centreline
    m.part("Glazing_Strips", st, "Fuselage")
    # panes, 5 mm acrylic seated inside the skin
    for name, poly, y in (("Upper", PANE_UP, .030), ("Lower", PANE_LO, NOSE_HW + .012)):
        for side, s in AXES.items():
            g = layer(-.007, -.012)
            y0 = y - .012
            g = K.boolean(g, side_prism(K.offset_poly(poly, .012), y0 if s > 0 else -1, 1 if s > 0 else -y0, 0), "INTERSECT")
            m.part(f"Glass_{name}_{side}", g, "Fuselage", "glass_dark" if False else "glass", "glass")
    # door opening seals
    for side, s in AXES.items():
        lo, hi = (.2, 1) if s > 0 else (-1, -.2)
        for n, poly in (("Front", DOOR_F), ("Rear", DOOR_A)):
            q = layer(-.012, -.030, RUBBER)
            q = K.boolean(q, side_prism(K.offset_poly(poly, .010), lo, hi, RUBBER), "INTERSECT")
            q = K.boolean(q, side_prism(K.offset_poly(poly, -.012), lo - .01, hi + .01, RUBBER))
            m.part(f"DoorSeal_{n}_{side}", q, "Fuselage", "rubber", "hull", lod=1)


def engine_door_poly(off=0.0):
    p = R([(-.90, 1.36), (-1.56, 1.36), (-1.60, 1.05), (-1.50, .90), (-.90, .72)], [.03, .03, .1, .1, .03], 5)
    return K.offset_poly(p, off) if off else p


def engine_door_cutter(s, off, mat=SEAL):
    return side_prism(engine_door_poly(off), .012 if s > 0 else -1, 1 if s > 0 else -.012, mat)


def boom_fairing(off=0.0):
    xs = np.linspace(-.42, -2.40, 26)
    X = [-.42, -.8, -1.2, -1.6, -1.95, -2.2, -2.4]
    top = K.pchip(X, [2.040, 2.035, 2.015, 1.990, 1.965, 1.948, 1.935], xs)
    bot = K.pchip(X, [1.70, 1.60, 1.46, 1.44, 1.57, 1.640, 1.660], xs)
    hw = K.pchip(X, [.20, .275, .275, .215, .165, .148, .138], xs)
    n = K.pchip(X, [2.4, 2.4, 2.3, 2.2, 2.1, 2.0, 2.0], xs)
    return K.loft([[(x, y, z) for y, z in K.section(w + off, (t - b) / 2 + off, (t - b) / 2 + off, (t + b) / 2, q, q, 72)] for x, t, b, w, q in zip(xs, top, bot, hw, n)])


def surf(x, z, s, off=0.0):
    """Point and outward normal on the cabin side."""
    y = half_width(x, z)
    e = .01
    n = Vector((-(half_width(x + e, z) - half_width(x - e, z)) / (2 * e), 1, -(half_width(x, z + e) - half_width(x, z - e)) / (2 * e))).normalized()
    p = Vector((x, y, z)) + n * off
    return Vector((p.x, s * p.y, p.z)), Vector((n.x, s * n.y, n.z))


def on_surf(x, z, s):
    """Axes at a point on the side: along (forward), up, out."""
    p, n = surf(x, z, s)
    fwd = (Vector((1, 0, 0)) - n * n.x).normalized()
    up = n.cross(fwd) * (1 if n.cross(fwd).z > 0 else -1)
    return p, fwd, up, n


def lever(x, z, s, L=.11, mat=DARK):
    """Recessed-look door handle: dished plate, pivot boss and paddle."""
    p, f, u, n = on_surf(x, z, s)
    M = Matrix((f, u, n)).transposed()
    return [K.box(p + n * .002, (L * 1.25, .040, .006), .002, 0, M), K.cyl(p, p + n * .016, .012, seg=16, mat=mat), K.box(p + n * .016 - f * L * .35, (L * .8, .018, .007), .003, mat, M)]


def hinge(x, z, s, mat=0, w=.05):
    p, f, u, n = on_surf(x, z, s)
    M = Matrix((f, u, n)).transposed()
    o = [K.cyl(p + n * .006 - u * w / 2, p + n * .006 + u * w / 2, .0065, seg=10, mat=BARE)]
    for k in (-1, 1):
        o.append(K.box(p + f * k * .026 + n * .001, (.046, w * .8, .006), .0015, mat, M))
        o += K.bolts([p + f * k * .032 + u * j * w * .24 + n * .004 for j in (-1, 1)], n, .0045, .003)
    return o


def doors(m):
    for side, s in AXES.items():
        lo, hi = (.2, 1) if s > 0 else (-1, -.2)
        for rear, poly, win in (("", DOOR_F, WIN_F), ("_Rear", DOOR_A, WIN_A)):
            n = f"Door_{side}{rear}"
            d = layer(0, -.028)
            d = K.boolean(d, side_prism(K.offset_poly(poly, -.0035), lo, hi, SEAL), "INTERSECT")
            d = K.boolean(d, side_prism(win, lo - .01, hi + .01))
            strip = frame_strip(K.offset_poly(win, .024), K.offset_poly(win, -.006), lo, hi)
            o = [d, strip]
            if rear:
                o += lever(-.63, 1.08, s) + hinge(.026, 1.55, s) + hinge(.026, 1.08, s)
            else:
                o += lever(.20, 1.02 - .035, s) + hinge(.985, 1.42, s, w=.045) + hinge(.985, 1.18, s, w=.045)
                p, nn = surf(.30, 1.10, s, -.04)
                o.append(K.pipe([p + Vector((0, s * .013, 0)), p + Vector((.05, -s * .035, 0)), p + Vector((.20, -s * .035, 0)), p + Vector((.25, s * .013, 0))], .007, 10, DARK))      # pull handle inside
            m.part(n, o, n, module=n, inner="cockpit")
            g = layer(-.008, -.012)
            g = K.boolean(g, side_prism(K.offset_poly(win, .012), lo, hi, 0), "INTERSECT")
            m.part(n + "_Glass", g, n, "glass", "glass", module=n)


def nose(m):
    # solid fairing between the lower panes, standing slightly proud, with a landing light and an air inlet
    front = R([(-.150, 1.535), (.150, 1.535), (NOSE_HW + .035, 1.32), (NOSE_HW + .050, .98), (NOSE_HW + .015, .70), (.10, .60), (-.10, .60), (-NOSE_HW - .015, .70), (-NOSE_HW - .050, .98), (-NOSE_HW - .035, 1.32)], [.05, .05, .1, .2, .08, .08, .08, .08, .2, .1], 7)
    a = K.boolean(egg(.030, 1.0), K.prism(front, "yz", 1.02, 2.2), "INTERSECT")
    a = K.bevel(a, .016, 3, 40)
    a = K.boolean(a, egg(-.012, .9))
    a = K.boolean(a, K.box((1.0, 0, 1.0), (.12, 2, 2)))
    # lamp housing: flat-faced step near the bottom, as on the AH-6M nose
    lamp = K.bevel(K.prism(R([(1.55, 1.16), (1.80, 1.16), (1.874, 1.06), (1.874, .875), (1.76, .765), (1.55, .74)], [0, .05, .05, .04, .05, 0], 5), "xz", -.170, .170), .024, 3, 50)
    a = K.boolean(a, lamp, "UNION")
    a = K.boolean(a, egg(-.012, .9))
    a = K.boolean(a, K.cyl((1.70, 0, .965), (1.95, 0, .945), .066, seg=40, mat=DARK, bev=0))
    a = K.boolean(a, K.cyl((1.55, 0, 1.335), (1.95, 0, 1.335), .045, seg=32, mat=DARK, bev=0))
    m.part("NoseFairing", a, "Fuselage")
    c, ax = Vector((1.800, 0, .955)), Vector((1, 0, -.15)).normalized()
    m.part("LandingLight", [K.lathe([(0, 0), (.058, 0), (.064, .006), (.064, .030), (.057, .034), (.055, .020), (.030, .006), (0, .004)], c, ax, 40, BARE), K.lathe([(0, .024), (.055, .021), (.055, .026), (0, .031)], c, ax, 40, WHITE),
                            K.lathe([(0, 0), (.042, 0), (.042, .05), (.038, .05), (.038, .004), (0, .004)], (1.70, 0, 1.335), (1, 0, 0), 32, DARK), *[K.box((1.735, 0, 1.335 + k * .013), (.004, 2 * math.sqrt(.039 ** 2 - (k * .013) ** 2), .003), 0, BARE) for k in (-2, -1, 0, 1, 2)]], "Fuselage", "metal_dark", "hull", lod=1)
    # windscreen centre post and wire-strike cutters above and below
    cut = []
    up = R([(.02, 0), (.30, 0), (.17, .10), (.24, .215), (.205, .222), (.06, .06)], [0, 0, .01, .004, .004, .02], 4)
    z = Z0 + extent(.72)[1]
    cut.append(K.transform(K.plate(up, "xz", 0, .016, .003, 0), Matrix.Translation((.50, 0, z - .005)) @ Matrix.Rotation(math.radians(16), 4, "Y")))
    cut.append(K.transform(K.plate([(.198, .085), (.205, .092), (.236, .205), (.226, .208), (.186, .10)], "xz", 0, .005, 0, BARE), Matrix.Translation((.50, 0, z - .003)) @ Matrix.Rotation(math.radians(16), 4, "Y")))
    lo = R([(1.46, .735), (1.18, .640), (1.30, .56), (1.60, .40), (1.625, .405), (1.44, .60)], [0, 0, .03, .004, .004, .04], 4)
    m.part("WireCutters", cut, "Fuselage", set="hull", lod=2)
    low = [K.plate(lo, "xz", 0, .018, .003, 0), *both(lambda: K.cyl((1.42, .008, .555), (1.05, .16, .665), .008, seg=12))]
    m.part("WireCutter_Lower", low, "Fuselage", set="hull", module="WireCutter_Lower", lod=2)


def mast_fairing(m):
    side = R([(.315, 1.96), (.345, 2.08), (.300, 2.215), (.235, 2.262), (-1.20, 2.258), (-1.30, 2.225), (-1.20, 1.97)], [0, .05, .08, .05, .03, .03, 0], 6)
    a = K.prism(side, "xz", -.40, .40)
    plan = R([(.36, .262), (.10, .272), (-.45, .262), (-1.32, .150), (-1.32, -.150), (-.45, -.262), (.10, -.272), (.36, -.262)], [.03, .3, .5, .05, .05, .5, .3, .03], 6)
    a = K.boolean(a, K.prism(plan, "xy", 1.8, 2.4), "INTERSECT")
    a = K.bevel(a, .022, 3, 45)
    # open front and top: the mast stands in this trough, air reaches the engine through the screen behind it
    trough = R([(.5, .232), (.05, .240), (-.24, .215), (-.24, -.215), (.05, -.240), (.5, -.232)], [0, .2, .08, .08, .2, 0], 6)
    a = K.boolean(a, K.prism(trough, "xy", 1.90, 2.6, DARK))
    eg = egg(-.004, -1.7, DARK)
    a = K.boolean(a, eg)
    m.part("MastFairing", a, "Fuselage", set="tail")
    # intake screen: woven wire over a dark opening, with frame
    s = [K.box((-.232, 0, 2.135), (.010, .400, .195), .003, DARK)]
    s += [K.cyl((-.224, y, 2.045), (-.224, y, 2.228), .0016, seg=5, bev=0, mat=BARE) for y in np.linspace(-.185, .185, 25)]
    s += [K.cyl((-.221, -.19, z), (-.221, .19, z), .0016, seg=5, bev=0, mat=BARE) for z in np.linspace(2.05, 2.222, 12)]
    s += [K.box((-.222, 0, z), (.014, .41, .014), .003, 0) for z in (2.040, 2.230)] + [K.box((-.222, y, 2.135), (.014, .014, .20), .003, 0) for y in (-.198, .198)]
    # mast support: four-leg truss, transmission top cover, fixed controls
    s += [K.lathe([(.0, 1.98), (.135, 1.98), (.140, 2.03), (.112, 2.055), (.098, 2.10), (.076, 2.12), (.070, 2.19), (0, 2.19)], (0, 0, 0), (0, 0, 1), 40, DARK)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            s += [K.cyl((sx * .165, sy * .150, 2.015), (sx * .070, sy * .060, 2.145), .014, seg=14, mat=0), K.lathe([(0, 0), (.026, 0), (.026, .012), (.015, .020), (0, .02)], (sx * .165, sy * .150, 2.012), (0, 0, 1), 16, DARK)]
    s += K.bolts(K.ring_points((0, 0, 2.056), (0, 0, 1), .118, 12), (0, 0, 1), .006, .006)
    m.part("MastBase", s, "Fuselage", "metal_dark", "rotor", lod=2)
    # roof hatch line of hinges and latches on the fairing sides
    h = []
    for sy in (1, -1):
        for x in (-.95, -.62, -.30, .02):
            y = .262 if x > -.45 else .262 - (.112 * (-.45 - x) / .87)
            h.append(K.box((x, sy * (y + .002), 2.215), (.030, .008, .018), .002, DARK)), h.append(K.box((x, sy * (y + .004), 2.050), (.050, .010, .020), .002, 0))
    m.part("MastFairing_Latches", h, "Fuselage", set="tail", lod=0)


def engine(m):
    # clamshell doors, hinged along their upper edge
    for side, s in AXES.items():
        d = layer(0, -.014)
        d = K.boolean(d, engine_door_cutter(s, -.0025), "INTERSECT")
        d = K.boolean(d, K.cyl((-1.40, 0, 1.17), (-1.80, 0, 1.17), .152, seg=48, mat=SEAL, bev=0))
        o = [d]
        for x in (-1.02, -1.42):
            o += hinge(x, 1.362, s, w=.02)
        for x in (-1.0, -1.22, -1.42):
            z = Z0 - extent(x)[2]
            o.append(K.box((x, s * .030, z + .004), (.050, .024, .012), .003, DARK))
        n = f"EngineDoor_{side}"
        # cooling louvres pressed out of the door
        for k in range(5):
            p, f, u, nn = on_surf(-1.10 - k * .028, 1.20, s)
            o.append(K.box(p + nn * .003, (.017, .115, .012), .004, 0, Matrix((f, u, nn)).transposed()))
        m.part(n, o, n, inner="engine")
    e = []
    # Allison 250 type turboshaft lying nose up, turbine and exhaust aft: accessory gearbox, compressor, combustor, exhaust collector
    e += [K.superbox((-1.12, 0, 1.13), (.20, .30, .34), 5, DARK), K.lathe([(0, 0), (.085, 0), (.092, .02), (.092, .11), (.070, .15), (0, .15)], (-1.00, 0, 1.24), (1, 0, .15), 32, BARE),
          K.lathe([(0, 0), (.100, 0), (.105, .02), (.105, .04), (.096, .05), (.096, .15), (.106, .16), (.106, .18), (.085, .22), (0, .22)], (-1.22, 0, 1.17), (-1, 0, 0), 40, COPPER)]
    for sy in (1, -1):                                      # compressor discharge tubes
        e.append(K.pipe(K.spline([(-1.02, sy * .085, 1.24), (-1.10, sy * .165, 1.20), (-1.30, sy * .175, 1.12), (-1.40, sy * .10, 1.09)], 14), .028, 14, BARE))
    e += [K.cyl((-1.12, .10, .98), (-1.12, .10, .92), .045, seg=24, mat=DARK), K.cyl((-1.12, -.08, .98), (-1.12, -.08, .90), .038, seg=24, mat=BARE), K.superbox((-1.02, 0, .94), (.12, .13, .09), 6, DARK)]
    for i, (y, z, r) in enumerate(((.12, 1.02, .006), (-.13, 1.06, .005), (.05, .96, .007), (-.04, 1.30, .005), (.14, 1.22, .004))):
        e.append(K.pipe(K.spline([(-.88, y * .8, z + .05), (-1.0, y * 1.3, z), (-1.2, y * 1.4, z - .02), (-1.34, y * .9, z + .04)], 14), r, 8, (BARE, DARK, RUBBER, BARE, YELLOW)[i]))
    for sy in (1, -1):                                      # mount struts to the frame
        e += [K.cyl((-1.12, sy * .13, 1.02), (-.90, sy * .30, 1.20), .011, seg=12, mat=0), K.cyl((-1.12, sy * .13, 1.24), (-.90, sy * .30, 1.20), .011, seg=12, mat=0), K.cyl((-1.12, sy * .13, 1.02), (-.90, sy * .30, .92), .011, seg=12, mat=0)]
    e += K.bolts(K.ring_points((-1.40, 0, 1.17), (1, 0, 0), .100, 14), (-1, 0, 0), .005, .006)
    m.part("Engine", e, "Fuselage", "metal_dark", "engine", lod=1)
    x = K.lathe([(.100, .0), (.112, .03), (.118, .28), (.124, .44), (.130, .52), (.1255, .52), (.119, .44), (.113, .28), (.107, .03), (.094, .0)], (-1.38, 0, 1.17), (-1, 0, -.02), 48, 0)
    m.part("Exhaust", [x, K.lathe([(0, .05), (.112, .05), (.112, .052), (0, .054)], (-1.38, 0, 1.17), (-1, 0, 0), 32, DARK), K.lathe([(0, .20), (.030, .10), (.042, .055), (0, .05)], (-1.38, 0, 1.17), (-1, 0, 0), 24, 0),
                       *[K.box((-1.45, math.cos(a) * .07, 1.17 + math.sin(a) * .07), (.05, .008, .09), .002, 0, Matrix.Rotation(-a + math.pi / 2, 3, "X")) for a in (.3, 2.4, 4.5)],
                       K.lathe([(.121, .40), (.137, .40), (.137, .425), (.121, .425)], (-1.38, 0, 1.17), (-1, 0, -.02), 48, BARE)], "Fuselage", "exhaust", "engine")


def fin_loft(rows, thick=.11, mat=0):
    """rows: (point of the leading edge, chord, span direction thickness axis 'y' or 'z')."""
    loops = []
    for (x, y, z), c, ax, t in rows:
        a = K.airfoil(c, t, n=14)
        loops.append([(x + u, y + v, z) if ax == "y" else (x + u, y, z + v) for u, v in a])
    return K.loft(loops, mat)


def tail(m):
    xs = [-2.36, -2.42, -3.0, -3.7, -4.3, -4.60, -4.66]
    cz = [1.797, 1.798, 1.806, 1.818, 1.829, 1.834, 1.835]
    r = [.134, .134, .122, .108, .096, .090, .080]
    boom = K.loft([[(x, math.cos(a) * q, z + math.sin(a) * q) for a in np.linspace(0, math.tau, 56, endpoint=False)] for x, z, q in zip(xs, cz, r)])
    o = [boom]
    # joint collar, clamp straps with boxes, tail rotor drive cover
    o.append(K.lathe([(.139, 0), (.139, .05), (.1335, .055), (.1335, -.005)], (-2.36, 0, 1.797), (-1, 0, .015), 56, 0))
    for x in (-2.95, -3.42):
        q = float(K.pchip([-4.3, -2.42], [.096, .134], x)) + .003
        z = 1.806 + (-3.0 - x) * .018
        for dx in (0, .075):
            o.append(K.lathe([(q, 0), (q + .004, .002), (q + .004, .018), (q, .020), (q - .004, .01)], (x - dx, 0, z), (-1, 0, .015), 48, 0))
        o.append(K.box((x - .05, 0, z - q - .028), (.10, .075, .060), .006, 0))
        o += K.bolts([(x - dx - .01, sy * (q + .010), z - .005) for dx in (0, .075) for sy in (1, -1)], (0, 1, 0), .006, .008, DARK)
    m.part("TailBoom", o, "Fuselage", set="tail")
    f = [fin_loft([((-3.97, 0, 1.86), .66, "y", .10), ((-4.06, 0, 1.98), .620, "y", .105), ((-4.545, 0, 2.78), .345, "y", .13), ((-4.555, 0, 2.80), .33, "y", .11)]),
         fin_loft([((-3.96, 0, 1.80), .50, "y", .11), ((-4.10, 0, 1.55), .40, "y", .12), ((-4.27, 0, 1.20), .245, "y", .15), ((-4.29, 0, 1.175), .205, "y", .11)]),
         K.sweep([(math.cos(a) * .014, math.sin(a) * .014) for a in np.linspace(0, math.tau, 14, endpoint=False)], K.spline([(-4.40, 0, 1.22), (-4.42, 0, 1.08), (-4.47, 0, .95), (-4.57, 0, .885), (-4.66, 0, .905)], 18))]
    f += [K.box((-4.38, 0, 1.17), (.10, .05, .045), .008)]
    m.part("Fins", f, "Fuselage", set="tail")
    # tailplane with swept, toed end plates
    t = [K.loft([[(x + u, y, 2.835 + v) for u, v in K.airfoil(c, .13, n=14)] for y, x, c in ((-.80, -4.56, .30), (-.40, -4.535, .33), (0, -4.51, .36), (.40, -4.535, .33), (.80, -4.56, .30))]), K.superbox((-4.70, 0, 2.812), (.40, .10, .07), 4)]
    for s in (1, -1):
        P = [(-.02, .02), (-.17, .235), (-.40, .235), (-.325, .02), (-.36, -.195), (-.165, -.195)]
        e = K.bevel(K.prism(R(P, .012, 4), "xz", -.010, .010), .004, 2, 50)
        t.append(K.transform(e, Matrix.Translation((-4.50, s * .805, 2.835)) @ Matrix.Rotation(math.radians(-4 * s), 4, "Z")))
        t += [K.box((-4.70, s * .795, 2.835 + k * .018), (.17, .022, .012), .003, 0) for k in (1, -1)]
    t += K.bolts([(-4.60 - k * .07, s * .035, 2.858 - .0022 * k) for k in range(3) for s in (1, -1)], (0, 0, 1), .006, .004, DARK)
    m.part("Tailplane", t, "Fuselage", set="tail")
    m.part("TailLights", [K.lathe([(0, -.03), (.022, -.03), (.024, 0), (.022, .012), (.012, .026), (0, .030)], (-4.885, 0, 2.885), (-1, 0, .2), 20, WHITE), K.box((-4.84, 0, 2.868), (.08, .05, .03), .006),
                          K.box((-4.545, 0, 1.395), (.10, .042, .030), .006), K.lathe([(0, 0), (.030, 0), (.030, .008), (.026, .012), (.026, .048), (.018, .064), (0, .068)], (-4.575, 0, 1.41), (0, 0, 1), 24, RED), K.lathe([(.031, .0), (.034, .0), (.034, .012), (.031, .012)], (-4.575, 0, 1.41), (0, 0, 1), 24, BARE)], "Fuselage", set="tail", lod=1)
    # tail gearbox, output to the left
    hx, hy, hz = D.TAIL_HUB
    g = [K.lathe([(0, 0), (.082, 0), (.088, .01), (.088, .03), (.070, .05), (.060, .16), (.075, .20), (.075, .22), (0, .22)], (-4.655, 0, 1.836), (-1, 0, .08), 36, DARK), K.superbox((hx + .02, .01, hz), (.17, .17, .17), 4, DARK),
         K.lathe([(0, 0), (.066, 0), (.066, .03), (.050, .05), (.036, .12), (.034, .22), (0, .22)], (hx, .07, hz), (0, 1, 0), 32, DARK), K.cyl((hx - .02, .0, hz - .075), (hx - .02, .0, hz - .10), .016, seg=16, mat=BARE), K.cyl((hx + .03, .01, hz + .075), (hx + .03, .01, hz + .105), .013, seg=16, mat=YELLOW)]
    g += K.bolts(K.ring_points((-4.690, 0, 1.838), (-1, 0, .08), .079, 10), (-1, 0, .08), .006, .007) + K.bolts(K.ring_points((hx, .10, hz), (0, 1, 0), .058, 8), (0, 1, 0), .005, .006)
    g += [K.pipe(K.spline([(-4.50, .085, 1.80), (-4.70, .12, 1.76), (hx + .03, .13, hz - .05), (hx + .015, .24, hz - .055)], 14), .007, 8, BARE)]
    m.part("TailGearbox", g, "Fuselage", "metal_dark", "rotor", lod=2)


def strut_section(c, t=.42):
    return [(x + c * .42, y) for x, y in K.airfoil(c, t, n=10)]


FEET = {"F": (.86, .96), "R": (-.40, .96)}
TOPS = {"F": (.60, .46, .73), "R": (-.62, .44, .80)}


def strut_points(k, s):
    (fx, fy), (tx, ty, tz) = FEET[k], TOPS[k]
    return Vector((tx, s * ty, tz)), Vector((fx, s * fy, .085))


def skids(m):
    o = []
    for s in (1, -1):
        y = s * .96
        path = [(-.66, y, .048), (1.40, y, .048)] + [tuple(p) for p in K.spline([(1.48, y, .049), (1.60, y, .066), (1.72, y, .118), (1.80, y, .185), (1.835, y, .225)], 14)]
        o.append(K.pipe(path, .040, 20, DARK))
        o += [K.lathe([(0, 0), (.046, 0), (.050, .01), (.050, .035), (.040, .055), (0, .06)], (1.822, y, .212), (.6, 0, .8), 20, RUBBER), K.cyl((-.66, y, .048), (-.685, y, .048), .043, seg=20, mat=RUBBER)]
        # wear shoes under the tube, bolted clamps
        for x0, x1 in ((-.60, -.12), (-.02, .55), (.62, 1.36)):
            o.append(K.box(((x0 + x1) / 2, y, .0085), (x1 - x0, .040, .013), .003, BARE))
        for x in (-.58, -.16, .02, .50, .70, 1.10, 1.32):
            o.append(K.lathe([(.040, 0), (.0445, 0), (.0445, .022), (.040, .022)], (x, y, .048), (1, 0, 0), 20, DARK))
            o += K.bolts([(x + .011, y + s * .046, .055)], (0, s, 0), .006, .006)
        for x in (-.10, 1.02):
            o.append(K.lathe([(.040, 0), (.0412, 0), (.0412, .030), (.040, .030)], (x, y, .048), (1, 0, 0), 20, YELLOW))
        for k in "FR":
            a, b = strut_points(k, s)
            loops, d = [], (b - a)
            for t, c in ((-.10, .150), (0, .150), (.12, .142), (.5, .118), (.90, .098), (1.0, .090)):
                p = a + d * t
                f = Vector((1, 0, 0))
                side = d.normalized().cross(f).normalized()
                f = side.cross(d.normalized()).normalized()
                loops.append([p + f * u + side * v for u, v in strut_section(c)])
            o.append(K.loft(loops, 0))
            # foot casting clamped round the skid tube
            o += [K.lathe([(.040, -.075), (.050, -.075), (.056, -.05), (.056, .05), (.050, .075), (.040, .075)], (b.x, y, .048), (1, 0, 0), 28, DARK), K.superbox((b.x, y - s * .012, .098), (.13, .075, .08), 4, DARK)]
            o += K.bolts([(b.x + q, y + s * .055, .062) for q in (-.045, .045)], (0, s, 0), .008, .008)
            # collar where the strut enters the belly, and the damper fairing seam
            q = a + d * .10
            o.append(K.loft([[q + (d.normalized() * w) + f * u * g + side * v * g for u, v in strut_section(.150)] for w, g in ((-.03, 1.10), (-.02, 1.16), (.02, 1.16), (.03, 1.04))], 0))
            # step peg
            if k == "F" or True:
                p = a + d * .56
                o += [K.cyl(p + Vector((.02, 0, 0)), p + Vector((.21, 0, .0)), .017, seg=16, mat=RUBBER), K.lathe([(0, 0), (.024, 0), (.024, .018), (0, .018)], p + Vector((.05, 0, 0)), (1, 0, 0), 16, DARK)]
        # towing ring
        o += [K.box((.23, y, .098), (.05, .018, .035), .004, DARK), K.lathe([(.014, -.003), (.021, -.003), (.021, .003), (.014, .003)], (.23, y, .125), (0, 1, 0), 18, BARE)]
    m.part("Skids", o, "Fuselage", set="tail")
    # belly fairings covering the strut dampers
    f = []
    for k in "FR":
        t = TOPS[k]
        for s in (1, -1):
            f.append(K.boolean(K.ellipsoid((t[0] + .005, s * (t[1] - .01), t[2] + .005), (.17, .13, .085), 28, 0, Matrix.Rotation(-s * math.radians(38), 3, "X")), egg(-.008)))
    m.part("StrutFairings", f, "Fuselage", set="hull")


# ---------------------------------------------------------------- rotors
def main_blade(R0=.60):
    """Blade along +X, leading edge towards +Y, at the hub plane."""
    rs = [R0, .64, .70, .80, 1.2, 1.8, 2.5, 3.2, 3.8, 4.08, 4.15, D.ROTOR_R]
    loops = []
    for r in rs:
        c = D.CHORD * float(K.pchip([R0, .70, .85, 4.08, 4.15, D.ROTOR_R], [.62, .80, 1, 1, .90, .62], r))
        t = float(K.pchip([R0, .70, .85, 4.18], [.26, .20, .15, .12], r))
        tw = math.radians(8 * (1 - (r - R0) / (D.ROTOR_R - R0)) - 2)
        z = -.115 * ((r - .45) / D.ROTOR_R) ** 2
        lp = []
        for u, v in K.airfoil(c, t, .015, 16):
            y, w = u + D.CHORD * .27 * (c / D.CHORD), v
            lp.append((r, y * math.cos(tw) - w * math.sin(tw), z + y * math.sin(tw) + w * math.cos(tw)))
        loops.append(lp)
    b = K.loft(loops)
    o = [b]
    z = lambda r: -.115 * ((r - .45) / D.ROTOR_R) ** 2
    for r in (3.05,):
        o.append(K.box((r, -.123, z(r) - .003), (.30, .030, .0022), 0, BARE))
    o += [K.box((.655, .012, .018), (.13, .085, .008), .002, DARK), K.box((.655, .012, -.018), (.13, .085, .008), .002, DARK)] + K.bolts([(.625 + k * .045, .012 + j * .022, .022) for k in range(2) for j in (-1, 1)], (0, 0, 1), .007, .006)
    return o


def hub_arm():
    """Feathering housing with lead-lag hinge, damper and pitch horn, along +X. Turns with the blade."""
    o = [K.lathe([(0, .10), (.040, .10), (.046, .11), (.046, .14), (.040, .15), (.038, .30), (.045, .31), (.045, .345), (.034, .36), (0, .36)], (0, 0, 0), (1, 0, 0), 28, DARK)]
    o += [K.plate(R([(.33, -.040), (.33, .040), (.50, .034), (.50, -.034)], [.01, .01, .03, .03], 5), "xy", z, .014, .003, DARK) for z in (.026, -.026)]
    o += [K.plate(R([(.425, -.030), (.425, .036), (.62, .045), (.62, -.028)], [.03, .03, .006, .006], 5), "xy", 0, .034, .004, BARE)]
    o += [K.cyl((.462, 0, -.045), (.462, 0, .045), .014, seg=16, mat=BARE), K.cyl((.462, 0, .045), (.462, 0, .054), .021, seg=6, mat=DARK), K.cyl((.462, 0, -.054), (.462, 0, -.045), .021, seg=6, mat=DARK)]
    # lead-lag damper beside the trailing edge
    o += [K.cyl((.20, -.075, .012), (.36, -.070, .012), .018, seg=18, mat=DARK), K.cyl((.36, -.070, .012), (.47, -.058, .012), .008, seg=12, mat=BARE), K.box((.20, -.058, .012), (.030, .045, .022), .004, DARK), K.box((.478, -.043, .012), (.026, .040, .018), .004, DARK)]
    # pitch horn towards the leading edge
    o += [K.loft([[(x, .030, z) for x, z in ((.205, -.022), (.265, -.022), (.265, .012), (.205, .012))], [(x, .096, z) for x, z in ((.215, -.030), (.245, -.030), (.245, -.012), (.215, -.012))]], DARK), K.cyl((.212, .092, -.021), (.250, .092, -.021), .010, seg=14, mat=BARE)]
    o += K.bolts([(.325, .032 * math.cos(a), .032 * math.sin(a)) for a in np.linspace(.4, math.tau + .4, 7)[:-1]], (1, 0, 0), .005, .008)
    return o


def main_rotor(m):
    H = Vector(D.HUB)
    for i in range(D.BLADES):
        M = Matrix.Translation(H) @ Matrix.Rotation(math.tau * i / D.BLADES, 4, "Z")
        m.part(f"Blade_Main_{i + 1}", [K.transform(x, M) for x in main_blade() + hub_arm()], f"Blade_Main_{i + 1}", "blade", "rotor")
    h = [K.lathe([(0, -.33), (.052, -.33), (.052, -.10), (.100, -.075), (.118, -.055), (.118, .040), (.100, .055), (.060, .065), (.052, .10), (0, .10)], H, (0, 0, 1), 48, DARK)]
    hexa = [(math.cos(a) * .135, math.sin(a) * .135) for a in np.linspace(0, math.tau, 7)[:-1]]
    for z in (.044, -.044):
        h.append(K.transform(K.plate(R(hexa, .03, 5), "xy", 0, .020, .004, DARK), Matrix.Translation(H + Vector((0, 0, z)))))
    for i in range(6):
        a = math.tau * i / 6
        d, t = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        h.append(K.cyl(H + d * .115 + Vector((0, 0, -.058)), H + d * .115 + Vector((0, 0, .062)), .012, seg=14, mat=BARE))
        h.append(K.box(H + d * .085 + Vector((0, 0, .070)), (.05, .022, .016), .003, DARK, Matrix.Rotation(a, 3, "Z")))
        # static droop stop
        h.append(K.box(H + d * .16 + Vector((0, 0, -.056)), (.07, .045, .010), .003, BARE, Matrix.Rotation(a, 3, "Z")))
    # cover dome on its post
    h += [K.cyl(H + Vector((0, 0, .06)), H + Vector((0, 0, .115)), .030, seg=20, mat=DARK), K.lathe([(0, .086), (.300, .076), (.318, .078), (.322, .084), (.300, .098), (.22, .122), (.12, .138), (.04, .143), (0, .144)], H, (0, 0, 1), 64, 0)]
    h += K.bolts(K.ring_points(H + Vector((0, 0, .0905)), (0, 0, 1), .27, 0), (0, 0, 1)) + K.bolts(K.ring_points(H + Vector((0, 0, .138)), (0, 0, 1), .10, 8), (0, 0, 1), .006, .005, DARK)
    m.part("RotorHub", h, "Rotor_Main", "metal_dark", "rotor")
    # rotating swashplate, pitch links and drive scissors
    r = [K.lathe([(.062, .0), (.155, .0), (.165, .008), (.165, .024), (.150, .034), (.075, .034), (.062, .026)], (0, 0, 2.262), (0, 0, 1), 48, DARK)]
    for i in range(6):
        a = math.tau * i / 6
        q = Matrix.Rotation(a, 3, "Z")
        top, bot = H + q @ Vector((.231, .092, -.021)), Vector((0, 0, 2.278)) + q @ Vector((.150, .092, 0))
        ax = (top - bot).normalized()
        r += [K.cyl(bot, top, .0065, seg=12, mat=BARE), K.cyl(bot.lerp(top, .25), bot.lerp(top, .75), .010, seg=12, mat=DARK), K.ellipsoid(top, (.015, .015, .015), 14, DARK), K.ellipsoid(bot, (.015, .015, .015), 14, DARK), K.box(Vector((0, 0, 2.278)) + q @ Vector((.142, .060, 0)), (.040, .060, .020), .004, DARK, q)]
    m.part("Swashplate_Rotating", r, "Swashplate_Rotating", "metal_dark", "rotor", lod=2)
    f = [K.lathe([(.060, 0), (.150, 0), (.158, .006), (.158, .020), (.062, .024)], (0, 0, 2.236), (0, 0, 1), 48, BARE), K.lathe([(.052, -.055), (.060, -.055), (.064, .0), (.060, .02), (.052, .02)], (0, 0, 2.236), (0, 0, 1), 32, DARK)]
    for a in (math.radians(15), math.radians(135), math.radians(255)):
        p = Vector((math.cos(a) * .165, math.sin(a) * .165, 2.246))
        f += [K.box(p - Vector((math.cos(a), math.sin(a), 0)) * .012, (.045, .030, .018), .004, DARK, Matrix.Rotation(a, 3, "Z")), K.ellipsoid(p, (.014, .014, .014), 14, BARE), K.cyl(p, p + Vector((0, 0, -.20)), .008, seg=12, mat=BARE), K.cyl(p + Vector((0, 0, -.06)), p + Vector((0, 0, -.16)), .012, seg=12, mat=0)]
    m.part("Swashplate_Fixed", f, "Swashplate_Fixed", "metal_dark", "rotor", lod=2)
    m.part("Blur_Main", blur_disc(H + Vector((0, 0, -.03)), (0, 0, 1), .45, D.ROTOR_R), "Rotor_Main", "rotor_blur", "fx", fx=True)


def tail_rotor(m):
    H = Vector(D.TAIL_HUB)
    y = Vector((0, 1, 0))
    for i in range(D.TAIL_BLADES):
        d = Vector(tail_dir(i))
        t = y.cross(d)                                         # turning about +Y, this is the way the blade moves
        c0 = H + y * tail_step(i)
        loops = []
        for r in (.150, .17, .21, .26, .45, .64, .70, D.TAIL_R):
            c = D.TAIL_CHORD * float(K.pchip([.15, .19, .26, .70, D.TAIL_R], [.40, .60, 1, 1, .72], r))
            th = float(K.pchip([.15, .26, .72], [.34, .16, .11], r))
            tw = math.radians(6 - 8 * r / D.TAIL_R)
            loops.append([c0 + d * r + t * ((u + c * .27) * math.cos(tw)) + y * (v + (u + c * .27) * math.sin(tw)) for u, v in K.airfoil(c, th, 0, 12)])
        o = [K.loft(loops), K.lathe([(0, .045), (.022, .045), (.026, .052), (.026, .13), (.020, .15), (.018, .185), (0, .185)], c0, d, 20, DARK), K.cyl(c0 + d * .17 - y * .020, c0 + d * .17 + y * .020, .007, seg=6, mat=BARE)]
        o += [K.box(c0 + d * .085 + t * .035 - y * .012, (.022, .05, .016), .003, DARK, Matrix((d, t, y)).transposed()), K.cyl(c0 + d * .085 + t * .058 - y * .012, H + d * .072 + t * .058 - y * .105, .0045, seg=10, mat=BARE)]
        m.part(f"Blade_Tail_{i + 1}", o, f"Blade_Tail_{i + 1}", "blade", "rotor")
    h = [K.lathe([(0, -.075), (.024, -.075), (.024, -.055), (.044, -.048), (.044, .052), (.030, .064), (.020, .085), (0, .088)], H, (0, 1, 0), 28, DARK), K.lathe([(.024, -.125), (.082, -.120), (.086, -.112), (.082, -.102), (.024, -.098)], H, (0, 1, 0), 32, BARE)]
    for i in (0, 2):
        d = Vector(tail_dir(i))
        t = y.cross(d)
        h.append(K.cyl(H + y * tail_step(i) - t * .056, H + y * tail_step(i) + t * .056, .012, seg=14, mat=BARE))
    m.part("TailRotorHub", h, "Rotor_Tail", "metal_dark", "rotor")
    m.part("Blur_Tail", blur_disc(H, (0, 1, 0), .10, D.TAIL_R, 64), "Rotor_Tail", "rotor_blur", "fx", fx=True)


# ---------------------------------------------------------------- hardware
def hardware(m):
    o = []
    # position lights on the sides, in streamlined housings
    for s, mat in ((1, RED), (-1, GREEN)):
        p, n = surf(-.835, 1.05, s)
        o += [K.cyl(p - n * .01, p + n * .034, .024, .021, seg=24, mat=0), K.lathe([(.0205, -.003), (.0205, .006), (.016, .017), (.0, .022), (0, -.003)], p + n * .034 + Vector((0, 0, 0)), n, 20, mat)]
    # fuel filler, right side; ground power socket; static ports; drains
    p, f, u, n = on_surf(-.92, 1.62, -1)
    o += [K.lathe([(0, -.004), (.052, -.004), (.052, .003), (.045, .007), (.040, .005), (0, .005)], p, n, 32, 0), K.box(p + n * .008, (.055, .012, .008), .003, YELLOW, Matrix((f, u, n)).transposed())]
    for s in (1, -1):
        for x, z in ((.70, .78), (-.66, 1.30)):
            p, f, u, n = on_surf(x, z, s)
            o.append(K.lathe([(0, -.003), (.016, -.003), (.016, .0022), (.006, .003), (.004, -.002), (0, -.002)], p, n, 18, BARE))
        # jacking pads and tie-down rings
        p, f, u, n = on_surf(-.30, .70, s)
        o += [K.lathe([(.013, -.004), (.021, -.004), (.021, .004), (.013, .004)], p + n * .017, f, 18, BARE), K.box(p + n * .003, (.040, .030, .012), .003, DARK, Matrix((f, u, n)).transposed())]
        # lower door-step grab handles
        p0, n0 = surf(.02, 1.90, s)
    # antennas: VHF blade on the roof aft of the glass, whip, GPS dome, belly blades and transponder stubs
    ant = [blade_antenna(-2.05, 0, 1.955, .21, .11), blade_antenna(.05 - .30, 0, .612, .17, .10, up=-1), blade_antenna(-.72, .14, .694, .10, .06, up=-1), K.lathe([(0, 0), (.045, 0), (.045, .012), (.030, .024), (0, .027)], (-1.62, 0, 1.984), (0, 0, 1), 28, WHITE if False else 0),
           K.lathe([(0, 0), (.034, 0), (.034, .010), (.022, .019), (0, .021)], (-1.86, 0, 1.966), (0, 0, 1), 24, 0), K.cyl((-1.42, .10, 1.99), (-1.42, .10, 2.012), .012, seg=14, mat=DARK), K.cyl((-1.42, .10, 2.01), (-1.72, .16, 2.52), .0028, .0014, seg=6, bev=0, mat=DARK)]
    ant += [K.cyl((.42, 0, .604), (.42, 0, .565), .010, .007, seg=12, mat=DARK), K.lathe([(0, 0), (.036, 0), (.036, .006), (.030, .010), (.030, .040), (.018, .058), (0, .062)], (.15, 0, .602), (0, 0, -1), 24, RED)]
    m.part("Antennas", ant, "Fuselage", set="hull", lod=1)
    # pitot tube beside the nose fairing, OAT probe, windscreen grab handles
    o += [K.pipe([(1.74, .20, .80), (1.80, .21, .775), (1.86, .21, .770), (2.03, .21, .770)], .0075, 12, DARK), K.lathe([(0, 0), (.0055, 0), (.0055, .035), (.0035, .042), (0, .042)], (2.03, .21, .770), (1, 0, 0), 12, BARE), K.lathe([(0, 0), (.022, 0), (.022, .006), (.010, .010), (0, .01)], (1.735, .195, .802), (.45, .3, -.4), 16, 0)]
    # oil cooler inlet scoop behind the mast fairing and its outlet grille on the right side of the boom fairing
    o += [K.superbox((-1.05, -.262, 1.86), (.20, .050, .115), 5, 0)] + [K.box((-1.05, -.289, 1.82 + k * .020), (.15, .008, .006), .001, DARK) for k in range(5)]
    # engine drain masts and belly access latch row, cargo hook hard point
    o += [K.pipe([(-1.09, y, .83), (-1.12, y, .74), (-1.15, y, .715)], .006, 10, BARE) for y in (-.05, .03, .08)]
    o += [K.superbox((.02, 0, .598), (.17, .13, .030), 6, 0), K.lathe([(.016, -.007), (.030, -.007), (.030, .007), (.016, .007)], (.02, 0, .562), (0, 1, 0), 22, BARE), *K.bolts([(.02 + a, b, .581) for a in (-.06, .06) for b in (-.045, .045)], (0, 0, -1), .007, .005)]
    # hard points on the sides that carry benches, planks and weapons
    for s in (1, -1):
        for x in PLANK_X:
            p, f, u, n = on_surf(x, PLANK_Z, s)
            o += [K.box(p + n * .006, (.075, .085, .018), .005, DARK, Matrix((f, u, n)).transposed()), *K.bolts([p + f * a + u * b + n * .015 for a in (-.025, .025) for b in (-.030, .030)], n, .006, .005)]
    m.part("Hardware", o, "Fuselage", set="hull", lod=1)


PLANK_X, PLANK_Z = (.12, -.42), .80      # fuselage hard points for benches and stores


def collision(m):
    h = m.hull_collision
    ring = lambda x, off, zs: [(x, s * (half_width(x, z) + off), z) for z in zs for s in (1, -1)]
    # floor pan, roof, firewall and nose as separate convex pieces, door openings left free
    h("Floor", [(x, y, z) for x in (1.35, -.8) for y in (-.52, .52) for z in (.62, .80)], use="Cabin floor and belly")
    h("NosePan", [(1.35, -.40, .70), (1.35, .40, .70), (1.35, -.42, 1.25), (1.35, .42, 1.25), (1.72, .22, .95), (1.72, -.22, .95), (1.84, 0, 1.2), (1.70, .2, 1.45), (1.70, -.2, 1.45), (1.45, .3, 1.5), (1.45, -.3, 1.5)], use="Nose")
    h("Windscreen", [(1.45, .3, 1.5), (1.45, -.3, 1.5), (1.72, .15, 1.45), (1.72, -.15, 1.45), (1.05, .42, 1.78), (1.05, -.42, 1.78), (1.0, .38, 1.72), (1.0, -.38, 1.72), (.9, .2, 1.97), (.9, -.2, 1.97)], use="Upper glazing")
    h("Roof", [(x, s * w, z) for x, w, z in ((1.0, .2, 1.92), (.9, .42, 1.80), (-.8, .42, 1.76), (-.8, .2, 1.90), (.2, .3, 2.04), (-.4, .3, 2.03)) for s in (1, -1)], use="Roof")
    for s, n in ((1, "L"), (-1, "R")):
        h("Post_" + n, [(x, s * y, z) for x in (.10, -.0) for y, z in ((.52, .8), (.70, 1.1), (.71, 1.3), (.60, 1.7), (.40, 1.9), (.45, 1.85))], use="Post between the doors")
        h("Strut_F" + n, [tuple(p + Vector((dx, 0, 0))) for p in strut_points("F", s) for dx in (-.06, .06)] + [tuple(p + Vector((0, .04, 0))) for p in strut_points("F", s)], use="Skid strut")
        h("Strut_R" + n, [tuple(p + Vector((dx, 0, 0))) for p in strut_points("R", s) for dx in (-.06, .06)] + [tuple(p + Vector((0, .04, 0))) for p in strut_points("R", s)], use="Skid strut")
        m.box_collision("Skid_" + n, (.50, s * .96, .05), (2.35, .09, .10), use="Skid tube")
        for d, x0, x1, z0, z1 in ((("Door_Left" if s > 0 else "Door_Right"), .08, .97, .95, 1.86), (("Door_Left_Rear" if s > 0 else "Door_Right_Rear"), -.74, .02, .88, 1.76)):
            h(d, [(x, s * (half_width(x, z) + o), z) for x in (x0 + .05, x1 - .05) for z in (z0, 1.3, z1) for o in (0, -.03)], d, d, use="Door")
    h("EngineBay", [p for x, zs in ((-.80, (.72, 1.0, 1.35, 1.7, 1.88)), (-1.25, (.87, 1.2, 1.6)), (-1.70, (1.08, 1.17, 1.33))) for p in ring(x, 0, zs)], use="Engine bay")
    h("MastFairing", [(x, s * w, z) for x, w in ((.33, .26), (-.45, .26), (-1.3, .15)) for z in (1.95, 2.26) for s in (1, -1)], use="Mast fairing")
    h("BoomRoot", [(x, s * w, z) for x, w, z0, z1 in ((-1.2, .27, 1.5, 2.0), (-2.36, .14, 1.66, 1.93)) for z in (z0, z1) for s in (1, -1)], use="Boom fairing")
    h("Boom", [(x, a * r, c + b * r) for x, r, c in ((-2.36, .13, 1.80), (-4.7, .09, 1.835)) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, .7), (.7, -.7), (-.7, -.7))], use="Tail boom")
    h("FinUpper", [(x, y, z) for x, z in ((-3.98, 1.88), (-4.62, 1.88), (-4.55, 2.8), (-4.88, 2.8)) for y in (-.03, .03)], use="Upper fin")
    h("FinLower", [(x, y, z) for x, z in ((-3.98, 1.78), (-4.45, 1.78), (-4.28, 1.17), (-4.50, 1.17)) for y in (-.03, .03)], use="Lower fin")
    m.box_collision("Tailplane", (-4.70, 0, 2.835), (.40, 1.62, .06), use="Tailplane")
    m.box_collision("Mast", (0, 0, 2.35), (.24, .24, .62), use="Rotor mast and hub")


VIEWS = {
    "left": ((0 - 1.5, 30, 1.45), (-1.5, 0, 1.45), 50, 7.6), "right": ((-1.5, -30, 1.45), (-1.5, 0, 1.45), 50, 7.6), "front": ((30, 0, 1.45), (0, 0, 1.45), 50, 5.6), "rear": ((-30, 0, 1.45), (0, 0, 1.45), 50, 5.6),
    "top": ((-1.2, 0, 30), (-1.2, 0, 0), 50, 9.4), "bottom": ((-1.2, 0, -20), (-1.2, 0, 0), 50, 9.4, {"ground": False}),
    "front34": ((5.6, 4.6, 2.2), (-.55, 0, 1.35), 42, None), "rear34": ((-7.2, 4.4, 2.8), (-1.6, 0, 1.45), 45, None), "nose": ((3.6, 1.7, 1.6), (.7, 0, 1.35), 45, None), "hub": ((1.3, 1.5, 3.0), (0, 0, 2.38), 50, None),
    "tail": ((-6.3, 2.2, 2.5), (-4.55, 0, 2.05), 48, None), "engine": ((-1.9, 2.0, .75), (-1.25, 0, 1.15), 55, None, {"pose": {"engine_door_left": 95, "engine_door_right": 95}}), "skid": ((1.9, 2.2, .8), (.4, .7, .4), 45, None), "side_close": ((.2, 3.4, 1.5), (.0, 0, 1.35), 42, None),
    "doors_open": ((2.2, 3.6, 1.7), (.2, 0, 1.3), 40, None, {"pose": {"door_left": 95, "door_left_rear": 100}}),
}
PARKED = {"rotor": 0, "rotor_tail": 20}


def paint(c):
    from fc.canvas import MARK, RED_INK, WHITE_INK, YELLOW_INK, lin, smooth, fbm
    sh = c.at("Shell")
    side = lambda P, N: np.abs(N[:, 1]) > .3
    body = c.at("Shell", mat="paint")
    # frames, skin laps and belly panels, following the riveted structure of the real cabin
    c.plane(body, "x", [-.79], rivets=.030)
    c.plane(body, "x", [1.06], rivets=.030, seam=False)
    c.plane(c.at("Shell", mat="paint", where=lambda P, N: (P[:, 2] < .92) & (P[:, 0] > -.79)), "x", [-.52, -.16, .22, .60, .98], rivets=.028, seam=False)
    c.plane(c.at("Shell", mat="paint", where=lambda P, N: (P[:, 2] < 1.0) & (P[:, 0] < 1.3)), "z", [.86], rivets=.028)
    c.plane(c.at("Shell", mat="paint", where=lambda P, N: P[:, 2] < .75), "y", [-.24, .24], rivets=.030)
    c.plane(c.at("Shell", mat="paint", where=lambda P, N: (P[:, 2] > 1.80) & (P[:, 0] < .3)), "y", [-.20, .20], rivets=.030)
    c.plane(c.at("Shell", mat="paint", where=lambda P, N: (P[:, 0] < -.85) & (P[:, 2] > 1.4)), "x", [-1.15, -1.50, -1.92], rivets=.028)
    c.plane(c.at("Shell", mat="paint", where=lambda P, N: (P[:, 0] < -.85) & (P[:, 2] > 1.4)), "z", [1.68], rivets=.028, seam=False)
    c.plane(c.at("Shell", mat="paint", where=lambda P, N: P[:, 0] < -1.60), "x", [-1.655], rivets=.024, seam=False)
    for poly in ([(-.86, 1.46), (-1.06, 1.46), (-1.06, 1.60), (-.86, 1.60)], [(-1.24, 1.74), (-1.44, 1.74), (-1.44, 1.88), (-1.24, 1.88)], [(.25, .66), (.55, .66), (.55, .80), (.25, .80)], [(-.45, .67), (-.70, .67), (-.70, .80), (-.45, .80)]):
        c.outline(c.at("Shell", mat="paint", where=side), poly, rivets=.030, inset=.012, corner=.02)
    for x0, x1 in ((.62, .92), (.16, .50), (-.26, -.60)):
        c.outline(c.at("Shell", mat="paint", where=lambda P, N: N[:, 2] < -.7), [(x0, -.15), (x1, -.15), (x1, .15), (x0, .15)], "top", rivets=.034, inset=.012)
    # screws round every pane, closely spaced like the photographs show
    for part, polys in (("Glazing_Strips", (PANE_UP, PANE_LO)), ("Door_*", (WIN_F, WIN_A))):
        for q in polys:
            c.outline(c.at(part, mat="paint", where=side), K.offset_poly(q, .012), rivets=.033, inset=0, tone=False) if False else screws(c, c.at(part, mat="paint"), K.offset_poly(q, .012))
    g = c.at("Glazing_Strips", mat="paint", where=lambda P, N: (np.abs(P[:, 1]) < .06) & (P[:, 2] > 1.5))
    c.plane(g, "y", [-.018, .018], rivets=.034, seam=False)
    c.plane(c.at("NoseFairing", mat="paint"), "y", [-.150, .150], rivets=.036, seam=False)
    c.plane(c.at("NoseFairing", mat="paint", where=lambda P, N: P[:, 2] > 1.2), "z", [1.505], rivets=.030, seam=False)
    ed = c.at("EngineDoor_*", mat="paint")
    screws(c, ed, engine_door_poly(-.022), .040)
    c.plane(ed, "x", [-1.24], rivets=.030, seam=False)
    # boom, fins, tailplane, mast fairing
    bo = c.at("TailBoom", mat="paint", where=lambda P, N: np.abs(N[:, 0]) < .5)
    c.plane(bo, "x", [-2.62, -3.20, -3.80, -4.38], rivets=.024)
    c.plane(bo, "x", [-2.90, -3.50, -4.10], rivets=.024, seam=False)
    c.plane(c.at("TailBoom", mat="paint", where=lambda P, N: P[:, 2] < 1.83), "y", [0], rivets=.026)
    f = c.at("Fins", mat="paint", where=side)
    for a, b in (((-4.07, 1.99), (-4.655, 1.99)), ((-4.24, 2.24), (-4.74, 2.24)), ((-4.40, 2.50), (-4.82, 2.50)), ((-4.05, 1.60), (-4.46, 1.60)), ((-4.17, 1.38), (-4.47, 1.38)), ((-4.16, 1.92), (-4.62, 2.76)), ((-4.34, 1.90), (-4.72, 2.76)), ((-4.18, 1.72), (-4.36, 1.22))):
        c.outline(f, [a, b], rivets=.026, inset=0, closed=False)
    tp = c.at("Tailplane", mat="paint", where=lambda P, N: np.abs(P[:, 1]) < .78)
    c.plane(tp, "y", [-.60, -.40, -.20, .20, .40, .60], rivets=.024, seam=False)
    c.plane(tp, "x", [-4.62, -4.78], rivets=.024, seam=False)
    mf = c.at("MastFairing", mat="paint")
    c.plane(mf, "x", [.16, -.28, -.78, -1.14], rivets=.028)
    c.plane(mf, "z", [2.045, 2.225], rivets=.028, seam=False)
    st = c.at("Skids", mat="paint")
    c.plane(st, "z", [.62, .28], rivets=.022, seam=False)
    for grp in (body, bo, mf, ed):
        c.cells(grp, "x", [-3.8, -3.2, -2.62, -1.92, -1.5, -.79, -.28, .16, 1.06], .8)
    # non-slip patches: skid tops and belly step
    # stencils. Letters use the marking colour so they follow the paint scheme
    both_ = ("left", "right")
    for v in both_:
        c.text(c.at("TailBoom", mat="paint"), ["UNITED STATES", "ARMY"], (-3.232, 1.822), .036, v)
        c.text(c.at("Fins", mat="paint"), ["11-25368"], (-4.45, 2.30), .055, v, angle=0)
        c.text(c.at("MastFairing", mat="paint"), ["368"], (-.60, 2.135), .110, v)
        c.text(c.at("TailBoom", mat="paint"), ["DANGER", "TAIL ROTOR"], (-4.12, 1.826), .026, v, colour=RED_INK)
        c.text(c.at("EngineDoor_*", mat="paint"), ["ENGINE ACCESS", "LATCH BOTH SIDES"], (-1.24, 1.315), .013, v)
        c.text(c.at("Shell", mat="paint"), ["EXTERNAL POWER 28 VDC"], (-.98, 1.44), .012, v)
        c.text(c.at("Shell", mat="paint"), ["HOT EXHAUST", "KEEP CLEAR"], (-1.44, 1.435), .016, v, colour=RED_INK)
        c.text(c.at("Shell", mat="paint"), ["JACK POINT"], (-.30, .755), .012, v), c.text(c.at("Shell", mat="paint"), ["NO STEP"], (.80, .765), .016, v)
        for x in PLANK_X:
            c.text(c.at("Shell", mat="paint"), ["MAX LOAD 450 LB"], (x, .872), .010, v)
        for n in ("Door_Left", "Door_Right"):
            c.text(c.at(n, mat="paint"), ["PULL TO OPEN"], (.36, .975), .012, v), c.text(c.at(n + "_Rear", mat="paint"), ["PULL TO OPEN"], (-.46, 1.115), .012, v)
            c.text(c.at(n + "_Rear", mat="paint"), ["EMERGENCY EXIT", "PUSH WINDOW"], (-.35, 1.17), .012, v, colour=YELLOW_INK)
    c.text(c.at("Shell", mat="paint"), ["JET A / JP-8", "64 US GAL"], (-.92, 1.715), .013, "right"), c.text(c.at("Shell", mat="paint"), ["GROUND HERE"], (-1.02, 1.625), .010, "right")
    # caution stripes at the edge of the tail rotor guard and on the stinger
    i = c.at("Fins", where=lambda P, N: P[:, 2] < 1.13)
    c.blend(i, RED_INK, .9 * (np.sin(c.P[i, 2] * 100) > 0))
    i = c.at("WireCutter_Lower", mat="paint", where=lambda P, N: P[:, 2] < .47)
    c.blend(i, RED_INK, .9)
    # erosion strip and wear on every blade
    H = np.array(D.HUB)
    for k in range(D.BLADES):
        a = math.tau * k / D.BLADES
        c.blade(f"Blade_Main_{k + 1}", H, (math.cos(a), math.sin(a), 0), (0, 0, 1), strip=(.17, .992), cover=.09, tip=(.955, 1.01, YELLOW_INK))
        c.blend(c.at(f"Blade_Main_{k + 1}", mat="blade", where=lambda P, N, a=a: (P[:, 0] * math.cos(a) + P[:, 1] * math.sin(a)) < .93), lin("8d8a80"), .55, .5)
    for k in range(D.TAIL_BLADES):
        d = tail_dir(k)
        r = c.blade(f"Blade_Tail_{k + 1}", np.array(D.TAIL_HUB) + np.array([0, tail_step(k), 0]), d, (0, 1, 0), strip=(.30, .99), cover=.10)
        i = c.at(f"Blade_Tail_{k + 1}", mat="blade")
        q = np.linalg.norm(c.P[i] - np.array(D.TAIL_HUB, np.float32), axis=1) / D.TAIL_R
        c.blend(i, RED_INK, .9 * ((q > .62) & (q < .74))), c.blend(i, WHITE_INK, .85 * (((q > .74) & (q < .86)) | (q < .62) & (q > .50)))
        c.blend(i, RED_INK, .9 * (q > .94))
    i = c.at("Tailplane", mat="paint", where=lambda P, N: np.abs(P[:, 1]) > .78)


def screws(c, i, poly, pitch=.034):
    """A row of screws along an outline, without a panel gap."""
    from fc.canvas import np as _np
    if not len(i):
        return
    line = c.line.copy()
    c.outline(i, poly, rivets=pitch, inset=0, tone=False)
    c.line[:] = line


def late(c):
    from fc.canvas import fbm, lin, smooth
    # exhaust film on the tail, fuel stain under the filler, oil weeps under the gearboxes, scuffs where boots and hands go
    c.soot(c.at("Shell", "EngineDoor_*", "TailBoom", "Fins", mat="paint"), (-1.92, 0, 1.22), 2.3, .20, .62)
    i = c.at("Shell", mat="paint", where=lambda P, N: (P[:, 1] < -.2) & (P[:, 2] < 1.60) & (np.abs(P[:, 0] + .92) < .10) & (P[:, 2] > .9))
    c.blend(i, lin("23231e"), .45 * smooth(.09, .0, np.abs(c.P[i, 0] + .92)) * smooth(.35, .7, fbm(c.P[i], (20, 20, 2), 3, 41)) * smooth(.95, 1.6, c.P[i, 2]), .42)
    i = c.at("TailBoom", "Fins", mat="paint", where=lambda P, N: (P[:, 0] < -4.3) & (P[:, 2] < 1.86) & (P[:, 2] > 1.2))
    c.blend(i, lin("24221d"), .55 * smooth(-4.25, -4.6, c.P[i, 0]) * smooth(.45, .75, fbm(c.P[i], (14, 14, 2.4), 4, 43)), .38)
    i = c.at("MastFairing", "Shell", mat="paint", where=lambda P, N: (P[:, 2] > 1.95) & (np.abs(P[:, 0]) < .8) & (P[:, 0] < .35))
    c.blend(i, lin("22211c"), .40 * smooth(.48, .78, fbm(c.P[i], (8, 8, 2), 4, 44)), .45)
    i = c.at("Shell", mat="paint", where=lambda P, N: (P[:, 2] > .72) & (P[:, 2] < .96) & (np.abs(P[:, 1]) > .4) & (P[:, 0] > -.8) & (P[:, 0] < 1))
    c.blend(i, lin("8a8576"), .42 * smooth(.50, .74, fbm(c.P[i], (6, 6, 22), 4, 45)), .58)                    # boot scuffs below the doors
    i = c.at("Skids", mat="metal_dark", where=lambda P, N: P[:, 2] < .10)
    c.blend(i, lin("8d8a83"), .85 * smooth(.035, .010, c.P[i, 2]) * smooth(.25, .6, fbm(c.P[i], (8, 40, 40), 4, 46)), .40, 1)    # shoes ground bright
    c.blend(i, lin("7d7058"), .45 * smooth(.09, .02, c.P[i, 2]) * smooth(.4, .7, fbm(c.P[i], 12, 4, 47)), .85, 0)
