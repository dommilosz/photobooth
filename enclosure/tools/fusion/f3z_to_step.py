"""Turn the parts of ../../fusion/PhotoBooth2.f3z into STEP, STL and GLB files, without Fusion.

    pip install cadquery-ocp-novtk zstandard numpy
    python3 f3z_to_step.py                   # writes ../../fusion/step, stl and photobooth-fusion.*
    python3 f3z_to_step.py other.f3z --list  # only lists the bodies of an archive

A .f3z is a zip of .f3d files, and those are zips again. The solids sit in them as ASM binary
files. The parts of this project have only planes, cylinders and cones, bounded by lines, circles
and ellipses, so every face can be rebuilt exactly. Splines and other surfaces are not supported,
and neither are sketches, features and constraints: for those, open the .f3z in Fusion.
"""
import io
import json
import math
import pathlib
import struct
import sys
import zipfile

import numpy as np
from OCP.Bnd import Bnd_Box
from OCP.BRep import BRep_Builder, BRep_Tool
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import (BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeSolid, BRepBuilderAPI_MakeVertex,
                                BRepBuilderAPI_Sewing, BRepBuilderAPI_Transform)
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.BRepLib import BRepLib
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.Geom import Geom_Circle, Geom_ConicalSurface, Geom_CylindricalSurface, Geom_Ellipse, Geom_Plane
from OCP.gp import gp_Ax2, gp_Ax3, gp_Dir, gp_Pnt, gp_Trsf
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_ReturnStatus
from OCP.Interface import Interface_Static
from OCP.Message import Message, Message_Gravity
from OCP.Quantity import Quantity_Color, Quantity_TypeOfColor
from OCP.ShapeFix import ShapeFix_Face, ShapeFix_Shape
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_StepModelType
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDocStd import TDocStd_Document
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED, TopAbs_SHELL
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS, TopoDS_Face, TopoDS_Wire
from OCP.XCAFDoc import XCAFDoc_ColorType, XCAFDoc_DocumentTool

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent.parent / "fusion"
sys.path.insert(0, str(HERE.parent / "model"))

# How a body gets from its own file to its place in the Fusion assembly: rows of a 3x4 matrix.
STAY = ((1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0))
BEZEL = ((1, 0, 0, -0.37), (0, 0, -1, -103.01), (0, 1, 0, 126.25))
CAMERA = ((-1, 0, 0, 89.43), (0, 0, 1, -93.66), (0, 1, 0, 181.02))

# file name, component, body, place, side that lies on the print bed (None: not a printed part), colour
PARTS = [
    ("screen-bezel", "PhotoBooth Screen holder", 1, BEZEL, "-y", "#26272a"),
    ("screen-back-plate", "Screen Backpanel", 2, STAY, "-y", "#26272a"),
    ("camera-and-lamp-holder", "Camera_holder", 1, CAMERA, "-y", "#f3f2ec"),
    ("lamp-plate", "Camera_holder", 2, CAMERA, "+y", "#f3f2ec"),
    ("lamp-controller-holder", "Flash Controller", 3, STAY, "-y", "#26272a"),
    ("raspberry-pi-mount", "Pi Mount", 2, STAY, "+z", "#26272a"),
    ("board-front", "Casing", 10, STAY, None, "#c9a77c"),
    ("board-back", "Casing", 9, STAY, None, "#c9a77c"),
    ("board-left", "Casing", 7, STAY, None, "#c9a77c"),
    ("board-right", "Casing", 8, STAY, None, "#c9a77c"),
    ("board-top", "Casing", 6, STAY, None, "#c9a77c"),
    ("board-bottom", "Casing", 5, STAY, None, "#c9a77c"),
    ("printer-placeholder", "Printer", 2, STAY, None, "#e4e4e2"),
]


# ---------------------------------------------------------------------------------- the archive

def member(archive, info):
    """Read one file of a zip, also when it is packed with zstandard (method 93)."""
    if info.compress_type != 93:
        return archive.read(info)
    import zstandard
    archive.fp.seek(info.header_offset + 26)
    name_length, extra_length = struct.unpack("<HH", archive.fp.read(4))
    archive.fp.seek(info.header_offset + 30 + name_length + extra_length)
    packed = archive.fp.read(info.compress_size)
    return zstandard.ZstdDecompressor().decompressobj().decompress(packed)


def components(path):
    """{component name: records of its solids} for every .f3d in the archive."""
    outer = zipfile.ZipFile(path)
    about = json.loads(outer.read("DesignDescription.json").decode("utf-8-sig"))
    names = {o["relativePath"]: o["displayName"] for g in about["designDescription"]["designGraphs"] for o in g["designObjects"]}
    out = {}
    for info in outer.infolist():
        if not info.filename.endswith(".f3d"):
            continue
        inner = zipfile.ZipFile(io.BytesIO(outer.read(info)))
        for part in inner.infolist():  # .smbh starts with the bodies as they are now, their history follows
            if part.filename.startswith("FusionAssetName") and part.filename.endswith(".smbh"):
                out[names.get(info.filename, info.filename)] = records(member(inner, part))
    return out


def records(data):
    """Split an ASM binary file into its records, each a list of (kind, value)."""
    if data[:15] != b"ASM BinaryFile4":
        raise ValueError("not an ASM binary file")
    sizes = {0x02: ("c", "<B"), 0x03: ("s", "<h"), 0x04: ("i", "<i"), 0x05: ("f", "<f"), 0x06: ("d", "<d"), 0x0c: ("ref", "<i"),
             0x13: ("p", "<3d"), 0x14: ("v", "<3d"), 0x15: ("e", "<i"), 0x16: ("uv", "<2d"), 0x17: ("long", "<q")}
    texts = {0x07: ("text", "<B"), 0x08: ("text", "<H"), 0x09: ("text", "<i"), 0x12: ("text", "<i"), 0x0d: ("id", "<B"), 0x0e: ("sub", "<B")}
    flags = {0x0a: ("b", True), 0x0b: ("b", False), 0x0f: ("{", None), 0x10: ("}", None)}
    at, out, now, started = 31, [], [], False
    while at < len(data):
        tag = data[at]
        at += 1
        if tag == 0x11:
            out.append(now)
            now = []
            continue
        if tag in sizes:
            kind, form = sizes[tag]
            value = struct.unpack_from(form, data, at)
            at += struct.calcsize(form)
            item = (kind, value if len(value) > 1 else value[0])
        elif tag in texts:
            kind, form = texts[tag]
            length = struct.unpack_from(form, data, at)[0]
            at += struct.calcsize(form)
            item = (kind, data[at:at + length].decode("utf-8", "replace"))
            at += length
        elif tag in flags:
            item = flags[tag]
        else:
            raise ValueError(f"unknown tag {tag:#x} at {at - 1:#x}")
        started = started or item[0] in ("id", "sub")
        if started:  # what comes before the first record is the file header
            now.append(item)
    return out


def name(record):
    words = []
    for kind, value in record:
        if kind not in ("sub", "id"):
            break
        words.append(value)
        if kind == "id":
            break
    return "-".join(words)


# ---------------------------------------------------------------------------------- the solids

def point(p):  # ASM counts in centimetres
    return gp_Pnt(p[0] * 10, p[1] * 10, p[2] * 10)


def length(v):
    return math.sqrt(sum(x * x for x in v))


class Body:
    """Rebuilds the solids of one body record: vertices, edges, faces, then sewing."""

    def __init__(self, recs, index):
        self.recs, self.index, self.vertices, self.edges, self.builder = recs, index, {}, {}, BRep_Builder()

    def values(self, i, *kinds):
        return [v for k, v in self.recs[i] if k in kinds]

    def refs(self, i, last=None):
        """References of a record, optionally only those to records whose name ends with `last`."""
        found = self.values(i, "ref")
        return found if last is None else [r for r in found if r >= 0 and name(self.recs[r]).split("-")[-1] == last]

    def chain(self, i, link):
        while i >= 0:
            yield i
            i = self.refs(i)[link]

    def vertex(self, i):
        if i not in self.vertices:
            p = self.values(self.refs(i, "point")[0], "p")[0]
            self.vertices[i] = (BRepBuilderAPI_MakeVertex(point(p)).Vertex(), p)
        return self.vertices[i]

    def edge(self, i):
        if i in self.edges:
            return self.edges[i]
        curves = self.refs(i, "curve")
        if not curves:  # the tip of a cone has an edge without a curve
            self.edges[i] = None
            return None
        first, last = self.refs(i)[2:4]
        (v1, p1), (v2, _) = self.vertex(first), self.vertex(last)
        kind = name(self.recs[curves[0]])
        if kind == "straight-curve":
            made = BRepBuilderAPI_MakeEdge(v1, v2)
        elif kind == "ellipse-curve":
            centre, normal, major = self.values(curves[0], "p", "v")[:3]
            ratio, backwards = self.values(curves[0], "d")[0], self.values(i, "b")[:1] == [True]
            if backwards:
                normal = tuple(-x for x in normal)
            radius, circle = length(major) * 10, abs(ratio - 1) < 1e-9
            if first == last and circle:  # a full circle starts at its own vertex
                major = [a - b for a, b in zip(p1, centre)]
            axes = gp_Ax2(point(centre), gp_Dir(*normal), gp_Dir(*major))
            curve = Geom_Circle(axes, radius) if circle else Geom_Ellipse(axes, radius, radius * ratio)
            if first != last:
                made = BRepBuilderAPI_MakeEdge(curve, v1, v2)
            elif circle:
                made = BRepBuilderAPI_MakeEdge(curve, v1, v1, 0.0, 2 * math.pi)
            else:
                made = BRepBuilderAPI_MakeEdge(curve)
        else:
            raise ValueError(f"curve not supported: {kind}")
        if not made.IsDone():
            raise ValueError(f"edge {i} failed")
        self.edges[i] = made.Edge()
        return self.edges[i]

    def surface(self, i):
        """The surface and whether its normal points the other way than in ASM."""
        kind, (centre, normal, major) = name(self.recs[i]), self.values(i, "p", "v")[:3]
        axes = gp_Ax3(point(centre), gp_Dir(*normal), gp_Dir(*major))
        if kind == "plane-surface":
            return Geom_Plane(axes), False
        if kind != "cone-surface":
            raise ValueError(f"surface not supported: {kind}")
        ratio, sine, cosine = self.values(i, "d")[:3]
        if abs(ratio - 1) > 1e-9:
            raise ValueError("elliptical cones are not supported")
        radius = length(major) * 10
        if abs(sine) < 1e-9:
            return Geom_CylindricalSurface(axes, radius), cosine < 0
        return Geom_ConicalSurface(axes, math.asin(sine) * (1 if cosine > 0 else -1), radius), cosine < 0

    def face(self, i):
        surface, flipped = self.surface(self.refs(i, "surface")[0])
        flipped ^= self.values(i, "b")[0]
        face = TopoDS_Face()
        self.builder.MakeFace(face, surface, 1e-4)
        loops = self.refs(i, "loop")
        for loop in self.chain(loops[0], 2) if loops else ():
            wire, first = TopoDS_Wire(), self.refs(loop, "coedge")[0]
            self.builder.MakeWire(wire)
            at, edges = first, 0
            while True:
                edge = self.edge(self.refs(at, "edge")[0])
                if edge is not None:
                    backwards = self.values(at, "b")[0] ^ flipped
                    self.builder.Add(wire, TopoDS.Edge(edge.Reversed()) if backwards else edge)
                    edges += 1
                at = self.refs(at)[2]
                if at == first or at < 0:
                    break
            if edges:
                self.builder.Add(face, wire)
        fix = ShapeFix_Face(face)
        fix.SetPrecision(1e-4)
        fix.SetMaxTolerance(1e-2)
        fix.FixMissingSeamMode = 1
        fix.FixOrientationMode = 1
        fix.Perform()
        return fix.Result()

    def solid(self):
        lumps = list(self.chain(self.refs(self.index, "lump")[0], 2))
        if len(lumps) != 1:
            raise ValueError("a body with several separate solids is not supported")
        sewing, faces = BRepBuilderAPI_Sewing(1e-2), 0
        for shell in self.chain(self.refs(lumps[0], "shell")[0], 2):
            for first in self.refs(shell, "face")[:1]:
                for face in self.chain(first, 2):
                    sewing.Add(self.face(face))
                    faces += 1
        sewing.Perform()
        shells, make = TopExp_Explorer(sewing.SewedShape(), TopAbs_SHELL), BRepBuilderAPI_MakeSolid()
        while shells.More():
            make.Add(TopoDS.Shell(shells.Current()))
            shells.Next()
        solid = make.Solid()
        BRepLib.OrientClosedSolid_s(solid)
        fix = ShapeFix_Shape(solid)
        fix.Perform()
        solid = fix.Shape()
        if sewing.NbFreeEdges() or not BRepCheck_Analyzer(solid).IsValid():
            raise ValueError(f"the rebuilt solid is not closed ({sewing.NbFreeEdges()} free edges)")
        return solid, faces


# ---------------------------------------------------------------------------------- the files

def moved(shape, rows):
    trsf = gp_Trsf()
    trsf.SetValues(*(float(v) for row in rows for v in row))
    return BRepBuilderAPI_Transform(shape, trsf, True).Shape()


def box(shape):
    b = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, b, False, False)
    low, high = b.CornerMin(), b.CornerMax()
    return np.array([low.X(), low.Y(), low.Z()]), np.array([high.X(), high.Y(), high.Z()])


def volume(shape):
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, g)
    return g.Mass()


def on_bed(shape, side):
    """Lay the part on that side of it, in the middle of the plate."""
    turn = {"-y": ((1, 0, 0), (0, 0, -1), (0, 1, 0)), "+y": ((1, 0, 0), (0, 0, 1), (0, -1, 0)),
            "+z": ((1, 0, 0), (0, -1, 0), (0, 0, -1))}[side]
    lying = moved(shape, [(*row, 0) for row in turn])
    low, high = box(lying)
    return moved(lying, ((1, 0, 0, -(low[0] + high[0]) / 2), (0, 1, 0, -(low[1] + high[1]) / 2), (0, 0, 1, -low[2])))


def triangles(shape):
    """Points and normals of all triangles, three rows for each."""
    BRepMesh_IncrementalMesh(shape, 0.03, False, 0.15, True)
    faces, points = TopExp_Explorer(shape, TopAbs_FACE), []
    while faces.More():
        face, where = TopoDS.Face(faces.Current()), TopLoc_Location()
        mesh, turned = BRep_Tool.Triangulation_s(face, where), face.Orientation() == TopAbs_REVERSED
        nodes = [mesh.Node(i).Transformed(where.Transformation()) for i in range(1, mesh.NbNodes() + 1)]
        for t in range(1, mesh.NbTriangles() + 1):
            corner = [mesh.Triangle(t).Value(k) for k in (1, 2, 3)]
            for i in reversed(corner) if turned else corner:
                points.append((nodes[i - 1].X(), nodes[i - 1].Y(), nodes[i - 1].Z()))
        faces.Next()
    points = np.array(points)
    a, b, c = points[0::3], points[1::3], points[2::3]
    normals = np.cross(b - a, c - a)
    size = np.linalg.norm(normals, axis=1)
    good = size > 1e-9
    normals = normals[good] / size[good, None]
    return points.reshape(-1, 3, 3)[good].reshape(-1, 3), np.repeat(normals, 3, axis=0)


def write_stl(shape, path, title):
    p, n = triangles(shape)
    rec = np.zeros(len(p) // 3, dtype=[("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")])
    rec["n"], rec["v"] = n[::3], p.reshape(-1, 9)
    path.write_bytes(title.encode("ascii")[:80].ljust(80, b" ") + struct.pack("<I", len(rec)) + rec.tobytes())


def write_step(shapes, path):
    """[(name, shape, colour)] as one STEP file with named and coloured parts."""
    doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
    tool, colours = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()), XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
    for title, shape, colour in shapes:
        label = tool.AddShape(shape, False)
        TDataStd_Name.Set_s(label, TCollection_ExtendedString(title))
        rgb = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        colours.SetColor(label, Quantity_Color(*rgb, Quantity_TypeOfColor.Quantity_TOC_sRGB), XCAFDoc_ColorType.XCAFDoc_ColorSurf)
    Interface_Static.SetCVal_s("write.step.unit", "MM")
    writer = STEPCAFControl_Writer()
    writer.Transfer(doc, STEPControl_StepModelType.STEPControl_AsIs)
    if writer.Write(str(path)) != IFSelect_ReturnStatus.IFSelect_RetDone:
        raise SystemExit(f"cannot write {path}")


def main():
    for printer in Message.DefaultMessenger_s().Printers():
        printer.SetTraceLevel(Message_Gravity.Message_Fail)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    found = components(pathlib.Path(args[0]) if args else OUT / "PhotoBooth2.f3z")
    if "--list" in sys.argv:
        for title, recs in sorted(found.items()):
            for i in range(1, len(recs)):
                if name(recs[i]) != "body":
                    break
                solid, faces = Body(recs, i).solid()
                low, high = box(solid)
                print(f"{title:26} body {i:2}  {faces:3} faces  {volume(solid):9.0f} mm3  size {np.round(high - low, 2)}  from {np.round(low, 2)}")
        return
    from make_glb import Glb
    (OUT / "step").mkdir(exist_ok=True)
    (OUT / "stl").mkdir(exist_ok=True)
    glb, everything = Glb(), []
    glb.doc["nodes"].append({"name": "photobooth-fusion", "matrix": [.001, 0, 0, 0, 0, 0, -.001, 0, 0, .001, 0, 0, 0, 0, 0, 1], "children": []})
    for title, component, body, place, bed, colour in PARTS:
        solid, faces = Body(found[component], body).solid()
        solid = moved(solid, place)
        low, high = box(solid)
        print(f"{title:24} {faces:3} faces  {volume(solid):9.0f} mm3  size {np.round(high - low, 2)}  from {np.round(low, 2)}")
        everything.append((title, solid, colour))
        if bed:
            write_step([(title, solid, colour)], OUT / "step" / f"{title}.step")
            write_stl(on_bed(solid, bed), OUT / "stl" / f"{title}.stl", f"photobooth {title}, millimetres")
        corners, index = np.unique(np.round(np.hstack(triangles(solid)), 4), axis=0, return_inverse=True)
        mesh = glb.mesh(title, glb.geometry(corners[:, :3], corners[:, 3:], index.reshape(-1)), glb.material("PLA" if bed else "MDF", colour, 0.0, 0.7))
        glb.doc["nodes"].append({"name": title, "mesh": mesh})
        glb.doc["nodes"][0]["children"].append(len(glb.doc["nodes"]) - 1)
    write_step(everything, OUT / "photobooth-fusion.step")
    glb.save(OUT / "photobooth-fusion.glb")


if __name__ == "__main__":
    main()
