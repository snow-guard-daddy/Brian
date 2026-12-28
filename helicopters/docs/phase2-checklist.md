# Phase 2 checklist: AH-64E in Blender

Open `export/blend/ah64e.blend` in Blender 5.2 or later. The radar dome, Hellfire launchers and rocket pods are shown by default. The `ah64_air_data_sensor` fitted without the radar and the rotor blur discs are hidden; turn them on in the outliner.

## Look (the part only you can judge)
- [ ] `docs/ah64e_hero.jpg` reads as an AH-64E at first glance: stepped canopy, nose turrets, side bays, engines, radar dome
- [ ] Nose sensors (`docs/ah64e_nose.jpg`): the targeting turret below, the pilot's night-vision turret above
- [ ] Rotor head (`docs/ah64e_linkage.jpg`) and tail rotor (`docs/ah64e_tail.jpg`) have enough detail for the closest camera you plan
- [ ] The default load is what you want: rocket pods outboard, Hellfires inboard
- [ ] Paint is a plain placeholder. Rivets, fine panel lines, decals and wear come in Phase 3

## Moving parts
- [ ] Select `ah64_rig`, enter Pose Mode, set the transform orientation to Local, and rotate a bone about Y. Every bone except `swashplate_fixed` works this way
- [ ] `gun_yaw` and `gun_pitch` swing the gun; `tads_yaw`, `tads_pitch`, `pnvs_yaw` and `pnvs_pitch` swing the sensors and their glass
- [ ] `docs/ah64e_moving.jpg` shows the gun and sensors slewed, stabilator down, blades coned and pitched

## Automated
```
cd blender
python build.py ah64e                    # about 40 s; writes ../export/blend/ah64e.blend
python check_build.py ../export/blend/ah64e.blend
python render.py ../export/blend/ah64e.blend some_folder hero,moving 1440 64
```
- [ ] `check_build.py` ends with `ALL CHECKS PASSED`. New for the Apache: the gun and both sensors are swept to their travel limits and must not pass through the airframe, landing gear or each other

## Known gaps
- Shape was traced from the AH-64A manual (TM 1-1520-238-10, Figs 2-2 to 2-4). The E-model differences are from general knowledge, not a drawing: the wider side bays (2.15 m), the radar dome shape and the composite blade, which uses the A-model planform.
- Overall length is 17.74 m, a figure from secondary sources. The A-model manual prints 17.58 m, but its own drawing scales to 17.76 m.
- The scoop in the nose behind the targeting turret is sized so the barrels can turn the published 120 degrees each way. Its exact shape, and the housing that fills it, are my estimate.
- At full depression (-60 degrees) the gun muzzle goes below ground level when parked. The game will need to limit depression on the ground (Phase 7).
- The gun's ammunition chute is a short stub that moves with the gun, not a flexible belt.
- Each part follows one bone, so the upper half of the main shock strut stays still while the lower half moves, and the lag dampers do not stretch when a blade lags.
- About 303,000 triangles in total with no LODs yet. LODs and Nanite settings are Phase 5.
- Hull texture density is 394 px/m on a 4K sheet, close to the Black Hawk's 378.
- Window glass is a render-only shader. Phase 3 replaces it with one that exports.
