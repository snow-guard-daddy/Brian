"""CH-47F exterior: shell, glazing, doors, sponsons, pylons, engines, rotors, landing gear and everything bolted to the outside.

Level body frame, metres: +X forward, +Y left, +Z up. Shared positions come from ch47_dims.
The shell is one structured loft. Ahead of x = 4.6 its stations lean back with the windscreen, so every window post runs along a row of vertices.
A station is named s: the x at which it crosses the height LEAN_Z. Curves were traced from the Vertipedia three-view and scaled to the published length.
Other sub-modules can use section(x), half_width(x, z), underside(x, y) and OPENING to meet the shell.
"""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import ch47_dims as D
from fc import kit as K
from fc import rig, shapes
from fc.canvas import MARK, PAINT, fbm, lin, smooth
from fc.model import BARE, COPPER, DARK, GREEN, INTERIOR, RED, REDPAINT, RUBBER, SCREEN, SEAL, WHITE, YELLOW

def box(center, size, bev=0.0, mat=0, rot=None, seg=None):
    """Small parts get one bevel segment: nobody sees the second."""
    big = sorted(size)[1]
    return K.box(center, size, 0 if big < .013 else bev, mat, rot, (2 if big > .11 else 1) if seg is None else seg)


def cyl(p0, p1, r, r1=None, seg=24, bev=.004, mat=0):
    """Round bar; thin ones lose their chamfer and a few sides."""
    if r < .0125:
        return K.pipe([p0, p1], r if r1 is None or r1 == r else (r + r1) / 2, min(seg, 6 if r < .008 else 8), mat)
    return K.cyl(p0, p1, r, r1, seg if r > .05 else min(seg, 14), 0 if r < .02 else bev, mat)


def bolts(points, axis, r=.006, h=.004, mat=BARE):
    """Hex heads without a hidden bottom face: 10 triangles each."""
    a = Vector(axis).normalized()
    u, w, _ = K._frame(a)
    vs, F = [], []
    for p in points:
        n = len(vs)
        vs += [Vector(p) + a * t + (u * math.cos(math.tau * i / 6) + w * math.sin(math.tau * i / 6)) * q for t, q in ((-h * .5, r), (h, r * .92)) for i in range(6)]
        F += [(n + i, n + (i + 1) % 6, n + 6 + (i + 1) % 6, n + 6 + i) for i in range(6)] + [tuple(n + 6 + i for i in range(6))]
    me = bpy.data.meshes.new("bolts")
    me.from_pydata([tuple(v) for v in vs], [], F)
    for f in me.polygons:
        f.material_index = mat
        f.use_smooth = True
    ob = bpy.data.objects.new("bolts", me)
    bpy.context.scene.collection.objects.link(ob)
    return [ob]


def lathe(profile, p, n, seg=24, mat=0):
    """Turned part with no more sides than its size deserves."""
    r = max(a for a, _ in profile)
    return K.lathe(profile, p, n, min(seg, 14 if r < .045 else 18 if r < .10 else 22 if r < .135 else 28 if r < .24 else 32 if r < .33 else 60), mat)


def pillow(center, size, n=5.0, mat=0, rot=None, seg=16):
    return K.superbox(center, size, n, mat, rot, 18 if max(size) > .18 else 12)


V, R3 = Vector, lambda deg, ax: Matrix.Rotation(math.radians(deg), 3, ax)
SKIN = .040                                     # shell thickness: skin, stringers and inner sheet together
LEAN, LEAN_Z = .45, 2.24                        # windscreen slope: metres aft per metre up
POST_S, SCREEN_S, HEADER_Z = 6.84, 7.19, 2.84   # window post, front of the windscreen, top edge of the glass
SPLIT = (2.20, -3.07)                           # texture sets change at these skin joints

# ---------------------------------------------------------------- shell curves: (station, value)
TOP = [(6.84, 3.10), (6.65, 3.14), (6.45, 3.165), (6.0, 3.21), (5.6, 3.235), (4.6, 3.24), (-5.4, 3.24), (-5.93, 3.21), (-6.27, 3.17), (-6.70, 3.08), (-7.15, 2.97),
       (-7.50, 2.86), (-7.78, 2.745), (-7.93, 2.665)]
BOTTOM = [(7.7355, 1.85), (7.69, 1.68), (7.61, 1.55), (7.424, 1.39), (7.186, 1.26), (6.838, 1.14), (6.4285, 1.03), (6.05, .955), (5.668, .90), (5.4, .86), (5.0, .815), (4.6, .80), (-4.12, .80),
          (-4.48, .84), (-5.28, .97), (-5.85, 1.17), (-6.416, 1.41), (-6.884, 1.67), (-7.163, 1.88), (-7.424, 2.11), (-7.64, 2.34), (-7.829, 2.55), (-7.93, 2.61)]
HALF = [(7.7355, .001), (7.725, .16), (7.70, .32), (7.64, .56), (7.56, .74), (7.48, .85), (7.27, 1.02), (7.05, 1.12), (6.84, 1.185), (6.69, 1.21), (6.43, 1.24), (5.91, 1.27), (5.5, 1.28), (-4.6, 1.28), (-5.5, 1.265),
        (-6.27, 1.205), (-6.9, 1.10), (-7.4, .97), (-7.62, .86), (-7.80, .66), (-7.90, .40), (-7.93, .24)]
MIDDLE = [(7.7355, 1.85), (7.45, 1.90), (7.2, 1.99), (7.0, 2.10), (6.84, 2.22), (6.4, 2.20), (-4.1, 2.20), (-5.5, 2.25), (-6.4, 2.35), (-7.2, 2.50), (-7.6, 2.60), (-7.93, 2.64)]
N_TOP = [(6.84, 3.4), (-5.5, 3.4), (-6.5, 2.9), (-7.4, 2.4), (-7.93, 2.0)]
N_LOW = [(7.7355, 2.0), (7.3, 2.3), (6.84, 2.9), (6.4, 3.4), (5.6, 4.6), (4.6, 6.0), (-4.2, 6.0), (-5.0, 5.0), (-6.3, 4.2), (-7.2, 3.0), (-7.93, 2.0)]
DECK = [(7.7355, 1.85), (7.725, 1.93), (7.694, 2.02), (7.591, 2.165), (7.407, 2.30), (7.197, 2.40), (6.84, 2.47)]      # nose deck on the centreline
N_DECK = [(7.7355, 2.0), (7.4, 2.15), (6.84, 2.3)]
PLAN = [(0, 7.202), (.24, 7.19), (.5, 7.145), (.8, 7.055), (1.0, 6.965), (1.10, 6.91), (1.155, 6.87), (1.185, 6.84)]     # windscreen seen along its slope: half-width -> station
CREST = [(6.84, 3.10), (7.0, 3.078), (7.09, 3.052), (7.135, 3.012), (7.165, 2.955), (7.185, 2.90), (7.194, 2.872), (7.202, 2.860)]        # roof line above the windscreen


def cv(tab, x):
    a = np.array(tab, float)
    a = a[np.argsort(a[:, 0])]
    return K.pchip(a[:, 0], a[:, 1], x)


def lean(s):
    return LEAN * float(smooth(4.6, 6.2, s))


def _arc(hw, z0, h, n, a0, a1, count):
    """Evenly spaced points on part of a super-ellipse quarter. Angle 0 is the widest point; h may be negative."""
    a = np.linspace(a0, a1, 600)
    p = np.column_stack([hw * np.abs(np.cos(a)) ** (2 / n), z0 + h * np.abs(np.sin(a)) ** (2 / n)])
    p[np.isclose(a, math.pi / 2), 0] = 0
    return K._resample(p, count)


NT, NM, ND, NL = 12, 7, 9, 19          # points per half station: roof, window band, nose deck, lower side


def _body(s):
    """Right half... left half (y > 0) of one station ahead of the tail, from the roof centreline down to the keel: roof, window band, lower side."""
    hw, zm, zt, zb = float(cv(HALF, s)), float(cv(MIDDLE, s)), float(cv(TOP, s)), float(cv(BOTTOM, s))
    nu, nl, h = float(cv(N_TOP, s)), float(cv(N_LOW, s)), zt - zm
    f = (HEADER_Z - zm) / h if s > -4.1 else .615
    ah = math.asin(f ** (nu / 2))
    return _arc(hw, zm, h, nu, ah, math.pi / 2, NT)[::-1], _arc(hw, zm, h, nu, 0, ah, NM)[::-1], _arc(hw, zm, zb - zm, nl, 0, math.pi / 2, NL)


def section(x, count=None):
    """Outline (y, z) of the shell's left half where stations are square to x (x < 4.6): roof centreline to keel."""
    t, m, l = _body(x)
    return np.vstack([t, m[1:], l[1:]])


def half_width(x, z):
    p = section(x)
    i = np.argsort(p[:, 1])
    return float(np.interp(z, p[i, 1], p[i, 0]))


def underside(x, y):
    p = _body(x)[2]
    return float(np.interp(abs(y), p[::-1, 0], p[::-1, 1]))


def OPENING(x):
    """Half-width of the ramp and cargo door opening in the shell's underside (x from RAMP_HINGE to CARGO_DOOR_TOP)."""
    return float(np.interp(x, [-7.72, -7.45, -6.95, -6.35, -4.0], [.70, .86, 1.0, 1.135, 1.135]))


def outer():
    """The closed outside surface, without any openings."""
    st = []                                            # (points of the left half, station)
    aft = [-7.93, -7.915, -7.88, -7.83, -7.76, -7.68, -7.58, -7.46, -7.3, -7.12, -6.9, -6.7, -6.5, -6.27, -6.0, -5.7, -5.4, -5.1, -4.8, -4.5, -4.12, -3.07, -2.0, -.9, .2, 1.2, 2.2, 3.1, 4.0]
    for s in aft + list(np.linspace(4.6, 6.0, 9)) + list(np.linspace(6.14, POST_S, 6)):
        t, m, l = _body(s)
        st.append((np.vstack([t, m, np.repeat(m[-1:], ND, 0), l]), s))
    t0, m0, l0 = _body(POST_S)
    w0 = float(cv(HALF, POST_S))

    def nose(s, w):
        hw, zm, zd, nd = float(cv(HALF, s)), float(cv(MIDDLE, s)), float(cv(DECK, s)), float(cv(N_DECK, s))
        deck = lambda y: zm + (zd - zm) * max(0, 1 - (y / hw) ** nd) ** (1 / nd)
        d = _arc(hw, zm, zd - zm, nd, 0, math.acos(min(1, max(0, w / hw)) ** (nd / 2)), ND)[::-1]
        low = _arc(hw, zm, float(cv(BOTTOM, s)) - zm, float(cv(N_LOW, s)), 0, math.pi / 2, NL)
        if w <= 0 and s > SCREEN_S + .02:
            return np.vstack([np.repeat([[0, zd]], NT + NM, 0), d, low])
        r, q = w / w0, (float(cv(CREST, s)) - HEADER_Z) / (float(cv(CREST, POST_S)) - HEADER_Z)
        t, m = t0.copy(), m0.copy()
        t[:, 0] *= r
        t[:, 1] = HEADER_Z + (t[:, 1] - HEADER_Z) * q
        b = deck(w)
        m[:, 1] = HEADER_Z - (HEADER_Z - m[:, 1]) / (HEADER_Z - m[-1, 1]) * (HEADER_Z - b)
        m[:, 0] *= r
        return np.vstack([t, m, d, low])
    for w in (1.172, 1.155, 1.13, 1.10, 1.05, 1.0, .9, .8, .65, .5, .38, .24, 0):
        s = float(cv(PLAN, w))
        st.append((nose(s, w), s))
    closed = len(st) - 1                               # from here on the windscreen is behind us
    for s in list(np.linspace(7.23, 7.5, 6)) + [7.56, 7.615, 7.66, 7.692, 7.714, 7.729, 7.7355]:
        st.append((nose(s, 0), s))
    st[-1][0][:] = (0, st[-1][0][0, 1])                # the nose closes in one point
    n = NT + NM + ND + NL
    vs, F = [], []
    for p, s in st:
        half = [(s - lean(s) * (z - LEAN_Z), y, z) for y, z in p]
        vs += half + [(x, -y, z) for x, y, z in half[::-1]]
    N = 2 * n
    for i in range(len(st) - 1):
        for j in range(N):
            top = j < NT + NM - 1 or N - 1 - j < NT + NM or j == N - 1
            if i >= closed and top:
                continue
            a, b = i * N, (i + 1) * N
            F.append((a + j, a + (j + 1) % N, b + (j + 1) % N, b + j))
    F.append(tuple(range(N))[::-1])
    ob = K.new_obj("outer", vs, F)
    return weld(ob)


def weld(ob, d=1.5e-5):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=d)
    bmesh.ops.dissolve_degenerate(bm, dist=d, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bad = [e for e in bm.edges if len(e.link_faces) != 2]
    if bad:
        print("  open edges:", len(bad), [tuple(round(c, 2) for c in e.verts[0].co) for e in bad[:4]])
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def grown(ob, d, mat=None):
    """Copy of a closed surface moved d along its normals (negative = inwards)."""
    c = K.copy(ob)
    bm = bmesh.new()
    bm.from_mesh(c.data)
    bm.normal_update()
    mv = [(v, v.normal * d * min(1.6, v.calc_shell_factor())) for v in bm.verts]
    for v, o in mv:
        v.co += o
    if mat is not None:
        for f in bm.faces:
            f.material_index = mat
    bm.to_mesh(c.data)
    bm.free()
    return c


def thinned(ob, ratio):
    """Same closed surface with fewer faces, for sides nobody sees up close."""
    c = K.copy(ob)
    d = c.modifiers.new("d", "DECIMATE")
    d.ratio = ratio
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(c.evaluated_get(dg))
    c.modifiers.clear()
    c.data = me
    return c


def drop(ob, test):
    """Delete faces nobody can see. test(centre, normal) -> True to delete."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.normal_update()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if test(f.calc_center_median(), f.normal)], context="FACES")
    bm.to_mesh(ob.data)
    bm.free()
    return ob


# ---------------------------------------------------------------- placing things on curved skin
class Surf:
    """Finds points and normals on a closed surface."""

    def __init__(self, *obs):
        v, f = [], []
        for ob in obs:
            n = len(v)
            v += [p.co.copy() for p in ob.data.vertices]
            f += [[n + i for i in q.vertices] for q in ob.data.polygons]
        self.t = BVHTree.FromPolygons(v, f)

    def cast(self, o, d):
        p, n, _, _ = self.t.ray_cast(V(o), V(d).normalized())
        if p is None:
            raise ValueError(f"nothing there: {tuple(o)} {tuple(d)}")
        return p, (n if n.dot(V(d)) < 0 else -n)

    def side(self, x, z, s=1):
        return self.cast((x, s * 4, z), (0, -s, 0))

    def top(self, x, y, z=9):
        return self.cast((x, y, z), (0, 0, -1))

    def under(self, x, y):
        return self.cast((x, y, -2), (0, 0, 1))


def frame(n, up=(0, 0, 1)):
    """Rotation whose local z is n and whose local y is as close to `up` as possible."""
    z = V(n).normalized()
    y = V(up) - z * z.dot(V(up))
    y = y.normalized() if y.length > 1e-3 else V((1, 0, 0))
    return Matrix((y.cross(z), y, z)).transposed()


def pad(hit, w, h, t, bev=.003, mat=0, up=(0, 0, 1), turn=0, sink=.006, seg=2, at=(0, 0)):
    """Box lying on a surface: w along the skin, h up it, t proud of it. at: shift along the skin."""
    p, n = hit
    m = frame(n, up) @ R3(turn, "Z")
    return slab(p + m @ V((at[0], at[1], 0)), m, w, h, t, bev, mat, sink)


def slab(p, m, w, h, t, bev=.003, mat=0, sink=.006):
    """Chamfered plate without a hidden underside."""
    e = min(bev, t * .8)
    rows = [(w / 2, h / 2, -sink)] + ([(w / 2, h / 2, t - e)] if t > .008 else []) + [(w / 2 - e, h / 2 - e, t)]
    v = [p + m @ V((a * x, b * y, z)) for x, y, z in rows for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    k = len(rows)
    F = [(4 * j + i, 4 * j + (i + 1) % 4, 4 * j + 4 + (i + 1) % 4, 4 * j + 4 + i) for j in range(k - 1) for i in range(4)] + [tuple(4 * (k - 1) + i for i in range(4))]
    me = bpy.data.meshes.new("slab")
    me.from_pydata([tuple(q) for q in v], [], F)
    for f in me.polygons:
        f.material_index = mat
    ob = bpy.data.objects.new("slab", me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def knob(hit, r, t, mat=0, seg=16, bev=.003, r1=None, sink=.006):
    p, n = hit
    return cyl(p - n * sink, p + n * t, r, r1, seg, bev, mat)


def to(ob, m):
    return K.transform(ob, m)


def flat(objs):
    return [x for o in objs for x in (flat(o) if isinstance(o, (list, tuple)) else [o])]


def mirrored(objs):
    return [K.mirror_y(o) for o in flat(objs)]


def handle(hit, L=.16, h=.045, r=.008, mat=DARK, up=(0, 0, 1), turn=0):
    """Grab handle with two feet."""
    p, n = hit
    m = frame(n, up) @ R3(turn, "Z")
    q = lambda a, b: p + m @ V((0, a, b))
    return [K.pipe([q(-L / 2, -.01), q(-L / 2, h * .7), q(-L / 2 + h * .3, h), q(L / 2 - h * .3, h), q(L / 2, h * .7), q(L / 2, -.01)], r, 8, mat)] + [cyl(q(e * L / 2, -.004), q(e * L / 2, .005), r * 2.2, seg=12, mat=mat, bev=.002) for e in (1, -1)]


def hinge(hit, L=.10, r=.009, mat=DARK, up=(0, 0, 1), leaf=.032):
    """Butt hinge: knuckle and two leaves with screws. The pin lies along `up`."""
    p, n = hit
    m = frame(n, up)
    o = [cyl(p + m @ V((0, -L / 2, r * .6)), p + m @ V((0, L / 2, r * .6)), r, seg=10, mat=mat, bev=.002), slab(p, m, leaf * 2, L * .94, .0045, .0015, mat)]
    o += bolts([p + m @ V((e * leaf * .62, f * L * .3, .0045)) for e in (1, -1) for f in (1, -1)], n, .0045, .002, BARE)
    return o


def latch(hit, up=(0, 0, 1), w=.075, h=.034, mat=DARK):
    """Flush paddle latch."""
    p, n = hit
    m = frame(n, up)
    return [slab(p, m, w, h, .0045, .003, 0), slab(p + m @ V((-w * .08, 0, 0)), m, w * .66, h * .56, .0085, .003, mat), *bolts([p + m @ V((w * .33, 0, .004))], n, h * .2, .004, BARE)]


def screen(center, size, m, bars=(6, 9), r=.0022, mat=DARK):
    """Wire guard over an opening."""
    w, h = size
    c = V(center)
    return [cyl(c + m @ V((x, -h / 2, 0)), c + m @ V((x, h / 2, 0)), r, seg=5, mat=mat, bev=0) for x in np.linspace(-w / 2, w / 2, bars[0] + 2)[1:-1]] + \
           [cyl(c + m @ V((-w / 2, y, 0)), c + m @ V((w / 2, y, 0)), r, seg=5, mat=mat, bev=0) for y in np.linspace(-h / 2, h / 2, bars[1] + 2)[1:-1]]


# ---------------------------------------------------------------- glazing and openings, drawn in side view (x, z) or front view (y, z)
at_s = lambda s, z: (s - LEAN * (z - LEAN_Z), z)
UPPER_A = [at_s(6.755, 2.80), (6.405, 2.80), (6.255, 2.55), (6.40, 2.185), at_s(6.755, 2.185)]
UPPER_B = [(6.32, 2.80), (6.08, 2.80), (5.965, 2.565), (6.105, 2.185), (6.325, 2.185), (6.18, 2.55)]
LOWER = [at_s(6.755, 2.115), (6.14, 2.115), (6.395, 1.485), at_s(6.755, 1.485)]
PILOT_DOOR = [at_s(6.805, 2.847), (6.045, 2.847), (5.905, 2.567), (6.06, 2.15), (6.345, 1.435), at_s(6.805, 1.435)]
CHIN = [at_s(6.878, 2.160), (8.4, 2.160), (8.4, .70), at_s(6.878, .70)]
_edge = [(p.x, p.y) for p in K.spline([(y, z, 0) for y, z in ((1.10, 2.235), (.94, 2.105), (.755, 1.955), (.565, 1.79), (.405, 1.63), (.305, 1.50))], 14)]
CHIN_FRONT = [(1.7, 2.45)] + _edge + [(.290, 1.44), (.290, .6), (1.7, .6)]
CENTRE_PANE = [(-.205, 2.440), (.205, 2.440), (.205, 2.80), (-.205, 2.80)]
SIDE_PANE = [(.272, 2.438), (.50, 2.431), (.75, 2.414), (.95, 2.386), (1.055, 2.368), (.957, 2.80), (.272, 2.80)]
BROW_SIDE = [(6.150, 2.888), (6.168, 2.99), (6.24, 3.12), (6.40, 3.40), (7.20, 3.40), (7.20, 2.864), (6.62, 2.864), (6.52, 2.888)]
BROW_FRONT = [(.415, 2.80), (1.6, 2.80), (1.6, 3.5), (.64, 3.5), (.64, 3.12), (.415, 2.985)]
RIGHT_DOOR = [(D.DOOR_X[0], D.DOOR_Z[0]), (D.DOOR_X[0], D.DOOR_Z[1]), (D.DOOR_X[1], D.DOOR_Z[1]), (D.DOOR_X[1], D.DOOR_Z[0])]
DOOR_SPLIT = 1.80
HATCH_WINDOW = (4.79, 2.28)
HOLE_R = .262
EXIT_L = [(5.38, 1.88), (5.38, 2.76), (4.38, 2.76), (4.38, 1.88)]                # push-out exit around the first left window


def poly(p, g, r):
    q = K.offset_poly(p, g) if g else p
    return K.round_poly(q, max(.002, r + g), 5) if r else q


def side_cut(p, r, s, g=0.0, y=(.30, 1.7)):
    return K.prism(poly(p, g, r), "xz", *(y if s > 0 else (-y[1], -y[0])))


def front_cut(p, r, g=0.0, x=(6.35, 7.7), s=1):
    return K.prism(poly([(s * a, b) for a, b in p], g, r), "yz", *x)


def chin_cut(s, g):
    """Chin window: its inboard edge is drawn in the front view, the rear edge follows the slanted post."""
    return K.boolean(front_cut(CHIN_FRONT, .035, g, (6.3, 8.3), s), side_cut(CHIN, .03, s, g, (.1, 1.7)), "INTERSECT")


def brow_cut(s, g):
    return K.boolean(K.prism(poly(BROW_SIDE, g, .03), "xz", *sorted((s * .2, s * 1.7))), front_cut(BROW_FRONT, .05, g, (5.6, 7.4), s), "INTERSECT")


def glazing():
    """name -> (cutter factory, frame width, belongs to a pilot door)"""
    o = {"Windscreen_Centre": (lambda g: front_cut(CENTRE_PANE, .02, g), .026, 0)}
    for s, n in ((1, "Left"), (-1, "Right")):
        o["Windscreen_" + n] = (lambda g, s=s: front_cut(SIDE_PANE, .03, g, s=s), .026, 0)
        o["Eyebrow_" + n] = (lambda g, s=s: brow_cut(s, g), .030, 0)
        o["Chin_" + n] = (lambda g, s=s: chin_cut(s, g), .034, 0)
        for q, p in (("Upper", UPPER_A), ("Quarter", UPPER_B), ("Lower", LOWER)):
            o[f"Door_{n}_{q}"] = (lambda g, p=p, s=s: side_cut(p, .035, s, g), .026, s)
    return o


def round_window(x, z, s, S, bulge=.060):
    """Returns (frame pieces, glass piece). The axis is square to the skin."""
    p, n = S.side(x, z, s)
    n = V((0, s, 0))
    ring = lathe([(.300, -.004), (.300, .005), (.292, .010), (.246, .010), (.236, .001), (.236, -.034), (.264, -.034)], p, n, 40, DARK)
    seal = lathe([(.2365, .004), (.229, .008), (.2235, .002), (.2235, -.012)], p, n, 40, SEAL)
    clips = [box(p + (V((math.cos(a), 0, math.sin(a))) * .255) + n * .011, (.030, .010, .016), .002, BARE, R3(-math.degrees(a), "Y"), 1) for a in np.linspace(.4, math.tau + .4, 7)[:-1]]
    prof = lambda r, d: (r, bulge * (1 - (r / .236) ** 2) ** .8 - d)
    glass = lathe([prof(r, 0) for r in (0, .08, .145, .19, .22)] + [(.234, .002), (.234, -.006)] + [prof(r, .006) for r in (.21, .15, .08, 0)], p + n * -.002, n, 40)
    return [ring, seal, *clips], glass


def shell(m):
    """The fuselage: skin, doors, glazing. Returns the surface to hang details on."""
    full = outer()
    S = Surf(full)
    thin = thinned(full, .35)
    body = K.boolean(K.copy(full), grown(thin, -SKIN, INTERIOR))
    K.delete(thin)
    frames, glass, doors = {0: [], 1: [], -1: []}, {}, {}
    pane = K.boolean(grown(full, -.010), grown(full, -.017))
    lip = K.boolean(grown(full, .0035), grown(full, -.022))
    gasket = K.boolean(grown(full, .0015), grown(full, -.026))
    for name, (cut, w, side) in glazing().items():
        glass[name] = K.boolean(K.copy(pane), cut(-.007), "INTERSECT")
        ring = K.boolean(cut(w), cut(.004))
        frames[side].append(K.boolean(K.copy(lip), ring, "INTERSECT"))
        sl = K.boolean(K.copy(gasket), K.boolean(cut(.0045), cut(-.010)), "INTERSECT")
        frames[side].append(K.set_mat(sl, SEAL))
        K.boolean(body, cut(0))
    # Round windows
    windows = []
    for s, xs in ((1, D.WINDOWS_L), (-1, D.WINDOWS_R)):
        for i, x in enumerate(xs):
            y = S.side(x, D.WINDOW_Z, s)[0].y
            K.boolean(body, cyl((x, y - s * .2, D.WINDOW_Z), (x, y + s * .2, D.WINDOW_Z), HOLE_R, seg=40, bev=0))
            f, g = round_window(x, D.WINDOW_Z, s, S)
            windows += f
            glass[f"Window_{'Left' if s > 0 else 'Right'}_{i + (1 if s > 0 else 2)}"] = g
    y = S.side(*HATCH_WINDOW, -1)[0].y
    K.boolean(body, cyl((HATCH_WINDOW[0], y - .2, HATCH_WINDOW[1]), (HATCH_WINDOW[0], y + .2, HATCH_WINDOW[1]), HOLE_R, seg=40, bev=0))
    hatch_ring, hatch_glass = round_window(*HATCH_WINDOW, -1, S)
    # Doors come out of the same skin, so they fit exactly
    for s, n in ((1, "Left"), (-1, "Right")):
        doors[s] = K.boolean(K.copy(body), side_cut(PILOT_DOOR, .05, s, -.0025), "INTERSECT")
        K.boolean(body, side_cut(PILOT_DOOR, .05, s, .0025))
    x0, x1 = D.DOOR_X
    up = [(x0, DOOR_SPLIT + .003), (x0, D.DOOR_Z[1]), (x1, D.DOOR_Z[1]), (x1, DOOR_SPLIT + .003)]
    lo = [(x0, D.DOOR_Z[0]), (x0, DOOR_SPLIT - .003), (x1, DOOR_SPLIT - .003), (x1, D.DOOR_Z[0])]
    rr = lambda p, g, r: K.prism(K.round_poly(K.offset_poly(p, g), r, 6), "xz", -1.7, -.6)
    doors["hatch"] = K.boolean(K.copy(body), rr(up, -.005, [.02, .10, .10, .02]), "INTERSECT")
    doors["stair"] = K.boolean(K.copy(body), rr(lo, -.005, [.07, .02, .02, .07]), "INTERSECT")
    K.boolean(body, rr(RIGHT_DOOR, 0, [.075, .105, .105, .075]))
    jamb = K.boolean(rr(RIGHT_DOOR, .040, [.115, .145, .145, .115]), rr(RIGHT_DOOR, 0, [.075, .105, .105, .075]))
    door_frame = [K.boolean(K.copy(lip), jamb, "INTERSECT")]
    # Push-out exit on the left: thin proud border
    band = K.boolean(side_cut(EXIT_L, .09, 1, 0), side_cut(EXIT_L, .07, 1, -.022))
    door_frame.append(K.boolean(K.copy(lip), band, "INTERSECT"))
    # Ramp and cargo door opening
    xs = np.linspace(D.CARGO_DOOR_TOP[0], D.RAMP_HINGE[0], 26)
    edge = [(x, OPENING(x)) for x in xs]
    K.boolean(body, K.prism(edge + [(x, -y) for x, y in edge[::-1]], "xy", .2, D.CARGO_DOOR_TOP[1]))
    # Belly hatch for the centre cargo hook
    K.boolean(body, K.boolean(box((0, 0, .80), (1.02, .84, .04), 0), box((0, 0, .80), (1.008, .828, .06), 0)))
    for o in (pane, lip, gasket, full):
        K.delete(o)
    rubber = [ramp_seal(S)]
    return dict(S=S, body=body, frames=frames, glass=glass, doors=doors, windows=windows, hatch_ring=hatch_ring, hatch_glass=hatch_glass, door_frame=door_frame, rubber=rubber)


def ramp_seal(S):
    """Bulb seal and edge angle that finish the shell where ramp and cargo door close against it."""
    pts = []
    for x in np.linspace(-4.16, D.CARGO_DOOR_TOP[0], 40):
        y = OPENING(x)
        pts.append(V((x, y, S.under(x, y - .004)[0].z + .020)))
    x, y = pts[-1].x, pts[-1].y
    tail = [V((x - .002, t, S.under(x, t)[0].z + .020)) for t in np.linspace(y * .97, -y * .97, 14)]
    return K.pipe(pts + tail + [V((p.x, -p.y, p.z)) for p in pts[::-1]], .012, 8, SEAL)


def split(ob):
    """Cut the shell at the skin joints where the texture set changes. Returns fwd, mid, aft."""
    out = []
    for a, b in ((SPLIT[0], 9), SPLIT[::-1], (-9, SPLIT[1])):
        out.append(K.boolean(K.copy(ob), box(((a + b) / 2, 0, 2.5), (abs(b - a), 8, 8)), "INTERSECT"))
    K.delete(ob)
    for o, faces in zip(out, ((SPLIT[0],), SPLIT, (SPLIT[1],))):
        for x in faces:
            drop(o, lambda c, n, x=x: abs(c.x - x) < 1e-4 and abs(n.x) > .99)
    return out
# ---------------------------------------------------------------- fuel pods
POD_BOTTOM = [(4.02, 1.10), (3.90, .93), (3.72, .82), (3.50, .79), (-4.28, .79), (-4.50, .93), (-4.72, 1.07), (-4.95, 1.135), (-5.20, 1.15), (-5.42, 1.27)]
POD_TOP = [(4.02, 1.62), (3.96, 1.76), (3.80, 1.90), (3.55, 2.02), (3.15, 2.08), (-4.85, 2.08), (-5.10, 2.00), (-5.30, 1.84), (-5.42, 1.62)]
POD_X = (4.02, -5.42)


def pod_out(x):
    """How far the pod's plan outline has reached at this station, 0 to 1."""
    a, b = (x - 3.10) / (POD_X[0] - 3.10), (-4.75 - x) / (-4.75 - POD_X[1])
    t = max(a, b, 0)
    return max(0, 1 - t ** 2.3) ** (1 / 2.3)


def pod_section(x, d=0.0):
    """Outer curve of the left pod, from its top seam down and round to the belly."""
    top, bot, zc = float(cv(POD_TOP, x)), float(cv(POD_BOTTOM, x)), 1.40
    y0, a = 1.262, (D.SPONSON["half_w"] - 1.262) * pod_out(x) + .004 + d
    zc = min(zc, bot + .55 * (top - bot))
    up = _arc(a, zc, top - zc + d, 1.95, 0, math.pi / 2, 15)[::-1]
    dn = _arc(a, zc, bot - zc - d, 7 if x > -4.3 else float(np.interp(x, [-5.42, -4.3], [3, 7])), 0, math.pi / 2, 14)[1:]
    return [(y0 + y, z) for y, z in np.vstack([up, dn])]


def pod(s, S):
    """Fuel pod, open where it meets the shell."""
    ends = lambda a, b, n: a + (b - a) * (1 - np.cos(np.linspace(0, math.pi / 2, n)))
    xs = np.concatenate([ends(4.02, 3.10, 14), np.linspace(2.9, SPLIT[0], 3), np.linspace(1.4, -2.4, 5), [SPLIT[1]], np.linspace(-3.5, -4.28, 3), np.linspace(-4.36, -4.75, 7), ends(-5.42, -4.80, 13)[::-1]])
    loops = []
    for x in xs:
        o = pod_section(x)
        top, bot = o[0][1], o[-1][1]
        zs = np.linspace(max(bot, .803) + .012, top, 9)
        inner = [(half_width(x, z) - .017, z) for z in zs]
        if bot < .805:
            inner = [(.96, bot)] + inner[1:]
        loops.append([(x, y, z) for y, z in o + inner])
    p = weld(K.loft(loops))
    # Well for the front oleo, and the opening where the rear leg comes out
    fx, fy = D.GEAR_F
    K.boolean(p, cyl((fx, fy, .5), (fx, fy, 1.06), .135, seg=36, bev=0, mat=DARK))
    q = D.GEAR_R[0], 1.52
    K.boolean(p, K.boolean(cyl((*q, .9), (*q, 1.42), .150, seg=32, bev=0, mat=DARK), box((q[0] - .15, q[1], 1.1), (.30, .20, .56), .02, DARK), "UNION"))
    if s < 0:
        p2 = K.mirror_y(p)
        K.delete(p)
        p = p2
    parts = split(p)
    hidden = lambda c, n: abs(c.y) < half_width(max(-7.9, min(4.5, c.x)), c.z) - .012 and c.z > .80
    for q in parts:
        drop(q, hidden)
    return parts


# ---------------------------------------------------------------- pylons
def tower(S, front, back, width, top, edge, levels, nx=21, sink=.02):
    """Pylon body from horizontal rings: front(z) and back(z) are its edges in side view, width(x, z) its half-width, top(x) its upper line."""
    u = np.linspace(0, 1, nx)
    xi = np.concatenate([(1 - np.cos(u * math.pi / 2)) * .5, .5 + .5 * np.sin(u[1:] * math.pi / 2)])
    xi = np.unique(np.round(xi, 5))
    base = {}

    def ground(x, y):
        k = (round(x, 3), round(y, 3))
        if k not in base:
            base[k] = S.top(x, y)[0].z - sink
        return base[k]
    rings = [(k, 0) for k in levels] + [(1, a) for a in (22.5, 45, 67.5, 90)]
    loops = []
    for k, a in rings:
        inset, lift = edge * (1 - math.cos(math.radians(a))), edge * math.sin(math.radians(a))
        half = []
        for e in xi:
            z, x, y = 4.0, 0, .2
            for _ in range(7):
                f, b = front(z), back(z)
                x = f + (b - f) * e
                y = width(x, z)
                zb = ground(x, y) if k < 1 else 0
                z = (zb + k * (top(x) - edge - zb)) if k < 1 else top(x) - edge
            f, b = front(z) - inset, back(z) + inset
            half.append((f + (b - f) * e, max(0, y - inset), top(f + (b - f) * e) - edge + lift if k == 1 else z))
        half[0] = (half[0][0], 0, half[0][2])
        loops.append(half)
    n = len(xi)
    vs, F = [], []
    N = 2 * n
    for h in loops:
        vs += h + [(x, -y, z) for x, y, z in h[::-1]]
    for i in range(len(loops) - 1):
        for j in range(N):
            F.append((i * N + j, i * N + (j + 1) % N, (i + 1) * N + (j + 1) % N, (i + 1) * N + j))
    for i in (0, len(loops) - 1):
        for j in range(n - 1):
            F.append((i * N + j, i * N + j + 1, i * N + N - 2 - j, i * N + N - 1 - j))
    return weld(K.new_obj("tower", vs, F))


def tilt(deg):
    """Shaft axis and in-plane forward direction for a mast leaning forward."""
    a = math.radians(deg)
    return V((math.sin(a), 0, math.cos(a))), V((math.cos(a), 0, -math.sin(a)))


MAST = {"Front": (V(D.HUB_FRONT), *tilt(D.MAST_TILT_FRONT)), "Rear": (V(D.HUB_REAR), *tilt(D.MAST_TILT_REAR))}
LEDGE = -.385                                      # top of each pylon, measured down the mast from the hub


def ledge(which):
    h, a, _ = MAST[which]
    return lambda x: h.z + (LEDGE - a.x * (x - h.x)) / a.z


def pylon_front(S):
    led = ledge("Front")
    lip = [(4.03, 3.955), (4.12, 4.005), (4.43, 4.075), (4.93, 4.19), (5.22, 4.275), (5.42, 4.300), (5.62, led(5.62) + .06), (5.80, led(5.80))]
    top = lambda x: float(cv(lip, x)) if x < 5.80 else led(x)
    f = [(2.9, 6.86), (3.09, 6.785), (3.22, 6.735), (3.40, 6.700), (3.7, 6.675), (4.3, 6.655)]
    b = [(3.3, 4.150), (3.62, 4.140), (3.80, 4.085), (3.93, 4.035), (4.1, 4.030)]
    front, back = (lambda z: float(cv(f, z))), (lambda z: float(cv(b, z)))
    ft = [(6.1, .578), (5.5, .600), (5.0, .600), (4.6, .575), (4.25, .53), (4.0, .47)]
    fw = [(6.1, .560), (5.7, .500), (5.3, .430), (5.0, .395), (4.6, .36), (4.2, .335), (4.0, .33)]
    fb = [(6.1, .590), (5.5, .560), (5.0, .480), (4.6, .40), (4.2, .345), (4.0, .33)]

    def width(x, z):
        t = min(1, max(0, (z - 3.2) / max(.3, top(x) - 3.2)))
        q = min(x, 6.1)
        w = float(cv(fw, q))
        w += (float(cv(ft, q)) - w) * float(smooth(.42, 1.0, t)) + (float(cv(fb, q)) - w) * float(1 - smooth(0, .30, t))
        if x > 6.1:
            w *= max(0, 1 - ((x - 6.1) / (front(z) - 6.1)) ** 2.25) ** (1 / 2.25)
        return w
    o = tower(S, front, back, width, top, .022, (0, .06, .12, .19, .27, .36, .45, .55, .65, .75, .84, .92, 1))
    h, a, _ = MAST["Front"]
    K.boolean(o, cyl(h + a * (LEDGE - .001), h + a * .4, .612, seg=72, bev=0))
    K.boolean(o, cyl(h + a * (LEDGE - .26), h + a * (LEDGE + .1), .505, seg=56, bev=0, mat=DARK))       # well for the swashplate
    skin = Surf(o)
    # Cooling slot behind the front drum, both sides, and the oil-cooler outlet at the back under the hood
    for s in (1, -1):
        slot = K.loft([[(6.02 + dx, s * y, z) for dx, y in ((-.026, .44), (.026, .44), (.026, .75), (-.026, .75))] for z in (3.50, 4.02)], DARK)
        K.boolean(o, slot)
    K.boolean(o, K.loft([[(x, y, z) for y, z in K.round_poly([(-w, z0), (w, z0), (w, z1), (-w, z1)], .05, 4)] for x, w, z0, z1 in ((3.9, .255, 3.50, 3.90), (4.75, .24, 3.50, 3.95))], DARK))
    parts = [o]
    for s in (1, -1):
        parts += [box((6.02, s * .50, z), (.056, .10, .012), .002, DARK, None, 1) for z in (3.63, 3.76, 3.89)]
    parts.append(cyl((4.60, 0, 3.72), (4.66, 0, 3.72), .185, seg=36, mat=BARE))                         # cooler core and fan behind the guard
    parts += [to(box((0, .10, 0), (.05, .13, .012), .003, DARK, R3(35, "Y"), 1), Matrix.Translation((4.56, 0, 3.72)) @ R3(t, "X").to_4x4()) for t in range(0, 360, 40)]
    parts.append(cyl((4.50, 0, 3.72), (4.62, 0, 3.72), .05, seg=20, mat=DARK))
    m = Matrix(((0, 0, -1), (-1, 0, 0), (0, 1, 0)))
    parts += screen((4.165, 0, 3.70), (.50, .39), m, (9, 7), .0028)
    # Round covers over the shaft inspection holes, front step, hinged panel latches
    for y in (.30, -.30):
        p, n = skin.cast((9, y, 3.72), (-1, 0, 0))
        parts += [pad((p, n), .20, .22, .005, .002), cyl(p, p + n * .040, .066, seg=28, bev=.006, mat=DARK), *bolts(K.ring_points(p + n * .040, n, .047, 6), n, .006, .003, BARE)]
    for y in (.09, -.09):
        p, n = skin.cast((9, y, 3.36), (-1, 0, 0))
        parts.append(pad((p, n), .10, .035, .030, .006, DARK))
    for s in (1, -1):
        for x, z in ((5.72, 3.52), (5.0, 3.55), (5.72, 3.98), (4.55, 3.55)):
            parts += latch(skin.side(x, z, s), (0, 0, 1), .06, .028)
        p, n = skin.side(5.34, 4.06, s)
        parts += [pad((p, n), .40, .16, .006, .003, 0), pad((p, n), .36, .125, .010, .003, DARK)]
        for i in range(7):
            parts.append(pad((p, n), .35, .006, .017, .001, DARK, at=(0, -.054 + i * .018), turn=0, seg=1))
        parts += hinge(skin.side(6.15, 3.62, s), .09) + hinge(skin.side(6.15, 3.90, s), .09)
    return parts, skin


def pylon_rear(S):
    led = ledge("Rear")
    lip = [(-7.95, 5.36), (-7.66, 5.465), (-7.25, 5.59), (-6.85, 5.715), (-6.62, 5.765), (-6.45, 5.76), (-6.30, led(-6.30) + .01), (-6.15, led(-6.15)), (-5.45, led(-5.45)), (-5.10, 5.572), (-4.60, 5.455), (-4.26, 5.325),
           (-4.02, 5.16), (-3.85, 4.98), (-3.60, 4.62), (-3.0, 3.6)]
    top = lambda x: float(cv(lip, x))
    f = [(2.9, -2.93), (3.2, -3.066), (3.45, -3.18), (3.90, -3.39), (4.40, -3.625), (4.85, -3.835), (5.2, -4.00), (5.4, -4.10)]
    b = [(2.6, -7.905), (3.42, -7.875), (4.23, -7.82), (5.19, -7.705), (5.6, -7.65)]
    front, back = (lambda z: float(cv(f, z))), (lambda z: float(cv(b, z)))
    w0 = [(-8.0, .125), (-7.86, .135), (-7.70, .185), (-7.45, .300), (-7.1, .425), (-6.7, .520), (-6.3, .560), (-3.0, .560)]

    def width(x, z):
        w = float(cv(w0, x)) * (1 + .05 * float(1 - smooth(3.2, 3.6, z)))
        d = (front(z) - x) / .56
        return w * max(0, 1 - max(0, 1 - max(d, 0)) ** 2.3) ** (1 / 2.3)
    o = tower(S, front, back, width, top, .085, (0, .05, .12, .22, .34, .46, .58, .70, .80, .88, .94, 1), 24)
    h, a, _ = MAST["Rear"]
    K.boolean(o, cyl(h + a * (LEDGE - .001), h + a * .4, .612, seg=72, bev=0))
    K.boolean(o, cyl(h + a * (LEDGE - .26), h + a * (LEDGE + .1), .505, seg=56, bev=0, mat=DARK))
    skin = Surf(o)
    parts = [o]
    # Cooling-air intake in the leading edge: raised frame, slats, fan and ducting behind
    c = lambda t: V((-3.40 - .455 * t, 0, 3.98 + t))                              # up the leading edge
    up = V((-.455, 0, 1)).normalized()
    out = V((1, 0, .455)).normalized()
    m = Matrix((V((0, 1, 0)), up, out)).transposed()
    if m.determinant() < 0:
        m = Matrix((V((0, -1, 0)), up, out)).transposed()
    mid = c(.45)
    well = K.loft([[mid + m @ V((x, y, w)) for x, y in K.round_poly([(-.205, -.47), (.205, -.47), (.205, .47), (-.205, .47)], .055, 5)] for w in (-.62, .5)], DARK)
    ring = lambda g: K.loft([[mid + m @ V((x, y, w)) for x, y in K.round_poly([(-.205 - g, -.47 - g), (.205 + g, -.47 - g), (.205 + g, .47 + g), (-.205 - g, .47 + g)], .055 + g, 5)] for w in (-.62, .5)])
    edge = K.boolean(K.boolean(grown(o, .012), grown(o, -.03)), K.boolean(ring(.035), ring(-.001)), "INTERSECT")
    K.boolean(o, well)
    parts.append(edge)
    for i in range(8):
        y = -.41 + i * .117
        parts.append(box(mid + m @ V((0, y, -.12)), (.43, .10, .006), .002, DARK, m @ R3(-38, "X"), 1))
    q = mid + m @ V((0, -.05, -.40))
    parts += [lathe([(0, -.05), (.17, -.05), (.185, -.03), (.185, .05), (.175, .05), (.17, .0), (.06, .0), (.055, .05), (0, .06)], q, out, 32, DARK), K.pipe([q + m @ V((.05, .15, .05)), q + m @ V((.06, .30, .08)), q + m @ V((-.05, .42, .0))], .045, 12, BARE),
              K.pipe([q + m @ V((-.13, -.36, .10)), q + m @ V((-.12, .1, .13)), q + m @ V((-.14, .4, .05))], .014, 8, COPPER)]
    parts += [to(box((0, .115, 0), (.045, .11, .006), .002, BARE, R3(30, "Y"), 1), Matrix.Translation(q + out * .02) @ m.to_4x4() @ R3(90, "Y").to_4x4() @ R3(t, "X").to_4x4()) for t in range(0, 360, 30)]
    # Work platforms: hinges along the bottom, latches along the top, a grab handle above
    for s in (1, -1):
        for x in (-5.62, -5.92, -6.22):
            parts += hinge(skin.side(x, 4.50, s), .10, up=(1, 0, 0))
        for x, z in ((-5.52, 5.30), (-6.34, 5.30), (-5.44, 4.90), (-6.32, 4.90)):
            parts += latch(skin.side(x, z, s))
        for x, z in ((-4.45, 4.85), (-4.85, 4.40)):
            parts += latch(skin.side(x, z, s))
        parts += handle(skin.side(-5.15, 5.18, s), .20) + handle(skin.side(-4.48, 5.10, s), .20)
        # Oil-cooler outlets with louvres, and fold-in steps up the side
        p, n = skin.side(-6.85, 4.42, s)
        parts += [pad((p, n), .34, .30, .008, .003), pad((p, n), .30, .26, .0095, .002, DARK)]
        parts += [box(p + frame(n) @ V((0, -.10 + i * .04, .016)), (.29, .034, .004), .001, 0, frame(n) @ R3(-32, "X"), 1) for i in range(6)]
        for x, z in ((-4.62, 3.82), (-4.58, 4.24), (-4.54, 4.66)):
            h_ = skin.side(x, z, s)
            parts += [pad(h_, .20, .11, .005, .002), pad(h_, .15, .065, .0065, .002, SEAL), pad(h_, .15, .012, .012, .004, BARE, at=(0, -.026))]
        # Missile-warning sensors looking aft and out, serial-plate box
        p, n = skin.side(-7.50, 4.80, s)
        d = V((-.55, s * .83, 0)).normalized()
        parts += [pad((p, n), .19, .19, .006, .003), cyl(p - d * .03, p + d * .085, .062, .056, seg=24, mat=0, bev=.006), cyl(p + d * .08, p + d * .105, .044, seg=24, mat=DARK, bev=.004), K.ellipsoid(p + d * .098, (.034, .034, .034), 14, SCREEN)]
        p, n = skin.side(-7.02, 4.92, s)
        parts += [box(p + n * .02, (.24, .09, .17), .012, 0, frame(n) @ R3(90, "X") if False else R3(0, "Z")), cyl(p + n * .06 + V((-.12, 0, 0)), p + n * .06 + V((-.128, 0, 0)), .03, seg=16, mat=DARK)]
    return parts, skin


# ---------------------------------------------------------------- drive-shaft tunnel along the roof
def tunnel(S):
    sec = lambda g=0: [(y, z) for y, z in [(-.30 - g, 3.20)] + [((.30 + g) * math.cos(a), 3.222 + (D.TUNNEL_Z - 3.222 + g) * math.sin(a) ** .8) for a in np.linspace(math.pi, 0, 17)] + [(.30 + g, 3.20)]]
    sheet = K.loft([[(x, y, z) for y, z in sec()] for x in (4.30, -3.35)], cap=False)
    drop(sheet, lambda c, n: n.z < -.5)
    o = [sheet]
    joints = (3.88, 3.02, 1.92, .82, -.28, -1.38, -2.48, -3.0)
    for x in joints:
        band = K.loft([[(x + dx, y, z) for y, z in sec(g)] for dx, g in ((-.022, -.002), (-.020, .005), (.020, .005), (.022, -.002))], cap=False)
        o.append(drop(band, lambda c, n: n.z < -.5))
        for s in (1, -1):
            o += [box((x, s * .306, 3.262), (.030, .018, .040), .003, BARE), cyl((x, s * .30, 3.29), (x, s * .322, 3.29), .008, seg=8, mat=DARK, bev=.001)]
    for a, b in zip(joints[:-1], joints[1:]):
        for s in (1, -1):
            for x in np.linspace(a, b, 5)[1:-1]:
                o.append(box((x, s * .308, 3.236), (.10, .02, .010), .003, 0, None, 1))
    return o


# ---------------------------------------------------------------- engines
def engine(s):
    """Engine pod: intake screen, cowling, mounts, tailpipe. Modelled on the left; the caller mirrors it."""
    e = D.ENGINE_L
    x0, x1, y, z, r = *e["x"], e["y"], e["z"], e["r"]
    c = V((0, y, z))
    P = lambda x, dy=0, dz=0: V((x, y + dy, z + dz))
    F = V((1, 0, 0))
    cowl, hot, screenp = [], [], []
    # Cowling: round at the front, flat-bottomed lower down, tapering to the tailpipe collar
    rows = [(-4.36, .415), (-4.42, .405), (-4.50, .385), (-4.62, .374), (-5.0, .372), (-5.3, .352), (-5.55, .312), (-5.74, .272), (-5.76, .262)]
    xs = [-4.36, -4.40, -4.46, -4.55, -4.7, -4.9, -5.1, -5.3, -5.45, -5.6, -5.70, -5.745, -5.76]
    cowl.append(K.loft([[(x, y + a, z + b) for a, b in K.section(*(lambda q: (q, q * 1.0, q * .985))(float(cv(rows, x))), 0, 2.0, 2.0 + .5 * float(smooth(-4.4, -4.8, x) if x > -4.8 else smooth(-5.7, -5.2, x)), 64)] for x in xs]))
    # Intake: rim, four screens between ribs, gearbox nose
    rim = lathe([(.42, -4.47), (.505, -4.455), (.532, -4.435), (.540, -4.405), (.534, -4.375), (.515, -4.355), (.44, -4.40)], (0, y, z), F, 72, 0)
    screenp.append(rim)
    cone = lambda x, d=0: float(np.interp(x, [-4.365, -3.86], [.520, .165])) + d
    screenp.append(lathe([(cone(-4.375, -.016), -4.375), (cone(-4.12, -.010), -4.12), (cone(-3.86, -.016), -3.86), (0, -3.85), (0, -4.375)], (0, y, z), F, 72, DARK))
    for i in range(4):                                       # ribs: left, right, up, down
        t = math.radians(90 * i)
        m = Matrix.Translation(P(0)) @ Matrix.Rotation(t, 4, "X")
        w = .046 if i % 2 else .038
        outer_, inner_ = [], []
        lp = []
        for x in (-4.375, -4.25, -4.12, -3.98, -3.85):
            R = cone(x) if x > -4.37 else cone(-4.37)
            a = w / max(R, .1)
            lp.append([(x, R_ * math.sin(q), R_ * math.cos(q)) for R_, q in ((R + .004, -a), (R + .010, -a * .5), (R + .010, a * .5), (R + .004, a), (R - .03, a), (R - .03, -a))])
        screenp.append(to(K.loft(lp), m))
    for x, w in ((-4.335, .030), (-4.13, .012), (-3.895, .030)):
        screenp.append(lathe([(cone(x - w, -.02), x - w), (cone(x - w, .006), x - w), (cone(x + w, .006), x + w), (cone(x + w, -.02), x + w)], (0, y, z), F, 72, 0))
    screenp.append(lathe([(.12, -3.92), (.172, -3.905), (.176, -3.87), (.170, -3.80), (.148, -3.715), (.108, -3.650), (.055, -3.612), (0, -3.60)], (0, y, z), F, 40, 0))
    for t in range(0, 360, 45):
        p = P(-4.415, .5395 * math.sin(math.radians(t + 22)), .5395 * math.cos(math.radians(t + 22)))
        n = (p - P(-4.415)).normalized()
        screenp += [box(p + n * .003, (.05, .026, .010), .003, DARK, frame(n, (1, 0, 0)) @ R3(90, "Z"), 1)]
    # Drive shaft fairing from the engine gearbox to the pylon, with clamps
    a, b = P(-3.80, -.10, 0), V((-3.80, .30, z + .015))
    screenp += [cyl(a, b, .088, .080, 28, .004, 0), cyl(a.lerp(b, .10), a.lerp(b, .15), .097, seg=28, mat=DARK), cyl(a.lerp(b, .60), a.lerp(b, .64), .090, seg=28, mat=DARK)]
    # Cowl detail: bands, latches, drain, cooling grilles
    for x in (-4.80, -5.32):
        q = float(cv(rows, x))
        cowl.append(lathe([(q - .01, x - .014), (q + .0035, x - .013), (q + .0035, x + .013), (q - .01, x + .014)], (0, y, z), F, 64, 0))
    side = lambda x, t, d=0: (P(x, (float(cv(rows, x)) + d) * math.sin(math.radians(t)), (float(cv(rows, x)) + d) * math.cos(math.radians(t))), V((0, math.sin(math.radians(t)), math.cos(math.radians(t)))))
    for x in (-4.66, -5.05, -5.48):
        for t in (98, -98, 172):
            cowl += latch(side(x, t), (1, 0, 0), .05, .026)
    for x, t, w, h in ((-4.66, 52, .11, .10), (-4.86, 50, .11, .14), (-4.66, -52, .11, .10), (-4.86, -50, .11, .14), (-5.12, 28, .26, .10), (-5.12, -28, .26, .10)):
        p, n = side(x, t)
        mm = frame(n, (1, 0, 0))
        cowl += [box(p, (h, w, .008), .003, 0, mm, 1), box(p + n * .001, (h - .022, w - .022, .008), .002, SCREEN, mm, 1)]
        cowl += [box(p + n * .005 + mm @ V((0, -w / 2 + .02 + j * (w - .04) / 4, 0)), (h - .02, .003, .004), 0, DARK, mm) for j in range(5)]
    # Tailpipe
    cowl.append(lathe([(.225, -5.70), (.288, -5.705), (.292, -5.72), (.292, -5.79), (.286, -5.80), (.225, -5.80)], (0, y, z), F, 56, SEAL))
    bell = [(.236, -5.79), (.240, -5.85), (.238, -5.93), (.243, -5.94), (.247, -5.945), (.243, -5.95), (.240, -5.96), (.246, -6.06), (.252, -6.065), (.256, -6.07), (.252, -6.08), (.254, -6.16), (.266, -6.215), (.279, -6.235), (.284, -6.242), (.279, -6.25), (.272, -6.243),
            (.258, -6.215), (.246, -6.16), (.232, -6.0), (.228, -5.85), (.226, -5.45)]
    hot.append(lathe(bell, (0, y, z), F, 56, 0))
    hot += [lathe([(0, -5.98), (.028, -5.955), (.060, -5.88), (.098, -5.74), (.116, -5.60), (.118, -5.45), (0, -5.45)], (0, y, z), F, 36, 0), lathe([(.10, -5.47), (.229, -5.47), (.229, -5.46), (.10, -5.46)], (0, y, z), F, 40, DARK)]
    for i in range(8):
        t = math.tau * i / 8
        m = Matrix.Translation(P(-5.66)) @ Matrix.Rotation(t, 4, "X")
        hot.append(to(K.loft([[(px * .20 + .06, py * .20, q) for px, py in K.airfoil(1, .20, n=6)] for q in (.095, .235)]), m))
    for i in range(24):                                        # last turbine stage
        m = Matrix.Translation(P(-5.50)) @ Matrix.Rotation(math.tau * i / 24, 4, "X")
        hot.append(to(box((0, 0, .172), (.05, .006, .115), 0, DARK, R3(38, "Z")), m))
    for i in range(3):                                         # clamp bolts on the pipe
        t = math.radians(70 + 120 * i)
        p = P(-5.945, .25 * math.sin(t), .25 * math.cos(t))
        hot.append(box(p, (.035, .030, .030), .004, BARE, R3(-math.degrees(t), "X")))
    # Mounts: two struts forward, one frame aft, all landing on brackets
    return cowl, screenp, hot


def engine_mounts(s, S):
    """Struts and drip pan between the engine and the shell, on the left; built against the real skin."""
    y, z = D.ENGINE_L["y"], D.ENGINE_L["z"]
    o = []

    def strut(p, q, r=.022):
        q_, n = S.cast(q, V((q[0], 0, 2.2)) - V(q))
        o.extend([cyl(p, q_, r, seg=14, mat=0, bev=.002), K.ellipsoid(p, (r * 1.7,) * 3, 14, DARK), pad((q_, n), .15, .11, .012, .004), box(q_ + n * .020, (.055, .05, .05), .008, DARK, frame(n))])
        o.extend(bolts([q_ + frame(n) @ V((a * .055, b * .038, .013)) for a in (1, -1) for b in (1, -1)], n, .007, .004, BARE))
    for x in (-4.60, -5.42):
        k = .355 if x > -5 else .315
        o += [box((x, y, z - k), (.10, .30, .055), .012, 0), cyl((x - .06, y - .10, z - k - .02), (x + .06, y - .10, z - k - .02), .017, seg=12, mat=BARE), cyl((x - .06, y + .10, z - k - .02), (x + .06, y + .10, z - k - .02), .017, seg=12, mat=BARE)]
        strut((x, y - .10, z - k - .03), (x + .02, 1.60, 2.70))
        strut((x, y + .10, z - k - .03), (x + .02, 1.9, 2.60))
        strut((x, y - .13, z - k - .02), (x, .86, 3.6))
    # Black louvred vents under the engine and the pan below them
    for x in (-4.78, -5.17):
        o += [pillow((x, 1.36, 3.045), (.34, .24, .13), 4, DARK, None, 20)]
        o += [box((x - .12 + i * .06, 1.482, 3.045), (.030, .012, .085), .003, SCREEN, None, 1) for i in range(5)]
    o.append(box((-4.98, 1.28, 3.115), (.92, .20, .05), .015, 0))
    p, n = S.side(-4.95, 2.72)
    o += [pad((p, n), .44, .26, .010, .004), *latch((p + n * .008 + V((.12, 0, .08)), n)), *latch((p + n * .008 + V((-.12, 0, .08)), n))]
    o += [K.pipe([(-5.30, 1.44, 3.13), (-5.31, 1.47, 3.02), (-5.33, 1.30, 2.86), (-5.35, *S.side(-5.35, 2.60)[0].yz)], .011, 8, DARK), K.pipe([(-4.56, 1.50, 3.20), (-4.53, 1.52, 3.05), (-4.50, 1.34, 2.84), (-4.50, *S.side(-4.50, 2.55)[0].yz)], .009, 8, BARE)]
    return o
# ---------------------------------------------------------------- rotors. Local frame: x out along the span, z up the shaft; the front rotor's leading edge is +y
AZIMUTH = (60, 180, 300)                          # blade directions at rest, counter-clockwise from forward. The rear rotor turns the other way, which phases it 60 degrees
DROOP, HINGE = .42, .30                           # sag of the tip at rest, flap-hinge radius
LINK = (.335, .285)                               # where the pitch arm meets its link: radius, ahead of the span axis
SWASH_Z, LINK_TOP = -.500, -.055


def blade_dir(which, i):
    _, a, u = MAST[which]
    return Matrix.Rotation(math.radians(AZIMUTH[i - 1]), 3, a) @ u


def blade_matrix(which, i):
    return Matrix.Translation(MAST[which][0]) @ shapes.basis(blade_dir(which, i), MAST[which][1])


def sag(r):
    return -DROOP * max(0, (r - HINGE) / (D.ROTOR_R - HINGE)) ** 1.9


def blade_local():
    """One blade for the front rotor in local axes. Returns [(name, pieces, material, lod)]."""
    R, c = D.ROTOR_R, D.CHORD
    n = 13
    foil = K.airfoil(1, .115, .018, n)             # starts at the leading edge, over the top
    ang = np.concatenate([np.linspace(0, math.pi, n + 1), np.linspace(math.pi, math.tau, n + 1)[1:-1]])
    pitch = lambda r: math.radians(D.TWIST * (r / R - .75))
    rs = [1.06, 1.08, 1.25, 1.42, 1.56, 1.70, 1.80, 1.90, 2.0, 2.12, 2.26, 2.5] + list(np.linspace(2.9, R - .5, 15)) + [R - .25, R - .10, R - .05, R - .02]
    loops = []
    for r in rs:
        t = float(smooth(1.45, 2.05, r))
        cc = float(np.interp(r, [1.45, 1.75, 1.90, 2.12], [.17, .30, .55, c]))
        thick = 1.0 if r < 2.2 else float(np.interp(r, [2.2, 6.5, R], [1.0, .90, .74]))
        rad = float(np.interp(r, [1.06, 1.4, 2.0], [.074, .070, .062]))
        a, lp = pitch(max(r, 2.0)) * float(smooth(1.3, 2.1, r)), []
        for (fx, fz), q in zip(foil, ang):
            y = (1 - t) * rad * math.cos(q) + t * (.25 * c + fx * cc)
            z = (1 - t) * rad * math.sin(q) + t * fz * c * thick * (1 + .35 * (1 - min(1, (r - 1.4) / .8)) if r < 2.2 else 1)
            lp.append((r, y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a) + sag(r)))
        loops.append(lp)
    last = np.array(loops[-1])
    mid = last.mean(0)
    loops.append([(R, *(mid[1:] + (p[1:] - mid[1:]) * (.985, .55))) for p in last])
    blade = [K.loft(loops)]
    at = lambda r, y, z=0: V((r, y * math.cos(pitch(r)) - z * math.sin(pitch(r)), y * math.sin(pitch(r)) + z * math.cos(pitch(r)) + sag(r)))
    te = .25 * c - c
    twist = lambda r: Matrix.Rotation(pitch(r), 3, "X")
    for k in range(3):                                             # one trim strip in three lengths, tapered at both ends, each bent by a different hair
        r0, r1 = 6.10 + .62 * k + .004, 6.10 + .62 * (k + 1) - .004
        up = (-.0015, .0010, .0025)[k]
        sec = lambda r, w: [at(r, te + .050, .0046), at(r, te + .004, .0034), at(r, te - w, up + .0008), at(r, te - w, up - .0008), at(r, te + .004, -.0034), at(r, te + .050, -.0046)]
        ends = [(r0, .003 if k == 0 else .026), (r0 + (.07 if k == 0 else .01), .026), (r1 - (.07 if k == 2 else .01), .026), (r1, .003 if k == 2 else .026)]
        blade.append(K.loft([sec(r, w) for r, w in ends]))
    for r in (8.62, 8.78, 8.94):                                   # static wicks
        p = at(r, te + .005)
        blade += [cyl(p, p + V((.01, -.035, 0)), .0045, seg=6, mat=DARK, bev=.001), cyl(p + V((.01, -.035, 0)), p + V((.035, -.12, -.002)), .0018, seg=5, mat=SEAL, bev=0)]
    root = []
    P = lambda *a: V(a)
    # Socket with its collar and bolts, blade fold lugs
    root += [lathe([(.060, 1.02), (.088, 1.025), (.092, 1.04), (.092, 1.13), (.086, 1.145), (.086, 1.20), (.078, 1.215), (.060, 1.215)], (0, 0, 0), (1, 0, 0), 24, 0), lathe([(.070, 1.30), (.0785, 1.302), (.0785, 1.348), (.070, 1.35)], (0, 0, sag(1.32)), (1, 0, 0), 24, YELLOW)]
    # Lag-hinge fork on the blade side
    for z in (.052, -.052):
        root.append(K.bevel(K.loft([[(x, y, z + e) for x, y in [(.80, .06), (.86, .105), (1.05, .082), (1.05, -.082), (.86, -.105), (.80, -.06)]] for e in (-.016, .016)]), .005, 2, 50))
    # Lag pin: oil tank above, seal housing and droop damper below
    hub = (.86, 0, 0)
    root += [lathe([(0, .075), (.110, .075), (.128, .088), (.130, .100), (.130, .150), (.122, .163), (.085, .166), (.080, .178), (.050, .180), (.046, .190), (0, .190)], hub, (0, 0, 1), 28, 0),
             lathe([(0, -.075), (.105, -.075), (.122, -.090), (.124, -.150), (.112, -.166), (.088, -.170), (.086, -.205), (.072, -.216), (.045, -.218), (.040, -.236), (0, -.238)], hub, (0, 0, 1), 26, 0),
             lathe([(0, .189), (.030, .189), (.030, .196), (.018, .198), (0, .197)], hub, (0, 0, 1), 20, BARE)]
    for i, a in enumerate((20, 140, 262)):                         # sight plugs: brass
        d = V((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
        p = V(hub) + V((0, 0, .126)) + d * .126
        root += [cyl(p, p + d * .014, .017, seg=6, mat=COPPER, bev=.002), cyl(p + d * .010, p + d * .022, .010, seg=12, mat=COPPER, bev=.002)]
    root += bolts(K.ring_points(P(.86, 0, .163), (0, 0, 1), .104, 10), (0, 0, 1), .0065, .006, BARE) + bolts(K.ring_points(P(.86, 0, -.167), (0, 0, -1), .100, 8), (0, 0, -1), .0065, .006, BARE)
    d = V((math.cos(.9), math.sin(.9), 0))
    root += [box(V(hub) + d * .06 + P(0, 0, .182), (.05, .035, .022), .005, 0, R3(50, "Z")), K.pipe([V(hub) + d * .07 + P(0, 0, .19), V(hub) + d * .10 + P(0, 0, .215), V(hub) + d * .15 + P(0, 0, .205)], .008, 8, BARE)]
    # Pitch-bearing housing
    root += [lathe([(.055, .40), (.098, .405), (.104, .415), (.104, .455), (.092, .468), (.088, .55), (.098, .560), (.098, .585), (.086, .600), (.084, .70), (.094, .712), (.094, .742), (.082, .755), (.055, .755)], (0, 0, 0), (1, 0, 0), 26, 0),
             lathe([(.080, .622), (.0865, .628), (.0865, .646), (.080, .648)], (0, 0, 0), (1, 0, 0), 26, YELLOW)]
    root += bolts(K.ring_points(P(.455, 0, 0), (1, 0, 0), .086, 12), (1, 0, 0), .007, .013, BARE) + bolts(K.ring_points(P(.742, 0, 0), (1, 0, 0), .080, 10, .2), (1, 0, 0), .006, .010, BARE)
    root.append(K.loft([[(x, y * w, z * h) for y, z in K.section(1, 1, 1, 0, q, q, 24)] for x, w, h, q in ((.74, .080, .080, 2), (.785, .088, .036, 4), (.86, .100, .034, 4), (.955, .060, .032, 4), (.965, .050, .028, 4))]))
    # Inner block round the flap pin
    root += [K.loft([[(x, y * w, z * h) for y, z in K.section(1, 1, 1, 0, q, q, 28)] for x, w, h, q in ((.225, .040, .050, 3), (.245, .056, .066, 3), (.30, .060, .078, 3), (.36, .068, .070, 2.6), (.41, .085, .085, 2))])]
    # Pitch arm with a lightening hole, reaching ahead and inboard to its link
    arm = K.loft([[(x, y, z) for x, y in K.round_poly([(.585, .055), (.585, .115), (LINK[0] + .050, LINK[1] + .030), (LINK[0] - .012, LINK[1] + .034), (LINK[0] - .034, LINK[1] - .010), (.440, .060)], .018, 4)] for z in (-.034, .022)])
    K.boolean(arm, K.loft([[(x, y, z) for x, y in K.round_poly([(.535, .115), (.415, .215), (.400, .200), (.470, .105)], .012, 4)] for z in (-.1, .1)]))
    root.append(K.bevel(arm, .004, 1, 50))
    root += [cyl((LINK[0], LINK[1], -.040), (LINK[0], LINK[1], .040), .021, seg=14, mat=BARE), K.ellipsoid((LINK[0], LINK[1], LINK_TOP), (.026, .026, .022), 12, BARE)]
    # Lag damper, between the pitch housing and the blade socket on the trailing side
    a, b = P(.545, -.150, .012), P(1.095, -.145, .006)
    L = lambda t: a.lerp(b, t)
    root += [cyl(L(.05), L(.54), .048, seg=24, mat=0, bev=.006), cyl(L(.02), L(.08), .036, seg=20, mat=DARK), cyl(L(.53), L(.565), .040, seg=20, mat=DARK), cyl(L(.55), L(.93), .0165, seg=14, mat=BARE), cyl(L(.86), L(.95), .024, seg=14, mat=0)]
    for t in (.13, .46):
        root.append(cyl(L(t - .008), L(t + .008), .0515, seg=24, mat=DARK, bev=.002))
    root += [box(P(.545, -.118, .012), (.052, .085, .042), .008, 0), cyl(P(.545, -.150, -.034), P(.545, -.150, .058), .015, seg=12, mat=BARE), box(P(1.095, -.112, .006), (.060, .095, .046), .008, 0), cyl(P(1.095, -.145, -.040), P(1.095, -.145, .052), .015, seg=12, mat=BARE)]
    root += [cyl(L(.20) + P(0, 0, .045), L(.20) + P(0, 0, .070), .012, seg=10, mat=COPPER, bev=.002), box(L(.30) + P(0, 0, .048), (.09, .040, .020), .006, 0)]
    # Bonding strap and oil line
    root += [K.pipe(K.spline([(.62, .088, .045), (.70, .125, .085), (.79, .118, .112), (.80, .095, .120)], 10), .0045, 6, BARE), K.pipe(K.spline([(.72, .02, .092), (.77, -.01, .120), (.765, -.055, .13), (.795, -.09, .128)], 9), .005, 6, SEAL)]
    return [("Blade", blade, "blade", 3), ("Blade_Root", root, "metal_dark", 2)]


def hub_local():
    """The part of the hub that only turns, in local axes with blade 1 along x."""
    z = V((0, 0, 1))
    o = [cyl((0, 0, -.78), (0, 0, -.12), .092, seg=32, mat=BARE, bev=.004), lathe([(.10, -.215), (.125, -.21), (.128, -.16), (.10, -.15)], (0, 0, 0), z, 32, 0),
         lathe([(0, -.15), (.135, -.15), (.160, -.125), (.166, -.10), (.166, .085), (.150, .105), (0, .105)], (0, 0, 0), z, 40, 0)]
    # Central oil tank, crowned, with sight plugs and a bolted ring
    o += [lathe([(0, .100), (.185, .100), (.205, .108), (.212, .122), (.212, .150), (.200, .166), (.150, .176), (.085, .188), (.080, .200), (.045, .204), (.042, .214), (0, .214)], (0, 0, 0), z, 40, 0)]
    o += bolts(K.ring_points((0, 0, .167), z, .178, 18), z, .0065, .007, BARE)
    for k in range(3):
        m = Matrix.Rotation(math.tau * k / 3, 4, "Z")
        q = []
        for s in (1, -1):                         # flap-pin yoke with toothed bearing caps
            q.append(K.bevel(K.loft([[(x, y, zz) for x, zz in K.round_poly([(.10, -.115), (.30, -.092), (.372, -.055), (.372, .055), (.30, .092), (.10, .100)], .030, 4)] for y in (s * .072, s * .135)]), .005, 1, 50))
            q.append(lathe([(0, .130), (.074, .130), (.078, .136), (.078, .150), (.070, .158), (.050, .158), (.046, .150), (.018, .150), (.014, .164), (0, .164)], (.30, 0, 0), (0, s, 0), 24, 0))
            q += [box((.30 + .078 * math.cos(a), s * .144, .078 * math.sin(a)), (.012, .016, .010), .002, DARK, R3(-math.degrees(a), "Y"), 1) for a in np.linspace(0, math.tau, 13)[:-1]]
            q += bolts([(.30 + .058 * math.cos(a), s * .158, .058 * math.sin(a)) for a in np.linspace(.26, math.tau + .26, 7)[:-1]], (0, s, 0), .0055, .004, BARE)
        a = math.radians(60)
        d = V((math.cos(a), math.sin(a), 0))
        q += [cyl(d * .206 + z * .135, d * .222 + z * .135, .016, seg=6, mat=COPPER, bev=.002), cyl(d * .218 + z * .135, d * .230 + z * .135, .009, seg=10, mat=COPPER, bev=.002)]
        # Droop stop under each arm: bracket, roller and its counterweight
        q += [box((.245, 0, -.145), (.13, .085, .045), .008, 0), box((.315, 0, -.118), (.05, .070, .040), .006, BARE), cyl((.27, -.060, -.150), (.27, .060, -.150), .015, seg=12, mat=BARE), K.pipe([(.24, .055, -.155), (.30, .095, -.175), (.35, .095, -.165)], .009, 8, DARK), pillow((.365, .095, -.163), (.055, .036, .036), 3, DARK, None, 14)]
        # Lubrication line from the hub tank to the flap bearing
        q.append(K.pipe(K.spline([(.16, .10, .165), (.215, .135, .165), (.255, .150, .125), (.285, .140, .085)], 9), .0048, 6, BARE))
        o += [to(x, m) for x in q]
    return o


def rain_shield():
    """Rotating dome below the hub: smooth crown, two blisters, one gaiter for each pitch link."""
    z = V((0, 0, 1))
    o = [lathe([(.120, -.262), (.150, -.236), (.36, -.238), (.47, -.245), (.54, -.262), (.585, -.290), (.602, -.325), (.598, -.352), (.585, -.369), (.566, -.370), (.556, -.352), (.550, -.315), (.48, -.280), (.13, -.268)], (0, 0, 0), z, 60, 0)]
    for a in (0, 175):
        p = V((.37 * math.cos(math.radians(a)), .37 * math.sin(math.radians(a)), -.262))
        o.append(pillow(p, (.23, .17, .075), 3.2, 0, R3(a, "Z"), 28))
    for k in range(3):
        m = R3(120 * k, "Z")
        p = m @ V((LINK[0], LINK[1], 0))
        o.append(lathe([(.024, -.215), (.040, -.216), (.048, -.226), (.056, -.232), (.066, -.246), (.078, -.250), (.078, -.27), (.024, -.27)], (p.x, p.y, -.012), z, 24, SEAL))
        o += bolts([m @ V((.552 * math.cos(q), .552 * math.sin(q), -.268)) for q in np.linspace(0, math.radians(120), 7)[:-1]], z, .008, .005, BARE)
    return o


def swash_rotating_local():
    z = V((0, 0, 1))
    o = [lathe([(.20, SWASH_Z + .010), (.33, SWASH_Z + .012), (.345, SWASH_Z + .025), (.345, SWASH_Z + .055), (.33, SWASH_Z + .066), (.20, SWASH_Z + .070)], (0, 0, 0), z, 40, 0)]
    for k in range(3):
        m = Matrix.Rotation(math.tau * k / 3, 4, "Z")
        p, q = V((LINK[0], LINK[1], SWASH_Z + .05)), V((LINK[0], LINK[1], LINK_TOP))
        d = V((p.x, p.y, 0)).normalized()
        x = [box(d * .375 + z * (SWASH_Z + .04), (.15, .055, .045), .008, 0, R3(math.degrees(math.atan2(d.y, d.x)), "Z")), cyl(p, q - z * .035, .0135, seg=12, mat=0), cyl(p + z * .10, p + z * .26, .019, seg=14, mat=0), K.ellipsoid(p, (.026, .026, .026), 12, BARE)]
        x += [box(q - z * .012, (.050, .046, .050), .010, 0), cyl(q - z * .060, q - z * .035, .019, seg=6, mat=BARE, bev=.002)]
        o += [to(y, m) for y in x]
    for a in (60, 240):                            # drive scissors to the shaft
        d = R3(a, "Z") @ V((1, 0, 0))
        o.append(K.pipe([d * .24 + z * (SWASH_Z + .065), d * .20 + z * (SWASH_Z + .135), d * .10 + z * (SWASH_Z + .20)], .015, 8, 0))
    return o


def swash_fixed_local():
    z = V((0, 0, 1))
    o = [lathe([(.17, SWASH_Z - .055), (.34, SWASH_Z - .055), (.352, SWASH_Z - .042), (.352, SWASH_Z - .012), (.34, SWASH_Z - .002), (.17, SWASH_Z)], (0, 0, 0), z, 40, 0)]
    for a in (35, 145, 270):                       # actuator rods
        d = R3(a, "Z") @ V((1, 0, 0))
        o += [cyl(d * .33 + z * (SWASH_Z - .03), d * .34 + z * (SWASH_Z - .20), .017, seg=12, mat=BARE), box(d * .345 + z * (SWASH_Z - .03), (.05, .05, .045), .008, 0, R3(a, "Z"))]
    return o


def rotors(m):
    for which, s in (("Front", 1), ("Rear", -1)):
        base = Matrix.Translation(MAST[which][0]) @ shapes.basis(blade_dir(which, 1), MAST[which][1])

        def place(objs, M):
            """Rear rotor turns clockwise, so its parts are the mirror image."""
            out = []
            for o in flat(objs):
                if s < 0:
                    q = K.mirror_y(o)
                    K.delete(o)
                    o = q
                out.append(to(o, M))
            return out
        rb, sw = f"Rotor_{which}", f"Swashplate_{which}"
        m.part(f"Rotor_{which}_Hub", place(hub_local(), base), rb, "metal_dark", "rotor", lod=3)
        m.part(f"Rotor_{which}_Shield", place(rain_shield(), base), rb, "paint_dark", "rotor", lod=3)
        m.part(f"{sw}_Rotating", place(swash_rotating_local(), base), sw + "_Rotating", "metal_dark", "rotor", lod=2)
        m.part(f"{sw}_Fixed", place(swash_fixed_local(), base), sw + "_Fixed", "steel", "rotor", lod=1)
        for i in (1, 2, 3):
            for name, objs, mat, lod in blade_local():
                m.part(f"{name}_{which}_{i}", place(objs, blade_matrix(which, i)), f"Blade_{which}_{i}", mat, "rotor", lod=lod)
        h, a, _ = MAST[which]
        m.part(f"Rotor_{which}_Blur", cone_disc(which), rb, "rotor_blur", "fx", fx=True)


def cone_disc(which):
    """Annulus that follows the sag of the blades, for the spinning-rotor material. Rows run from root to tip."""
    h, a, u = MAST[which]
    w = a.cross(u)
    ring = lambda r: [h + a * (sag(r) * .35 + .02) + (u * math.cos(t) + w * math.sin(t)) * r for t in np.linspace(0, math.tau, 96, endpoint=False)]
    return [K.loft([ring(r) for r in (1.75, 4.0, 6.6, D.ROTOR_R)], cap=False)]


def rest_z(which, r, az):
    pass


# ---------------------------------------------------------------- landing gear
SINK = .008                                        # tyres settle this much into the ground
TWIN, REAR_LEG_Y, TRAIL = .19, 1.52, .10


def wheel_z(x):
    """Height of a wheel centre in the level frame so that the tyre stands on the ground."""
    a = math.radians(D.STANCE)
    return (D.WHEEL_R - SINK - x * math.sin(a)) / math.cos(a)


def gear_points(tag):
    """Fixed points of one leg on the left side: torque-link pivots on the cylinder and on the piston, knee."""
    if tag[0] == "F":
        x, y = D.GEAR_F
        zc = wheel_z(x)
        A, B, d = V((x - .080, y, zc + .345)), V((x - .080, y, zc + .055)), V((-1, 0, 0))
    else:
        x, y = D.GEAR_R[0], REAR_LEG_Y
        zc = wheel_z(x - TRAIL)
        A, B, d = V((x + .072, y, zc + .345)), V((x + .072, y, zc + .085)), V((1, 0, 0))
    k = (A + B) / 2 + d * .165
    s = 1 if tag[1] == "L" else -1
    return [V((p.x, p.y * s, p.z)) for p in (A, B, k)]


def tyre(c, r, w, s=1):
    """Ribbed aircraft tyre on a forged rim. Outer face towards s."""
    hw, rim = w / 2, .47 * r
    side = [(rim, -.80), (rim + .022, -.88), (rim + .065, -.985), (rim + .105, -1.0), (r - .040, -.90), (r - .014, -.74), (r - .002, -.56)]
    prof = [(a, b * hw) for a, b in side]
    for g, wd in ((-.34, .005), (0, .005), (.34, .005)):
        prof += [(r, g * hw - wd), (r - .009, g * hw - wd * .6), (r - .009, g * hw + wd * .6), (r, g * hw + wd)]
    prof += [(a, -b * hw) for a, b in side[::-1]]
    o = [K.set_mat(lathe(prof, c, (0, 1, 0), 44, 0), RUBBER)]
    q = rim
    o.append(lathe([(0, -.30), (q * .55, -.30), (q * .80, -.52), (q - .004, -.60), (q - .004, -.86), (q + .010, -.90), (q + .012, -.82), (q + .002, -.72), (q + .002, .72), (q + .012, .82), (q + .010, .90), (q - .006, .86), (q - .012, .58), (q * .80, .40), (q * .62, .30), (q * .48, .36), (q * .42, .60), (q * .36, .66), (q * .30, .66), (q * .28, .74), (0, .76)],
                     (0, 0, 0), (0, s, 0), 36, 0))
    o[-1].data.transform(Matrix.Translation(c) @ Matrix.Diagonal((1, hw, 1, 1)))
    for i in range(8):
        a = math.tau * i / 8
        d = V((math.cos(a), 0, math.sin(a)))
        p = V(c) + d * q * .70 + V((0, s * hw * .36, 0))
        o += [cyl(p - V((0, s * .01, 0)), p + V((0, s * .012, 0)), .009, seg=6, mat=BARE, bev=.0015)]
        p = V(c) + d * q * .895 + V((0, s * hw * .46, 0))
        o.append(cyl(p, p + V((0, s * .010, 0)), .0125, seg=10, mat=DARK, bev=.0))
    p = V(c) + V((q * .84, s * hw * .50, .02))
    o += [cyl(p, p + V((.004, s * .035, 0)), .0045, seg=8, mat=COPPER, bev=.001), cyl(V(c) + V((0, s * hw * .74, 0)), V(c) + V((0, s * hw * .84, 0)), .016, seg=6, mat=BARE, bev=.002)]
    return o


def brake(c, s):
    """Disc pack and caliper on the inboard side of a wheel; s points to the wheel."""
    c = V(c)
    y = V((0, s, 0))
    o = [cyl(c - y * .012, c + y * .012, .118, seg=36, mat=BARE, bev=.002), lathe([(.035, -.030), (.075, -.030), (.085, -.022), (.085, .010), (.035, .012)], c, y, 28, 0)]
    for a in (35, 145):
        m = R3(-a, "Y")
        o += [box(c + m @ V((.098, 0, 0)) - y * .008, (.060, .062, .105), .010, 0, m), cyl(c + m @ V((.092, 0, .024)) - y * .045, c + m @ V((.092, 0, .024)) - y * .02, .017, seg=14, mat=BARE), cyl(c + m @ V((.092, 0, -.024)) - y * .045, c + m @ V((.092, 0, -.024)) - y * .02, .017, seg=14, mat=BARE)]
    return o


def torque_arm(a, b, w0, w1, mat=0):
    """Forged A-arm from the wide pivot a to the knee b."""
    a, b = V(a), V(b)
    d = (b - a).normalized()
    y = V((0, 1, 0))
    n = d.cross(y)
    L = (b - a).length
    sec = lambda t, w, h: [a + d * t + y * p + n * q for p, q in ((-w, -h), (w, -h), (w, h), (-w, h))]
    body = K.bevel(K.loft([sec(0, w0, .011), sec(L * .5, (w0 + w1) * .46, .010), sec(L, w1, .011)], mat), .004, 1, 50)
    hole = K.loft([[a + d * t + y * p + n * e for t, p in ((L * .22, w0 * .55), (L * .22, -w0 * .55), (L * .70, -w1 * .45), (L * .70, w1 * .45))] for e in (-.05, .05)], mat)
    K.boolean(body, hole)
    return [body, cyl(a - y * (w0 + .008), a + y * (w0 + .008), .016, seg=14, mat=mat), cyl(b - y * (w1 + .004), b + y * (w1 + .004), .014, seg=14, mat=mat), cyl(a - y * (w0 + .014), a + y * (w0 + .014), .008, seg=8, mat=BARE)]


def gear_front():
    """Left front leg: (fixed, sliding, wheels, upper link, lower link)."""
    x, y = D.GEAR_F
    zc = wheel_z(x)
    c = V((x, y, zc))
    Z = V((0, 0, 1))
    A, B, k = gear_points("FL")
    fixed = [lathe([(0, .30), (.060, .30), (.068, .306), (.068, .328), (.058, .335), (.058, .43), (.064, .435), (.064, .455), (.058, .46), (.058, .56), (.078, .57), (.078, .60), (.070, .61), (.070, .84), (0, .84)], c, Z, 32, 0),
             box(A + V((.030, 0, 0)), (.055, .085, .055), .010, 0), cyl(A - V((0, .060, 0)), A + V((0, .060, 0)), .019, seg=16, mat=0)]
    fixed += [box(c + V((.075, 0, .445)), (.080, .055, .040), .008, 0), cyl(c + V((.105, 0, .415)), c + V((.105, 0, .475)), .012, seg=10, mat=BARE)]
    for a in (45, -45, 135, -135):                                  # upper braces inside the well
        d = R3(a, "Z") @ V((1, 0, 0))
        fixed.append(cyl(c + d * .06 + Z * .60, c + d * .13 + Z * .72, .014, seg=10, mat=0))
    fixed += [cyl(c + V((0, .062, .37)), c + V((0, .078, .37)), .010, seg=8, mat=BARE), box(c + V((0, .060, .50)), (.040, .010, .055), .002, DARK)]
    leg = [cyl(c + Z * .05, c + Z * .46, .0435, seg=28, mat=BARE, bev=.002), lathe([(0, -.062), (.050, -.062), (.060, -.052), (.062, .040), (.052, .066), (.0445, .078), (0, .078)], c, Z, 28, 0),
           cyl(c - V((0, .105, 0)), c + V((0, .105, 0)), .047, seg=24, mat=0), cyl(c - V((0, .255, 0)), c + V((0, .255, 0)), .027, seg=18, mat=BARE), box(B + V((.035, 0, 0)), (.055, .080, .050), .010, 0), cyl(B - V((0, .055, 0)), B + V((0, .055, 0)), .018, seg=16, mat=0),
           box(c + V((.05, 0, -.045)), (.05, .05, .03), .006, DARK), K.pipe([c + V((.06, 0, -.055)), c + V((.095, 0, -.075)), c + V((.095, 0, -.035)), c + V((.062, 0, -.03))], .007, 8, DARK)]
    for e in (1, -1):
        leg += brake(c + V((0, e * .098, 0)), e)
        leg += [K.pipe(K.spline([c + V((.062, 0, .285)), c + V((.075, e * .02, .20)), c + V((.085, e * .055, .11)), c + V((.080, e * .066, .07)), c + V((.080, e * .060, .055))], 12), .0048, 6, SEAL)]
    leg += [box(c + V((.055, 0, .285)), (.030, .035, .022), .004, BARE)]
    wheels = flat([tyre(c + V((0, e * TWIN, 0)), D.WHEEL_R, .205, e) for e in (1, -1)])
    return fixed, leg, wheels, torque_arm(A, k, .042, .020), torque_arm(B, k, .038, .018, 0)


def gear_rear():
    """Left rear leg: (fixed, swivelling cylinder, sliding, wheel, upper link, lower link)."""
    x, y = D.GEAR_R[0], REAR_LEG_Y
    wx, wy = x - TRAIL, D.GEAR_R[1]
    zc = wheel_z(wx)
    c, Z = V((x, y, zc)), V((0, 0, 1))
    A, B, k = gear_points("RL")
    fixed = [lathe([(.062, .485), (.088, .485), (.094, .492), (.094, .560), (.084, .570), (.084, .90), (.062, .90)], c, Z, 32, 0),
             K.bevel(K.loft([[(px, y + e, pz) for px, pz in ((x + .08, zc + .50), (x + .08, zc + .60), (x + .42, zc + .60), (x + .42, zc + .505))] for e in (-.045, .045)]), .008, 2),
             box((x + .30, y, zc + .47), (.10, .13, .07), .012, 0), cyl((x + .30, y - .075, zc + .47), (x + .30, y + .075, zc + .47), .020, seg=14, mat=BARE), box((x - .11, y, zc + .60), (.10, .12, .10), .012, 0)]
    fixed += bolts(K.ring_points(c + Z * .485, -Z, .077, 8), -Z, .008, .007, BARE)
    swivel = [lathe([(0, .300), (.056, .300), (.064, .306), (.064, .326), (.054, .334), (.054, .41), (.070, .420), (.074, .432), (.074, .470), (.056, .482), (.056, .62), (0, .62)], c, Z, 32, 0), box(A - V((.028, 0, 0)), (.055, .080, .055), .010, 0), cyl(A - V((0, .055, 0)), A + V((0, .055, 0)), .018, seg=16, mat=0),
              box(c + V((-.075, 0, .447)), (.07, .05, .03), .006, 0)]
    leg = [cyl(c + Z * .06, c + Z * .46, .0405, seg=26, mat=BARE, bev=.002), lathe([(0, .010), (.050, .010), (.058, .020), (.060, .125), (.050, .142), (.042, .150), (0, .150)], c, Z, 28, 0), box(B - V((.028, 0, 0)), (.055, .075, .050), .010, 0), cyl(B - V((0, .050, 0)), B + V((0, .050, 0)), .017, seg=16, mat=0),
           K.loft([[V((px, y + yy, zc + dz + zz)) for yy, zz in K.section(.030, h, h, 0, 3.2, 3.2, 24)] for px, dz, h in ((x + .02, .060, .046), (x - .05, .035, .048), (wx - .01, 0, .046), (wx - .045, 0, .028))]),
           cyl((wx, y - .035, zc), (wx, wy + .060, zc), .026, seg=18, mat=BARE), cyl((wx, y - .05, zc), (wx, y - .034, zc), .034, seg=6, mat=BARE, bev=.003)]
    leg += brake((wx, y + .060, zc), 1)
    leg += [K.pipe(K.spline([c + V((.03, -.045, .27)), c + V((.01, -.065, .19)), c + V((-.05, -.052, .11)), c + V((-.13, -.030, .10)), c + V((-.165, .012, .062))], 14), .0048, 6, SEAL), box(c + V((.025, -.040, .275)), (.028, .020, .022), .003, BARE), box(c + V((.06, 0, .035)), (.05, .05, .03), .006, DARK)]
    return fixed, swivel, leg, tyre(V((wx, wy, zc)), D.WHEEL_R, .205, 1), torque_arm(A, k, .040, .020), torque_arm(B, k, .036, .018)


def keep_links(arm, m, unit):
    """Torque links: both arms always meet at the knee, whatever the oleo does."""
    for tag in ("FL", "FR", "RL", "RR"):
        A0, B0, K0 = gear_points(tag)
        top = "Fuselage" if tag[0] == "F" else "Swivel_" + tag
        A, P, B = rig.carried(arm, m, top, A0, unit), rig.carried(arm, m, top, K0, unit), rig.carried(arm, m, "LandingGear_" + tag, B0, unit)
        L, mid, ax = (K0 - A0).length * unit, (A + B) / 2, (B - A).normalized()
        out = P - mid
        out = (out - ax * out.dot(ax)).normalized()
        knee = mid + out * math.sqrt(max(0, L * L - (B - A).length_squared / 4))
        rig.aim(arm, "TorqueLink_Upper_" + tag, knee), rig.aim(arm, "TorqueLink_Lower_" + tag, knee)


def landing_gear(m):
    f, l, w, a, b = gear_front()
    r = gear_rear()
    for s, n in ((1, "L"), (-1, "R")):
        g = (lambda objs: flat(objs)) if s < 0 else (lambda objs: [K.copy(o) for o in flat(objs)])

        def put(name, objs, bone, mat="paint", lod=3):
            objs = g(objs)
            if s < 0:
                q = [K.mirror_y(o) for o in objs]
                for o in objs:
                    K.delete(o)
                objs = q
            m.part(name, objs, bone, mat, "gear", lod=lod)
        put(f"Gear_Cylinder_F{n}", f, "Fuselage"), put(f"Gear_Leg_F{n}", l, f"LandingGear_F{n}"), put(f"Wheels_F{n}", w, f"Wheel_F{n}")
        put(f"TorqueLink_Upper_F{n}", a, f"TorqueLink_Upper_F{n}", lod=2), put(f"TorqueLink_Lower_F{n}", b, f"TorqueLink_Lower_F{n}", lod=2)
        put(f"Gear_Mount_R{n}", r[0], "Fuselage"), put(f"Gear_Cylinder_R{n}", r[1], f"Swivel_R{n}"), put(f"Gear_Leg_R{n}", r[2], f"LandingGear_R{n}"), put(f"Wheel_R{n}", r[3], f"Wheel_R{n}")
        put(f"TorqueLink_Upper_R{n}", r[4], f"TorqueLink_Upper_R{n}", lod=2), put(f"TorqueLink_Lower_R{n}", r[5], f"TorqueLink_Lower_R{n}", lod=2)
# ---------------------------------------------------------------- outside fittings
HOOKS = {"Front": 2.08, "Centre": 0.0, "Rear": -1.98}
NAV = (2.86, 1.30)                                 # x, z of the side lights on the fuel pods


def cargo_hook(x, z0, big=False):
    """Hook on its beam: side plates, load beam, keeper, release unit."""
    k = 1.15 if big else 1.0
    P = lambda dx, dy, dz: V((x + dx * k, dy * k, z0 + dz * k))
    o = [box(P(0, 0, .008), (.30 * k, .22 * k, .030), .006, 0)]
    o += bolts([P(a * .12, b * .085, -.007) for a in (1, -1) for b in (1, -1)], (0, 0, -1), .010, .008, BARE)
    o += [box(P(a, 0, -.045), (.030 * k, .10 * k, .09 * k), .006, 0) for a in (.075, -.075)] + [cyl(P(-.115, 0, -.070), P(.115, 0, -.070), .017 * k, seg=16, mat=BARE)]
    out = [(-.075, -.05), (.075, -.05), (.105, -.12), (.100, -.21), (.060, -.265), (.020, -.255), (.045, -.205), (.030, -.150), (-.030, -.150), (-.060, -.20), (-.085, -.19), (-.100, -.12)]
    for e in (.040, -.040):
        o.append(K.bevel(K.loft([[P(a, e + t, b) for a, b in K.round_poly(out, .012, 3)] for t in (-.007, .007)]), .002, 1, 50))
    beam = [P(-.052, 0, -.175), P(-.075, 0, -.235), P(-.045, 0, -.300), P(.015, 0, -.315), P(.062, 0, -.280), P(.070, 0, -.225)]
    o.append(K.sweep([(.022 * math.cos(a) * k, .016 * math.sin(a) * k) for a in np.linspace(0, math.tau, 13)[:-1]], K.spline(beam, 16), DARK, (0, 1, 0)))
    o += [cyl(P(-.052, -.056, -.170), P(-.052, .056, -.170), .013 * k, seg=12, mat=BARE), cyl(P(.060, -.056, -.110), P(.060, .056, -.110), .012 * k, seg=12, mat=BARE), cyl(P(.066, -.044, -.225), P(.066, .044, -.225), .010 * k, seg=10, mat=BARE)]
    o += [box(P(-.02, .078, -.105), (.11 * k, .055 * k, .070 * k), .010, DARK), cyl(P(.035, .078, -.105), P(.075, .078, -.105), .016 * k, seg=14, mat=COPPER), K.pipe(K.spline([P(.075, .078, -.105), P(.12, .085, -.09), P(.13, .06, -.03), P(.12, .04, .005)], 10), .008, 8, SEAL)]
    return o


def fin_antenna(hit, h, c, sweep=.35, thick=.14, rod=0, mat=DARK, foot=True, d=None):
    """Blade antenna square to the skin; rod adds the trailing bar of the towel-rail type."""
    p, n = hit
    n = V(d) if d else n
    fwd = V((1, 0, 0)) - n * n.x
    m = Matrix((fwd.normalized(), n.cross(fwd).normalized(), n)).transposed()
    f = K.airfoil(1, thick, n=8)
    o = [K.loft([[p + m @ V((c * .5 + px * c * w - sweep * h * t, pz * c * w, h * t - .01)) for px, pz in f] for t, w in ((0, 1), (.55, .84), (.95, .70), (1.0, .62))], mat)]
    if foot:
        o.append(K.loft([[p + m @ V((a * (c * .62 + g), b * (.045 + g), w)) for a, b in [(math.cos(q), math.sin(q)) for q in np.linspace(0, math.tau, 25)[:-1]]] for g, w in ((.0, -.012), (.0, .004), (-.004, .007))], mat))
    if rod:
        a = p + m @ V((c * .45 - sweep * h, 0, h * .97))
        o += [cyl(a, a - fwd.normalized() * rod, .0125, .009, seg=10, mat=mat), K.ellipsoid(a - fwd.normalized() * rod, (.012, .012, .012), 10, mat)]
    return o


def lamp(hit, r, lens=WHITE, depth=.012, mat=DARK):
    """Flush lamp: bezel, lens, screws."""
    p, n = hit
    return [lathe([(r * 1.24, -.006), (r * 1.24, .004), (r * 1.18, .008), (r * 1.02, .009), (r * .98, .001), (r * .98, -.006)], p, n, 28, mat), lathe([(0, depth), (r * .5, depth * .82), (r * .85, depth * .35), (r * .99, -.002), (0, -.004)], p, n, 28, lens)] + \
        bolts(K.ring_points(p + n * .008, n, r * 1.12, 6), n, .004, .002, BARE)


def beacon(hit, lens, r=.062):
    p, n = hit
    return [cyl(p - n * .015, p + n * .014, r * 1.25, seg=28, mat=DARK), lathe([(r, .012), (r, .045), (r * .90, .072), (r * .60, .090), (0, .098), (0, .012)], p, n, 28, lens), lathe([(r * .99, .024), (r * 1.06, .026), (r * 1.06, .034), (r * .99, .036)], p, n, 28, BARE)]


def fuel_cap(hit):
    p, n = hit
    m = frame(n, (1, 0, 0))
    return [lathe([(.098, -.008), (.098, .003), (.090, .007), (.072, .006), (.066, -.002), (.066, -.008)], p, n, 32, DARK), cyl(p - n * .008, p + n * .002, .067, seg=28, mat=0, bev=.002), box(p + n * .006, (.095, .018, .012), .004, BARE, m @ R3(35, "Z")), cyl(p, p + n * .008, .018, seg=14, mat=BARE, bev=.002)] + \
        bolts(K.ring_points(p + n * .006, n, .082, 8), n, .005, .002, BARE)


def dispenser(S, x, z, s, turn):
    """Flare and chaff bucket: housing on a tilted bracket, thirty square cartridges."""
    p, n = S.side(x, z, s)
    m = frame(n) @ R3(turn * -s, "Z")
    q = lambda a, b, c: p + m @ V((a, b, c))
    o = [box(q(0, 0, .010), (.34, .40, .030), .006, 0, m), box(q(0, 0, .085), (.300, .345, .125), .010, DARK, m), box(q(0, 0, .149), (.285, .330, .010), .003, DARK, m, 1)]
    for i in range(5):
        for j in range(6):
            o.append(box(q(-.112 + i * .056, -.135 + j * .054, .1545), (.043, .043, .0035), .0012, SEAL if (i, j) not in ((1, 4), (3, 0)) else BARE, m, 1))
    o += bolts([q(a * .155, b * .18, .025) for a in (1, -1) for b in (1, 0, -1)], n, .008, .006, BARE)
    o += [cyl(q(-.10, -.165, .06), q(-.10, -.215, .06), .018, seg=12, mat=COPPER), K.pipe(K.spline([q(-.10, -.21, .06), q(-.09, -.26, .05), q(-.06, -.29, .02), q(-.05, -.30, -.01)], 9), .009, 8, SEAL)]
    return o


def nose_fittings(S):
    o, g = [], []
    for s in (1, -1):
        # Pitot-static probe on its cone, radar-warning antenna above it
        p, n = S.cast((9, s * .545, 1.955), (-1, 0, 0))
        d = V((1, 0, .035)).normalized()
        o += [lathe([(.078, -.05), (.078, .0), (.066, .02), (.048, .075), (.030, .125), (.024, .150), (.0, .15)], p, (d * .75 + n * .25).normalized(), 28, 0), cyl(p + d * .10 + n * .02, p + d * .44 + n * .02, .0165, .0125, seg=16, mat=BARE, bev=.003), cyl(p + d * .438 + n * .02, p + d * .4405 + n * .02, .006, seg=10, mat=SEAL, bev=0), cyl(p + d * .15 + n * .02, p + d * .175 + n * .02, .022, seg=16, mat=DARK)]
        o += [pad((p, n), .165, .165, .005, .002), *bolts([p + frame(n) @ V((a * .070, b * .070, .005)) for a in (1, -1) for b in (1, -1)], n, .005, .002, BARE)]
        p, n = S.cast((9, s * .68, 2.135), (-1, 0, 0))
        d = V((.72, s * .60, .10)).normalized()
        o += [lathe([(.082, -.09), (.078, .0), (.064, .030), (.055, .040), (0, .040)], p, d, 28, 0), lathe([(.046, .035), (.046, .068), (.040, .078), (0, .080)], p, d, 24, DARK)] + [box(p + frame(d) @ R3(t, "Z") @ V((.046, 0, .055)), (.006, .008, .024), .001, DARK, frame(d) @ R3(t, "Z"), 1) for t in range(0, 360, 30)]
        # Windscreen wiper: motor boss on the header, arm, blade lying on the glass
        b = S.cast((9, s * .245, 2.885), (-1, 0, 0))
        q = [S.cast((9, s * y, z), (-1, 0, 0)) for y, z in ((.300, 2.70), (.345, 2.50))]
        o += [cyl(b[0] - b[1] * .01, b[0] + b[1] * .040, .024, seg=18, mat=DARK), K.pipe([b[0] + b[1] * .032, q[0][0] + q[0][1] * .034, q[1][0] + q[1][1] * .026], .0075, 8, DARK), K.pipe([b[0] + b[1] * .032 + V((0, s * .02, .01)), q[0][0] + q[0][1] * .034 + V((0, s * .012, 0))], .005, 6, BARE)]
        w = [S.cast((9, s * y, z), (-1, 0, 0)) for y, z in ((.292, 2.745), (.335, 2.62), (.372, 2.47))]
        o += [K.sweep([(-.004, 0), (-.0015, .014), (.0015, .014), (.004, 0), (0, -.001)], [a + n * .012 for a, n in w], SEAL, w[1][1]), K.pipe([a + n * .026 for a, n in w], .0045, 6, DARK)]
        # Static port, air-data plate
        o += [pad(S.side(6.62, 1.18, s), .10, .10, .003, .001, BARE), knob(S.side(6.62, 1.18, s), .010, .004, SEAL, 10, .001)]
        # Landing and search lights in the chin
        o += lamp(S.under(6.72, s * .36), .092)
        # Temperature probe and eyebrow pin above the glass
        o += [cyl((lambda h: h[0] - h[1] * .01)(S.cast((9, s * .40, 2.94), (-1, 0, 0))), (lambda h: h[0] + h[1] * .05)(S.cast((9, s * .40, 2.94), (-1, 0, 0))), .006, seg=8, mat=BARE)] if s < 0 else []
        # Kick-in steps and hand holds up to the forward pylon
        for x, z in ((5.62, 1.38), (5.62, 1.86), (5.58, 2.36)) if s < 0 else ((5.62, 1.40), (5.60, 2.36)):
            h_ = S.side(x, z, s)
            o += [pad(h_, .21, .13, .004, .002), pad(h_, .16, .080, .0052, .002, SEAL), pad(h_, .16, .013, .013, .004, BARE, at=(0, -.030))]
        o += handle(S.side(5.60, 2.80, s), .26, turn=90) + handle(S.side(5.50, 1.62, s), .22)
        # Side-facing missile sensor
        p, n = S.side(5.55, 1.13, s)
        o += [pad((p, n), .17, .17, .008, .003), cyl(p, p + n * .055, .060, .052, seg=26, mat=0, bev=.006), cyl(p + n * .05, p + n * .072, .040, seg=22, mat=DARK), K.ellipsoid(p + n * .066, (.030, .030, .030), 14, SCREEN)]
    # Tow and picket eye, hatch latches on the nose
    p, n = S.cast((8.4, 0, 9), (-.6, 0, -1)) if False else S.top(7.50, 0)
    o += [lathe([(.055, -.004), (.055, .003), (.040, .006), (0, .004)], p, n, 24, DARK), K.pipe([p + V((-.022, 0, 0)), p + V((-.018, 0, .035)), p + V((.018, 0, .030)), p + V((.022, 0, -.005))], .007, 8, BARE)]
    for y in (.21, -.21):
        o += latch(S.top(7.62, y), (1, 0, 0), .06, .026) + latch(S.top(7.36, y), (1, 0, 0), .06, .026)
    p, n = S.cast((9, 0, 2.03), (-1, 0, 0))
    o += [pad((p, n), .075, .16, .004, .002)]
    return o


def fittings(m, S, pods, skins):
    """Everything bolted to the shell, sorted into the three texture sets."""
    fwd, mid, aft = nose_fittings(S), [], []
    pod_at = lambda x, z, s: pods.side(x, z, s)
    for s in (1, -1):
        # Pod: fuel caps, latches, lights, drains, lower strake
        for x in (3.02, .92, -2.42):
            p, n = pod_at(x, 1.86, s)
            (fwd if x > SPLIT[0] else mid).extend(fuel_cap((p, n)))
        mid += fuel_cap(pod_at(.62, 1.88, s))
        for x, z in ((3.36, 1.55), (3.36, 1.05), (2.60, 1.62)):
            fwd += latch(pod_at(x, z, s))
        for x, z in ((1.75, 1.10), (1.75, 1.60), (-1.10, 1.02), (-2.30, 1.02), (-2.70, 1.02)):
            mid += latch(pod_at(x, z, s))
        for x, z in ((-3.35, 1.50), (-3.35, 1.12), (-4.10, 1.55), (-4.55, 1.55)):
            aft += latch(pod_at(x, z, s))
        p, n = pod_at(NAV[0], NAV[1], s)
        fwd += [pillow(p, (.17, .055, .075), 2.6, 0, None, 22), pillow(p + n * .016 + V((.012, 0, 0)), (.095, .062, .052), 2.3, RED if s > 0 else GREEN, None, 20)]
        for x in (.2, -1.9):                                             # formation light strips on the pods
            p, n = pod_at(x, 1.30, s)
            mid += [pad((p, n), .46, .070, .006, .002, DARK), pad((p, n), .43, .044, .0085, .002, GREEN)]
        strake = []
        for x, w in ((-1.45, .01), (-1.60, .05), (-2.4, .065), (-4.05, .065), (-4.22, .02)):
            strake.append([(x, s * (1.862 + dx * w / .065), .842 + dz) for dx, dz in ((-.02, .035), (.060, -.028), (.056, -.036), (-.045, -.040))])
        mid.append(K.boolean(K.loft(strake), box((-1.5, 0, 1), (3.14, 6, 3)), "INTERSECT")), aft.append(K.boolean(K.loft(strake), box((-4.07, 0, 1), (2.0, 6, 3)), "INTERSECT"))
        for x, y, l, k in ((3.2, 1.35, .10, fwd), (1.45, 1.62, .08, mid), (.35, 1.70, .11, mid), (-1.2, 1.55, .09, mid), (-3.6, 1.62, .11, aft)):
            p, n = pods.under(x, s * y)
            k += [K.pipe([p + V((0, 0, .01)), p - V((.0, 0, l * .7)), p - V((.03, 0, l))], .011, 10, BARE), cyl(p + V((0, 0, .003)), p - V((0, 0, .006)), .024, seg=16, mat=0)]
        # Small vents and bosses between the windows
        for x, z, r in ((1.75, 2.42, .028), (-.35, 2.50, .024), (-.72, 2.50, .024), (-2.45, 2.45, .030)):
            p, n = S.side(x, z, s)
            mid += [lathe([(r * 1.7, -.004), (r * 1.7, .004), (r * 1.1, .008), (r, .006), (r, -.004)], p, n, 20, 0), cyl(p - n * .004, p + n * .002, r, seg=18, mat=SEAL, bev=0)]
        # Flare dispensers and rear sensors
        aft += dispenser(S, -5.70, 2.66, s, 20) + dispenser(S, -5.93, 2.22, s, 22)
        aft += [K.pipe(K.spline([S.side(-5.86, 2.46, s)[0] + V((0, s * .012, 0)), S.side(-6.02, 2.52, s)[0] + V((0, s * .012, 0)), S.side(-6.12, 2.44, s)[0] + V((0, s * .010, 0))], 8), .008, 8, SEAL)]
        for x, z in ((-6.65, 2.70), (-7.05, 2.66)):
            p, n = S.side(x, z, s)
            aft += [pillow(p + n * .015, (.10, .06, .09), 3, DARK, frame(n) @ R3(90, "X"), 18)]
        # Tie-down rings at the skin joints
        for x, k in ((3.95, fwd), (-4.05, aft)):
            if x < 0:
                p, n = S.side(x, 2.98, s)
                k += [pad((p, n), .08, .06, .010, .003), K.pipe([p + n * .008 + V((0, 0, .015)), p + n * .040 + V((0, 0, .010)), p + n * .040 - V((0, 0, .03)), p + n * .010 - V((0, 0, .02))], .0065, 8, BARE)]
    # Long-wire HF antenna down the left side on seven stand-offs
    hf = [S.side(x, 2.93, 1) for x in (5.42, 4.38, 3.36, 2.34, 1.32, .30, -.72)]
    for (p, n), k in zip(hf, (fwd, fwd, fwd, fwd, mid, mid, mid)):
        k += [cyl(p - n * .01, p + n * .012, .034, seg=20, mat=0), lathe([(.017, .010), (.026, .022), (.017, .034), (.026, .046), (.017, .058), (.026, .070), (.015, .084), (0, .084)], p, n, 16, DARK), K.pipe([p + n * .075, p - V((0, 0, .17)) + n * .006], .006, 6, DARK)]
    wire = [p + n * .086 for p, n in hf]
    for a, b, k in zip(wire[:-1], wire[1:], (fwd, fwd, fwd, mid, mid, mid)):
        k.append(K.pipe(K.arc(a, b, (0, 0, -.012), 6), .0075, 8, DARK))
    # Roof antennas and domes
    fwd += fin_antenna(S.top(2.72, .46), .27, .24, .10, rod=.62, d=(0, .12, 1))
    fwd += [pillow(S.top(3.55, .40)[0], (.46, .15, .13), 2.4, 0, R3(0, "Z"), 26), pillow(S.top(3.35, -.50)[0], (.20, .20, .12), 2.3, 0, None, 24)]
    mid += fin_antenna(S.top(-.35, -.48), .27, .24, .10, rod=.62, d=(0, -.12, 1)) + fin_antenna(S.top(1.10, .52), .20, .20, .5)
    p, n = S.top(1.55, -.50)
    mid += [lathe([(.055, -.01), (.055, .008), (.030, .030), (.018, .045), (0, .045)], p, (0, 0, 1), 20, DARK), cyl(p + V((0, 0, .04)), p + V((-.02, 0, .34)), .010, .006, seg=10, mat=DARK), pillow(S.top(-1.55, .50)[0], (.24, .24, .12), 2.3, WHITE if False else 0, None, 24),
            pillow(S.top(.45, -.56)[0], (.30, .13, .15), 2.6, DARK, None, 22), pillow(S.top(2.0, .62)[0], (.34, .12, .11), 2.3, 0, R3(-3, "Z"), 22)]
    # Belly: blade antennas, altimeter horns, beacon, drain masts, hatch latches
    fwd += fin_antenna(S.under(6.30, 0), .24, .26, .55, rod=.42) + fin_antenna(S.under(5.25, .22), .34, .30, .20, rod=.50) + fin_antenna(S.under(5.25, -.22), .34, .30, .20) + fin_antenna(S.under(3.55, .30), .20, .17, .12) + fin_antenna(S.under(3.15, -.34), .20, .22, .12)
    fwd += [K.pipe([S.under(5.85, -.45)[0] + V((0, 0, .01)), S.under(5.85, -.45)[0] - V((.02, 0, .12)), S.under(5.85, -.45)[0] - V((.10, 0, .16))], .012, 10, BARE)]
    for x, y in ((4.45, .32), (4.05, -.32)):
        p, n = S.under(x, y)
        fwd += [cyl(p - n * .004, p + n * .010, .085, seg=32, mat=DARK), *bolts(K.ring_points(p + n * .010, n, .070, 6), n, .005, .002, BARE)]
    mid += beacon(S.under(1.05, .30), RED) + fin_antenna(S.under(-1.05, .35), .17, .20, .5)
    for x, y in ((.44, .34), (.44, -.34), (-.44, .34), (-.44, -.34)):
        mid += latch(S.under(x, y), (1, 0, 0))
    mid += hinge(S.under(-.505, .25), .12, up=(0, 1, 0)) + hinge(S.under(-.505, -.25), .12, up=(0, 1, 0))
    aft += [K.pipe([S.under(-3.6, y)[0] + V((0, 0, .01)), S.under(-3.6, y)[0] - V((.0, 0, .09)), S.under(-3.6, y)[0] - V((.05, 0, .13))], .013, 10, BARE) for y in (.4, -.55)]
    # Teardrop heater vent on the left, forward
    p, n = S.side(4.02, 1.62, 1) if False else S.side(4.72, 1.36, 1)
    fwd += [K.loft([[(p.x + a, p.y - .012 + max(.001, w) * math.cos(q), p.z + max(.001, h) * math.sin(q)) for q in np.linspace(0, math.tau, 21)[:-1]] for a, w, h in ((.17, .002, .002), (.150, .040, .028), (.10, .066, .046), (.02, .080, .055), (-.08, .070, .050), (-.17, .040, .034), (-.23, .002, .002))]), cyl((p.x - .13, p.y + .05, p.z), (p.x - .16, p.y + .058, p.z), .020, seg=14, mat=SEAL)]
    # External-power receptacle doors
    fwd += [pad(S.side(4.02, 2.32, -1), .22, .20, .004, .002), *latch(S.side(4.02, 2.36, -1))]
    # Tail: position light, auxiliary-power exhaust, bumper seam
    top = skins["Rear"]
    aft += beacon(top.top(-7.12, 0), RED)
    p, n = top.cast((-12, 0, 3.55), (1, 0, 0))
    aft += [box(p + V((.01, 0, 0)), (.05, .085, .10), .012, DARK), K.ellipsoid(p + V((-.014, 0, 0)), (.030, .028, .034), 18, WHITE)]
    p, n = top.cast((-12, .0, 4.62), (1, 0, 0))
    aft += [box(p + V((.015, 0, 0)), (.09, .15, .13), .02, 0), cyl(p + V((-.02, 0, 0)), p + V((-.10, 0, 0)), .046, seg=24, mat=0, bev=.006), cyl(p + V((-.095, 0, 0)), p + V((-.115, 0, 0)), .032, seg=20, mat=SCREEN)]
    p, n = S.top(-7.42, -.42)
    d = V((-.80, -.42, .42)).normalized()
    aft += [lathe([(.082, -.10), (.090, .10), (.094, .13), (.088, .135), (.078, .13), (.072, -.02), (0, -.02)], p, d, 32, BARE), lathe([(.115, -.03), (.118, -.01), (.100, .012), (.086, .014), (.086, -.03)], p, d, 32, DARK)]
    return fwd, mid, aft


# ---------------------------------------------------------------- doors
def pilot_door_parts(s, S):
    """Handles, hinges and jettison gear on one pilot door; the hinge halves stay on the door."""
    n_ = "Left" if s > 0 else "Right"
    o = []
    for z in (1.66, 2.55):
        x = at_s(6.800, z)[0]
        o += hinge(S.side(x, z, s), .12, up=(-LEAN, 0, 1), mat=DARK)
    p, n = S.side(6.30, 2.150, s)
    m = frame(n)
    o += [box(p + n * .001, (.185, .050, .008), .004, 0, m), box(p + m @ V((s * .02, 0, .010)), (.120, .020, .014), .006, YELLOW, m), cyl(p, p + n * .016, .016, seg=16, mat=DARK)]
    p, n = S.side(6.34, 2.150, s)
    # Inner handle and stay
    q = V((6.34, p.y - s * .055, 2.15))
    o += [cyl(q, q + V((0, s * .03, 0)), .014, seg=14, mat=DARK), box(q + V((.05, -s * .006, 0)), (.13, .014, .024), .006, REDPAINT)]
    return o


def stair_parts(S):
    """Treads, cheeks and rails on the inner face of the lower door. Built as they stand when it is open, then folded shut."""
    h = V(STAIR_HINGE)
    back = Matrix.Translation(h) @ Matrix.Rotation(math.radians(-STAIR_OPEN), 4, "X") @ Matrix.Translation(-h)
    shut = lambda p: V(p)
    o = []
    xm = sum(D.DOOR_X) / 2
    w = .66
    for z in (1.27, 1.56):
        y = -half_width(4.5, z) + SKIN
        q = V((xm, y + .066, z))                                       # where the tread sits when shut
        a = -STAIR_OPEN                                               # level when the door is down
        m = R3(a, "X")
        o += [box(q, (w, .135, .022), .004, DARK, m), box(q + m @ V((0, -.063, -.004)), (w, .012, .030), .003, YELLOW, m)]
        o += [box(q + m @ V((x, 0, .0125)), (.010, .115, .004), .001, SEAL, m, 1) for x in np.linspace(-w / 2 + .05, w / 2 - .05, 14)]
    for x in (xm - w / 2 - .012, xm + w / 2 + .012):
        prof = [(half_width(4.5, z) - SKIN, z) for z in np.linspace(1.10, 1.72, 8)]
        poly_ = [(-a + .002, z) for a, z in prof] + [(-prof[-1][0] + .045, 1.72), (-prof[4][0] + .100, 1.56), (-prof[2][0] + .100, 1.24), (-prof[0][0] + .045, 1.10)]
        o.append(K.plate(poly_, "yz", x, .008, .001, 0))
    p, n = S.side(4.52, 1.70, -1)
    o += latch((p, n), (1, 0, 0), .08, .036)
    for x in (min(D.DOOR_X) + .14, max(D.DOOR_X) - .14):
        o += hinge(S.side(x, D.DOOR_Z[0] + .022, -1), .14, up=(1, 0, 0), leaf=.026)
    return o


def hatch_parts(S):
    o = []
    for x in (min(D.DOOR_X) + .16, max(D.DOOR_X) - .16):                   # goose-neck hinges inside
        y = -half_width(4.5, 2.70) + SKIN
        o += [K.pipe([(x, y + .012, 2.52), (x, y + .045, 2.60), (x, y + .055, 2.72), (HATCH_HINGE[0] + x - 4.79, HATCH_HINGE[1], HATCH_HINGE[2])], .013, 10, DARK), box((x, y + .006, 2.50), (.05, .014, .10), .004, 0)]
    p, n = S.side(4.79, 1.90, -1)
    o += [pad((p, n), .20, .06, .005, .002), box(p + n * .014, (.13, .016, .022), .006, DARK, frame(n)), cyl(p, p + n * .016, .014, seg=14, mat=DARK)]
    y = -half_width(4.5, 1.92) + SKIN
    o += handle((V((4.79, y, 1.95)), V((0, 1, 0))), .30, turn=90)
    for x in (min(D.DOOR_X) + .05, max(D.DOOR_X) - .05):                   # stiffeners on the inner face
        o.append(K.sweep([(-.016, -.004), (.016, -.004), (.016, .016), (-.016, .016)], [(x, -half_width(4.5, z) + SKIN + .004, z) for z in np.linspace(1.86, 2.66, 9)], INTERIOR, (0, 1, 0)))
    return o


HATCH_HINGE = (4.79, -1.115, 2.785)
STAIR_HINGE = (4.79, -1.215, 1.045)
STAIR_OPEN = 128.0


# ---------------------------------------------------------------- description
def spec(m):
    g = "Boeing CH-47F published figures and the Vertipedia three-view"
    m.dim("rotor_diameter", 2 * D.ROTOR_R, g), m.dim("fuselage_length", D.NOSE_X - D.TAIL_X, g), m.dim("width_over_pods", 2 * D.SPONSON["half_w"], g)
    m.dim("wheel_radius", D.WHEEL_R, "measured from the three-view", "derived"), m.dim("shell_thickness", SKIN, "skin, stringer and inner sheet", "estimate")
    m.texset("hull_fwd", 4096, "nose, forward shell, doors, forward pylon, front of the fuel pods", 1.0)
    m.texset("hull_mid", 4096, "middle shell, drive-shaft tunnel, fuel pods, roof and belly antennas", 1.0)
    m.texset("hull_aft", 4096, "aft shell, aft pylon, engines", 1.0)
    m.texset("rotor", 4096, "rotor hubs, controls and blades", .5)
    m.texset("gear", 2048, "landing gear and cargo hooks", .6)
    # Rotors
    pitch, turn = [], []
    for which, s in (("Front", 1), ("Rear", -1)):
        h, a, u = MAST[which]
        m.bone(f"Rotor_{which}", "Fuselage", h, a, .5)
        m.bone(f"Swashplate_{which}_Fixed", "Fuselage", h + a * (SWASH_Z - .05), a, .15), m.bone(f"Swashplate_{which}_Rotating", f"Rotor_{which}", h + a * (SWASH_Z + .05), a, .15)
        turn.append((f"Rotor_{which}", "rot", None, s))
        for i in (1, 2, 3):
            m.bone(f"Blade_{which}_{i}", f"Rotor_{which}", h, blade_dir(which, i), 1.0)
            pitch.append((f"Blade_{which}_{i}", "rot", None, s))
        for part in ("Fixed", "Rotating"):
            pitch.append((f"Swashplate_{which}_{part}", "loc", None, LINK[1] * math.pi / 180))
    m.channel("rotor", *turn)                                         # degrees of rotor turn: front counter-clockwise, rear clockwise, geared together
    m.channel("blade_pitch", *pitch, lo=-4, hi=12)                     # blade pitch in degrees above the rest setting; swashplates and links follow
    # Doors
    m.bone("Door_Right", "Fuselage", HATCH_HINGE, (1, 0, 0), .4), m.channel("door_right", ("Door_Right", "rot", None, .97), lo=0, hi=100, unit="percent")
    m.bone("Door_Right_Lower", "Fuselage", STAIR_HINGE, (1, 0, 0), .4), m.channel("door_right_lower", ("Door_Right_Lower", "rot", None, STAIR_OPEN / 100), lo=0, hi=100, unit="percent")
    for s, n in ((1, "Left"), (-1, "Right")):
        m.bone(f"Door_{n}_Cockpit", "Fuselage", (at_s(6.800, 1.66)[0], s * PILOT_HINGE_Y, 1.66), (-LEAN, 0, 1), .8)
        m.channel(f"door_{n.lower()}_cockpit", (f"Door_{n}_Cockpit", "rot", None, -s), lo=0, hi=75)
    # Landing gear
    m.links.append(keep_links)
    susp, wheel, swivel = {"F": [], "R": []}, [], []
    for s, n in ((1, "L"), (-1, "R")):
        for e in "FR":
            t = e + n
            A, B, k = gear_points(t)
            x, y = (D.GEAR_F[0], D.GEAR_F[1]) if e == "F" else (D.GEAR_R[0], REAR_LEG_Y)
            wx, wy = (x, y) if e == "F" else (x - TRAIL, D.GEAR_R[1])
            zc, top = wheel_z(wx), "Fuselage"
            if e == "R":
                top = "Swivel_" + t
                m.bone(top, "Fuselage", (x, s * y, zc + .45), (0, 0, 1), .2)
                swivel.append((top, "rot", None, 1))
            m.bone("LandingGear_" + t, top, (x, s * y, zc + .06), (0, 0, 1), .3), m.bone("Wheel_" + t, "LandingGear_" + t, (wx, s * wy, zc), (0, 1, 0), .15)
            m.bone("TorqueLink_Upper_" + t, top, A, k - A, (k - A).length), m.bone("TorqueLink_Lower_" + t, "LandingGear_" + t, B, k - B, (k - B).length)
            susp[e].append(("LandingGear_" + t, "loc", None, 1)), wheel.append(("Wheel_" + t, "rot", None, 1))
    m.channel("susp_front", *susp["F"], lo=-.10, hi=.10, unit="m"), m.channel("susp_rear", *susp["R"], lo=-.10, hi=.08, unit="m")       # positive = oleo pushed in
    for t in ("FL", "FR", "RL", "RR"):
        m.channel("susp_" + t.lower(), ("LandingGear_" + t, "loc", None, 1), lo=-.10, hi=.08, unit="m")
    m.channel("wheel", *wheel), m.channel("swivel", *swivel)          # wheel: positive rolls forward; swivel: positive turns the rear wheels left
    sockets(m), collision(m), clips(m)


PILOT_HINGE_Y = 1.155


def sockets(m):
    F = "Fuselage"
    nav = 1.90
    m.socket("NavLight_L", (NAV[0], nav, NAV[1]), (0, 0, 90), F, "red position light on the left fuel pod"), m.socket("NavLight_R", (NAV[0], -nav, NAV[1]), (0, 0, -90), F, "green position light on the right fuel pod")
    m.socket("NavLight_Tail", (-7.92, 0, 3.55), (0, 0, 180), F, "white position light on the aft pylon")
    m.socket("AntiCollision_Top", (-7.12, 0, 5.74), (0, -90, 0), F, "red flashing beacon on the aft pylon"), m.socket("AntiCollision_Bottom", (1.05, .30, .70), (0, 90, 0), F, "red flashing beacon under the belly")
    m.socket("LandingLight", (6.72, .36, 1.02), (0, 25, 0), F, "white spot light, aimed ahead and down"), m.socket("SearchLight", (6.72, -.36, 1.02), (0, 35, 0), F, "steerable white spot light")
    for n, p, r in (("PodFrontLeft", (.2, 1.90, 1.30), 90), ("PodFrontRight", (.2, -1.90, 1.30), -90), ("PodRearLeft", (-1.9, 1.90, 1.30), 90), ("PodRearRight", (-1.9, -1.90, 1.30), -90)):
        m.socket("FormationLight_" + n, p, (0, 0, r), F, "dim green strip for formation flying")
    e = D.ENGINE_L
    for s, n in ((1, "L"), (-1, "R")):
        m.socket(f"Engine_{n}_Exhaust", (-6.26, s * e["y"], e["z"]), (0, 0, 180), F, "exhaust gas and heat haze leave here"), m.socket(f"Engine_{n}_Intake", (-3.62, s * e["y"], e["z"]), (0, 0, 0), F, "air intake")
        m.socket(f"Audio_Engine_{n}", (-4.9, s * e["y"], e["z"]), (0, 0, 0), F, "turbine sound")
        m.socket(f"Maintenance_Engine_{n}", (-4.9, s * 2.2, .75), (0, 0, -90 * s), F, "where a mechanic stands to work on the engine")
        m.socket(f"Maintenance_WheelWell_F{n}", (2.12, s * 2.45, .35), (0, 0, -90 * s), F, "inspect the front wheels, brakes and oleo"), m.socket(f"Maintenance_WheelWell_R{n}", (-4.8, s * 2.45, .55), (0, 0, -90 * s), F, "inspect the rear wheel and swivel")
    for w in ("Front", "Rear"):
        h, a, _ = MAST[w]
        g = m.stance_matrix() @ h
        m.socket("RotorWash_" + w, m.level((g.x, 0, 0)), (0, 0, 0), "Root", f"dust and downwash on the ground under the {w.lower()} rotor"), m.socket("Audio_Rotor_" + w, h, (0, 0, 0), F, f"{w.lower()} rotor sound")
    for n, x in HOOKS.items():
        m.socket("CargoHook_" + n, (x, 0, .80 - (.33 if n == "Centre" else .29)), (0, 90, 0), F, "sling load hangs here")
    m.socket("Audio_Transmission", (4.9, 0, 3.6), (0, 0, 0), F, "gearbox whine"), m.socket("ThirdPersonCamera", (-24.0, 0, 7.5), (0, 10, 0), "Root", "chase camera")
    m.socket("Maintenance_PylonFront", (5.4, 0, 3.75), (0, 0, 0), F, "forward gearbox and swashplate"), m.socket("Maintenance_APU", (-7.4, -1.2, 2.7), (0, 0, 90), F, "auxiliary power unit exhaust and access")
    m.socket("Maintenance_FuelCaps", (.8, 2.35, 1.2), (0, 0, -90), F, "refuelling point on the left pod"), m.socket("Maintenance_HydraulicPanel", (3.36, -2.35, 1.0), (0, 0, 90), F, "hydraulic service panel in the front of the right pod")


def collision(m):
    F = "Fuselage"
    hull = lambda n, pts, use="", bone=F: m.hull_collision(n, pts, bone=bone, use=use)

    def slab(n, a, b, use=""):
        """Hull between two loops of points."""
        hull(n, list(a) + list(b), use)
    wall = lambda x0, x1, z0, z1, s: [(x, s * (half_width(min(x, 4.5), z) - d), z) for x in (x0, x1) for z in (z0, (z0 + z1) / 2, z1) for d in (0, .06)]
    for s, n in ((1, "Left"), (-1, "Right")):
        spans = [(5.70, -1.0), (-1.0, -4.60)] if s > 0 else [(4.36, -1.0), (-1.0, -4.60)]
        for i, (a, b) in enumerate(spans, 1):
            hull(f"Wall_{n}_Low_{i}", wall(a, b, 1.02, 2.08, s), "cabin side below the windows"), hull(f"Wall_{n}_High_{i}", wall(a, b, 2.08, 2.80, s), "cabin side at window height")
        if s < 0:
            hull("Wall_Right_Fore", wall(5.70, 5.22, 1.02, 2.80, s), "between cabin door and cockpit door")
        # Aft of the hinge the sides close in on the tail
        for i, (a, b) in enumerate(((-4.60, -6.0), (-6.0, -7.0), (-7.0, -7.75)), 1):
            pts = []
            for x in (a, b):
                lo = underside(x, OPENING(x) + .01)
                for z in np.linspace(lo, float(cv(TOP, x)) - .22, 4):
                    pts += [(x, s * half_width(x, z), z), (x, s * (half_width(x, z) - .06), z)]
            hull(f"Wall_{n}_Tail_{i}", pts, "side of the ramp bay")
        # Roof corner
        for i, (a, b) in enumerate(((5.8, 0), (0, -4.6), (-4.6, -7.0)), 1):
            pts = []
            for x in (a, b):
                q = section(min(x, 4.5))
                for z in np.linspace(float(cv(TOP, min(x, 4.5))) - .44, float(cv(TOP, min(x, 4.5))) - .015, 4):
                    y = float(np.interp(z, q[:NT + NM, 1][::-1], q[:NT + NM, 0][::-1]))
                    pts += [(x, s * y, z), (x, s * max(0, y - .10), z - .06)]
            hull(f"RoofEdge_{n}_{i}", pts, "rounded roof corner")
        # Fuel pods in four pieces
        for i, (a, b) in enumerate(((4.0, 2.55), (1.70, -1.5), (-1.5, -4.30), (-4.30, -5.40)), 1):
            pts = []
            for x in np.linspace(a, b, 5):
                for y, z in pod_section(x)[::4]:
                    pts += [(x, s * y, z)]
                pts += [(x, s * 1.20, float(cv(POD_TOP, x))), (x, s * 1.20, float(cv(POD_BOTTOM, x)))]
            hull(f"Pod_{n}_{i}", pts, "fuel pod")
        fx, fy = D.GEAR_F
        m.box_collision(f"Pod_{n}_WheelBay", (fx, s * 1.56, 1.60), (.90, .64, .75), bone=F, use="fuel pod above the front leg")
        e = D.ENGINE_L
        ring = lambda x, r, k=10: [(x, s * e["y"] + r * math.cos(t), e["z"] + r * math.sin(t)) for t in np.linspace(0, math.tau, k + 1)[:-1]]
        hull(f"Engine_{n}_Intake", ring(-3.62, .08) + ring(-3.88, .19) + ring(-4.40, .54) + ring(-4.47, .50), "engine intake screen"), hull(f"Engine_{n}_Cowl", ring(-4.45, .40) + ring(-5.3, .355) + ring(-6.25, .28), "engine and tailpipe")
        m.box_collision(f"Engine_{n}_Mount", (-5.0, s * 1.28, 2.98), (1.05, .34, .26), bone=F, use="engine mount")
        # Cockpit side frames: post ahead of the door, sill below it, header above it
        post = lambda sa, sb, z0, z1, y0=1.0: [(at_s(q, z)[0], s * y, z) for q in (sa, sb) for z, y in ((z0, 1.17), (z1, 1.03), (z0, 1.10), (z1, .96))]
        hull(f"Cockpit_{n}_Post", post(6.90, 6.80, 1.42, 2.86), "window post")
        hull(f"Cockpit_{n}_Sill", [(x, s * y, z) for x in (5.70, 7.10) for y, z in ((1.23 if x < 6 else 1.10, 1.42), (1.17 if x < 6 else 1.04, 1.42), (1.10 if x < 6 else .92, 1.02), (.9, 1.02))], "cockpit side below the door")
        for t, (x, y) in (("F", D.GEAR_F), ("R", (D.GEAR_R[0] - TRAIL, D.GEAR_R[1]))):
            zc = wheel_z(x)
            half = .295 if t == "F" else .105
            hull(f"Wheel_{t}{n[0]}", [(x + D.WHEEL_R * .98 * math.cos(a), s * y + h, zc + D.WHEEL_R * .98 * math.sin(a)) for a in np.linspace(0, math.tau, 13)[:-1] for h in (half, -half)], "wheels", f"LandingGear_{t}{n[0]}")
            m.box_collision(f"Leg_{t}{n[0]}", (x if t == "F" else D.GEAR_R[0], s * (y if t == "F" else REAR_LEG_Y), zc + .36), (.15, .15, .36), bone=F, use="oleo leg")
    for i, (a, b) in enumerate(((6.60, 2.2), (2.2, -3.0)), 1):
        m.box_collision(f"Roof_{i}", ((a + b) / 2, 0, 3.27 if i == 2 else 3.17), (a - b, 1.70, .20 if i == 2 else .12), bone=F, use="cabin roof and drive-shaft tunnel")
    m.box_collision("Roof_3", (-5.3, 0, 3.17), (4.6, 1.5, .12), bone=F, use="roof under the aft pylon")
    m.box_collision("Belly", (.6, 0, .835), (9.4, 1.9, .07), bone=F, use="underside; the cabin floor has its own shape")
    nose = [(x, y * s, z) for x, y, z in ((7.92, .22, 1.75), (7.78, .60, 1.95), (7.80, .55, 1.55), (7.55, .85, 1.95), (7.45, .80, 1.32), (7.38, .55, 2.30), (7.30, .95, 2.05)) for s in (1, -1)]
    hull("Nose_Front", nose, "nose cone")
    hull("Nose_Belly", [(x, y * s, z) for x, y, z in ((7.45, .75, 1.33), (7.45, .75, 1.25), (6.3, .95, 1.01), (6.3, .95, .93), (5.3, 1.0, .98), (5.3, 1.0, .86)) for s in (1, -1)], "under the cockpit")
    hull("Nose_Deck", [(x, y * s, z) for x, y, z in ((7.38, .55, 2.28), (7.12, .60, 2.40), (6.93, 1.05, 2.28), (7.35, .55, 2.20), (7.10, .60, 2.30), (6.95, 1.05, 2.18)) for s in (1, -1)], "deck ahead of the windscreen")
    hull("Windscreen", [(at_s(q, z)[0], y * s, z) for q, y in ((7.20, .24), (6.96, 1.0), (7.15, .24), (6.91, 1.0)) for z in (2.36, 2.86) for s in (1, -1)], "windscreen")
    hull("Cockpit_Roof", [(x, y * s, z) for x, y, z in ((6.90, .5, 2.90), (6.80, .9, 2.86), (6.10, 1.05, 2.98), (6.10, .8, 3.18), (6.70, .5, 3.08), (6.80, .5, 2.98), (6.10, .8, 3.10)) for s in (1, -1)], "eyebrow windows and front roof edge")
    hull("Pylon_Front_Drum", [(6.1 + .58 * math.sin(a), .58 * math.cos(a), z) for a in np.linspace(-.2, math.pi + .2, 9) for z in (3.1, 4.05)], "forward pylon, front")
    hull("Pylon_Front_Aft", [(x, y * s, z) for x, y, z in ((6.0, .56, 3.2), (6.0, .57, 4.12), (5.2, .59, 4.27), (4.05, .48, 3.98), (4.15, .34, 3.25), (5.0, .47, 3.2)) for s in (1, -1)], "forward pylon, aft fairing")
    hull("Pylon_Rear_Front", [(x, y * s, z) for x, y, z in ((-3.1, .05, 3.3), (-3.65, .54, 3.2), (-3.9, .05, 5.0), (-4.4, .54, 4.9), (-4.4, .30, 5.36), (-5.2, .54, 5.5), (-5.2, .54, 3.2)) for s in (1, -1)], "aft pylon, front")
    hull("Pylon_Rear_Aft", [(x, y * s, z) for x, y, z in ((-5.2, .56, 5.5), (-5.2, .56, 3.2), (-6.7, .53, 5.65), (-6.7, .53, 3.0), (-7.65, .14, 5.42), (-7.87, .12, 2.9)) for s in (1, -1)], "aft pylon, rear")
    hull("Tail_Tip", [(x, y * s, z) for x, y, z in ((-7.75, .60, 2.72), (-7.93, .25, 2.70), (-7.93, .25, 2.62), (-7.75, .60, 2.62), (-7.3, .45, 2.92)) for s in (1, -1)], "tail end above the cargo door")
    # Doors move with their bones
    y = lambda z: -half_width(4.5, z)
    hull("Door_Right_Upper", [(x, y(z) + d, z) for x in (4.38, 5.20) for z in (1.82, 2.30, 2.74) for d in (0, .05)], "cabin door, upper hatch", "Door_Right")
    hull("Door_Right_Stair", [(x, y(z) + d, z) for x in (4.38, 5.20) for z in (1.06, 1.35, 1.78) for d in (0, .09)], "cabin door, lower half with steps", "Door_Right_Lower")
    for s, n in ((1, "Left"), (-1, "Right")):
        hull(f"Door_{n}_Cockpit", [(x, s * (w - d), z) for (x, z), w in zip(PILOT_DOOR, (1.05, 1.06, 1.18, 1.22, 1.20, 1.11)) for d in (0, .05)], "pilot door", f"Door_{n}_Cockpit")


def clips(m):
    """Proposed animations of the outside. Rotor angles stay whole multiples of 120 degrees at every loop end, below 60 degrees a frame."""
    q = rig.ramp
    fast = 45.0 * 30 if False else 1350.0                             # degrees a second at flight speed (225 rpm), 45 degrees a frame

    def spin_up(T):                                                    # smooth acceleration that ends exactly at flight speed; whole turns
        n = round(fast * T / 2 / 120) * 120
        return lambda t: n * (t / T) ** (fast * T / n)
    T = 16.0
    up = spin_up(T)
    m.clip("Rotor_Startup", T, lambda t: {"rotor": up(t)}, use="both rotors from rest to flight speed, geared together")
    m.clip("Rotor_Idle", 8 / 15, lambda t: {"rotor": 675 * t}, True, "ground idle at half speed: one full turn")
    m.clip("Rotor_Operating", 4 / 15, lambda t: {"rotor": fast * t}, True, "flight speed, 225 rpm: one full turn")
    end = up(T)
    m.clip("Rotor_Shutdown", T, lambda t: {"rotor": end - up(T - t)}, use="flight speed down to rest")
    m.clip("Suspension_Compress", 1.2, lambda t: {"susp_front": .07 * q(t, 0, .35) - .02 * q(t, .45, .8) - .05 * q(t, .8, 1.2), "susp_rear": .06 * q(t, .05, .40) - .02 * q(t, .5, .85) - .04 * q(t, .85, 1.2)}, use="touchdown: oleos take the load and settle")
    m.clip("Wheels_Roll", 1.0, lambda t: {"wheel": 360 * t}, True, "wheels rolling forward, one turn")
    m.clip("Door_Right_Open", 3.0, lambda t: {"door_right": 100 * q(t, 0, 1.6), "door_right_lower": 100 * q(t, 1.2, 3.0)}, use="upper hatch swings up inside, then the airstair folds down")
    m.clip("Door_Right_Close", 3.0, lambda t: {"door_right": 100 - 100 * q(t, 1.4, 3.0), "door_right_lower": 100 - 100 * q(t, 0, 1.8)}, use="airstair up, then the upper hatch shuts")


# ---------------------------------------------------------------- assembly
def build(m):
    H = shell(m)
    S = H["S"]
    small = lambda o, k: o.__setitem__("uv_scale", k)

    def part(name, objs, set, inner_scale=.45, **kw):
        n = len(m.objs)
        ob = m.part(name, objs, set=set, inner=set, **kw)
        for q in m.objs[n:]:
            if q.name.endswith("_inner"):
                small(q, inner_scale)
        return ob
    fwd, mid, aft = split(H["body"])
    kw = dict(bone="Fuselage", mat="paint")
    part("Shell_Fwd", [fwd, *H["frames"][0], *H["door_frame"]], "hull_fwd", **kw), part("Shell_Mid", mid, "hull_mid", **kw), part("Shell_Aft", [aft, *H["rubber"]], "hull_aft", **kw)
    front = [o for o in H["windows"] if sum(v.co.x for v in o.data.vertices) / len(o.data.vertices) > SPLIT[0]]
    back = [o for o in H["windows"] if sum(v.co.x for v in o.data.vertices) / len(o.data.vertices) < SPLIT[1]]
    m.part("Window_Frames_Fwd", front, "Fuselage", "paint", "hull_fwd", lod=2), m.part("Window_Frames_Aft", back, "Fuselage", "paint", "hull_aft", lod=2)
    m.part("Window_Frames_Mid", [o for o in H["windows"] if o not in front + back], "Fuselage", "paint", "hull_mid", lod=2)
    # Doors
    part("Door_Right_Hatch", [H["doors"]["hatch"], *H["hatch_ring"], *hatch_parts(S)], "hull_fwd", bone="Door_Right", mat="paint", inner_scale=.8)
    part("Door_Right_Stair", [H["doors"]["stair"], *stair_parts(S)], "hull_fwd", bone="Door_Right_Lower", mat="paint", inner_scale=.8)
    m.part("Glass_Door_Right", H["hatch_glass"], "Door_Right", "glass", "glass")
    for s, n in ((1, "Left"), (-1, "Right")):
        part(f"Door_{n}_Cockpit", [H["doors"][s], *H["frames"][s], *pilot_door_parts(s, S)], "hull_fwd", bone=f"Door_{n}_Cockpit", mat="paint", inner_scale=.8)
        m.part(f"Glass_Door_{n}_Cockpit", [H["glass"].pop(f"Door_{n}_{q}") for q in ("Upper", "Quarter", "Lower")], f"Door_{n}_Cockpit", "glass", "glass")
    for n, g in H["glass"].items():
        m.part("Glass_" + n, g, "Fuselage", "glass", "glass")
    # Fuel pods
    skins, podsurf = {}, []
    for s, n in ((1, "Left"), (-1, "Right")):
        for o, z in zip(pod(s, S), ("Fwd", "Mid", "Aft")):
            podsurf.append(m.part(f"Pod_{n}_{z}", o, "Fuselage", "paint", "hull_" + z.lower()))
    pods = Surf(*podsurf)
    # Pylons and tunnel
    a, skins["Front"] = pylon_front(S)
    b, skins["Rear"] = pylon_rear(S)
    m.part("Pylon_Front", a, "Fuselage", "paint", "hull_fwd"), m.part("Pylon_Rear", b, "Fuselage", "paint", "hull_aft"), m.part("Tunnel", tunnel(S), "Fuselage", "paint", "hull_mid")
    # Engines
    for s, n in ((1, "L"), (-1, "R")):
        for objs, nm, mat in zip((*engine(s), engine_mounts(s, S)), ("Cowl", "Intake", "Exhaust", "Mount"), ("paint", "paint", "exhaust", "paint")):
            if s < 0:
                old, objs = flat(objs), mirrored(objs)
                for o in old:
                    K.delete(o)
            m.part(f"Engine_{n}_{nm}", objs, "Fuselage", mat, "hull_aft")
    f, c, t = fittings(m, S, pods, skins)
    m.part("Fittings_Fwd", f, "Fuselage", "paint", "hull_fwd", lod=2), m.part("Fittings_Mid", c, "Fuselage", "paint", "hull_mid", lod=2), m.part("Fittings_Aft", t, "Fuselage", "paint", "hull_aft", lod=2)
    rotors(m), landing_gear(m)
    for n, x in HOOKS.items():
        m.part("CargoHook_" + n, cargo_hook(x, .800, n == "Centre"), "Fuselage", "paint", "gear", lod=2)


# ---------------------------------------------------------------- paint. Everything below works in the level frame
MINE = ("hull_fwd", "hull_mid", "hull_aft", "rotor", "gear")
SERIAL, NUMBER = "08-08214", "214"                 # invented
YEL, WARN, WALK = lin("b0862a"), lin("8a2a1c"), lin("1f1f1d")
SEAMS = [5.42, 4.30, 2.20, .24, -1.42, -3.07, -4.46, -6.02]
FRAMES = [x for x in np.arange(-7.4, 6.4, .254) if min(abs(x - s) for s in SEAMS) > .09]


class level:
    """Lets the body-frame positions above be used for painting; the canvas itself is in the ground frame."""

    def __init__(self, c):
        self.c = c

    def __enter__(self):
        c, a = self.c, math.radians(D.STANCE)
        self.keep = c.P, c.N
        q = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]], np.float32)
        c.P, c.N = c.P @ q.T, c.N @ q.T
        return c

    def __exit__(self, *_):
        self.c.P, self.c.N = self.keep


def rect(x0, x1, z0, z1, r=0):
    p = [(x1, z0), (x1, z1), (x0, z1), (x0, z0)]
    return K.round_poly(p, r, 4) if r else p


def row(c, i, pts, view="side", step=.045, closed=True):
    """Fasteners along a line, without a joint."""
    if not len(i):
        return
    q = c.P[i][:, {"side": (0, 2), "top": (0, 1), "front": (1, 2)}[view]]
    pts = np.array(pts, np.float32)
    k = np.flatnonzero(((q > pts.min(0) - .02) & (q < pts.max(0) + .02)).all(1))
    i, q = i[k], q[k]
    m, run = len(pts) if closed else len(pts) - 1, 0.0
    best = np.full(len(i), 9, np.float32)
    total = sum(np.linalg.norm(pts[(e + 1) % len(pts)] - pts[e]) for e in range(m))
    step = total / max(1, round(total / step))
    for e in range(m):
        a, b = pts[e], pts[(e + 1) % len(pts)]
        L = float(np.linalg.norm(b - a))
        t = (q - a) @ ((b - a) / L)
        d = np.abs((q - a) @ (np.array([-(b - a)[1], (b - a)[0]]) / L))
        u = (t + run) / step
        on = (t > -.004) & (t < L + .004)
        best = np.where(on, np.minimum(best, np.hypot(d, (u - np.floor(u) - .5) * step)), best)
        run += L
    c.rivet[i] = np.minimum(c.rivet[i], best)


def mask(w, h, draw):
    from PIL import Image, ImageDraw
    im = Image.new("L", (w * 4, h * 4), 0)
    draw(ImageDraw.Draw(im), 4)
    return np.asarray(im.resize((w, h), Image.LANCZOS), np.float32) / 255


def corners():
    def f(d, k):
        for x, y, a, b in ((0, 0, 1, 1), (1, 0, -1, 1), (0, 1, 1, -1), (1, 1, -1, -1)):
            X, Y = x * 256 * k, y * 256 * k
            for p in ((46, 11), (11, 46)):
                d.rectangle(sorted_box(X, Y, X + a * p[0] * k, Y + b * p[1] * k), fill=255)
    return mask(256, 256, f)


def sorted_box(x0, y0, x1, y1):
    return min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)


def arrow():
    return mask(256, 96, lambda d, k: d.polygon([(x * k, y * k) for x, y in ((4, 28), (170, 28), (170, 4), (252, 48), (170, 92), (170, 68), (4, 68))], fill=255))


def triangle(inner=False):
    pts = lambda g: [(128, 14 + 2.0 * g), (246 - 1.75 * g, 222 - g), (10 + 1.75 * g, 222 - g)]
    def f(d, k):
        d.polygon([(x * k, y * k) for x, y in pts(0)], fill=255)
        d.polygon([(x * k, y * k) for x, y in pts(20)], fill=0)
        d.rectangle([120 * k, 96 * k, 136 * k, 160 * k], fill=255), d.ellipse([119 * k, 172 * k, 137 * k, 190 * k], fill=255)
    return mask(256, 236, f)


def streaks(c, i, spots, colour, amount=.5, rough=None):
    """Fluid that has run down from (x, y, z, length, width)."""
    if not len(i):
        return
    P = c.P[i]
    wob = (fbm(P, (1, 1, 3.5), 2, 41) - .5) * .05
    grain = smooth(.30, .72, fbm(P, (55, 55, 2.0), 3, 42))
    a = np.zeros(len(i), np.float32)
    for x, y, z, L, w in spots:
        d = z - P[:, 2]
        k = np.exp(-((P[:, 0] - x + wob * d / .3) / (w * (1 + .8 * np.clip(d / L, 0, 1)))) ** 2) * smooth(-.01, .015, d) * (1 - smooth(.35 * L, L, d)) * (P[:, 1] * y > 0)
        a = np.maximum(a, k * (.35 + .65 * grain))
    c.blend(i, colour, a * amount, rough)


def side_of(s):
    return lambda P, N: N[:, 1] * s > .30


def paint(c):
    if c.set not in MINE:
        return
    with level(c):
        if c.set == "rotor":
            paint_rotor(c)
        elif c.set == "gear":
            paint_gear(c)
        else:
            paint_shell(c), paint_pods(c), paint_pylons(c), paint_engines(c), paint_marks(c)


def paint_shell(c):
    skin = c.at("Shell_*", "Door_*", mat="paint")
    if not len(skin):
        return
    P, N = c.P[skin], c.N[skin]
    aft = skin[P[:, 0] < 5.95]
    side, top, low = aft[np.abs(c.N[aft, 1]) > .38], aft[c.N[aft, 2] > .45], aft[c.N[aft, 2] < -.45]
    c.plane(aft, "x", SEAMS, rivets=.032, inset=.013)
    c.plane(aft, "x", FRAMES[::2], seam=False, rivets=.038)
    c.plane(aft, "x", FRAMES[1::2], seam=False, rivets=.055)
    c.plane(side, "z", [1.52, 2.68], rivets=.034, inset=.012)
    c.plane(side, "z", [1.02, 1.19, 1.36, 1.70, 1.87, 2.04, 2.20, 2.84, 2.99], seam=False, rivets=.034)
    c.plane(top, "y", [.345, -.345, .86, -.86], rivets=.034, inset=.012)
    c.plane(top, "y", [.52, -.52, .69, -.69], seam=False, rivets=.036)
    c.plane(low, "y", [.62, -.62], rivets=.034, inset=.012)
    c.plane(low, "y", [0, .21, -.21, .42, -.42, .80, -.80], seam=False, rivets=.036)
    c.cells(skin, "x", SEAMS + [3.3, 1.2, -.6, -2.3], .8)
    c.cells(side, "z", [1.52, 2.68], .5)
    # Nose: joints that follow the glass, a removable centre cover
    nose = skin[(P[:, 0] > 5.95)]
    deck = nose[c.N[nose, 2] > -.2]
    ahead = deck[c.P[deck, 0] > 7.05]
    for y in (.25, -.25):
        c.plane(ahead[c.P[ahead, 2] < 2.42], "y", [y], rivets=.034, inset=.012)
    c.plane(ahead[(np.abs(c.P[ahead, 1]) > .25) & (c.P[ahead, 2] < 2.2)], "z", [1.86], seam=False, rivets=.036)
    c.plane(nose, "z", [1.70], rivets=.036, inset=.012) if False else None
    c.plane(nose[np.abs(c.P[nose, 1]) < .30], "z", [1.62], rivets=.036, inset=.012)
    s_ = lambda j: c.P[j, 0] + LEAN * (c.P[j, 2] - LEAN_Z)
    under = nose[(c.P[nose, 2] < 1.42)]
    c.plane(under, "x", [6.55, 7.10], rivets=.034, inset=.012), c.plane(under, "x", [6.22, 6.83, 7.35, 7.58], seam=False, rivets=.038)
    c.plane(under[c.N[under, 2] < -.4], "y", [.30, -.30], rivets=.034, inset=.012)
    c.plane(under, "z", [1.20, 1.36], seam=False, rivets=.036)
    # Screws in the window retainers
    for g, st in ((.013, .042),):
        for p, r in ((UPPER_A, .035), (UPPER_B, .035), (LOWER, .035)):
            row(c, nose, poly(p, g, r), "side", st)
        for a in (1, -1):
            f = nose[(c.P[nose, 1] * a > .1) & (c.P[nose, 0] > 6.6) & (c.P[nose, 2] > 2.3)]
            row(c, f, [(a * y, z) for y, z in poly(SIDE_PANE, g, .03)], "front", st)
            row(c, nose[c.P[nose, 1] * a > .45], poly(BROW_SIDE[:3] + [(6.40, 3.16), (6.95, 2.864), (6.62, 2.864), (6.52, 2.888)], .015, .03), "side", st)
            row(c, nose[(c.P[nose, 1] * a > .2) & (c.P[nose, 0] > 6.95) & (c.N[nose, 0] > .15)], [(a * y, z) for y, z in K.offset_poly(CHIN_FRONT, .017)[1:-2]], "front", .040, False), row(c, nose[c.P[nose, 1] * a > .28], [at_s(6.861, 2.18), at_s(6.861, .9)], "side", .040, False)
        row(c, nose[c.P[nose, 0] > 6.8], poly(CENTRE_PANE, g, .02), "front", st)
    row(c, nose, poly(PILOT_DOOR, .018, .05), "side", .055), row(c, nose, poly(PILOT_DOOR, -.012, .05), "side", .055)
    # Access panels, each side its own set
    L, R = skin[N[:, 1] > .30], skin[N[:, 1] < -.30]
    for i, x0, x1, z0, z1, st in ((L, 5.90, 5.66, 1.55, 1.95, .045), (L, 3.92, 3.44, 2.46, 2.60, .05), (L, 2.05, 1.40, 2.74, 2.92, .06), (L, .05, -.62, 2.38, 2.60, .05), (L, -2.75, -2.40, 2.74, 2.92, .05), (L, -1.98, -2.86, 2.42, 2.60, .05), (L, -4.62, -5.30, 2.18, 2.56, .05), (L, -4.55, -4.95, 1.62, 1.98, .05),
                                  (L, -6.30, -6.75, 2.32, 2.54, .045), (R, 5.92, 5.68, 1.52, 1.98, .045), (R, 3.90, 3.40, 2.70, 2.92, .05), (R, 1.92, 1.20, 2.44, 2.62, .05), (R, .10, -.30, 2.72, 2.92, .05), (R, -2.00, -2.70, 2.36, 2.58, .05), (R, -4.70, -5.25, 2.10, 2.52, .05), (R, -6.35, -6.80, 2.30, 2.54, .045)):
        c.outline(i, rect(min(x0, x1), max(x0, x1), z0, z1, .035), "side", rivets=st, inset=.013)
    for x0, x1, y0, y1 in ((4.62, 3.88, -.16, .16), (3.40, 2.70, .30, .56), (3.30, 2.82, -.56, -.30), (1.95, 1.45, -.14, .18), (-1.35, -2.5, -.20, .20), (-2.9, -3.7, -.5, -.18), (-2.9, -3.7, .18, .5), (6.05, 5.62, -.24, .24)):
        c.outline(low, rect(x1, x0, y0, y1, .03), "top", rivets=.05, inset=.013)
    # Anti-skid walkways: pylon root, along the roof, behind the engines
    roof = skin[N[:, 2] > .30]
    q, n = c.P[roof], fbm(c.P[roof], 40, 3, 50)
    w = smooth(5.44, 5.41, q[:, 0]) * smooth(4.16, 4.19, q[:, 0]) * smooth(.40, .43, np.abs(q[:, 1])) * smooth(.86, .83, np.abs(q[:, 1]))
    w = np.maximum(w, smooth(-5.28, -5.32, q[:, 0]) * smooth(-7.50, -7.44, q[:, 0]) * smooth(1.10, 1.06, np.abs(q[:, 1])))
    c.blend(roof, WALK, w * (.86 + .14 * n), .92)
    c.h[roof] += .0006 * w * smooth(.45, .6, fbm(q, 230, 2, 51))
    # Belly hatch border and jack pads
    for x, y in ((3.9, .55), (3.9, -.55), (-3.4, .75), (-3.4, -.75)):
        row(c, low, [(x + .07 * math.cos(a), y + .07 * math.sin(a)) for a in np.linspace(0, math.tau, 13)[:-1]], "top", .036)
    # Inner face: stringers, frames
    inn = c.at("Shell_*", "Door_*", mat="interior")
    c.plane(inn, "x", FRAMES[::2] + SEAMS, seam=False, rivets=.05), c.plane(inn[np.abs(c.N[inn, 1]) > .4], "z", list(np.arange(1.0, 3.1, .17)), seam=False, rivets=.05)


def paint_pods(c):
    i = c.at("Pod_*", mat="paint")
    if not len(i):
        return
    out = i[np.abs(c.N[i, 1]) > .25]
    c.plane(i, "x", [3.52, 2.20, .98, -1.55, -3.07, -4.30], rivets=.034, inset=.013)
    c.plane(i, "x", [2.86, 1.60, .35, -.28, -.92, -2.20, -2.62, -3.70, -4.86], seam=False, rivets=.040)
    c.plane(out, "z", [1.84], rivets=.036, inset=.012), c.plane(out, "z", [1.00, 1.56], seam=False, rivets=.040)
    c.plane(i[c.N[i, 2] < -.5], "y", [1.45, -1.45, 1.78, -1.78], seam=False, rivets=.045)
    c.cells(i, "x", [3.52, 2.20, .98, -1.55, -3.07, -4.30], 1.0)
    for s in (1, -1):
        j = out[c.P[out, 1] * s > 0]
        for x0, x1, z0, z1, r in ((3.02, 3.42, .94, 1.68, .09), (2.32, 2.70, 1.02, 1.44, .05), (1.62, 1.90, 1.00, 1.66, .05), (-1.95, -1.72, .90, 1.30, .11), (-2.95, -2.68, .90, 1.30, .11), (-3.26, -3.60, 1.02, 1.62, .05), (-3.78, -4.24, 1.36, 1.66, .04), (-4.40, -4.80, 1.38, 1.72, .04)):
            if s < 0:
                x0, x1 = x0 + .12, x1 + .10
            c.outline(j, rect(min(x0, x1), max(x0, x1), z0, z1, r), "side", rivets=.042, inset=.013)
    base = i[(c.N[i, 2] < -.5)]
    for x, y in ((1.2, 1.58), (-.6, 1.58), (-2.2, 1.55), (-3.5, 1.52)):
        for s in (1, -1):
            c.outline(base, [(x + a, s * y + b) for a, b in K.round_poly([(-.20, -.13), (.20, -.13), (.20, .13), (-.20, .13)], .12, 5)], "top", rivets=.045, inset=.013)


def paint_pylons(c):
    f = c.at("Pylon_Front", mat="paint")
    if len(f):
        c.plane(f, "z", [3.40], rivets=.034, inset=.012), c.plane(f, "z", [3.62, 3.84, 4.02], seam=False, rivets=.036)
        sd = f[np.abs(c.N[f, 1]) > .35]
        c.plane(sd, "x", [6.12, 5.94, 4.92], rivets=.034, inset=.012), c.plane(sd, "x", [6.32, 5.66, 5.40, 5.16, 4.64, 4.38], seam=False, rivets=.036)
        fr = f[c.N[f, 0] > .35]
        c.plane(fr, "y", [.19, -.19], seam=False, rivets=.036), c.plane(fr, "y", [.45, -.45], rivets=.034, inset=.012)
        c.cells(f, "x", [5.94, 4.92], .7), c.cells(f, "z", [3.40], .6)
        for x0, x1, z0, z1 in ((5.30, 4.96, 3.46, 3.72), (4.84, 4.44, 3.62, 3.86)):
            c.outline(sd, rect(x1, x0, z0, z1, .03), "side", rivets=.042, inset=.013)
    r = c.at("Pylon_Rear", mat="paint")
    if len(r):
        sd = r[np.abs(c.N[r, 1]) > .35]
        c.plane(sd, "x", [-4.28, -7.18], rivets=.034, inset=.012), c.plane(sd, "x", [-4.55, -4.82, -5.10, -6.62, -6.90, -7.46], seam=False, rivets=.038)
        c.plane(sd[c.P[sd, 0] < -4.28], "z", [4.28], rivets=.034, inset=.012), c.plane(sd, "z", [3.40], rivets=.034, inset=.012)
        c.plane(sd, "z", [3.62, 3.85, 4.06, 4.90, 5.12, 5.33], seam=False, rivets=.038)
        ld = r[c.N[r, 0] > .3]
        c.plane(ld, "z", [3.84, 4.96], rivets=.034, inset=.012), c.plane(ld, "y", [.29, -.29], seam=False, rivets=.036)
        c.plane(r[c.N[r, 2] > .7], "x", [-4.6, -5.0, -6.8, -7.2], seam=False, rivets=.04)
        c.cells(sd, "x", [-4.28, -5.3, -6.44, -7.18], .8), c.cells(sd, "z", [3.40, 4.28], .5)
        wp = K.round_poly([(-6.40, 4.50), (-5.34, 4.50), (-5.34, 5.24), (-5.54, 5.40), (-6.40, 5.46)], .03, 3)
        c.outline(sd, wp, "side", rivets=.050, inset=.014), row(c, sd, K.offset_poly([(-6.40, 4.50), (-5.34, 4.50), (-5.34, 5.24), (-5.54, 5.40), (-6.40, 5.46)], .022), "side", .045)
        for x0, x1, z0, z1 in ((-4.42, -4.72, 5.00, 5.26), (-4.98, -5.24, 4.40, 4.58), (-6.56, -6.86, 4.66, 5.10), (-6.55, -6.80, 3.62, 3.92), (-6.52, -6.88, 4.00, 4.20), (-6.94, -7.14, 3.55, 4.10), (-7.22, -7.62, 4.32, 4.52), (-7.30, -7.60, 3.50, 3.80), (-4.40, -4.86, 3.98, 4.22), (-5.00, -5.7, 3.95, 4.22)):
            c.outline(sd, rect(min(x0, x1), max(x0, x1), z0, z1, .03), "side", rivets=.042, inset=.013)
        te = r[c.N[r, 0] < -.6]
        c.plane(te, "z", [3.2, 3.9, 4.35, 4.9, 5.2], rivets=.036, inset=.012)
    t = c.at("Tunnel", mat="paint")
    c.plane(t[c.N[t, 2] > .3], "x", [3.45, 2.47, 1.37, .27, -.83, -1.93], seam=False, rivets=.05)
    c.cells(t, "x", [3.88, 3.02, 1.92, .82, -.28, -1.38, -2.48], .8)


def paint_engines(c):
    e = c.at("Engine_?_Cowl", mat="paint")
    if not len(e):
        return
    c.plane(e, "x", [-4.62, -5.60], rivets=.034, inset=.012), c.plane(e, "x", [-4.98, -5.16], seam=False, rivets=.040)
    c.plane(e[np.abs(c.N[e, 1]) > .5], "z", [3.47], rivets=.045, inset=.014)
    c.cells(e, "x", [-4.62, -4.80, -5.32, -5.60], .8)
    k = c.at("Engine_?_Intake", mat="paint")
    c.plane(k, "x", [-4.443], seam=False, rivets=.045)
    # Woven wire of the intake screens
    m = c.at("Engine_?_Intake", mat="metal_dark", where=lambda P, N: (P[:, 0] > -4.38) & (P[:, 0] < -3.86) & (np.abs(P[:, 1]) > .85))
    if len(m):
        q = c.P[m]
        dy, dz = np.abs(q[:, 1]) - D.ENGINE_L["y"], q[:, 2] - D.ENGINE_L["z"]
        rad, ang = np.hypot(dy, dz), np.arctan2(dz, dy)
        ring = np.round(rad / .06) * .06 + .001
        u, v = q[:, 0] / .0115, ang * ring / .0115
        g = lambda t: np.abs(t - np.floor(t) - .5) * 2
        wire = np.maximum(smooth(.50, .82, g(u)), smooth(.50, .82, g(v)))
        c.blend(m, lin("0a0a0a"), .9 * (1 - wire), .9), c.blend(m, lin("4a4b48"), .55 * wire, .55, .4)
        c.h[m] += .0009 * wire


def paint_marks(c):
    sh, pod, pf, pr = (c.at(n, mat="paint") for n in ("Shell_*", "Pod_*", "Pylon_Front", "Pylon_Rear"))
    door = c.at("Door_*", mat="paint")
    both = np.concatenate([sh, door])
    engine_ = c.at("Engine_?_Cowl", "Engine_?_Intake", mat="paint")
    tri, arr, cor = triangle(), arrow(), corners()
    for v, s in (("left", 1), ("right", -1)):
        c.text(pod, "UNITED STATES ARMY", (.10, 1.49), .165, v)
        c.text(pr, SERIAL, (-6.90, 5.17), .150, v)
        fw = lambda a: a if s > 0 else [t.replace("<", ">") for t in a]
        # Emergency exits and rescue
        for x in (D.WINDOWS_L if s > 0 else D.WINDOWS_R)[-4:]:
            if x in (2.85, .76):
                c.image(both, cor, (x, D.WINDOW_Z), (.74, .74), v, MARK, .85, .62)
                c.text(both, ["EMERGENCY EXIT", "PUSH WINDOW OUT"], (x - .02, 2.80), .046, v)
        x = 5.76
        c.image(both, arr if s < 0 else arr[:, ::-1], (x if s < 0 else 5.72, 1.70 if s < 0 else 1.76), (.30, .105), v, YEL, .9, .6)
        c.text(both, "RESCUE", (5.755 if s < 0 else 5.735, 1.70 if s < 0 else 1.76), .038, v, lin("191a17"))
        c.text(both, ["EXIT RELEASE", "PULL HANDLE", "PUSH DOOR"], (5.76, 2.11), .066, v)
        c.text(door, ["PULL TO", "OPEN"], (6.10, 2.150), .026, v) if False else None
        c.text(both, ["DANGER", "ROTOR DROOPS", "KEEP LOW"], (5.66, 2.60), .062, v, WARN)
        c.text(both, ["US ARMY CH-47F", SERIAL, "FUEL JP-8"], (6.12, 1.285), .056, v)
        c.text(both, ["STATIC PORT", "KEEP CLEAR"], (6.64, 1.095), .024, v)
        c.text(both, ["JACK", "POINT"], (3.92 if s > 0 else 3.72, 2.30), .040, v)
        for x in (4.0, 1.6, -.9, -3.9):
            c.text(both, ["GROUND HERE"], (x, 2.135), .017, v)
        c.image(both, tri, (-6.22, 2.75), (.11, .10), v, WARN, .95, .55), c.text(both, ["DANGER", "FLARES", "NO TOUCH"], (-6.22, 2.62), .066, v, WARN)
        c.text(both, ["DRAIN", "DAILY"], (-3.95, 2.40), .035, v)
        # Fuel pods
        for x in (3.02, .92, -2.42):
            c.text(pod, ["FUEL JP-8", "REMOVE CAP SLOWLY"], (x, 1.735), .038, v)
        c.text(pod, ["HYDRAULIC", "SERVICE", "MIL-PRF-83282"], (3.22 if s > 0 else 3.33, 1.26), .048, v), c.text(pod, ["OIL TANK", "SIGHT GAUGE"], (1.80, 1.76), .036, v)
        c.text(pod, "NO STEP", (-3.5, 1.93), .050, v), c.text(pod, "NO STEP", (1.95, 1.93), .050, v)
        c.text(pod, ["TOW LIMIT 60 DEG", "TYRE 88 PSI"], (-4.60, 1.28), .040, v), c.text(pod, ["TYRE 88 PSI"], (2.14, .90), .022, v)
        # Pylons and engines
        c.text(pr, ["WORK PLATFORM", "LOAD LIMIT 400 LB"], (-5.86, 4.60), .055, v), c.text(pr, ["NO STEP"], (-7.30, 3.36), .045, v)
        c.text(pr, ["OIL COOLER", "KEEP CLEAR"], (-6.85, 4.62), .045, v), c.text(pf, ["WORK PLATFORM", "LOAD LIMIT 400 LB"], (5.45, 3.52), .045, v)
        c.image(engine_, tri, (-4.90, 3.42), (.105, .098), v, WARN, .95, .55), c.text(engine_, ["TURBINE PLANE"], (-5.44, 3.56), .018, v, WARN)
        c.text(engine_, ["HOT EXHAUST", "KEEP CLEAR"], (-5.22, 3.32), .042, v, WARN), c.text(engine_, ["NO STEP"], (-5.0, 3.68), .034, v)
    c.text(pf, NUMBER, (0, 3.70), .20, "fwd")
    c.text(pr, NUMBER, (0, 5.05), .10, "aft")
    roof = sh[c.N[sh, 2] > .5]
    for y in (.72, -.72):
        for x in (3.4, .9, -1.2):
            c.text(roof, "NO STEP", (x, y), .052, "top")
    nose = sh[c.P[sh, 0] > 7.0]
    c.text(nose, "NO STEP", (7.30, .62), .042, "top"), c.text(nose, "NO STEP", (7.30, -.62), .042, "top")
    # Plate edges by the cabin door
    c.text(both, ["PULL TO OPEN"], (4.79, 1.965), .020, "right"), c.text(both, ["LOWER DOOR", "STAND CLEAR"], (4.79, 1.70), .036, "right")


def paint_rotor(c):
    for which in ("Front", "Rear"):
        h, a, u = MAST[which]
        i = c.at(f"Rotor_{which}_Shield", mat="paint_dark")
        w = a.cross(u)
        for k in (40, 220):
            d = V(u) * math.cos(math.radians(k)) + V(w) * math.sin(math.radians(k))
            up = -d
            c.image(i, __import__("fc.lettering", fromlist=["render"]).render("NO STEP")[0], (0, 0), (.20, .035), (h + a * -.262 + d * .455, a.cross(-d) * -1 if False else (-d).cross(a), -d), lin("b9b9b2"), .8, .6)
        for b in (1, 2, 3):
            j = c.at(f"Blade_{which}_{b}", mat="blade")
            if not len(j):
                continue
            d = np.array(blade_dir(which, b), np.float32)
            r = (c.P[j] - np.array(h, np.float32)) @ d
            # Joints of the leading-edge cap segments, repair patches, inspection stripes
            for x in (2.20, 4.1, 6.0, 7.6, 8.72):
                c.line[j] = np.minimum(c.line[j], np.abs(r - x))
            for x in (8.80, 8.86, 9.07):
                near = np.abs(r - x) < .02
                q = j[near]
                e = np.array(a.cross(V(d)), np.float32)
                t = ((c.P[q] - np.array(h, np.float32)) @ e) / .055
                c.rivet[q] = np.minimum(c.rivet[q], np.hypot(r[near] - x, (t - np.floor(t) - .5) * .055))
            c.blend(j, lin("b0862a"), .75 * (smooth(3.30, 3.305, r) * (1 - smooth(3.345, 3.35, r)) + smooth(3.40, 3.405, r) * (1 - smooth(3.445, 3.45, r))), .6)
            c.blend(j, lin("3b3d36"), .55 * (c.N[j] @ np.array(a, np.float32) < 0) * smooth(1.9, 2.2, r))


def paint_gear(c):
    w = c.at("Wheel*", mat="rubber")
    if not len(w):
        return
    for t in ("FL", "FR", "RL", "RR"):
        x, y = (D.GEAR_F[0], D.GEAR_F[1]) if t[0] == "F" else (D.GEAR_R[0] - TRAIL, D.GEAR_R[1])
        i = c.at("Wheel*_" + t, mat=["rubber", "paint"])
        q = c.P[i] - np.array([x, 0, wheel_z(x)], np.float32)
        r, a = np.hypot(q[:, 0], q[:, 2]), np.arctan2(q[:, 2], q[:, 0])
        side = np.abs(c.N[i, 1]) > .5
        c.blend(i, lin("a3271a"), .85 * side * (np.abs(a - 1.1) < .055) * (r > .135) * (r < .185), .6)                  # creep mark across tyre and rim
        rub = r > .165
        c.h[i] += .0012 * side * rub * (np.abs(np.sin(a * 40)) < .22) * (r > .285)                                          # moulded ribs at the shoulder
        c.h[i] += .0011 * side * (np.abs(r - .268) < .0035) + .0009 * side * (np.abs(r - .205) < .003)
        for s in (1, -1):
            v = "left" if s > 0 else "right"
            j = i[(c.N[i, 1] * s > .4) & rub]
            c.text(j, "24X7.7-10  14PR", (x, wheel_z(x) + .236), .020, v, lin("4b4a46"), .55), c.text(j, "TUBELESS", (x, wheel_z(x) - .236), .018, v, lin("4b4a46"), .5, angle=180)
    leg = c.at("Gear_Leg_*", "Gear_Cylinder_*", "Gear_Mount_*", mat="paint")
    for s, v in ((1, "left"), (-1, "right")):
        c.text(leg, ["OLEO", "SERVICE", "NITROGEN"], (D.GEAR_F[0], wheel_z(2.12) + .50), .045, v)


def late(c):
    if c.set not in MINE:
        return
    with level(c):
        glow = c.at("*", mat="lens_*")
        c.emis[glow] *= .35
        g = c.at("Fittings_Mid", mat="lens_green")
        c.blend(g, lin("8c9c86"), .75, .45), c.emis.__setitem__(g, c.emis[g] * .3)
        if c.set == "rotor":
            late_rotor(c)
        elif c.set == "gear":
            late_gear(c)
        else:
            late_hull(c)


def late_hull(c):
    e = D.ENGINE_L
    body = c.at("Shell_*", "Pylon_Rear", "Pod_*", "Fittings_Aft", "Engine_?_Mount", mat=["paint", "metal_dark"])
    for s in (1, -1):
        c.soot(body[c.P[body, 1] * s > 0], (-6.05, s * (e["y"] - .22), e["z"] - .18), 2.5, .34, .62)
        c.soot(c.at("Engine_L_Cowl" if s > 0 else "Engine_R_Cowl"), (-5.62, s * e["y"], e["z"]), .7, .5, .35)
    ap = c.at("Fittings_Aft", "Shell_Aft", mat=["metal_bare", "paint"])
    c.soot(ap, (-7.50, -.48, 2.98), .5, .10, .7)
    # Hot section: straw, bronze and blue rings on the bare pipe
    x = c.at("Engine_?_Exhaust")
    if len(x):
        q = c.P[x]
        r = np.hypot(np.abs(q[:, 1]) - e["y"], q[:, 2] - e["z"])
        out = (r > .2355) & (np.abs(c.N[x, 0]) < .97)
        t, n = q[:, 0], fbm(q, (9, 5, 5), 3, 60)
        c.blend(x, lin("5f594f"), .8 * out, .50, 1)
        for a, w, col, k in ((-5.84, .06, "5d4a36", .60), (-5.97, .045, "625a68", .30), (-6.06, .05, "5d6872", .35), (-6.15, .05, "6d583d", .45), (-6.23, .03, "3d3840", .45)):
            c.blend(x, lin(col), out * np.exp(-((t - a - (n - .5) * .05) / w) ** 2) * k, .48)
        c.blend(x, lin("1b1815"), .82 * (~out) * smooth(-6.26, -6.05, t), .85, .2)
    # Fluids
    pf, pr, sh, pod = c.at("Pylon_Front", mat="paint"), c.at("Pylon_Rear", mat="paint"), c.at("Shell_*", mat="paint"), c.at("Pod_*", mat="paint")
    oil = lin("241d14")
    for s in (1, -1):
        streaks(c, pf, [(6.02, s, 3.52, .32, .030), (5.55, s, 4.14, .55, .020), (5.86, s, 4.09, .42, .014), (5.10, s, 4.22, .35, .012), (4.55, s, 3.56, .25, .02)], oil, .50, .42)
        streaks(c, sh, [(5.98, s, 3.12, .55, .040), (5.52, s, 3.12, .7, .030), (4.98, s, 3.10, .45, .025), (-4.60, s, 3.05, .8, .035), (-5.42, s, 3.05, .7, .040), (-5.10, s, 2.98, .5, .025), (-6.3, s, 2.95, .5, .03), (-1.42, s, 2.9, .5, .012), (2.2, s, 2.95, .6, .012)], oil, .40, .45)
        streaks(c, pr, [(-5.60, s, 5.58, 1.1, .030), (-5.95, s, 5.60, .85, .022), (-6.25, s, 5.62, .9, .030), (-6.85, s, 4.28, .6, .06), (-5.0, s, 4.42, .45, .02), (-4.45, s, 5.02, .5, .016), (-7.2, s, 5.4, .8, .02)], oil, .45, .42)
        streaks(c, pod, [(3.02, s, 1.84, .7, .035), (.92, s, 1.84, .75, .035), (-2.42, s, 1.84, .7, .035), (.62, s, 1.86, .4, .02), (3.22, s, 1.0, .25, .03), (-4.4, s, 1.7, .6, .03), (2.2, s, 1.8, .7, .014), (-3.07, s, 1.8, .7, .014)], oil, .34, .45)
    # Dirt thrown up by the wheels
    P = c.P
    low = np.concatenate([pod, sh, c.at("Fittings_*", mat=["paint", "metal_dark"])])
    q, a = P[low], np.zeros(len(low), np.float32)
    for x0, y0, L, zt in ((2.02, 1.60, 1.9, 1.30), (-4.85, 1.65, 1.3, 1.50)):
        d = x0 - q[:, 0]
        a = np.maximum(a, smooth(-.20, .15, d) * np.exp(-np.clip(d, 0, None) / L) * np.exp(-((np.abs(q[:, 1]) - y0) / .42) ** 2) * smooth(zt, .85, q[:, 2]))
    a *= .35 + .8 * smooth(.35, .75, fbm(q, (5, 9, 9), 4, 61))
    c.blend(low, lin("6a5d4a"), np.clip(.62 * a, 0, .6), .88), c.dirt.__setitem__(low, np.maximum(c.dirt[low], np.clip(a, 0, 1)))
    # Belly: oil film and dirt streaked aft by the airflow
    b = sh[(c.N[sh, 2] < -.5) & (P[sh, 0] < 5.5)]
    c.blend(b, lin("2a241b"), .30 * smooth(.48, .78, fbm(P[b], (.7, 9, 9), 4, 62)), .5)
    # Scuffed sills, steps and hand holds
    alu = lin("a9a69e")

    def scuff(i, box_, amount=.8, seed=63):
        q = P[i]
        x0, x1, z0, z1 = box_
        k = smooth(x0 - .05, x0 + .03, q[:, 0]) * smooth(x1 + .05, x1 - .03, q[:, 0]) * smooth(z0 - .05, z0 + .01, q[:, 2]) * smooth(z1 + .05, z1 - .01, q[:, 2])
        t = smooth(.52, .66, fbm(q, (14, 40, 60), 4, seed))
        c.blend(i, lin("76776d"), .55 * k * smooth(.38, .6, fbm(q, 18, 3, seed + 1)) * amount, .48), c.blend(i, alu, k * t * amount, .38, 1)
    R = c.at("Shell_Fwd", "Door_Right*", mat=["paint", "interior"], where=lambda P, N: P[:, 1] < -.8)
    scuff(R, (4.40, 5.18, .985, 1.055), .6), scuff(R, (5.22, 5.27, 1.55, 2.05), .22)
    for s, zs in ((-1, (1.38, 1.86, 2.36)), (1, (1.40, 2.36))):
        j = sh[(P[sh, 1] * s > 0) & (P[sh, 0] > 5.3) & (P[sh, 0] < 5.9)]
        for z in zs:
            scuff(j, (5.53, 5.70, z - .16, z - .06), .28, 65)
    for s in (1, -1):
        d_ = c.at("Door_Left_Cockpit" if s > 0 else "Door_Right_Cockpit", mat="paint")
        scuff(d_, (6.18, 6.42, 2.12, 2.19), .5, 67)
        c.footwear(c.at("Shell_*", mat="paint"), [(5.3, s * .66), (4.3, s * .62), (2.0, s * .60), (-3.0, s * .62)], .20, .16)
        c.footwear(pod, [(3.2, s * 1.42), (.8, s * 1.42)], .16, .20), c.footwear(pod, [(-3.4, s * 1.42), (-4.8, s * 1.42)], .16, .20)
        c.footwear(c.at("Shell_Aft", mat="paint"), [(-5.4, s * .80), (-7.2, s * .55)], .25, .10)
    inc = c.at("Engine_?_Intake", mat="paint", where=lambda P, N: P[:, 0] > -4.42)
    c.blend(inc, lin("7d7f74"), .20 * smooth(.74, .80, fbm(P[inc], 130, 3, 70)), .5)                                          # stone chips


def late_rotor(c):
    for which in ("Front", "Rear"):
        h, a, _ = MAST[which]
        for b in (1, 2, 3):
            n = f"Blade_{which}_{b}"
            if len(c.at(n)):
                sh = V(a) if which == "Front" else -V(a)             # the canvas finds the leading edge as shaft x span
                i, _, chord = c.blade(n, h, blade_dir(which, b), sh, (.235, .985), .085)
                c.blend(i[chord < .083], lin("5f5e5a"), .55, .48)                       # calmer than bare sand polish; the bright flecks flicker at a distance
    i = c.at("Rotor_*_Hub", "Blade_Root_*", mat="metal_dark")
    q = c.P[i]
    c.blend(i, lin("2f2618"), .45 * smooth(.55, .75, fbm(q, 14, 4, 71)), .34)                                             # grease thrown from the bearings
    c.blend(i, lin("6b6455"), .25 * smooth(.62, .8, fbm(q, 9, 3, 72)), .8)
    s = c.at("Rotor_*_Shield", mat="paint_dark")
    c.blend(s, lin("4b463c"), .35 * smooth(.5, .8, fbm(c.P[s], 5, 4, 73)), .7), c.blend(s, lin("17130d"), .5 * smooth(.60, .75, fbm(c.P[s], (16, 16, 16), 3, 74)), .3)


def late_gear(c):
    i = c.at("Gear_*", "Torque*", mat="paint")
    c.blend(i, lin("231d14"), .45 * smooth(.55, .75, fbm(c.P[i], (18, 18, 5), 4, 75)), .42)
    p = c.at("Gear_Leg_*", mat="metal_bare", where=lambda P, N: np.abs(N[:, 2]) < .3)
    c.blend(p, lin("c9c7c0"), .5, .16, 1)
    w = c.at("Wheel*", mat="rubber")
    c.blend(w, lin("5a5145"), .16 * smooth(.42, .75, fbm(c.P[w], 11, 4, 76)), .92)
    m = c.at("Wheel*", mat="paint")
    c.blend(m, lin("1c1a17"), .55 * smooth(.40, .75, fbm(c.P[m], 13, 4, 77)), .8)                                          # brake dust


VIEWS = {
    "left": ((0, 40, 2.9), (0, 0, 2.9), 50, 20), "right": ((0, -40, 2.9), (0, 0, 2.9), 50, 20, {"sun": 20}), "front": ((40, 0, 2.9), (0, 0, 2.9), 50, 12), "rear": ((-40, 0, 2.9), (0, 0, 2.9), 50, 12, {"sun": 300}),
    "top": ((0, 0, 40), (0, 0, 0), 50, 33), "bottom": ((0, 0, -40), (0, 0, 0), 50, 18, {"ground": False, "exposure": 1.0}),
    "front34": ((14.5, 9.0, 2.2), (.4, 0, 2.7), 38, None), "rear34": ((-15.5, 9.0, 3.4), (-.8, 0, 2.7), 38, None), "right34": ((13.0, -10.5, 2.0), (.8, 0, 2.6), 38, None, {"sun": 20}),
    "nose": ((11.6, 3.2, 2.3), (6.7, .1, 2.45), 45, None), "tail": ((-12.0, 3.6, 2.0), (-6.4, 0, 3.0), 38, None), "tail_low": ((-10.6, 1.4, 1.5), (-5.6, 0, 1.9), 38, None, {"sun": 300}),
    "nose_front": ((14.5, .5, 2.75), (7, .02, 2.35), 105, None), "nose_right": ((10.6, -4.2, 2.0), (6.5, -.3, 2.3), 48, None, {"sun": 20}),
    "rotor_front": ((8.3, 1.7, 5.45), (5.7, 0, 4.55), 42, None), "rotor_rear": ((-8.4, 2.0, 6.5), (-6.0, 0, 5.65), 42, None),
    "engine": ((-2.0, 3.9, 3.9), (-4.6, 1.1, 3.15), 45, None), "engine_rear": ((-8.4, 3.2, 3.7), (-5.6, 1.2, 3.1), 45, None),
    "gear_front": ((3.5, 3.4, .75), (2.05, 1.55, .5), 50, None), "gear_rear": ((-3.6, 3.7, .85), (-4.95, 1.55, .55), 50, None), "gear_rear2": ((-6.7, .6, .7), (-4.95, 1.5, .55), 45, None),
    "door": ((7.4, -4.6, 2.0), (4.9, -1.1, 2.0), 42, None, {"sun": 20, "pose": {"door_right": 100, "door_right_lower": 100}}), "door_shut": ((6.6, -4.4, 2.2), (4.9, -1.1, 2.1), 42, None, {"sun": 20}),
    "cockpit_door": ((9.4, 4.2, 2.6), (6.4, 1.0, 2.3), 42, None, {"pose": {"door_left_cockpit": 70}}), "belly": ((4.4, -2.6, .25), (.2, 0, .95), 28, None, {"exposure": 1.0}),
    "roof": ((7.5, 5.0, 6.2), (.5, 0, 3.3), 38, None), "side_left": ((1.5, 7.5, 2.2), (.6, 1.2, 2.0), 38, None), "skin": ((1.9, 4.4, 2.3), (1.2, 1.6, 1.9), 50, None), "pylon": ((-7.6, 4.6, 5.2), (-6.1, .3, 4.7), 45, None), "sill": ((5.6, -2.9, 1.7), (4.8, -1.2, 1.35), 45, None, {"sun": 20}), "chaff": ((-6.9, 3.2, 2.7), (-5.8, 1.2, 2.45), 45, None),
    "tip": ((10.2, 8.2, 4.6), (9.6, 6.0, 3.75), 50, None), "susp": ((3.5, 3.4, .75), (2.05, 1.55, .5), 50, None, {"pose": {"susp_front": .08, "susp_rear": .07}}), "susp_rear": ((-6.7, .6, .7), (-4.95, 1.5, .55), 45, None, {"pose": {"susp_rear": -.08, "swivel": 40}}),
    "intake": ((-1.6, .9, 4.9), (-4.0, 0, 4.2), 42, None),
}
PARKED = {}
