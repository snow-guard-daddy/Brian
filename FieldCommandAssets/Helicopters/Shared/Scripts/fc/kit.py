"""Small hard-surface modelling kit on top of bpy/bmesh. All units are metres."""
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector


# ---------------------------------------------------------------- maths
def pchip(xs, ys, x):
    """Monotone cubic interpolation: smooth, and never overshoots the control points."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    if xs[0] > xs[-1]:
        xs, ys = xs[::-1], ys[::-1]
    h, d = np.diff(xs), np.diff(ys) / np.diff(xs)
    m = np.zeros_like(ys)
    m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(xs) - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    x = np.clip(np.asarray(x, float), xs[0], xs[-1])
    i = np.clip(np.searchsorted(xs, x) - 1, 0, len(h) - 1)
    t = (x - xs[i]) / h[i]
    return ((1 + 2 * t) * (1 - t) ** 2 * ys[i] + t * (1 - t) ** 2 * h[i] * m[i]
            + t * t * (3 - 2 * t) * ys[i + 1] + t * t * (t - 1) * h[i] * m[i + 1])


def _resample(pts, n):
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    t = np.linspace(0, s[-1], n)
    return np.column_stack([np.interp(t, s, pts[:, k]) for k in range(pts.shape[1])])


def section(hw, h_up, h_dn, zm, n_up, n_dn, count=96):
    """Closed (y, z) loop from two half super-ellipses that meet at height zm, evenly spaced by arc length."""
    q = count // 2
    a = np.linspace(0, math.pi, 721)
    c, s = np.cos(a), np.sin(a)
    f = lambda v, n: np.sign(v) * np.abs(v) ** (2 / n)
    up = np.column_stack([hw * f(c, n_up), zm + h_up * f(s, n_up)])
    dn = np.column_stack([-hw * f(c, n_dn), zm - h_dn * f(s, n_dn)])
    return np.vstack([_resample(up, q + 1)[:-1], _resample(dn, q + 1)[:-1]])


def round_poly(pts, r, seg=6):
    """Round the corners of a 2D polygon. r may be one radius or one per corner."""
    n, out = len(pts), []
    rs = [r] * n if np.isscalar(r) else r
    for i in range(n):
        p = np.array(pts[i], float)
        a, b = np.array(pts[i - 1], float) - p, np.array(pts[(i + 1) % n], float) - p
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        a, b = a / la, b / lb
        half = math.acos(np.clip(a @ b, -1, 1)) / 2
        if rs[i] <= 0 or half > math.pi / 2 - 0.02:
            out.append(tuple(p))
            continue
        d = min(rs[i] / math.tan(half), 0.48 * la, 0.48 * lb)
        rad = d * math.tan(half)
        ctr = p + (a + b) / np.linalg.norm(a + b) * (rad / math.sin(half))
        v0, v1 = p + a * d - ctr, p + b * d - ctr
        ang = math.atan2(v0[0] * v1[1] - v0[1] * v1[0], v0 @ v1)
        for k in range(seg + 1):
            t = ang * k / seg
            out.append((ctr[0] + v0[0] * math.cos(t) - v0[1] * math.sin(t), ctr[1] + v0[0] * math.sin(t) + v0[1] * math.cos(t)))
    return out


def offset_poly(pts, d):
    """Grow (d > 0) or shrink a simple polygon by moving every edge."""
    p = np.array(pts, float)
    area = sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))
    sgn, out = (1 if area > 0 else -1), []
    for i in range(len(p)):
        e0, e1 = p[i] - p[i - 1], p[(i + 1) % len(p)] - p[i]
        n0 = np.array([e0[1], -e0[0]]) / np.linalg.norm(e0) * sgn
        n1 = np.array([e1[1], -e1[0]]) / np.linalg.norm(e1) * sgn
        out.append(tuple(p[i] + (n0 + n1) * d / max(0.3, 1 + n0 @ n1)))
    return out


def airfoil(chord, thick, camber=0.0, n=20):
    """(x, z) loop, leading edge at x=0, trailing edge at x=-chord, NACA 4-digit thickness form."""
    b = np.linspace(0, math.pi, n + 1)
    x = (1 - np.cos(b)) / 2
    t = 5 * thick * (0.2969 * np.sqrt(x) - 0.126 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3 - 0.1015 * x ** 4) + 0.0015 * x
    m, p = camber, 0.4
    c = np.where(x < p, m / p ** 2 * (2 * p * x - x * x), m / (1 - p) ** 2 * (1 - 2 * p + 2 * p * x - x * x))
    up = np.column_stack([-x, c + t])
    dn = np.column_stack([-x, c - t])
    return np.vstack([up, dn[-1:0:-1]]) * chord


# ---------------------------------------------------------------- objects
def new_obj(name, verts, faces, mat=0):
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in verts]
    for f in faces:
        try:
            bm.faces.new([vs[i] for i in f])
        except ValueError:
            pass
    return from_bm(name, bm, mat)


def from_bm(name, bm, mat=0):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.material_index = mat
        f.smooth = True
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def loft(loops, mat=0, cap=True, name="loft", closed=False):
    n, m = len(loops[0]), len(loops)
    v = [tuple(p) for lp in loops for p in lp]
    f = [(i * n + j, i * n + (j + 1) % n, ((i + 1) % m) * n + (j + 1) % n, ((i + 1) % m) * n + j)
         for i in range(m if closed else m - 1) for j in range(n)]
    if cap and not closed:
        f += [tuple(range(n))[::-1], tuple(range((m - 1) * n, m * n))]
    return new_obj(name, v, f, mat)


def prism(poly, plane, lo, hi, mat=0):
    """Extrude a 2D polygon along the axis its plane does not contain ('xz', 'yz' or 'xy')."""
    put = {"xz": lambda a, b, w: (a, w, b), "yz": lambda a, b, w: (w, a, b), "xy": lambda a, b, w: (a, b, w)}[plane]
    return loft([[put(a, b, w) for a, b in poly] for w in (lo, hi)], mat, name="prism")


def box(center, size, bev=0.0, mat=0, rot=None, seg=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bev:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bev, 0.45 * min(size)), segments=seg, profile=0.5, affect="EDGES")
    m = Matrix.Translation(center) @ (rot.to_4x4() if rot else Matrix())
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return from_bm("box", bm, mat)


def _frame(axis):
    a = Vector(axis).normalized()
    ref = Vector((0, 0, 1)) if abs(a.z) < 0.9 else Vector((1, 0, 0))
    u = ref.cross(a).normalized()
    return u, a.cross(u), a


def lathe(profile, origin, axis, seg=32, mat=0):
    """Spin (radius, height) points about an axis. Points at radius 0 are welded.

    A profile that never reaches the axis is a ring: its last point joins back to its first, leaving the bore open."""
    u, w, a = _frame(axis)
    o = Vector(origin)
    loops = [[o + a * h + (u * math.cos(t) + w * math.sin(t)) * max(r, 1e-5) for t in np.linspace(0, 2 * math.pi, seg, endpoint=False)]
             for r, h in profile]
    ring = profile[0][0] > 1e-4 and profile[-1][0] > 1e-4
    ob = loft(loops, mat, cap=True, name="lathe", closed=ring)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def cyl(p0, p1, r, r1=None, seg=24, bev=0.004, mat=0):
    p0, p1 = Vector(p0), Vector(p1)
    r1 = r if r1 is None else r1
    ln = (p1 - p0).length
    b = min(bev, r * 0.45, r1 * 0.45, ln * 0.45)
    return lathe([(0, 0), (r - b, 0), (r, b), (r1, ln - b), (r1 - b, ln), (0, ln)], p0, p1 - p0, seg, mat)


def pipe(points, r, seg=12, mat=0):
    """Sweep a circle along a polyline, mitred at the bends."""
    ps = [Vector(p) for p in points]
    loops, prev = [], None
    for i, p in enumerate(ps):
        d0 = (p - ps[i - 1]).normalized() if i else (ps[1] - p).normalized()
        d1 = (ps[i + 1] - p).normalized() if i < len(ps) - 1 else d0
        t = (d0 + d1).normalized()
        u = (prev - t * prev.dot(t)).normalized() if prev else _frame(t)[0]
        prev = u
        w = t.cross(u)
        k = 1 / max(0.5, t.dot(d0))
        loops.append([p + (u * math.cos(a) + w * math.sin(a)) * r * (1 + (k - 1) * 0.5) for a in np.linspace(0, 2 * math.pi, seg, endpoint=False)])
    return loft(loops, mat, name="pipe")


def ellipsoid(center, radii, seg=24, mat=0, rot=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1)
    m = Matrix.Translation(center) @ (rot.to_4x4() if rot else Matrix()) @ Matrix.Diagonal((*radii, 1))
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return from_bm("ellipsoid", bm, mat)


def boolean(a, b, op="DIFFERENCE", keep=False):
    """a = a op b, using the Manifold solver. Raises if the inputs were not solid and the result vanished."""
    # Booleans match slots by material, so both inputs need the same real placeholders or cut faces lose their index.
    slots = [bpy.data.materials.get(f"_slot{i}") or bpy.data.materials.new(f"_slot{i}") for i in range(16)]
    for ob in (a, b):
        idx = np.empty(len(ob.data.polygons), dtype=np.int32)
        ob.data.polygons.foreach_get("material_index", idx)
        ob.data.materials.clear()
        for m in slots:
            ob.data.materials.append(m)
        ob.data.polygons.foreach_set("material_index", idx)
    md = a.modifiers.new("b", "BOOLEAN")
    md.operation, md.object, md.solver = op, b, "MANIFOLD"
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = bpy.data.meshes.new_from_object(a.evaluated_get(dg))
    a.modifiers.remove(md)
    if not me.polygons:
        raise RuntimeError(f"boolean {op} produced nothing ({a.name}, {b.name})")
    old, a.data = a.data, me
    bpy.data.meshes.remove(old)
    if not keep:
        delete(b)
    return a


def delete(ob):
    me = ob.data
    bpy.data.objects.remove(ob)
    if me.users == 0:
        bpy.data.meshes.remove(me)


def copy(ob):
    c = ob.copy()
    c.data = ob.data.copy()
    bpy.context.scene.collection.objects.link(c)
    return c


def mirror_y(ob):
    """New object mirrored across the centreline, with normals kept outward."""
    c = copy(ob)
    c.data.transform(Matrix.Scale(-1, 4, (0, 1, 0)))
    c.data.flip_normals()
    return c


def transform(ob, m):
    ob.data.transform(m)
    return ob


def bevel(ob, width=0.004, seg=2, angle=40):
    md = ob.modifiers.new("bev", "BEVEL")
    md.width, md.segments, md.limit_method, md.angle_limit = width, seg, "ANGLE", math.radians(angle)
    md.use_clamp_overlap = True
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.remove(md)
    old, ob.data = ob.data, me
    bpy.data.meshes.remove(old)
    return ob


def join(objs, name):
    """Merge into one object at the world origin. Material indices are preserved."""
    bm = bmesh.new()
    for ob in objs:
        bm.from_mesh(ob.data)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for ob in objs:
        delete(ob)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def clean(ob, sharp=32):
    """Weld, drop slivers, smooth-shade with hard edges by angle."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5)
    bmesh.ops.dissolve_degenerate(bm, dist=2e-5, edges=bm.edges)
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context="VERTS")
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.set_sharp_from_angle(angle=math.radians(sharp))
    return ob


# ---------------------------------------------------------------- additions for close-up detail
def sweep(profile, points, mat=0, up=(0, 0, 1), closed=False, scale=None):
    """Sweep a closed 2D profile (side, up) along a polyline, keeping its 'up' side towards `up`."""
    ps, U, loops = [Vector(p) for p in points], Vector(up), []
    n = len(ps)
    for i, p in enumerate(ps):
        a = ps[i - 1] if (i or closed) else p
        b = ps[(i + 1) % n] if (i < n - 1 or closed) else p
        t = (b - a).normalized()
        s = U.cross(t)
        s = s.normalized() if s.length > 1e-4 else _frame(t)[0]
        w, q = t.cross(s), scale[i] if scale is not None else 1
        loops.append([p + (s * x + w * z) * q for x, z in profile])
    return loft(loops, mat, name="sweep", closed=closed)


def strap(points, width, thick=.003, mat=8, up=(0, 0, 1)):
    """Flat webbing that follows a polyline."""
    w, t = width / 2, thick / 2
    return sweep([(-w, -t), (w, -t), (w, t), (-w, t)], points, mat, up)


def superbox(center, size, n=5.0, mat=0, rot=None, seg=28):
    """Pillow shape: a superellipsoid, for cushions, packs and rounded housings. Higher n is boxier."""
    e = 2 / n
    f = lambda c: math.copysign(abs(c) ** e, c)
    hx, hy, hz = (s / 2 for s in size)
    rings = seg // 2
    v = [(0, 0, -hz)]
    # sample angles so points crowd towards the rounded edges
    ang = lambda i, m, span: (i / m) * span
    for j in range(1, rings):
        b = -math.pi / 2 + ang(j, rings, math.pi)
        for i in range(seg):
            a = ang(i, seg, math.tau)
            v.append((hx * f(math.cos(b)) * f(math.cos(a)), hy * f(math.cos(b)) * f(math.sin(a)), hz * f(math.sin(b))))
    v.append((0, 0, hz))
    F = [(0, 1 + (i + 1) % seg, 1 + i) for i in range(seg)]
    for j in range(rings - 2):
        for i in range(seg):
            p, q = 1 + j * seg, 1 + (j + 1) * seg
            F.append((p + i, p + (i + 1) % seg, q + (i + 1) % seg, q + i))
    top, p = len(v) - 1, 1 + (rings - 2) * seg
    F += [(top, p + i, p + (i + 1) % seg) for i in range(seg)]
    ob = new_obj("superbox", v, F, mat)
    ob.data.transform(Matrix.Translation(center) @ (rot.to_4x4() if rot else Matrix()))
    return ob


def bolts(points, axis, r=.006, h=.004, mat=7, seg=6):
    """Hex bolt heads at the given points."""
    a = Vector(axis).normalized()
    return [cyl(Vector(p) - a * h * .5, Vector(p) + a * h, r, seg=seg, bev=r * .15, mat=mat) for p in points]


def ring_points(center, axis, r, n, phase=0.0):
    u, w, _ = _frame(axis)
    return [Vector(center) + (u * math.cos(math.tau * i / n + phase) + w * math.sin(math.tau * i / n + phase)) * r for i in range(n)]


def plate(poly, plane, at, thick, bev=.002, mat=0):
    """Flat sheet part with softened edges, centred on `at` along the axis the plane does not contain."""
    ob = prism(poly, plane, at - thick / 2, at + thick / 2, mat)
    return bevel(ob, min(bev, thick * .4), 1, 40) if bev else ob


def arc(p0, p1, bulge, n=10):
    """Points from p0 to p1, displaced sideways by the vector `bulge` along a parabola."""
    a, b, c = Vector(p0), Vector(p1), Vector(bulge)
    return [a.lerp(b, t) + c * (4 * t * (1 - t)) for t in np.linspace(0, 1, n)]


def spline(points, n=24):
    """Smooth curve through the points (Catmull-Rom)."""
    p = [Vector(q) for q in points]
    p = [p[0] * 2 - p[1], *p, p[-1] * 2 - p[-2]]
    out, m = [], len(p) - 3
    for i in range(n):
        s = i / (n - 1) * m
        k = min(int(s), m - 1)
        t = s - k
        a, b, c, d = p[k:k + 4]
        out.append(((b * 2) + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3) * .5)
    return out


def set_mat(ob, mat):
    ob.data.polygons.foreach_set("material_index", [mat] * len(ob.data.polygons))
    return ob


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)
