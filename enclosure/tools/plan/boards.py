"""Read the outline, cut-outs and holes of the six boards from their STL files.

Writes boards.json: for every board the holes seen from the inside of the box, and which of
them go right through.

  python3 boards.py            # uses ../../boards/*.stl
"""
import json
import struct
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
STL = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent.parent / "boards"

# axis that the board is thin in, and which side of it faces the inside of the box
BOARDS = {
    "bottom": (2, 1), "top": (2, -1), "front": (1, 1),
    "back": (1, -1), "left": (0, 1), "right": (0, -1),
}


def load(path):
    data = path.read_bytes()
    n = struct.unpack("<I", data[80:84])[0]
    if len(data) != 84 + 50 * n:
        raise SystemExit(f"not a binary STL: {path}")
    rec = np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")])
    return np.frombuffer(data, dtype=rec, offset=84, count=n)["v"].reshape(-1, 3, 3).astype(float)


def loops(tri, axis, side):
    """Closed outlines of the flat face on that side, as lists of 2D points."""
    lo, hi = tri[..., axis].min(), tri[..., axis].max()
    level = hi if side > 0 else lo
    flat = np.all(np.abs(tri[..., axis] - level) < 1e-3, axis=1)
    other = [i for i in range(3) if i != axis]
    edges = defaultdict(int)
    for t in np.round(tri[flat][:, :, other], 3):
        for i in range(3):
            edges[(tuple(t[i]), tuple(t[(i + 1) % 3]))] += 1
    nxt = {p: q for (p, q) in edges if (q, p) not in edges}
    out = []
    while nxt:
        start = next(iter(nxt))
        loop, cur = [start], nxt.pop(start)
        while cur != start:
            loop.append(cur)
            cur = nxt.pop(cur)
        out.append(np.array(loop))
    return out, (lo, hi)


def describe(loop):
    """('o', x, y, diameter) for a circle, ('p', x1, y1, x2, y2) for anything else."""
    lo, hi = loop.min(0), loop.max(0)
    centre = (lo + hi) / 2
    r = np.linalg.norm(loop - centre, axis=1)
    if len(loop) >= 8 and r.max() - r.min() < 0.02:
        return ("o", round(centre[0], 2), round(centre[1], 2), round(2 * r.mean(), 2))
    return ("p", round(lo[0], 2), round(lo[1], 2), round(hi[0], 2), round(hi[1], 2))


def main():
    result = {}
    for name, (axis, side) in BOARDS.items():
        tri = load(STL / f"{name}.stl")
        faces = {}
        for key, s in (("inside", side), ("outside", -side)):
            found, (lo, hi) = loops(tri, axis, s)
            faces[key] = sorted((describe(l) for l in found), key=lambda x: (x[0] != "p", x[1:]))
        inside = {(x[1], x[2]) for x in faces["inside"] if x[0] == "o"}
        outside = {(x[1], x[2]) for x in faces["outside"] if x[0] == "o"}
        result[name] = {
            "axis": axis, "thickness": round(hi - lo, 2), "items": faces["inside"],
            "through": [list(p) for p in sorted(inside & outside)],
            "blind": [list(p) for p in sorted(inside - outside)],
        }
        print(f"{name}: {hi - lo:.2f} mm, {len(inside & outside)} through holes, {len(inside - outside)} blind")
    (HERE / "boards.json").write_text(json.dumps(result))


if __name__ == "__main__":
    main()
