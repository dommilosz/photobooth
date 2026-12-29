"""Section through both side windows: how the paper goes in, runs through and comes out."""
import math

INK, DIM, BOARD, ORANGE = "#1d2125", "#4a5159", "#e9dcc3", "#f0a35e"
GREY, DARK, HOT, BLUE, BLACK = "#d5d9dd", "#5b626a", "#c2410c", "#1c6fb8", "#2b2d31"
K, X0, TOP, OY = .405, -296, 196, 15


def X(x):
    return (x - X0) * K


def Z(z):
    return OY + (TOP - z) * K


def path(points):
    return "M" + "L".join(f"{X(a):.2f} {Z(b):.2f}" for a, b in points)


def figure():
    shapes, texts = [], []

    def rect(x1, x2, z1, z2, fill, st=DARK, sw=.3, rx=0):
        shapes.append(f'<rect x="{X(x1):.2f}" y="{Z(z2):.2f}" width="{(x2 - x1) * K:.2f}" height="{(z2 - z1) * K:.2f}" rx="{rx}" fill="{fill}" stroke="{st}" stroke-width="{sw}"/>')

    def poly(points, fill, st=DARK, sw=.3):
        shapes.append(f'<path d="{path(points)}Z" fill="{fill}" stroke="{st}" stroke-width="{sw}" stroke-linejoin="round"/>')

    def line(points, c, w, dash="", cap="round"):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        shapes.append(f'<path d="{path(points)}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="{cap}" stroke-linejoin="round"{d}/>')

    def txt(x, z, s, size=3.3, c=INK, a="middle", w=600):
        texts.append(f'<text x="{X(x):.2f}" y="{Z(z):.2f}" font-size="{size}" fill="{c}" text-anchor="{a}" font-weight="{w}" paint-order="stroke" stroke="#fff" stroke-width="1" stroke-linejoin="round">{s}</text>')

    def arrow(x, z, d, c, s=2.3):
        n = math.hypot(*d)
        ux, uz, px, py = d[0] / n, -d[1] / n, X(x), Z(z)
        shapes.append(f'<path d="M{px:.2f} {py:.2f}L{px - ux * s - uz * s * .5:.2f} {py - uz * s + ux * s * .5:.2f}L{px - ux * s + uz * s * .5:.2f} {py - uz * s - ux * s * .5:.2f}Z" fill="{c}"/>')

    def number(x, z, n):
        texts.append(f'<circle cx="{X(x):.2f}" cy="{Z(z):.2f}" r="2.75" fill="{HOT}"/><text x="{X(x):.2f}" y="{Z(z) + 1.3:.2f}" font-size="3.7" font-weight="700" fill="#fff" text-anchor="middle">{n}</text>')

    def dim(a, b, z, s):
        line([(a, z), (b, z)], INK, .3)
        arrow(a, z, (-1, 0), INK, 2.2)
        arrow(b, z, (1, 0), INK, 2.2)
        for q in (a, b):
            line([(q, z - 4), (q, z + 4)], INK, .3)
        txt((a + b) / 2, z + 3.6, s, 3.2)

    # table
    rect(-292, 384, -9, 0, "#d9cbb2", "none")
    line([(-292, 0), (384, 0)], INK, .35)
    # the box in section, broken off at the top
    shapes.append(f'<rect x="{X(-121):.2f}" y="{Z(188):.2f}" width="{242 * K:.2f}" height="{169 * K:.2f}" fill="#fbf8f2"/>')
    for a in (-122, 102):
        rect(a, a + 20, 0, 10, "#3a3f45", "none", rx=.5)
    rect(-130, 130, 10, 19, BOARD, INK)
    for a, b in ((-130, -121), (121, 130)):  # side boards, window from 47.5 to 93.5
        rect(a, b, 19, 47.5, BOARD, INK)
        rect(a, b, 93.5, 188, BOARD, INK)
    zigzag = [(-134 + i * 268 / 16, 188 + (4 if i % 2 else 0)) for i in range(17)]
    poly(zigzag + [(134, 196), (-134, 196)], "#fff", "none")
    line(zigzag, DARK, .3)
    # frames, tunnel, rail
    for a, b in ((-134, -130), (130, 134)):
        rect(a, b, 37, 51, BLACK, "none")
        rect(a, b, 90, 104, BLACK, "none")
    rect(-182, -111, 51.3, 53.5, BLACK, "none")
    poly([(-111, 87.5), (-111, 89.7), (-135, 89.7), (-182, 73.3), (-182, 71.0), (-135, 87.5)], BLACK, "none")
    poly([(-121, 41.5), (-111, 41.5), (-111, 42.8), (-120, 53.5), (-121, 53.5)], BLACK, "none")
    poly([(-121, 99.5), (-111, 99.5), (-111, 98.2), (-120, 87.5), (-121, 87.5)], BLACK, "none")
    poly([(-87.5, 19), (58, 19), (58, 53), (-67, 53), (-67, 74), (-82, 74), (-87.5, 68)], ORANGE, "#b8641b")
    # printer with its front cover open
    poly([(-67, 53), (66, 53), (66, 110.6), (-67, 110.6)], GREY, DARK)
    rect(66, 114.5, 52, 56, "#c3c9ce", DARK)
    txt(-1, 96, "SELPHY CP1500", 3.6, INK)
    txt(-1, 85.5, "front facing right", 2.9, DIM, w=500)
    # tray: body, covers, paper
    poly([(46, 56.6), (249, 56.6), (249, 75), (155, 75), (155, 71.6), (46, 71.6)], "#ffffff", DARK, .35)
    rect(46.5, 200, 58.2, 62.6, "#f6e7a8", "#b99a1b", .25)
    rect(46.2, 154.7, 71.6, 75, "#eef1f8", DARK, .25)
    poly([(156, 74.6), (244, 102.1), (249, 102.1), (249, 75), (244, 75), (244, 99), (157, 72)], "#ffffff", DARK, .35)
    # the way of the sheet
    line([(110, 64.6), (-206, 64.6)], BLUE, .75, "2.2 1.5")
    arrow(-215, 64.6, (-1, 0), BLUE, 3)
    line([(-196, 71), (40, 71)], BLUE, .75, "2.2 1.5")
    arrow(47, 71, (1, 0), BLUE, 3)
    # finished photo on the tray
    line([(70, 76.6), (216.8, 95.2)], HOT, 1.15, cap="butt")
    line([(226, 116), (266, 121)], HOT, .7)
    arrow(273, 121.9, (8, 1), HOT, 3)
    txt(232, 131, "finished photo", 3.3, HOT)
    # labels
    txt(143, 43, "tray", 3.3, INK, "start")
    txt(143, 33.5, "goes 2 cm into the printer", 2.9, DIM, "start", w=500)
    line([(290, 65), (262, 65)], INK, .7)
    arrow(254, 65, (-1, 0), INK, 3)
    txt(-160, 92, "tunnel", 3.1, INK)
    txt(-292, 79, "sheet while printing", 3.3, BLUE, "start")
    txt(-15, 25.5, "rail", 3, INK)
    number(300, 65, 1); number(-218, 52, 2); number(284, 122.5, 3)
    dim(-282, -182, 17, "10 cm free")
    dim(130, 380, 15, "about 25 cm free, to pull the tray out")
    w, h = (384 - X0) * K + 2, Z(-9) + 1
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 {OY - 1} {w:.1f} {h - OY + 1:.1f}" style="width:{w:.1f}mm;height:{h - OY + 1:.1f}mm" font-family="Inter,DejaVu Sans,sans-serif">'
            + "".join(shapes) + "".join(texts) + "</svg>")
