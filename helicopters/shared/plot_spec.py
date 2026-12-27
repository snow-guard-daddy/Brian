#!/usr/bin/env python3
"""Draw side and top views of every bone in helo_spec.json, to check positions by eye.

Usage:  python plot_spec.py [output_folder]      Needs: pip install matplotlib
"""
import json
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
LABELS = {
    "main_rotor_hub": (0, 12), "tail_rotor_hub": (14, 16), "swashplate_fixed": (14, -4), "stabilator": (-8, 8), "wheel_main_l": (0, -20),
    "gear_main_l": (-8, 6), "wheel_tail": (0, -18), "gun_yaw": (4, 14), "gun_pitch": (-8, -12), "tads_pitch": (6, -16), "pnvs_pitch": (6, 10), "cabin_door_l": (12, -12),
}


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "docs"
    spec = json.loads((HERE / "helo_spec.json").read_text(encoding="utf-8"))
    for key, ac in spec["aircraft"].items():
        dim = {k: v["value"] for k, v in ac["dimensions"].items()}
        bones = {b["name"]: b for b in ac["bones"]}
        head = {n: b["head"] for n, b in bones.items()}
        r_main, r_tail = dim["main_rotor_diameter"] / 2, dim["tail_rotor_diameter"] / 2
        fig, axes = plt.subplots(2, 1, figsize=(15, 13), height_ratios=[1, 2.1])
        for ax, up, title in ((axes[0], 2, "side view, nose left"), (axes[1], 1, "top view, nose left")):
            pt = lambda p: (-p[0], p[up] if up == 2 else -p[1])
            for n, b in bones.items():
                x, y = pt(b["head"])
                if b["parent"] not in (None, "root"):
                    px, py = pt(head[b["parent"]])
                    ax.plot([px, x], [py, y], color="#8a94a3", lw=1.2, zorder=2)
                ax.plot(x, y, "o", ms=4.5, color={"published": "#1f7a4d", "derived": "#1f7a4d", "measured": "#2f6fb5"}.get(b["basis"], "#c2571a"), zorder=3)
                if n in LABELS and (up == 2 or n in ("main_rotor_hub", "tail_rotor_hub", "stabilator", "wheel_main_l", "gear_main_l", "cabin_door_l")):
                    ax.annotate(n, (x, y), xytext=LABELS[n], textcoords="offset points", ha="center" if LABELS[n][0] == 0 else ("left" if LABELS[n][0] > 0 else "right"), fontsize=9)
            for l in ac["lights"]:
                ax.plot(*pt(l["pos"]), "*", ms=9, color={"red": "#d22", "green": "#2a2", "white": "#bbb", "red_white": "#e59"}[l["color"]], mec="#333", mew=.5, zorder=4)
            nose = -dim["nose_x"]
            hx, hy = pt(head["main_rotor_hub"])
            tx, ty = pt(head["tail_rotor_hub"])
            if up == 2:
                t = math.radians(dim["main_rotor_shaft_tilt"])
                ax.plot([hx - r_main * math.cos(t), hx + r_main * math.cos(t)], [hy - r_main * math.sin(t), hy + r_main * math.sin(t)], color="#444", lw=2)
                ax.add_patch(matplotlib.patches.Ellipse((tx, ty), 2 * r_tail, 2 * r_tail * math.cos(math.radians(dim["tail_rotor_cant"])), fill=False, color="#444"))
                mw, tw = pt(head["wheel_main_l"]), pt(head["wheel_tail"])
                g = (tw[1] - dim["tail_wheel_radius"]) / (tw[0] - mw[0])
                ax.plot([-9.5, 12.5], [g * (-9.5 - mw[0]), g * (12.5 - mw[0])], color="#a67c52", lw=1.5)
                for w, r in ((mw, dim["main_wheel_radius"]), (tw, dim["tail_wheel_radius"])):
                    ax.add_patch(plt.Circle(w, r, fill=False, color="#444"))
                ax.set_ylim(-.9, 6.2)
            else:
                ax.add_patch(plt.Circle((hx, hy), r_main, fill=False, color="#444", ls="--"))
                s, x = dim["stabilator_span"] / 2, pt(head["stabilator"])[0]
                ax.plot([x, x], [-s, s], color="#444", lw=2)
                w = dim["fuselage_width"] / 2
                ax.plot([nose, 3.5, 3.5, nose], [w, w, -w, -w], color="#bbb", lw=1)
                if "wing_span" in dim:
                    ax.plot([.1, .1], [-dim["wing_span"] / 2, dim["wing_span"] / 2], color="#444", lw=2)
                    ax.plot([.1] * 4, [-y for y in dim["pylon_y"]], "s", color="#2f6fb5", ms=6)
                ax.set_ylim(-8.8, 8.8)
            ax.axvline(nose, color="#bbb", lw=1, ls=":")
            ax.axvline(nose + dim["fuselage_length"], color="#bbb", lw=1, ls=":")
            ax.set_xlim(-9.5, 12.5)
            ax.set_aspect("equal")
            ax.grid(alpha=.25)
            ax.set_title(f"{ac['display_name']}: {title}", loc="left")
            ax.set_ylabel("metres")
        axes[1].set_xlabel("metres aft of the main rotor hub.  Bones: green = published, blue = measured from drawing, orange = estimate or convention.  Stars = lights.  Dotted = fuselage ends.")
        fig.tight_layout()
        path = out / f"phase0_{key}_layout.png"
        fig.savefig(path, dpi=110)
        print("wrote", path)


if __name__ == "__main__":
    main()
