"""Building blocks of the cargo set: items that remember where they are, loads made of items, webbing, cords, nets, chain and slings.

An Item is one mesh plus *regions*: boxes in the item's own frame that tell cargo_paint what the surface is (look, seed, parameters, decals).
Placing an item in several loads copies its mesh; every face carries an id (`fid`), and faces with the same id share texels. The first
placement in build order owns them; later copies get the same UVs moved one whole tile to the right, which samples the same texels
and keeps them out of the bakes. That is what lets the four loads of a resource use one 4096 set at a useful texel density.
"""
import json
import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

from fc import kit as K, uv

V = Vector
T = Matrix.Translation
_next, _classes = [1], {}


def R(deg, axis="Z"):
    return Matrix.Rotation(math.radians(deg), 4, axis)


def reset():
    _next[0] = 1
    _classes.clear(), LIB.clear()


def fids(cls, n):
    """First id of a class of n faces that all its users share. Second value: True the first time (the user that owns the texels)."""
    new = cls not in _classes
    if new:
        _classes[cls] = _next[0]
        _next[0] += n
    return _classes[cls], new


def tag(ob, ids=None):
    """Give every face its id."""
    n = len(ob.data.polygons)
    if ids is None:
        ids = np.arange(_next[0], _next[0] + n)
        _next[0] += n
    a = ob.data.attributes.get("fid") or ob.data.attributes.new("fid", "INT", "FACE")
    a.data.foreach_set("value", np.asarray(ids, np.int32))
    return ob


def verts(ob):
    a = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def set_verts(ob, a):
    ob.data.vertices.foreach_set("co", np.asarray(a, float).ravel())
    ob.data.update()


def jitter(ob, amp, scale=4.0, seed=0, flat=None):
    """Smooth random dents. flat: per-axis weights."""
    a, w = verts(ob), V(flat or (1, 1, 1))
    for i, p in enumerate(a):
        d = noise.noise_vector(V(p) * scale + V((seed * 3.7, seed * 1.3, -seed * 2.1)))
        a[i] += [d.x * w.x * amp, d.y * w.y * amp, d.z * w.z * amp]
    set_verts(ob, a)
    return ob


def region(look, lo, hi, m=None, seed=0, decals=(), **p):
    return {"look": look, "m": [list(r) for r in (m or Matrix())], "lo": [float(x) for x in lo], "hi": [float(x) for x in hi], "seed": int(seed), "p": p, "decals": list(decals)}


def text(lines, o, r, u, h, c="141413", a=.9, **k):
    """Stencil text centred on o; r and u are the directions of 'right' and 'up' on the surface; h is the letter height."""
    return {"t": "text", "lines": [lines] if isinstance(lines, str) else list(lines), "o": list(o), "r": list(r), "u": list(u), "h": h, "c": c, "a": a, **k}


def label(name, o, r, u, w, h, **k):
    """A printed label drawn by cargo_paint.LABELS[name]."""
    return {"t": "label", "name": name, "o": list(o), "r": list(r), "u": list(u), "w": w, "h": h, **k}


class Item:
    def __init__(self, objs, main="metal_dark", look="plain", set="cargo_a", seed=0, decals=(), scale=1.0, regions=None, ids=None, lod=3, fixed=False, **p):
        objs = [o for x in (objs if isinstance(objs, (list, tuple)) else [objs]) for o in (x if isinstance(x, (list, tuple)) else [x])]
        self.ob = K.join(objs, "item") if len(objs) != 1 else objs[0]
        bpy.context.scene.collection.objects.unlink(self.ob)
        if not self.ob.data.attributes.get("fid"):
            tag(self.ob, ids)
        self.main, self.set, self.scale, self.lod, self.fixed = main, set, scale, lod, fixed
        a = verts(self.ob)
        self.regions = regions if regions is not None else [region(look, a.min(0), a.max(0), None, seed, decals, **p)]

    @property
    def size(self):
        a = verts(self.ob)
        return a.min(0), a.max(0)


def merge(pairs, **kw):
    """One item from [(item, matrix), ...] with the regions of all of them."""
    first, obs, reg = pairs[0][0], [], []
    for it, m in pairs:
        c = K.copy(it.ob)
        c.data.transform(m)
        if m.determinant() < 0:
            c.data.flip_normals()
        obs.append(c)
        reg += moved(it.regions, m)
    return Item(obs, kw.pop("main", first.main), set=kw.pop("set", first.set), scale=kw.pop("scale", first.scale), regions=reg, **kw)


def moved(regions, m):
    return [{**r, "m": [list(x) for x in (m @ Matrix(r["m"]))]} for r in regions]


LIB = {}


def lib(key, fn, *a, **k):
    """Items that several loads use are built once."""
    if key not in LIB:
        LIB[key] = fn(*a, **k)
    return LIB[key]


def tris_of(ob, m=None):
    me = ob.data
    me.calc_loop_triangles()
    t = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", t)
    a = verts(ob)
    if m is not None:
        a = a @ np.array(m.to_3x3()).T + np.array(m.translation)
    return a[t].reshape(-1, 3, 3)


class Load:
    """Items placed around a pivot at the bottom centre."""

    def __init__(self, name):
        self.name, self.placed, self._tri = name, [], None

    def put(self, item, m=None):
        if m is None:
            m = Matrix()
        if not isinstance(m, Matrix):
            m = T(m)
        self.placed.append((item, m))
        self._tri = None
        return self

    def tri(self, zmin=None, only=None):
        """Triangles of everything placed so far."""
        t = np.concatenate([tris_of(i.ob, m) for i, m in self.placed if only is None or only(i, m)])
        return t if zmin is None else t[t[:, :, 2].max(1) > zmin]

    def bounds(self):
        t = self.tri().reshape(-1, 3)
        return t.min(0), t.max(0)

    def finish(self, m, socket, cull=True, ground=True):
        """Drop faces nobody can see, group by material and hand the parts to the model."""
        obs = []
        for it, mat in self.placed:
            c = K.copy(it.ob)
            c.data.transform(mat)
            if mat.determinant() < 0:
                c.data.flip_normals()
            obs.append(c)
        if cull:
            hide(obs, [it.fixed for it, _ in self.placed], ground)
        s, groups = m.socket_matrix(socket), {}
        for (it, mat), c in zip(self.placed, obs):
            if not c.data.polygons:
                K.delete(c)
                continue
            c.data.transform(s)
            g = groups.setdefault((it.set, it.main, it.scale, it.lod), ([], []))
            g[0].append(c)
            g[1].extend(moved(it.regions, s @ mat))
        n = 0
        for (st, main, scale, lod), (os_, reg) in groups.items():
            nm = f"{self.name}_{main}" + (f"_x{scale:g}".replace(".", "") if scale != 1 else "") + (f"_L{lod}" if lod != 3 else "") + ("" if st != "cargo_equip" else "_rig")
            ob = m.part(nm, os_, mat=main, set=st, module=self.name, lod=lod, sharp=38)
            ob["uv_scale"], ob["regions"] = scale, json.dumps(reg)
            n += K.tris(ob)
        return n


_DIRS = [V((math.sin(b) * math.cos(a), math.sin(b) * math.sin(a), math.cos(b))) for b, k in ((.12, 1), (.75, 5), (1.2, 9), (1.45, 9)) for a in np.linspace(0, math.tau, k, endpoint=False) + b]


def hide(obs, fixed, ground):
    """Delete faces from which no sight line leaves the load."""
    vs, fs, n = [], [], 0
    for o in obs:
        a = verts(o)
        vs += [tuple(p) for p in a]
        fs += [tuple(n + i for i in p.vertices) for p in o.data.polygons]
        n += len(a)
    if ground:
        g = 30
        vs += [(-g, -g, -.0015), (g, -g, -.0015), (g, g, -.0015), (-g, g, -.0015)]
        fs.append((n, n + 1, n + 2, n + 3))
    tree = BVHTree.FromPolygons(vs, fs)
    for o, keep in zip(obs, fixed):
        if keep:
            continue
        dead = []
        for p in o.data.polygons:
            nrm, c = p.normal, p.center
            u, w, _ = K._frame(nrm)
            pts = [c] + [c.lerp(o.data.vertices[i].co, .82) for i in p.vertices]
            if len(p.vertices) > 4 or p.area > .05:
                pts += [c.lerp(o.data.vertices[i].co, k) for i in p.vertices for k in (.25, .55, .95)]
            if len(p.vertices) == 4 and p.area > .02:
                q = [o.data.vertices[i].co for i in p.vertices]
                pts += [q[i].lerp(q[(i + 1) % 4], .5).lerp(c, .12) for i in range(4)] + [c.lerp(x, .45) for x in q]
            if not any(tree.ray_cast(x + nrm * .0012, u * d.x + w * d.y + nrm * d.z, 8)[0] is None for x in pts for d in _DIRS):
                dead.append(p.index)
        if dead:
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.faces[i] for i in dead], context="FACES")
            bm.to_mesh(o.data)
            bm.free()


def share_uvs():
    """Wrap fc.uv.unwrap for this process: unwrap one copy of every face, then give its UVs to the others, one tile to the right."""
    plain = uv.unwrap

    def unwrap(objs, only=None):
        own, temps = {}, []
        for o in objs:
            ids = np.empty(len(o.data.polygons), np.int32)
            o.data.attributes["fid"].data.foreach_get("value", ids)
            mine = []
            for i, f in enumerate(ids.tolist()):
                if (o["set"], f) not in own:
                    own[o["set"], f] = None
                    mine.append(i)
            o["_mine"] = mine
            if mine:
                c = K.copy(o)
                keep = set(mine)
                bm = bmesh.new()
                bm.from_mesh(c.data)
                bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context="FACES")
                bm.to_mesh(c.data)
                bm.free()
                temps.append(c)
        plain(temps, only)
        for c in temps:
            u = np.empty(len(c.data.loops) * 2)
            c.data.uv_layers[0].data.foreach_get("uv", u)
            u = u.reshape(-1, 2)
            a = c.data.attributes["fid"].data
            for p in c.data.polygons:
                own[c["set"], a[p.index].value] = u[p.loop_start:p.loop_start + p.loop_total].copy()
            K.delete(c)
        for o in objs:
            while o.data.uv_layers:
                o.data.uv_layers.remove(o.data.uv_layers[0])
            lay = o.data.uv_layers.new(name="UVMap")
            out, mine, a = np.zeros((len(o.data.loops), 2)), set(o["_mine"]), o.data.attributes["fid"].data
            for p in o.data.polygons:
                w = own[o["set"], a[p.index].value]
                k = min(len(w), p.loop_total)
                out[p.loop_start:p.loop_start + k] = w[:k] + (0 if p.index in mine else 1, 0)
            lay.data.foreach_set("uv", out.ravel())
            del o["_mine"]
            o.data.attributes.remove(o.data.attributes["fid"])

    uv.unwrap = unwrap


# ---------------------------------------------------------------- taut webbing round a load
_AX = {"x": (0, 1, 2), "y": (1, 0, 2), "z": (2, 0, 1)}


def hull2(p):
    p = np.unique(np.round(p, 5), axis=0)
    p = p[np.lexsort((p[:, 1], p[:, 0]))]
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    out = []
    for seq in (p, p[::-1]):
        h = []
        for q in seq:
            while len(h) > 1 and cross(h[-2], h[-1], q) <= 1e-9:
                h.pop()
            h.append(q)
        out += h[:-1]
    return np.array(out)


def slab(tri, axis, v, half):
    """2D points where a band of the given half width touches the triangles."""
    k, a, b = _AX[axis]
    pts = [tri.reshape(-1, 3)[np.abs(tri.reshape(-1, 3)[:, k] - v) <= half][:, (a, b)]]
    for w in (v - half, v, v + half):
        for e in ((0, 1), (1, 2), (2, 0)):
            p, q = tri[:, e[0]], tri[:, e[1]]
            dp, dq = p[:, k] - w, q[:, k] - w
            c = dp * dq < 0
            t = (dp[c] / (dp[c] - dq[c]))[:, None]
            pts.append((p[c] + (q[c] - p[c]) * t)[:, (a, b)])
    return np.concatenate(pts)


def loop_round(tri, axis, v, half, off, step=30, tol=.002):
    """Taut closed line round the cross-section: [(point, outward normal), ...], `off` clear of the hull everywhere."""
    h = hull2(slab(tri, axis, v, half))
    # drop hull corners that hardly bend the line, so near-round loads do not explode into slivers
    keep = True
    while keep and len(h) > 8:
        d = [abs(np.cross(np.append(h[(i + 1) % len(h)] - h[i - 1], 0), np.append(h[i] - h[i - 1], 0))[2]) / (np.linalg.norm(h[(i + 1) % len(h)] - h[i - 1]) + 1e-9) for i in range(len(h))]
        i = int(np.argmin(d))
        keep = d[i] < tol * .5
        if keep:
            h = np.delete(h, i, 0)
    out, n = [], len(h)
    k, a, b = _AX[axis]
    def put(p, w):
        q = [0, 0, 0]
        q[k], q[a], q[b] = v, p[0], p[1]
        nn = [0, 0, 0]
        nn[a], nn[b] = w
        out.append((V(q), V(nn)))
    ang = [math.atan2(-(h[(i + 1) % n] - h[i])[0], (h[(i + 1) % n] - h[i])[1]) for i in range(n)]
    for i in range(n):
        a0, a1 = ang[i - 1], ang[i]
        d = (a1 - a0) % math.tau
        m = max(1, math.ceil(math.degrees(d) / step))
        for j in range(m + 1):
            t = a0 + d * j / m
            w = (math.cos(t), math.sin(t))
            put(h[i] + off * np.array(w), w)
    return out


STRAP_LONG, STRAP_SHORT = 14, 8


BENDS = (.075, .040, .020, .009, .004)                           # length classes of the short pieces round a corner


def ribbon(pn, axis, width, thick, cls, closed=True, mat=0, look="strap", step=.16, **p):
    """Flat band through (point, normal) pairs, cut into pieces that share texels. axis: direction across the band."""
    ax = V(axis).normalized()
    seq = []
    n = len(pn)
    for i in range(n if closed else n - 1):
        (a, na), (b, nb) = pn[i], pn[(i + 1) % n]
        k = max(1, round((b - a).length / step))
        seq += [(a.lerp(b, j / k), na.lerp(nb, j / k).normalized()) for j in range(k)]
    if not closed:
        seq.append(pn[-1])
    if sum((seq[i + 1][0] - seq[i][0]).cross(ax).dot(seq[i][1]) for i in range(len(seq) - 1)) < 0:
        ax = -ax                                           # always the same handedness, or the shared texels land turned by 90 degrees on every other strap
    w, t = ax * width / 2, thick / 2
    vs = [q for c, nn in seq for q in (c - w - nn * t, c + w - nn * t, c + w + nn * t, c - w + nn * t)]
    m = len(seq)
    fs, ids, reg = [], [], []
    total = STRAP_LONG + STRAP_SHORT * len(BENDS)
    base, new = fids(cls, total * 4 + 2)
    cnt = [0] * (len(BENDS) + 1)
    for i in range(m if closed else m - 1):
        j = (i + 1) % m
        d = seq[j][0] - seq[i][0]
        s = sum(d.length < b for b in BENDS)                 # pieces only share texels with pieces of about their own length
        per = STRAP_SHORT if s else STRAP_LONG
        c = cnt[s]
        cnt[s] += 1
        for f in range(4):
            fs.append((i * 4 + f, i * 4 + (f + 1) % 4, j * 4 + (f + 1) % 4, j * 4 + f))
            ids.append(base + ((STRAP_LONG + (s - 1) * STRAP_SHORT if s else 0) + c % per) * 4 + f)
        if d.length > 1e-5:                                # any copy may turn out to own the texels, so each piece says which way the webbing runs
            nn = ((seq[i][1] + seq[j][1]) - d.normalized() * d.normalized().dot(seq[i][1] + seq[j][1])).normalized()
            yy = (ax - d.normalized() * d.normalized().dot(ax)).normalized()
            mm = Matrix((d.normalized(), yy, nn)).transposed().to_4x4()
            mm.translation = seq[i][0]
            reg.append(region(look, (0, -width / 2, -thick), (d.length, width / 2, thick), mm, c % per, s0=float(c % per * step), w=width, **p))
    if not closed:
        fs += [(0, 1, 2, 3), ((m - 1) * 4 + 3, (m - 1) * 4 + 2, (m - 1) * 4 + 1, (m - 1) * 4)]
        ids += [base + total * 4, base + total * 4 + 1]
    me = bpy.data.meshes.new("ribbon")
    me.from_pydata(vs, [], fs)
    ob = bpy.data.objects.new("ribbon", me)
    bpy.context.scene.collection.objects.link(ob)
    fix(ob), tag(ob, ids), K.set_mat(ob, mat)
    ob.data.polygons.foreach_set("use_smooth", [True] * len(fs))
    return ob, reg


def fix(ob):
    """Outward normals without disturbing the order of faces."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


# ---------------------------------------------------------------- cords, knots, chain
CORD_LONG, CORD_SHORT, KNOTS, CORD_STEP = 24, 14, 10, .30


def simplify(pts, tol):
    """Ramer-Douglas-Peucker; returns the kept indices."""
    pts = np.asarray(pts)
    keep, todo = {0, len(pts) - 1}, [(0, len(pts) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        d = pts[b] - pts[a]
        L = np.linalg.norm(d) + 1e-9
        q = pts[a + 1:b] - pts[a]
        t = np.clip(q @ d / L / L, 0, 1)
        e = np.linalg.norm(q - t[:, None] * d, axis=1)
        i = int(np.argmax(e))
        if e[i] > tol:
            keep.add(a + 1 + i)
            todo += [(a, a + 1 + i), (a + 1 + i, b)]
    return sorted(keep)


def cord(points, r, cls="cord", seg=5, mat=0, look="cord", closed=False, step=.24, **p):
    """Rope along a polyline, open tube with closed ends; pieces share texels."""
    ps = []
    pts = [V(q) for q in points]
    pairs = list(zip(pts, pts[1:] + ([pts[0]] if closed else [])))[:len(pts) if closed else len(pts) - 1]
    for a, b in pairs:
        k = max(1, math.ceil((b - a).length / step - .25))
        ps += [a.lerp(b, j / k) for j in range(k)]
    if not closed:
        ps.append(pts[-1])
    n = len(ps)
    vs, prev = [], None
    for i, q in enumerate(ps):
        a, b = ps[i - 1] if (i or closed) else None, ps[(i + 1) % n] if (i < n - 1 or closed) else None
        d0 = (q - a).normalized() if a is not None else (b - q).normalized()
        d1 = (b - q).normalized() if b is not None else d0
        t = (d0 + d1)
        t = t.normalized() if t.length > 1e-6 else d0
        u = (prev - t * prev.dot(t)).normalized() if prev is not None else K._frame(t)[0]
        prev = u
        w = t.cross(u)
        vs += [q + (u * math.cos(c) + w * math.sin(c)) * r for c in np.linspace(0, math.tau, seg, endpoint=False)]
    base, _ = fids(f"{cls}{seg}", (CORD_LONG + CORD_SHORT) * seg + 2)
    fs, ids, reg, cnt = [], [], [], [0, 0]
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        d = ps[j] - ps[i]
        s = 0 if d.length > .09 else 1
        per = (CORD_LONG, CORD_SHORT)[s]
        c = cnt[s]
        cnt[s] += 1
        for f in range(seg):
            fs.append((i * seg + f, i * seg + (f + 1) % seg, j * seg + (f + 1) % seg, j * seg + f))
            ids.append(base + (s * CORD_LONG + c % per) * seg + f)
        if c < per and d.length > 1e-5:
            u, w, a = K._frame(d)
            mm = Matrix((a, u, w)).transposed().to_4x4()
            mm.translation = ps[i]
            reg.append(region(look, (0, -r, -r), (d.length, r, r), mm, c, r=r, s0=float(sum((ps[q + 1] - ps[q]).length for q in range(max(0, i - 3), i))), **p))
    if not closed:
        fs += [tuple(range(seg)), tuple(range((n - 1) * seg, n * seg))[::-1]]
        ids += [base + (CORD_LONG + CORD_SHORT) * seg, base + (CORD_LONG + CORD_SHORT) * seg + 1]
    me = bpy.data.meshes.new("cord")
    me.from_pydata(vs, [], fs)
    ob = bpy.data.objects.new("cord", me)
    bpy.context.scene.collection.objects.link(ob)
    fix(ob), tag(ob, ids), K.set_mat(ob, mat)
    ob.data.polygons.foreach_set("use_smooth", [True] * len(fs))
    return ob, reg


def blob(p, d0, d1, r, k, cls="knot", mat=0):
    """Knot: a rounded lump with a lashing across it, squashed onto the crossing of cords running along d0 and d1."""
    d0, d1 = V(d0).normalized(), V(d1).normalized()
    n = d0.cross(d1)
    n = n.normalized() if n.length > .05 else K._frame(d0)[0]
    e = n.cross(d0)
    kk = k % KNOTS
    rings = [(-1.5, .56), (-.1, 1.05), (1.5, .56)]        # the ends sit inside the cord, so they stay open
    seg = 5
    vs = []
    for x, q in rings:
        for a in np.linspace(0, math.tau, seg, endpoint=False) + kk * .5:
            x2 = x * (1 + .12 * math.sin(kk * 2.1 + a))
            vs.append(V(p) + d0 * x2 * r + (e * math.cos(a) * 1.12 + n * math.sin(a) * .95) * q * r * (1 + .12 * math.cos(a * 2 + kk)))
    fs = [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) * seg + (j + 1) % seg, (i + 1) * seg + j) for i in range(2) for j in range(seg)]
    base, _ = fids(cls, KNOTS * len(fs))
    me = bpy.data.meshes.new("knot")
    me.from_pydata(vs, [], fs)
    ob = bpy.data.objects.new("knot", me)
    bpy.context.scene.collection.objects.link(ob)
    fix(ob), tag(ob, [base + kk * len(fs) + i for i in range(len(fs))]), K.set_mat(ob, mat)
    ob.data.polygons.foreach_set("use_smooth", [True] * len(fs))
    reg = []
    if k < KNOTS:
        mm = Matrix((d0, e, n)).transposed().to_4x4()
        mm.translation = V(p)
        reg = [region("knot", (-1.5 * r,) * 3, (1.5 * r,) * 3, mm, kk, r=r)]
    return ob, reg


def link(m, length, width, r, seg=(10, 5), mat=0):
    """One oval chain link, long axis X, lying in XY."""
    a, b = length / 2 - width / 2, width / 2 - r
    path = [(a + b * math.cos(t), b * math.sin(t), 0) for t in np.linspace(-math.pi / 2, math.pi / 2, seg[0] // 2)]
    path += [(-x, -y, 0) for x, y, _ in path]
    ob = K.sweep([(math.cos(q) * r, math.sin(q) * r) for q in np.linspace(0, math.tau, seg[1], endpoint=False)], path, mat, (0, 0, 1), closed=True)
    return K.transform(ob, m)


def chain(p0, p1, length=.052, width=.036, r=.0052, cls="chain", unique=8, sag=0.0, seg=(10, 5), mat=0, roll=0):
    """Chain between two points; alternate links stand on edge. Returns (objects, regions)."""
    p0, p1 = V(p0), V(p1)
    pitch = length - 2 * r
    L = (p1 - p0).length
    n = max(1, round(L / pitch))
    pts = K.arc(p0, p1, (0, 0, -sag), n + 1) if sag else [p0.lerp(p1, i / n) for i in range(n + 1)]
    obs, reg = [], []
    for i in range(n):
        d = pts[i + 1] - pts[i]
        u, w, a = K._frame(d)
        q = math.radians(roll + (90 if i % 2 else 0) + 4 * math.sin(i * 2.3))
        y, z = u * math.cos(q) + w * math.sin(q), w * math.cos(q) - u * math.sin(q)
        m = Matrix((a, y, z)).transposed().to_4x4()
        m.translation = (pts[i] + pts[i + 1]) / 2
        ob = link(m, d.length + 2 * r, width, r, seg, mat)
        nf = len(ob.data.polygons)
        base, _ = fids(f"{cls}{r}{seg}", unique * nf)
        tag(ob, [base + (i % unique) * nf + j for j in range(nf)])
        if i < unique:
            reg.append(region("chain", (-length, -width, -width), (length, width, width), m, i))
        obs.append(ob)
    return obs, reg


# ---------------------------------------------------------------- nets
class Hull:
    """Convex envelope of a load."""

    def __init__(self, tri, grow=0.0):
        p = np.unique(np.round(tri.reshape(-1, 3), 4), axis=0)
        bm = bmesh.new()
        for q in p:
            bm.verts.new(q)
        r = bmesh.ops.convex_hull(bm, input=bm.verts)
        bmesh.ops.delete(bm, geom=list({g for g in r["geom_interior"] + r["geom_unused"] if isinstance(g, bmesh.types.BMVert)}), context="VERTS")
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        self.points = np.array([v.co for v in bm.verts])
        pl = {}
        for f in bm.faces:
            if f.calc_area() > 1e-7:
                key = tuple(np.round(f.normal, 2))
                d = max(f.normal.dot(v.co) for v in f.verts)
                if key not in pl or pl[key][1] < d:
                    pl[key] = (np.array(f.normal), d)
        bm.free()
        self.n = np.array([a for a, _ in pl.values()])
        self.d = np.array([max(b, float((self.points @ a).max())) for a, b in pl.values()]) + grow

    def push(self, x):
        """Move points that are inside straight out through the nearest face."""
        s = x @ self.n.T - self.d
        k = np.argmax(s, 1)
        inside = s[np.arange(len(x)), k] < 0
        x[inside] -= s[inside, k[inside]][:, None] * self.n[k[inside]]
        return inside


def relax(x, edges, rest, hull, pins, steps, pull=(0, 0, 0), stiff=1.0, floor=None, friction=.35, on_step=None):
    """Settle a net of inextensible cords: position-based dynamics with edges solved in independent groups."""
    prev = x.copy()
    inv = np.ones(len(x))
    inv[list(pins)] = 0
    g = np.array(pull, float)
    for s in range(steps):
        if on_step:
            on_step(s, x)
        v = (x - prev) * .96
        prev = x.copy()
        x += (v + g) * inv[:, None]
        for _ in range(6):
            for e, L in zip(edges, rest):
                a, b = e[:, 0], e[:, 1]
                d = x[b] - x[a]
                ln = np.linalg.norm(d, axis=1)
                w = inv[a] + inv[b]
                c = np.where((ln > L) & (w > 0), (ln - L) / np.maximum(w, 1) / np.maximum(ln, 1e-9), 0)[:, None] * stiff * d
                x[a] += c * inv[a][:, None]
                x[b] -= c * inv[b][:, None]
            if hull is not None:
                y = x.copy()
                t = hull.push(y)
                m = t & (inv > 0)
                x[m] = y[m]
            if floor is not None:
                low = x[:, 2] < floor
                x[low, 2] = floor
        if hull is not None:
            m = t & (inv > 0)
            prev[m] += (x[m] - prev[m]) * friction
    return x


def grid(nx, ny, sx, sy):
    """Node positions of a flat net and its cords' edges in four independent groups."""
    X, Y = np.meshgrid(np.linspace(-sx / 2, sx / 2, nx), np.linspace(-sy / 2, sy / 2, ny), indexing="ij")
    x = np.stack([X.ravel(), Y.ravel(), np.zeros(nx * ny)], 1)
    idx = np.arange(nx * ny).reshape(nx, ny)
    E = []
    for a, b in ((idx[:-1], idx[1:]), (idx[:, :-1], idx[:, 1:])):
        ax = 0 if a.shape[0] == nx - 1 and a.shape[1] == ny else 1
        for par in (0, 1):
            s = np.take(a, np.arange(par, a.shape[ax], 2), ax), np.take(b, np.arange(par, b.shape[ax], 2), ax)
            E.append(np.stack([s[0].ravel(), s[1].ravel()], 1))
    return x, idx, E, [np.linalg.norm(x[e[:, 1]] - x[e[:, 0]], axis=1) for e in E]


def net_mesh(x, idx, sub, hull, r, border, tol=.004, knots=True, skip=None, cls="cord"):
    """Cords and knots from settled nodes. Between nodes a cord that would cut a corner of the load is bent round it."""
    obs, reg = [], []
    nx, ny = idx.shape
    P = x[idx]
    fine = None
    if hull is not None:
        import copy as _c
        fine = _c.copy(hull)
        fine.d = hull.d + tol * .6                                 # room for what simplify() straightens

    def run(pts, rad, c):
        n = 8
        q = np.concatenate([pts[:-1, None] + (pts[1:, None] - pts[:-1, None]) * np.linspace(0, 1, n, endpoint=False)[None, :, None], ], 0).reshape(-1, 3)
        q = np.vstack([q, pts[-1]])
        if fine is not None:
            fine.push(q)
            for _ in range(5):                                     # close in on the edge wherever the stretch between two points still dips into the load
                mid = (q[1:] + q[:-1]) / 2
                was = mid.copy()
                fine.push(mid)
                at = np.flatnonzero(np.linalg.norm(mid - was, axis=1) > .0012)
                if not len(at):
                    break
                q = np.insert(q, at + 1, mid[at], axis=0)
        k = simplify(q, tol)
        o, g = cord(q[k], rad, cls, 4 if rad < border else 5, mat=0, step=CORD_STEP)
        obs.append(o), reg.extend(g)

    for i in range(0, nx, sub):
        b = i in (0, nx - 1)
        run(P[i], border if b else r, b)
    for j in range(0, ny, sub):
        b = j in (0, ny - 1)
        run(P[:, j], border if b else r, b)
    if knots:
        k = 0
        for i in range(0, nx, sub):
            for j in range(0, ny, sub):
                p = P[i, j]
                a = P[min(i + 1, nx - 1), j] - P[max(i - 1, 0), j]
                c = P[i, min(j + 1, ny - 1)] - P[i, max(j - 1, 0)]
                b = i in (0, nx - 1) or j in (0, ny - 1)
                o, g = blob(p, a, c, (border if b else r) * 1.55, k)
                k += 1
                obs.append(o), reg.extend(g)
    return obs, reg
