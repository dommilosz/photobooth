"""Turn the model exported from 3D Builds into one GLB file with named, coloured parts.

    python3 make_glb.py built.json ../../photobooth-with-mounts.glb

built.json is what the CAD tool of the 3D Builds artifact writes with `--built built.json`.
The cables come from ../plan/cables.py. Needs numpy.
"""
import base64
import json
import math
import pathlib
import struct
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "plan"))
import cables  # noqa: E402

LOOK = {  # material name: metallic, roughness
    "MDF": (0.0, 0.9), "PLA": (0.0, 0.62), "360 brass": (0.9, 0.35), "304 stainless": (0.8, 0.4),
}


def linear(hex_colour):
    """glTF wants linear light, the model gives sRGB."""
    c = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]


class Glb:
    def __init__(self):
        self.blob = bytearray()
        self.doc = {"asset": {"version": "2.0", "generator": "make_glb.py"}, "scene": 0, "scenes": [{"nodes": [0]}],
                    "nodes": [], "meshes": [], "materials": [], "accessors": [], "bufferViews": [], "buffers": []}
        self.materials = {}

    def accessor(self, a, target, kind):
        while len(self.blob) % 4:
            self.blob.append(0)
        self.doc["bufferViews"].append({"buffer": 0, "byteOffset": len(self.blob), "byteLength": a.nbytes, "target": target})
        self.blob += a.tobytes()
        e = {"bufferView": len(self.doc["bufferViews"]) - 1, "count": len(a), "type": kind,
             "componentType": {"float32": 5126, "uint16": 5123, "uint32": 5125}[a.dtype.name]}
        if kind == "VEC3" and target == 34962:
            e["min"], e["max"] = a.min(0).tolist(), a.max(0).tolist()
        self.doc["accessors"].append(e)
        return len(self.doc["accessors"]) - 1

    def material(self, name, colour, metallic, roughness):
        key = (name, colour)
        if key not in self.materials:
            self.materials[key] = len(self.doc["materials"])
            self.doc["materials"].append({"name": f"{name} {colour}", "pbrMetallicRoughness": {
                "baseColorFactor": linear(colour) + [1.0], "metallicFactor": metallic, "roughnessFactor": roughness}})
        return self.materials[key]

    def geometry(self, p, n, i):
        i = i.astype("<u2" if len(p) < 65535 else "<u4")
        return (self.accessor(p.astype("<f4"), 34962, "VEC3"), self.accessor(n.astype("<f4"), 34962, "VEC3"),
                self.accessor(i, 34963, "SCALAR"))

    def mesh(self, name, geometry, material):
        p, n, i = geometry
        self.doc["meshes"].append({"name": name, "primitives": [{"attributes": {"POSITION": p, "NORMAL": n}, "indices": i, "material": material}]})
        return len(self.doc["meshes"]) - 1

    def save(self, path):
        while len(self.blob) % 4:
            self.blob.append(0)
        self.doc["buffers"] = [{"byteLength": len(self.blob)}]
        text = json.dumps(self.doc, separators=(",", ":"), ensure_ascii=False).encode()
        text += b" " * (-len(text) % 4)
        with open(path, "wb") as f:
            f.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(text) + 8 + len(self.blob)))
            f.write(struct.pack("<I4s", len(text), b"JSON") + text)
            f.write(struct.pack("<I4s", len(self.blob), b"BIN\0") + bytes(self.blob))


def curve(route, step=3.0):
    """Centripetal Catmull-Rom through the points of a cable, one point every `step` mm."""
    p = [np.array(v, float) for v in route]
    if len(p) == 2:
        return np.array([p[0] + (p[1] - p[0]) * t for t in np.linspace(0, 1, 12)])
    q = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    out = [p[0]]
    for a, b, c, d in zip(q, q[1:], q[2:], q[3:]):
        t0 = 0.0
        t1 = t0 + max(np.linalg.norm(b - a), 1e-6) ** 0.5
        t2 = t1 + max(np.linalg.norm(c - b), 1e-6) ** 0.5
        t3 = t2 + max(np.linalg.norm(d - c), 1e-6) ** 0.5
        for t in np.linspace(t1, t2, max(3, int(np.linalg.norm(c - b) / step)) + 1)[1:]:
            a1 = (t1 - t) / (t1 - t0) * a + (t - t0) / (t1 - t0) * b
            a2 = (t2 - t) / (t2 - t1) * b + (t - t1) / (t2 - t1) * c
            a3 = (t3 - t) / (t3 - t2) * c + (t - t2) / (t3 - t2) * d
            b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
            b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
            out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    return np.array(out)


def tube(points, radius, sides=12):
    """A closed round tube along the points."""
    tangent = np.gradient(points, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    side = np.cross(tangent[0], [0, 0, 1.0])
    if np.linalg.norm(side) < 1e-3:
        side = np.cross(tangent[0], [1.0, 0, 0])
    p, n, i = [], [], []
    for k, (o, t) in enumerate(zip(points, tangent)):
        side = side - t * (side @ t)
        side /= np.linalg.norm(side)
        up = np.cross(t, side)
        for a in range(sides):
            w = 2 * math.pi * a / sides
            v = side * math.cos(w) + up * math.sin(w)
            p.append(o + v * radius)
            n.append(v)
            if k:
                b, c = (k - 1) * sides + a, (k - 1) * sides + (a + 1) % sides
                i += [b, c, b + sides, c, c + sides, b + sides]
    for k, sign in ((0, -1), (len(points) - 1, 1)):
        first = len(p)
        for a in range(sides):
            p.append(p[k * sides + a])
            n.append(tangent[k] * sign)
        for a in range(1, sides - 1):
            i += [first, first + a, first + a + 1] if sign > 0 else [first, first + a + 1, first + a]
    return np.array(p), np.array(n), np.array(i)


def main():
    built, out = json.load(open(sys.argv[1])), sys.argv[2]
    g = Glb()
    # the model is in millimetres with z up, glTF is in metres with y up
    g.doc["nodes"].append({"name": "photobooth", "matrix": [.001, 0, 0, 0, 0, 0, -.001, 0, 0, .001, 0, 0, 0, 0, 0, 1], "children": []})
    geometry, meshes = {}, {}
    for key, s in built["shapes"].items():
        read = lambda k, t: np.frombuffer(base64.b64decode(s[k]), dtype=t)
        geometry[key] = g.geometry(read("positions", "<f4").reshape(-1, 3), read("normals", "<f4").reshape(-1, 3), read("indices", "<u4"))
    for b in built["bodies"]:
        material = b.get("material", "")
        look = LOOK.get(material, (0.0, 0.7))
        key = (b["shape"], material, b["color"])
        if key not in meshes:
            meshes[key] = g.mesh(b["file"].removesuffix(".part"), geometry[b["shape"]], g.material(material or "other", b["color"], *look))
        node = {"name": b["id"].split("#", 1)[1], "mesh": meshes[key], "extras": {"part": b["file"], "about": b["path"][-1]}}
        if material:
            node["extras"]["material"] = material
        m = np.array(b["matrix"], float).reshape(4, 4)
        if not np.allclose(m, np.eye(4)):
            node["matrix"] = [round(float(v), 9) for v in m.reshape(-1)]
        g.doc["nodes"].append(node)
        g.doc["nodes"][0]["children"].append(len(g.doc["nodes"]) - 1)
    for name, colour, width, route in cables.WIRES:
        p, n, i = tube(curve(route), width)
        mesh = g.mesh("cable", g.geometry(p, n, i), g.material("cable", colour, 0.0, 0.5))
        g.doc["nodes"].append({"name": f"cable: {name}", "mesh": mesh})
        g.doc["nodes"][0]["children"].append(len(g.doc["nodes"]) - 1)
    g.save(out)
    print(f"{len(g.doc['nodes']) - 1} parts, {len(g.blob) / 1e6:.2f} MB of geometry")


if __name__ == "__main__":
    main()
