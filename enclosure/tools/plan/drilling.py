"""The board drawings, the jig, a section through a blind hole, and the foil layout."""
from drawing import BOARD, DIM, INK, JIG, NEW, OLD, R, VIEW, Bookkeeper, Drawing, num, through_holes

COUNTS = {}
TALL, SIDE, FLAT, BARE = .312, .304, .36, .385  # scale of front and back, sides, top and bottom, page 8


def front():
    d = Drawing("front", TALL, 20, 20, 5, 18)
    b = Bookkeeper(d, "front")
    b.corners("A", 27, 11, False)
    for p in d.cuts:
        d.rect(p, OLD)
    for u in (27, 233):
        b.put(u, 220, 4, "new", False)
    b.rest()
    COUNTS["front"] = b.done()
    d.hd(0, 27, 6, v2=11, tx="l"); d.hd(233, 260, 6, v1=11, tx="r"); d.hd(0, 260, 11)
    d.vd(0, 11, 6, u2=27, tx="d"); d.vd(369, 380, 6, u1=27, tx="u"); d.vd(0, 220, 6, u2=27)
    d.vd(0, 380, 13); d.vd(0, 220, 6, u2=233, side="r")
    d.txt(d.X(130), d.Y(100), "screen, see page 8", size=2.9, col=OLD, halo=False)
    d.txt(d.X(130), d.Y(250), "camera", size=2.9, col=OLD)
    d.txt(d.X(52.5), d.Y(288.68) + 4.6, "Raspberry Pi", size=2.6, col=OLD)
    d.txt(d.X(214), d.Y(288.68) + 4.6, "lamp", size=2.6, col=OLD)
    d.txt(d.X(214), d.Y(288.68) + 7.6, "controller", size=2.6, col=OLD)
    return d


# What the holes that are already in the author's front board are for. They are numbered on page 8.
OLD_HOLES = [("Screen", 6, lambda u, v: v < 200), ("Camera and lamp holder", 4, lambda u, v: v > 200 and 80 < u < 180),
             ("Raspberry Pi mount", 1, lambda u, v: v > 200 and u < 80), ("Lamp controller holder", 1, lambda u, v: v > 200 and u > 180)]


def old_front_holes():
    """[(number, purpose, u, v, through)] straight from the model, bottom to top and left to right."""
    exact = {}
    for it in R["front"]["items"]:
        if it[0] == "o":
            u, v = VIEW["front"][0](it[1], it[2])
            exact[(round(u, 1), round(v, 1))] = (u, v)
    new = {(27, 11), (233, 11), (27, 220), (233, 220), (27, 369), (233, 369)}
    through, out = through_holes("front"), []
    for purpose, count, mine in OLD_HOLES:
        found = sorted((p for p in exact if p not in new and mine(*p)), key=lambda p: (p[1], p[0]))
        assert len(found) == count, (purpose, found)
        for p in found:
            out.append((len(out) + 1, purpose, *exact[p], p in through))
    assert len(out) + len(new) == len(exact), "a hole of the front board has no number"
    return out


def bare_front():
    """The front board with its openings and the holes for the screen, camera, Raspberry Pi and lamp controller."""
    d = Drawing("front", BARE, 30, 22, 12, 18)
    screen, camera = sorted(d.cuts, key=lambda c: c[1])
    for c in (screen, camera):
        d.rect(c, NEW)
    for u in (27, 233):
        for v in (11, 220, 369):
            d.hole(u, v, 4, "old")
    for n, _, u, v, through in old_front_holes():
        d.hole(u, v, 4, "new", tag=str(n), dx=-4.6 if u < 60 or u > 230 else 4.6, through=through)
    d.hd(0, screen[0], 7, v2=screen[1]); d.hd(screen[0], screen[2], 7, v1=screen[1], v2=screen[1]); d.hd(screen[2], 260, 7, v1=screen[1])
    d.hd(0, camera[0], 6, v2=camera[3], side="t"); d.hd(camera[0], camera[2], 6, v1=camera[3], v2=camera[3], side="t"); d.hd(camera[2], 260, 6, v1=camera[3], side="t")
    d.hd(0, 260, 13)
    d.vd(0, screen[1], 7, u2=screen[0], tx="d" if screen[1] < 20 else None); d.vd(screen[1], screen[3], 7, u1=screen[0], u2=screen[0])
    d.vd(0, camera[1], 16, u2=camera[0]); d.vd(camera[1], camera[3], 16, u1=camera[0], u2=camera[0]); d.vd(0, 380, 24)
    d.txt(d.X(130), d.Y((screen[1] + screen[3]) / 2) + 1, f"screen {num(screen[2] - screen[0])} × {num(screen[3] - screen[1])}", size=3.6, col=NEW, w=700, halo=False)
    d.txt(d.X(130), d.Y((camera[1] + camera[3]) / 2) - .4, "camera", size=3.2, col=NEW, w=700, halo=False)
    d.txt(d.X(130), d.Y((camera[1] + camera[3]) / 2) + 3.6, f"{num(camera[2] - camera[0])} × {num(camera[3] - camera[1])}", size=3.2, col=NEW, w=700, halo=False)
    return d


def back():
    d = Drawing("back", TALL, 20, 20, 12, 18)
    b = Bookkeeper(d, "back")
    b.corners("A", 27, 11, True, low=(-4.3, 0))
    b.put(130, 325, 60, "new", True)
    for u in (91, 169):
        b.put(u, 325, 4, "new", True)
    b.put(178, 108, 35, "new", True)
    COUNTS["back"] = b.done()
    notch = (38, 0, 50, 30)
    d.rect(notch, NEW, rx=2)
    d.add(f'<line x1="{d.X(notch[0]) + .3:.2f}" y1="{d.Y(0):.2f}" x2="{d.X(notch[2]) - .3:.2f}" y2="{d.Y(0):.2f}" '
          f'stroke="#fff" stroke-width=".9"/>')
    d.hd(0, 27, 6, v2=11, tx="l"); d.hd(233, 260, 6, v1=11, tx="r"); d.hd(0, 44, 11, v2=8)
    d.hd(0, 178, 16, v2=108); d.hd(178, 260, 16, v1=108)
    d.hd(0, 130, 5, v2=325, side="t"); d.hd(130, 169, 5, v1=325, v2=325, side="t"); d.hd(91, 130, 10, v1=325, v2=325, side="t")
    d.vd(0, 11, 6, u2=27, tx="d"); d.vd(369, 380, 6, u1=27, tx="u"); d.vd(0, 325, 6, u2=130)
    d.vd(0, 380, 13); d.vd(0, 108, 6, u2=178, side="r")
    d.txt(d.X(130), d.Y(325) + 4.6, "fan", size=2.9, col=NEW, w=700, halo=False)
    d.txt(d.X(130), d.Y(325) + 8, "Ø60", size=2.9, col=NEW, w=700, halo=False)
    d.txt(d.X(178), d.Y(108) - 7.4, "finger Ø35", size=3.1, col=NEW, w=700)
    d.txt(d.X(53) + .6, d.Y(20) + 1, "cord 12 × 30", size=3, col=NEW, w=700, anchor="start")
    d.sides("left side of the booth", "right side of the booth")
    return d


def window(d):
    w = [round(x, 2) for x in d.cuts[0]]
    assert w[1:4:2] == [28.5, 74.5], w
    d.rect(d.cuts[0], NEW, rx=5)
    return w


def left():
    d = Drawing("left", SIDE, 26, 28, 10, 18)
    b = Bookkeeper(d, "left")
    b.corners("B", 18, 11, False)
    b.put(18, 220, 4, "new", False)
    b.put(19, 110, 4, "new", False)
    for u in (64, 136):
        for v in (190, 250):
            b.put(u, v, 4, "new", False)
    COUNTS["left"] = b.done()
    w = window(d)
    assert (w[0], w[2]) == (41.5, 189.5), w
    d.hd(0, 18, 6, v2=11, tx="l"); d.hd(182, 200, 6, v1=11, tx="r"); d.hd(0, 41.5, 11, v2=28.5)
    d.hd(41.5, 189.5, 11, v1=28.5, v2=28.5); d.hd(189.5, 200, 11, v1=28.5, tx="r"); d.hd(0, 200, 16)
    d.hd(0, 64, 5, v2=250, side="t"); d.hd(136, 200, 5, v1=250, side="t")
    d.vd(0, 11, 6, u2=18, tx="d"); d.vd(369, 380, 6, u1=18, tx="u"); d.vd(0, 110, 6, u2=19); d.vd(0, 220, 12, u2=18); d.vd(0, 380, 19)
    d.vd(0, 28.5, 6, u2=189.5, side="r"); d.vd(28.5, 74.5, 6, u1=189.5, u2=189.5, side="r")
    d.vd(0, 190, 13, u2=136, side="r"); d.vd(0, 250, 20, u2=136, side="r")
    d.txt(d.X(115.5), d.Y(51.5) + .6, "paper window 148 × 46", size=3.1, col=NEW, w=700, halo=False)
    d.txt(d.X(19) + 3.4, d.Y(110) + 1.1, "clip, 19 from the front", size=2.8, col=NEW, anchor="start")
    d.txt(d.X(100), d.Y(220) + 1, "power supply straps", size=2.8, col=NEW)
    d.sides("front of the booth", "back of the booth")
    return d


def right():
    d = Drawing("right", SIDE, 26, 28, 15, 18)
    b = Bookkeeper(d, "right")
    b.corners("B", 18, 11, False)
    b.put(182, 220, 4, "new", False)
    for u, v in ((110, 83), (60, 83), (145, 150), (55, 150), (141, 210), (75, 210)):
        b.put(u, v, 4, "new", False)
    COUNTS["right"] = b.done()
    w = window(d)
    assert (w[0], w[2]) == (10.5, 158.5), w
    d.hd(0, 18, 6, v2=11, tx="l"); d.hd(182, 200, 6, v1=11, tx="r"); d.hd(0, 10.5, 11, v2=28.5, tx="l")
    d.hd(10.5, 158.5, 11, v1=28.5, v2=28.5); d.hd(158.5, 200, 11, v1=28.5); d.hd(0, 200, 16)
    d.hd(141, 200, 5, v1=210, side="t"); d.hd(75, 200, 10, v1=210, side="t")
    d.vd(0, 28.5, 6, u2=10.5, tx="d"); d.vd(28.5, 74.5, 6, u1=10.5, u2=10.5); d.vd(0, 150, 12, u2=55); d.vd(0, 380, 19); d.vd(369, 380, 6, u1=18, tx="u")
    d.vd(0, 83, 6, u2=110, side="r"); d.vd(0, 210, 13, u2=141, side="r"); d.vd(0, 220, 20, u2=182, side="r")
    d.txt(d.X(84.5), d.Y(51.5) + .6, "tray window 148 × 46", size=3.1, col=NEW, w=700, halo=False)
    d.txt(d.X(100), d.Y(150) - 3, "reels, 55 from front and back", size=2.8, col=NEW)
    d.txt(d.X(108), d.Y(210) - 3, "cable comb", size=2.8, col=NEW)
    d.txt(d.X(85), d.Y(83) - 3, "pocket, 90 and 140 from front", size=2.8, col=NEW)
    d.sides("back of the booth", "front of the booth")
    return d


def bottom():
    d = Drawing("bottom", FLAT, 20, 20, 14, 18)
    b = Bookkeeper(d, "bottom")
    b.corners("C", 18, 19, True)
    for u in (62, 177):
        for v in (34, 194.5):
            b.put(u, v, 4, "new", True)
    for u in (110, 150):
        b.put(u, 160, 6, "new", True)
    COUNTS["bottom"] = b.done()
    d.hd(0, 18, 6, v2=19, tx="l"); d.hd(242, 260, 6, v1=19, tx="r"); d.hd(0, 62, 11, v2=34); d.hd(177, 260, 11, v1=34); d.hd(0, 260, 16)
    d.hd(0, 110, 5, v2=160, side="t"); d.hd(150, 260, 5, v1=160, side="t")
    d.vd(0, 19, 6, u2=18, tx="d"); d.vd(201, 220, 6, u1=18, tx="u"); d.vd(0, 220, 13)
    d.vd(0, 34, 6, u2=177, side="r"); d.vd(194.5, 220, 6, u1=177, side="r", tx="u"); d.vd(160, 220, 13, u1=150, side="r")
    d.txt(d.X(130), d.Y(160) + 6.4, "2 × Ø6 for the rope", size=3.1, col=NEW, w=700, halo=False)
    d.txt(d.X(119.5), d.Y(34) + 1, "printer rails", size=2.9, col=NEW)
    d.txt(d.X(56), d.Y(194.5) + 5.2, "printer rails", size=2.9, col=NEW, anchor="start")
    d.sides("left side of the booth", "right side of the booth", at=110)
    d.edge("front of the booth")
    return d


def top():
    d = Drawing("top", FLAT, 20, 20, 14, 18)
    b = Bookkeeper(d, "top")
    b.corners("C", 18, 19, False)
    for u in (90, 170):
        b.put(u, 145, 4, "new", False)
    COUNTS["top"] = b.done()
    d.hd(0, 18, 6, v2=19, tx="l"); d.hd(242, 260, 6, v1=19, tx="r"); d.hd(0, 260, 16)
    d.hd(0, 90, 5, v2=145, side="t"); d.hd(170, 260, 5, v1=145, side="t")
    d.vd(0, 19, 6, u2=18, tx="d"); d.vd(201, 220, 6, u1=18, tx="u"); d.vd(0, 220, 13); d.vd(145, 220, 6, u1=170, side="r")
    d.txt(d.X(130), d.Y(145) + 1, "cable clips", size=2.9, col=NEW, halo=False)
    d.edge("front of the booth")
    return d


def jig():
    """The corner jig lying on a corner of a board."""
    k, ox, oy, o = .78, 14, 15, []
    x = lambda u: ox + u * k
    y = lambda v: oy + v * k
    o.append(f'<path d="M{x(0)} {y(0)}H{x(92)}V{y(70)}H{x(0)}z" fill="{BOARD}"/><path d="M{x(92)} {y(0)}H{x(0)}V{y(70)}" fill="none" stroke="{INK}" stroke-width=".45"/>')
    o.append(f'<path d="M{x(-4)} {y(-4)}H{x(48)}V{y(0)}H{x(0)}V{y(38)}H{x(-4)}z" fill="{JIG}"/><path d="M{x(0)} {y(0)}H{x(48)}V{y(32)}Q{x(48)} {y(38)} {x(42)} {y(38)}H{x(0)}z" fill="{JIG}" fill-opacity=".2" stroke="{JIG}" stroke-width=".35"/>')
    o.append(f'<path d="M{x(-4)} {y(-4)}H{x(-14)}Q{x(-16)} {y(-4)} {x(-16)} {y(-2)}V{y(6)}Q{x(-16)} {y(8)} {x(-14)} {y(8)}H{x(-4)}z" fill="{JIG}"/><circle cx="{x(-9)}" cy="{y(2)}" r="{2.2 * k}" fill="#fff"/>')
    for letter, u, v, dx, dy in (("A", 27, 11, 4.6, 1.4), ("B", 18, 11, -4.6, 1.4), ("C", 19, 18, 0, 6)):
        o.append(f'<circle cx="{x(u)}" cy="{y(v)}" r="{2.1 * k}" fill="#fff" stroke="{JIG}" stroke-width=".4"/><text x="{x(u) + dx}" y="{y(v) + dy}" font-size="4.1" font-weight="700" fill="{JIG}" text-anchor="middle">{letter}</text>')
    o.append(f'<text x="{x(24)}" y="{y(-8)}" font-size="3.1" font-weight="600" fill="{JIG}" text-anchor="middle">longer wall</text>')
    o.append(f'<text x="{x(71)}" y="{y(-2)}" font-size="3" fill="{INK}" text-anchor="middle">shorter edge of the board</text>')
    o.append(f'<text x="{x(-3)}" y="{y(55)}" font-size="3" fill="{INK}" text-anchor="middle" transform="rotate(-90 {x(-3)} {y(55)})">longer edge</text>')
    return f'<svg viewBox="0 0 88 71" style="width:66mm;height:53.25mm">{"".join(o)}</svg>'


def section():
    """Section at 2:1: the 9 mm board, the 9 mm jig and the depth stop on the drill bit."""
    k, x0, base, o = 2.0, 41, 52, []
    Y = lambda z: base - z * k
    X = lambda u: x0 + u * k

    def box(u1, z1, u2, z2, fill, st="none", op=1):
        o.append(f'<rect x="{X(u1)}" y="{Y(z2)}" width="{(u2 - u1) * k}" height="{(z2 - z1) * k}" fill="{fill}" stroke="{st}" stroke-width=".3" fill-opacity="{op}"/>')

    def dim(z1, z2, u, t):
        o.append(f'<path d="M{X(u) - 1} {Y(z1)}h2M{X(u) - 1} {Y(z2)}h2M{X(u)} {Y(z1)}V{Y(z2)}" stroke="{DIM}" stroke-width=".25" fill="none"/><text x="{X(u) + 1.6}" y="{(Y(z1) + Y(z2)) / 2 + 1.1}" font-size="3.1" font-weight="600" fill="{INK}">{t}</text>')

    box(-12, 0, 12, 9, BOARD, INK); box(-10, 9, 10, 18, JIG, JIG, .25); box(-6.5, 18, 6.5, 22.5, JIG, JIG, .55)
    o.append(f'<path d="M{X(-2)} {Y(9)}V{Y(3)}L{X(0)} {Y(2)}L{X(2)} {Y(3)}V{Y(9)}z" fill="#fff" stroke="{NEW}" stroke-width=".5"/>')
    o.append(f'<path d="M{X(-1.9)} {Y(24)}V{Y(3)}L{X(0)} {Y(2.05)}L{X(1.9)} {Y(3)}V{Y(24)}z" fill="#c4cad0" stroke="{INK}" stroke-width=".25"/>')
    dim(2, 9, 13.6, "7 with the tip"); dim(0, 2, 13.6, "2 left")
    for z, t in ((20.2, "depth stop"), (13.5, "jig or drill guide")):
        o.append(f'<text x="{X(13.6) + 1.6}" y="{Y(z) + 1}" font-size="3" fill="{JIG}" font-weight="600">{t}</text>')
    o.append(f'<text x="{X(-13)}" y="{Y(4.5) + 1}" font-size="3" fill="{INK}" text-anchor="end">board 9</text>')
    return f'<svg viewBox="0 0 111 56" style="width:85.6mm;height:43.2mm">{"".join(o)}</svg>'


def foil():
    """How the six pieces lie on the 2 m x 67.5 cm roll."""
    k, ox, oy, o = .128, 8, 12, []
    X = lambda u: ox + u * k
    Y = lambda v: oy + v * k
    o.append(f'<rect x="{X(0)}" y="{Y(0)}" width="{2000 * k}" height="{675 * k}" fill="#f6efe6" stroke="{INK}" stroke-width=".4"/>')
    for i in range(22):
        o.append(f'<path d="M{X(0)} {Y(16 + i * 30.6)}C{X(600)} {Y(6 + i * 30.6 + (i % 3) * 9)} {X(1300)} {Y(30 + i * 30.6 - (i % 4) * 7)} {X(2000)} {Y(14 + i * 30.6)}" stroke="#d9bd9f" stroke-width=".18" fill="none"/>')
    for name, size, u, v, w, h in (("Front", "300 × 420", 0, 0, 420, 300), ("Back", "300 × 420", 0, 300, 420, 300),
                                   ("Left side", "240 × 420", 420, 0, 420, 240), ("Right side", "240 × 420", 420, 240, 420, 240),
                                   ("Top", "300 × 260", 840, 0, 260, 300), ("Bottom", "300 × 260", 840, 300, 260, 300)):
        o.append(f'<rect x="{X(u)}" y="{Y(v)}" width="{w * k}" height="{h * k}" fill="#b8763f" fill-opacity=".5" stroke="{NEW}" stroke-width=".45"/>')
        o.append(f'<text x="{X(u + w / 2)}" y="{Y(v + h / 2) - .6}" font-size="4.2" font-weight="700" fill="{INK}" text-anchor="middle">{name}</text><text x="{X(u + w / 2)}" y="{Y(v + h / 2) + 4.4}" font-size="3.6" fill="{INK}" text-anchor="middle">{size}</text>')
    o.append(f'<text x="{X(1550)}" y="{Y(337) - 1}" font-size="4.2" font-weight="600" fill="{DIM}" text-anchor="middle">90 cm spare</text><text x="{X(1550)}" y="{Y(337) + 4.4}" font-size="3.4" fill="{DIM}" text-anchor="middle">for a repair or a second try</text>')

    def h(u1, u2, y, t):
        o.append(f'<path d="M{X(u1)} {y}H{X(u2)}M{X(u1)} {y - 1.2}v2.4M{X(u2)} {y - 1.2}v2.4" stroke="{DIM}" stroke-width=".25"/><text x="{(X(u1) + X(u2)) / 2}" y="{y - 1.2}" font-size="3.4" font-weight="600" fill="{INK}" text-anchor="middle">{t}</text>')

    h(0, 1100, 8, "1100"); h(1100, 2000, 8, "900")
    o.append(f'<path d="M{X(2000) + 4} {Y(0)}V{Y(675)}M{X(2000) + 2.8} {Y(0)}h2.4M{X(2000) + 2.8} {Y(675)}h2.4" stroke="{DIM}" stroke-width=".25"/><text x="{X(2000) + 7.6}" y="{Y(337)}" font-size="3.4" font-weight="600" fill="{INK}" text-anchor="middle" transform="rotate(-90 {X(2000) + 7.6} {Y(337)})">675</text>')
    o.append(f'<path d="M{X(1300)} {Y(600)}H{X(1800)}m-3 -1.6l3 1.6l-3 1.6" stroke="{DIM}" stroke-width=".35" fill="none"/><text x="{X(1550)}" y="{Y(600) - 1.6}" font-size="3.4" fill="{DIM}" text-anchor="middle">direction of the grain</text>')
    return f'<svg viewBox="0 0 275 102" style="width:275mm;height:102mm">{"".join(o)}</svg>'


if __name__ == "__main__":
    for draw in (front, back, left, right, bottom, top, bare_front):
        draw()
    for name, count in COUNTS.items():
        print(name, count)
