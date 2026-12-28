# Phase 3 checklist: textures and export

## Files
| File | What it is |
|---|---|
| `export/glb/<aircraft>.glb` | Whole helicopter with 2K textures, for the Three.js viewer |
| `export/fbx/SK_<aircraft>.fbx` | Rig and moving parts, for an Unreal skeletal mesh |
| `export/fbx/SM_<aircraft>.fbx` | Fixed parts as separate meshes, for Unreal static meshes with Nanite |
| `export/textures/<aircraft>/` | The 4K textures. Not in git until the look is approved, because every repaint would add tens of MB for good. The scripts below rebuild them |

Each aircraft has seven texture sets: hull, tail, upper, stores, mechanical, rotors, interior. Each set has base colour, normal, ORM (occlusion, roughness, metallic) and heat mask, plus emissive where there are lights or displays.

## Look (the part only you can judge)
- [ ] `docs/uh60m_textured_hero.jpg` and `docs/ah64e_textured_hero.jpg`: the paint is the right green, not too clean and not too worn
- [ ] Close-ups (`*_textured_nose.jpg`, `*_textured_engine.jpg`): panel lines, rivets and stencils hold up at the closest camera you plan
- [ ] Markings are what you want. They are low-visibility black "UNITED STATES ARMY", and the serials (26714 and 27045) are invented
- [ ] Rocket pods and Hellfires read correctly (`docs/ah64e_textured_stores.jpg`). The pod hides the Hellfires' yellow and brown bands in that image; look at them in `ah64e.glb`

## Files open correctly
- [ ] Drag each `.glb` into any glTF viewer. The helicopter is upright, faces +X, and the windows are see-through
- [ ] Open the `.glb` in Blender (File > Import > glTF 2.0). Parts and bones have the same names as in `shared/helo_spec.json`

## Automated
```
cd blender
python texture.py uh60m                  # about 6 min, plus 1.5 min the first time
python export.py uh60m                   # about 20 s
python check_export.py uh60m             # about 1 min
python texture.py uh60m hull,tail 2048   # quick draft of some sets while adjusting paint
```
- [ ] Run the same for `ah64e`. `check_export.py` ends with `ALL EXPORT CHECKS PASSED`. It checks part and bone names, bone positions and axes, scale, heat values, which bone each part follows, and that every texture is present, full size and in range

## For the Unreal import (Phase 5)
- Normal maps use the OpenGL convention (+Y up). Unreal expects the opposite, so each normal texture needs Flip Green Channel turned on (`bFlipGreenChannel` on `UTexture`, confirmed in the 5.8 API docs).
- ORM and heat mask textures must be imported with sRGB off.
- FBX vertex colours hold each part's heat (R off, G idle, B in flight). Heat shown = part heat x (0.5 + heat mask).

## Known gaps
- The FBX files were read back into Blender and checked there. They have not been opened in Unreal, which is not installed where this was built.
- Texture density on the main hull is 368 px/m (UH-60M) and about 390 px/m (AH-64E). Stencils under about 25 mm tall would not be readable, so the smallest ones are slightly oversized.
- Marking wording and placement are typical of the type, not copied from a specific airframe.
- The `.glb` glass is simple tinted transparency. Unreal gets its own glass material in Phase 5.
- LODs, Nanite settings and rotor blur discs in motion come in Phases 4 and 5.
