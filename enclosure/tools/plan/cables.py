"""The three cable drawings: from the left, from behind and from the right.

The route of every cable is given in millimetres in the axes of the box: x to the right as
seen from the front, y towards the back, z up from the table.
"""
import math

INK, DIM, BOARD = "#1d2125", "#4a5159", "#e9dcc3"
BLACK, RED, YELLOW, BLUE, GREEN = "#1d1e20", "#d0342c", "#d99100", "#1c7ed6", "#2f9e44"
GREY, DARK, ORANGE, EDGE = "#d5d9dd", "#5b626a", "#f0a35e", "#b8641b"


def turns(yc, start, turn, n=10, r=34, x=112):
    """Points on the drum of a cable reel."""
    a = [math.radians(start + turn * k / n) for k in range(n + 1)]
    return [(x, yc + r * math.cos(t), 169 + r * math.sin(t)) for t in a]


def strip(a, z):
    return (-109.6 + z, 36, 239 + a)


def canon(a, z):
    return (-109.6 + z, -36, 239 + a)


def el(x, y, z):
    return (x, y - 100, z + 19)


# name, colour, drawn width, route
WIRES = [
    ("230 V from the wall to the power strip", BLACK, 2.6, [(-86, 240, 2), (-86, 190, 6), (-86, 140, 8), (-86, 104.5, 24), (-90, 97, 50), (-92, 84.5, 79), (-92, 80, 112), strip(-94, 19)]),
    ("230 V to the printer power supply", BLACK, 2.0, [strip(0, 26), (-62, 20, 262), (-80, -20, 316), canon(61, 15)]),
    ("5 V to the Raspberry Pi", RED, 1.7, [(-35.6, 36, 297), (-37, 45, 370), (-32, 46.4, 393), (0, 46.4, 396), (38, 46.4, 393.5), (56, 30, 372), el(66, 104, 320.5)]),
    ("lamp power", YELLOW, 1.7, [(-35.6, 36, 181), (-30, 0, 215), el(-58, 20.6, 261.5)]),
    ("HDMI to the screen", BLUE, 2.6, [el(66, 110, 298.5), (100, 20, 280), (113, -8, 229)] + turns(45, 180, -300) + [el(80, 87, 142)]),
    ("screen USB", GREEN, 1.8, [el(58, 48, 193), (114.5, 2.7, 229), (100, 4, 190), el(60, 40, 142)]),
    ("camera USB", GREEN, 1.8, [el(74, 48, 193), (114.5, -28.1, 229)] + turns(-45, 30, -300) + [(114.5, -18.7, 229), (100, 14, 262), el(0, 95, 288.68)]),
    ("Pico USB", GREEN, 1.8, [el(74, 32, 193), (104, -60, 250), (104, 10, 340), (84, 24.6, 378), (46, 24.6, 393), (0, 24.6, 395), (-46, 24.6, 393), (-74, -20, 370), el(-86, 20.6, 318)]),
    ("24 V to the printer", RED, 1.7, [canon(-61, 15), (-117, -81, 129), (-67, -68.6, 86)]),
    ("printer USB", GREEN, 1.8, [el(58, 32, 193), (114.5, 12.1, 229), (100, -2, 120), (35, -86.9, 67)]),
]

# boxes around the parts of the model: x1, x2, y1, y2, z1, z2
BOX = {
    "strip": (-109.6, -71.6, 10, 62, 145, 333), "canon": (-109.6, -79.1, -66, -6, 178, 300),
    "pi": (40, 90, -100, 10, 212, 351), "lamp": (-113, -39, -100, -79.4, 270.2, 344.8),
    "screen": (-105, 105, -109, -13, 49.75, 200.75), "camera": (-50, 50, -109, -5, 257.7, 357.7),
    "printer": (-67, 114.5, -86.7, 97.7, 53, 110.6),
    "adapter_a": (-85.6, -35.6, 12, 60, 162.5, 199.5), "adapter_b": (-85.6, -35.6, 12, 60, 278.5, 315.5),
    "reel_back": (96, 121, 0, 90, 124, 214), "comb": (107, 121, -47, 31, 223, 235),
    "clip_top_l": (-46, -34, 18.4, 53.6, 389.5, 399), "clip_top_r": (34, 46, 18.4, 53.6, 389.5, 399),
    "clip_left": (-121, -111.5, -97.6, -62.4, 123, 135), "clamp": (-99.5, -90.5, 70.75, 98.25, 70, 88),
    "rail_back": (-87.5, 58, 70.5, 98, 19, 116.6),
}


def spline(p):
    if len(p) == 2:
        return f"M{p[0][0]:.2f} {p[0][1]:.2f}L{p[1][0]:.2f} {p[1][1]:.2f}"
    q, t = [p[0]] + p + [p[-1]], .16
    d = f"M{p[0][0]:.2f} {p[0][1]:.2f}"
    for i in range(1, len(q) - 2):
        a, b, c, e = q[i - 1:i + 3]
        d += (f"C{b[0] + (c[0] - a[0]) * t:.2f} {b[1] + (c[1] - a[1]) * t:.2f} "
              f"{c[0] - (e[0] - b[0]) * t:.2f} {c[1] - (e[1] - b[1]) * t:.2f} {c[0]:.2f} {c[1]:.2f}")
    return d


class View:
    """One side view. `axis` is 0 for looking along y, 1 for looking along x."""

    def __init__(self, k, ox, oy, across, axis):
        self.k, self.ox, self.oy, self.across, self.axis = k, ox, oy, across, axis
        self.shapes, self.texts = [], []

    def X(self, p):
        return self.ox + self.across(p) * self.k

    def Z(self, z):
        return self.oy + (410 - z) * self.k

    def box(self, name, fill, stroke=DIM, label=None, op=1, dy=0, size=3, col=INK):
        b, i = BOX[name], self.axis * 2
        a1, a2 = self.X(b[i]), self.X(b[i + 1])
        x, w, y, h = min(a1, a2), abs(a2 - a1), self.Z(b[5]), (b[5] - b[4]) * self.k
        self.shapes.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="1.2" fill="{fill}" fill-opacity="{op}" stroke="{stroke}" stroke-width=".3"/>')
        lines = label.split("|") if label else []
        for n, line in enumerate(lines):
            self.txt(x + w / 2, y + h / 2 + 1.05 + dy + (n - (len(lines) - 1) / 2) * 3.5, line, size, col)

    def txt(self, x, y, t, size=3, col=INK, anchor="middle", w=600, halo=True):
        h = ' paint-order="stroke" stroke="#fff" stroke-width=".9" stroke-linejoin="round"' if halo and col != "#fff" else ""
        self.texts.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{col}" text-anchor="{anchor}" font-weight="{w}"{h}>{t}</text>')

    def wire(self, i):
        _, c, w, route = WIRES[i]
        q = [(self.X(p[self.axis]), self.Z(p[2])) for p in route]
        for col, width in (("#fff", w * .5 + .7), (c, w * .5)):
            self.shapes.append(f'<path d="{spline(q)}" fill="none" stroke="{col}" stroke-width="{width:.2f}" stroke-linecap="round" stroke-linejoin="round"/>')
        for x, y in (q[0], q[-1]):
            self.shapes.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{w * .42:.2f}" fill="{c}" stroke="#fff" stroke-width=".25"/>')

    def shell(self, half, lid):
        x0, x1 = sorted((self.X(-half), self.X(half)))
        l0, l1 = sorted((self.X(-lid), self.X(lid)))
        m = 9 * self.k

        def r(x, z, w, h, fill, edge=f' stroke="{INK}" stroke-width=".3"', rx=0):
            self.shapes.append(f'<rect x="{x:.2f}" y="{self.Z(z):.2f}" width="{w:.2f}" height="{h * self.k:.2f}" rx="{rx}" fill="{fill}"{edge}/>')

        r(x0, 399, x1 - x0, 380, "#fbf8f2", "")
        for x in (x0, x1 - m):
            r(x, 399, m, 380, BOARD)
        for z in (408, 19):
            r(l0, z, l1 - l0, 9, BOARD)
        for u in (l0 + m, l1 - 29 * self.k):
            r(u, 10, 20 * self.k, 10, "#3a3f45", "", .6)

    def head(self, x, t, sub):
        self.txt(x, self.oy - 9.6, t, 4.4, INK, "middle", 700, False)
        self.txt(x, self.oy - 4.6, sub, 3, DIM, "middle", 500, False)


def figure():
    k, oy = .333, 16
    height = oy + 410 * k + 4
    glass = "#eef0f2"
    # 1. from the left: the front of the booth is on the right
    a = View(k, 6, oy, lambda y: 112 - y, 1)
    a.shell(109, 110)
    a.box("screen", glass, DARK); a.txt(a.X(-88), a.Z(166), "screen", 3, DIM)
    a.box("camera", glass, DARK); a.txt(a.X(-42), a.Z(334), "camera", 3, DIM)
    a.box("lamp", GREY, DARK)
    a.box("printer", GREY, DARK, "printer", dy=2.2); a.box("rail_back", ORANGE, EDGE, op=.85)
    a.box("canon", "#6b7178", INK, "printer|power|24 V", col="#fff"); a.box("strip", "#fff", INK)
    a.box("adapter_a", "#8a9198", INK, "lamp", col="#fff", size=2.8); a.box("adapter_b", "#8a9198", INK, "Pi 5 V", col="#fff", size=2.8)
    a.txt(a.X(36), a.Z(219), "power", 2.8); a.txt(a.X(36), a.Z(208), "strip", 2.8)
    a.box("clip_left", ORANGE, EDGE); a.box("clip_top_l", ORANGE, EDGE)
    for i in (0, 1, 8):
        a.wire(i)
    a.box("clamp", "#d9772a", "#8f4a12")
    a.txt(a.X(60), a.Z(33) + 1, "clamp on the rail", 2.8, INK, "start")
    a.shapes.append(f'<path d="M{a.X(62):.2f} {a.Z(33):.2f}L{a.X(80):.2f} {a.Z(68):.2f}" stroke="{INK}" stroke-width=".25"/>')
    a.txt(a.X(-8), a.Z(148) + 1, "24 V", 2.8, RED); a.txt(a.X(4), a.Z(326), "230 V", 2.8, INK)
    a.head(a.X(0), "Left side: power", "seen from the left, left board off")
    # 2. from behind
    b = View(k, 94, oy, lambda x: 134 - x, 0)
    b.shell(130, 130)
    b.box("screen", glass, DARK, "screen", col=DIM, dy=-3); b.box("camera", glass, DARK, "camera", col=DIM, dy=8)
    b.box("lamp", GREY, DARK); b.txt(b.X(-96), b.Z(376), "lamp", 2.8); b.txt(b.X(-96), b.Z(365.5), "controller", 2.8)
    b.box("pi", "#8a9198", INK, "Raspberry|Pi", col="#fff", dy=7)
    b.box("strip", "#fff", INK); b.txt(b.X(-90.6), b.Z(243), "power", 2.8); b.txt(b.X(-90.6), b.Z(232), "strip", 2.8)
    b.box("adapter_a", "#8a9198", INK, "lamp", col="#fff", size=2.8); b.box("adapter_b", "#8a9198", INK, "Pi 5 V", col="#fff", size=2.8)
    for n in ("reel_back", "comb", "clip_top_l", "clip_top_r"):
        b.box(n, ORANGE, EDGE)
    b.box("printer", GREY, DARK, "printer")
    x1, x2 = b.X(-68), b.X(-120.5)
    b.shapes.append(f'<rect x="{x1:.2f}" y="{b.Z(97):.2f}" width="{x2 - x1:.2f}" height="{53 * k:.2f}" fill="#fdf1c8" stroke="#c99a10" stroke-width=".3" stroke-dasharray="1.2 .8"/>')
    b.txt((x1 + x2) / 2, b.Z(74), "free for", 2.8); b.txt((x1 + x2) / 2, b.Z(63), "the paper", 2.8)
    for i in (3, 2, 7, 6):
        b.wire(i)
    b.txt(b.X(-3), b.Z(385) + 1, "5 V and Pico USB", 2.8); b.txt(b.X(-22), b.Z(236), "lamp", 2.8, "#8a6100")
    b.head(b.X(0), "Under the top: Pi power, lamp USB", "seen from behind, back board off")
    # 3. from the right: the front of the booth is on the left
    c = View(k, 195, oy, lambda y: y + 112, 1)
    c.shell(109, 110)
    c.box("screen", glass, DARK); c.box("camera", glass, DARK)
    c.box("pi", "#8a9198", INK, "Raspberry Pi", col="#fff", dy=-9); c.box("printer", GREY, DARK, "printer", dy=2)
    for yc in (-45, 45):
        c.shapes.append(f'<circle cx="{c.X(yc):.2f}" cy="{c.Z(169):.2f}" r="{45 * k:.2f}" fill="{ORANGE}" fill-opacity=".45" stroke="{EDGE}" stroke-width=".3"/>'
                        f'<circle cx="{c.X(yc):.2f}" cy="{c.Z(169):.2f}" r="{27 * k:.2f}" fill="{ORANGE}" stroke="{EDGE}" stroke-width=".3"/>')
    for i in (4, 5, 6, 9):
        c.wire(i)
    c.box("comb", ORANGE, EDGE, "comb", size=2.6)
    c.txt(c.X(45), c.Z(169) + 1, "HDMI", 2.8); c.txt(c.X(-45), c.Z(169) + 1, "camera USB", 2.8)
    c.txt(c.X(-85), c.Z(116), "screen", 3, DIM); c.txt(c.X(14), c.Z(118), "printer USB", 2.8, "#1f7a37", "start")
    c.head(c.X(0), "Right side: HDMI and USB", "seen from the right, right board off")
    key, x, y = "", 6, height + 3
    for col, t in ((BLACK, "230 V"), (RED, "24 V and 5 V power"), (YELLOW, "lamp"), (BLUE, "HDMI"), (GREEN, "USB"), (ORANGE, "printed holders")):
        thick = col == ORANGE
        key += (f'<rect x="{x:.1f}" y="{y - (2.6 if thick else 2.0):.1f}" width="8" height="{2.8 if thick else 1.6}" rx=".8" fill="{col}"/>'
                f'<text x="{x + 10:.1f}" y="{y:.1f}" font-size="3.3" font-weight="600" fill="{INK}">{t}</text>')
        x += 17 + len(t) * 1.75
    views = (a, b, c)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 275 {height + 7:.1f}" style="width:275mm;height:{height + 7:.1f}mm" font-family="Inter,DejaVu Sans,sans-serif">'
            + "".join(s for v in views for s in v.shapes) + "".join(t for v in views for t in v.texts) + key + "</svg>")
