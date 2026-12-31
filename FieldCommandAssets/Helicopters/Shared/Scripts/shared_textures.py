#!/usr/bin/env python3
"""Textures every aircraft can use, written to Shared/Textures:  python shared_textures.py

T_RotorBlur_<n>_Mask.png   512 x 2048, linear, U = radius (hub 0, tip 1), V = one turn. n = blades. R opacity, G yellow tip band, B streaks only.
T_Detail_<kind>_Normal.png 512 x 512, tiling, OpenGL. Fine surface for close views, to blend over the painted normal:
                           Paint (sprayed coat, 12 cm across), Fabric (weave, 5 cm), Rubber (grain, 6 cm)
"""
import numpy as np
from PIL import Image

from fc import paths

OUT = paths.SHARED / "Textures"
rng = np.random.default_rng(7)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def blur(n, w=512, h=2048):
    u, v = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h)
    ph = (v * n) % 1                                    # 0 at the blade, then its fading trail
    trail = np.exp(-ph * 3.2) * smooth(0, .02, ph) + .35 * np.exp(-(1 - ph) * 40)
    ring = np.interp(np.arange(w) / w, np.linspace(0, 1, 90), .85 + .15 * rng.random(90))[None]
    ends = smooth(0, .10, u) * (1 - smooth(.985, 1, u))
    even = ends * ring * (.34 - .14 * u)                # the blade covers less of the circle further out
    streak = ends * ring * trail
    tip = (smooth(.955, .960, u) - smooth(.985, .990, u)) * (.5 + .5 * trail)
    im = np.stack([np.clip(even + .55 * streak * (1 - .4 * u), 0, 1), np.clip(tip, 0, 1), np.clip(streak, 0, 1)], 2)
    Image.fromarray(np.uint8(im * 255 + .5)).save(OUT / f"T_RotorBlur_{n}_Mask.png", optimize=True)


def noise(n, lo, hi):
    """Tiling noise with feature sizes between 1/hi and 1/lo of the tile."""
    f = np.fft.fftfreq(n, 1 / n)
    r = np.hypot(*np.meshgrid(f, f))
    a = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * ((r >= lo) & (r <= hi)) / np.maximum(r, 1) ** .6).real
    return a / a.std()


def normal(name, height, strength):
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / 2 * strength
    dy = (np.roll(height, 1, 0) - np.roll(height, -1, 0)) / 2 * strength         # image rows run down, V runs up
    v = np.stack([-dx, -dy, np.ones_like(dx)], 2)
    v /= np.linalg.norm(v, axis=2, keepdims=True)
    Image.fromarray(np.uint8((v * .5 + .5) * 255 + .5)).save(OUT / f"T_Detail_{name}_Normal.png", optimize=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for n in (3, 4, 6):
        blur(n)
    n = 512
    normal("Paint", noise(n, 18, 60) + .35 * noise(n, 60, 160), .11)
    x, y = np.meshgrid(np.arange(n) / n, np.arange(n) / n)
    k = 32
    a, b = np.abs(np.sin(np.pi * k * x)), np.abs(np.sin(np.pi * k * y))
    over = (np.floor(k * x) + np.floor(k * y)) % 2
    normal("Fabric", np.where(over, a * (.6 + .4 * b), b * (.6 + .4 * a)) * 3 + .12 * noise(n, 30, 200), .9)
    normal("Rubber", noise(n, 30, 110) + .5 * noise(n, 4, 12), .16)


if __name__ == "__main__":
    main()
