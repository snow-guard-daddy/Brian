# Phase 4 checklist: Three.js viewer

Open the private page linked in the chat, or run `python -m http.server 8000` in `helicopters/` and go to http://localhost:8000. Opening `index.html` by double-clicking does not work: browsers block a page from loading models that way.

## Approve the look (the part only you can judge)
- [ ] **Both helicopters** in the Three-quarter, Side, Front, Rear and Top views: proportions and shape
- [ ] **Close-ups** in Nose, Rotor head, Engine, Tail, Landing gear, and Stores and Gun on the Apache: enough detail for your closest game camera
- [ ] **Paint** on the Surface tab, "Finished": the green, the amount of wear, the markings
- [ ] **Night**: lower Daylight to about 10% and check the lights
- [ ] **Load**: rocket pods outboard and Hellfires inboard on the Apache. The Parts tab takes them off, and adds the external stores wings on the Black Hawk

## Moving parts (Move tab)
- [ ] "Ground idle", "Hover" and "Cruise" spin the rotors up; blades cone upward and turn into a blur
- [ ] "Move everything" runs each part through its travel. The pitch links stay attached at the rotor head
- [ ] Main gear squeeze lowers the body and leaves the wheels on the ground
- [ ] On the Apache, the gun, targeting sight and night-vision sensor each turn and tilt

## Textures and heat
- [ ] Surface tab: each texture channel shows by itself, and Wireframe shows the mesh
- [ ] Thermal tab: White hot and Black hot. Choose Flying and watch the exhausts heat first
- [ ] Click a part to see its name, bone and heat values

## Automated
```
node viewer/check.js                 # about 30 s; needs Node and Playwright
python viewer/pose_reference.py      # only after changing the rig or spec; needs bpy
```
- [ ] Ends with `ALL VIEWER CHECKS PASSED`. The main check poses both rigs in three ways in Blender and in the viewer and compares every bone; the largest difference is 0.001 mm

## Known gaps
- The model uses 2K textures here (1K on phones). Unreal gets the 4K set.
- Shown with rendering made for browsers. Unreal's lighting and glass will look better, and slightly different.
- "Move everything" sweeps each part alone through its full range, so on the ground the gun can point through a wheel or the ground. Limits that depend on the situation come in Phase 7.
- Fast-spinning blades tip with the stick as a simple approximation. The real response comes with the flight model in Phase 6.
- The thermal view shows heat values only. Sensor noise, bloom and gunsight symbols are Phase 7.
