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

**Good to know about the cargo**

- Its textures must wrap (Unreal's default). Repeated items sit one tile over in U and share the same pixels. This is the same for every cargo texture set.
- The 33 and 66 % loads stand on a 1.2 x 1.0 m pallet, and goods overhang it by up to 8 cm. The full loads are about 2.0 m long.
- Slung loads: put the load's own pivot (its apex ring) on `CargoHook_Front`, `_Centre` or `_Rear`. They hang 2.4 to 3.2 m below the hook, and the hooks are only 0.4 to 0.6 m above the ground when parked, so attach them in a hover. All seven loads were checked on all three hooks: the goods stay at least 1.2 m clear of the aircraft. Keep the load level in the game instead of copying the aircraft's tilt.
- Loads have one or two simple convex collision pieces. Nets, slings, straps and chains have none.
- In the Chinook with the roller conveyor fitted, use the `..._OnRollers` cargo points. The rollers stand 5.5 cm above the floor. Full loads go on the three `CargoLarge` points, smaller ones on the four `Cargo` points. Do not mix the two: they overlap.
- The 463L half pallet is equipment on its own. No load is built on it.

## 6. Using it in the game

- **Rotors.** `Rotor_Startup` ends at the speed at which `Rotor_Operating` runs. Above idle, fade the blades out and the blur discs in. If you spin the rotor bones by code instead, the two Chinook rotors must turn at the same speed in opposite directions, in the relation the clips show. Otherwise the blades meet, because the discs overlap.
- **Doors and removable parts.** A door is a module on a bone. Attach it to the bone and play the door clip on the aircraft. With the module off, the clip does no harm.
- **People.** Passenger and crew points are at the hip joint, facing the way the person faces. `_Feet`, `_Hand` and `_Camera` points go with them. Camera points are eye positions, first person.
- **Weapons.** They are shells only, with no mechanism. Muzzle points give a place and a direction for effects.
- **Ramp.** The hydraulic rams are bones that follow the ramp in the clips. If you drive the ramp by code, play `Ramp_Open` at the matching time rather than turning the bone alone, or the rams will come apart.
- **Hold as a place to walk.** The Chinook's own collision has separate floor, wall, roof and ramp pieces, so a character can walk in. The ramp collision is a separate file on the ramp bone.
- **Slung cargo.** The pivot is the apex ring. Hang it on the aircraft's cargo hook point.

## 7. Verified results

Every exported FBX was read back into Blender and compared with its source: size and axes, bone names and positions, one bone per vertex, material slots, convex collision pieces, and the pose of every bone at sampled frames of every clip.

@@results@@

Other checks that were run on the models:

- No part of any model hangs free of its neighbours (`check_loose.py`).
- No inside part shows through the skin (`check_poke.py`).
- Blade clearance over a full turn of the two Chinook rotors, at the lowest, middle and highest blade pitch used in the clips: 1.55 m between the rotors, 0.31 m to the airframe, 3.21 m to the ground. Blade bending in flight is not simulated.
- Soldier figures with helmet, armour and pack were put on every bench seat of the MH-6 and on all 24 seats of the Chinook, with the aisle still free.
- A capsule 1.83 m tall and 68 cm wide was walked from the ground up the Chinook's ramp to the place between the pilots' seats (`ch47_cabin_check.py`). Against the collision pieces it has at least 8 cm free on each side. Against the visible model, the edges of the cockpit floor are 5 cm closer than the capsule is wide, so shoulders clear them but the capsule outline does not.
- Every cargo load was moved up the lowered ramp to its place in the hold (`check_cargo_fit.py`). All fit. The tightest is the full fuel load, with 3 cm free at each side.

## 8. Limits and what is missing

**Not done**

- No import into Unreal has been tried. Do that first, in a scratch project.
- No damaged or destroyed versions. Parts are separate enough to add them later.
- No sounds and no effects, only the points where they attach.
- No Unreal materials, Blueprints or animation Blueprints. The `Materials` folders hold lists of slots and maps, not `.uasset` files.

**Visual limits**

- The folding jump seat of the Chinook is a separate module and is off in every standard fit. Even folded, it leaves too little room for a player to reach the cockpit.
- The Chinook's hold is dark without lights. Put real lights at its cabin light points.
- The large skins are not equally sharp everywhere. The Chinook hull has about 300 pixels per metre, because it is so large. Panel lines and rivets hold up at arm's length, but the smallest stencils there are soft. Use the detail normal maps at close range, or split the hull sheets if that is not enough. The Little Bird hull has about 650 pixels per metre, its instrument panel about 1,600.
- Instrument needles and screens are painted. They do not move. The screens are separate slots with an emissive map, so a live screen can replace them.
- Blade pitch is collective only. The blades do not feather through each turn or cone in flight.
- The Little Bird cockpit is tight. A person of 1.80 m with a helmet touches the roof. The seats are posed for a 1.73 m pilot.
- Shapes come from public photographs and small three-view drawings, not from factory drawings. The *Confidence* column in each dimensions table says which numbers are estimates.
- Serials, unit codes, screen pages and labels are invented.
- Cargo textures have about 320 to 415 pixels per metre. Small print on boxes softens when seen from half a metre.
- Net cords dip into a load by up to 14 mm in places.
- Fuel is not proportional by volume: the three loads hold about 160, 320 and 2,050 litres.
- LOD1 to LOD3 are made by automatic reduction. Look at LOD2 and LOD3 in the engine and set the switch distances there.

**Things to decide in the game**

- Total triangles are for close, first-person view. Ten Chinooks on screen need the LODs or Nanite.
- Passenger counts: 4 on the MH-6 benches, 24 seats in the Chinook, of which the brief needs 20.
