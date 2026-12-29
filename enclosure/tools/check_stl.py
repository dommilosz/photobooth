"""Check that STL files are closed solids and list their size and volume.

    python3 check_stl.py ../print/stl/*.stl

Needs numpy. The exit code is 1 when a file has a gap in its surface.
"""
import struct
import sys

import numpy as np

RECORD = np.dtype([("normal", "<3f4"), ("corners", "<9f4"), ("spare", "<u2")])


def read(path):
    data = open(path, "rb").read()
    count = struct.unpack("<I", data[80:84])[0]
    return np.frombuffer(data, dtype=RECORD, offset=84, count=count)["corners"].reshape(-1, 3, 3)


def is_closed(triangles):
    """Every edge has to be used once in each direction."""
    _, index = np.unique(np.round(triangles.reshape(-1, 3), 3), axis=0, return_inverse=True)
    t = index.reshape(-1, 3).astype(np.int64)
    size = int(t.max()) + 1
    edges = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    there, back = edges[:, 0] * size + edges[:, 1], edges[:, 1] * size + edges[:, 0]
    return np.array_equal(np.sort(there), np.sort(back))


def main():
    broken = 0
    for path in sys.argv[1:]:
        t = read(path)
        low, high = t.reshape(-1, 3).min(0), t.reshape(-1, 3).max(0)
        d = t.astype(float)
        volume = np.einsum("ij,ij->i", d[:, 0], np.cross(d[:, 1], d[:, 2])).sum() / 6000
        closed = is_closed(t)
        broken += not closed
        size = " x ".join(f"{v:.1f}" for v in high - low)
        print(f"{'closed' if closed else 'OPEN  '}  {size:>24} mm  {volume:7.1f} cm3  {path}")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
