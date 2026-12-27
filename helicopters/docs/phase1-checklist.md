# Phase 1 checklist: UH-60M in Blender

Open `export/blend/uh60m.blend` in Blender 5.2 or later. Optional parts (stub wings and pylons) and the rotor blur discs are hidden; turn them on in the outliner.

## Look (the part only you can judge)
- [ ] `docs/uh60m_hero.jpg` reads as a UH-60M at first glance: nose, cabin, engines, tail
- [ ] Window shapes, sliding door and cockpit door are where you expect
- [ ] Rotor head (`docs/uh60m_linkage.jpg`) has enough detail for the closest camera you plan
- [ ] Paint is a plain placeholder. Rivets, fine panel lines, decals and wear come in Phase 3

## Moving parts
- [ ] Select `uh60_rig`, enter Pose Mode, set the transform orientation to Local, and rotate a bone about Y. Every bone except `swashplate_fixed` works this way (cabin doors slide along Y)
- [ ] Cabin doors slide aft and take their glass with them
- [ ] `docs/uh60m_moving.jpg` shows doors open, stabilator down, blades coned and pitched

## Automated
```
cd blender
pip install bpy==5.2.6 pillow            # needs Python 3.13
python build.py uh60m                    # about 40 s; writes ../export/blend/uh60m.blend
python check_build.py ../export/blend/uh60m.blend
python render.py ../export/blend/uh60m.blend some_folder hero,moving 1440 72
```
- [ ] `check_build.py` ends with `ALL CHECKS PASSED`. It compares names, bones, weights, sizes, motion directions, linkage, lights and UVs with the spec, and does a trial glTF and FBX export

With an installed Blender instead of the pip module: `blender -b -P build.py -- uh60m`. That route has not been tested.

## Known gaps
- Shape comes from a NASA UH-60A drawing (CR-166309) plus published dimensions. The UH-60M differences modelled are the wide-chord blades with swept, drooped tips and the boxy exhaust suppressors. Suppressor shape, antenna positions, seats and small fittings are from general knowledge, not a drawing.
- About 303,000 triangles with no LODs yet. LODs and Nanite settings are Phase 5.
- Hull texture density is 376 px/m on a 4K sheet (2.7 mm per texel). Other exterior sheets are 400 px/m or more. Splitting the hull over two sheets would sharpen it, at the cost of one more material.
- Each part follows one bone, so the main shock strut slides rather than bending, and the lag dampers do not stretch when a blade lags.
- Window glass is a render-only shader. Phase 3 replaces it with one that exports.
