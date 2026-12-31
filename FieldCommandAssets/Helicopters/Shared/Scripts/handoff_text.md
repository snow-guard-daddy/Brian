# Field Command helicopters: integration handoff

This document is for the conversation that builds the game. It covers three helicopters and a set of air cargo, all visual assets. Nothing in here has been put into the game, and no game file, map, Blueprint or setting was touched.

**Not tested in Unreal.** Unreal was not available where these were made. Every FBX was exported, read back and compared with its source (see Verified results). The first import into a scratch level is still to do, and is the first step below.

## 1. Start here

1. Copy the folder `FieldCommandAssets/Helicopters` to `C:\Users\bigbc\Projects\FieldCommandAssets\Helicopters`. It was built in the repository because the owner's computer could not be reached.
2. In a scratch project or an empty test level, import `MH6_LittleBird/Meshes/SK_MH6.fbx`. Check three things: it is about 10 m long, the nose points along +X, and the skids rest on Z = 0.
3. If all three hold, the rest will import the same way. If the size is off by 100 or the nose points sideways, change the import setting, not the file.
4. Then follow the chapter of each aircraft.

## 2. Conventions

| Thing | Rule |
|---|---|
| Units | Centimetres, both in the file header and in the vertices. No node is scaled. |
| Axes | +X forward, +Z up. In Blender +Y is left; in Unreal +Y is right, and the importer does that mirror itself. Every coordinate in this document is already in Unreal axes. |
| Origin | On the ground plane, on the centreline. Little Bird: under the main rotor mast. Chinook: see its dimensions table. |
| Rotation | Written as roll, pitch, yaw in degrees. |
| Skeleton | `Root` on the ground, then `Fuselage`, then every moving part. Each vertex belongs to one bone with full weight. All parts are rigid. |
| Bone axes | A bone's local Y is the axis it turns about or slides along. |
| Ground stance | The Chinook stands slightly nose up on its wheels. All its positions include that. Its `Fuselage` bone does too. |
| Names | `SK_` skeletal mesh, `SM_` static mesh, `A_` animation, `T_` texture, `M_` material slot, `UCX_` collision piece. |
| Shared airframe | MH-6 and AH-6 use the same Little Bird airframe and the same airframe textures, kept once in `Shared/Textures/T_LittleBird_*`. Their skeletons have the same airframe bones, plus their own. They are two skeletons, not one. |

## 3. Import settings

Names vary a little between Unreal versions and between the old and the new importer. The meaning is what counts.

**Skeletal meshes** (`Meshes/SK_*.fbx`): as skeletal mesh; new skeleton for the first file of each aircraft; uniform scale 1; convert scene on; force front X axis off; import normals and tangents from the file; no physics asset needed. Import the `LODs/SK_*_LOD1` to `_LOD3` files as LOD 1 to 3 of the same mesh.

**Animations** (`Animations/A_*.fbx`): as animation on the skeleton made above; no mesh; 30 frames per second; exported time range. Clips move only the bones they are about. Bones that do not move still have constant tracks, so to play two clips at once (rotor and door), layer them per bone. Playing the second clip over the whole body would freeze the rotor.

**Static meshes** (`ModularParts/`, `Collision/`, cargo): as static mesh; combine meshes off; do not generate collision, because the `UCX_` pieces in the file are the collision; Nanite as you like for opaque parts, but not for glass.

**Textures**

| Map | sRGB | Compression | Note |
|---|---|---|---|
| `_BaseColor`, `_BaseColor_<scheme>` | on | default | |
| `_Normal` | off | normal map | Made for OpenGL (+Y up). Turn on *Flip Green Channel*. |
| `_ORM` | off | masks | R occlusion, G roughness, B metallic |
| `_Mask` | off | masks | R paint, G marking, B dirt |
| `_Emissive` | on | default | Only where something glows. Drive the strength from the game. |
| `_Tint` | off | default, with alpha | For any faction colour, see below. |

**Materials.** One material per texture set, with the slot name given in each chapter. Glass: `M_Glass` clear canopy, `M_Glass_Dark` tinted. Use a translucent, two-sided-off material with low roughness; the panes have real thickness. `M_RotorBlur` is for the blur discs: translucent and unlit, with U running from hub (0) to tip (1) and V around the circle. Its masks are `Shared/Textures/T_RotorBlur_<blades>_Mask.png`: R opacity, G tip band, B streaks. Use 3 for each Chinook rotor, 6 for the Little Bird main rotor and 4 for its tail rotor.

**Close-up detail.** `Shared/Textures/T_Detail_Paint_Normal`, `_Fabric_` and `_Rubber_` are small tiling normal maps for the first-person view. Blend them over the painted normal at close range. They tile every 12, 5 and 6 cm.

**Paint schemes and faction colours.** Painted sets come in `OliveDrab`, `Black` and `DesertTan`. For any other colour use `_Tint` instead of the base colour: `BaseColor = Tint.rgb + Tint.a * PaintColour + Mask.g * MarkingColour`. Do this in linear colour.

## 4. The aircraft

@@mh6@@

@@ah6@@

@@ch47@@

## 5. Air cargo

@@cargo@@

## 6. Using it in the game

- **Rotors.** `Rotor_Startup` ends at the speed at which `Rotor_Operating` runs. Above idle, fade the blades out and the blur discs in. If you spin the rotor bones by code instead, the two Chinook rotors must turn at the same speed in opposite directions, in the relation the clips show. Otherwise the blades meet, because the discs overlap.
- **Doors and removable parts.** A door is a module on a bone. Attach it to the bone and play the door clip on the aircraft. With the module off, the clip does no harm.
- **People.** Passenger and crew points are at the hip joint, facing the way the person faces. `_Feet`, `_Hand` and `_Camera` points go with them. Camera points are eye positions, first person.
- **Weapons.** They are shells only, with no mechanism. Muzzle points give a place and a direction for effects.
- **Ramp.** The hydraulic rams are bones that follow the ramp in the clips. If you drive the ramp by code, play `Ramp_Open` at the matching time rather than turning the bone alone, or the rams will come apart.
- **Hold as a place to walk.** The Chinook's own collision has separate floor, wall, roof and ramp pieces, so a character can walk in. The ramp collision is a separate file on the ramp bone.
- **Slung cargo.** The pivot is the apex ring. Hang it on the aircraft's cargo hook point.

## 7. Verified results

@@results@@

## 8. Limits and what is missing

@@limits@@
