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

## MH-6 Little Bird

Folder `MH6_LittleBird/`. Complete data: `Documentation/MH6_manifest.json`, all attachment points also in `Documentation/MH6_AttachPoints.csv`. Editable source: `Blender/MH6_Source.blend`.

### Dimensions

| What | Metres | Source | Confidence |
|---|---|---|---|
| Main rotor diameter | 8.36 | Vertipedia MD 530F: 8.38 m (rounded to 8.36) | published |
| Tail rotor diameter | 1.44 | MH-6M four-blade tail rotor, scaled from the MH-6 photo | estimate |
| Overall length, rotors turning | 9.85 | GlobalAir MD 530F: 9.94 m; MH-6M listed 9.80 to 9.94 m | derived |
| Cabin width outside | 1.42 | 4 ft 6 in inside (GlobalAir) plus structure; matches the AH-6 front photo | derived |
| Height over rotor hub | 2.62 | GlobalAir MD 530F: 2.67 m; MH-6M about 2.6 m | derived |
| Skid track | 1.92 | measured from the AH-6 front photo | estimate |
| Blade chord | 0.171 | Vertipedia MD 530F | published |
| Pilot eye point above the floor | 1 | standard seated eye height for a 1.80 m pilot | derived |
| Multifunction display glass | 0.203 | 6 by 8 inch display units | derived |
| External bench length | 1.8 | sized for two equipped soldiers side by side, checked with figures | estimate |
| Bench height above ground | 0.815 | level with the door sill | estimate |

### Airframe mesh and levels of detail

| File | Level | Triangles | Material slots |
|---|---|---|---|
| `Meshes/SK_MH6.fbx` | LOD0 | 226,935 | 7 |
| `LODs/SK_MH6_LOD1.fbx` | LOD1 | 111,098 | 7 |
| `LODs/SK_MH6_LOD2.fbx` | LOD2 | 30,854 | 7 |
| `LODs/SK_MH6_LOD3.fbx` | LOD3 | 6,992 | 7 |

All four files hold the same skeleton. Doors, seats, stores and other removable parts are not in them: those are the modules below.

### Skeleton

Pivots in cm from the ground origin, Unreal axes. The axis is what the bone turns about or slides along. It is the bone's local Y in the FBX.

```
Root
  Fuselage  pivot (0.0, 0.0, 130.0)  axis (1.00, 0.00, 0.00)
    Rotor_Main  pivot (0.0, 0.0, 250.0)  axis (0.00, 0.00, 1.00)
      Blade_Main_1  pivot (13.0, 0.0, 250.0)  axis (1.00, 0.00, 0.00)
      Blade_Main_2  pivot (6.5, -11.3, 250.0)  axis (0.50, -0.87, 0.00)
      Blade_Main_3  pivot (-6.5, -11.3, 250.0)  axis (-0.50, -0.87, 0.00)
      Blade_Main_4  pivot (-13.0, 0.0, 250.0)  axis (-1.00, 0.00, 0.00)
      Blade_Main_5  pivot (-6.5, 11.3, 250.0)  axis (-0.50, 0.87, 0.00)
      Blade_Main_6  pivot (6.5, 11.3, 250.0)  axis (0.50, 0.87, 0.00)
      Swashplate_Rotating  pivot (0.0, 0.0, 227.0)  axis (0.00, 0.00, 1.00)
    Swashplate_Fixed  pivot (0.0, 0.0, 223.5)  axis (0.00, 0.00, 1.00)
    Rotor_Tail  pivot (-495.0, -34.0, 186.0)  axis (0.00, -1.00, 0.00)
      Blade_Tail_1  pivot (-495.0, -36.8, 191.0)  axis (0.00, 0.00, 1.00)
      Blade_Tail_2  pivot (-495.0, -36.8, 181.0)  axis (0.00, 0.00, -1.00)
      Blade_Tail_3  pivot (-490.9, -31.2, 188.9)  axis (0.82, 0.00, 0.57)
      Blade_Tail_4  pivot (-499.1, -31.2, 183.1)  axis (-0.82, 0.00, -0.57)
    Door_Left  pivot (98.5, -62.6, 135.0)  axis (0.00, 0.00, 1.00)
    Door_Left_Rear  pivot (2.6, -70.6, 135.0)  axis (0.00, 0.00, 1.00)
    EngineDoor_Left  pivot (-120.0, -43.0, 136.0)  axis (1.00, 0.00, 0.00)
    Door_Right  pivot (98.5, 62.6, 135.0)  axis (0.00, 0.00, 1.00)
    Door_Right_Rear  pivot (2.6, 70.6, 135.0)  axis (0.00, 0.00, 1.00)
    EngineDoor_Right  pivot (-120.0, 43.0, 136.0)  axis (1.00, 0.00, 0.00)
    Control_Cyclic  pivot (69.0, 33.0, 85.0)  axis (0.00, -1.00, 0.00)
    Control_Collective  pivot (8.5, 6.8, 90.5)  axis (0.00, 1.00, 0.00)
    Pedal_Left  pivot (115.0, 25.0, 87.4)  axis (0.00, -1.00, 0.00)
    Pedal_Right  pivot (115.0, 38.0, 87.4)  axis (0.00, -1.00, 0.00)
    Control_Cyclic_Copilot  pivot (69.0, -33.0, 85.0)  axis (0.00, -1.00, 0.00)
    Control_Collective_Copilot  pivot (8.5, -59.1, 94.5)  axis (0.00, 1.00, 0.00)
    Pedal_Left_Copilot  pivot (115.0, -38.0, 87.4)  axis (0.00, -1.00, 0.00)
    Pedal_Right_Copilot  pivot (115.0, -25.0, 87.4)  axis (0.00, -1.00, 0.00)
    Bench_Left  pivot (4.0, -74.0, 79.5)  axis (1.00, 0.00, 0.00)
      Bench_Left_Stays  pivot (4.0, -109.0, 77.5)  axis (1.00, 0.00, 0.00)
      Bench_Left_Foot  pivot (4.0, -113.5, 78.5)  axis (1.00, 0.00, 0.00)
      Bench_Left_Grips  pivot (4.0, -76.7, 82.7)  axis (1.00, 0.00, 0.00)
    Bench_Right  pivot (4.0, 74.0, 79.5)  axis (1.00, 0.00, 0.00)
      Bench_Right_Stays  pivot (4.0, 109.0, 77.5)  axis (1.00, 0.00, 0.00)
      Bench_Right_Foot  pivot (4.0, 113.5, 78.5)  axis (1.00, 0.00, 0.00)
      Bench_Right_Grips  pivot (4.0, 76.7, 82.7)  axis (1.00, 0.00, 0.00)
```

### Controls

How the clips drive the bones. Use this if you pose bones by code instead of playing a clip. The value is multiplied by the ratio. `rot` is degrees about the axis, `loc` is metres along it.

| Control | Moves | Range |
|---|---|---|
| door_left | Door_Left rot x-1 | 0 to 105 |
| door_left_rear | Door_Left_Rear rot x-1 | 0 to 110 |
| engine_door_left | EngineDoor_Left rot x1 | 0 to 100 |
| door_right | Door_Right rot x1 | 0 to 105 |
| door_right_rear | Door_Right_Rear rot x1 | 0 to 110 |
| engine_door_right | EngineDoor_Right rot x-1 | 0 to 100 |
| rotor | Rotor_Main rot x1 | free |
| rotor_tail | Rotor_Tail rot x1 | free |
| blade_pitch | Blade_Main_1 rot x1, Blade_Main_2 rot x1, Blade_Main_3 rot x1, Blade_Main_4 rot x1, Blade_Main_5 rot x1, Blade_Main_6 rot x1, Swashplate_Fixed loc x0.0017, Swashplate_Rotating loc x0.0017 | -2 to 12 |
| tail_pitch | Blade_Tail_1 rot x1, Blade_Tail_2 rot x1, Blade_Tail_3 rot x1, Blade_Tail_4 rot x1 | -12 to 20 |
| cyclic_pitch | Control_Cyclic rot x1, Control_Cyclic_Copilot rot x1 | -11 to 11 |
| cyclic_roll | Control_Cyclic rot x1, Control_Cyclic_Copilot rot x1 | -10 to 10 |
| collective | Control_Collective rot x0.22, Control_Collective_Copilot rot x0.22 | 0 to 100 |
| pedals | Pedal_Left rot x-13, Pedal_Right rot x13, Pedal_Left_Copilot rot x-13, Pedal_Right_Copilot rot x13 | -1 to 1 |
| bench_left_grips | Bench_Left_Grips rot x-1 | 0 to 80 |
| bench_left | Bench_Left rot x1 | 0 to 86 |
| bench_left_stays | Bench_Left_Stays rot x-1 | 0 to -9.372092708579087 |
| bench_left_foot | Bench_Left_Foot rot x-1 | 0 to 93 |
| bench_right_grips | Bench_Right_Grips rot x1 | 0 to 80 |
| bench_right | Bench_Right rot x-1 | 0 to 86 |
| bench_right_stays | Bench_Right_Stays rot x1 | 0 to -9.372092708579087 |
| bench_right_foot | Bench_Right_Foot rot x1 | 0 to 93 |

### Animation clips

In `Animations/`, one file per clip, skeleton only, 30 frames per second.

| File | Frames | Seconds | Loop | What happens |
|---|---|---|---|---|
| `A_MH6_Rotor_Startup.fbx` | 360 | 12.0 | no | Standstill to full speed; ends in phase with Rotor_Operating |
| `A_MH6_Rotor_Idle.fbx` | 40 | 1.333 | yes | Ground idle loop, half speed |
| `A_MH6_Rotor_Operating.fbx` | 36 | 1.2 | yes | Flight speed loop; pair with the blur meshes |
| `A_MH6_Rotor_Shutdown.fbx` | 480 | 16.0 | no | Full speed to standstill |
| `A_MH6_Door_Left_Open.fbx` | 30 | 1.0 | no | Left front door opens |
| `A_MH6_Door_Left_Close.fbx` | 30 | 1.0 | no | Left front door closes |
| `A_MH6_Door_Left_Rear_Open.fbx` | 30 | 1.0 | no | Left rear door opens |
| `A_MH6_Door_Left_Rear_Close.fbx` | 30 | 1.0 | no | Left rear door closes |
| `A_MH6_Door_Right_Open.fbx` | 30 | 1.0 | no | Right front door opens |
| `A_MH6_Door_Right_Close.fbx` | 30 | 1.0 | no | Right front door closes |
| `A_MH6_Door_Right_Rear_Open.fbx` | 30 | 1.0 | no | Right rear door opens |
| `A_MH6_Door_Right_Rear_Close.fbx` | 30 | 1.0 | no | Right rear door closes |
| `A_MH6_EngineDoors_Open.fbx` | 45 | 1.5 | no | Engine bay doors open for maintenance |
| `A_MH6_Controls_Check.fbx` | 120 | 4.0 | no | Cyclic circle, collective up and down, pedals left and right |
| `A_MH6_Bench_Left_Fold.fbx` | 60 | 2.0 | no | Left bench: footrest, stays and handholds swing in, then the bench folds up |
| `A_MH6_Bench_Left_Deploy.fbx` | 60 | 2.0 | no | Left bench comes down into use |
| `A_MH6_Bench_Right_Fold.fbx` | 60 | 2.0 | no | Right bench: footrest, stays and handholds swing in, then the bench folds up |
| `A_MH6_Bench_Right_Deploy.fbx` | 60 | 2.0 | no | Right bench comes down into use |

### Removable parts

Static meshes, each with its own simple collision. Lighter versions are in `LODs/` as `_LOD1` and `_LOD2`. Attach each file to the attachment point or bone named here, with no offset.

| File | Attach to | Triangles LOD 0/1/2 | Size cm | What it is |
|---|---|---|---|---|
| `ModularParts/SM_MH6_Door_Left` | socket `Door_Left_Mount` | 8,852 / 3,980 / 1,182 | 98 x 35 x 99 | Removable left front door |
| `ModularParts/SM_MH6_Door_Left_Rear` | socket `Door_Left_Rear_Mount` | 7,716 / 3,472 / 1,024 | 83 x 25 x 94 | Removable left rear door |
| `ModularParts/SM_MH6_Door_Right` | socket `Door_Right_Mount` | 8,852 / 3,980 / 1,182 | 98 x 35 x 99 | Removable right front door |
| `ModularParts/SM_MH6_Door_Right_Rear` | socket `Door_Right_Rear_Mount` | 7,716 / 3,472 / 1,024 | 83 x 25 x 94 | Removable right rear door |
| `ModularParts/SM_MH6_WireCutter_Lower` | socket `WireCutter_Mount` | 372 / 166 / 52 | 57 x 33 x 33 | Lower wire-strike cutter. Take it off when a sensor ball is fitted |
| `ModularParts/SM_MH6_Seat_Pilot` | socket `Seat_Pilot_Mount` | 9,088 / 4,087 / 910 | 59 x 47 x 88 | Removable pilot seat with armour, struts and harness |
| `ModularParts/SM_MH6_Seat_Copilot` | socket `Seat_Copilot_Mount` | 9,088 / 4,086 / 910 | 59 x 47 x 88 | Removable copilot seat with armour, struts and harness |
| `ModularParts/SM_MH6_Bench_Rear` | socket `Bench_Rear_Mount` | 5,628 / 2,530 / 682 | 44 x 101 x 80 | Removable folding bench for two in the rear cabin |
| `ModularParts/SM_MH6_Bench_Left_Bench_Left` | bone `Bench_Left`, keep world rotation at rest | 15,452 / 6,952 / 1,894 | 183 x 46 x 20 | Two-man external bench with footrest, handholds and restraints. Folds up through its bones |
| `ModularParts/SM_MH6_Bench_Left` | socket `Bench_Left_Mount` | 2,312 / 1,040 / 296 | 62 x 41 x 17 | Two-man external bench with footrest, handholds and restraints. Folds up through its bones |
| `ModularParts/SM_MH6_Bench_Left_Bench_Left_Foot` | bone `Bench_Left_Foot`, keep world rotation at rest | 4,832 / 2,174 / 676 | 175 x 15 x 47 | Two-man external bench with footrest, handholds and restraints. Folds up through its bones |
| `ModularParts/SM_MH6_Bench_Left_Bench_Left_Grips` | bone `Bench_Left_Grips`, keep world rotation at rest | 3,648 / 1,640 / 510 | 174 x 3 x 24 | Two-man external bench with footrest, handholds and restraints. Folds up through its bones |
| `ModularParts/SM_MH6_Bench_Left_Bench_Left_Stays` | bone `Bench_Left_Stays`, keep world rotation at rest | 3,216 / 1,446 / 418 | 62 x 54 x 11 | Two-man external bench with footrest, handholds and restraints. Folds up through its bones |
| `ModularParts/SM_MH6_Rack_Left` | socket `Bench_Left_Mount` | 6,800 / 3,058 / 924 | 174 x 81 x 36 | Tubular cargo rack carried instead of the bench |
| `ModularParts/SM_MH6_Armor_Left` | socket `Armor_Left_Mount` | 3,286 / 1,478 / 412 | 90 x 23 x 45 | Bolt-on ballistic side panel for the crew, used with the front doors off |
| `ModularParts/SM_MH6_Bench_Right_Bench_Right` | bone `Bench_Right`, keep world rotation at rest | 15,452 / 6,952 / 1,894 | 183 x 46 x 20 | Two-man external bench with footrest, handholds and restraints. Folds up through its bones |
| `ModularParts/SM_MH6_Bench_Right` | socket `Bench_Right_Mount` | 2,312 / 1,040 / 296 | 62 x 41 x 17 | Two-man external bench with footrest, handholds and restraints. Folds up through its bones |
| `ModularParts/SM_MH6_Bench_Right_Bench_Right_Foot` | bone `Bench_Right_Foot`, keep world rotation at rest | 4,832 / 2,174 / 676 | 175 x 15 x 47 | Two-man external bench with footrest, handholds and restraints. Folds up through its bones |
| `ModularParts/SM_MH6_Bench_Right_Bench_Right_Grips` | bone `Bench_Right_Grips`, keep world rotation at rest | 3,648 / 1,640 / 510 | 174 x 3 x 24 | Two-man external bench with footrest, handholds and restraints. Folds up through its bones |
| `ModularParts/SM_MH6_Bench_Right_Bench_Right_Stays` | bone `Bench_Right_Stays`, keep world rotation at rest | 3,216 / 1,446 / 418 | 62 x 54 x 11 | Two-man external bench with footrest, handholds and restraints. Folds up through its bones |
| `ModularParts/SM_MH6_Rack_Right` | socket `Bench_Right_Mount` | 6,800 / 3,058 / 924 | 174 x 81 x 36 | Tubular cargo rack carried instead of the bench |
| `ModularParts/SM_MH6_Armor_Right` | socket `Armor_Right_Mount` | 3,286 / 1,478 / 412 | 90 x 23 x 45 | Bolt-on ballistic side panel for the crew, used with the front doors off |
| `ModularParts/SM_MH6_Rope_Bar` | socket `RopeBar_Mount` | 5,568 / 2,504 / 672 | 66 x 223 x 32 | Fast-rope bar with a hanging point on both sides |
| `ModularParts/SM_MH6_Searchlight` | socket `Searchlight_Mount` | 3,944 / 1,774 / 510 | 24 x 20 x 26 | Steerable infrared and white searchlight |
| `ModularParts/SM_MH6_Blur_Main` | bone `Rotor_Main`, keep world rotation at rest | 384 | 836 x 836 x 0 | rotor blur disc |
| `ModularParts/SM_MH6_Blur_Tail` | bone `Rotor_Tail`, keep world rotation at rest | 256 | 144 x 0 x 144 | rotor blur disc |

### Configurations

| Name | Parts fitted | Use |
|---|---|---|
| Transport | Seat_Pilot, Seat_Copilot, WireCutter_Lower, Bench_Left, Bench_Right, Rope_Bar, Searchlight | Doors off, four soldiers on the external benches |
| Enclosed | Seat_Pilot, Seat_Copilot, WireCutter_Lower, Door_Left, Door_Right, Door_Left_Rear, Door_Right_Rear | All doors fitted, no external kit |
| Utility | Seat_Pilot, Seat_Copilot, WireCutter_Lower, Door_Left, Door_Right, Rack_Left, Bench_Right, Searchlight | Front doors on, cargo rack on the left and a bench on the right |
| Protected | Seat_Pilot, Seat_Copilot, WireCutter_Lower, Bench_Left, Bench_Right, Armor_Left, Armor_Right, Searchlight | Transport with crew side armour |

### Attachment points

Position in cm and rotation as roll, pitch, yaw in degrees, both from the ground origin in Unreal axes with everything at rest. The CSV also has each one relative to its bone, which is what a socket on the skeleton needs.

| Name | Bone | Position | Rotation | Purpose |
|---|---|---|---|---|
| `Door_Left_Mount` | Door_Left | 98.5, -62.6, 135.0 | 0.0, 0.0, 0.0 | Left door hinge: the door module attaches here and swings with the bone |
| `Door_Left_Rear_Mount` | Door_Left_Rear | 2.6, -70.6, 135.0 | 0.0, 0.0, 0.0 | Left rear door hinge: the door module attaches here and swings with the bone |
| `Door_Right_Mount` | Door_Right | 98.5, 62.6, 135.0 | 0.0, 0.0, 0.0 | Right door hinge: the door module attaches here and swings with the bone |
| `Door_Right_Rear_Mount` | Door_Right_Rear | 2.6, 70.6, 135.0 | 0.0, 0.0, 0.0 | Right rear door hinge: the door module attaches here and swings with the bone |
| `WireCutter_Mount` | Fuselage | 130.0, 0.0, 68.0 | 0.0, 0.0, 0.0 | Lower wire-strike cutter under the nose |
| `NavLight_L` | Fuselage | -83.5, -61.1, 105.0 | 0.0, 0.0, -90.0 | Red navigation light |
| `NavLight_R` | Fuselage | -83.5, 61.1, 105.0 | 0.0, 0.0, 90.0 | Green navigation light |
| `NavLight_Tail` | Fuselage | -493.0, 0.0, 290.0 | 0.0, 0.0, 180.0 | White tail light |
| `AntiCollision_Tail` | Fuselage | -458.5, 0.0, 143.0 | 0.0, 0.0, 180.0 | Red flashing beacon |
| `LandingLight` | Fuselage | 190.0, 0.0, 97.0 | 0.0, -12.0, 0.0 | Landing light beam origin, pointing forward and down |
| `Engine_Exhaust` | Fuselage | -190.0, 0.0, 117.0 | 0.0, 0.0, 180.0 | Exhaust heat haze and smoke, pointing aft |
| `Engine_Intake` | Fuselage | 30.0, 0.0, 215.0 | 0.0, 0.0, 0.0 | Air intake |
| `RotorWash` | Root | 0.0, 0.0, 0.0 | 0.0, 0.0, 0.0 | Rotor wash dust, on the ground under the main rotor |
| `Audio_Rotor_Main` | Fuselage | 0.0, 0.0, 250.0 | 0.0, 0.0, 0.0 | Main rotor sound |
| `Audio_Rotor_Tail` | Fuselage | -495.0, -34.0, 186.0 | 0.0, 0.0, 0.0 | Tail rotor sound |
| `Audio_Engine` | Fuselage | -110.0, 0.0, 125.0 | 0.0, 0.0, 0.0 | Engine sound |
| `Audio_Cockpit` | Fuselage | 50.0, 0.0, 160.0 | 0.0, 0.0, 0.0 | Cockpit interior sound |
| `ThirdPersonCamera` | Root | -950.0, 0.0, 420.0 | 0.0, -12.0, 0.0 | Reference position for the chase camera |
| `SkidContact_FL` | Root | 150.0, -96.0, 0.0 | 0.0, 0.0, 0.0 | Skid ground contact |
| `SkidContact_FR` | Root | 150.0, 96.0, 0.0 | 0.0, 0.0, 0.0 | Skid ground contact |
| `SkidContact_RL` | Root | -60.0, -96.0, 0.0 | 0.0, 0.0, 0.0 | Skid ground contact |
| `SkidContact_RR` | Root | -60.0, 96.0, 0.0 | 0.0, 0.0, 0.0 | Skid ground contact |
| `Maintenance_Engine` | Root | -145.0, -95.0, 0.0 | 0.0, 0.0, 90.0 | Standing point for engine work, facing the engine door |
| `Maintenance_Rotor` | Root | -35.0, -95.0, 0.0 | 0.0, 0.0, 90.0 | Standing point for rotor head work |
| `Maintenance_TailRotor` | Root | -495.0, -125.0, 0.0 | 0.0, 0.0, 90.0 | Standing point at the tail rotor |
| `Maintenance_Fuel` | Root | -95.0, 115.0, 0.0 | 0.0, 0.0, -90.0 | Refuelling point, right side |
| `Seat_Pilot_Mount` | Fuselage | 3.2, 33.0, 96.0 | 0.0, 0.0, 0.0 | Pilot seat hangs here: on the guide tubes of the bulkhead |
| `Pilot` | Fuselage | 37.2, 33.0, 110.5 | 0.0, 0.0, 0.0 | Pilot hip point, facing forward |
| `PilotCamera` | Fuselage | 47.0, 33.0, 180.0 | 0.0, 0.0, 0.0 | Pilot first-person eye point |
| `Pilot_Entry` | Root | 55.0, 135.0, 0.0 | 0.0, 0.0, -90.0 | Standing point outside the pilot door, facing the seat |
| `Pilot_Exit` | Root | 45.0, 145.0, 0.0 | 0.0, 0.0, 90.0 | Where the pilot stands after leaving, facing away |
| `PilotHand_Cyclic` | Control_Cyclic | 67.8, 33.0, 125.0 | 0.0, 0.0, 0.0 | Pilot right hand on the stick grip |
| `PilotHand_Collective` | Control_Collective | 43.0, 6.8, 102.3 | 0.0, 17.0, 0.0 | Pilot left hand on the twist grip |
| `PilotFoot_L` | Pedal_Left | 111.5, 25.0, 96.5 | 0.0, 34.0, 0.0 | Pilot left foot on the pedal |
| `PilotFoot_R` | Pedal_Right | 111.5, 38.0, 96.5 | 0.0, 34.0, 0.0 | Pilot right foot on the pedal |
| `Seat_Copilot_Mount` | Fuselage | 3.2, -33.0, 96.0 | 0.0, 0.0, 0.0 | Copilot seat hangs here: on the guide tubes of the bulkhead |
| `Copilot` | Fuselage | 37.2, -33.0, 110.5 | 0.0, 0.0, 0.0 | Copilot hip point, facing forward |
| `CopilotCamera` | Fuselage | 47.0, -33.0, 180.0 | 0.0, 0.0, 0.0 | Copilot first-person eye point |
| `Copilot_Entry` | Root | 55.0, -135.0, 0.0 | 0.0, 0.0, 90.0 | Standing point outside the copilot door, facing the seat |
| `Copilot_Exit` | Root | 45.0, -145.0, 0.0 | 0.0, 0.0, -90.0 | Where the copilot stands after leaving, facing away |
| `CopilotHand_Cyclic` | Control_Cyclic_Copilot | 67.8, -33.0, 125.0 | 0.0, 0.0, 0.0 | Copilot right hand on the stick grip |
| `CopilotHand_Collective` | Control_Collective_Copilot | 43.0, -59.1, 106.3 | 0.0, 17.0, 0.0 | Copilot left hand on the twist grip |
| `CopilotFoot_L` | Pedal_Left_Copilot | 111.5, -38.0, 96.5 | 0.0, 34.0, 0.0 | Copilot left foot on the pedal |
| `CopilotFoot_R` | Pedal_Right_Copilot | 111.5, -25.0, 96.5 | 0.0, 34.0, 0.0 | Copilot right foot on the pedal |
| `Bench_Rear_Mount` | Fuselage | -78.0, 0.0, 106.0 | 0.0, 0.0, 0.0 | Folding rear bench, hinged on the aft wall |
| `PanelLight` | Fuselage | 93.0, 0.0, 148.5 | 0.0, -60.0, 0.0 | Soft light under the glare shield, shining down the instrument panel |
| `CabinLight` | Fuselage | -40.0, 0.0, 190.0 | 180.0, -90.0, -180.0 | Rear cabin dome light, shining down |
| `Cabin_Interact_Console` | Fuselage | 80.0, 0.0, 112.0 | 0.0, 0.0, 180.0 | Avionics and radios |
| `Cabin_Interact_Overhead` | Fuselage | 72.0, 0.0, 190.0 | 0.0, 0.0, 180.0 | Start switches and circuit breakers |
| `Cabin_Interact_Ammo` | Fuselage | -34.0, 0.0, 80.0 | 0.0, 0.0, 0.0 | Clear floor between the tie-downs: ammunition boxes or cargo |
| `Cabin_Seat_L` | Fuselage | -57.0, -24.0, 119.0 | 0.0, 0.0, 0.0 | Passenger hip point on the rear bench |
| `Cabin_Seat_R` | Fuselage | -57.0, 24.0, 119.0 | 0.0, 0.0, 0.0 | Passenger hip point on the rear bench |
| `Bench_Left_Mount` | Fuselage | 4.0, -74.0, 79.5 | 0.0, 0.0, 0.0 | Left external bench, or the equipment rack in its place |
| `Passenger_Left_Front` | Bench_Left | 47.0, -95.5, 85.0 | 0.0, 0.0, -90.0 | Seated passenger, hip point on the cushion, facing outwards (left front) |
| `Passenger_Left_Front_Camera` | Bench_Left | 47.0, -106.0, 161.0 | 0.0, 0.0, -90.0 | Eye point of the seated passenger |
| `Passenger_Left_Front_Exit` | Root | 47.0, -178.0, 0.0 | 0.0, 0.0, -90.0 | Where the passenger stands after getting off, and boards from |
| `Passenger_Left_Front_Feet` | Bench_Left_Foot | 47.0, -124.5, 38.5 | 0.0, 0.0, -90.0 | Foot rail |
| `Passenger_Left_Rear` | Bench_Left | -39.0, -95.5, 85.0 | 0.0, 0.0, -90.0 | Seated passenger, hip point on the cushion, facing outwards (left rear) |
| `Passenger_Left_Rear_Camera` | Bench_Left | -39.0, -106.0, 161.0 | 0.0, 0.0, -90.0 | Eye point of the seated passenger |
| `Passenger_Left_Rear_Exit` | Root | -39.0, -178.0, 0.0 | 0.0, 0.0, -90.0 | Where the passenger stands after getting off, and boards from |
| `Passenger_Left_Rear_Feet` | Bench_Left_Foot | -39.0, -124.5, 38.5 | 0.0, 0.0, -90.0 | Foot rail |
| `Rack_Left_Load` | Fuselage | 4.0, -95.5, 83.5 | 0.0, 0.0, 0.0 | Centre of the rack floor, 1.70 x .36 m |
| `Armor_Left_Mount` | Fuselage | 56.0, -70.0, 92.0 | 0.0, 0.0, 0.0 | Crew side armour panel, lower edge of the front door opening |
| `Bench_Right_Mount` | Fuselage | 4.0, 74.0, 79.5 | 0.0, 0.0, 0.0 | Right external bench, or the equipment rack in its place |
| `Passenger_Right_Front` | Bench_Right | 47.0, 95.5, 85.0 | 0.0, 0.0, 90.0 | Seated passenger, hip point on the cushion, facing outwards (right front) |
| `Passenger_Right_Front_Camera` | Bench_Right | 47.0, 106.0, 161.0 | 0.0, 0.0, 90.0 | Eye point of the seated passenger |
| `Passenger_Right_Front_Exit` | Root | 47.0, 178.0, 0.0 | 0.0, 0.0, 90.0 | Where the passenger stands after getting off, and boards from |
| `Passenger_Right_Front_Feet` | Bench_Right_Foot | 47.0, 124.5, 38.5 | 0.0, 0.0, 90.0 | Foot rail |
| `Passenger_Right_Rear` | Bench_Right | -39.0, 95.5, 85.0 | 0.0, 0.0, 90.0 | Seated passenger, hip point on the cushion, facing outwards (right rear) |
| `Passenger_Right_Rear_Camera` | Bench_Right | -39.0, 106.0, 161.0 | 0.0, 0.0, 90.0 | Eye point of the seated passenger |
| `Passenger_Right_Rear_Exit` | Root | -39.0, 178.0, 0.0 | 0.0, 0.0, 90.0 | Where the passenger stands after getting off, and boards from |
| `Passenger_Right_Rear_Feet` | Bench_Right_Foot | -39.0, 124.5, 38.5 | 0.0, 0.0, 90.0 | Foot rail |
| `Rack_Right_Load` | Fuselage | 4.0, 95.5, 83.5 | 0.0, 0.0, 0.0 | Centre of the rack floor, 1.70 x .36 m |
| `Armor_Right_Mount` | Fuselage | 56.0, 70.0, 92.0 | 0.0, 0.0, 0.0 | Crew side armour panel, lower edge of the front door opening |
| `RopeBar_Mount` | Fuselage | -38.0, 0.0, 194.0 | 0.0, 0.0, 0.0 | Fast-rope bar across the cabin roof |
| `FastRope_Left` | Fuselage | -38.0, -102.0, 193.0 | 0.0, 0.0, -90.0 | Rope hanging point |
| `FastRope_Right` | Fuselage | -38.0, 102.0, 193.0 | 0.0, 0.0, 90.0 | Rope hanging point |
| `Searchlight_Mount` | Fuselage | 102.0, 0.0, 67.2 | 0.0, 0.0, 0.0 | Belly hard point under the nose |
| `Searchlight_Beam` | Fuselage | 114.0, 0.0, 50.5 | 0.0, -8.0, 0.0 | Searchlight beam origin |
| `CabinStore_Mount` | Fuselage | -40.0, 0.0, 80.0 | 0.0, 0.0, 0.0 | Rear cabin floor, for stowage |

### Collision of the airframe

- `Collision/SM_MH6_Collision.fbx`, on bone `Root`, 20 convex pieces: Cabin floor and belly, Nose, Upper glazing, Roof, Post between the doors (2), Skid strut (4), Skid tube (2), Engine bay, Mast fairing, Boom fairing, Tail boom, Upper fin, Lower fin, Tailplane, Rotor mast and hub

### Materials and textures

| Material slot | Texture folder | Pixels | Maps | MB in memory | Used on |
|---|---|---|---|---|---|
| `M_LittleBird_hull` | `Shared/Textures/` | 4096 | BaseColor_Black, BaseColor_DesertTan, BaseColor_OliveDrab, Emissive, Mask, Normal, ORM, Tint | 112 | Cabin shell, doors, nose, engine doors |
| `M_LittleBird_tail` | `Shared/Textures/` | 4096 | BaseColor_Black, BaseColor_DesertTan, BaseColor_OliveDrab, Emissive, Mask, Normal, ORM, Tint | 112 | Boom, fins, tailplane, mast fairing, skids and struts |
| `M_LittleBird_rotor` | `Shared/Textures/` | 4096 | BaseColor, Normal, ORM | 67 | Main and tail rotor, hub, controls |
| `M_LittleBird_engine` | `Shared/Textures/` | 2048 | BaseColor, Normal, ORM | 17 | Engine bay, exhaust and small hardware |
| `M_LittleBird_cockpit` | `Shared/Textures/` | 4096 | BaseColor, Emissive, Normal, ORM | 89 | Cockpit and rear cabin: seats, controls, floor, bulkhead, inside of shell and doors |
| `M_LittleBird_panel` | `Shared/Textures/` | 4096 | BaseColor, Emissive, Normal, ORM | 89 | Instrument panel, pedestal, overhead breakers: dials, displays, legends |
| `M_MH6_kit` | `MH6_LittleBird/Textures/` | 4096 | BaseColor_Black, BaseColor_DesertTan, BaseColor_OliveDrab, Emissive, Mask, Normal, ORM, Tint | 112 | Benches, racks, armour, rope bars, searchlight |

Memory is an estimate for one paint scheme with block compression at one byte per pixel plus mips, without the optional tint maps: about 598 MB for this asset at full size. `M_Glass`, `M_Glass_Dark` and `M_RotorBlur` have no textures; see the material chapter.


## AH-6 Killer Egg

Folder `AH6_KillerEgg/`. Complete data: `Documentation/AH6_manifest.json`, all attachment points also in `Documentation/AH6_AttachPoints.csv`. Editable source: `Blender/AH6_Source.blend`.

### Dimensions

| What | Metres | Source | Confidence |
|---|---|---|---|
| Main rotor diameter | 8.36 | Vertipedia MD 530F: 8.38 m (rounded to 8.36) | published |
| Tail rotor diameter | 1.44 | MH-6M four-blade tail rotor, scaled from the MH-6 photo | estimate |
| Overall length, rotors turning | 9.85 | GlobalAir MD 530F: 9.94 m; MH-6M listed 9.80 to 9.94 m | derived |
| Cabin width outside | 1.42 | 4 ft 6 in inside (GlobalAir) plus structure; matches the AH-6 front photo | derived |
| Height over rotor hub | 2.62 | GlobalAir MD 530F: 2.67 m; MH-6M about 2.6 m | derived |
| Skid track | 1.92 | measured from the AH-6 front photo | estimate |
| Blade chord | 0.171 | Vertipedia MD 530F | published |
| Pilot eye point above the floor | 1 | standard seated eye height for a 1.80 m pilot | derived |
| Multifunction display glass | 0.203 | 6 by 8 inch display units | derived |
| Stores plank span | 3.04 | scaled from the AH-6 front photo (outer store 1.33 m from the centreline) | estimate |
| Rocket pod | 1.26 | seven-tube 70 mm launcher class: about 1.26 x .25 m, unnamed generic design | estimate |
| Rotary gun length | 0.8 | six-barrel 7.62 mm class: about .80 m, generic design | estimate |

### Airframe mesh and levels of detail

| File | Level | Triangles | Material slots |
|---|---|---|---|
| `Meshes/SK_AH6.fbx` | LOD0 | 226,935 | 7 |
| `LODs/SK_AH6_LOD1.fbx` | LOD1 | 111,098 | 7 |
| `LODs/SK_AH6_LOD2.fbx` | LOD2 | 30,854 | 7 |
| `LODs/SK_AH6_LOD3.fbx` | LOD3 | 6,992 | 7 |

All four files hold the same skeleton. Doors, seats, stores and other removable parts are not in them: those are the modules below.

### Skeleton

Pivots in cm from the ground origin, Unreal axes. The axis is what the bone turns about or slides along. It is the bone's local Y in the FBX.

```
Root
  Fuselage  pivot (0.0, 0.0, 130.0)  axis (1.00, 0.00, 0.00)
    Rotor_Main  pivot (0.0, 0.0, 250.0)  axis (0.00, 0.00, 1.00)
      Blade_Main_1  pivot (13.0, 0.0, 250.0)  axis (1.00, 0.00, 0.00)
      Blade_Main_2  pivot (6.5, -11.3, 250.0)  axis (0.50, -0.87, 0.00)
      Blade_Main_3  pivot (-6.5, -11.3, 250.0)  axis (-0.50, -0.87, 0.00)
      Blade_Main_4  pivot (-13.0, 0.0, 250.0)  axis (-1.00, 0.00, 0.00)
      Blade_Main_5  pivot (-6.5, 11.3, 250.0)  axis (-0.50, 0.87, 0.00)
      Blade_Main_6  pivot (6.5, 11.3, 250.0)  axis (0.50, 0.87, 0.00)
      Swashplate_Rotating  pivot (0.0, 0.0, 227.0)  axis (0.00, 0.00, 1.00)
    Swashplate_Fixed  pivot (0.0, 0.0, 223.5)  axis (0.00, 0.00, 1.00)
    Rotor_Tail  pivot (-495.0, -34.0, 186.0)  axis (0.00, -1.00, 0.00)
      Blade_Tail_1  pivot (-495.0, -36.8, 191.0)  axis (0.00, 0.00, 1.00)
      Blade_Tail_2  pivot (-495.0, -36.8, 181.0)  axis (0.00, 0.00, -1.00)
      Blade_Tail_3  pivot (-490.9, -31.2, 188.9)  axis (0.82, 0.00, 0.57)
      Blade_Tail_4  pivot (-499.1, -31.2, 183.1)  axis (-0.82, 0.00, -0.57)
    Door_Left  pivot (98.5, -62.6, 135.0)  axis (0.00, 0.00, 1.00)
    Door_Left_Rear  pivot (2.6, -70.6, 135.0)  axis (0.00, 0.00, 1.00)
    EngineDoor_Left  pivot (-120.0, -43.0, 136.0)  axis (1.00, 0.00, 0.00)
    Door_Right  pivot (98.5, 62.6, 135.0)  axis (0.00, 0.00, 1.00)
    Door_Right_Rear  pivot (2.6, 70.6, 135.0)  axis (0.00, 0.00, 1.00)
    EngineDoor_Right  pivot (-120.0, 43.0, 136.0)  axis (1.00, 0.00, 0.00)
    Control_Cyclic  pivot (69.0, 33.0, 85.0)  axis (0.00, -1.00, 0.00)
    Control_Collective  pivot (8.5, 6.8, 90.5)  axis (0.00, 1.00, 0.00)
    Pedal_Left  pivot (115.0, 25.0, 87.4)  axis (0.00, -1.00, 0.00)
    Pedal_Right  pivot (115.0, 38.0, 87.4)  axis (0.00, -1.00, 0.00)
    Control_Cyclic_Copilot  pivot (69.0, -33.0, 85.0)  axis (0.00, -1.00, 0.00)
    Control_Collective_Copilot  pivot (8.5, -59.1, 94.5)  axis (0.00, 1.00, 0.00)
    Pedal_Left_Copilot  pivot (115.0, -38.0, 87.4)  axis (0.00, -1.00, 0.00)
    Pedal_Right_Copilot  pivot (115.0, -25.0, 87.4)  axis (0.00, -1.00, 0.00)
    GunBarrels_Left  pivot (42.0, -93.0, 70.0)  axis (1.00, 0.00, 0.00)
    GunBarrels_Right  pivot (42.0, 93.0, 70.0)  axis (1.00, 0.00, 0.00)
    Sensor_Yaw  pivot (153.0, 0.0, 69.0)  axis (0.00, 0.00, 1.00)
      Sensor_Pitch  pivot (153.0, 0.0, 50.0)  axis (0.00, -1.00, 0.00)
```

### Controls

How the clips drive the bones. Use this if you pose bones by code instead of playing a clip. The value is multiplied by the ratio. `rot` is degrees about the axis, `loc` is metres along it.

| Control | Moves | Range |
|---|---|---|
| door_left | Door_Left rot x-1 | 0 to 105 |
| door_left_rear | Door_Left_Rear rot x-1 | 0 to 110 |
| engine_door_left | EngineDoor_Left rot x1 | 0 to 100 |
| door_right | Door_Right rot x1 | 0 to 105 |
| door_right_rear | Door_Right_Rear rot x1 | 0 to 110 |
| engine_door_right | EngineDoor_Right rot x-1 | 0 to 100 |
| rotor | Rotor_Main rot x1 | free |
| rotor_tail | Rotor_Tail rot x1 | free |
| blade_pitch | Blade_Main_1 rot x1, Blade_Main_2 rot x1, Blade_Main_3 rot x1, Blade_Main_4 rot x1, Blade_Main_5 rot x1, Blade_Main_6 rot x1, Swashplate_Fixed loc x0.0017, Swashplate_Rotating loc x0.0017 | -2 to 12 |
| tail_pitch | Blade_Tail_1 rot x1, Blade_Tail_2 rot x1, Blade_Tail_3 rot x1, Blade_Tail_4 rot x1 | -12 to 20 |
| cyclic_pitch | Control_Cyclic rot x1, Control_Cyclic_Copilot rot x1 | -11 to 11 |
| cyclic_roll | Control_Cyclic rot x1, Control_Cyclic_Copilot rot x1 | -10 to 10 |
| collective | Control_Collective rot x0.22, Control_Collective_Copilot rot x0.22 | 0 to 100 |
| pedals | Pedal_Left rot x-13, Pedal_Right rot x13, Pedal_Left_Copilot rot x-13, Pedal_Right_Copilot rot x13 | -1 to 1 |
| gun_spin_left | GunBarrels_Left rot x1 | free |
| gun_spin_right | GunBarrels_Right rot x1 | free |
| sensor_yaw | Sensor_Yaw rot x1 | -170 to 170 |
| sensor_pitch | Sensor_Pitch rot x1 | -20 to 100 |

### Animation clips

In `Animations/`, one file per clip, skeleton only, 30 frames per second.

| File | Frames | Seconds | Loop | What happens |
|---|---|---|---|---|
| `A_AH6_Rotor_Startup.fbx` | 360 | 12.0 | no | Standstill to full speed; ends in phase with Rotor_Operating |
| `A_AH6_Rotor_Idle.fbx` | 40 | 1.333 | yes | Ground idle loop, half speed |
| `A_AH6_Rotor_Operating.fbx` | 36 | 1.2 | yes | Flight speed loop; pair with the blur meshes |
| `A_AH6_Rotor_Shutdown.fbx` | 480 | 16.0 | no | Full speed to standstill |
| `A_AH6_Door_Left_Open.fbx` | 30 | 1.0 | no | Left front door opens |
| `A_AH6_Door_Left_Close.fbx` | 30 | 1.0 | no | Left front door closes |
| `A_AH6_Door_Left_Rear_Open.fbx` | 30 | 1.0 | no | Left rear door opens |
| `A_AH6_Door_Left_Rear_Close.fbx` | 30 | 1.0 | no | Left rear door closes |
| `A_AH6_Door_Right_Open.fbx` | 30 | 1.0 | no | Right front door opens |
| `A_AH6_Door_Right_Close.fbx` | 30 | 1.0 | no | Right front door closes |
| `A_AH6_Door_Right_Rear_Open.fbx` | 30 | 1.0 | no | Right rear door opens |
| `A_AH6_Door_Right_Rear_Close.fbx` | 30 | 1.0 | no | Right rear door closes |
| `A_AH6_EngineDoors_Open.fbx` | 45 | 1.5 | no | Engine bay doors open for maintenance |
| `A_AH6_Controls_Check.fbx` | 120 | 4.0 | no | Cyclic circle, collective up and down, pedals left and right |
| `A_AH6_Gun_Spin.fbx` | 30 | 1.0 | yes | Barrel clusters turning, loop. Visual only |
| `A_AH6_Sensor_Scan.fbx` | 180 | 6.0 | yes | Sensor ball searching left and right |

### Removable parts

Static meshes, each with its own simple collision. Lighter versions are in `LODs/` as `_LOD1` and `_LOD2`. Attach each file to the attachment point or bone named here, with no offset.

| File | Attach to | Triangles LOD 0/1/2 | Size cm | What it is |
|---|---|---|---|---|
| `ModularParts/SM_AH6_Door_Left` | socket `Door_Left_Mount` | 8,852 / 3,980 / 1,182 | 98 x 35 x 99 | Removable left front door |
| `ModularParts/SM_AH6_Door_Left_Rear` | socket `Door_Left_Rear_Mount` | 7,716 / 3,472 / 1,024 | 83 x 25 x 94 | Removable left rear door |
| `ModularParts/SM_AH6_Door_Right` | socket `Door_Right_Mount` | 8,852 / 3,980 / 1,182 | 98 x 35 x 99 | Removable right front door |
| `ModularParts/SM_AH6_Door_Right_Rear` | socket `Door_Right_Rear_Mount` | 7,716 / 3,472 / 1,024 | 83 x 25 x 94 | Removable right rear door |
| `ModularParts/SM_AH6_WireCutter_Lower` | socket `WireCutter_Mount` | 372 / 166 / 52 | 57 x 33 x 33 | Lower wire-strike cutter. Take it off when a sensor ball is fitted |
| `ModularParts/SM_AH6_Seat_Pilot` | socket `Seat_Pilot_Mount` | 9,088 / 4,087 / 910 | 59 x 47 x 88 | Removable pilot seat with armour, struts and harness |
| `ModularParts/SM_AH6_Seat_Copilot` | socket `Seat_Copilot_Mount` | 9,088 / 4,086 / 910 | 59 x 47 x 88 | Removable copilot seat with armour, struts and harness |
| `ModularParts/SM_AH6_Bench_Rear` | socket `Bench_Rear_Mount` | 5,628 / 2,530 / 682 | 44 x 101 x 80 | Removable folding bench for two in the rear cabin |
| `ModularParts/SM_AH6_Stores_Planks` | socket `Planks_Mount` | 13,940 / 6,272 / 1,592 | 44 x 306 x 28 | Cross beam with four stations. Needed for guns and pods; rear doors must be off |
| `ModularParts/SM_AH6_Gun_Left` | socket `Station_Inner_Left` | 8,332 / 3,748 / 1,138 | 56 x 62 x 46 | Six-barrel gun with motor, cradle and feed chute. The barrel cluster turns on its own bone |
| `ModularParts/SM_AH6_Gun_Left_GunBarrels_Left` | bone `GunBarrels_Left`, keep world rotation at rest | 2,536 / 1,140 / 354 | 55 x 10 x 10 | Six-barrel gun with motor, cradle and feed chute. The barrel cluster turns on its own bone |
| `ModularParts/SM_AH6_RocketPod_Left` | socket `Station_Outer_Left` | 9,112 / 4,100 / 1,274 | 127 x 26 x 33 | Seven-tube rocket pod |
| `ModularParts/SM_AH6_MissileRack_Left` | socket `Station_Outer_Left` | 8,040 / 3,618 / 1,124 | 154 x 55 x 41 | Two-rail rack with two guided weapon shapes |
| `ModularParts/SM_AH6_Armor_Left` | socket `Armor_Left_Mount` | 3,286 / 1,478 / 412 | 90 x 23 x 45 | Bolt-on ballistic side panel for the crew, used with the front doors off |
| `ModularParts/SM_AH6_Gun_Right` | socket `Station_Inner_Right` | 8,332 / 3,748 / 1,138 | 56 x 62 x 46 | Six-barrel gun with motor, cradle and feed chute. The barrel cluster turns on its own bone |
| `ModularParts/SM_AH6_Gun_Right_GunBarrels_Right` | bone `GunBarrels_Right`, keep world rotation at rest | 2,536 / 1,140 / 354 | 55 x 10 x 10 | Six-barrel gun with motor, cradle and feed chute. The barrel cluster turns on its own bone |
| `ModularParts/SM_AH6_RocketPod_Right` | socket `Station_Outer_Right` | 9,112 / 4,100 / 1,274 | 127 x 26 x 33 | Seven-tube rocket pod |
| `ModularParts/SM_AH6_MissileRack_Right` | socket `Station_Outer_Right` | 8,040 / 3,618 / 1,124 | 154 x 55 x 41 | Two-rail rack with two guided weapon shapes |
| `ModularParts/SM_AH6_Armor_Right` | socket `Armor_Right_Mount` | 3,286 / 1,478 / 412 | 90 x 23 x 45 | Bolt-on ballistic side panel for the crew, used with the front doors off |
| `ModularParts/SM_AH6_Ammo_Containers` | socket `Ammo_Mount` | 7,360 / 3,312 / 942 | 47 x 101 x 44 | Two ammunition containers with feed chutes to the guns, on the cabin floor |
| `ModularParts/SM_AH6_Sensor_Ball` | socket `Sensor_Mount` | 396 / 178 / 54 | 32 x 30 x 8 | Stabilised day and infrared sensor ball |
| `ModularParts/SM_AH6_Sensor_Ball_Sensor_Pitch` | bone `Sensor_Pitch`, keep world rotation at rest | 6,128 / 2,756 / 830 | 30 x 26 x 30 | Stabilised day and infrared sensor ball |
| `ModularParts/SM_AH6_Sensor_Ball_Sensor_Yaw` | bone `Sensor_Yaw`, keep world rotation at rest | 1,944 / 874 / 190 | 28 x 36 x 25 | Stabilised day and infrared sensor ball |
| `ModularParts/SM_AH6_Blur_Main` | bone `Rotor_Main`, keep world rotation at rest | 384 | 836 x 836 x 0 | rotor blur disc |
| `ModularParts/SM_AH6_Blur_Tail` | bone `Rotor_Tail`, keep world rotation at rest | 256 | 144 x 0 x 144 | rotor blur disc |

### Configurations

| Name | Parts fitted | Use |
|---|---|---|
| Clean | Seat_Pilot, Seat_Copilot, Door_Left, Door_Right, Door_Left_Rear, Door_Right_Rear, Sensor_Ball | Configuration 1: attack airframe without stores |
| Gun | Seat_Pilot, Seat_Copilot, Stores_Planks, Ammo_Containers, Sensor_Ball, Gun_Left, Gun_Right, Armor_Left, Armor_Right | Configuration 2: a gun on both inner stations |
| Mixed | Seat_Pilot, Seat_Copilot, Stores_Planks, Ammo_Containers, Sensor_Ball, Gun_Left, Gun_Right, Armor_Left, Armor_Right, RocketPod_Right, MissileRack_Left | Configuration 3: guns inside, rocket pod on the right and guided weapon rack on the left |
| Rockets | Seat_Pilot, Seat_Copilot, Stores_Planks, Ammo_Containers, Sensor_Ball, Gun_Left, Gun_Right, Armor_Left, Armor_Right, RocketPod_Left, RocketPod_Right | Guns inside, rocket pods on both sides |

### Attachment points

Position in cm and rotation as roll, pitch, yaw in degrees, both from the ground origin in Unreal axes with everything at rest. The CSV also has each one relative to its bone, which is what a socket on the skeleton needs.

| Name | Bone | Position | Rotation | Purpose |
|---|---|---|---|---|
| `Door_Left_Mount` | Door_Left | 98.5, -62.6, 135.0 | 0.0, 0.0, 0.0 | Left door hinge: the door module attaches here and swings with the bone |
| `Door_Left_Rear_Mount` | Door_Left_Rear | 2.6, -70.6, 135.0 | 0.0, 0.0, 0.0 | Left rear door hinge: the door module attaches here and swings with the bone |
| `Door_Right_Mount` | Door_Right | 98.5, 62.6, 135.0 | 0.0, 0.0, 0.0 | Right door hinge: the door module attaches here and swings with the bone |
| `Door_Right_Rear_Mount` | Door_Right_Rear | 2.6, 70.6, 135.0 | 0.0, 0.0, 0.0 | Right rear door hinge: the door module attaches here and swings with the bone |
| `WireCutter_Mount` | Fuselage | 130.0, 0.0, 68.0 | 0.0, 0.0, 0.0 | Lower wire-strike cutter under the nose |
| `NavLight_L` | Fuselage | -83.5, -61.1, 105.0 | 0.0, 0.0, -90.0 | Red navigation light |
| `NavLight_R` | Fuselage | -83.5, 61.1, 105.0 | 0.0, 0.0, 90.0 | Green navigation light |
| `NavLight_Tail` | Fuselage | -493.0, 0.0, 290.0 | 0.0, 0.0, 180.0 | White tail light |
| `AntiCollision_Tail` | Fuselage | -458.5, 0.0, 143.0 | 0.0, 0.0, 180.0 | Red flashing beacon |
| `LandingLight` | Fuselage | 190.0, 0.0, 97.0 | 0.0, -12.0, 0.0 | Landing light beam origin, pointing forward and down |
| `Engine_Exhaust` | Fuselage | -190.0, 0.0, 117.0 | 0.0, 0.0, 180.0 | Exhaust heat haze and smoke, pointing aft |
| `Engine_Intake` | Fuselage | 30.0, 0.0, 215.0 | 0.0, 0.0, 0.0 | Air intake |
| `RotorWash` | Root | 0.0, 0.0, 0.0 | 0.0, 0.0, 0.0 | Rotor wash dust, on the ground under the main rotor |
| `Audio_Rotor_Main` | Fuselage | 0.0, 0.0, 250.0 | 0.0, 0.0, 0.0 | Main rotor sound |
| `Audio_Rotor_Tail` | Fuselage | -495.0, -34.0, 186.0 | 0.0, 0.0, 0.0 | Tail rotor sound |
| `Audio_Engine` | Fuselage | -110.0, 0.0, 125.0 | 0.0, 0.0, 0.0 | Engine sound |
| `Audio_Cockpit` | Fuselage | 50.0, 0.0, 160.0 | 0.0, 0.0, 0.0 | Cockpit interior sound |
| `ThirdPersonCamera` | Root | -950.0, 0.0, 420.0 | 0.0, -12.0, 0.0 | Reference position for the chase camera |
| `SkidContact_FL` | Root | 150.0, -96.0, 0.0 | 0.0, 0.0, 0.0 | Skid ground contact |
| `SkidContact_FR` | Root | 150.0, 96.0, 0.0 | 0.0, 0.0, 0.0 | Skid ground contact |
| `SkidContact_RL` | Root | -60.0, -96.0, 0.0 | 0.0, 0.0, 0.0 | Skid ground contact |
| `SkidContact_RR` | Root | -60.0, 96.0, 0.0 | 0.0, 0.0, 0.0 | Skid ground contact |
| `Maintenance_Engine` | Root | -145.0, -95.0, 0.0 | 0.0, 0.0, 90.0 | Standing point for engine work, facing the engine door |
| `Maintenance_Rotor` | Root | -35.0, -95.0, 0.0 | 0.0, 0.0, 90.0 | Standing point for rotor head work |
| `Maintenance_TailRotor` | Root | -495.0, -125.0, 0.0 | 0.0, 0.0, 90.0 | Standing point at the tail rotor |
| `Maintenance_Fuel` | Root | -95.0, 115.0, 0.0 | 0.0, 0.0, -90.0 | Refuelling point, right side |
| `Seat_Pilot_Mount` | Fuselage | 3.2, 33.0, 96.0 | 0.0, 0.0, 0.0 | Pilot seat hangs here: on the guide tubes of the bulkhead |
| `Pilot` | Fuselage | 37.2, 33.0, 110.5 | 0.0, 0.0, 0.0 | Pilot hip point, facing forward |
| `PilotCamera` | Fuselage | 47.0, 33.0, 180.0 | 0.0, 0.0, 0.0 | Pilot first-person eye point |
| `Pilot_Entry` | Root | 55.0, 135.0, 0.0 | 0.0, 0.0, -90.0 | Standing point outside the pilot door, facing the seat |
| `Pilot_Exit` | Root | 45.0, 145.0, 0.0 | 0.0, 0.0, 90.0 | Where the pilot stands after leaving, facing away |
| `PilotHand_Cyclic` | Control_Cyclic | 67.8, 33.0, 125.0 | 0.0, 0.0, 0.0 | Pilot right hand on the stick grip |
| `PilotHand_Collective` | Control_Collective | 43.0, 6.8, 102.3 | 0.0, 17.0, 0.0 | Pilot left hand on the twist grip |
| `PilotFoot_L` | Pedal_Left | 111.5, 25.0, 96.5 | 0.0, 34.0, 0.0 | Pilot left foot on the pedal |
| `PilotFoot_R` | Pedal_Right | 111.5, 38.0, 96.5 | 0.0, 34.0, 0.0 | Pilot right foot on the pedal |
| `Seat_Copilot_Mount` | Fuselage | 3.2, -33.0, 96.0 | 0.0, 0.0, 0.0 | Copilot seat hangs here: on the guide tubes of the bulkhead |
| `Copilot` | Fuselage | 37.2, -33.0, 110.5 | 0.0, 0.0, 0.0 | Copilot hip point, facing forward |
| `CopilotCamera` | Fuselage | 47.0, -33.0, 180.0 | 0.0, 0.0, 0.0 | Copilot first-person eye point |
| `Copilot_Entry` | Root | 55.0, -135.0, 0.0 | 0.0, 0.0, 90.0 | Standing point outside the copilot door, facing the seat |
| `Copilot_Exit` | Root | 45.0, -145.0, 0.0 | 0.0, 0.0, -90.0 | Where the copilot stands after leaving, facing away |
| `CopilotHand_Cyclic` | Control_Cyclic_Copilot | 67.8, -33.0, 125.0 | 0.0, 0.0, 0.0 | Copilot right hand on the stick grip |
| `CopilotHand_Collective` | Control_Collective_Copilot | 43.0, -59.1, 106.3 | 0.0, 17.0, 0.0 | Copilot left hand on the twist grip |
| `CopilotFoot_L` | Pedal_Left_Copilot | 111.5, -38.0, 96.5 | 0.0, 34.0, 0.0 | Copilot left foot on the pedal |
| `CopilotFoot_R` | Pedal_Right_Copilot | 111.5, -25.0, 96.5 | 0.0, 34.0, 0.0 | Copilot right foot on the pedal |
| `Bench_Rear_Mount` | Fuselage | -78.0, 0.0, 106.0 | 0.0, 0.0, 0.0 | Folding rear bench, hinged on the aft wall |
| `PanelLight` | Fuselage | 93.0, 0.0, 148.5 | 0.0, -60.0, 0.0 | Soft light under the glare shield, shining down the instrument panel |
| `CabinLight` | Fuselage | -40.0, 0.0, 190.0 | 180.0, -90.0, -180.0 | Rear cabin dome light, shining down |
| `Cabin_Interact_Console` | Fuselage | 80.0, 0.0, 112.0 | 0.0, 0.0, 180.0 | Avionics and radios |
| `Cabin_Interact_Overhead` | Fuselage | 72.0, 0.0, 190.0 | 0.0, 0.0, 180.0 | Start switches and circuit breakers |
| `Cabin_Interact_Ammo` | Fuselage | -34.0, 0.0, 80.0 | 0.0, 0.0, 0.0 | Clear floor between the tie-downs: ammunition boxes or cargo |
| `Cabin_Seat_L` | Fuselage | -57.0, -24.0, 119.0 | 0.0, 0.0, 0.0 | Passenger hip point on the rear bench |
| `Cabin_Seat_R` | Fuselage | -57.0, 24.0, 119.0 | 0.0, 0.0, 0.0 | Passenger hip point on the rear bench |
| `Planks_Mount` | Fuselage | -15.0, 0.0, 90.5 | 0.0, 0.0, 0.0 | Stores plank through the rear cabin; carries every wing store |
| `Station_Inner_Left` | Fuselage | -15.0, -93.0, 85.0 | 0.0, 0.0, 0.0 | Left inner station: gun |
| `Station_Outer_Left` | Fuselage | -15.0, -136.0, 85.0 | 0.0, 0.0, 0.0 | Left outer station: rocket pod or guided weapon rack |
| `Muzzle_Gun_Left` | Fuselage | 80.0, -93.0, 70.0 | 0.0, 0.0, 0.0 | Left gun muzzle, firing direction along +X. Visual reference only |
| `CaseEject_Left` | Fuselage | 10.0, -93.0, 56.0 | -180.0, 90.0, -180.0 | Left case ejection, pointing down |
| `Muzzle_Pod_Left` | Fuselage | 51.0, -136.0, 65.0 | 0.0, 0.0, 0.0 | Left rocket pod face |
| `Muzzle_Rail_Left` | Fuselage | 60.0, -136.0, 61.0 | 0.0, 0.0, 0.0 | Left guided weapon rack, forward end |
| `Armor_Left_Mount` | Fuselage | 56.0, -70.0, 92.0 | 0.0, 0.0, 0.0 | Crew side armour panel |
| `Station_Inner_Right` | Fuselage | -15.0, 93.0, 85.0 | 0.0, 0.0, 0.0 | Right inner station: gun |
| `Station_Outer_Right` | Fuselage | -15.0, 136.0, 85.0 | 0.0, 0.0, 0.0 | Right outer station: rocket pod or guided weapon rack |
| `Muzzle_Gun_Right` | Fuselage | 80.0, 93.0, 70.0 | 0.0, 0.0, 0.0 | Right gun muzzle, firing direction along +X. Visual reference only |
| `CaseEject_Right` | Fuselage | 10.0, 93.0, 56.0 | -180.0, 90.0, -180.0 | Right case ejection, pointing down |
| `Muzzle_Pod_Right` | Fuselage | 51.0, 136.0, 65.0 | 0.0, 0.0, 0.0 | Right rocket pod face |
| `Muzzle_Rail_Right` | Fuselage | 60.0, 136.0, 61.0 | 0.0, 0.0, 0.0 | Right guided weapon rack, forward end |
| `Armor_Right_Mount` | Fuselage | 56.0, 70.0, 92.0 | 0.0, 0.0, 0.0 | Crew side armour panel |
| `Ammo_Mount` | Fuselage | -40.0, 0.0, 80.0 | 0.0, 0.0, 0.0 | Rear cabin floor |
| `Sensor_Mount` | Fuselage | 153.0, 0.0, 69.0 | 0.0, 0.0, 0.0 | Sensor ball under the nose |
| `SensorCamera` | Sensor_Pitch | 169.5, 0.0, 50.0 | 0.0, 0.0, 0.0 | View through the sensor |

### Collision of the airframe

- `Collision/SM_AH6_Collision.fbx`, on bone `Root`, 20 convex pieces: Cabin floor and belly, Nose, Upper glazing, Roof, Post between the doors (2), Skid strut (4), Skid tube (2), Engine bay, Mast fairing, Boom fairing, Tail boom, Upper fin, Lower fin, Tailplane, Rotor mast and hub

### Materials and textures

| Material slot | Texture folder | Pixels | Maps | MB in memory | Used on |
|---|---|---|---|---|---|
| `M_LittleBird_hull` | `Shared/Textures/` | 4096 | BaseColor_Black, BaseColor_DesertTan, BaseColor_OliveDrab, Emissive, Mask, Normal, ORM, Tint | 112 | Cabin shell, doors, nose, engine doors |
| `M_LittleBird_tail` | `Shared/Textures/` | 4096 | BaseColor_Black, BaseColor_DesertTan, BaseColor_OliveDrab, Emissive, Mask, Normal, ORM, Tint | 112 | Boom, fins, tailplane, mast fairing, skids and struts |
| `M_LittleBird_rotor` | `Shared/Textures/` | 4096 | BaseColor, Normal, ORM | 67 | Main and tail rotor, hub, controls |
| `M_LittleBird_engine` | `Shared/Textures/` | 2048 | BaseColor, Normal, ORM | 17 | Engine bay, exhaust and small hardware |
| `M_LittleBird_cockpit` | `Shared/Textures/` | 4096 | BaseColor, Emissive, Normal, ORM | 89 | Cockpit and rear cabin: seats, controls, floor, bulkhead, inside of shell and doors |
| `M_LittleBird_panel` | `Shared/Textures/` | 4096 | BaseColor, Emissive, Normal, ORM | 89 | Instrument panel, pedestal, overhead breakers: dials, displays, legends |
| `M_AH6_stores` | `AH6_KillerEgg/Textures/` | 4096 | BaseColor_Black, BaseColor_DesertTan, BaseColor_OliveDrab, Mask, Normal, ORM, Tint | 89 | Planks, guns, pods, ammunition, armour |
| `M_AH6_sensor` | `AH6_KillerEgg/Textures/` | 2048 | BaseColor_Black, BaseColor_DesertTan, BaseColor_OliveDrab, Mask, Normal, ORM, Tint | 22 | Sensor ball |

Memory is an estimate for one paint scheme with block compression at one byte per pixel plus mips, without the optional tint maps: about 598 MB for this asset at full size. `M_Glass`, `M_Glass_Dark` and `M_RotorBlur` have no textures; see the material chapter.


## CH-47F Chinook

Folder `CH47_Chinook/`. Complete data: `Documentation/CH47_manifest.json`, all attachment points also in `Documentation/CH47_AttachPoints.csv`. Editable source: `Blender/CH47_Source.blend`.

### Dimensions

| What | Metres | Source | Confidence |
|---|---|---|---|
| rotor_diameter | 18.29 | Boeing CH-47F published figures and the Vertipedia three-view | published |
| fuselage_length | 15.88 | Boeing CH-47F published figures and the Vertipedia three-view | published |
| width_over_pods | 3.78 | Boeing CH-47F published figures and the Vertipedia three-view | published |
| wheel_radius | 0.33 | measured from the three-view | derived |
| shell_thickness | 0.04 | skin, stringer and inner sheet | estimate |
| Pilot eye point above the cabin floor | 1.53 | set for a view over the nose; heel platforms 0.30 m above the aisle | estimate |

### Airframe mesh and levels of detail

| File | Level | Triangles | Material slots |
|---|---|---|---|
| `Meshes/SK_CH47.fbx` | LOD0 | 549,769 | 12 |
| `LODs/SK_CH47_LOD1.fbx` | LOD1 | 262,930 | 12 |
| `LODs/SK_CH47_LOD2.fbx` | LOD2 | 81,077 | 12 |
| `LODs/SK_CH47_LOD3.fbx` | LOD3 | 13,563 | 12 |

All four files hold the same skeleton. Doors, seats, stores and other removable parts are not in them: those are the modules below.

### Skeleton

Pivots in cm from the ground origin, Unreal axes. The axis is what the bone turns about or slides along. It is the bone's local Y in the FBX.

```
Root
  Fuselage  pivot (-9.2, 0.0, 209.8)  axis (1.00, 0.00, 0.04)
    Rotor_Front  pivot (572.8, 0.0, 475.4)  axis (0.11, 0.00, 0.99)
      Swashplate_Front_Rotating  pivot (567.7, 0.0, 430.7)  axis (0.11, 0.00, 0.99)
      Blade_Front_1  pivot (572.8, 0.0, 475.4)  axis (0.50, -0.87, -0.06)
      Blade_Front_2  pivot (572.8, 0.0, 475.4)  axis (-0.99, 0.00, 0.11)
      Blade_Front_3  pivot (572.8, 0.0, 475.4)  axis (0.50, 0.87, -0.06)
    Swashplate_Front_Fixed  pivot (566.6, 0.0, 420.8)  axis (0.11, 0.00, 0.99)
    Rotor_Rear  pivot (-618.7, 0.0, 576.6)  axis (0.03, 0.00, 1.00)
      Swashplate_Rear_Rotating  pivot (-619.9, 0.0, 531.6)  axis (0.03, 0.00, 1.00)
      Blade_Rear_1  pivot (-618.7, 0.0, 576.6)  axis (0.50, -0.87, 0.01)
      Blade_Rear_2  pivot (-618.7, 0.0, 576.6)  axis (-1.00, 0.00, 0.03)
      Blade_Rear_3  pivot (-618.7, 0.0, 576.6)  axis (0.50, 0.87, 0.01)
    Swashplate_Rear_Fixed  pivot (-620.2, 0.0, 521.6)  axis (0.03, 0.00, 1.00)
    Door_Right  pivot (466.4, 111.5, 299.1)  axis (1.00, 0.00, 0.04)
    Door_Right_Lower  pivot (474.0, 121.5, 125.3)  axis (1.00, 0.00, 0.04)
    Door_Left_Cockpit  pivot (698.2, -115.5, 196.6)  axis (-0.45, 0.00, 0.89)
    Door_Right_Cockpit  pivot (698.2, 115.5, 196.6)  axis (-0.45, 0.00, 0.89)
    LandingGear_FL  pivot (210.5, -160.0, 38.2)  axis (0.04, 0.00, 1.00)
      Wheel_FL  pivot (210.8, -160.0, 32.2)  axis (0.00, -1.00, 0.00)
      TorqueLink_Lower_FL  pivot (202.6, -160.0, 37.3)  axis (-0.78, 0.00, 0.63)
    TorqueLink_Upper_FL  pivot (201.3, -160.0, 66.3)  axis (-0.72, 0.00, -0.69)
    Swivel_RL  pivot (-476.8, -152.0, 77.6)  axis (0.04, 0.00, 1.00)
      LandingGear_RL  pivot (-475.1, -152.0, 38.6)  axis (0.04, 0.00, 1.00)
        Wheel_RL  pivot (-484.9, -170.0, 32.2)  axis (0.00, -1.00, 0.00)
        TorqueLink_Lower_RL  pivot (-468.1, -152.0, 41.4)  axis (0.76, 0.00, 0.65)
      TorqueLink_Upper_RL  pivot (-469.2, -152.0, 67.4)  axis (0.81, 0.00, -0.58)
    LandingGear_FR  pivot (210.5, 160.0, 38.2)  axis (0.04, 0.00, 1.00)
      Wheel_FR  pivot (210.8, 160.0, 32.2)  axis (0.00, -1.00, 0.00)
      TorqueLink_Lower_FR  pivot (202.6, 160.0, 37.3)  axis (-0.78, 0.00, 0.63)
    TorqueLink_Upper_FR  pivot (201.3, 160.0, 66.3)  axis (-0.72, 0.00, -0.69)
    Swivel_RR  pivot (-476.8, 152.0, 77.6)  axis (0.04, 0.00, 1.00)
      LandingGear_RR  pivot (-475.1, 152.0, 38.6)  axis (0.04, 0.00, 1.00)
        Wheel_RR  pivot (-484.9, 170.0, 32.2)  axis (0.00, -1.00, 0.00)
        TorqueLink_Lower_RR  pivot (-468.1, 152.0, 41.4)  axis (0.76, 0.00, 0.65)
      TorqueLink_Upper_RR  pivot (-469.2, 152.0, 67.4)  axis (0.81, 0.00, -0.58)
    Ramp_Rear  pivot (-416.1, 0.0, 83.9)  axis (0.00, 1.00, 0.00)
      Ramp_Door  pivot (-476.6, 0.0, 524.0)  axis (0.00, 1.00, 0.00)
      Ramp_Toe  pivot (-644.6, 0.0, 138.8)  axis (0.00, 1.00, 0.00)
      Ramp_Rod_L  pivot (-506.1, -103.0, 115.6)  axis (0.16, 0.00, 0.99)
      Ramp_Rod_R  pivot (-506.1, 103.0, 115.6)  axis (0.16, 0.00, 0.99)
    Ramp_Ram_L  pivot (-486.7, -103.0, 235.0)  axis (-0.16, 0.00, -0.99)
    Ramp_Ram_R  pivot (-486.7, 103.0, 235.0)  axis (-0.16, 0.00, -0.99)
    Seat_L01_Fold  pivot (459.3, -107.0, 164.7)  axis (-1.00, 0.00, 0.04)
      Seat_L01_Leg  pivot (459.2, -64.0, 166.5)  axis (1.00, 0.00, 0.04)
    Seat_L02_Fold  pivot (409.3, -107.0, 162.5)  axis (-1.00, 0.00, 0.04)
      Seat_L02_Leg  pivot (409.2, -64.0, 164.3)  axis (1.00, 0.00, 0.04)
    Seat_L03_Fold  pivot (359.3, -107.0, 160.3)  axis (-1.00, 0.00, 0.04)
      Seat_L03_Leg  pivot (359.3, -64.0, 162.1)  axis (1.00, 0.00, 0.04)
    Seat_L04_Fold  pivot (303.9, -107.0, 157.9)  axis (-1.00, 0.00, 0.04)
      Seat_L04_Leg  pivot (303.8, -64.0, 159.7)  axis (1.00, 0.00, 0.04)
    Seat_L05_Fold  pivot (253.9, -107.0, 155.7)  axis (-1.00, 0.00, 0.04)
      Seat_L05_Leg  pivot (253.9, -64.0, 157.5)  axis (1.00, 0.00, 0.04)
    Seat_L06_Fold  pivot (204.0, -107.0, 153.5)  axis (-1.00, 0.00, 0.04)
      Seat_L06_Leg  pivot (203.9, -64.0, 155.3)  axis (1.00, 0.00, 0.04)
    Seat_L07_Fold  pivot (148.5, -107.0, 151.1)  axis (-1.00, 0.00, 0.04)
      Seat_L07_Leg  pivot (148.5, -64.0, 152.9)  axis (1.00, 0.00, 0.04)
    Seat_L08_Fold  pivot (98.6, -107.0, 148.9)  axis (-1.00, 0.00, 0.04)
      Seat_L08_Leg  pivot (98.5, -64.0, 150.7)  axis (1.00, 0.00, 0.04)
    Seat_L09_Fold  pivot (48.6, -107.0, 146.8)  axis (-1.00, 0.00, 0.04)
      Seat_L09_Leg  pivot (48.6, -64.0, 148.6)  axis (1.00, 0.00, 0.04)
    Seat_L10_Fold  pivot (-6.8, -107.0, 144.3)  axis (-1.00, 0.00, 0.04)
      Seat_L10_Leg  pivot (-6.9, -64.0, 146.1)  axis (1.00, 0.00, 0.04)
    Seat_L11_Fold  pivot (-56.8, -107.0, 142.2)  axis (-1.00, 0.00, 0.04)
      Seat_L11_Leg  pivot (-56.8, -64.0, 144.0)  axis (1.00, 0.00, 0.04)
    Seat_L12_Fold  pivot (-106.7, -107.0, 140.0)  axis (-1.00, 0.00, 0.04)
      Seat_L12_Leg  pivot (-106.8, -64.0, 141.8)  axis (1.00, 0.00, 0.04)
    Seat_R01_Fold  pivot (363.3, 107.0, 160.5)  axis (1.00, 0.00, 0.04)
      Seat_R01_Leg  pivot (363.3, 64.0, 162.3)  axis (-1.00, 0.00, 0.04)
    Seat_R02_Fold  pivot (313.4, 107.0, 158.3)  axis (1.00, 0.00, 0.04)
      Seat_R02_Leg  pivot (313.3, 64.0, 160.1)  axis (-1.00, 0.00, 0.04)
    Seat_R03_Fold  pivot (263.4, 107.0, 156.1)  axis (1.00, 0.00, 0.04)
      Seat_R03_Leg  pivot (263.4, 64.0, 157.9)  axis (-1.00, 0.00, 0.04)
    Seat_R04_Fold  pivot (208.0, 107.0, 153.7)  axis (1.00, 0.00, 0.04)
      Seat_R04_Leg  pivot (207.9, 64.0, 155.5)  axis (-1.00, 0.00, 0.04)
    Seat_R05_Fold  pivot (158.0, 107.0, 151.5)  axis (1.00, 0.00, 0.04)
      Seat_R05_Leg  pivot (158.0, 64.0, 153.3)  axis (-1.00, 0.00, 0.04)
    Seat_R06_Fold  pivot (108.1, 107.0, 149.4)  axis (1.00, 0.00, 0.04)
      Seat_R06_Leg  pivot (108.0, 64.0, 151.2)  axis (-1.00, 0.00, 0.04)
    Seat_R07_Fold  pivot (52.6, 107.0, 146.9)  axis (1.00, 0.00, 0.04)
      Seat_R07_Leg  pivot (52.6, 64.0, 148.7)  axis (-1.00, 0.00, 0.04)
    Seat_R08_Fold  pivot (2.7, 107.0, 144.8)  axis (1.00, 0.00, 0.04)
      Seat_R08_Leg  pivot (2.6, 64.0, 146.6)  axis (-1.00, 0.00, 0.04)
    Seat_R09_Fold  pivot (-47.3, 107.0, 142.6)  axis (1.00, 0.00, 0.04)
      Seat_R09_Leg  pivot (-47.3, 64.0, 144.4)  axis (-1.00, 0.00, 0.04)
    Seat_R10_Fold  pivot (-102.7, 107.0, 140.2)  axis (1.00, 0.00, 0.04)
      Seat_R10_Leg  pivot (-102.8, 64.0, 142.0)  axis (-1.00, 0.00, 0.04)
    Seat_R11_Fold  pivot (-152.7, 107.0, 138.0)  axis (1.00, 0.00, 0.04)
      Seat_R11_Leg  pivot (-152.7, 64.0, 139.8)  axis (-1.00, 0.00, 0.04)
    Seat_R12_Fold  pivot (-202.6, 107.0, 135.8)  axis (1.00, 0.00, 0.04)
      Seat_R12_Leg  pivot (-202.7, 64.0, 137.6)  axis (-1.00, 0.00, 0.04)
    Control_Cyclic  pivot (657.4, 53.0, 165.3)  axis (0.00, -1.00, 0.00)
    Control_Collective  pivot (622.6, 23.8, 183.3)  axis (0.00, 1.00, 0.00)
    Pedal_Left  pivot (686.4, 43.8, 167.3)  axis (0.00, -1.00, 0.00)
    Pedal_Right  pivot (686.4, 62.2, 167.3)  axis (0.00, -1.00, 0.00)
    Control_Cyclic_Copilot  pivot (657.4, -53.0, 165.3)  axis (0.00, -1.00, 0.00)
    Control_Collective_Copilot  pivot (622.6, -82.6, 183.3)  axis (0.00, 1.00, 0.00)
    Pedal_Left_Copilot  pivot (686.4, -62.2, 167.3)  axis (0.00, -1.00, 0.00)
    Pedal_Right_Copilot  pivot (686.4, -43.8, 167.3)  axis (0.00, -1.00, 0.00)
    Lever_EngineCondition_1  pivot (657.4, -2.2, 208.4)  axis (0.00, -1.00, 0.00)
    Lever_EngineCondition_2  pivot (657.4, 2.2, 208.4)  axis (0.00, -1.00, 0.00)
    Seat_Jump  pivot (586.5, -20.5, 173.2)  axis (1.00, 0.00, 0.04)
      Seat_Jump_Back  pivot (568.8, -26.7, 174.5)  axis (0.04, 0.00, 1.00)
```

### Controls

How the clips drive the bones. Use this if you pose bones by code instead of playing a clip. The value is multiplied by the ratio. `rot` is degrees about the axis, `loc` is metres along it.

| Control | Moves | Range |
|---|---|---|
| rotor | Rotor_Front rot x1, Rotor_Rear rot x-1 | free |
| blade_pitch | Blade_Front_1 rot x1, Blade_Front_2 rot x1, Blade_Front_3 rot x1, Swashplate_Front_Fixed loc x0.00497419, Swashplate_Front_Rotating loc x0.00497419, Blade_Rear_1 rot x-1, Blade_Rear_2 rot x-1, Blade_Rear_3 rot x-1 and 2 more | -4 to 12 |
| door_right | Door_Right rot x0.97 | 0 to 100 |
| door_right_lower | Door_Right_Lower rot x1.28 | 0 to 100 |
| door_left_cockpit | Door_Left_Cockpit rot x-1 | 0 to 75 |
| door_right_cockpit | Door_Right_Cockpit rot x1 | 0 to 75 |
| susp_front | LandingGear_FL loc x1, LandingGear_FR loc x1 | -0.1 to 0.1 |
| susp_rear | LandingGear_RL loc x1, LandingGear_RR loc x1 | -0.1 to 0.08 |
| susp_fl | LandingGear_FL loc x1 | -0.1 to 0.08 |
| susp_fr | LandingGear_FR loc x1 | -0.1 to 0.08 |
| susp_rl | LandingGear_RL loc x1 | -0.1 to 0.08 |
| susp_rr | LandingGear_RR loc x1 | -0.1 to 0.08 |
| wheel | Wheel_FL rot x1, Wheel_RL rot x1, Wheel_FR rot x1, Wheel_RR rot x1 | free |
| swivel | Swivel_RL rot x1, Swivel_RR rot x1 | free |
| ramp | Ramp_Rear rot x1 | 0 to 28.28 |
| ramp_door | Ramp_Door rot x1 | 0 to 23.85 |
| ramp_toe | Ramp_Toe rot x1 | 0 to 185.28 |
| seats_l | Seat_L01_Fold rot x1, Seat_L02_Fold rot x1, Seat_L03_Fold rot x1, Seat_L04_Fold rot x1, Seat_L05_Fold rot x1, Seat_L06_Fold rot x1, Seat_L07_Fold rot x1, Seat_L08_Fold rot x1 and 16 more | 0 to 87.0 |
| seats_r | Seat_R01_Fold rot x1, Seat_R02_Fold rot x1, Seat_R03_Fold rot x1, Seat_R04_Fold rot x1, Seat_R05_Fold rot x1, Seat_R06_Fold rot x1, Seat_R07_Fold rot x1, Seat_R08_Fold rot x1 and 16 more | 0 to 87.0 |
| cyclic_pitch | Control_Cyclic rot x1, Control_Cyclic_Copilot rot x1 | -9 to 9 |
| cyclic_roll | Control_Cyclic rot x1, Control_Cyclic_Copilot rot x1 | -8 to 8 |
| collective | Control_Collective rot x0.2, Control_Collective_Copilot rot x0.2 | 0 to 100 |
| pedals | Pedal_Left rot x-13, Pedal_Right rot x13, Pedal_Left_Copilot rot x-13, Pedal_Right_Copilot rot x13 | -1 to 1 |
| engine_condition_1 | Lever_EngineCondition_1 rot x0.6 | 0 to 100 |
| engine_condition_2 | Lever_EngineCondition_2 rot x0.6 | 0 to 100 |
| jump_seat | Seat_Jump rot x1 | 0 to 90 |
| jump_seat_back | Seat_Jump_Back rot x1 | 0 to 90 |

### Animation clips

In `Animations/`, one file per clip, skeleton only, 30 frames per second.

| File | Frames | Seconds | Loop | What happens |
|---|---|---|---|---|
| `A_CH47_Rotor_Startup.fbx` | 480 | 16.0 | no | both rotors from rest to flight speed, geared together |
| `A_CH47_Rotor_Idle.fbx` | 16 | 0.533 | yes | ground idle at half speed: one full turn |
| `A_CH47_Rotor_Operating.fbx` | 8 | 0.267 | yes | flight speed, 225 rpm: one full turn |
| `A_CH47_Rotor_Shutdown.fbx` | 480 | 16.0 | no | flight speed down to rest |
| `A_CH47_Suspension_Compress.fbx` | 36 | 1.2 | no | touchdown: oleos take the load and settle |
| `A_CH47_Wheels_Roll.fbx` | 30 | 1.0 | yes | wheels rolling forward, one turn |
| `A_CH47_Door_Right_Open.fbx` | 90 | 3.0 | no | upper hatch swings up inside, then the airstair folds down |
| `A_CH47_Door_Right_Close.fbx` | 90 | 3.0 | no | airstair up, then the upper hatch shuts |
| `A_CH47_Ramp_Open.fbx` | 240 | 8.0 | no | cargo door in, ramp to the ground, flaps out |
| `A_CH47_Ramp_Close.fbx` | 240 | 8.0 | no | reverse of Ramp_Open |
| `A_CH47_Ramp_Open_Level.fbx` | 150 | 5.0 | no | ramp level with the hold floor, flaps folded |
| `A_CH47_Seats_Fold.fbx` | 60 | 2.0 | no | fold both seat rows against the walls |
| `A_CH47_Seats_Deploy.fbx` | 60 | 2.0 | no | lower both seat rows |
| `A_CH47_Controls_Check.fbx` | 120 | 4.0 | no | Cyclic circle, thrust lever up and down, pedals left and right |
| `A_CH47_JumpSeat_Unfold.fbx` | 36 | 1.2 | no | Jump seat swings into the walk-through |

### Removable parts

Static meshes, each with its own simple collision. Lighter versions are in `LODs/` as `_LOD1` and `_LOD2`. Attach each file to the attachment point or bone named here, with no offset.

| File | Attach to | Triangles LOD 0/1/2 | Size cm | What it is |
|---|---|---|---|---|
| `ModularParts/SM_CH47_Seat_L01` | socket `SeatMount_L01` | 912 / 410 / 126 | 10 x 48 x 61 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L01_Seat_L01_Leg` | bone `Seat_L01_Leg`, keep world rotation at rest | 312 / 140 / 41 | 43 x 5 x 46 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L01_Seat_L01_Fold` | bone `Seat_L01_Fold`, keep world rotation at rest | 892 / 401 / 122 | 49 x 46 x 5 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L02` | socket `SeatMount_L02` | 912 / 410 / 126 | 10 x 48 x 61 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L02_Seat_L02_Leg` | bone `Seat_L02_Leg`, keep world rotation at rest | 312 / 140 / 41 | 43 x 5 x 46 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L02_Seat_L02_Fold` | bone `Seat_L02_Fold`, keep world rotation at rest | 916 / 411 / 126 | 49 x 46 x 5 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L03` | socket `SeatMount_L03` | 912 / 410 / 126 | 10 x 48 x 61 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L03_Seat_L03_Leg` | bone `Seat_L03_Leg`, keep world rotation at rest | 312 / 140 / 40 | 43 x 5 x 46 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L03_Seat_L03_Fold` | bone `Seat_L03_Fold`, keep world rotation at rest | 892 / 401 / 120 | 49 x 46 x 6 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L04` | socket `SeatMount_L04` | 912 / 410 / 126 | 10 x 48 x 61 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L04_Seat_L04_Leg` | bone `Seat_L04_Leg`, keep world rotation at rest | 312 / 140 / 41 | 43 x 5 x 46 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L04_Seat_L04_Fold` | bone `Seat_L04_Fold`, keep world rotation at rest | 892 / 401 / 120 | 49 x 46 x 6 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L05` | socket `SeatMount_L05` | 912 / 410 / 126 | 10 x 48 x 61 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L05_Seat_L05_Leg` | bone `Seat_L05_Leg`, keep world rotation at rest | 312 / 140 / 41 | 43 x 5 x 46 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L05_Seat_L05_Fold` | bone `Seat_L05_Fold`, keep world rotation at rest | 892 / 401 / 122 | 49 x 46 x 5 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L06` | socket `SeatMount_L06` | 912 / 410 / 126 | 10 x 48 x 61 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L06_Seat_L06_Leg` | bone `Seat_L06_Leg`, keep world rotation at rest | 312 / 140 / 41 | 43 x 5 x 46 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L06_Seat_L06_Fold` | bone `Seat_L06_Fold`, keep world rotation at rest | 916 / 412 / 126 | 49 x 46 x 5 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L07` | socket `SeatMount_L07` | 912 / 410 / 126 | 10 x 48 x 61 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L07_Seat_L07_Leg` | bone `Seat_L07_Leg`, keep world rotation at rest | 312 / 140 / 40 | 43 x 5 x 46 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L07_Seat_L07_Fold` | bone `Seat_L07_Fold`, keep world rotation at rest | 892 / 401 / 123 | 49 x 46 x 5 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L08` | socket `SeatMount_L08` | 912 / 410 / 126 | 10 x 48 x 61 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L08_Seat_L08_Leg` | bone `Seat_L08_Leg`, keep world rotation at rest | 312 / 140 / 41 | 43 x 5 x 46 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L08_Seat_L08_Fold` | bone `Seat_L08_Fold`, keep world rotation at rest | 892 / 401 / 122 | 49 x 46 x 6 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L09` | socket `SeatMount_L09` | 912 / 410 / 126 | 10 x 48 x 61 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L09_Seat_L09_Leg` | bone `Seat_L09_Leg`, keep world rotation at rest | 312 / 140 / 41 | 43 x 5 x 46 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L09_Seat_L09_Fold` | bone `Seat_L09_Fold`, keep world rotation at rest | 916 / 412 / 124 | 49 x 46 x 5 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L10` | socket `SeatMount_L10` | 912 / 410 / 126 | 10 x 48 x 61 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L10_Seat_L10_Leg` | bone `Seat_L10_Leg`, keep world rotation at rest | 312 / 140 / 41 | 43 x 5 x 46 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L10_Seat_L10_Fold` | bone `Seat_L10_Fold`, keep world rotation at rest | 916 / 412 / 127 | 49 x 46 x 5 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L11` | socket `SeatMount_L11` | 912 / 410 / 126 | 10 x 48 x 61 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L11_Seat_L11_Leg` | bone `Seat_L11_Leg`, keep world rotation at rest | 312 / 140 / 40 | 43 x 5 x 46 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L11_Seat_L11_Fold` | bone `Seat_L11_Fold`, keep world rotation at rest | 892 / 401 / 123 | 49 x 46 x 5 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L12` | socket `SeatMount_L12` | 912 / 410 / 126 | 10 x 48 x 61 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L12_Seat_L12_Leg` | bone `Seat_L12_Leg`, keep world rotation at rest | 312 / 140 / 40 | 43 x 5 x 46 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_L12_Seat_L12_Fold` | bone `Seat_L12_Fold`, keep world rotation at rest | 892 / 401 / 122 | 49 x 46 x 6 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R01` | socket `SeatMount_R01` | 912 / 410 / 126 | 10 x 48 x 61 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R01_Seat_R01_Leg` | bone `Seat_R01_Leg`, keep world rotation at rest | 312 / 140 / 41 | 43 x 5 x 46 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R01_Seat_R01_Fold` | bone `Seat_R01_Fold`, keep world rotation at rest | 892 / 401 / 123 | 49 x 46 x 6 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R02` | socket `SeatMount_R02` | 912 / 410 / 126 | 10 x 48 x 61 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R02_Seat_R02_Leg` | bone `Seat_R02_Leg`, keep world rotation at rest | 312 / 140 / 41 | 43 x 5 x 46 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R02_Seat_R02_Fold` | bone `Seat_R02_Fold`, keep world rotation at rest | 892 / 401 / 123 | 49 x 46 x 5 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R03` | socket `SeatMount_R03` | 912 / 410 / 126 | 10 x 48 x 61 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R03_Seat_R03_Leg` | bone `Seat_R03_Leg`, keep world rotation at rest | 312 / 140 / 41 | 43 x 5 x 46 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R03_Seat_R03_Fold` | bone `Seat_R03_Fold`, keep world rotation at rest | 916 / 412 / 126 | 49 x 46 x 5 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R04` | socket `SeatMount_R04` | 912 / 410 / 126 | 10 x 48 x 61 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R04_Seat_R04_Leg` | bone `Seat_R04_Leg`, keep world rotation at rest | 312 / 140 / 41 | 43 x 5 x 46 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R04_Seat_R04_Fold` | bone `Seat_R04_Fold`, keep world rotation at rest | 892 / 401 / 123 | 49 x 46 x 5 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R05` | socket `SeatMount_R05` | 912 / 410 / 126 | 10 x 48 x 61 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R05_Seat_R05_Leg` | bone `Seat_R05_Leg`, keep world rotation at rest | 312 / 140 / 41 | 43 x 5 x 46 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R05_Seat_R05_Fold` | bone `Seat_R05_Fold`, keep world rotation at rest | 892 / 400 / 123 | 49 x 46 x 6 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R06` | socket `SeatMount_R06` | 912 / 410 / 126 | 10 x 48 x 61 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R06_Seat_R06_Leg` | bone `Seat_R06_Leg`, keep world rotation at rest | 312 / 140 / 41 | 43 x 5 x 46 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R06_Seat_R06_Fold` | bone `Seat_R06_Fold`, keep world rotation at rest | 892 / 401 / 122 | 49 x 46 x 5 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R07` | socket `SeatMount_R07` | 912 / 410 / 126 | 10 x 48 x 61 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R07_Seat_R07_Leg` | bone `Seat_R07_Leg`, keep world rotation at rest | 312 / 140 / 41 | 43 x 5 x 46 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R07_Seat_R07_Fold` | bone `Seat_R07_Fold`, keep world rotation at rest | 916 / 412 / 127 | 49 x 46 x 5 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R08` | socket `SeatMount_R08` | 912 / 410 / 126 | 10 x 48 x 61 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R08_Seat_R08_Leg` | bone `Seat_R08_Leg`, keep world rotation at rest | 312 / 140 / 41 | 43 x 5 x 46 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R08_Seat_R08_Fold` | bone `Seat_R08_Fold`, keep world rotation at rest | 916 / 412 / 126 | 49 x 46 x 5 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R09` | socket `SeatMount_R09` | 912 / 410 / 126 | 10 x 48 x 61 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R09_Seat_R09_Leg` | bone `Seat_R09_Leg`, keep world rotation at rest | 312 / 140 / 41 | 43 x 5 x 46 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R09_Seat_R09_Fold` | bone `Seat_R09_Fold`, keep world rotation at rest | 892 / 400 / 123 | 49 x 46 x 6 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R10` | socket `SeatMount_R10` | 912 / 410 / 126 | 10 x 48 x 61 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R10_Seat_R10_Leg` | bone `Seat_R10_Leg`, keep world rotation at rest | 312 / 140 / 41 | 43 x 5 x 46 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R10_Seat_R10_Fold` | bone `Seat_R10_Fold`, keep world rotation at rest | 892 / 401 / 121 | 49 x 46 x 5 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R11` | socket `SeatMount_R11` | 912 / 410 / 126 | 10 x 48 x 61 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R11_Seat_R11_Leg` | bone `Seat_R11_Leg`, keep world rotation at rest | 312 / 140 / 41 | 43 x 5 x 46 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R11_Seat_R11_Fold` | bone `Seat_R11_Fold`, keep world rotation at rest | 892 / 401 / 123 | 49 x 46 x 6 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R12` | socket `SeatMount_R12` | 912 / 410 / 126 | 10 x 48 x 61 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R12_Seat_R12_Leg` | bone `Seat_R12_Leg`, keep world rotation at rest | 312 / 140 / 41 | 43 x 5 x 46 | sling troop seat, one person |
| `ModularParts/SM_CH47_Seat_R12_Seat_R12_Fold` | bone `Seat_R12_Fold`, keep world rotation at rest | 916 / 412 / 126 | 49 x 46 x 5 | sling troop seat, one person |
| `ModularParts/SM_CH47_Winch` | socket `Winch_Mount` | 4,344 / 1,954 / 575 | 97 x 94 x 31 | 3,000 lb cargo winch with cable to its parked hook |
| `ModularParts/SM_CH47_Roller_Conveyor` | socket `Gear_Floor` | 32,104 / 14,446 / 2,710 | 864 x 167 x 5 | four roller rails over the full hold floor |
| `ModularParts/SM_CH47_Cargo_Chains` | socket `Gear_Floor` | 10,992 / 4,946 / 4,146 | 366 x 196 x 6 | tie-down chains and binders lying ready at their floor rings |
| `ModularParts/SM_CH47_Cargo_Chains_Tight` | socket `Gear_Floor` | 4,040 / 1,818 / 1,136 | 256 x 126 x 53 | chains tightened onto a load standing at CargoLarge_01 |
| `ModularParts/SM_CH47_Cargo_Straps` | socket `Gear_Floor` | 3,088 / 1,388 / 432 | 350 x 157 x 5 | ratchet straps lying ready at their floor rings |
| `ModularParts/SM_CH47_Cargo_Straps_Tight` | socket `Gear_Floor` | 1,888 / 848 / 249 | 216 x 153 x 110 | straps over a 1.2 x 1.0 x 1.1 m pallet load at Cargo_01 and Cargo_02 |
| `ModularParts/SM_CH47_Litter_Rack` | socket `Litter_Mount` | 4,032 / 1,814 / 564 | 59 x 208 x 197 | three-tier litter station, left side aft |
| `ModularParts/SM_CH47_Stowage_Aft` | socket `Gear_Floor` | 1,472 / 662 / 203 | 129 x 40 x 40 | kit bag, tool case and water can strapped down aft of the left seats |
| `ModularParts/SM_CH47_Jump_Seat_Seat_Jump` | bone `Seat_Jump`, keep world rotation at rest | 942 / 422 / 130 | 40 x 7 x 36 | folding troop commander's seat in the walk-through. In no standard configuration: even folded it leaves too little room for a player to walk into the cockpit |
| `ModularParts/SM_CH47_Jump_Seat_Seat_Jump_Back` | bone `Seat_Jump_Back`, keep world rotation at rest | 476 / 214 / 66 | 38 x 3 x 32 | folding troop commander's seat in the walk-through. In no standard configuration: even folded it leaves too little room for a player to walk into the cockpit |
| `ModularParts/SM_CH47_Jump_Seat` | socket `JumpSeat_Mount` | 592 / 266 / 66 | 43 x 14 x 27 | folding troop commander's seat in the walk-through. In no standard configuration: even folded it leaves too little room for a player to walk into the cockpit |
| `ModularParts/SM_CH47_Seat_Pilot` | socket `Seat_Pilot_Mount` | 10,364 / 4,662 / 1,058 | 52 x 50 x 109 | Removable pilot seat |
| `ModularParts/SM_CH47_Seat_Copilot` | socket `Seat_Copilot_Mount` | 10,568 / 4,753 / 1,086 | 52 x 52 x 109 | Removable copilot seat |
| `ModularParts/SM_CH47_Rotor_Front_Blur` | bone `Rotor_Front`, keep world rotation at rest | 576 | 1806 x 1829 x 286 | rotor blur disc |
| `ModularParts/SM_CH47_Rotor_Rear_Blur` | bone `Rotor_Rear`, keep world rotation at rest | 576 | 1824 x 1829 x 128 | rotor blur disc |

### Configurations

| Name | Parts fitted | Use |
|---|---|---|
| B_Personnel | Seat_L01, Seat_L02, Seat_L03, Seat_L04, Seat_L05, Seat_L06, Seat_L07, Seat_L08, Seat_L09, Seat_L10, Seat_L11, Seat_L12 and 16 more (see manifest) | all 24 seats deployed |
| A_HeavyCargo | Winch, Roller_Conveyor, Cargo_Chains, Seat_Pilot, Seat_Copilot | seats out, roller rails and chains in |
| C_Mixed | Seat_L01, Seat_L02, Seat_L03, Seat_L04, Seat_L05, Seat_L06, Seat_R01, Seat_R02, Seat_R03, Seat_R04, Seat_R05, Seat_R06 and 5 more (see manifest) | twelve seats forward, floor free for cargo aft |
| D_Medevac | Seat_L01, Seat_L02, Seat_L03, Seat_L04, Seat_L05, Seat_L06, Seat_L07, Seat_L08, Seat_L09, Seat_R01, Seat_R02, Seat_R03 and 13 more (see manifest) | litters aft on the left, seats elsewhere |

### Attachment points

Position in cm and rotation as roll, pitch, yaw in degrees, both from the ground origin in Unreal axes with everything at rest. The CSV also has each one relative to its bone, which is what a socket on the skeleton needs.

| Name | Bone | Position | Rotation | Purpose |
|---|---|---|---|---|
| `NavLight_L` | Fuselage | 280.1, -190.0, 142.4 | -2.5, 0.0, -90.0 | red position light on the left fuel pod |
| `NavLight_R` | Fuselage | 280.1, 190.0, 142.4 | 2.5, 0.0, 90.0 | green position light on the right fuel pod |
| `NavLight_Tail` | Fuselage | -806.7, 0.0, 320.1 | 0.0, -2.5, 180.0 | white position light on the aft pylon |
| `AntiCollision_Top` | Fuselage | -736.4, 0.0, 542.4 | -180.0, 87.5, -180.0 | red flashing beacon on the aft pylon |
| `AntiCollision_Bottom` | Fuselage | 101.8, -30.0, 74.5 | 0.0, -87.5, 0.0 | red flashing beacon under the belly |
| `LandingLight` | Fuselage | 666.9, -36.0, 131.2 | 0.0, -22.5, 0.0 | white spot light, aimed ahead and down |
| `SearchLight` | Fuselage | 666.9, 36.0, 131.2 | 0.0, -32.5, 0.0 | steerable white spot light |
| `FormationLight_PodFrontLeft` | Fuselage | 14.3, -190.0, 130.7 | -2.5, 0.0, -90.0 | dim green strip for formation flying |
| `FormationLight_PodFrontRight` | Fuselage | 14.3, 190.0, 130.7 | 2.5, 0.0, 90.0 | dim green strip for formation flying |
| `FormationLight_PodRearLeft` | Fuselage | -195.5, -190.0, 121.6 | -2.5, 0.0, -90.0 | dim green strip for formation flying |
| `FormationLight_PodRearRight` | Fuselage | -195.5, 190.0, 121.6 | 2.5, 0.0, 90.0 | dim green strip for formation flying |
| `Engine_L_Exhaust` | Fuselage | -640.5, -130.0, 319.4 | 0.0, -2.5, 180.0 | exhaust gas and heat haze leave here |
| `Engine_L_Intake` | Fuselage | -376.8, -130.0, 330.9 | 0.0, 2.5, 0.0 | air intake |
| `Audio_Engine_L` | Fuselage | -504.7, -130.0, 325.3 | 0.0, 2.5, 0.0 | turbine sound |
| `Maintenance_Engine_L` | Fuselage | -492.8, -220.0, 53.6 | 2.5, 0.0, 90.0 | where a mechanic stands to work on the engine |
| `Maintenance_WheelWell_FL` | Fuselage | 210.3, -245.0, 44.2 | 2.5, 0.0, 90.0 | inspect the front wheels, brakes and oleo |
| `Maintenance_WheelWell_RL` | Fuselage | -481.9, -245.0, 34.0 | 2.5, 0.0, 90.0 | inspect the rear wheel and swivel |
| `Engine_R_Exhaust` | Fuselage | -640.5, 130.0, 319.4 | 0.0, -2.5, 180.0 | exhaust gas and heat haze leave here |
| `Engine_R_Intake` | Fuselage | -376.8, 130.0, 330.9 | 0.0, 2.5, 0.0 | air intake |
| `Audio_Engine_R` | Fuselage | -504.7, 130.0, 325.3 | 0.0, 2.5, 0.0 | turbine sound |
| `Maintenance_Engine_R` | Fuselage | -492.8, 220.0, 53.6 | -2.5, 0.0, -90.0 | where a mechanic stands to work on the engine |
| `Maintenance_WheelWell_FR` | Fuselage | 210.3, 245.0, 44.2 | -2.5, 0.0, -90.0 | inspect the front wheels, brakes and oleo |
| `Maintenance_WheelWell_RR` | Fuselage | -481.9, 245.0, 34.0 | -2.5, 0.0, -90.0 | inspect the rear wheel and swivel |
| `RotorWash_Front` | Root | 572.8, 0.0, 0.0 | 0.0, 2.5, 0.0 | dust and downwash on the ground under the front rotor |
| `Audio_Rotor_Front` | Fuselage | 572.8, 0.0, 475.4 | 0.0, 2.5, 0.0 | front rotor sound |
| `RotorWash_Rear` | Root | -618.7, 0.0, 0.0 | 0.0, 2.5, 0.0 | dust and downwash on the ground under the rear rotor |
| `Audio_Rotor_Rear` | Fuselage | -618.7, 0.0, 576.6 | 0.0, 2.5, 0.0 | rear rotor sound |
| `CargoHook_Front` | Fuselage | 205.6, 0.0, 60.0 | 0.0, 2.5, 0.0 | sling load hangs here, its apex ring on this point |
| `CargoHook_Centre` | Fuselage | -2.0, 0.0, 47.0 | 0.0, 2.5, 0.0 | sling load hangs here, its apex ring on this point |
| `CargoHook_Rear` | Fuselage | -200.0, 0.0, 42.3 | 0.0, 2.5, 0.0 | sling load hangs here, its apex ring on this point |
| `Audio_Transmission` | Fuselage | 473.8, 0.0, 381.0 | 0.0, 2.5, 0.0 | gearbox whine |
| `ThirdPersonCamera` | Root | -2430.4, 0.0, 644.6 | 0.0, -7.5, 0.0 | chase camera |
| `Maintenance_PylonFront` | Fuselage | 523.1, 0.0, 398.2 | 0.0, 2.5, 0.0 | forward gearbox and swashplate |
| `Maintenance_APU` | Fuselage | -751.1, 120.0, 237.5 | -2.5, 0.0, -90.0 | auxiliary power unit exhaust and access |
| `Maintenance_FuelCaps` | Fuselage | 74.7, -235.0, 123.4 | 2.5, 0.0, 90.0 | refuelling point on the left pod |
| `Maintenance_HydraulicPanel` | Fuselage | 331.3, 235.0, 114.6 | -2.5, 0.0, -90.0 | hydraulic service panel in the front of the right pod |
| `SeatMount_L01` | Fuselage | 461.1, -114.5, 122.2 | 2.5, 0.0, 90.0 | pivot of the removable seat |
| `SeatMount_L02` | Fuselage | 411.2, -114.5, 120.0 | 2.5, 0.0, 90.0 | pivot of the removable seat |
| `SeatMount_L03` | Fuselage | 361.2, -114.5, 117.9 | 2.5, 0.0, 90.0 | pivot of the removable seat |
| `SeatMount_L04` | Fuselage | 305.8, -114.5, 115.4 | 2.5, 0.0, 90.0 | pivot of the removable seat |
| `SeatMount_L05` | Fuselage | 255.8, -114.5, 113.3 | 2.5, 0.0, 90.0 | pivot of the removable seat |
| `SeatMount_L06` | Fuselage | 205.8, -114.5, 111.1 | 2.5, 0.0, 90.0 | pivot of the removable seat |
| `SeatMount_L07` | Fuselage | 150.4, -114.5, 108.7 | 2.5, 0.0, 90.0 | pivot of the removable seat |
| `SeatMount_L08` | Fuselage | 100.5, -114.5, 106.5 | 2.5, 0.0, 90.0 | pivot of the removable seat |
| `SeatMount_L09` | Fuselage | 50.5, -114.5, 104.3 | 2.5, 0.0, 90.0 | pivot of the removable seat |
| `SeatMount_L10` | Fuselage | -4.9, -114.5, 101.9 | 2.5, 0.0, 90.0 | pivot of the removable seat |
| `SeatMount_L11` | Fuselage | -54.9, -114.5, 99.7 | 2.5, 0.0, 90.0 | pivot of the removable seat |
| `SeatMount_L12` | Fuselage | -104.9, -114.5, 97.5 | 2.5, 0.0, 90.0 | pivot of the removable seat |
| `SeatMount_R01` | Fuselage | 365.2, 114.5, 118.0 | -2.5, 0.0, -90.0 | pivot of the removable seat |
| `SeatMount_R02` | Fuselage | 315.2, 114.5, 115.9 | -2.5, 0.0, -90.0 | pivot of the removable seat |
| `SeatMount_R03` | Fuselage | 265.3, 114.5, 113.7 | -2.5, 0.0, -90.0 | pivot of the removable seat |
| `SeatMount_R04` | Fuselage | 209.8, 114.5, 111.3 | -2.5, 0.0, -90.0 | pivot of the removable seat |
| `SeatMount_R05` | Fuselage | 159.9, 114.5, 109.1 | -2.5, 0.0, -90.0 | pivot of the removable seat |
| `SeatMount_R06` | Fuselage | 109.9, 114.5, 106.9 | -2.5, 0.0, -90.0 | pivot of the removable seat |
| `SeatMount_R07` | Fuselage | 54.5, 114.5, 104.5 | -2.5, 0.0, -90.0 | pivot of the removable seat |
| `SeatMount_R08` | Fuselage | 4.5, 114.5, 102.3 | -2.5, 0.0, -90.0 | pivot of the removable seat |
| `SeatMount_R09` | Fuselage | -45.4, 114.5, 100.1 | -2.5, 0.0, -90.0 | pivot of the removable seat |
| `SeatMount_R10` | Fuselage | -100.9, 114.5, 97.7 | -2.5, 0.0, -90.0 | pivot of the removable seat |
| `SeatMount_R11` | Fuselage | -150.8, 114.5, 95.5 | -2.5, 0.0, -90.0 | pivot of the removable seat |
| `SeatMount_R12` | Fuselage | -200.8, 114.5, 93.3 | -2.5, 0.0, -90.0 | pivot of the removable seat |
| `Passenger_01` | Fuselage | 459.0, -92.5, 170.2 | 2.5, 0.0, 90.0 | hip point of the passenger on Seat_L01, facing inwards |
| `Passenger_02` | Fuselage | 409.1, -92.5, 168.0 | 2.5, 0.0, 90.0 | hip point of the passenger on Seat_L02, facing inwards |
| `Passenger_03` | Fuselage | 359.1, -92.5, 165.8 | 2.5, 0.0, 90.0 | hip point of the passenger on Seat_L03, facing inwards |
| `Passenger_04` | Fuselage | 303.7, -92.5, 163.4 | 2.5, 0.0, 90.0 | hip point of the passenger on Seat_L04, facing inwards |
| `Passenger_05` | Fuselage | 253.7, -92.5, 161.2 | 2.5, 0.0, 90.0 | hip point of the passenger on Seat_L05, facing inwards |
| `Passenger_06` | Fuselage | 203.8, -92.5, 159.0 | 2.5, 0.0, 90.0 | hip point of the passenger on Seat_L06, facing inwards |
| `Passenger_07` | Fuselage | 148.3, -92.5, 156.6 | 2.5, 0.0, 90.0 | hip point of the passenger on Seat_L07, facing inwards |
| `Passenger_08` | Fuselage | 98.4, -92.5, 154.4 | 2.5, 0.0, 90.0 | hip point of the passenger on Seat_L08, facing inwards |
| `Passenger_09` | Fuselage | 48.4, -92.5, 152.3 | 2.5, 0.0, 90.0 | hip point of the passenger on Seat_L09, facing inwards |
| `Passenger_10` | Fuselage | -7.0, -92.5, 149.8 | 2.5, 0.0, 90.0 | hip point of the passenger on Seat_L10, facing inwards |
| `Passenger_11` | Fuselage | -57.0, -92.5, 147.7 | 2.5, 0.0, 90.0 | hip point of the passenger on Seat_L11, facing inwards |
| `Passenger_12` | Fuselage | -106.9, -92.5, 145.5 | 2.5, 0.0, 90.0 | hip point of the passenger on Seat_L12, facing inwards |
| `Passenger_13` | Fuselage | 363.1, 92.5, 166.0 | -2.5, 0.0, -90.0 | hip point of the passenger on Seat_R01, facing inwards |
| `Passenger_14` | Fuselage | 313.2, 92.5, 163.8 | -2.5, 0.0, -90.0 | hip point of the passenger on Seat_R02, facing inwards |
| `Passenger_15` | Fuselage | 263.2, 92.5, 161.6 | -2.5, 0.0, -90.0 | hip point of the passenger on Seat_R03, facing inwards |
| `Passenger_16` | Fuselage | 207.8, 92.5, 159.2 | -2.5, 0.0, -90.0 | hip point of the passenger on Seat_R04, facing inwards |
| `Passenger_17` | Fuselage | 157.8, 92.5, 157.0 | -2.5, 0.0, -90.0 | hip point of the passenger on Seat_R05, facing inwards |
| `Passenger_18` | Fuselage | 107.8, 92.5, 154.9 | -2.5, 0.0, -90.0 | hip point of the passenger on Seat_R06, facing inwards |
| `Passenger_19` | Fuselage | 52.4, 92.5, 152.4 | -2.5, 0.0, -90.0 | hip point of the passenger on Seat_R07, facing inwards |
| `Passenger_20` | Fuselage | 2.4, 92.5, 150.2 | -2.5, 0.0, -90.0 | hip point of the passenger on Seat_R08, facing inwards |
| `Passenger_21` | Fuselage | -47.5, 92.5, 148.1 | -2.5, 0.0, -90.0 | hip point of the passenger on Seat_R09, facing inwards |
| `Passenger_22` | Fuselage | -103.0, 92.5, 145.6 | -2.5, 0.0, -90.0 | hip point of the passenger on Seat_R10, facing inwards |
| `Passenger_23` | Fuselage | -152.9, 92.5, 143.5 | -2.5, 0.0, -90.0 | hip point of the passenger on Seat_R11, facing inwards |
| `Passenger_24` | Fuselage | -202.9, 92.5, 141.3 | -2.5, 0.0, -90.0 | hip point of the passenger on Seat_R12, facing inwards |
| `CabinLight_01` | Fuselage | 420.9, 0.0, 312.7 | 0.0, -87.5, 0.0 | dome light, shines down |
| `CabinLight_02` | Fuselage | 271.9, 0.0, 306.2 | 0.0, -87.5, 0.0 | dome light, shines down |
| `CabinLight_03` | Fuselage | 167.5, 0.0, 301.6 | 0.0, -87.5, 0.0 | dome light, shines down |
| `CabinLight_04` | Fuselage | 63.1, 0.0, 297.0 | 0.0, -87.5, 0.0 | dome light, shines down |
| `CabinLight_05` | Fuselage | -94.2, 0.0, 290.2 | 0.0, -87.5, 0.0 | dome light, shines down |
| `CabinLight_06` | Fuselage | -149.7, 0.0, 287.7 | 0.0, -87.5, 0.0 | dome light, shines down |
| `CabinLight_07` | Fuselage | -301.2, 0.0, 281.1 | 0.0, -87.5, 0.0 | dome light, shines down |
| `Ramp_Entry` | Root | -735.0, 0.0, 0.0 | 0.0, 2.5, 0.0 | on the ground behind the lowered ramp, facing in |
| `Ramp_Top` | Fuselage | -379.1, 0.0, 85.5 | 0.0, 2.5, 0.0 | hold floor just ahead of the ramp hinge |
| `Aisle_Front` | Fuselage | 465.1, 0.0, 122.4 | 0.0, -2.5, 180.0 | front end of the aisle, facing aft |
| `Cockpit_Entry` | Fuselage | 540.0, 0.0, 125.7 | 0.0, 2.5, 0.0 | in the companionway, facing the cockpit |
| `Cabin_Center` | Fuselage | 43.5, 0.0, 104.0 | 0.0, 2.5, 0.0 | middle of the hold floor |
| `Cargo_01` | Fuselage | -314.2, 0.0, 88.4 | 0.0, 2.5, 0.0 | floor position for a 1.2 x 1.0 m pallet (long side along the aircraft) |
| `Cargo_01_OnRollers` | Fuselage | -314.4, 0.0, 93.9 | 0.0, 2.5, 0.0 | the same place when the roller conveyor is fitted: its rollers stand 5.5 cm above the floor |
| `Cargo_02` | Fuselage | -179.3, 0.0, 94.3 | 0.0, 2.5, 0.0 | floor position for a 1.2 x 1.0 m pallet (long side along the aircraft) |
| `Cargo_02_OnRollers` | Fuselage | -179.5, 0.0, 99.8 | 0.0, 2.5, 0.0 | the same place when the roller conveyor is fitted: its rollers stand 5.5 cm above the floor |
| `Cargo_03` | Fuselage | -44.4, 0.0, 100.2 | 0.0, 2.5, 0.0 | floor position for a 1.2 x 1.0 m pallet (long side along the aircraft) |
| `Cargo_03_OnRollers` | Fuselage | -44.7, 0.0, 105.7 | 0.0, 2.5, 0.0 | the same place when the roller conveyor is fitted: its rollers stand 5.5 cm above the floor |
| `Cargo_04` | Fuselage | 90.5, 0.0, 106.0 | 0.0, 2.5, 0.0 | floor position for a 1.2 x 1.0 m pallet (long side along the aircraft) |
| `Cargo_04_OnRollers` | Fuselage | 90.2, 0.0, 111.5 | 0.0, 2.5, 0.0 | the same place when the roller conveyor is fitted: its rollers stand 5.5 cm above the floor |
| `CargoLarge_01` | Fuselage | -259.2, 0.0, 90.8 | 0.0, 2.5, 0.0 | floor position for a load up to 2.0 x 1.9 m, seats folded or removed |
| `CargoLarge_01_OnRollers` | Fuselage | -259.4, 0.0, 96.3 | 0.0, 2.5, 0.0 | the same place when the roller conveyor is fitted |
| `CargoLarge_02` | Fuselage | 0.5, 0.0, 102.1 | 0.0, 2.5, 0.0 | floor position for a load up to 2.0 x 1.9 m, seats folded or removed |
| `CargoLarge_02_OnRollers` | Fuselage | 0.3, 0.0, 107.6 | 0.0, 2.5, 0.0 | the same place when the roller conveyor is fitted |
| `CargoLarge_03` | Fuselage | 215.3, 0.0, 111.5 | 0.0, 2.5, 0.0 | floor position for a load up to 2.0 x 1.9 m, seats folded or removed |
| `CargoLarge_03_OnRollers` | Fuselage | 215.1, 0.0, 117.0 | 0.0, 2.5, 0.0 | the same place when the roller conveyor is fitted |
| `RampControl_Interact` | Fuselage | -399.5, 104.5, 196.8 | 2.5, 0.0, 90.0 | ramp control valve handle |
| `Audio_Ramp` | Ramp_Rear | -513.3, 0.0, 107.3 | 0.0, -2.5, 180.0 | ramp motor and hydraulics sound |
| `Crew_Chief` | Fuselage | -349.1, 45.0, 86.9 | 0.0, -2.5, 180.0 | crew chief's standing place, facing the ramp |
| `Crew_Gunner_Door` | Fuselage | 474.1, 55.0, 122.8 | 2.5, 0.0, 90.0 | at the right-hand cabin door, facing out |
| `Winch_Mount` | Fuselage | 411.7, 90.0, 120.1 | 0.0, 2.5, 0.0 | pivot of the cargo winch |
| `Winch_Hook` | Fuselage | 337.1, 25.4, 119.8 | 0.0, -2.5, 180.0 | parked cable hook; cable runs to the winch |
| `PassengerExit_01` | Root | -830.0, 0.0, 0.0 | 0.0, -2.5, 180.0 | where passengers go after leaving over the ramp |
| `PassengerExit_02` | Root | -920.0, -90.0, 0.0 | 0.0, -2.5, 180.0 | where passengers go after leaving over the ramp |
| `PassengerExit_03` | Root | -1010.0, 90.0, 0.0 | 0.0, -2.5, 180.0 | where passengers go after leaving over the ramp |
| `Gear_Floor` | Fuselage | -4.4, 0.0, 101.9 | 0.0, 2.5, 0.0 | pivot of the floor-mounted cargo gear |
| `Litter_Mount` | Fuselage | -266.2, -114.5, 90.5 | 2.5, 0.0, 90.0 | pivot of the litter rack |
| `Pilot` | Fuselage | 623.5, 53.0, 212.9 | 0.0, 2.5, 0.0 | Pilot hip point, facing forward |
| `PilotCamera` | Fuselage | 630.3, 53.0, 282.8 | 0.0, 2.5, 0.0 | Pilot first-person eye point |
| `Pilot_Entry` | Fuselage | 581.0, 13.0, 127.5 | 0.0, 2.5, 0.0 | Standing point in the aisle before climbing into the pilot seat |
| `Pilot_Exit` | Fuselage | 540.0, 13.0, 125.7 | 0.0, -2.5, 180.0 | Where the pilot stands after leaving, facing aft |
| `PilotHand_Cyclic` | Control_Cyclic | 653.4, 53.0, 230.7 | 0.0, 2.5, 0.0 | Pilot right hand on the stick grip |
| `PilotHand_Collective` | Control_Collective | 645.4, 23.8, 222.9 | 0.0, 2.5, 0.0 | Pilot left hand on the thrust lever grip |
| `PilotFoot_L` | Pedal_Left | 682.3, 43.8, 179.1 | 0.0, 36.5, 0.0 | Pilot left foot on the pedal |
| `PilotFoot_R` | Pedal_Right | 682.3, 62.2, 179.1 | 0.0, 36.5, 0.0 | Pilot right foot on the pedal |
| `Copilot` | Fuselage | 623.5, -53.0, 212.9 | 0.0, 2.5, 0.0 | Copilot hip point, facing forward |
| `CopilotCamera` | Fuselage | 630.3, -53.0, 282.8 | 0.0, 2.5, 0.0 | Copilot first-person eye point |
| `Copilot_Entry` | Fuselage | 581.0, -13.0, 127.5 | 0.0, 2.5, 0.0 | Standing point in the aisle before climbing into the copilot seat |
| `Copilot_Exit` | Fuselage | 540.0, -13.0, 125.7 | 0.0, -2.5, 180.0 | Where the copilot stands after leaving, facing aft |
| `CopilotHand_Cyclic` | Control_Cyclic_Copilot | 653.4, -53.0, 230.7 | 0.0, 2.5, 0.0 | Copilot right hand on the stick grip |
| `CopilotHand_Collective` | Control_Collective_Copilot | 645.4, -82.6, 222.9 | 0.0, 2.5, 0.0 | Copilot left hand on the thrust lever grip |
| `CopilotFoot_L` | Pedal_Left_Copilot | 682.3, -62.2, 179.1 | 0.0, 36.5, 0.0 | Copilot left foot on the pedal |
| `CopilotFoot_R` | Pedal_Right_Copilot | 682.3, -43.8, 179.1 | 0.0, 36.5, 0.0 | Copilot right foot on the pedal |
| `PanelLight` | Fuselage | 681.9, 0.0, 268.5 | 0.0, -57.5, 0.0 | Soft light under the glare shield, shining down the instrument panel |
| `CockpitDomeLight` | Fuselage | 588.3, 0.0, 328.0 | 0.0, -87.5, 0.0 | Cockpit dome light, shining down |
| `JumpSeat_Mount` | Fuselage | 586.5, -20.5, 173.2 | 0.0, 2.5, 0.0 | pivot of the jump seat module |
| `JumpSeat` | Fuselage | 582.4, -10.0, 187.6 | 0.0, 2.5, 0.0 | Hip point on the unfolded jump seat, facing forward |
| `Cockpit_Interact_Console` | Fuselage | 611.1, 0.0, 216.9 | 0.0, 2.5, 0.0 | Centre console and radios |
| `Cockpit_Interact_Overhead` | Fuselage | 631.9, 0.0, 313.9 | 0.0, 2.5, 0.0 | Overhead panel: start, fuel, electrics |
| `Cockpit_Interact_Breakers_L` | Fuselage | 569.4, -75.0, 255.1 | 0.0, -2.5, 180.0 | Circuit breakers, left |
| `Cockpit_Interact_Breakers_R` | Fuselage | 569.4, 75.0, 255.1 | 0.0, -2.5, 180.0 | Circuit breakers, right |
| `Seat_Pilot_Mount` | Fuselage | 619.6, 53.0, 159.2 | 0.0, 2.5, 0.0 | Pilot seat rails on the heel platform |
| `Seat_Copilot_Mount` | Fuselage | 619.6, -53.0, 159.2 | 0.0, 2.5, 0.0 | Copilot seat rails on the heel platform |

### Collision of the airframe

- `Collision/SM_CH47_Collision.fbx`, on bone `Root`, 90 convex pieces: cabin side below the windows (4), cabin side at window height (4), side of the ramp bay (6), rounded roof corner (6), fuel pod (8), fuel pod above the front leg (2), engine intake screen (2), engine and tailpipe (2), engine mount (2), window post (2), cockpit side below the door (2), oleo leg (4), between cabin door and cockpit door, cabin roof and drive-shaft tunnel (2), roof under the aft pylon, underside; the cabin floor has its own shape, nose cone, under the cockpit, deck ahead of the windscreen, windscreen, eyebrow windows and front roof edge, forward pylon, front, forward pylon, aft fairing, aft pylon, front, aft pylon, rear, tail end above the cargo door, hold floor, wall up to the window sills (2), Wall_L_Corner, Wall_L_Pier_1, Wall_L_Pier_2, Wall_L_Pier_3, Wall_L_Pier_4, Wall_L_Pier_5, Wall_L_Pier_6, Wall_R_Corner, Wall_R_Pier_1, Wall_R_Pier_2, Wall_R_Pier_3, Wall_R_Pier_4, Wall_R_Pier_5, Door_Jamb_Front, Ceiling, Rack_L, Rack_R, Companionway_Header, RampBay_L_1, RampBay_L_2, RampBay_L_3, RampBay_L_4, RampBay_R_1, RampBay_R_2, RampBay_R_3, RampBay_R_4, RampBay_Ceiling_1, RampBay_Ceiling_2
- `Collision/SM_CH47_Collision_LandingGear_FL.fbx`, on bone `LandingGear_FL`, 1 convex pieces: wheels
- `Collision/SM_CH47_Collision_LandingGear_RL.fbx`, on bone `LandingGear_RL`, 1 convex pieces: wheels
- `Collision/SM_CH47_Collision_LandingGear_FR.fbx`, on bone `LandingGear_FR`, 1 convex pieces: wheels
- `Collision/SM_CH47_Collision_LandingGear_RR.fbx`, on bone `LandingGear_RR`, 1 convex pieces: wheels
- `Collision/SM_CH47_Collision_Door_Right.fbx`, on bone `Door_Right`, 1 convex pieces: cabin door, upper hatch
- `Collision/SM_CH47_Collision_Door_Right_Lower.fbx`, on bone `Door_Right_Lower`, 1 convex pieces: cabin door, lower half with steps
- `Collision/SM_CH47_Collision_Door_Left_Cockpit.fbx`, on bone `Door_Left_Cockpit`, 1 convex pieces: pilot door
- `Collision/SM_CH47_Collision_Door_Right_Cockpit.fbx`, on bone `Door_Right_Cockpit`, 1 convex pieces: pilot door
- `Collision/SM_CH47_Collision_Ramp_Rear.fbx`, on bone `Ramp_Rear`, 3 convex pieces: walkable ramp, Ramp_Beam_L, Ramp_Beam_R
- `Collision/SM_CH47_Collision_Ramp_Toe.fbx`, on bone `Ramp_Toe`, 1 convex pieces: walkable once folded out
- `Collision/SM_CH47_Collision_Ramp_Door.fbx`, on bone `Ramp_Door`, 3 convex pieces: Ramp_CargoDoor_1, Ramp_CargoDoor_2, Ramp_CargoDoor_3

### Materials and textures

| Material slot | Texture folder | Pixels | Maps | MB in memory | Used on |
|---|---|---|---|---|---|
| `M_CH47_hull_fwd` | `CH47_Chinook/Textures/` | 4096 | fwd_BaseColor_Black, fwd_BaseColor_DesertTan, fwd_BaseColor_OliveDrab, fwd_Emissive, fwd_Mask, fwd_Normal, fwd_ORM, fwd_Tint | 112 | nose, forward shell, doors, forward pylon, front of the fuel pods |
| `M_CH47_hull_mid` | `CH47_Chinook/Textures/` | 4096 | mid_BaseColor_Black, mid_BaseColor_DesertTan, mid_BaseColor_OliveDrab, mid_Emissive, mid_Mask, mid_Normal, mid_ORM, mid_Tint | 112 | middle shell, drive-shaft tunnel, fuel pods, roof and belly antennas |
| `M_CH47_hull_aft` | `CH47_Chinook/Textures/` | 4096 | aft_BaseColor_Black, aft_BaseColor_DesertTan, aft_BaseColor_OliveDrab, aft_Emissive, aft_Mask, aft_Normal, aft_ORM, aft_Tint | 112 | aft shell, aft pylon, engines |
| `M_CH47_rotor` | `CH47_Chinook/Textures/` | 4096 | BaseColor, Normal, ORM | 67 | rotor hubs, controls and blades |
| `M_CH47_gear` | `CH47_Chinook/Textures/` | 2048 | BaseColor_Black, BaseColor_DesertTan, BaseColor_OliveDrab, Mask, Normal, ORM, Tint | 22 | landing gear and cargo hooks |
| `M_CH47_cabin` | `CH47_Chinook/Textures/` | 4096 | BaseColor, Normal, ORM, gear_BaseColor, gear_Emissive, gear_Normal, gear_ORM | 157 | Hold floor, ceiling, service trough |
| `M_CH47_liner` | `CH47_Chinook/Textures/` | 4096 | BaseColor, Normal, ORM | 67 | Hold walls: frames, blankets, trim, door frame |
| `M_CH47_cabin_gear` | `CH47_Chinook/Textures/` | 4096 | gear_BaseColor, gear_Emissive, gear_Normal, gear_ORM | 89 | Seats, belts, boxes, pipes, wiring, companionway racks, cargo gear |
| `M_CH47_ramp` | `CH47_Chinook/Textures/` | 4096 | BaseColor_Black, BaseColor_DesertTan, BaseColor_OliveDrab, Mask, Normal, ORM, Tint | 89 | Ramp, cargo door, loading flaps, rams, bay above the ramp |
| `M_CH47_panel` | `CH47_Chinook/Textures/` | 4096 | BaseColor, Emissive, Normal, ORM | 89 | Instrument panel, centre console, overhead panel, breaker panels: displays, legends |
| `M_CH47_cockpit` | `CH47_Chinook/Textures/` | 4096 | BaseColor, Emissive, Normal, ORM | 89 | Cockpit seats, controls, floor, trim, jump seat |

Memory is an estimate for one paint scheme with block compression at one byte per pixel plus mips, without the optional tint maps: about 1007 MB for this asset at full size. `M_Glass`, `M_Glass_Dark` and `M_RotorBlur` have no textures; see the material chapter.


## 5. Air cargo

## Air cargo set

Folder `AirCargo/`. Complete data: `Documentation/Cargo_manifest.json`, all attachment points also in `Documentation/Cargo_AttachPoints.csv`. Editable source: `Blender/Cargo_Source.blend`.

### Dimensions

| What | Metres | Source | Confidence |
|---|---|---|---|

### Removable parts

Static meshes, each with its own simple collision. Lighter versions are in `LODs/` as `_LOD1` and `_LOD2`. Attach each file to the attachment point or bone named here, with no offset.

| File | Attach to | Triangles LOD 0/1/2 | Size cm | What it is |
|---|---|---|---|---|
| `ConstructionMaterials/SM_Cargo_Cargo_ConstructionMaterials_33` | socket `Cargo_ConstructionMaterials_33` | 3,510 / 1,576 / 466 | 121 x 108 x 44 | timber, plywood, cement, rebar and conduit; 33 % load, about 290 kg |
| `ConstructionMaterials/SM_Cargo_Cargo_ConstructionMaterials_66` | socket `Cargo_ConstructionMaterials_66` | 5,522 / 2,477 / 744 | 121 x 108 x 83 | timber, plywood, cement, rebar and conduit; 66 % load, about 650 kg |
| `ConstructionMaterials/SM_Cargo_Cargo_ConstructionMaterials_100` | socket `Cargo_ConstructionMaterials_100` | 13,304 / 5,981 / 1,805 | 200 x 128 x 98 | timber, plywood, cement, rebar and conduit; 100 % load, about 1340 kg |
| `ConstructionMaterials/SM_Cargo_Cargo_ConstructionMaterials_Sling` | socket `Cargo_ConstructionMaterials_Sling` | 22,083 / 9,932 / 3,111 | 205 x 132 x 275 | the full load in a cargo net on a four-leg sling, about 1400 kg |
| `Steel/SM_Cargo_Cargo_Steel_33` | socket `Cargo_Steel_33` | 3,304 / 1,481 / 438 | 120 x 100 x 41 | I-beams, plate, strip coil and reinforcing bar; 33 % load, about 780 kg |
| `Steel/SM_Cargo_Cargo_Steel_66` | socket `Cargo_Steel_66` | 4,968 / 2,231 / 672 | 122 x 100 x 61 | I-beams, plate, strip coil and reinforcing bar; 66 % load, about 1435 kg |
| `Steel/SM_Cargo_Cargo_Steel_100` | socket `Cargo_Steel_100` | 11,237 / 5,052 / 1,542 | 199 x 151 x 61 | I-beams, plate, strip coil and reinforcing bar; 100 % load, about 2425 kg |
| `Steel/SM_Cargo_Cargo_Steel_Sling` | socket `Cargo_Steel_Sling` | 19,706 / 8,864 / 3,111 | 203 x 154 x 236 | the full load in a cargo net on a four-leg sling, about 2485 kg |
| `Aluminum/SM_Cargo_Cargo_Aluminum_33` | socket `Cargo_Aluminum_33` | 4,853 / 2,180 / 649 | 121 x 101 x 49 | ingots and extrusions; 33 % load, about 340 kg |
| `Aluminum/SM_Cargo_Cargo_Aluminum_66` | socket `Cargo_Aluminum_66` | 10,310 / 4,634 / 1,409 | 121 x 101 x 80 | ingots and extrusions; 66 % load, about 660 kg |
| `Aluminum/SM_Cargo_Cargo_Aluminum_100` | socket `Cargo_Aluminum_100` | 15,578 / 7,006 / 2,141 | 199 x 125 x 90 | ingots and extrusions; 100 % load, about 1390 kg |
| `Aluminum/SM_Cargo_Cargo_Aluminum_Sling` | socket `Cargo_Aluminum_Sling` | 24,252 / 10,910 / 3,465 | 204 x 129 x 260 | the full load in a cargo net on a four-leg sling, about 1450 kg |
| `Food/SM_Cargo_Cargo_Food_33` | socket `Cargo_Food_33` | 4,196 / 1,882 / 554 | 120 x 103 x 85 | ration cartons, crates and drinking water; 33 % load, about 190 kg |
| `Food/SM_Cargo_Cargo_Food_66` | socket `Cargo_Food_66` | 5,998 / 2,694 / 802 | 121 x 108 x 110 | ration cartons, crates and drinking water; 66 % load, about 360 kg |
| `Food/SM_Cargo_Cargo_Food_100` | socket `Cargo_Food_100` | 13,177 / 5,925 / 1,790 | 201 x 128 x 141 | ration cartons, crates and drinking water; 100 % load, about 930 kg |
| `Food/SM_Cargo_Cargo_Food_Sling` | socket `Cargo_Food_Sling` | 23,616 / 10,622 / 3,493 | 205 x 132 x 296 | the full load in a cargo net on a four-leg sling, about 990 kg |
| `Oil/SM_Cargo_Cargo_Oil_33` | socket `Cargo_Oil_33` | 7,375 / 3,315 / 1,002 | 125 x 108 x 103 | 208 L drums and 20 L pails of lubricant; 33 % load, about 330 kg |
| `Oil/SM_Cargo_Cargo_Oil_66` | socket `Cargo_Oil_66` | 9,635 / 4,332 / 1,314 | 122 x 108 x 103 | 208 L drums and 20 L pails of lubricant; 66 % load, about 560 kg |
| `Oil/SM_Cargo_Cargo_Oil_100` | socket `Cargo_Oil_100` | 15,133 / 6,805 / 2,054 | 199 x 126 x 141 | 208 L drums and 20 L pails of lubricant; 100 % load, about 1370 kg |
| `Oil/SM_Cargo_Cargo_Oil_Sling` | socket `Cargo_Oil_Sling` | 25,844 / 11,622 / 3,886 | 203 x 130 x 322 | the full load in a cargo net on a four-leg sling, about 1430 kg |
| `Fuel/SM_Cargo_Cargo_Fuel_33` | socket `Cargo_Fuel_33` | 10,562 / 4,749 / 1,416 | 122 x 101 x 72 | jerrycans, 500 gal collapsible drum and transfer pump; 33 % load, about 260 kg |
| `Fuel/SM_Cargo_Cargo_Fuel_66` | socket `Cargo_Fuel_66` | 15,197 / 6,833 / 2,063 | 122 x 101 x 128 | jerrycans, 500 gal collapsible drum and transfer pump; 66 % load, about 465 kg |
| `Fuel/SM_Cargo_Cargo_Fuel_100` | socket `Cargo_Fuel_100` | 13,922 / 6,260 / 1,811 | 199 x 181 x 138 | jerrycans, 500 gal collapsible drum and transfer pump; 100 % load, about 1955 kg |
| `Fuel/SM_Cargo_Cargo_Fuel_Sling` | socket `Cargo_Fuel_Sling` | 25,141 / 11,311 / 4,021 | 202 x 184 x 314 | the full load in a cargo net on a four-leg sling, about 2015 kg |
| `Electronics/SM_Cargo_Cargo_Electronics_33` | socket `Cargo_Electronics_33` | 4,645 / 2,082 / 619 | 121 x 106 x 69 | server racks, transit cases and antistatic cartons; 33 % load, about 150 kg |
| `Electronics/SM_Cargo_Cargo_Electronics_66` | socket `Cargo_Electronics_66` | 6,954 / 3,124 / 913 | 123 x 104 x 118 | server racks, transit cases and antistatic cartons; 66 % load, about 310 kg |
| `Electronics/SM_Cargo_Cargo_Electronics_100` | socket `Cargo_Electronics_100` | 15,262 / 6,859 / 2,023 | 200 x 131 x 126 | server racks, transit cases and antistatic cartons; 100 % load, about 750 kg |
| `Electronics/SM_Cargo_Cargo_Electronics_Sling` | socket `Cargo_Electronics_Sling` | 26,085 / 11,727 / 3,848 | 204 x 134 x 303 | the full load in a cargo net on a four-leg sling, about 810 kg |
| `CargoEquipment/SM_Cargo_Pallet_Wood` | socket `Pallet_Wood` | 616 / 276 / 81 | 121 x 101 x 14 | four-way timber pallet; about 24 kg |
| `CargoEquipment/SM_Cargo_Pallet_463L_Half` | socket `Pallet_463L_Half` | 3,932 / 1,768 / 539 | 224 x 137 x 12 | aluminium half pallet with fourteen tie-down rings; rated 2270 kg here; about 85 kg |
| `CargoEquipment/SM_Cargo_Net_Internal` | socket `Net_Internal` | 14,624 / 6,579 / 2,273 | 206 x 136 x 144 | cargo net draped over a full 2.0 x 1.2 m load; same pivot as the load; about 14 kg |
| `CargoEquipment/SM_Cargo_Net_Sling` | socket `Net_Sling` | 6,868 / 3,090 / 955 | 205 x 132 x 159 | sling net closed round a full 2.0 x 1.2 m load; same pivot as the load; about 22 kg |
| `CargoEquipment/SM_Cargo_Container_Small` | socket `Container_Small` | 6,697 / 3,012 / 936 | 244 x 190 x 200 | steel container; too tall for the cabin, underslung only; about 1180 kg |
| `CargoEquipment/SM_Cargo_Fuel_Bladder` | socket `Fuel_Bladder` | 3,486 / 1,567 / 403 | 161 x 132 x 126 | 500 US gal collapsible drum, full; about 1680 kg |
| `CargoEquipment/SM_Cargo_Crate_Large` | socket `Crate_Large` | 916 / 412 / 128 | 127 x 100 x 100 | timber-framed plywood crate; about 420 kg |
| `CargoEquipment/SM_Cargo_Crate_Small` | socket `Crate_Small` | 836 / 376 / 117 | 87 x 60 x 55 | timber-framed plywood crate with rope handles; about 120 kg |
| `CargoEquipment/SM_Cargo_Drum_208L` | socket `Drum_208L` | 1,346 / 605 / 185 | 59 x 59 x 88 | steel drum, full of oil; about 195 kg |
| `CargoEquipment/SM_Cargo_Jerrycan_20L` | socket `Jerrycan_20L` | 720 / 324 / 96 | 38 x 17 x 46 | steel can, full; about 21 kg |
| `CargoEquipment/SM_Cargo_Sling_Set_4Leg` | socket `Sling_Set_4Leg` | 8,592 / 3,866 / 1,304 | 71 x 60 x 232 | four-leg sling hanging free from its apex link; about 26 kg |
| `CargoEquipment/SM_Cargo_Sling_Hook` | socket `Sling_Hook` | 1,472 / 662 / 194 | 11 x 5 x 29 | swivel load hook with latch, standing on its point; about 3.2 kg |
| `CargoEquipment/SM_Cargo_Strap_Ratchet` | socket `Strap_Ratchet` | 1,404 / 630 / 194 | 301 x 8 x 6 | 50 mm ratchet strap, 3 m between the hooks, tensioned along X; about 2.1 kg |
| `CargoEquipment/SM_Cargo_Chain_Binder` | socket `Chain_Binder` | 5,120 / 2,304 / 714 | 187 x 5 x 7 | 10 mm chain with a lever binder, tensioned along X; about 7.5 kg |
| `CargoEquipment/SM_Cargo_Tiedown_Ring` | socket `Tiedown_Ring` | 1,240 / 558 / 134 | 14 x 14 x 8 | floor fitting with a hinged D-ring; about 0.9 kg |

### Configurations

| Name | Parts fitted | Use |
|---|---|---|
| All | Cargo_ConstructionMaterials_33, Cargo_ConstructionMaterials_66, Cargo_ConstructionMaterials_100, Cargo_ConstructionMaterials_Sling, Cargo_Steel_33, Cargo_Steel_66, Cargo_Steel_100, Cargo_Steel_Sling, Cargo_Aluminum_33, Cargo_Aluminum_66, Cargo_Aluminum_100, Cargo_Aluminum_Sling and 31 more (see manifest) | everything, for the overview |
| ConstructionMaterials | Cargo_ConstructionMaterials_33, Cargo_ConstructionMaterials_66, Cargo_ConstructionMaterials_100, Cargo_ConstructionMaterials_Sling | timber, plywood, cement, rebar and conduit |
| Steel | Cargo_Steel_33, Cargo_Steel_66, Cargo_Steel_100, Cargo_Steel_Sling | I-beams, plate, strip coil and reinforcing bar |
| Aluminum | Cargo_Aluminum_33, Cargo_Aluminum_66, Cargo_Aluminum_100, Cargo_Aluminum_Sling | ingots and extrusions |
| Food | Cargo_Food_33, Cargo_Food_66, Cargo_Food_100, Cargo_Food_Sling | ration cartons, crates and drinking water |
| Oil | Cargo_Oil_33, Cargo_Oil_66, Cargo_Oil_100, Cargo_Oil_Sling | 208 L drums and 20 L pails of lubricant |
| Fuel | Cargo_Fuel_33, Cargo_Fuel_66, Cargo_Fuel_100, Cargo_Fuel_Sling | jerrycans, 500 gal collapsible drum and transfer pump |
| Electronics | Cargo_Electronics_33, Cargo_Electronics_66, Cargo_Electronics_100, Cargo_Electronics_Sling | server racks, transit cases and antistatic cartons |
| Equipment | Pallet_Wood, Pallet_463L_Half, Net_Internal, Net_Sling, Container_Small, Fuel_Bladder, Crate_Large, Crate_Small, Drum_208L, Jerrycan_20L, Sling_Set_4Leg, Sling_Hook and 3 more (see manifest) | cargo handling equipment |

### Attachment points

Position in cm and rotation as roll, pitch, yaw in degrees, both from the ground origin in Unreal axes with everything at rest. The CSV also has each one relative to its bone, which is what a socket on the skeleton needs.

In this set the positions are only the layout grid of the source file. What matters is the pivot described in the last column. Lashing, lifting and floor points of each load are in the CSV.

| Name | Bone | Position | Rotation | Purpose |
|---|---|---|---|---|
| `Cargo_ConstructionMaterials_33` | Root | 0.0, 0.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Cargo_ConstructionMaterials_33 |
| `Cargo_ConstructionMaterials_66` | Root | 260.0, 0.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Cargo_ConstructionMaterials_66 |
| `Cargo_ConstructionMaterials_100` | Root | 560.0, 0.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Cargo_ConstructionMaterials_100 |
| `Cargo_ConstructionMaterials_Sling` | Root | 920.0, 0.0, 325.0 | 0.0, 0.0, 0.0 | pivot of Cargo_ConstructionMaterials_Sling: apex ring, hang it on the aircraft's cargo hook |
| `Cargo_Steel_33` | Root | 0.0, 340.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Cargo_Steel_33 |
| `Cargo_Steel_66` | Root | 260.0, 340.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Cargo_Steel_66 |
| `Cargo_Steel_100` | Root | 560.0, 340.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Cargo_Steel_100 |
| `Cargo_Steel_Sling` | Root | 920.0, 340.0, 286.0 | 0.0, 0.0, 0.0 | pivot of Cargo_Steel_Sling: apex ring, hang it on the aircraft's cargo hook |
| `Cargo_Aluminum_33` | Root | 0.0, 680.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Cargo_Aluminum_33 |
| `Cargo_Aluminum_66` | Root | 260.0, 680.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Cargo_Aluminum_66 |
| `Cargo_Aluminum_100` | Root | 560.0, 680.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Cargo_Aluminum_100 |
| `Cargo_Aluminum_Sling` | Root | 920.0, 680.0, 310.0 | 0.0, 0.0, 0.0 | pivot of Cargo_Aluminum_Sling: apex ring, hang it on the aircraft's cargo hook |
| `Cargo_Food_33` | Root | 0.0, 1020.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Cargo_Food_33 |
| `Cargo_Food_66` | Root | 260.0, 1020.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Cargo_Food_66 |
| `Cargo_Food_100` | Root | 560.0, 1020.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Cargo_Food_100 |
| `Cargo_Food_Sling` | Root | 920.0, 1020.0, 347.0 | 0.0, 0.0, 0.0 | pivot of Cargo_Food_Sling: apex ring, hang it on the aircraft's cargo hook |
| `Cargo_Oil_33` | Root | 0.0, 1360.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Cargo_Oil_33 |
| `Cargo_Oil_66` | Root | 260.0, 1360.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Cargo_Oil_66 |
| `Cargo_Oil_100` | Root | 560.0, 1360.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Cargo_Oil_100 |
| `Cargo_Oil_Sling` | Root | 920.0, 1360.0, 372.0 | 0.0, 0.0, 0.0 | pivot of Cargo_Oil_Sling: apex ring, hang it on the aircraft's cargo hook |
| `Cargo_Fuel_33` | Root | 0.0, 1700.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Cargo_Fuel_33 |
| `Cargo_Fuel_66` | Root | 260.0, 1700.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Cargo_Fuel_66 |
| `Cargo_Fuel_100` | Root | 560.0, 1700.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Cargo_Fuel_100 |
| `Cargo_Fuel_Sling` | Root | 920.0, 1700.0, 364.0 | 0.0, 0.0, 0.0 | pivot of Cargo_Fuel_Sling: apex ring, hang it on the aircraft's cargo hook |
| `Cargo_Electronics_33` | Root | 0.0, 2040.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Cargo_Electronics_33 |
| `Cargo_Electronics_66` | Root | 260.0, 2040.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Cargo_Electronics_66 |
| `Cargo_Electronics_100` | Root | 560.0, 2040.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Cargo_Electronics_100 |
| `Cargo_Electronics_Sling` | Root | 920.0, 2040.0, 353.0 | 0.0, 0.0, 0.0 | pivot of Cargo_Electronics_Sling: apex ring, hang it on the aircraft's cargo hook |
| `Pallet_Wood` | Root | 0.0, -440.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Pallet_Wood |
| `Pallet_463L_Half` | Root | 240.0, -440.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Pallet_463L_Half |
| `Net_Internal` | Root | 560.0, -440.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Net_Internal |
| `Net_Sling` | Root | 900.0, -440.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Net_Sling |
| `Container_Small` | Root | 0.0, -800.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Container_Small |
| `Fuel_Bladder` | Root | 310.0, -800.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Fuel_Bladder |
| `Crate_Large` | Root | 540.0, -800.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Crate_Large |
| `Crate_Small` | Root | 720.0, -800.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Crate_Small |
| `Drum_208L` | Root | 850.0, -800.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Drum_208L |
| `Jerrycan_20L` | Root | 950.0, -800.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Jerrycan_20L |
| `Sling_Set_4Leg` | Root | 0.0, -1120.0, 235.0 | 0.0, 0.0, 0.0 | pivot of Sling_Set_4Leg: apex ring |
| `Sling_Hook` | Root | 160.0, -1120.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Sling_Hook |
| `Strap_Ratchet` | Root | 390.0, -1120.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Strap_Ratchet |
| `Chain_Binder` | Root | 690.0, -1120.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Chain_Binder |
| `Tiedown_Ring` | Root | 860.0, -1120.0, 0.0 | 0.0, 0.0, 0.0 | pivot of Tiedown_Ring |
| `Container_Small_Lift_FL` | Root | 111.0, -887.0, 200.0 | 0.0, 0.0, 0.0 | top corner casting: foot of one sling leg |
| `Pallet_463L_Half_Ring_FL` | Root | 336.0, -509.0, 6.0 | 0.0, 0.0, -90.0 | tie-down ring near the corner |
| `Sling_Set_4Leg_FL` | Root | 34.0, -1146.0, 12.0 | 0.0, 0.0, 0.0 | end of one hanging leg |
| `Container_Small_Lift_FR` | Root | 111.0, -713.0, 200.0 | 0.0, 0.0, 0.0 | top corner casting: foot of one sling leg |
| `Pallet_463L_Half_Ring_FR` | Root | 336.0, -371.0, 6.0 | 0.0, 0.0, 90.0 | tie-down ring near the corner |
| `Sling_Set_4Leg_FR` | Root | 34.0, -1094.0, 12.0 | 0.0, 0.0, 0.0 | end of one hanging leg |
| `Container_Small_Lift_AL` | Root | -111.0, -887.0, 200.0 | 0.0, 0.0, 0.0 | top corner casting: foot of one sling leg |
| `Pallet_463L_Half_Ring_AL` | Root | 144.0, -509.0, 6.0 | 0.0, 0.0, -90.0 | tie-down ring near the corner |
| `Sling_Set_4Leg_AL` | Root | -34.0, -1146.0, 12.0 | 0.0, 0.0, 0.0 | end of one hanging leg |
| `Container_Small_Lift_AR` | Root | -111.0, -713.0, 200.0 | 0.0, 0.0, 0.0 | top corner casting: foot of one sling leg |
| `Pallet_463L_Half_Ring_AR` | Root | 144.0, -371.0, 6.0 | 0.0, 0.0, 90.0 | tie-down ring near the corner |
| `Sling_Set_4Leg_AR` | Root | -34.0, -1094.0, 12.0 | 0.0, 0.0, 0.0 | end of one hanging leg |
| `Container_Small_Apex` | Root | 0.0, -800.0, 360.0 | 0.0, 0.0, 0.0 | where the apex link of a sling set sits above the container |
| `Pallet_Wood_Load` | Root | 0.0, -440.0, 14.4 | 0.0, 0.0, 0.0 | deck: put a load here |
| `Pallet_463L_Half_Load` | Root | 240.0, -440.0, 5.7 | 0.0, 0.0, 0.0 | deck: put a load here |
| `Sling_Hook_Eye` | Root | 160.0, -1120.0, 28.8 | 0.0, 0.0, 0.0 | inside top of the eye |
| `Net_Sling_Apex` | Root | 900.0, -440.0, 300.0 | 0.0, 0.0, 0.0 | where the apex link of a sling set sits above the net |
| `Strap_Ratchet_End_F` | Root | 540.0, -1120.0, 3.0 | 0.0, 0.0, 0.0 | hook end |
| `Strap_Ratchet_End_A` | Root | 240.0, -1120.0, 3.0 | 0.0, 0.0, 180.0 | hook end |
| `Chain_Binder_End_F` | Root | 785.0, -1120.0, 3.0 | 0.0, 0.0, 0.0 | hook end |
| `Chain_Binder_End_A` | Root | 595.0, -1120.0, 3.0 | 0.0, 0.0, 180.0 | hook end |

### Materials and textures

| Material slot | Texture folder | Pixels | Maps | MB in memory | Used on |
|---|---|---|---|---|---|
| `M_Cargo_cargo_a` | `AirCargo/Textures/` | 4096 | a_BaseColor, a_Normal, a_ORM | 67 | construction materials and food: timber, plywood, sacks, cartons, crates, water cans |
| `M_Cargo_cargo_b` | `AirCargo/Textures/` | 4096 | b_BaseColor, b_Normal, b_ORM | 67 | steel, aluminium and oil |
| `M_Cargo_cargo_c` | `AirCargo/Textures/` | 4096 | c_BaseColor, c_Normal, c_ORM | 67 | fuel, electronics, crates and the container |
| `M_Cargo_cargo_equip` | `AirCargo/Textures/` | 4096 | equip_BaseColor, equip_Normal, equip_ORM | 67 | pallets, dunnage, nets, slings, straps, chains, tie-down hardware |

Memory is an estimate for one paint scheme with block compression at one byte per pixel plus mips, without the optional tint maps: about 268 MB for this asset at full size. `M_Glass`, `M_Glass_Dark` and `M_RotorBlur` have no textures; see the material chapter.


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

| Asset | Checks | Failed | Largest animation error (cm or degrees) |
|---|---|---|---|
| MH6 | 4,418 | 0 | 0.0003 |
| AH6 | 3,651 | 0 | 0.0003 |
| CH47 | 10,601 | 0 | 0.0005 |
| Cargo | 595 | 0 | none animated |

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
