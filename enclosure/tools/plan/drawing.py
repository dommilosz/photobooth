"""Dimensioned drawings of the boards, as SVG in millimetres on paper."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
R = json.loads((HERE / "boards.json").read_text())

INK, NEW, JIG = "#1d2125", "#c2410c", "#1f6f77"
OLD, DIM, BOARD = "#8b929a", "#4a5159", "#f3ead9"

# model coordinates -> (from the left, from the bottom) on the drawing.
# Every board is drawn from the inside of the box, because that is the side to drill from.
VIEW = {
    "front": (lambda a, b: (130 - a, b - 19), 260, 380),
    "back": (lambda a, b: (a + 130, b - 19), 260, 380),
    "left": (lambda a, b: (a + 100, b - 19), 200, 380),
    "right": (lambda a, b: (100 - a, b - 19), 200, 380),
    "bottom": (lambda a, b: (a + 130, b + 110), 260, 220),
    "top": (lambda a, b: (130 - a, b + 110), 260, 220),
}


def num(x):
    x = round(x, 2)
    return str(int(round(x))) if abs(x - round(x)) < 0.03 else str(round(x, 1))


def features(name):
    """Holes (u, v, diameter) and cut-outs (u1, v1, u2, v2) of a board, without its outline."""
    to, w, h = VIEW[name]
    holes, cuts = [], []
    for it in R[name]["items"]:
        if it[0] == "o":
            u, v = to(it[1], it[2])
            holes.append((round(u, 1), round(v, 1), it[3]))
        else:
            u1, v1 = to(it[1], it[2])
            u2, v2 = to(it[3], it[4])
            box = (min(u1, u2), min(v1, v2), max(u1, u2), max(v1, v2))
            if box != (0, 0, w, h):
                cuts.append(box)
    return holes, cuts, w, h


def through_holes(name):
    to = VIEW[name][0]
    return {tuple(round(q, 1) for q in to(*p)) for p in R[name]["through"]}


class Drawing:
    def __init__(self, name, scale, ml, mr, mt, mb):
        self.holes, self.cuts, self.W, self.H = features(name)
        self.sc, self.ml, self.mt = scale, ml, mt
        self.w = self.W * scale + ml + mr
        self.h = self.H * scale + mt + mb
        self.body, self.labels = [], []
        self.add(f'<rect x="{ml}" y="{mt}" width="{self.W * scale:.2f}" height="{self.H * scale:.2f}" '
                 f'fill="{BOARD}" stroke="{INK}" stroke-width=".45"/>')

    def add(self, x):
        self.body.append(x)

    def X(self, u):
        return self.ml + u * self.sc

    def Y(self, v):
        return self.mt + (self.H - v) * self.sc

    def txt(self, x, y, t, size=3.1, col=INK, anchor="middle", w=500, rot=None, halo=True):
        r = f' transform="rotate({rot} {x:.2f} {y:.2f})"' if rot is not None else ""
        h = ' paint-order="stroke" stroke="#fff" stroke-width="1" stroke-linejoin="round"' if halo else ""
        self.labels.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{col}" '
                           f'text-anchor="{anchor}" font-weight="{w}"{h}{r}>{t}</text>')

    def ext(self, x1, y1, x2, y2):
        self.add(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{DIM}" stroke-width=".12"/>')

    def dimline(self, x1, y1, x2, y2, short):
        ends = "" if short else ' marker-start="url(#a)" marker-end="url(#a)"'
        self.add(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{DIM}" stroke-width=".22"{ends}/>')
        if short:
            for x, y in ((x1, y1), (x2, y2)):
                self.add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r=".45" fill="{DIM}"/>')

    def hd(self, u1, u2, off, v1=None, v2=None, side="b", tx=None, col=INK):
        """Horizontal dimension u1..u2, on a line `off` mm below (or above) the board."""
        y = (self.mt + self.H * self.sc + off) if side == "b" else (self.mt - off)
        edge = 0 if side == "b" else self.H
        for u, v in ((u1, v1), (u2, v2)):
            self.ext(self.X(u), self.Y(edge if v is None else v), self.X(u), y + (1 if side == "b" else -1))
        x1, x2 = self.X(u1), self.X(u2)
        self.dimline(x1, y, x2, y, abs(x2 - x1) < 9)
        t = num(abs(u2 - u1))
        if tx == "l":
            self.txt(min(x1, x2) - 1.2, y + 1.1, t, col=col, anchor="end")
        elif tx == "r":
            self.txt(max(x1, x2) + 1.2, y + 1.1, t, col=col, anchor="start")
        else:
            self.txt((x1 + x2) / 2, y + 1.1, t, col=col)

    def vd(self, v1, v2, off, u1=None, u2=None, side="l", tx=None, col=INK):
        """Vertical dimension v1..v2, on a line `off` mm left (or right) of the board."""
        x = (self.ml - off) if side == "l" else (self.ml + self.W * self.sc + off)
        edge = 0 if side == "l" else self.W
        for v, u in ((v1, u1), (v2, u2)):
            self.ext(self.X(edge if u is None else u), self.Y(v), x + (-1 if side == "l" else 1), self.Y(v))
        y1, y2 = self.Y(v1), self.Y(v2)
        self.dimline(x, y1, x, y2, abs(y2 - y1) < 9)
        t = num(abs(v2 - v1))
        if tx == "u":
            self.txt(x, min(y1, y2) - 1.4, t, col=col)
        elif tx == "d":
            self.txt(x, max(y1, y2) + 3.6, t, col=col)
        else:
            self.txt(x, (y1 + y2) / 2 + 1.1, t, col=col)

    def hole(self, u, v, d, kind, tag=None, dx=0, dy=0, through=False):
        x, y = self.X(u), self.Y(v)
        c = {"new": NEW, "jig": JIG, "old": OLD}[kind]
        big = d > 20
        r = max(d / 2 * self.sc, 1.15)
        if kind == "old":
            self.add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="1" fill="{"#fff" if through else c}" stroke="{c}" stroke-width=".3"/>')
            return
        self.add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="{"#fff" if through or big else c}" '
                 f'stroke="{c}" stroke-width="{.45 if big else .6}"/>')
        n = 2.2 if big else r + 1.25
        if big:
            self.add(f'<path d="M{x - n:.2f} {y:.2f}h{2 * n:.2f}M{x:.2f} {y - n:.2f}v{2 * n:.2f}" stroke="{c}" stroke-width=".2"/>')
        else:
            self.add(f'<path d="M{x - n:.2f} {y:.2f}h{n - r:.2f}M{x + r:.2f} {y:.2f}h{n - r:.2f}'
                     f'M{x:.2f} {y - n:.2f}v{n - r:.2f}M{x:.2f} {y + r:.2f}v{n - r:.2f}" stroke="{c}" stroke-width=".25"/>')
        if tag:
            self.txt(x + dx, y + dy + 1.2, tag, size=3.5, col=c, w=700)

    def rect(self, p, col, rx=0, fill="#fff"):
        self.add(f'<rect x="{self.X(p[0]):.2f}" y="{self.Y(p[3]):.2f}" width="{(p[2] - p[0]) * self.sc:.2f}" '
                 f'height="{(p[3] - p[1]) * self.sc:.2f}" rx="{rx * self.sc:.2f}" fill="{fill}" stroke="{col}" '
                 f'stroke-width="{.25 if col == OLD else .5}"/>')

    def edge(self, t, gap=2.2):
        self.txt((self.X(0) + self.X(self.W)) / 2, self.Y(0) - gap, t, size=2.9, col=DIM, halo=False)

    def sides(self, left, right, at=300):
        self.txt(self.X(0) + 3.8, self.Y(at), left, size=2.9, col=DIM, rot=-90, halo=False)
        self.txt(self.X(self.W) - 2.2, self.Y(at), right, size=2.9, col=DIM, rot=-90, halo=False)

    def svg(self):
        return (f'<svg viewBox="0 0 {self.w:.2f} {self.h:.2f}" style="width:{self.w:.2f}mm;height:{self.h:.2f}mm">'
                f'<defs><marker id="a" viewBox="0 0 6 4" refX="5.6" refY="2" markerWidth="9" markerHeight="6" '
                f'orient="auto-start-reverse"><path d="M0 .5L6 2L0 3.5z" fill="{DIM}"/></marker></defs>'
                + "".join(self.body) + "".join(self.labels) + "</svg>")


class Bookkeeper:
    """Makes sure that every hole of the model is drawn exactly once and with the right kind."""

    def __init__(self, drawing, name):
        self.D, self.name = drawing, name
        self.through, self.used, self.count = through_holes(name), set(), {}

    def _book(self, p, kind):
        assert p not in self.used, (self.name, p, "drawn twice")
        self.used.add(p)
        key = (kind, p in self.through)
        self.count[key] = self.count.get(key, 0) + 1

    def put(self, u, v, d, kind, through, **k):
        near = [c for c in self.D.holes if abs(c[0] - u) < .06 and abs(c[1] - v) < .06 and abs(c[2] - d) < .06]
        assert len(near) == 1, (self.name, u, v, d, self.D.holes)
        p = (round(near[0][0], 1), round(near[0][1], 1))
        assert (p in self.through) == through, (self.name, u, v, "through" if p in self.through else "blind")
        self._book(p, kind)
        self.D.hole(u, v, d, kind, through=through, **k)

    def corners(self, letter, a, b, through, low=(4.3, 0), high=(4.3, 0)):
        w, h = self.D.W, self.D.H
        for u, v, dx, dy in ((a, b, low[0], low[1]), (w - a, b, -low[0], low[1]),
                             (a, h - b, high[0], high[1]), (w - a, h - b, -high[0], high[1])):
            self.put(u, v, 4, "jig", through, tag=letter, dx=dx, dy=dy)

    def rest(self):
        """The holes that nobody named are the ones already in the board."""
        for c in self.D.holes:
            p = (round(c[0], 1), round(c[1], 1))
            if p not in self.used:
                self._book(p, "old")
                self.D.hole(c[0], c[1], c[2], "old", through=p in self.through)

    def done(self):
        assert len(self.used) == len(self.D.holes), (self.name, len(self.used), len(self.D.holes))
        return {f"{k} {'through' if t else 'blind'}": n for (k, t), n in self.count.items()}
