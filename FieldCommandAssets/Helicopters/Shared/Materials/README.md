# Shared materials

Three material slots are the same on every helicopter. Each aircraft's own slots are listed in its `Materials` folder and in the handoff document.

| Slot | Blend | Settings |
|---|---|---|
| `M_Glass` | translucent, one-sided | clear canopy: base colour (.90, .95, .93), opacity about .12, roughness .05, metallic 0 |
| `M_Glass_Dark` | translucent, one-sided | tinted roof panes and sensor windows: base colour (.05, .07, .08), opacity about .55, roughness .08, metallic 0 |
| `M_RotorBlur` | translucent, unlit, two-sided | colour (.02, .02, .02), opacity from R of `../Textures/T_RotorBlur_<blades>_Mask.png` times the fade you drive from rotor speed; G marks the painted blade tips, B the streaks |

All painted slots can share one master material: base colour, normal (flip green), ORM, optional emissive, optional tint. The tint formula and the texture import settings are in chapter 3 of `HELICOPTER_INTEGRATION_HANDOFF.md`.

The numbers are starting values chosen by eye in Blender. They have not been tried in Unreal.
