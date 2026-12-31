# Asset pipeline

Blender 5.2 as a Python module, no GPU. Everything is described in Python and rebuilt by command. Run from this folder.

```
python build.py ch47 [only=cabin] [nouv]          model -> .cache/ch47.blend (rigged, unwrapped)
python texture.py ch47 [cabin,ramp] [1024]        bake occlusion, paint the sets (size overrides the declared one)
python render.py ch47 view1,view2 width=960 samples=24 scheme=OliveDrab|Black|DesertTan config=Name clip=Name@1.5 plain=1
```
`FC_CACHE=/some/dir` keeps your scratch files apart from other workers'. Renders go to `$FC_CACHE/shots/<asset>_<view>.png`. Draft with `plain=1`, 800 to 960 px and 12 to 16 samples. `nouv` saves time while only shapes change.

## Frame
Metres, +X forward, +Y left, +Z up. Shared positions are in `ch47_dims.py` and `lb_dims.py`: respect them, because another module meets you there. The Chinook is described level; a 2.5 degree nose-up stance is applied afterwards, so convert ground contact points with `m.level((x, y, z))`.

## A sub-module (for example ch47_cabin.py)
- `spec(m)`: declare, no geometry.
  - `m.bone(name, parent, head, axis, length)`: the axis is what the bone turns about or slides along. Tree: Root > Fuselage > everything.
  - `m.channel("ramp", ("Ramp_Rear", "rot", None, 1), lo=0, hi=46)`: a named control in degrees, or metres for "loc". `None` = the bone's own axis; a vector = another axis in the body frame. Several drives are allowed.
  - `m.links.append(f)`: `f(arm, m, unit)` runs after posing to keep rams and rods connected; use `rig.aim(arm, bone, target)` and `rig.carried(arm, m, bone, point, unit)`. A ram is two bones (cylinder on the frame, rod on the moving part), each aimed at the other's pivot.
  - `m.texset(name, size, use, ao_dist)`: one material and texture set. `m.socket(name, pos, (roll, pitch, yaw), parent_bone, use)`: attachment point. `m.module(name, socket, use)`: removable part whose pivot is that socket. `m.config(name, [modules], use)`. `m.clip(name, seconds, fn(t) -> {channel: value}, loop, use)`. `m.box_collision(name, center, size, rot, bone, module)`, `m.hull_collision(name, points, ...)`: convex pieces. `m.dim(name, value, source, conf)`.
- `build(m)`: geometry, using `fc.kit` (as `K`) and `fc.shapes`. End each part with `m.part(name, [objects], bone=, mat=, set=, module=, inner=, lod=)`.
  - A part moves rigidly with one bone and uses one texture set. `mat` is what the faces with index 0 are. Other face material indices: `from fc.model import INTERIOR, SEAL, DARK, RED, GREEN, WHITE, BARE, WEB, SCREEN, YELLOW, RUBBER, WOOD, CUSHION, REDPAINT, COPPER`. Main materials: see `PALETTE` in `fc/materials.py` (paint, interior, floor, metal_dark, metal_bare, liner, exhaust, blade, steel, aluminum, plastic, ...). `mat="glass"`, `set="glass"` for panes.
  - `lod`: the last level that still shows the part (3 = always, 0 = close-up only for bolts and wiring).
  - `ob["uv_scale"] = 2` on the returned object gives a part twice the texels (instrument faces, placards).
- `paint(c)`: panel lines, rivets, placards, dirt that belongs to this area. `late(c)`: after the general weathering. Selections: `c.at("Wall*", "Floor", mat="floor", where=lambda P, N: P[:, 0] > 1)` returns texel indices; `c.P`, `c.N` are position and normal in metres **in the ground frame** (stance included). Then `c.plane(i, "x", [values], rivets=.04)`, `c.outline(i, [(x, z)...], view="side"|"top")`, `c.cells`, `c.text(i, ["LINE"], (x, z), height, view="left"|"right"|"aft"|"fwd"|"top" or (origin, right, up), colour=)`, `c.image(i, rgba_or_mask_array, at, size, view, glow=)`, `c.blend(i, colour, alpha, rough, metal)`, `c.soot`, `c.footwear(i, [(x, y)...])`, `c.h[i]` height in metres for the normal map. Colours: `lin("rrggbb")`, or "PAINT"/"MARK" for paint and marking colour. Wear, dust, grease in corners and edge chipping are automatic by material.
- `VIEWS = {name: (camera, target, lens mm, ortho width or None, {"pose": {...}, "ground": False, "hide": ["Hull"], "config": name, "exposure": .8})}`.

## kit
`box(center, size, bev, mat, rot, seg)`, `cyl(p0, p1, r, r1, seg, bev, mat)`, `pipe(points, r, seg, mat)`, `lathe(profile [(radius, height)], origin, axis, seg, mat)`, `loft(loops, mat, cap, closed)`, `prism(poly, "xz"|"xy"|"yz", lo, hi, mat)`, `plate(poly, plane, at, thick, bev, mat)`, `sweep(profile, points, mat, up, closed, scale)`, `strap(points, width, thick, mat, up)`, `superbox(center, size, n, mat, rot)` for cushions and packs, `ellipsoid`, `bolts(points, axis, r, h)`, `ring_points`, `spline(points, n)`, `arc`, `round_poly(points, r)`, `offset_poly`, `section(...)`, `airfoil`, `pchip(xs, ys, x)`, `boolean(a, b, "DIFFERENCE"|"UNION"|"INTERSECT", keep)`, `mirror_y(ob)` (returns a mirrored copy or mirrors in place: read it), `copy`, `transform(ob, matrix)`, `bevel`, `set_mat`, `join`. Pass `mat=` indices for faces; booleans keep the cutter's face material on the cut.

## Quality bar
The player walks right up to this. Real thickness on edges, bevels that catch light, real fasteners and hinges, brackets that reach what they hold, cables that end somewhere, no floating parts, no two surfaces in one plane (z-fighting), no visibly repeated copy-paste. Spend triangles on silhouettes and on what is near the eye; paint what is flatter than about 3 mm. Look at your own renders critically, compare with the reference photos, and fix what looks wrong, several times.
