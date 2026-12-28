"""Paintwork both helicopters share. Each aircraft's own module adds its panels and markings."""
import numpy as np

from common.canvas import DUST, fbm, lin, smooth

YELLOW, BROWN, WARN = lin("a87a12"), lin("4a2c18"), lin("6e1a12")


def screen(kind, n=192):
    """A cockpit display page: attitude (0), moving map (1) or engine bars (2)."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / (n - 1)
    im = np.zeros((n, n, 3), np.float32)
    dot = lambda d, w: (1 - smooth(w * .6, w, np.abs(d)))[..., None]
    if kind == 0:
        im[:] = np.where((y < .5)[..., None], (.05, .22, .55), (.30, .17, .06))
        im += dot(y - .5, .010) * .9
        for q in (.2, .3, .4, .6, .7, .8):
            im += dot(y - q, .007) * (np.abs(x - .5) < (.14 if q in (.3, .7) else .08))[..., None] * .8
        im += dot(np.hypot(x - .5, (y - .5) * 1.1) - .38, .009) * .7 + (dot(y - .5, .018) * ((np.abs(x - .5) > .12) & (np.abs(x - .5) < .24))[..., None]) * np.array((1, .75, 0))
    elif kind == 1:
        q = np.stack([x.ravel() * 5, y.ravel() * 5, np.full(n * n, .3)], -1).astype(np.float32)
        t = fbm(q, 1, 5, 40).reshape(n, n)
        im[:] = np.stack([.05 + .10 * t, .16 + .22 * t, .06 + .05 * t], -1)
        im += dot(((t * 9) % 1) - .5, .06) * .10
        for r in (.18, .36):
            im += dot(np.hypot(x - .5, y - .6) - r, .007) * np.array((.1, .8, .8))
        im += dot((x - .5) - (y - .6) * -.35, .008) * (y < .6)[..., None] * np.array((.9, .1, .8))
    else:
        im[:] = .012
        for j, v in enumerate((.74, .71, .55, .62, .40, .43)):
            on = (np.abs(x - (.12 + j * .152)) < .034) & (y < .86) & (y > .86 - v)
            im[on] = (.10, .85, .25) if v < .73 else (.95, .75, .10)
            im += (dot(x - (.12 + j * .152) - .046, .006) * ((y < .86) & (y > .12))[..., None]) * .5
    edge = (np.minimum.reduce([x, y, 1 - x, 1 - y]) > .05)[..., None]
    return np.clip(im, 0, 1) * edge


def crew(c):
    """Flight suits in a broken camouflage pattern."""
    i = c.at("crew", mat="crew")
    if len(i):
        n, m = fbm(c.P[i], 11, 4, 50), fbm(c.P[i], 17, 4, 51)
        c.blend(i, lin("6f6a50"), smooth(.50, .56, n))
        c.blend(i, lin("3f4632"), smooth(.55, .60, m))
        c.blend(i, lin("352d22"), smooth(.70, .74, fbm(c.P[i], 21, 3, 52)))


def blades(c, main_strip, tail_strip):
    ac = c.ac
    for b in range(1, 5):
        c.blade(f"main_blade_{b}", ac.head("main_rotor_hub"), ac.axis(f"main_blade_{b}_pitch"), ac.axis("main_rotor_hub"), main_strip)
        c.blade(f"tail_blade_{b}", ac.head("tail_rotor_hub"), ac.axis(f"tail_blade_{b}"), ac.axis("tail_rotor_hub"), tail_strip, .09)


def wheels(c):
    for side, r in (("main_l", "main_wheel_radius"), ("main_r", "main_wheel_radius"), ("tail", "tail_wheel_radius")):
        i = c.at("wheel_" + side, mat="rubber")
        if len(i):
            d = c.P[i] - np.array(c.ac.head("wheel_" + side), np.float32)
            q = np.hypot(d[:, 0], d[:, 2]) / c.ac.dim(r)
            c.blend(i, DUST, .24 * smooth(.93, .99, q) * smooth(.3, .7, fbm(c.P[i], 14, 4, 53)), .92)      # scuffed tread


def heat(c, mouths, cowl_x):
    """Heat mask: 0.5 leaves a part at its own temperature, 1 is hotter, 0 cooler."""
    c.heat += .10 * (1 - c.ao) + .06 * (fbm(c.P, 4, 3, 60) - .5)
    i = c.at("engine_cowl_*")
    if len(i):
        c.heat[i] += .34 * smooth(cowl_x[0], cowl_x[1], -c.P[i, 0]) - .12
    for name in ("exhaust_l", "exhaust_r"):
        i = c.at(name)
        for m in mouths:
            if len(i):
                c.heat[i] += .5 * np.exp(-((c.P[i] - np.array(m, np.float32)) ** 2).sum(1) / .18)
        if len(i):
            c.heat[i] -= .12
    i = c.at("*blade_*", where=lambda P, N: np.ones(len(P), bool))
    if len(i):
        c.heat[i] += .06 * smooth(.3, .9, np.hypot(c.P[i, 0], c.P[i, 1]) / 8)
    c.heat = np.clip(c.heat, 0, 1)
