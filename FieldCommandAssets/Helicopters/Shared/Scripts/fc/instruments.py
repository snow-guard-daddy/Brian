"""Cockpit instruments: artwork (PIL) and the hardware that carries it.

A Board is a flat instrument panel with its own frame: u to the right, v up, w out towards the reader, in metres.
Describing a board collects both its geometry and its artwork, so the build step calls board.build(m) and the paint
step, which runs in another process, describes the same board again and calls board.paint(c).

Every board becomes up to four parts:
  <name>_Face   dials, screens, control-head plates and keys: everything that carries lettering (many texels)
  <name>        bezels, knobs, switches, screws
  <name>_Marks  needles and pointer lines (white)
  <name>_Glass  instrument glasses
"""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from fc.canvas import fbm, smooth
from fc.model import BARE, DARK, GREEN, RED, REDPAINT, RUBBER, SCREEN, SEAL, WHITE, YELLOW

F = "/usr/share/fonts/"
FONTS = {"sans": F + "opentype/inter/Inter-SemiBold.otf", "bold": F + "opentype/inter/Inter-Bold.otf", "med": F + "opentype/inter/Inter-Medium.otf",
         "mono": F + "truetype/dejavu/DejaVuSansMono-Bold.ttf", "disp": F + "truetype/dejavu/DejaVuSans-Bold.ttf"}
_cache = {}
INK, AMBER, GRN, CYAN, MAG, REDC, WHT, GREY, YEL, BLU = (214, 212, 200), (255, 176, 20), (60, 235, 90), (70, 215, 235), (240, 70, 220), (240, 40, 30), (235, 238, 238), (120, 126, 128), (250, 222, 40), (40, 110, 235)


def font(name, px):
    k = (name, max(4, round(px)))
    if k not in _cache:
        _cache[k] = ImageFont.truetype(FONTS[name], k[1])
    return _cache[k]


def linear(im):
    a = np.asarray(im, np.float32) / 255
    rgb = a[..., :3]
    rgb = np.where(rgb <= .04045, rgb / 12.92, ((rgb + .055) / 1.055) ** 2.4).astype(np.float32)
    return rgb if a.shape[2] == 3 else np.concatenate([rgb, a[..., 3:]], 2)


# ================================================================ artwork
class Pic:
    """A drawing in millimetres, origin top left, y down. Drawn at twice the size and reduced."""
    SS = 2

    def __init__(s, w, h, ppm=4.0, bg=(4, 5, 6), alpha=False):
        s.w, s.h, s.k, s.alpha = w, h, ppm * s.SS, alpha
        s.im = Image.new("RGBA" if alpha else "RGB", (round(w * s.k), round(h * s.k)), (0, 0, 0, 0) if alpha else bg)
        s.d = ImageDraw.Draw(s.im)

    def _c(s, c):
        return None if c is None else (*c, 255) if s.alpha and len(c) == 3 else tuple(c)

    def _w(s, w):
        return max(1, round(w * s.k))

    def line(s, pts, c=WHT, w=.4):
        s.d.line([(x * s.k, y * s.k) for x, y in pts], fill=s._c(c), width=s._w(w), joint="curve")

    def poly(s, pts, fill=None, line=None, w=.3):
        p = [(x * s.k, y * s.k) for x, y in pts]
        if fill:
            s.d.polygon(p, fill=s._c(fill))
        if line:
            s.d.line([*p, p[0], p[1]], fill=s._c(line), width=s._w(w), joint="curve")

    def rect(s, x0, y0, x1, y1, fill=None, line=None, w=.3, r=0):
        s.d.rounded_rectangle([x0 * s.k, y0 * s.k, x1 * s.k, y1 * s.k], r * s.k, fill=s._c(fill), outline=s._c(line), width=s._w(w) if line else 0)

    def circ(s, x, y, r, fill=None, line=None, w=.3):
        s.d.ellipse([(x - r) * s.k, (y - r) * s.k, (x + r) * s.k, (y + r) * s.k], fill=s._c(fill), outline=s._c(line), width=s._w(w) if line else 0)

    def arc(s, x, y, r, a0, a1, c=WHT, w=.5):
        """Angles in degrees clockwise from 12 o'clock."""
        s.d.arc([(x - r) * s.k, (y - r) * s.k, (x + r) * s.k, (y + r) * s.k], a0 - 90, a1 - 90, fill=s._c(c), width=s._w(w))

    def text(s, x, y, t, h=3, c=WHT, anchor="mm", f="sans", angle=0):
        """h is roughly the height of a capital letter in millimetres."""
        fn = font(f, h * s.k / .72)
        if angle:
            l, t0, r, b = fn.getbbox(t)
            tmp = Image.new("L", (r - l + 8, b - t0 + 8))
            ImageDraw.Draw(tmp).text((4 - l, 4 - t0), t, font=fn, fill=255)
            tmp = tmp.rotate(angle, expand=True, resample=Image.BICUBIC)
            s.im.paste(Image.new(s.im.mode, tmp.size, s._c(c)), (round(x * s.k - tmp.width / 2), round(y * s.k - tmp.height / 2)), tmp)
        elif "\n" in t:
            rows = t.split("\n")
            for i, q in enumerate(rows):
                s.text(x, y + (i - (len(rows) - 1) / 2) * h * 1.5, q, h, c, anchor, f)
        else:
            # centre on the capitals, not on the font's line box, so labels sit where they are asked to
            cap = fn.getbbox("H", anchor="ls")[1]
            v = anchor[1] if len(anchor) > 1 else "m"
            yy = y * s.k - (cap / 2 if v == "m" else cap if v == "t" else 0)
            s.d.text((x * s.k, yy), t, font=fn, fill=s._c(c), anchor=anchor[0] + "s")

    def paste(s, im, x, y, w, h, mask=None):
        im = im.resize((max(1, round(w * s.k)), max(1, round(h * s.k))), Image.LANCZOS)
        s.im.paste(im, (round(x * s.k), round(y * s.k)), mask.resize(im.size, Image.LANCZOS) if mask else None)

    def done(s):
        """Linear-light array. Overlays come back with straight alpha."""
        im = s.im.resize((s.im.width // s.SS, s.im.height // s.SS), Image.LANCZOS)
        if not s.alpha:
            return linear(im)
        a = np.asarray(im, np.float32)
        al = a[..., 3:]
        rgb = np.clip(a[..., :3] / np.maximum(al / 255, 1e-3), 0, 255)
        return linear(np.concatenate([rgb, al], 2))


def pol(x, y, r, a):
    a = math.radians(a)
    return x + r * math.sin(a), y - r * math.cos(a)


# ---------------------------------------------------------------- round instruments
def dial(r, scale, major, minor, label=lambda v: f"{v:g}", title=(), arcs=(), marks=(), num=.62, size=None, extra=None, first=None):
    """Round dial of radius r mm. scale(v) -> angle; major and minor are value lists; arcs (v0, v1, colour); marks (v, colour) are limit lines."""
    size = size or r * .165

    def draw():
        p = Pic(2 * r, 2 * r, 5, (13, 14, 15))
        for v0, v1, c in arcs:
            p.arc(r, r, r * .955, scale(v0), scale(v1), c, r * .075)
        for v in minor:
            a = scale(v)
            p.line([pol(r, r, r * .94, a), pol(r, r, r * .85, a)], INK, r * .016)
        for v in major:
            a = scale(v)
            p.line([pol(r, r, r * .94, a), pol(r, r, r * .79, a)], INK, r * .034)
            t = label(v)
            if t:
                p.text(*pol(r, r, r * num, a), t, size, INK, f="sans")
        for v, c in marks:
            a = scale(v)
            p.line([pol(r, r, r * .97, a), pol(r, r, r * .76, a)], c, r * .05)
        for x, y, t, h, *c in title:
            p.text(r + x * r, r - y * r, t, h * r, c[0] if c else INK, f="sans")
        if extra:
            extra(p, r)
        return p.done()
    return draw


def rng(a, b, s):
    return [a + i * s for i in range(int(round((b - a) / s)) + 1)]


def airspeed(r):
    sc = lambda v: 0 if v <= 0 else 25 + (v - 20) * 2.32 if v > 20 else v * 1.25
    return dial(r, sc, rng(20, 160, 20), rng(20, 160, 5), arcs=[(20, 130, (40, 170, 70)), (130, 152, (225, 180, 30))], marks=[(152, REDC)], title=[(0, .20, "AIRSPEED", .10), (0, -.24, "KNOTS", .10)]), sc


def altimeter(r, feet=1240):
    sc = lambda v: v * 36

    def extra(p, r):
        p.rect(r * .44, r * .88, r * .98, r * 1.14, (6, 6, 6), GREY, .15)
        p.text(r * .71, r * 1.01, f"{feet // 1000:02d}", r * .17, INK, f="mono")
        p.rect(r * 1.26, r * .90, r * 1.66, r * 1.12, (6, 6, 6), GREY, .15)
        p.text(r * 1.46, r * 1.01, "29.92", r * .105, INK, f="mono")
        p.text(r, r * .60, "ALT", r * .13, INK), p.text(r, r * 1.42, "100 FEET", r * .085, INK)
    return dial(r, sc, rng(0, 9, 1), rng(0, 9.8, .2), num=.67, size=r * .19, extra=extra), sc


def vsi(r):
    sc = lambda v: 270 + math.copysign(abs(v) ** .75 * 58, v)
    return dial(r, sc, [-4, -2, -1, 0, 1, 2, 4], [x * .5 for x in range(-8, 9)], label=lambda v: f"{abs(v):g}", title=[(.18, .24, "UP", .10), (.18, -.24, "DN", .10), (.30, .02, "1000 FPM", .085)]), sc


def simple(r, lo, hi, step, sub, name, unit, green=None, yellow=None, red=None, a0=-135, a1=135, div=1):
    """Engine-type dial from lo to hi with limit arcs."""
    sc = lambda v: a0 + (v - lo) / (hi - lo) * (a1 - a0)
    arcs = ([(*green, (40, 170, 70))] if green else []) + ([(*yellow, (225, 180, 30))] if yellow else [])
    return dial(r, sc, rng(lo, hi, step), rng(lo, hi, sub), label=lambda v: f"{v / div:g}", arcs=arcs, marks=[(red, REDC)] if red else [], title=[(0, .20, name, .105), (0, -.30, unit, .095)]), sc


def clock(r):
    sc = lambda v: v * 30
    return dial(r, sc, rng(1, 12, 1), rng(0, 11.8, .2), num=.68, size=r * .17, title=[(0, .32, "CLOCK", .08), (0, -.32, "8 DAY", .08)]), sc


def attitude(r, pitch=0, roll=0):
    """Standby horizon, painted on a slightly domed ball."""
    def draw():
        p = Pic(2 * r, 2 * r, 5, (12, 13, 14))
        R = r * .80
        ball = Pic(2 * r, 2 * r, 5, (46, 98, 158))
        y0 = r + pitch * r * .024
        ball.rect(0, y0, 2 * r, 2 * r, (74, 52, 32)), ball.line([(0, y0), (2 * r, y0)], WHT, r * .03)
        for a in (-30, -20, -10, -5, 5, 10, 20, 30):
            w = r * (.30 if a % 10 == 0 else .14)
            y = y0 - a * r * .024
            ball.line([(r - w, y), (r + w, y)], WHT, r * .018)
            if a % 10 == 0:
                for e in (-1, 1):
                    ball.text(r + e * (w + r * .10), y, str(abs(a)), r * .085, WHT)
        im = ball.im.rotate(roll, resample=Image.BICUBIC)
        mask = Image.new("L", im.size)
        ImageDraw.Draw(mask).ellipse([(r - R) * p.k, (r - R) * p.k, (r + R) * p.k, (r + R) * p.k], fill=255)
        p.im.paste(im, (0, 0), mask)
        for a in (-60, -30, -20, -10, 0, 10, 20, 30, 60):
            p.line([pol(r, r, r * .95, a), pol(r, r, r * (.80 if a % 30 == 0 else .86), a)], INK, r * .028)
        p.poly([pol(r, r, R, 0), pol(r, r, R * .86, -6), pol(r, r, R * .86, 6)], INK)
        for e in (-1, 1):
            p.line([(r + e * r * .56, r), (r + e * r * .22, r), (r + e * r * .22, r + r * .09)], (245, 160, 30), r * .055)
        p.circ(r, r, r * .035, (245, 160, 30))
        p.text(r, r * 1.88, "STBY", r * .09, INK)
        return p.done()
    return draw, lambda v: 0


# ---------------------------------------------------------------- display pages (millimetres of glass)
def _box(p, x, y, t, c=GRN, h=2.6, w=None, f="disp", line=None):
    w = w or len(t) * h * .82 + 2
    p.rect(x - w / 2, y - h * .85, x + w / 2, y + h * .85, (0, 0, 0), line or c, .28)
    p.text(x, y, t, h, c, f=f)


def _tape(p, x, y, w, h, val, step, per, side, c=GRN, fmt="{:.0f}"):
    """Vertical moving tape; per = value units per mm."""
    p.rect(x, y, x + w, y + h, (16, 20, 24))
    cy, lo = y + h / 2, val - h / 2 * per
    v = math.ceil(lo / step) * step
    while v < val + h / 2 * per:
        if v >= 0:
            yy = cy - (v - val) / per
            big = round(v / step) % 2 == 0
            x0 = x + w if side == "l" else x
            e = -1 if side == "l" else 1
            p.line([(x0, yy), (x0 + e * (3 if big else 1.8), yy)], WHT, .3)
            if big and y + 2 < yy < y + h - 2 and abs(yy - cy) > 4:
                p.text(x0 + e * 3.8, yy, fmt.format(v), 2.3, WHT, "rm" if side == "l" else "lm", "disp")
        v += step
    e0, e1 = (x, x + w) if side == "l" else (x + w, x)
    d = 1 if side == "l" else -1
    p.poly([(e0, cy - 3), (e1 - d * 2.4, cy - 3), (e1, cy), (e1 - d * 2.4, cy + 3), (e0, cy + 3)], (0, 0, 0), c, .35)
    p.text((e0 + e1) / 2 - d * 1.0, cy, fmt.format(val), 3.0, c, "mm", "disp")


def _keys(p, top=(), bottom=(), left=(), right=(), on=()):
    """Soft-key legends along the bezel buttons. A legend in `on` is boxed."""
    for row, y in ((top, 2.6), (bottom, p.h - 2.6)):
        for i, t in enumerate(row):
            if t:
                x = p.w * (i + .5) / len(row)
                p.text(x, y, t, 2.1, WHT, f="disp")
                if t in on:
                    p.rect(x - len(t) * .95 - .9, y - 2, x + len(t) * .95 + .9, y + 2, None, GRN, .3)
    for col, x, an in ((left, 1.2, "lm"), (right, p.w - 1.2, "rm")):
        for i, t in enumerate(col):
            if t:
                y = p.h * (.14 + .76 * (i + .5) / len(col))
                p.text(x, y, t, 2.1, WHT, an, "disp")


def _horizon(p, x, y, w, h, pitch, roll, k=1.35):
    """Attitude ball in a rectangle: k mm per degree."""
    n = 2.2 * max(w, h)
    b = Pic(n, n, p.k / Pic.SS, (24, 88, 190))
    c = n / 2
    yh = c + pitch * k
    for i in range(24):                                      # sky brightens towards the horizon
        t = i / 24
        b.rect(0, yh - 60 * (1 - t), n, yh, (int(14 + 40 * t), int(66 + 60 * t), int(160 + 62 * t)))
    b.rect(0, yh, n, n, (104, 66, 28))
    for i in range(16):
        t = i / 16
        b.rect(0, yh + 45 * t, n, n, (int(108 - 38 * t), int(68 - 24 * t), int(30 - 10 * t)))
    b.line([(0, yh), (n, yh)], WHT, .5)
    for a in range(-40, 41, 5):
        if a:
            q, yy = 9 if a % 10 == 0 else 4.5, yh - a * k
            b.line([(c - q, yy), (c + q, yy)], WHT, .35)
            if a % 10 == 0:
                b.text(c - q - 3, yy, str(abs(a)), 2.0, WHT, f="disp"), b.text(c + q + 3, yy, str(abs(a)), 2.0, WHT, f="disp")
    im = b.im.rotate(roll, resample=Image.BICUBIC)
    q = p.k
    L, T = im.width / 2 - w / 2 * q, im.height / 2 - h / 2 * q
    p.im.paste(im.crop((round(L), round(T), round(L + w * q), round(T + h * q))), (round(x * q), round(y * q)))


def flight_page(w, h, heli, seat=0):
    """Primary flight display: attitude, tapes, torque, heading rose."""
    ias, alt, hdg, tq, pitch, roll, vs, ra = heli["fly"]

    def draw():
        p = Pic(w, h)
        m = w / 2
        ah = h * .50
        _horizon(p, 17, 7, w - 36, ah - 7, pitch, roll)
        cy = 7 + (ah - 7) / 2
        for a in (-60, -45, -30, -20, -10, 0, 10, 20, 30, 45, 60):
            r = ah * .43
            p.line([pol(m, cy, r, a), pol(m, cy, r + (2.6 if a % 30 == 0 else 1.6), a)], WHT, .35)
        q = ah * .43
        p.poly([pol(m, cy, q - .3, -roll), pol(m, cy, q - 3.4, -roll - 3.4), pol(m, cy, q - 3.4, -roll + 3.4)], YEL)
        for e in (-1, 1):
            p.line([(m + e * 21, cy), (m + e * 9, cy), (m + e * 9, cy + 3)], (0, 0, 0), 2.0), p.line([(m + e * 21, cy), (m + e * 9, cy), (m + e * 9, cy + 3)], YEL, 1.2)
        p.circ(m, cy, .9, YEL)
        _tape(p, 1.5, 10, 14.5, ah - 14, ias, 10, .85, "l")
        _tape(p, w - 17.5, 10, 16, ah - 14, alt, 50, 4.6, "r")
        p.text(8.5, 7.4, "KIAS", 1.9, CYAN, f="disp"), p.text(w - 9.5, 7.4, "BARO", 1.9, CYAN, f="disp")
        _box(p, w - 27, ah - 5, f"{ra}", GRN, 3.0, 14), p.text(w - 38, ah - 5, "RA", 2.0, GRN, f="disp")
        x = 21                                                       # vertical speed and torque strips
        p.rect(18.2, ah - 25, 22.2, ah - 4, (0, 0, 0), WHT, .25)
        p.rect(18.5, ah - 4.3 - 20.4 * tq / 110, 21.9, ah - 4.3, GRN), p.line([(17.6, ah - 4.3 - 20.4 / 1.1), (22.8, ah - 4.3 - 20.4 / 1.1)], REDC, .5)
        p.text(x + 5.5, ah - 23, "TQ", 2.0, WHT, f="disp"), p.text(x + 6, ah - 19, f"{tq}", 2.8, GRN, f="disp")
        # Heading rose
        cx, cy, R = m, h * .765, h * .182
        p.circ(cx, cy, R, None, WHT, .3)
        for a in range(0, 360, 5):
            b = a - hdg
            p.line([pol(cx, cy, R, b), pol(cx, cy, R - (2.6 if a % 10 == 0 else 1.4), b)], WHT, .3)
            if a % 30 == 0:
                p.text(*pol(cx, cy, R - 5.2, b), {0: "N", 90: "E", 180: "S", 270: "W"}.get(a, str(a // 10)), 2.7, WHT, f="disp")
        p.poly([pol(cx, cy, R + .4, 0), (cx - 1.8, cy - R - 3.4), (cx + 1.8, cy - R - 3.4)], YEL)
        _box(p, cx, cy - R - 6.6, f"{hdg:03d}°", GRN, 3.0, 15)
        crs = heli.get("course", hdg + 14) - hdg
        for a, b in ((R - 8.5, R * .42), (-R * .42, -R + 8.5)):
            p.line([pol(cx, cy, a, crs), pol(cx, cy, b, crs)], MAG, .8)
        p.poly([pol(cx, cy, R - 7, crs), pol(cx, cy, R - 11.5, crs - 5), pol(cx, cy, R - 11.5, crs + 5)], MAG)
        o = math.radians(crs)
        d = 3.0
        p.line([(cx + d * math.cos(o) + R * .36 * math.sin(o), cy + d * math.sin(o) - R * .36 * math.cos(o)), (cx + d * math.cos(o) - R * .36 * math.sin(o), cy + d * math.sin(o) + R * .36 * math.cos(o))], MAG, .8)
        p.poly([(cx, cy - 4), (cx + .9, cy - 1), (cx + 5, cy + .5), (cx + .8, cy + 1.2), (cx + .6, cy + 3.4), (cx + 2, cy + 4.4), (cx - 2, cy + 4.4), (cx - .6, cy + 3.4), (cx - .8, cy + 1.2), (cx - 5, cy + .5), (cx - .9, cy - 1)], WHT)
        yy = h * .56
        for x, an, rows in ((3, "lm", (("GS", f"{ias + 6} KT", GRN), ("WIND", "280/08", GRN), ("OAT", "+18 C", GRN))), (w - 3, "rm", (("DTG", "12.4 NM", MAG), ("ETE", "00:06:20", MAG), (heli["wpt"], "WPT", MAG)))):
            for i, (a, b, c) in enumerate(rows):
                p.text(x, yy + i * 8, a, 2.0, CYAN, an, "disp"), p.text(x, yy + i * 8 + 3.5, b, 2.6, c, an, "disp")
        p.text(3, h - 14, "VS", 2.0, CYAN, "lm", "disp"), p.text(3, h - 10.2, f"{vs:+d}", 2.6, GRN, "lm", "disp")
        p.text(w - 3, h - 14, "NAV SRC", 2.0, CYAN, "rm", "disp"), p.text(w - 3, h - 10.2, "EGI 1" if seat == 0 else "EGI 2", 2.6, GRN, "rm", "disp")
        _keys(p, ("PFD", "ND", "EICAS", "MAP", "SYS"), ("CRS", "HDG", "BARO", "RA LO", "DCLT"), on=("PFD",))
        return p.done()
    return draw


def _bar(p, x, y, w, h, v, lo, hi, limits, c=None):
    """Vertical bar with coloured limit strip. limits: (value, colour up to that value)."""
    p.rect(x, y, x + w, y + h, (14, 17, 19), GREY, .25)
    k = lambda q: y + h - (min(max(q, lo), hi) - lo) / (hi - lo) * h
    a = lo
    now = GRN
    for lim, col in limits:
        p.rect(x + w + .5, k(lim), x + w + 1.7, k(a), col)
        if v > a:
            now = col
        a = lim
    p.rect(x + .5, k(v), x + w - .5, y + h - .4, c or (now if now != (60, 235, 90) else GRN))
    p.poly([(x - 2.2, k(v) - 1.3), (x - .2, k(v)), (x - 2.2, k(v) + 1.3)], WHT)


def engine_page(w, h, heli, full=True):
    """Engine and transmission page. heli["eng"]: columns (name, unit, values, lo, hi, limits); heli["small"]: rows of digital values."""
    def draw():
        p = Pic(w, h)
        p.text(w / 2, 8.2, heli["eng_title"], 2.6, CYAN, f="disp")
        p.line([(2, 11), (w - 2, 11)], GREY, .25)
        n = len(heli["eng"])
        cw = (w - 6) / n
        top, bh = 24, h * .36
        for i, (name, unit, vals, lo, hi, lim) in enumerate(heli["eng"]):
            x = 3 + i * cw
            p.text(x + cw / 2, 14.4, name, 2.4, WHT, f="disp"), p.text(x + cw / 2, h * .36 + 28, unit, 1.8, GREY, f="disp")
            bw = 5.2 if len(vals) == 2 else 7
            for j, v in enumerate(vals):
                bx = x + cw * (j + 1) / (len(vals) + 1) - bw / 2 - .4
                _bar(p, bx, top, bw, bh, v, lo, hi, lim)
                col = GRN
                for q, cc in lim:
                    if v <= q:
                        col = cc
                        break
                p.text(bx + bw / 2, 19.6, f"{v:g}", 3.0 if len(vals) == 1 else 2.6, col, f="disp")
                if len(vals) > 1:
                    p.text(bx + bw / 2, top + bh + 7.8, str(j + 1), 1.9, CYAN, f="disp")
        y = top + bh + 12
        p.line([(2, y), (w - 2, y)], GREY, .25)
        y0 = y
        for title, rows, x, xw, *down in heli["small"]:                # down: tables below others start this much lower
            y = y0 + (down[0] if down else 0)
            p.text(x + 1, y + 4, title, 2.2, CYAN, "lm", "disp")
            for i, (a, *b) in enumerate(rows):
                yy = y + 9 + i * 5.2
                p.text(x + 1, yy, a, 2.1, WHT, "lm", "disp")
                for j, v in enumerate(reversed(b)):
                    p.text(x + xw - 1 - j * 11.5, yy, str(v), 2.3, GRN if not str(v).startswith("!") else AMBER, "rm", "disp")
        if not full:
            _keys(p, ("PFD", "ND", "EICAS", "MAP", "SYS"), on=("EICAS", "MAP"))
            return p.done()
        y = h - 24
        p.line([(2, y), (w - 2, y)], GREY, .25)
        for i, (t, c) in enumerate(heli["cas"]):
            p.text(4 + (i % 2) * (w / 2), y + 4 + (i // 2) * 4.6, t, 2.2, c, "lm", "disp")
        _keys(p, ("PFD", "ND", "EICAS", "MAP", "SYS"), ("ENG", "XMSN", "FUEL", "ELEC", "ACK"), on=("EICAS", "ENG"))
        return p.done()
    return draw


def split_page(top, bottom):
    """Two pages one above the other."""
    return lambda: np.vstack([top(), bottom()])


def map_page(w, h, heli, seed=3, keys=True):
    """Moving map: shaded relief, river, roads, route, own ship in the middle."""
    def draw():
        p = Pic(w, h)
        nx, ny = int(w * p.k / 2), int(h * p.k / 2)
        y, x = np.mgrid[0:ny, 0:nx].astype(np.float32) / nx
        q = np.stack([x.ravel() * 3.0, y.ravel() * 3.0, np.full(nx * ny, .37 + seed)], -1)
        t = fbm(q, 1.0, 6, seed).reshape(ny, nx)
        gy, gx = np.gradient(t)
        sh = np.clip(1 + (gx + gy) * nx * .055, .45, 1.6)
        lo, mid, hi = np.array((92, 116, 74)), np.array((168, 158, 108)), np.array((206, 192, 160))
        a = np.clip(t * 2, 0, 1)[..., None], np.clip(t * 2 - 1, 0, 1)[..., None]
        im = ((lo * (1 - a[0]) + mid * a[0]) * (1 - a[1]) + hi * a[1]) * sh[..., None] * .62
        woods = fbm(q, 3.1, 4, seed + 4).reshape(ny, nx) > .60
        im[woods] = im[woods] * np.array((.55, .80, .50))
        con = np.abs((t * 22) % 1 - .5) * 2
        im = np.where((con > .90)[..., None], im * .70, im)
        riv = np.abs(x - .34 - .22 * np.sin(y * 4.4 + .8) - .10 * (t - .5)) < .010 + .006 * y
        im[riv] = (52, 104, 150)
        p.im.paste(Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).resize(p.im.size, Image.LANCZOS), (0, 0))
        for i in range(8):                                                    # kilometre grid
            p.line([(i * w / 7 + 5, 0), (i * w / 7 + 5, h)], (18, 20, 18), .16), p.line([(0, i * w / 7 + 9), (w, i * w / 7 + 9)], (18, 20, 18), .16)
            p.text(i * w / 7 + 7.4, 7.6, f"{38 + i}", 1.7, (18, 20, 18), f="disp")
        road = [(-2, h * .30), (w * .18, h * .36), (w * .30, h * .50), (w * .52, h * .57), (w * .70, h * .70), (w + 2, h * .74)]
        p.line(road, (60, 20, 16), 1.3), p.line(road, (206, 92, 66), .8)
        p.line([(w * .52, h * .57), (w * .62, h * .38), (w * .58, h * .18), (w * .66, -2)], (228, 220, 190), .6)
        for i in range(26):                                                   # a village at the crossroads
            a = seed * 13.7 + i * 2.4
            bx, by = w * .53 + 6 * math.sin(a) * (1 + i % 3 * .5), h * .55 + 4.5 * math.cos(a * 1.7) * (1 + i % 2 * .5)
            p.rect(bx, by, bx + 1.0 + i % 3 * .3, by + .9, (26, 24, 24))
        cx, cy = w / 2, h * .60
        rt = [(cx, cy), (w * .56, h * .42), (w * .74, h * .27), (w * .66, h * .10)]
        p.line(rt, (0, 0, 0), 1.5), p.line(rt, MAG, .9)
        for (a, b), n in zip(rt[1:], heli["route"]):
            p.rect(a - 1.8, b - 1.8, a + 1.8, b + 1.8, (0, 0, 0), MAG, .5), p.text(a + 3.4, b - 1.2, n, 2.3, WHT, "lm", "disp")
        for r in (h * .16, h * .32):
            p.circ(cx, cy, r, None, CYAN, .3)
        p.text(cx + h * .16 * .7, cy + h * .16 * .72 + 1.6, "2.5", 2.0, CYAN, f="disp"), p.text(cx + h * .32 * .7, cy + h * .32 * .72 + 1.6, "5", 2.0, CYAN, f="disp")
        ex, ey = w * .23, h * .22                                              # known threat
        p.circ(ex, ey, 9.5, None, REDC, .45), p.poly([(ex, ey - 2.2), (ex + 2.2, ey), (ex, ey + 2.2), (ex - 2.2, ey)], (90, 0, 0), REDC, .4), p.text(ex, ey, "8", 1.9, WHT, f="disp")
        for bx, by in ((w * .80, h * .52), (w * .845, h * .545)):
            p.rect(bx - 2.2, by - 1.5, bx + 2.2, by + 1.5, (20, 60, 150), CYAN, .3), p.line([(bx - 2.2, by - 1.5), (bx + 2.2, by + 1.5)], CYAN, .25), p.line([(bx - 2.2, by + 1.5), (bx + 2.2, by - 1.5)], CYAN, .25)
        p.poly([(cx, cy - 4.5), (cx + 1.1, cy - 1), (cx + 5.5, cy + .7), (cx + 1, cy + 1.6), (cx + .7, cy + 4), (cx + 2.4, cy + 5), (cx - 2.4, cy + 5), (cx - .7, cy + 4), (cx - 1, cy + 1.6), (cx - 5.5, cy + .7), (cx - 1.1, cy - 1)], WHT, (0, 0, 0), .3)
        p.rect(0, 0, w, 5.4, (0, 0, 0)), p.rect(0, h - 5.4, w, h, (0, 0, 0))
        p.rect(1.5, h - 25, 37, h - 7, (0, 0, 0), GREY, .25)
        for i, (a, b) in enumerate((("WPT", heli["wpt"]), ("BRG", "027° M"), ("DTG", "12.4 NM"), ("ETA", "14:32 Z"))):
            p.text(3, h - 22.4 + i * 4.3, a, 1.9, CYAN, "lm", "disp"), p.text(12, h - 22.4 + i * 4.3, b, 2.1, GRN, "lm", "disp")
        _box(p, w - 14, h - 10, "1:50K", WHT, 2.2, 17), _box(p, w - 14, 9.5, "TRK UP", WHT, 2.0, 18)
        _keys(p, ("PFD", "ND", "EICAS", "MAP", "SYS") if keys else (), ("SCL+", "SCL-", "ROUTE", "THRT", "CTR"), on=("MAP",))
        return p.done()
    return draw


def flir_page(w, h, heli):
    """Infrared turret picture, white hot."""
    def draw():
        p = Pic(w, h)
        nx, ny = int(w * p.k / 2), int(h * p.k / 2)
        y, x = np.mgrid[0:ny, 0:nx].astype(np.float32) / nx
        H = ny / nx
        d = np.clip((y - H * .30) / (H * .7), 0, 1)
        z = 1 / (d + .10)
        q = np.stack([(x.ravel() - .5) * z.ravel() * 2.2, z.ravel() * 2.2, np.full(nx * ny, .2)], -1).astype(np.float32)
        g = fbm(q, 1.6, 6, 8).reshape(ny, nx)
        hill = H * .30 - .035 * fbm(np.stack([x.ravel() * 4, x.ravel() * 0, x.ravel() * 0 + .5], -1).astype(np.float32), 1, 4, 3).reshape(ny, nx)
        im = np.where(y < hill, 26 + 30 * y / H, 62 + 74 * g + 24 * d)
        road = np.abs((x - .5) * z - .55 + .16 * z) < .16
        im = np.where(road & (y > hill), 148 + 16 * g, im)
        tree = (fbm(q, 3.4, 4, 21).reshape(ny, nx) > .63) & (y > hill) & (d < .5)
        im = np.where(tree, im * .62, im)
        im = im + np.random.default_rng(4).normal(0, 4, im.shape)
        im = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).convert("RGB").resize(p.im.size, Image.BICUBIC)
        p.im.paste(im, (0, 0))
        v = lambda a: (a, a, a)
        for bx, by, s in ((w * .20, h * .40, 1.0), (w * .31, h * .385, .8)):
            p.poly([(bx, by), (bx + 13 * s, by), (bx + 13 * s, by - 7 * s), (bx, by - 7 * s)], v(120)), p.poly([(bx - s, by - 7 * s), (bx + 14 * s, by - 7 * s), (bx + 11 * s, by - 10.5 * s), (bx + 2 * s, by - 10.5 * s)], v(168))
            p.rect(bx + 2 * s, by - 5 * s, bx + 4 * s, by - 3 * s, v(214)), p.rect(bx + 8 * s, by - 4.6 * s, bx + 10 * s, by, v(60))
        for bx, by, s in ((w * .515, h * .515, 1.0), (w * .63, h * .455, .62)):           # trucks with hot engines
            p.rect(bx - 6 * s, by - 5 * s, bx + 3 * s, by, v(140)), p.rect(bx + 3.2 * s, by - 3.8 * s, bx + 7 * s, by, v(236))
            for q_ in (-4, 0, 5):
                p.circ(bx + q_ * s, by + .3 * s, 1.3 * s, v(205))
        cx, cy = w / 2, h / 2
        for e in (-1, 1):
            p.line([(cx + e * 4, cy), (cx + e * 20, cy)], WHT, .35), p.line([(cx, cy + e * 4), (cx, cy + e * 16)], WHT, .35)
            for f in (-1, 1):
                p.line([(cx + e * 13, cy + f * 6.5), (cx + e * 13, cy + f * 9), (cx + e * 9.5, cy + f * 9)], WHT, .35)
        p.rect(cx - 6.5, h * .515 - 7.5, cx + 10, h * .515 + 3.5, None, WHT, .3)
        p.rect(0, 0, w, 5.4, (0, 0, 0)), p.rect(0, h - 5.4, w, h, (0, 0, 0))
        for x_, y_, t, an in ((3, 9, "WHOT", "lm"), (3, 13, "NFOV", "lm"), (3, 17, "AUTO TRK", "lm"), (w - 3, 9, "AZ  +004.2", "rm"), (w - 3, 13, "EL  -011.6", "rm"), (3, h - 17, "RNG 1840 M", "lm"), (3, h - 13, "LSR SAFE", "lm"), (3, h - 9, "38S MB 4417 8802", "lm"), (w - 3, h - 9, "14:26:03 Z", "rm")):
            p.text(x_, y_, t, 2.3, WHT, an, "disp")
        _keys(p, ("PFD", "ND", "EICAS", "MAP", "SYS"), ("FLIR", "TV", "FOV", "POL", "TRK"), on=("FLIR",))
        return p.done()
    return draw


def systems_page(w, h, heli):
    """Status blocks: (title, [(name, value, colour)...])."""
    def draw():
        p = Pic(w, h)
        p.text(w / 2, 8.2, heli["sys_title"], 2.6, CYAN, f="disp"), p.line([(2, 11), (w - 2, 11)], GREY, .25)
        y = 13
        for title, rows in heli["sys"]:
            n = 5.6 + len(rows) * 4.9
            p.rect(2.5, y, w - 2.5, y + n, (9, 12, 14), GREY, .25)
            p.rect(2.5, y, w - 2.5, y + 4.8, (26, 34, 40)), p.text(5, y + 2.4, title, 2.2, CYAN, "lm", "disp")
            for i, (a, b, c) in enumerate(rows):
                yy = y + 7.6 + i * 4.9
                p.text(5, yy, a, 2.2, WHT, "lm", "disp"), p.text(w - 5, yy, b, 2.4, c, "rm", "disp")
                p.line([(5 + len(a) * 1.95, yy + .8), (w - 6 - len(b) * 2.1, yy + .8)], (44, 50, 52), .2)
            y += n + 2
        _keys(p, ("PFD", "ND", "EICAS", "MAP", "SYS"), heli.get("sys_keys", ("ASE", "COMM", "NAV", "FUEL", "MAINT")), on=("SYS",))
        return p.done()
    return draw


def fuel_page(w, h, heli):
    """Chinook fuel synoptic: six tanks, two engines, cross-feed."""
    def draw():
        p = Pic(w, h)
        p.text(w / 2, 8.2, "FUEL", 2.6, CYAN, f="disp"), p.line([(2, 11), (w - 2, 11)], GREY, .25)
        c = w / 2
        for s in (-1, 1):
            ex = c + s * w * .30
            p.rect(ex - 9, 15, ex + 9, 25, (10, 40, 16), GRN, .4), p.text(ex, 20, "ENG 1" if s < 0 else "ENG 2", 2.6, GRN, f="disp")
            p.text(ex, 28.5, "1290 PPH" if s < 0 else "1275 PPH", 2.2, GRN, f="disp")
            p.line([(ex, 31), (ex, 112)], GRN, .9)
            for i, (n, q, f) in enumerate((("FWD AUX", 1180, .82), ("MAIN", 1510, .80), ("AFT AUX", 1165, .81))):
                y = 40 + i * 27
                p.rect(ex - 13, y, ex + 13, y + 21, (8, 10, 12), WHT, .35)
                p.rect(ex - 12.6, y + 20.6 - 20.2 * f, ex + 12.6, y + 20.6, (18, 74, 120))
                p.text(ex, y + 6, n, 2.2, WHT, f="disp"), p.text(ex, y + 13, str(q + (15 if s > 0 else 0)), 3.6, GRN, f="disp")
                p.circ(ex - s * 16.6, y + 10.5, 2.5, (10, 60, 20), GRN, .4), p.line([(ex - s * 13, y + 10.5), (ex - s * 14.1, y + 10.5)], GRN, .7)
        p.line([(c - w * .30, 35), (c - 3.4, 35)], GREY, .8), p.line([(c + 3.4, 35), (c + w * .30, 35)], GREY, .8)
        p.circ(c, 35, 3.4, (0, 0, 0), WHT, .5), p.line([(c, 32), (c, 38)], WHT, .8), p.text(c, 42, "XFEED", 2.0, WHT, f="disp"), p.text(c, 45.6, "SHUT", 2.0, WHT, f="disp")
        p.rect(4, h - 58, w - 4, h - 12, (9, 12, 14), GREY, .25)
        for i, (a, b) in enumerate((("TOTAL", "7755 LB"), ("FLOW", "2565 PPH"), ("ENDURANCE", "03:01"), ("BINGO", "1200 LB"), ("GROSS WT", "38420 LB"), ("CG", "STA 331.6"))):
            p.text(8, h - 52.5 + i * 7, a, 2.6, WHT, "lm", "disp"), p.text(w - 8, h - 52.5 + i * 7, b, 3.0, GRN, "rm", "disp")
        _keys(p, ("PFD", "ND", "EICAS", "MAP", "SYS"), ("ENG", "XMSN", "FUEL", "HYD", "HOOK"), on=("SYS", "FUEL"))
        return p.done()
    return draw


def cdu_page(w, h, rows, title):
    """Control display unit: monospaced lines, (left, right, colour)."""
    def draw():
        p = Pic(w, h)
        p.text(w / 2, h * .065, title, h * .042, CYAN, f="mono")
        for i, (a, b, c) in enumerate(rows):
            y = h * (.15 + .80 * i / max(1, len(rows) - 1) * .95)
            s = h * (.030 if i % 2 == 0 else .040)
            p.text(w * .03, y, a, s, WHT if i % 2 == 0 else c, "lm", "mono"), p.text(w * .97, y, b, s, WHT if i % 2 == 0 else c, "rm", "mono")
        return p.done()
    return draw


def lcd(w, h, lines, c=GRN, bg=(8, 12, 8), hh=None, f="mono"):
    """Small numeric read-out."""
    def draw():
        p = Pic(w, h, 5, bg)
        for i, t in enumerate(lines):
            p.text(w / 2, h * (i + .5) / len(lines), t, hh or h / len(lines) * .52, c, f=f)
        return p.done()
    return draw


def annunciator(w, h, cells, cols, lit=()):
    """Warning-light panel. cells: (text, colour). Only the ones in `lit` are on."""
    def draw():
        p = Pic(w, h, 5, (10, 10, 10))
        rows = math.ceil(len(cells) / cols)
        cw, ch = w / cols, h / rows
        for i, (t, c) in enumerate(cells):
            x, y = (i % cols) * cw, (i // cols) * ch
            on = t in lit
            p.rect(x + .5, y + .5, x + cw - .5, y + ch - .5, tuple(int(q * .82) for q in c) if on else tuple(int(16 + q * .055) for q in c), (46, 46, 44), .25, .5)
            n = t.split("\n")
            fs = min(ch * .56 / (len(n) * 1.25), cw * .80 / max(len(q) for q in n) / .80)
            p.text(x + cw / 2, y + ch / 2, t, fs, (14, 12, 8) if on else tuple(int(60 + q * .32) for q in c), f="bold")
        return p.done()
    return draw


# ================================================================ geometry in board space
def circle(r, seg, phase=0.0, cx=0, cy=0):
    return [(cx + r * math.cos(math.tau * i / seg + phase), cy + r * math.sin(math.tau * i / seg + phase)) for i in range(seg)]


def rrect(w, h, r=0.0, n=2, cx=0, cy=0):
    """Rounded rectangle, anticlockwise, 4 * (n + 1) points."""
    out = []
    r = min(r, w / 2 - 1e-5, h / 2 - 1e-5)
    if n == 0:
        return [(cx + a * w / 2, cy + b * h / 2) for a, b in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for k in range(n + 1):
            a = math.pi / 2 * (i + k / n)
            out.append((cx + sx * (w / 2 - r) + r * math.cos(a), cy + sy * (h / 2 - r) + r * math.sin(a)))
    return out


class Mesh:
    """Collects many small shapes into one mesh. Faces wind anticlockwise seen from outside."""

    def __init__(s):
        s.v, s.f, s.m, s.count = [], [], [], 0

    def add(s, verts, faces, mat=0, M=None):
        a = np.asarray(verts, float)
        if M is not None:
            a = a @ M[:3, :3].T + M[:3, 3]
        s.v.append(a)
        s.f += [tuple(i + s.count for i in f) for f in faces]
        s.m += mat if isinstance(mat, list) else [mat] * len(faces)
        s.count += len(a)

    def strip(s, loops, mat=0, M=None, cap=True):
        """Skin over a stack of equal loops [(x, y, z)...]. mat: one index or one per step (the cap takes the last)."""
        n, k = len(loops[0]), len(loops)
        mats = list(mat) if isinstance(mat, (list, tuple)) else [mat] * (k + 1)
        v = [p for lp in loops for p in lp]
        f, mm = [], []
        for i in range(k - 1):
            for j in range(n):
                a, b = i * n + j, i * n + (j + 1) % n
                f.append((a, b, b + n, a + n)), mm.append(mats[min(i, len(mats) - 1)])
        if cap:
            f.append(tuple(range((k - 1) * n, k * n))), mm.append(mats[-1])
        s.add(v, f, mm, M)

    def raised(s, poly, steps, mat=0, M=None, cap=True):
        """Outline lifted off the board: steps are (inset, height)."""
        from fc.kit import offset_poly
        s.strip([[(x, y, w) for x, y in (offset_poly(poly, -i) if i else poly)] for i, w in steps], mat, M, cap)

    def turn(s, prof, seg=16, mat=0, M=None, cx=0, cy=0, phase=0.0, knurl=0.0, cap=True, knurled=()):
        """Turned part, open at the bottom: profile [(radius, height)]. knurl cuts a tooth into every other point of the listed rings."""
        L = []
        for i, (r, w) in enumerate(prof):
            c = circle(1, seg, phase)
            L.append([(cx + x * r * (1 - (knurl if i in knurled and j % 2 else 0)), cy + y * r * (1 - (knurl if i in knurled and j % 2 else 0)), w) for j, (x, y) in enumerate(c)])
        s.strip(L, mat, M, cap)

    def obj(s, name="mesh"):
        import bpy
        me = bpy.data.meshes.new(name)
        me.from_pydata(np.concatenate(s.v).tolist() if s.v else [], [], s.f)
        me.polygons.foreach_set("material_index", s.m)
        me.polygons.foreach_set("use_smooth", [True] * len(s.f))
        me.update()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def frame(origin, right, up):
    r, u = np.array(right, float), np.array(up, float)
    r /= np.linalg.norm(r)
    u -= r * (u @ r)
    u /= np.linalg.norm(u)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = r, u, np.cross(r, u), origin
    return M


def tilt(cx, cy, w, ax=0.0, ay=0.0, turn=0.0):
    """Local matrix at (cx, cy, w): lean `ax` degrees towards +v, `ay` towards +u, after spinning by `turn`."""
    a, b, t = (math.radians(q) for q in (-ax, ay, turn))
    Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    Ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    Rz = np.array([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1]])
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = Rx @ Ry @ Rz, (cx, cy, w)
    return M


class Board:
    """One flat panel. origin is the middle of its lower edge."""
    legend = 1.0                                         # factor on small lettering, for panels read from further away

    def __init__(s, name, origin, right, up, w, h, module=None):
        s.name, s.w, s.h, s.module = name, w, h, module
        s.M = frame(origin, right, up)
        s.face, s.solid, s.marks, s.glass = Mesh(), Mesh(), Mesh(), Mesh()
        s.art, s.ink = [], []

    def at(s, u, v, w=0.0):
        """World position of a board point."""
        return tuple(s.M[:3, 0] * u + s.M[:3, 1] * v + s.M[:3, 2] * w + s.M[:3, 3])

    # ---- lettering
    def label(s, u, v, t, h=.0026, c=INK, anchor="mm", f="sans", angle=0):
        h *= s.legend if h < .0030 else 1
        s.ink.append(lambda p, U=u, V=v: p.text((U + s.w / 2) * 1000, (s.h - V) * 1000, t, h * 1000, c, anchor, f, angle))
        return s

    def line(s, pts, w=.0004, c=INK):
        s.ink.append(lambda p: p.line([((u + s.w / 2) * 1000, (s.h - v) * 1000) for u, v in pts], c, w * 1000))
        return s

    def fill(s, u, v, w, h, c, r=0, line=None):
        s.ink.append(lambda p: p.rect((u - w / 2 + s.w / 2) * 1000, (s.h - v - h / 2) * 1000, (u + w / 2 + s.w / 2) * 1000, (s.h - v + h / 2) * 1000, c, line, .3, r * 1000))
        return s

    def hazard(s, u, v, w, h, step=.006, c=(204, 160, 20)):
        """Yellow and black diagonal stripes."""
        def go(p):
            x0, y0, W, H, st = (u - w / 2 + s.w / 2) * 1000, (s.h - v - h / 2) * 1000, w * 1000, h * 1000, step * 1000
            t = Pic(W, H, p.k / Pic.SS, (18, 18, 17))
            for i in range(-int(H / st) - 2, int(W / st) + 2, 2):
                t.poly([(i * st, H), ((i + 1) * st, H), ((i + 1) * st + H, 0), (i * st + H, 0)], c)
            im = t.im.convert("RGBA") if p.alpha else t.im
            p.im.paste(im, (round(x0 * p.k), round(y0 * p.k)))
        s.ink.append(go)
        return s

    # ---- hardware
    def screw(s, u, v, w=0.0, r=.0028, mat=DARK, seg=8):
        s.solid.turn([(r, w), (r, w + r * .35), (r * .7, w + r * .55)], seg, mat, s.M, u, v, phase=u * 97 + v * 31)
        a = u * 97 + v * 61
        for q in (0, math.pi / 2):                    # cross recess, painted
            dx, dy = r * .5 * math.cos(a + q), r * .5 * math.sin(a + q)
            s.line([(u - dx, v - dy), (u + dx, v + dy)], r * .22, (4, 4, 4))
        return s

    def dzus(s, u, v, w=.002):
        """Quarter-turn fastener with a slot."""
        s.solid.turn([(.0042, w), (.0042, w + .0008), (.0036, w + .0014)], 9, BARE, s.M, u, v)
        a = (u * 7919 + v * 104729) % 180
        s.solid.raised(rrect(.0062, .0011, 0, 0), [(0, .00155)], SEAL, s.M @ tilt(u, v, w, turn=a))
        return s

    def plate(s, u, v, w, h, t=.002, screws=True, mat=0, r=.0015):
        """Control-head front plate standing on the board. Lettering lands on it."""
        s.face.raised(rrect(w, h, r, 1, u, v), [(0, 0), (0, t - .0005), (.0005, t)], mat, s.M)
        if screws:
            for a in (-1, 1):
                for b in ((-1, 1) if h > .03 else (0,)):
                    s.dzus(u + a * (w / 2 - .0065), v + b * (h / 2 - .0065), t)
        return s

    def gauge(s, u, v, r, art, value=None, needles=None, seg=24, style="flange", dome=0.0, knob=False):
        """Round instrument: flange, turned bezel, recessed dial, needle, glass. art is a (draw, scale) pair; needles: (value, length, width)."""
        draw, sc = art
        ra = r * .87
        if style == "flange":                       # square with cut corners, as on most military instruments
            out = []
            for i in range(seg):
                a = math.tau * i / seg
                out.append(min(r * 1.05 / max(abs(math.cos(a)), abs(math.sin(a))), r * 1.27))
            sq = lambda q: [(u + (out[i] - q) * math.cos(math.tau * i / seg), v + (out[i] - q) * math.sin(math.tau * i / seg)) for i in range(seg)]
            loops = [[(x, y, 0) for x, y in sq(0)], [(x, y, .0026) for x, y in sq(0)], [(x, y, .0032) for x, y in sq(.0006)]]
            for a in range(4):
                b = math.radians(45 + 90 * a)
                s.screw(u + r * 1.13 * math.cos(b), v + r * 1.13 * math.sin(b), .0030, .0024)
        else:
            loops = [[(x, y, 0) for x, y in circle(r * 1.02, seg, 0, u, v)]]
        ring = lambda q, w: [(x, y, w) for x, y in circle(q, seg, 0, u, v)]
        loops += [ring(r, .0032), ring(r, .0072), ring(r - .0013, .0086), ring(ra + .0012, .0086), ring(ra, .0078), ring(ra - .0012, .0011)]
        s.solid.strip(loops, 0, s.M, cap=False)
        if dome:
            s.face.turn([(ra, .0010), (ra * .82, .0010 + dome * .5), (ra * .55, .0010 + dome * .85), (ra * .25, .0010 + dome)], seg, SCREEN, s.M, u, v)
        else:
            s.face.strip([ring(ra, .0010)], SCREEN, s.M)
        s.art.append((u, v, ra * 2, ra * 2, draw, 0, .55))
        s.glass.strip([ring(ra - .0006, .0068)], 0, s.M)
        for q, L, wd in needles or ([(value, .80, .075)] if value is not None else []):
            a = sc(q)
            N = s.M @ tilt(u, v, .0026, turn=-a)
            L, wd = L * ra, wd * ra
            s.marks.raised([(-wd / 2, -.20 * ra), (wd / 2, -.20 * ra), (wd * .42, L * .78), (0, L), (-wd * .42, L * .78)], [(0, 0), (0, .0006)], 0, N)
            s.solid.turn([(.13 * ra, .0024), (.13 * ra, .0040), (.09 * ra, .0044)], 12, SEAL, s.M, u, v)
        if knob:
            s.knob(u - r * .84, v - r * .84, .0042, .010, w=.003)
        return s

    def display(s, u, v, w, h, art, edge=.0155, glow=.75, top=5, bottom=5, side=6, depth=.013, knobs=True):
        """Multifunction display: bezel with keys on every side and a recessed screen of w by h."""
        W, H = w + 2 * edge, h + 2 * edge
        L = [[(x, y, q) for x, y in rrect(a, b, r_, 2, u, v)] for a, b, r_, q in ((W, H, .006, 0), (W, H, .006, depth - .002), (W - .004, H - .004, .005, depth), (w + .006, h + .006, .003, depth), (w + .002, h + .002, .002, depth - .0015), (w, h, .0015, .0035))]
        s.solid.strip(L, 0, s.M, cap=False)
        s.face.strip([L[-1]], SCREEN, s.M)
        s.art.append((u, v, w, h, art, glow, .10))
        key = lambda x, y, a, b: s.solid.raised(rrect(a, b, 0, 0, u + x, v + y), [(0, depth - .0002), (0, depth + .0022), (.0008, depth + .0032)], SEAL, s.M)
        for n, sy in ((top, 1), (bottom, -1)):
            for i in range(n):
                x = w * ((i + .5) / n - .5)
                key(x, sy * (h / 2 + edge / 2 + .0008), .0120, .0070)
        for i in range(side):
            y = h * (.5 - (.14 + .76 * (i + .5) / side))
            for sx in (-1, 1):
                key(sx * (w / 2 + edge / 2 + .0008), y, .0070, .0110)
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = sx * (W / 2 - .0070), sy * (H / 2 - .0070)
                if knobs and sy < 0:
                    s.knob(u + x, v + y, .0050, .009, w=depth, seg=14)
                else:
                    s.screw(u + x, v + y, depth - .0002, .0026)
        return s

    def screen(s, u, v, w, h, art, glow=.6, rim=.003, t=.004):
        """Small framed window (radio read-out, CDU glass)."""
        L = [[(x, y, q) for x, y in rrect(a, b, .0015, 1, u, v)] for a, b, q in ((w + 2 * rim, h + 2 * rim, 0), (w + 2 * rim, h + 2 * rim, t - .0008), (w + 2 * rim - .0016, h + 2 * rim - .0016, t), (w + .001, h + .001, t), (w, h, t - .0016))]
        s.solid.strip(L, 0, s.M, cap=False)
        s.face.strip([L[-1]], SCREEN, s.M)
        s.art.append((u, v, w, h, art, glow, .14))
        return s

    def lights(s, u, v, w, h, art, glow=.5, t=.004):
        """Annunciator block: one raised caption panel."""
        s.solid.raised(rrect(w + .005, h + .005, .0015, 1, u, v), [(0, 0), (0, t - .001), (.0008, t), (.0024, t)], 0, s.M, cap=False)
        s.face.raised(rrect(w, h, .0006, 1, u, v), [(0, t - .002), (0, t + .0006), (.0004, t + .001)], SCREEN, s.M)
        s.art.append((u, v, w, h, art, glow, .35))
        return s

    def knob(s, u, v, r=.007, h=.013, w=.002, a=None, skirt=False, mat=SEAL, seg=18, mark=True):
        """Fluted knob, with a white pointer line if an angle (clockwise from up) is given."""
        p = [(r * 1.06, w), (r * 1.06, w + h * .10), (r * .97, w + h * .16), (r * .92, w + h * .86), (r * .80, w + h)]
        if skirt:
            p = [(r * 1.55, w), (r * 1.55, w + .0014), (r * 1.40, w + .0024), (r * 1.0, w + .0030), *p[2:]]
        n = len(p)
        s.solid.turn(p, seg, mat, s.M, u, v, knurl=.10, knurled=(n - 3, n - 2) if skirt else (n - 4, n - 3, n - 2))
        if a is not None and mark:
            N = s.M @ tilt(u, v, w, turn=-a)
            s.marks.raised(rrect(r * .15, r * .72, .0001, 1, 0, r * .42), [(0, h - .0002), (0, h + .0003)], 0, N)
        return s

    def selector(s, u, v, r=.008, a=0, w=.002, h=.014):
        """Bar knob: round skirt with a grip rib, pointing at angle a."""
        s.solid.turn([(r * 1.25, w), (r * 1.25, w + .002), (r * 1.1, w + .0034)], 20, SEAL, s.M, u, v)
        N = s.M @ tilt(u, v, w, turn=-a)
        s.solid.raised([(-r * .34, -r * .95), (r * .34, -r * .95), (r * .34, r * .62), (0, r * 1.1), (-r * .34, r * .62)], [(0, .003), (0, h - .0012), (r * .10, h)], SEAL, N)
        s.marks.raised(rrect(r * .12, r * .8, .0001, 1, 0, r * .42), [(0, h - .0002), (0, h + .0003)], 0, N)
        return s

    def toggle(s, u, v, pos=1, w=.002, size=1.0, mat=BARE, side=0):
        """Bat-handle switch. pos 1 up, 0 centre, -1 down."""
        k = size
        s.solid.turn([(.0058 * k, w), (.0058 * k, w + .0018 * k), (.0050 * k, w + .0022 * k)], 6, BARE, s.M, u, v, phase=.3)
        s.solid.turn([(.0036 * k, w + .002 * k), (.0036 * k, w + .0052 * k), (.0026 * k, w + .0058 * k)], 10, BARE, s.M, u, v)
        N = s.M @ tilt(u, v, w + .0045 * k, 17 * pos, 17 * side)
        s.solid.turn([(.0014 * k, 0), (.0017 * k, .006 * k), (.0026 * k, .0135 * k), (.0024 * k, .0158 * k), (.0014 * k, .0170 * k)], 8, mat, N)
        return s

    def guard(s, u, v, open_=False, w=.002, mat=REDPAINT):
        """Hinged red switch cover over a toggle."""
        for e in (-1, 1):
            s.solid.raised(rrect(.0020, .010, .0004, 1, u + e * .0070, v + .0125), [(0, w), (0, w + .0085), (.0005, w + .009)], DARK, s.M)
        N = s.M @ tilt(u, v + .0135, w + .0065, 0, 0) @ (np.eye(4) if not open_ else tilt(0, 0, 0, 100))
        if open_:
            s.toggle(u, v, 1, w)
        s.solid.raised([(-.0062, -.024), (.0062, -.024), (.0062, .002), (-.0062, .002)], [(0, -.0062), (0, .0072), (.0012, .0085)], mat, N)
        s.solid.raised([(-.0062, -.0285), (.0062, -.0285), (.0062, -.0235), (-.0062, -.0235)], [(0, .0012), (0, .0038), (.0006, .0044)], mat, N)
        return s

    def button(s, u, v, w=.011, h=.011, t=None, w0=.002, high=.0035, mat=SEAL, c=INK, size=.0024, f="sans"):
        """Push key with its legend on top."""
        s.face.raised(rrect(w, h, 0, 0, u, v), [(0, w0), (0, w0 + high - .0008), (.0008, w0 + high)], mat, s.M)
        if t:
            s.label(u, v, t, size, c, f=f)
        return s

    def lamp(s, u, v, mat=GREEN, r=.0032, w=.002):
        s.solid.turn([(r * 1.5, w), (r * 1.5, w + .002), (r * 1.15, w + .0026), (r * 1.05, w + .0026)], 12, DARK, s.M, u, v)
        s.solid.turn([(r, w + .0024), (r * .9, w + .0040), (r * .5, w + .0052)], 12, mat, s.M, u, v)
        return s

    def breaker(s, u, v, t=None, amp=None, popped=False, w=.002, size=.0019, lite=False):
        """Push-pull circuit breaker with a white collar when it has popped."""
        if not lite:
            s.solid.turn([(.0066, w), (.0066, w + .0016), (.0054, w + .0026)], 6, BARE, s.M, u, v, phase=u * 41)
        h = .0105 if popped else .0062
        s.solid.turn([(.0044, w + (0 if lite else .002)), (.0046, w + h - .0008), (.0040, w + h)], 8 if lite else 9, SEAL, s.M, u, v)
        if popped:
            s.marks.turn([(.00415, w + .003), (.00415, w + .0055)], 10, 0, s.M, u, v, cap=False)
        if amp:
            s.ink.append(lambda p: p.text((u + s.w / 2) * 1000, (s.h - v) * 1000, amp, 2.0, INK, f="bold"))
        if t:
            s.label(u, v - .0110, t, size)
        return s

    # ---- complete control heads
    def cdu(s, u, v0, rows, title, tag):
        """Control display unit, .146 wide and .145 tall from v0: screen, line keys, full keyboard."""
        s.plate(u, v0 + .0735, .146, .145)
        s.screen(u, v0 + .108, .092, .056, cdu_page(92, 56, rows, title), .7)
        for i in range(5):
            for e in (-1, 1):
                s.button(u + e * .0572, v0 + .129 - i * .0105, .0095, .0066, "-", size=.0022)
        s.label(u - .004, v0 + .0725, tag, .0022)
        for i, t in enumerate(("RTE", "COM", "IFF", "PPOS", "MRK", "DIR", "MSG")):
            s.button(u - .0555 + i * .0185, v0 + .0640, .0150, .0078, t, size=.0021)
        for i, t in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ./"):
            s.button(u - .0600 + (i % 7) * .0118, v0 + .0520 - (i // 7) * .0118, .0098, .0098, t, size=.0032)
        for i, t in enumerate(("1", "2", "3", "4", "5", "6", "7", "8", "9", "CLR", "0", "ENT")):
            s.button(u + .0300 + (i % 3) * .0128, v0 + .0520 - (i // 3) * .0118, .0108, .0098, t, size=.0032 if len(t) == 1 else .0020)
        return s

    def ics(s, u, v, title, w=.146, h=.057, slim=False):
        """Intercom head: monitor switches, transmit selector, volume."""
        s.plate(u, v, w, h).label(u, v + h / 2 - .0055, title, .0022)
        for i, t in enumerate(("1", "2", "3", "4", "NAV", "HOT")):
            s.toggle(u - .0545 + i * .0165, v + .0110, 1 if i in (0, 1, 4) else -1, size=.72).label(u - .0545 + i * .0165, v + .0005, t, .0021)
        s.knob(u + .0545, v + .0110, .0080, .013, a=40).label(u + .0545, v - .0035, "VOL", .0021)
        s.selector(u - .0385, v - .0165, .0075, -30).label(u - .0160, v - .0115, "ICS  1  2  3  PVT", .0020, anchor="lm").label(u - .0160, v - .0195, "XMIT SELECT", .0020, anchor="lm")
        return s

    def radio(s, u, v, title, freq, w=.146, h=.057):
        """Radio control head: lit frequency window, two tuning knobs, mode keys."""
        s.plate(u, v, w, h).label(u, v + h / 2 - .0055, title, .0022)
        s.screen(u - .0125, v + .0080, .062, .0150, lcd(62, 15, (freq + "  T/R",), AMBER, (14, 8, 0), 6.0), .9)
        for x in (-.0580, .0445):
            s.knob(u + x, v + .0065, .0075, .014, skirt=True, a=((u + x + v) * 9000) % 360)
        for i, t in enumerate(("OFF", "MAIN", "BOTH", "ADF")):
            s.button(u - .0395 + i * .0200, v - .0155, .0165, .0085, t, size=.0021)
        s.label(u + .0445, v - .0135, "SQ", .0021).label(u - .0580, v - .0135, "MHZ", .0021)
        return s

    # ---- output
    def build(s, m, mat="plastic", set="panel", bone="Fuselage", scale=1.8, more=(), lod=1, solid_scale=1.0, prefix=""):
        """Turn the board into parts. more: extra objects joined into the hardware part."""
        n = prefix + s.name
        out = []
        if s.face.f:
            o = m.part(n + "_Face", [s.face.obj()], bone=bone, mat=mat, set=set, module=s.module, lod=3)
            o["uv_scale"] = scale
            out.append(o)
        if s.solid.f or more:
            o = m.part(n, [*([s.solid.obj()] if s.solid.f else []), *more], bone=bone, mat=mat, set=set, module=s.module, lod=lod)
            o["uv_scale"] = solid_scale
            out.append(o)
        if s.marks.f:
            out.append(m.part(n + "_Marks", [s.marks.obj()], bone=bone, mat="white", set=set, module=s.module, lod=1))
        if s.glass.f:
            out.append(m.part(n + "_Glass", [s.glass.obj()], bone=bone, mat="glass", set="glass", module=s.module, lod=1))
        return out

    def local(s, c, i):
        """Board coordinates of texels (handles the ground stance)."""
        S = np.array(c.m.stance_matrix(), np.float32)
        M = S @ s.M.astype(np.float32)
        d = c.P[i] - M[:3, 3]
        return d @ M[:3, 0], d @ M[:3, 1], d @ M[:3, 2], c.N[i] @ M[:3, 2], M

    def paint(s, c, ppm=3.4, prefix="", glow=1.0):
        """Artwork before the weathering, so lettering wears with its panel. Screens and dials are not weathered."""
        n = prefix + s.name
        i = c.at(n + "_Face", mat="screen")
        if len(i):
            u, v, w, nz, M = s.local(c, i)
            o, r, up = M[:3, 3], M[:3, 0], M[:3, 1]
            for cu, cv, W, H, draw, g, rough in s.art:
                k = i[(np.abs(u - cu) < W / 2 + .001) & (np.abs(v - cv) < H / 2 + .001) & (np.abs(w) < .03) & (nz > .5)]
                if len(k):
                    im = np.clip(draw(), 0, 1)
                    im = np.concatenate([im, np.ones_like(im[..., :1])], 2)
                    c.image(k, im, (cu, cv), (W + .0004, H + .0004), (o, r, up), glow=g * glow, rough=rough)
                    if g:
                        c.col[k, :3] *= .18
        if s.ink:
            p = Pic(s.w * 1000, s.h * 1000, ppm, alpha=True)
            for f in s.ink:
                f(p)
            i = np.concatenate([c.at(n + "_Face", mat=["plastic", "seal", "metal_dark", "paint*", "interior"]), c.at(n)])
            if len(i):
                _, _, w, nz, M = s.local(c, i)
                k = i[(np.abs(w) < .03) & (nz > .6)]
                im = p.done()
                im[..., 3] *= .93
                c.image(k, im, (0, s.h / 2), (s.w, s.h), (M[:3, 3], M[:3, 0], M[:3, 1]), rough=.6)
                j = k[c.col[k, :3].max(1) > .16]                     # lettering is lit from behind, faintly
                c.emis[j] = c.col[j, :3] * .18 * glow


def cable(points, r=.004, seg=8, mat=SEAL, n=None):
    """Smooth wire or hose through the points."""
    from fc import kit
    return kit.pipe(kit.spline(points, n or max(8, 5 * len(points))), r, seg, mat)


def hose(points, r=.02, seg=9, mat=SEAL, pitch=.018, n=None):
    """Corrugated duct."""
    from fc import kit
    ps = kit.spline(points, 60)
    L = sum((b - a).length for a, b in zip(ps, ps[1:]))
    k = n or max(10, int(L / pitch) * 2)
    ps = kit.spline(points, k)
    return kit.sweep([(math.cos(a) * r, math.sin(a) * r) for a in np.linspace(0, math.tau, seg, endpoint=False)], ps, mat, scale=[1 if i % 2 else .86 for i in range(k)])


def coil(points, r=.0028, R=.007, turns=18, mat=SEAL, seg=4, per=6):
    """Curly intercom cord along a path."""
    from fc import kit
    ax = kit.spline(points, turns * per)
    out, prev = [], None
    for i, p in enumerate(ax):
        t = (ax[min(i + 1, len(ax) - 1)] - ax[max(i - 1, 0)]).normalized()
        u = (prev - t * prev.dot(t)).normalized() if prev else kit._frame(t)[0]
        prev = u
        a = math.tau * i / per
        out.append(p + (u * math.cos(a) + t.cross(u) * math.sin(a)) * R)
    return kit.pipe(out, r, seg, mat)


# ================================================================ crew-station hardware both cockpits use
def box(center, size, bev=0.0, mat=0, rot=None, seg=1):
    """kit.box with a single chamfer: half the triangles, for the many small parts of a cockpit."""
    from fc import kit
    return kit.box(center, size, bev, mat, rot, seg)


def bolts(points, axis, r=.006, h=.004, mat=BARE, seg=6):
    """Hex heads without hidden faces."""
    m = Mesh()
    for i, p in enumerate(points):
        m.turn([(r, -h * .3), (r, h * .75), (r * .78, h)] if r > .0052 else [(r, -h * .3), (r * .92, h)], seg, mat, basis_at(p, axis, (.3, .5, .81)), phase=i * .7)
    return [m.obj("bolts")]


def _V(p):
    from mathutils import Vector
    return Vector(p)


def cushion(w, l, t, place, channels=(), across=(), crown=.010, r=.028, groove=.006, corner=.05, mat=13, piping=.0028, nu=6, nv=8, side_roll=0.0):
    """Stitched seat pad of w (u) by l (v) and height t. place(u, v, h) -> world point. channels: v positions (0 to 1) of seams across the pad,
    across: u positions of seams along it. side_roll lifts the edges into a bolster."""
    def lines(half, n, seams):
        q = [half * (2 * i / n - 1) for i in range(1, n)]
        q += [e * (half - d) for e in (-1, 1) for d in (0, r * .14, r * .62)]
        for s in seams:
            c = (s * 2 - 1) * half
            q = [x for x in q if abs(x - c) > .012] + [c - .008, c, c + .008]
        return sorted(q)
    U, V = lines(w / 2, nu, across), lines(l / 2, nv, channels)
    us, vs = [(s * 2 - 1) * w / 2 for s in across], [(s * 2 - 1) * l / 2 for s in channels]
    verts, faces = [], []
    e = lambda d: math.sqrt(max(0, 1 - (1 - min(d / r, 1)) ** 2))
    for v in V:
        for u in U:
            a, b = abs(u) / (w / 2), abs(v) / (l / 2)
            x, y = u * (1 - corner * b ** 9), v * (1 - corner * a ** 9)
            h = t * .35 + (t * .65) * e(w / 2 - abs(u)) * e(l / 2 - abs(v))
            h += crown * (1 - a * a) * (1 - b * b) + side_roll * a ** 4 * e(w / 2 - abs(u)) * e(l / 2 - abs(v))
            for q, k in ((u, us), (v, vs)):
                for c in k:
                    h -= groove * math.exp(-((q - c) / .0045) ** 2) * min(1, 3 * e(w / 2 - abs(u)) * e(l / 2 - abs(v)))
            if a > .9999 or b > .9999:
                h = 0
            verts.append(place(x, y, h))
    n = len(U)
    for j in range(len(V) - 1):
        for i in range(n - 1):
            a = j * n + i
            faces.append((a, a + 1, a + n + 1, a + n))
    m = Mesh()
    m.add([tuple(p) for p in verts], faces, mat)
    out = [m.obj("cushion")]
    if piping:
        from fc import kit
        edge = [(u, V[0]) for u in U[::2]] + [(U[-1], v) for v in V[1::2]] + [(u, V[-1]) for u in U[-2::-2]] + [(U[0], v) for v in V[-2:0:-2]]
        P = [_V(place(u * (1 - corner * (abs(v) / (l / 2)) ** 9), v * (1 - corner * (abs(u) / (w / 2)) ** 9), t * .36)) for u, v in edge]
        c = sum(P, _V((0, 0, 0))) / len(P)
        up = (_V(place(0, 0, .01)) - _V(place(0, 0, 0))).normalized()
        k = [(math.cos(a) * piping, math.sin(a) * piping) for a in np.linspace(0, math.tau, 5, endpoint=False)]
        out.append(kit.sweep(k, [p + (p - c).normalized() * .0005 for p in P], mat, up, closed=True))
    return out


def ribbon(points, normals, width, thick=.0022, mat=8, n=None, wave=0.0, seed=0.0):
    """Webbing laid along points, its flat side towards the matching normals."""
    from fc import kit
    n = n or max(6, 4 * len(points))
    ps, ns = kit.spline(points, n), kit.spline(normals, n)
    L = []
    for i, p in enumerate(ps):
        t = (ps[min(i + 1, n - 1)] - ps[max(i - 1, 0)]).normalized()
        s = ns[i].cross(t).normalized()
        q = t.cross(s)
        k = wave * math.sin(i * .9 + seed) * math.sin(math.pi * i / (n - 1))
        a, b = s * width / 2, q * thick / 2
        L.append([tuple(p + q * (k + o) + d) for d, o in ((-a - b, .0004), (a - b, -.0004), (a + b, 0), (-a + b, 0))])
    m = Mesh()
    m.strip(L, mat, cap=False)
    k = len(L) - 1
    m.add(L[0], [(0, 3, 2, 1)], mat), m.add(L[k], [(0, 1, 2, 3)], mat)
    return m.obj("ribbon")


def basis_at(p, n, t):
    """4x4 whose local z is n and local y is close to t."""
    z = _V(n).normalized()
    x = _V(t).cross(z).normalized()
    y = z.cross(x)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, p
    return M


def adjuster(m, p, n, t, w=.044):
    """Webbing length adjuster: frame with a knurled bar."""
    M = basis_at(p, n, t)
    m.raised(rrect(w + .012, .030, .004, 2), [(0, .0006), (0, .0036), (.0008, .0044)], BARE, M)
    m.raised(rrect(w * .98, .011, .002, 1, 0, .001), [(0, .0036), (0, .0068), (.0014, .0080)], DARK, M)


def buckle(m, p, n, t, r=.030):
    """Rotary release buckle with five lugs."""
    M = basis_at(p, n, t)
    for a in (28, -28, 95, -95, 180):
        q = M @ tilt(0, 0, 0, turn=-a)
        m.raised(rrect(.030, .030, .004, 1, 0, r + .004), [(0, .0030), (0, .0058), (.0006, .0064)], BARE, q)
    m.turn([(r, .0), (r, .010), (r - .002, .012), (r * .80, .012), (r * .78, .0145)], 24, DARK, M)
    m.turn([(r * .72, .012), (r * .72, .019), (r * .64, .021)], 24, BARE, M)
    m.raised(rrect(r * 1.5, r * .34, .003, 2), [(0, .0205), (0, .0265), (.0014, .0280)], REDPAINT, M @ tilt(0, 0, 0, turn=20))


def boot(p, axis, r0, r1, h, folds=5, seg=20, mat=RUBBER, collar=True):
    """Pleated rubber boot round a lever."""
    from fc import kit
    prof = [(r0 * 1.18, 0), (r0 * 1.18, .004), (r0, .006)]
    for i in range(folds):
        t0, t1 = (i + .15) / folds, (i + .65) / folds
        a, b = r0 + (r1 - r0) * t0, r0 + (r1 - r0) * t1
        prof += [(a, .006 + (h - .006) * t0), (b * .84, .006 + (h - .006) * t1)]
    prof += [(r1, h), (r1 * .7, h + .003)]
    m = Mesh()
    m.turn(prof, seg, mat, basis_at(p, axis, (1, 0, .01)))
    if collar:
        for i in range(6):
            a = math.tau * i / 6
            m.turn([(.0035, .003), (.0035, .006), (.002, .007)], 6, BARE, basis_at(p, axis, (1, 0, .01)), r0 * 1.09 * math.cos(a), r0 * 1.09 * math.sin(a))
    return m.obj("boot")


def stick_grip(p, up, fwd, s=1.0, thumb=-1):
    """Cyclic grip: moulded body, trigger, two hat switches, buttons and a guarded red one. p is where the tube enters. thumb: side (local x) of the pinky switch.
    Local axes: x to the right, y forward, z up the grip."""
    M = basis_at(p, up, fwd)
    m = Mesh()
    rows = [(-.012, .0165, .0165, 0), (0, .0175, .0185, 0), (.006, .0230, .0260, .001), (.012, .0215, .0250, .001), (.030, .0185, .0225, .002), (.052, .0190, .0240, .003), (.074, .0180, .0225, .004), (.094, .0190, .0235, .006), (.108, .0225, .0270, .009), (.122, .0245, .0300, .012), (.136, .0240, .0290, .014), (.146, .0205, .0240, .015), (.150, .0140, .0160, .015)]
    L = []
    for z, a, b, y0 in rows:
        c = []
        for i in range(20):
            t = math.tau * i / 20
            f = lambda q, e: math.copysign(abs(q) ** e, q)
            fin = .0016 * math.sin(z * 210) * max(0, math.sin(t)) if .02 < z < .09 else 0      # finger grooves in front
            c.append((a * f(math.cos(t), .82) * s, (b + fin) * f(math.sin(t), .82) * s + y0 * s, z * s))
        L.append(c)
    m.strip(L, 0, M)
    F = lambda x, y, z, ax=0, ay=0, turn=0: M @ tilt(x * s, y * s, z * s, ax, ay, turn)
    # thumb face looks aft and up
    T = F(0, -.0115, .135, -52)
    m.raised(rrect(.044 * s, .034 * s, .008 * s, 3), [(0, -.004), (0, .0025), (.0012, .0035)], 0, T)
    A = lambda x, y, w=.0030: T @ tilt(x * s, y * s, w * s)
    m.turn([(.0070, 0), (.0070, .0014), (.0030, .0030), (.0030, .0058), (.0056, .0066), (.0056, .0082), (.0036, .0090)], 12, SEAL, A(-.0105, .005), knurl=.12, knurled=(4, 5))       # trim hat
    m.turn([(.0060, 0), (.0060, .0014), (.0028, .0028), (.0028, .0048), (.0044, .0054), (.0044, .0068), (.0028, .0074)], 12, DARK, A(.0110, .006), knurl=.12, knurled=(4, 5))
    m.turn([(.0040, 0), (.0040, .0030), (.0030, .0036)], 12, REDPAINT, A(.0005, -.0085)), m.turn([(.0056, 0), (.0056, .0020), (.0045, .0026), (.0043, .0010)], 12, SEAL, A(.0005, -.0085), cap=False)
    m.turn([(.0032, 0), (.0032, .0026), (.0024, .0030)], 10, SEAL, A(.0135, -.0085))
    # trigger
    G = F(0, .024, .106)
    m.strip([[(x * s, y * s, z * s) for x, y in ((-.0045, y0 - .008), (.0045, y0 - .008), (.0040, y0 + .003), (-.0040, y0 + .003))] for z, y0 in ((-.018, .0035), (-.015, .0070), (-.008, .0082), (.001, .0070), (.008, .0030))], REDPAINT, G)
    # side switch and pinky lever
    m.raised(rrect(.012 * s, .018 * s, .003 * s, 2), [(0, 0), (0, .0035 * s), (.0010, .0045 * s)], SEAL, F(thumb * .0185, .004, .060) @ _side(thumb))
    return m.obj("grip")


def _side(e):
    """Turn local z to point along +-x."""
    a = np.eye(4)
    a[:3, :3] = np.array([[0, 0, e], [e, 0, 0], [0, 1, 0]], float)
    return a


def twist_grip(m, p0, p1, r=.0165, ribs=7, mat=RUBBER):
    """Ribbed motorcycle-style throttle between two points."""
    d = _V(p1) - _V(p0)
    L = d.length
    prof = [(r * .8, 0), (r * 1.18, .001), (r * 1.18, .006), (r, .008)]
    for i in range(ribs):
        a = .008 + (L - .016) * i / ribs
        b = (L - .016) / ribs
        prof += [(r, a + b * .15), (r * 1.09, a + b * .30), (r * 1.09, a + b * .75), (r, a + b * .90)]
    prof += [(r * 1.18, L - .006), (r * 1.18, L - .001), (r * .8, L)]
    m.turn(prof, 14, mat, basis_at(p0, d, (0, 1, .1)))


def handle_box(m, p, fwd, up, w, l, h, mat=0):
    """Switch box at the end of a lever: returns the matrix of its top face (x right, y forward, z out)."""
    M = basis_at(p, up, fwd)
    m.raised(rrect(w, l, .006, 2), [(.004, -h / 2), (0, -h / 2 + .004), (0, h / 2 - .003), (.003, h / 2)], mat, M)
    m.raised([(-x, y) for x, y in rrect(w - .008, l - .008, .004, 2)], [(0, h / 2 - .004)], mat, M @ np.diag([1., 1., -1., 1.]))
    return M @ tilt(0, 0, h / 2)


def pedal(m, pad, pivot, w=.088, h=.105, lean=34, fwd=(1, 0, 0), side=1):
    """Rudder pedal on an arm: ribbed plate, heel lip, side cheeks and a tube to the pivot. pad is the centre of the plate."""
    from fc import kit
    a = math.radians(lean)
    up = _V((math.sin(a), 0, math.cos(a)))
    out = _V((-math.cos(a), 0, math.sin(a)))
    M = basis_at(pad, out, up)
    m.raised(rrect(w, h, .010, 2), [(.002, -.006), (0, -.004), (0, .000), (.0012, .0015)], BARE, M)
    m.raised([(-x, y) for x, y in rrect(w, h, .010, 2)], [(0, .006)], DARK, M @ np.diag([1., 1., -1., 1.]))
    for i in range(6):
        m.raised(rrect(w * .82, .0055, .002, 1, 0, h * (-.36 + .145 * i)), [(0, .001), (.0008, .0045)], BARE, M)
    for e in (-1, 1):
        m.raised(rrect(.004, h * .62, .0015, 1, e * (w / 2 + .001), -h * .10), [(0, -.006), (0, .014), (.001, .015)], BARE, M)
    m.raised(rrect(w, .005, .0015, 1, 0, -h / 2 + .001), [(0, -.006), (0, .016), (.001, .017)], BARE, M)
    b = _V(pad) - out * .006
    q = _V(pivot)
    k = b + _V((.035, 0, -.03))
    return [kit.pipe([b, k, q], .0095, 10, DARK), kit.cyl(q - _V((0, .020, 0)), q + _V((0, .020, 0)), .017, seg=16, mat=DARK, bev=.003),
            kit.box(b + _V((.008, 0, -.004)), (.020, .040, .046), .004, DARK, _rot_y(lean))]


def _rot_y(deg):
    from mathutils import Matrix
    return Matrix.Rotation(math.radians(deg), 3, "Y")


def seat_back(z):
    """x of the front of the back shell at height z."""
    return .118 - (z - 1.08) * .092


def seat_shell(s, y0, outboard, inboard, half=.2185):
    """Armoured bucket: one lofted shell from the lip of the pan to the shoulders, plus side plates given as (x, z) outlines.
    All seat parts are described around the Little Bird seat: cushion top at x = .36, z = 1.08. Move them for another aircraft."""
    from fc import kit
    back = seat_back
    # armoured bucket: one shell lofted from the front lip of the pan up to the shoulders
    path = [(.560, 1.004), (.545, 1.018), (.400, 1.012), (.240, 1.002), (.165, 1.008), (.128, 1.045), (back(1.12), 1.12), (back(1.25), 1.25), (back(1.40), 1.40), (back(1.52), 1.52), (back(1.62), 1.62), (back(1.70), 1.70), (back(1.735), 1.735)]
    wide = [.170, .196, .206, .210, .212, .214, .216, .218, .220, .210, .178, .148, .110]
    lift = [.004, .020, .050, .080, .100, .095, .075, .055, .050, .046, .034, .020, .008]              # how far the edges curl towards the sitter
    ns_ = 26
    ps = kit.spline([_V((x, 0, z)) for x, z in path], ns_)
    t_ = np.linspace(0, len(path) - 1, ns_)
    wd, lf = np.interp(t_, range(len(path)), wide), np.interp(t_, range(len(path)), lift)
    L = []
    for i, p in enumerate(ps):
        d = (ps[min(i + 1, ns_ - 1)] - ps[max(i - 1, 0)]).normalized()
        nn = _V((d.z, 0, -d.x))                          # towards the sitter
        nn = nn if nn.x > -.2 and (nn.z > 0 or nn.x > 0) else -nn
        prof = []
        for q in np.linspace(-1, 1, 11):
            c = lf[i] * max(0, (abs(q) - .62) / .38) ** 1.7
            prof.append((q * wd[i], c))
        fr = [p + nn * c + _V((0, y, 0)) for y, c in prof]
        bk = [p + nn * (c - .010) + _V((0, y * 1.012, 0)) for y, c in prof]
        L.append([(v.x, v.y + y0, v.z) for v in fr + bk[::-1]])
    shell = kit.loft(L, 0)
    o = [shell]
    for e, pl in ((s, outboard), (-s, inboard)):
        a, b = sorted((y0 + e * half, y0 + e * (half + .011)))
        o.append(kit.bevel(kit.prism(kit.round_poly(pl, .035, 4), "xz", a, b, 0), .0025, 2, 40))
        o += bolts([(x, y0 + e * (half + .011), z) for x, z in ((.13, 1.035), (.29, 1.035), (.44, 1.035)) + (((.14, 1.44), (.13, 1.28)) if e == s else ())], (0, e, 0), .0060, .0035)
    return o


def seat_cushions(y0):
    back = seat_back
    # cushions: pan, back with lumbar roll, headrest
    dent = lambda u, v: .010 * math.exp(-((abs(u) - .085) / .07) ** 2 - ((v + .06) / .12) ** 2)
    c = cushion(.390, .395, .052, lambda u, v, h: (.345 + v * 1.0, y0 - u, 1.018 + h + .014 * smooth(.08, .20, v) + .020 * max(0, (abs(u) - .13) / .065) ** 2 - dent(u, v) * (h > .01)), (.36, .68), (.27, .73), .010, .024, .007, .05, 0)
    lum = lambda v: .016 * math.exp(-((v + .16) / .09) ** 2)
    c += cushion(.372, .560, .042, lambda u, v, h: (back(1.375 + v) + .004 + h * .92 + lum(v) * (h > .01) + .026 * max(0, (abs(u) - .115) / .07) ** 2, y0 + u * (1 - .28 * smooth(.12, .28, v)), 1.375 + v), (.22, .44, .66, .84), (), .008, .022, .007, .05, 0)
    c += cushion(.200, .100, .040, lambda u, v, h: (back(1.690) + .006 + h, y0 + u, 1.690 + v), (), (), .008, .020, .004, .08, 0)
    return c


def harness(s, y0, at, seed=0.0):
    """Five-point harness, lying as the last man left it: at is where the buckle rests (x, offset from the middle)."""
    back = seat_back
    bx, by, bz = at[0], y0 + at[1], 1.0975 if s < 0 else 1.1035
    w, h = [], Mesh()
    N = _V((.35, 0, .94))
    sf = lambda z: back(z) + .060 + .016 * math.exp(-((z - 1.215) / .09) ** 2)
    for e in (1, -1):
        k = e * s
        off = .012 * k
        pts = [(back(1.60) + .012, y0 + e * .052, 1.665), (back(1.62) + .052, y0 + e * .058, 1.628), (sf(1.50) - .002, y0 + e * (.074 + off), 1.50), (sf(1.36), y0 + e * (.082 + off * 2), 1.36), (sf(1.24) + .004, y0 + e * (.080 + off), 1.24), (sf(1.14) + .020, y0 + e * (.066), 1.142), (.235, y0 + e * .046, 1.100), (bx - .030, by + e * .020, bz + .004)]
        ns = [(0, 0, 1), (.8, 0, .6), (1, 0, .1), (1, 0, 0), (1, 0, .05), (.85, 0, .5), (.3, 0, .95), (0, 0, 1)]
        w.append(ribbon(pts, ns, .046, .0022, 0, 28, .0035, e * 2 + seed))
        c = _V(pts[3]).lerp(_V(pts[4]), .45 + .25 * k)
        adjuster(h, c + _V((.0015, 0, 0)), (1, 0, 0), (0, 0, 1))
        w.append(ribbon([c + _V((.004, e * .002, -.012)), c + _V((.010, e * .008, -.055)), c + _V((.006 + .010 * (k > 0), e * .016, -.110 - .03 * (k > 0)))], [(1, 0, 0), (1, 0, .1), (1, 0, -.1)], .044, .0020, 0, 9))      # free tail
        # padded shoulder sleeve
        q = [_V(p) + _V((.003, 0, 0)) for p in pts[1:4]]
        w.append(ribbon([q[0], q[1], q[2] + _V((0, 0, .03))], ns[1:4], .060, .010, SEAL, 12))
        # lap belts from the pan corners
        lap = [(.150, y0 + e * .206, 1.040), (.160, y0 + e * .196, 1.092), (.205, y0 + e * .150, 1.104 + .004 * (k > 0)), (bx - .008, by + e * .090, bz + .002), (bx, by + e * .030, bz + .004)]
        w.append(ribbon(lap, [(0, -e, .2), (.1, -e * .3, .9), (0, -e * .1, 1), (0, 0, 1), (0, 0, 1)], .046, .0022, 0, 18, .0025, e + 4 * s))
        adjuster(h, _V(lap[3]) + _V((-.006, e * .024, .0015)), (0, 0, 1), (.12, e, 0))
        h.raised(rrect(.030, .050, .008, 2), [(0, 0), (0, .004), (.0008, .005)], BARE, basis_at((.148, y0 + e * .2135, 1.030), (0, -e, 0), (.1, 0, 1)))
    w.append(ribbon([(.556, y0, 1.012), (.548, y0, 1.066), (.505, y0 + .003, 1.103), (.420, y0 + .006 * s, 1.099), (bx + .030, by, bz + .003)], [(1, 0, 0), (.8, 0, .6), (.1, 0, 1), (0, 0, 1), (0, 0, 1)], .046, .0022, 0, 16, .003, 2 * s))
    adjuster(h, (.455, y0 + .005 * s, 1.1035), (0, 0, 1), (1, 0, 0))
    buckle(h, (bx, by, bz + .004), (0, .05 * s, 1), (-1, .25 * s, 0), .029)
    return [*w, h.obj()]


def compass(b):
    """Magnetic compass on a small board of .060 by .056."""
    ring = lambda q, w: [(x, y + .028, w) for x, y in circle(q, 26)]
    b.solid.strip([ring(.027, -.040), ring(.030, -.034), ring(.030, -.004), ring(.028, .000), ring(.0235, .000), ring(.0215, -.004)], 0, b.M, cap=False)
    b.solid.strip([[(-x, y, w) for x, y, w in ring(.027, -.040)]], 0, b.M)
    b.face.strip([ring(.0215, -.004)], SCREEN, b.M)
    b.art.append((0, .028, .043, .043, compass_card, .10, .10))
    b.solid.raised(rrect(.044, .010, .001, 1, 0, -.006), [(-.010, -.012), (0, -.006), (0, .001)], 0, b.M)


def compass_card():
    p = Pic(43, 43, 6, (10, 11, 11))
    p.rect(3, 13, 40, 30, (16, 17, 17))
    for i in range(-9, 10):
        x = 21.5 + 17.5 * math.sin(math.radians(i * 9))
        h = i * 5 + 30
        p.line([(x, 25), (x, 29.4 if h % 10 else 28)], INK, .35)
        if h % 30 == 0:
            p.text(x, 19, {0: "N", 90: "E", -30: "33"}.get(h, str(h // 10 % 36)), 4.6, INK)
    p.line([(21.5, 11), (21.5, 32)], (240, 190, 40), .45)
    p.text(21.5, 36.5, "HDG", 2.2, INK)
    return p.done()


def cross():
    m = np.zeros((90, 90), np.float32)
    m[32:58, 4:86], m[4:86, 32:58] = 1, 1
    return m


def extinguisher(b0):
    """Hand fire bottle standing at b0, valve and lever on top."""
    from fc import kit
    c = lambda x, y, z: _V(b0) + _V((x, y, z))
    return [kit.lathe([(0, 0), (.034, 0), (.0435, .010), (.045, .024), (.045, .235), (.040, .262), (.024, .280), (.017, .286), (.017, .300), (0, .300)], c(0, 0, 0), (0, 0, 1), 24, 0),
            kit.cyl(c(0, 0, .296), c(0, 0, .322), .014, seg=12, mat=BARE, bev=.003), box(c(0, .018, .338), (.018, .105, .007), .003, DARK, _rot_x(12)), box(c(0, .015, .322), (.016, .090, .006), .002, DARK),
            kit.cyl(c(-.012, 0, .310), c(-.034, 0, .310), .0090, seg=10, mat=BARE, bev=.002), kit.cyl(c(0, -.012, .312), c(0, -.050, .300), .0065, .010, seg=10, mat=DARK, bev=.002),
            kit.pipe([c(0, .010, .330), c(-.02, .020, .335), c(-.022, .024, .312)], .0016, 5, YELLOW)]


def extinguisher_bracket(b0, d):
    """Two clamps and a back plate; the wall is d ahead of (+) or behind (-) the bottle's axis."""
    from fc import kit
    c = lambda x, y, z: _V(b0) + _V((x, y, z))
    e = math.copysign(1, d)
    o = []
    for z in (.060, .200):
        o += [kit.lathe([(.0452, -.010), (.0475, -.010), (.0475, .010), (.0452, .010)], c(0, 0, z), (0, 0, 1), 24, 0), box(c(d - e * .018, 0, z), (.034, .050, .020), .003, 0), box(c(-e * .050, 0, z), (.012, .022, .026), .003, DARK)]
    return o + [box(c(d, 0, .130), (.008, .070, .260), .002, 0), box(c(d / 2, 0, -.004), (.060, .070, .008), .002, 0)]


def _rot_x(deg):
    from mathutils import Matrix
    return Matrix.Rotation(math.radians(deg), 3, "X")



def cull(ob, axis, limit=.7):
    """Drop faces that look along `axis` and can never be seen, such as the underside of a floor."""
    import bmesh
    a = _V(axis).normalized()
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.normal_update()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.dot(a) > limit], context="FACES")
    bm.to_mesh(ob.data)
    bm.free()
    return ob
