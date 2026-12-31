"""Printed labels, stencils and instrument faces of the cargo set, drawn with PIL and the pipeline's stroke letters. No real brands."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

from fc import lettering

INK, WHITE, GREEN, ORANGE, YELLOW, RED, BLUE = (28, 28, 26), (222, 220, 210), (38, 92, 50), (186, 88, 26), (206, 160, 34), (168, 30, 22), (40, 82, 132)
S = 1400                                                           # drawing pixels per metre before the label is scaled to the texture


class Sheet:
    def __init__(self, w, h, bg=None, scale=S):
        self.k, self.w, self.h = scale, w, h
        self.im = Image.new("RGBA", (max(8, int(w * scale)), max(8, int(h * scale))), (*(bg or (0, 0, 0)), 255 if bg else 0))
        self.d = ImageDraw.Draw(self.im)

    def box(self, x, y, w, h, c, r=0):
        """Rectangle by centre, metres from the middle of the label, y up."""
        k = self.k
        a = [(self.w / 2 + x - w / 2) * k, (self.h / 2 - y - h / 2) * k, (self.w / 2 + x + w / 2) * k, (self.h / 2 - y + h / 2) * k]
        self.d.rounded_rectangle(a, r * k, fill=(*c, 255))

    def frame(self, x, y, w, h, c, t):
        for dx, dy, a, b in ((0, h / 2 - t / 2, w, t), (0, -h / 2 + t / 2, w, t), (w / 2 - t / 2, 0, t, h), (-w / 2 + t / 2, 0, t, h)):
            self.box(x + dx, y + dy, a, b, c)

    def text(self, lines, x, y, h, c=INK, width=None):
        """Text block centred at x, y; h is the letter height, shrunk when it would be wider than width."""
        lines = [lines] if isinstance(lines, str) else lines
        m, w, hh = lettering.render(lines)
        if width and w * h > width:
            h = width / w
        W, H = max(1, int(w * h * self.k)), max(1, int(hh * h * self.k))
        a = Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
        self.im.paste(Image.new("RGBA", (W, H), (*c, 255)), (int((self.w / 2 + x) * self.k - W / 2), int((self.h / 2 - y) * self.k - H / 2)), a)

    def poly(self, pts, c, x=0, y=0, s=1):
        self.d.polygon([((self.w / 2 + x + a * s) * self.k, (self.h / 2 - y - b * s) * self.k) for a, b in pts], fill=(*c, 255))

    def bars(self, x, y, w, h, seed, c=INK):
        q, a = random.Random(seed), x - w / 2
        while a < x + w / 2 - .002:
            t = q.choice((.0014, .0014, .0026, .0038))
            self.box(a + t / 2, y, t, h, c)
            a += t + q.choice((.0016, .0016, .0030))

    def arrays(self):
        a = np.asarray(self.im, np.float32) / 255
        rgb = np.where(a[..., :3] <= .04045, a[..., :3] / 12.92, ((a[..., :3] + .055) / 1.055) ** 2.4)
        return np.concatenate([rgb, a[..., 3:]], -1).astype(np.float32)


def arrow_up(s, x, y, h, c=INK):
    p = [(-.12, -.5), (.12, -.5), (.12, .12), (.34, .12), (0, .5), (-.34, .12), (-.12, .12)]
    s.poly(p, c, x - h * .36, y, h), s.poly(p, c, x + h * .36, y, h), s.box(x, y - h * .62, h * 1.5, h * .09, c)


def glass(s, x, y, h, c=INK):
    s.poly([(-.28, .5), (.28, .5), (.22, .10), (.05, -.05), (.05, -.38), (.24, -.5), (-.24, -.5), (-.05, -.38), (-.05, -.05), (-.22, .10)], c, x, y, h)


def umbrella(s, x, y, h, c=INK):
    s.poly([(math.cos(t) * .5, math.sin(t) * .42 + .02) for t in np.linspace(0, math.pi, 14)], c, x, y, h)
    s.box(x, y - h * .16, h * .06, h * .55, c), s.box(x + h * .09, y - h * .44, h * .22, h * .06, c)


def flame(s, x, y, h, c):
    s.poly([(0, .52), (.10, .30), (.09, .10), (.17, .20), (.26, .0), (.25, -.24), (.12, -.44), (-.12, -.44), (-.25, -.24), (-.24, .0), (-.13, .14), (-.10, .32)], c, x, y, h)


def diamond(num, cls="3", bg=RED):
    s = Sheet(.26, .26)
    r = .128
    q = lambda k: [(0, r * k), (r * k, 0), (0, -r * k), (-r * k, 0)]
    s.poly(q(1), WHITE), s.poly(q(.965), bg), s.poly(q(.90), WHITE), s.poly(q(.875), bg)
    flame(s, 0, .058, .062, WHITE), s.box(0, .018, .060, .005, WHITE)
    s.box(0, -.014, .150, .044, WHITE), s.text(num, 0, -.014, .032), s.text(cls, 0, -.076, .030, WHITE)
    return s


def tag(w, h, title, lines, seed, stripe=BLUE):
    s = Sheet(w, h, WHITE, 2600)
    s.box(0, h * .5 - h * .13, w, h * .26, stripe), s.text(title, 0, h * .5 - h * .135, h * .145, WHITE, w * .9)
    for i, t in enumerate(lines):
        s.text(t, 0, h * .16 - i * h * .155, h * .085, INK, w * .88)
    s.bars(0, -h * .355, w * .74, h * .17, seed)
    return s


def rack(kind, w, h, seed):
    s = Sheet(w, h, {"server": (30, 32, 34), "switch": (46, 52, 58), "disk": (24, 25, 27), "power": (38, 39, 40)}[kind], 2600)
    q = random.Random(seed)
    dark, lite, led, amber = (8, 9, 10), (92, 96, 100), (60, 230, 90), (240, 160, 30)
    if kind == "server":
        for i in range(6):
            x = -w / 2 + .030 + i * .040
            s.box(x, 0, .034, h * .74, dark), s.box(x, -h * .30, .034, .003, lite), s.box(x + .012, h * .27, .004, .003, led if q.random() < .8 else amber)
        for i in range(14):
            for j in range(5):
                s.box(.055 + i * .009, h * (-.30 + j * .15), .0055, .0055, dark, .002)
        s.box(w / 2 - .016, h * .15, .010, .010, (20, 90, 160), .005), s.text("SRV-%02d" % (seed % 40 + 1), w / 2 - .024, -h * .25, .0065, lite)
    elif kind == "switch":
        for i in range(24):
            s.box(-w / 2 + .030 + i * .0135, -.002, .0105, .012, dark), s.box(-w / 2 + .030 + i * .0135, .009, .003, .0024, led if q.random() < .6 else dark)
        for i in range(2):
            s.box(w / 2 - .050 + i * .022, 0, .016, .014, (120, 122, 118))
    elif kind == "disk":
        for j in range(3):
            for i in range(4):
                x, y = -w / 2 + .055 + i * .100, h * (.31 - j * .31)
                s.box(x, y, .094, h * .27, (56, 58, 61), .002), s.box(x + .004, y, .070, h * .19, dark)
                for k in range(9):
                    s.box(x - .024 + k * .007, y, .003, h * .15, (40, 42, 44))
                s.box(x - .041, y + .008, .004, .004, led if q.random() < .85 else amber), s.box(x - .041, y - .008, .004, .004, (50, 130, 240))
    else:
        s.box(-w * .28, 0, .13, h * .62, dark), s.box(-w * .28, 0, .118, h * .50, (28, 60, 44)), s.text("230 V  50 HZ", -w * .28, .012, .010, (120, 230, 150)), s.text("LOAD 38", -w * .28, -.012, .010, (120, 230, 150))
        for i in range(5):
            s.box(.02 + i * .030, 0, .020, .034, dark), s.box(.02 + i * .030, .006, .012, .014, (150, 30, 22) if i == 4 else lite)
        for i in range(8):
            s.box(w / 2 - .020, h * (-.34 + i * .10), .026, .0022, dark)
    return s


def carton(kind, w, h, seed, side):
    s = Sheet(w, h)
    q = random.Random(seed)
    if kind == "esd":
        s.box(0, h * .10, w * .62, h * .52, YELLOW)
        y = h * .12
        s.poly([(0, .5), (.55, -.45), (-.55, -.45)], INK, -w * .18, y, h * .36), s.poly([(0, .36), (.43, -.38), (-.43, -.38)], YELLOW, -w * .18, y, h * .36)
        s.poly([(-.20, -.22), (-.05, .12), (.06, .02), (.14, .10), (.20, -.10), (.02, -.24)], INK, -w * .18, y, h * .36)
        s.text(["CAUTION", "STATIC", "SENSITIVE"], w * .12, y, h * .085, INK, w * .33)
        s.text("LOT %d" % (5500 + seed), -w * .22, -h * .34, .012), s.bars(w * .20, -h * .34, w * .34, h * .13, seed)
        return s
    title = {"ration": "FIELD RATIONS", "beans": "DRY BEANS", "rice": "WHITE RICE"}[kind]
    c = {"ration": GREEN, "beans": (126, 48, 30), "rice": BLUE}[kind]
    s.box(0, h * .34, w * 1.0, h * .20, c), s.text(title, 0, h * .34, h * .115, WHITE, w * .88)
    s.text({"ration": ["12 MEALS  MENU %s" % "ABCD"[seed % 4], "GROSS 11 KG"], "beans": ["10 X 1 KG BAGS", "GROSS 10.6 KG"], "rice": ["10 X 1 KG BAGS", "GROSS 10.4 KG"]}[kind], 0 if not side else -w * .14, h * .06, h * .075, INK, w * (.88 if not side else .60))
    if side:
        arrow_up(s, w * .36, h * .06, h * .22)
        glass(s, w * .24, -h * .30, h * .18), umbrella(s, w * .40, -h * .30, h * .18)
        s.text(["LOT %d" % (6200 + seed * 7), "PACKED 03 26"], -w * .26, -h * .30, h * .058)
    else:
        s.bars(0, -h * .27, w * .52, h * .16, seed), s.text("LOT %d" % (6200 + seed * 7), 0, -h * .43, h * .055)
    return s


def make(name, w, h, p):
    seed = p.get("seed", 0)
    if name == "cement":
        s = Sheet(w, h)
        s.box(0, h * .30, w, h * .20, ORANGE), s.text("PORTLAND CEMENT", 0, h * .30, h * .115, WHITE, w * .92)
        s.text("25 KG", -w * .26, h * -.02, h * .20, INK), s.text(["CEM I 42.5 N", "KEEP DRY"], w * .22, h * -.02, h * .085, INK)
        umbrella(s, w * .42, -h * .32, h * .16), s.text(["WEAR GLOVES AND EYE PROTECTION", "MIX WITH CLEAN WATER"], -w * .10, -h * .32, h * .055, INK, w * .7)
    elif name == "cement_end":
        s = Sheet(w, h)
        s.box(-w * .34, 0, w * .26, h * .70, ORANGE), s.text("25 KG", -w * .34, 0, h * .38, WHITE, w * .22), s.text("CEMENT 42.5", w * .13, 0, h * .42, INK, w * .6)
    elif name == "cement_side":
        s = Sheet(w, h)
        s.text("PORTLAND CEMENT", 0, 0, h * .55, ORANGE)
    elif name == "steeltag":
        s = tag(w, h, "STRIP COIL  DC01", ["1.5 X 220 MM   366 KG", "HEAT 88213   COIL 07"], 3, BLUE)
    elif name == "oil":
        s = Sheet(w, h, WHITE)
        s.box(0, h * .34, w, h * .32, YELLOW), s.text("LUBRICATING OIL", 0, h * .34, h * .13, INK, w * .9)
        s.text(["HEAVY DUTY ENGINE", "SAE 15W-40"], -w * .14, h * .02, h * .078, INK, w * .62), s.bars(-w * .16, -h * .30, w * .50, h * .20, 11), s.text("LOT 2214", -w * .16, -h * .455, h * .05)
        d = Image.fromarray(np.asarray(diamond("3082", "9", (236, 234, 226)).im)).resize((int(h * .52 * s.k),) * 2, Image.LANCZOS)
        s.im.alpha_composite(d, (int(w * .69 * s.k), int(h * .42 * s.k)))
    elif name in ("un1202", "un1203"):
        s = diamond(name[2:])
    elif name == "rackplate":
        s = Sheet(w, h, (196, 190, 172))
        s.frame(0, 0, w, h, INK, .003), s.text(["FUEL CANS 8 X 20 L", "MAX STACK 3", "NO SMOKING"], 0, 0, h * .14, INK, w * .86)
    elif name == "pumpplate":
        s = tag(w, h, "TRANSFER PUMP", ["400 L/MIN   4.1 KW", "FUEL AND OIL ONLY"], 5, RED)
    elif name == "casetag":
        s = tag(w, h, p.get("name2", "EQUIPMENT"), ["S/N %05d  WT %d KG" % (10400 + seed * 137, 38 + seed * 3), "NSN 5895-01-%03d-%04d" % (310 + seed * 7, 2200 + seed * 31)], seed + 9, (32, 104, 122))
    elif name.startswith("rk_"):
        s = rack(name[3:], w, h, seed)
    elif name == "handling":
        s = Sheet(w, h)
        arrow_up(s, -w * .28, h * .06, h * .62), glass(s, w * .10, 0, h * .80), umbrella(s, w * .36, 0, h * .80)
    elif name == "csc":
        s = Sheet(w, h, (150, 150, 146), 2600)
        s.frame(0, 0, w, h, INK, .002), s.text(["CSC SAFETY APPROVAL", "DATE MANUFACTURED 04 24", "MAX GROSS 6350 KG", "STACKING 31750 KG", "RACKING 15240 KG"], 0, 0, h * .085, INK, w * .9)
    else:
        s = carton(name.replace("_side", ""), w, h, seed, name.endswith("_side"))
    return s.arrays()
