"""Shared numbers and helpers of the CH-47 cabin modules: frame stations, the section curve of the lining, ramp coordinates, open-sheet meshes."""
import math
import random
from functools import lru_cache

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import ch47_airframe as A
import ch47_dims as D
from fc import kit as K
from fc.model import *                                                       # noqa: F401,F403  face material indices

R = random.Random(47)
# Frames. The windows sit in slightly wider bays, so the pitch varies the way the real skin splices do.
FRAMES = [5.17, 4.58, 4.103, 3.627, 3.15, 2.55, 2.053, 1.557, 1.06, .46, -.05, -.56, -1.07, -1.67, -2.157, -2.643, -3.13, -3.73, -4.075]
CAP = .028                                                                   # half width of a frame's inner cap
W, FZ, CZ, CR = D.CABIN_HALF_W, D.FLOOR_Z, D.CEIL_Z, .40                     # wall face, floor, ceiling, upper corner radius
SKIN = .090                                                                  # how far the inner skin lies outboard of the frame caps
TROUGH = .30                                                                 # half width of the open service trough along the ceiling
S1, S2 = CZ - CR - FZ, CZ - CR - FZ + CR * math.pi / 2                       # arc length at the start and end of the corner
S3 = S2 + W - CR - TROUGH                                                    # ... and at the edge of the trough
RAIL_S = .97                                                                 # litter and seat rail along the walls


def sec(s, off=0.0):
    """Point (y, z) and inward normal on the left wall's lining, s metres up from the floor edge, `off` metres outboard of the clear face."""
    if s <= S1:
        return (W + off, FZ + s), (-1, 0)
    if s <= S2:
        a = (s - S1) / CR
        c, t = math.cos(a), math.sin(a)
        return (W - CR + (CR + off) * c, CZ - CR + (CR + off) * t), (-c, -t)
    return (W - CR - (s - S2), CZ + off), (0, -1)


def s_of(y, z):
    """Inverse of sec for arrays of points near the lining."""
    y, z = np.abs(np.asarray(y)), np.asarray(z)
    a = np.arctan2(z - (CZ - CR), y - (W - CR))
    return np.where(z < CZ - CR, z - FZ, np.where(y < W - CR, S2 + W - CR - y, S1 + CR * np.clip(a, 0, math.pi / 2)))


# ------------------------------------------------------------ meshes whose winding is given, open sheets included
def raw(verts, faces, mat=0, name="sheet"):
    """mat: one index or one per face."""
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in verts]
    for k, f in enumerate(faces):
        try:
            q = bm.faces.new([vs[i] for i in f])
        except ValueError:
            continue
        q.material_index = mat if isinstance(mat, int) else mat[k]
        q.smooth = True
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def grid(P, mat=0, rim=None, flip=False):
    """Sheet from a 2D array of points P[i][j]; faces look along d/di x d/dj. rim(point) gives the border a returned edge."""
    n, m = len(P), len(P[0])
    v = [tuple(p) for row in P for p in row]
    f = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]
    if rim:
        b = [i * m for i in range(n)] + [(n - 1) * m + j for j in range(1, m)] + [i * m + m - 1 for i in range(n - 2, -1, -1)] + [j for j in range(m - 2, 0, -1)]
        k = len(v)
        v += [tuple(rim(Vector(v[i]))) for i in b]
        f += [(b[(q + 1) % len(b)], b[q], k + q, k + (q + 1) % len(b)) for q in range(len(b))]
    if flip:
        f = [t[::-1] for t in f]
    return raw(v, f, mat)


def lining(xs, ss, off, mat=0, rim=None, side=1):
    """Sheet that follows the lining. off(x, s) or a number: metres outboard of the clear face. rim: offset the border is folded back to."""
    fo = off if callable(off) else (lambda x, s: off)
    P = [[(x, *sec(s, fo(x, s))[0]) for s in ss] for x in xs]
    n, m = len(P), len(P[0])
    v = [p for row in P for p in row]
    f = [(i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1) for i in range(n - 1) for j in range(m - 1)]
    if rim is not None:
        ij = [(i, 0) for i in range(n)] + [(n - 1, j) for j in range(1, m)] + [(i, m - 1) for i in range(n - 2, -1, -1)] + [(0, j) for j in range(m - 2, 0, -1)]
        b, k = [i * m + j for i, j in ij], len(v)
        v += [(xs[i], *sec(ss[j], rim)[0]) for i, j in ij]
        f += [(b[(q + 1) % len(b)], b[q], k + q, k + (q + 1) % len(b)) for q in range(len(b))]
    o = raw(v, f, mat)
    return o if side > 0 else flip_y(o)


def flip_y(ob):
    """Mirror in place across the centreline."""
    ob.data.transform(Matrix.Scale(-1, 4, (0, 1, 0)))
    ob.data.flip_normals()
    return ob


def flat_hole(rect, c, r, seg, put, mat=0, wall=None, bottom=None):
    """Rectangle (u0, u1, v0, v1) with a round hole, touching only the four corners so neighbours never crack. put(u, v, d) -> point;
    wall: depth of a cup below the hole, bottom: its floor material."""
    u0, u1, v0, v1 = rect
    a = [math.tau * (i + .5) / seg - math.pi for i in range(seg)]
    ring = [(c[0] + r * math.cos(t), c[1] + r * math.sin(t)) for t in a]
    cor = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    v = [put(*p, 0) for p in cor] + [put(*p, 0) for p in ring]
    own = [int(((t + math.pi) // (math.pi / 2)) % 4) for t in a]             # quadrant of each ring vertex: which corner it looks at
    f, ms = [], []
    for i in range(seg):
        j = (i + 1) % seg
        f.append((own[i], 4 + j, 4 + i)), ms.append(mat)
        if own[j] != own[i]:
            f.append((own[i], own[j], 4 + j)), ms.append(mat)
    if wall:
        q = len(v)
        v += [put(c[0] + r * .88 * math.cos(t), c[1] + r * .88 * math.sin(t), wall) for t in a]
        for i in range(seg):
            j = (i + 1) % seg
            f.append((4 + i, 4 + j, q + j, q + i)), ms.append(mat)
        f.append(tuple(q + i for i in range(seg))), ms.append(mat if bottom is None else bottom)
    return raw(v, f, ms)


def tube(points, r, seg=8, mat=0):
    return K.pipe(points, r, seg, mat)


def bx(c, s, bev=.004, mat=0, rot=None, seg=1):
    return K.box(c, s, bev, mat, rot, seg)


def rot(axis, deg):
    return Matrix.Rotation(math.radians(deg), 3, axis)


def drop_faces(ob, test):
    """Delete faces nobody can see: test(centre, normal) -> True to drop."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.normal_update()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if test(f.calc_center_median(), f.normal)], context="FACES")
    bm.to_mesh(ob.data)
    bm.free()
    return ob


# ------------------------------------------------------------ ramp coordinates
CLOSED = D.RAMP_CLOSED_DEG
_a = math.radians(CLOSED)
RU, RW = Vector((-math.cos(_a), 0, math.sin(_a))), Vector((math.sin(_a), 0, math.cos(_a)))      # along the shut ramp (aft and up), and up from its floor
RH = Vector(D.RAMP_HINGE)


def rp(u, y, w):
    """Body-frame point on the shut ramp: u metres from the hinge, w above its floor surface."""
    return RH + RU * u + RW * w + Vector((0, y, 0))


RM = Matrix((RU, Vector((0, 1, 0)), RW)).transposed()                        # rotation taking (u, y, w) to the body frame; left-handed in y, see rbox
RM_H = Matrix((RU, Vector((0, -1, 0)), RW)).transposed()                     # right-handed twin for boxes


def rbox(c, s, bev=.004, mat=0, seg=1, turn=None):
    """Box centred at ramp coordinates (u, y, w) with size along (u, y, w)."""
    return K.box(rp(*c), s, bev, mat, RM_H @ turn if turn else RM_H, seg)


TIP_X = D.RAMP_HINGE[0] - D.RAMP_LEN * math.cos(_a)


@lru_cache(None)
def under(x, y):
    """Height of the shell's underside, which the ramp and cargo door continue."""
    return A.underside(x, y)


def fl(x):
    """Height of the shut ramp's floor at x."""
    return FZ + (D.RAMP_HINGE[0] - x) * math.tan(_a)


def ramp_half(x):
    """Half width of ramp and cargo door, a small gap inside the cut-out of the shell."""
    return A.OPENING(x) - .010


def hull_half(x):
    return A.half_width(x, 2.4)


def aft_wall(x, d=None):
    """Inner wall face (frame caps) at shoulder height beside the ramp."""
    return hull_half(x) - (float(np.interp(x, [-7.7, -4.12], [.085, D.HALF_W - W])) if d is None else d)


def chop(ob, step=1.15):
    """Cut faces longer than `step` across their length, so that their UV islands can be split and pack without waste."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for ax in range(3):
        ext = lambda f: (min(v.co[ax] for v in f.verts), max(v.co[ax] for v in f.verts))
        big = [f for f in bm.faces if ext(f)[1] - ext(f)[0] > step]
        if not big:
            continue
        lo, hi = min(ext(f)[0] for f in big), max(ext(f)[1] for f in big)
        n, no = math.ceil((hi - lo) / step), Vector([float(k == ax) for k in range(3)])
        for q in range(1, n):
            big = [f for f in bm.faces if ext(f)[1] - ext(f)[0] > step]
            if big:
                geom = set(big) | {v for f in big for v in f.verts} | {e for f in big for e in f.edges}
                bmesh.ops.bisect_plane(bm, geom=list(geom), dist=1e-4, plane_co=no * (lo + (hi - lo) * q / n), plane_no=no)
    bm.to_mesh(ob.data)
    bm.free()


@lru_cache(None)
def _outline(x, gap):
    """Outer skin at station x, drawn in by `gap`: (z, y) tables for the width at a height, and (y, z) of roof and belly."""
    p = np.asarray(A.section(x), float)
    t = np.gradient(p, axis=0)
    n = np.column_stack([t[:, 1], -t[:, 0]])
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
    mid = p[:, 1].mean()
    n *= np.where((n * (p - [0, mid])).sum(1) > 0, -1, 1)[:, None]           # inwards
    q = p + n * gap
    q[:, 0] = np.maximum(q[:, 0], 0)
    k = int(q[:, 0].argmax())
    up, dn = q[:k + 1], q[k:]
    return q[np.argsort(q[:, 1])], up[np.argsort(up[:, 0])], dn[np.argsort(dn[:, 0])], q[k, 0], q[k, 1]


def tuck(ob, gap=.011):
    """Keep everything inside the outer skin: a point outside moves inboard, up or down, whichever is least. The stations lean ahead of x 4.6, hence more room there."""
    n = 0
    for v in ob.data.vertices:
        x, y, z = v.co
        side, up, dn, wide, zm = _outline(round(x, 3), gap if x < 4.6 else gap * 2.5)
        a = abs(y)
        lim = float(np.interp(z, side[:, 1], side[:, 0]))
        if a <= lim + 1e-5 and side[0, 1] <= z <= side[-1, 1]:
            continue
        b = min(a, wide - 1e-4)
        zt = float(np.interp(b, up[:, 0], up[:, 1]) if z > zm else np.interp(b, dn[:, 0], dn[:, 1]))
        if side[0, 1] <= z <= side[-1, 1] and (a > wide or a - lim <= abs(zt - z)):
            v.co.y = math.copysign(lim, y)
        else:
            v.co.y, v.co.z = math.copysign(b, y), zt
        n += 1
    return n
