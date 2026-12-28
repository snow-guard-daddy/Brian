# Helicopters: UH-60M Black Hawk and AH-64E Apache

Two flyable third-person helicopters for Unreal Engine 5.8. They are modelled in Blender and reviewed in a Three.js viewer before import.

## Decisions
| Topic | Choice |
|---|---|
| Meshes | Generated with Blender Python |
| Code | C++ in an Unreal plugin, `HeloSim`, so it can drop into the Field Command project. Blueprint for the AnimBP, UMG layout and data assets |
| Handling | Sim-lite, with stability assist |
| Platform | Windows PC, DX12 |
| Performance target | 60 fps at 1440p on an RTX 3070-class GPU (default, not yet confirmed) |

## Phases
0. Shared spec (done)
1. UH-60M in Blender (done)
2. AH-64E in Blender (done)
3. Textures and export (done)
4. **Three.js viewer and look approval** (this phase, awaiting your approval of the look)
5. Unreal import and animation
6. Flight model
7. Apache gunner terminal
8. Effects and audio

## The shared spec
`shared/helo_spec.json` is the only place that part names, bone names, pivots, motion limits, heat values and flight data are defined. Blender, the viewer and Unreal all read it. Edit it by hand, then run the validator.

- Every dimension and flight value carries a source (`src`) and a confidence (`conf`): `published`, `derived`, `measured` (scaled from a drawing, about 0.1 m) or `estimate`.
- Bone names are the same on both aircraft, so they can share animation logic. Part names carry the aircraft prefix.
- Axes, units, rotation signs and the conversions to glTF and Unreal are under `conventions`.

```
cd shared
pip install -r requirements.txt
python validate_spec.py --report
python -m unittest test_validate_spec
python plot_spec.py            # needs matplotlib; redraws docs/phase0_*.png
```

## Blender
`blender/` builds each helicopter from the spec. Steps to run it are in the checklists under `docs/`.

| File | Job |
|---|---|
| `uh60m_airframe.py`, `uh60m_moving.py` | Black Hawk shapes |
| `ah64e_airframe.py`, `ah64e_moving.py` | Apache shapes |
| `common/` | Shared modelling tools, rig, materials, UVs and spec reader |
| `build.py` | Builds and saves `export/blend/<aircraft>.blend` |
| `check_build.py` | Compares the result with the spec |
| `texture.py` | Paints the 4K textures into `export/textures/<aircraft>/` |
| `livery_uh60m.py`, `livery_ah64e.py` | What gets painted on each aircraft: panel lines, rivets, markings, stains, displays |
| `export.py` | Puts the textures on the model and writes the `.glb` and `.fbx` files |
| `check_export.py` | Compares textures and exported files with the spec |
| `render.py` | Review images; works on the plain and the `_textured` .blend |

`common/rig.py` has `solve_links`, which works out blade pitch from swashplate position so the pitch links stay attached. The viewer uses the same method, and Unreal will too.

`blender/assets/preview_sky.hdr` is "Kloofendal 48d Partly Cloudy (Pure Sky)" from Poly Haven, CC0. It only lights the review images.

## Viewer
`index.html` is the review page. It reads the spec, the `.glb` files and the sky straight from this folder, so it always shows the current export.

```
cd helicopters
python -m http.server 8000        # then open http://localhost:8000
```

| File | Job |
|---|---|
| `index.html` | Layout and styling |
| `viewer/aircraft.js` | Loads a `.glb` and poses it from the spec: channels, pitch links, standing on the wheels, warming up |
| `viewer/surface.js` | Finished paint, single texture channels, wireframe, thermal, rotor blur, glass, lights |
| `viewer/app.js` | Controls, camera, daylight, frame loop |
| `viewer/check.js` | Headless browser checks |
| `viewer/pose_reference.py` | Poses the rig in Blender and records where each bone lands, for `check.js` to compare |
| `viewer/lib/` | Three.js 0.187.0, MIT licence |
