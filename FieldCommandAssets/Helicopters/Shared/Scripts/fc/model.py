"""The description of one aircraft: bones, control channels, attachment points, modules, configurations and animation clips.

Frame used everywhere in Blender: right-handed, metres, +X forward, +Y left, +Z up, origin on the ground under the centre of the aircraft.
Unreal gets centimetres with Y negated: (x, y, z) -> (100x, -100y, 100z).
A bone's local +Y is the axis it turns about or slides along, the same rule the Black Hawk and Apache rigs follow.
"""
import math
from collections import OrderedDict

from mathutils import Euler, Matrix, Vector

# Face material index -> material name. Index 0 is the part's own main material.
SLOTS = ["", "interior", "seal", "metal_dark", "lens_red", "lens_green", "lens_white", "metal_bare",
         "webbing", "screen", "yellow", "rubber", "wood", "cushion", "red", "copper"]
MAIN, INTERIOR, SEAL, DARK, RED, GREEN, WHITE, BARE, WEB, SCREEN, YELLOW, RUBBER, WOOD, CUSHION, REDPAINT, COPPER = range(16)


class Model:
    def __init__(self, key, prefix, title):
        self.key, self.prefix, self.title, self.base, self.owner = key, prefix, title, None, key
        self.stance = 0.0                  # nose-up angle on the ground, degrees; parts, bones and sockets are described level
        self.dims, self.bones, self.channels = OrderedDict(), OrderedDict(), OrderedDict()
        self.sockets, self.modules, self.configs, self.clips = OrderedDict(), OrderedDict(), OrderedDict(), OrderedDict()
        self.collision, self.objs, self.sets, self.links = [], [], OrderedDict(), []
        self.bone("Root", None, (0, 0, 0), (1, 0, 0))

    # ---- description
    def dim(self, name, value, source, conf="published"):
        """A dimension in metres and where it comes from. conf: published, derived, or estimate."""
        self.dims[name] = {"value": value, "source": source, "conf": conf}
        return value

    def bone(self, name, parent, head, axis, length=.2):
        assert name not in self.bones, "bone declared twice: " + name
        self.bones[name] = {"parent": parent, "head": tuple(head), "axis": tuple(Vector(axis).normalized()), "length": length}

    def channel(self, name, *drives, lo=None, hi=None, unit="deg"):
        """drives: (bone, 'rot' or 'loc', axis or None for the bone's own axis, gain)."""
        assert name not in self.channels, "channel declared twice: " + name
        self.channels[name] = {"drives": drives, "lo": lo, "hi": hi, "unit": unit}

    def socket(self, name, pos, rot=(0, 0, 0), parent="Root", use=""):
        """Attachment point. rot = (roll, pitch, yaw) in degrees, right-handed about aircraft X, Y, Z. Zero means facing forward."""
        assert name not in self.sockets, "socket declared twice: " + name
        self.sockets[name] = {"pos": tuple(pos), "rot": tuple(rot), "parent": parent, "use": use}

    def module(self, name, socket, use="", kind="static"):
        """A removable part exported on its own. Its pivot is the attachment point `socket`."""
        assert name not in self.modules, "module declared twice: " + name
        self.modules[name] = {"socket": socket, "use": use, "kind": kind}

    def config(self, name, modules, use=""):
        assert name not in self.configs, "config declared twice: " + name
        self.configs[name] = {"modules": list(modules), "use": use}

    def clip(self, name, seconds, fn, loop=False, use=""):
        """fn(t) with t in seconds returns {channel: value}."""
        assert name not in self.clips, "clip declared twice: " + name
        self.clips[name] = {"seconds": seconds, "fn": fn, "loop": loop, "use": use}

    def texset(self, name, size=4096, use="", ao_dist=1.0):
        self.sets[name] = {"size": size, "use": use, "ao": ao_dist, "owner": self.owner}

    def box_collision(self, name, center, size, rot=(0, 0, 0), bone="Root", module=None, use=""):
        self.collision.append({"name": name, "kind": "box", "center": tuple(center), "size": tuple(size), "rot": tuple(rot), "bone": bone, "module": module, "use": use})

    def hull_collision(self, name, points, bone="Root", module=None, use=""):
        self.collision.append({"name": name, "kind": "hull", "points": [tuple(p) for p in points], "bone": bone, "module": module, "use": use})

    # ---- geometry
    def part(self, name, objs, bone="Root", mat="paint", set="hull", module=None, inner=None, lod=3, fx=False, sharp=32):
        """Join pieces into one named part. inner: texture set for the faces using the interior material, split off as <name>_inner.
        lod: last level of detail that still shows the part. fx: rotor blur, exported apart from the solid mesh."""
        from fc import kit
        if isinstance(objs, (list, tuple)):
            flat = []
            for o in objs:
                flat += o if isinstance(o, (list, tuple)) else [o]
        else:
            flat = [objs]
        ob = kit.clean(kit.join(flat, self.prefix + name), sharp)
        todo = [(ob, set)]
        if inner:
            ob2 = kit.copy(ob)
            ob2.name = self.prefix + name + "_inner"
            _keep(ob, lambda i: i != INTERIOR), _keep(ob2, lambda i: i == INTERIOR)
            if ob2.data.polygons:
                todo.append((ob2, inner))
            else:
                kit.delete(ob2)
        for o, s in todo:
            o["owner"] = self.sets[s]["owner"] if s in self.sets else self.key
            o.data.name = o.name
            o["part"], o["bone"], o["main_mat"], o["set"], o["module"], o["lod"], o["fx"] = o.name[len(self.prefix):], bone, mat, s, module or "", lod, fx
            self.objs.append(o)
        return ob

    # ---- maths
    def stance_matrix(self):
        return Matrix.Rotation(math.radians(-self.stance), 4, "Y")

    def level(self, p):
        """A point given in the ground frame, in the level body frame that parts are modelled in (for wheels and skids)."""
        return tuple(self.stance_matrix().inverted() @ Vector(p))

    def socket_matrix(self, name):
        s = self.sockets[name]
        return self.stance_matrix() @ Matrix.Translation(s["pos"]) @ Euler([math.radians(a) for a in s["rot"]], "XYZ").to_matrix().to_4x4()


def _keep(ob, test):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not test(f.material_index)], context="FACES")
    bm.to_mesh(ob.data)
    bm.free()


def ue_loc(v):
    return [round(100 * v[0], 3), round(-100 * v[1], 3), round(100 * v[2], 3)]


def ue_rot(m):
    """Unreal roll, pitch, yaw in degrees for a right-handed Blender rotation matrix (Unreal's Y is ours negated)."""
    r = m.to_3x3()
    x, z = Vector((r[0][0], -r[1][0], r[2][0])), Vector((r[0][2], -r[1][2], r[2][2]))
    y = Vector((-r[0][1], r[1][1], -r[2][1]))
    pitch, yaw = math.degrees(math.atan2(x.z, math.hypot(x.x, x.y))), math.degrees(math.atan2(x.y, x.x))
    sy = Vector((-math.sin(math.radians(yaw)), math.cos(math.radians(yaw)), 0))       # FMatrix::Rotator
    roll = math.degrees(math.atan2(z.dot(sy), y.dot(sy)))
    return [round(a, 3) + 0.0 for a in (roll, pitch, yaw)]
