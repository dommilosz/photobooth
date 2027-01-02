"""SVG designs.

A photo slot is a shape filled with ``#88a201``. It is cut out of the design, and the
photo lies behind the hole. What the file draws after a marker therefore lies on top of
the photo, and a marker may be tilted, round or any other shape.

``{event}`` and ``{date}`` in texts are filled in for every event. An element with
``data-lang="pl"`` is drawn only when the booth speaks that language.
"""

from __future__ import annotations

import copy
import math
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

from photobooth.compose.slot_detector import MARKER_COLOR, Matrix, Slot, in_capture_order

SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")

_IDENTITY: Matrix = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
_NUMBER = r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?"
# Numbers taken by one repetition of each path command.
_PATH_ARGS = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7}
# What describes the outline of a marker. Everything else about it, such as its colour
# or opacity, must not get into the hole.
_OUTLINE = (
    "x", "y", "width", "height", "rx", "ry", "cx", "cy", "r", "d", "points", "transform",
)  # fmt: skip
_TEXT_ONLY = {
    "x", "y", "text-anchor", "font-family", "font-size", "font-weight", "font-style",
    "letter-spacing", "data-max-width", "data-lines",
}  # fmt: skip
# Below this size a long text looks better in two lines, which may be this big.
_TWO_LINES = 0.66
_LINE_HEIGHT = 1.08

Box = tuple[float, float, float, float]  # x y w h


class SvgDesign:
    def __init__(self, path: Path) -> None:
        self._root = ET.parse(path).getroot()
        _resolve_classes(self._root)
        # One <title>, and more of them with a lang attribute for other languages.
        self.titles = {
            title.get("lang", "en"): (title.text or "").strip()
            for title in self._root.findall(f"{{{SVG_NS}}}title")
        }
        self.box = _view_box(self._root)
        self.size = (self.box[2], self.box[3])
        if min(self.size) <= 0:
            raise ValueError("the SVG has neither a viewBox nor a size")
        self.look = self._root.get("data-look", "")
        self._shapes: dict[int, ET.Element] = {}  # slots that are not rectangles

    def cut_slots(self, *, column_first: bool = False) -> list[Slot]:
        """Turn the markers into holes and return where they are."""
        x0, y0, width, height = self.box
        found: list[tuple[Box, Box, Matrix, ET.Element]] = []
        for marker, local, matrix in _find_markers(self._root):
            _make_hole(marker)
            found.append((_bounds(local, matrix), local, matrix, marker))
        found = in_capture_order(
            found,
            lambda item: (item[0][0], item[0][1]),
            row_tol=max(1.0, height / 30),
            col_tol=max(1.0, width / 30),
            column_first=column_first,
        )
        slots = []
        for i, ((x, y, w, h), local, matrix, marker) in enumerate(found):
            slot = Slot(x - x0, y - y0, w, h, index=i)
            if not marker.tag.endswith("}rect"):
                self._shapes[i] = copy.deepcopy(marker)  # copy() would share the attributes
                self._shapes[i].set("transform", "matrix(%r %r %r %r %r %r)" % matrix)
            if abs(matrix[1]) > 1e-6 or abs(matrix[2]) > 1e-6:
                corner = _apply(local[0], local[1], matrix)
                slot.photo_size = (local[2], local[3])
                slot.matrix = (*matrix[:4], corner[0] - x0, corner[1] - y0)
            slots.append(slot)
        return slots

    def render(self, width: int, height: int, texts: dict[str, str]) -> np.ndarray:
        """The design at ``width`` x ``height`` as premultiplied RGBA."""
        root = copy.deepcopy(self._root)
        _keep_language(root, texts.get("lang", "en"))
        _fill_in_texts(root, texts)
        return self._draw(root, width, height)

    def masks(self, width: int, height: int, bleed_px: float) -> dict[int, np.ndarray]:
        """Where the photos of slots that are not rectangles may be drawn.

        Their boxes can reach into a neighbour, as the slanted panels of a comic do.
        """
        result = {}
        for index, shape in self._shapes.items():
            root = ET.Element(self._root.tag, {"viewBox": "%r %r %r %r" % self.box})
            for name in ("comp-op", "fill"):
                shape.attrib.pop(name, None)
            shape.set("stroke", "#000")
            shape.set("stroke-width", f"{2 * bleed_px * self.size[0] / width:.3f}")
            root.append(shape)
            result[index] = self._draw(root, width, height)[:, :, 3]
        return result

    def _draw(self, root: ET.Element, width: int, height: int) -> np.ndarray:
        from PyQt5.QtCore import QByteArray, QRectF, Qt
        from PyQt5.QtGui import QImage, QPainter
        from PyQt5.QtSvg import QSvgRenderer

        renderer = QSvgRenderer(QByteArray(ET.tostring(root, encoding="utf-8")))
        if not renderer.isValid():
            raise RuntimeError("Qt cannot draw this SVG")
        image = QImage(width, height, QImage.Format_RGBA8888_Premultiplied)
        image.fill(Qt.transparent)
        painter = QPainter(image)
        painter.setRenderHints(
            QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform
        )
        renderer.render(painter, QRectF(0, 0, width, height))
        painter.end()
        data = image.constBits()
        data.setsize(image.byteCount())
        return np.frombuffer(data, np.uint8).reshape(height, width, 4).copy()


# --- geometry ----------------------------------------------------------------


def _numbers(text: str) -> list[float]:
    return [float(n) for n in re.findall(_NUMBER, text)]


def _length(value: str | None) -> float:
    found = _numbers(value or "")
    return found[0] if found else 0.0


def _view_box(root: ET.Element) -> Box:
    parts = _numbers(root.get("viewBox", ""))
    if len(parts) == 4:
        return tuple(parts)  # type: ignore[return-value]
    return 0.0, 0.0, _length(root.get("width")), _length(root.get("height"))


def _multiply(m: Matrix, n: Matrix) -> Matrix:
    a, b, c, d, e, f = m
    g, h, i, j, k, l = n  # noqa: E741
    return (
        a * g + c * h, b * g + d * h, a * i + c * j, b * i + d * j, a * k + c * l + e, b * k + d * l + f,
    )  # fmt: skip


def _apply(x: float, y: float, m: Matrix) -> tuple[float, float]:
    return m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]


def _parse_transform(text: str) -> Matrix:
    result = _IDENTITY
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", text):
        n = _numbers(args)
        if name == "matrix" and len(n) == 6:
            step: Matrix = tuple(n)  # type: ignore[assignment]
        elif name == "translate" and n:
            step = (1, 0, 0, 1, n[0], n[1] if len(n) > 1 else 0)
        elif name == "scale" and n:
            step = (n[0], 0, 0, n[1] if len(n) > 1 else n[0], 0, 0)
        elif name == "rotate" and n:
            sin, cos = math.sin(math.radians(n[0])), math.cos(math.radians(n[0]))
            step = (cos, sin, -sin, cos, 0, 0)
            if len(n) == 3:
                there, back = (1, 0, 0, 1, n[1], n[2]), (1, 0, 0, 1, -n[1], -n[2])
                step = _multiply(_multiply(there, step), back)
        else:
            continue
        result = _multiply(result, step)
    return result


def _bounds(box: Box, m: Matrix) -> Box:
    x, y, w, h = box
    corners = [_apply(px, py, m) for px in (x, x + w) for py in (y, y + h)]
    xs, ys = [c[0] for c in corners], [c[1] for c in corners]
    return min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)


def _path_points(d: str) -> list[tuple[float, float]]:
    """Points of an SVG path (control points included) in absolute coordinates."""
    points: list[tuple[float, float]] = []
    x = y = start_x = start_y = 0.0
    for command, args in re.findall(r"([MmLlHhVvCcSsQqTtAaZz])([^MmLlHhVvCcSsQqTtAaZz]*)", d):
        kind = command.upper()
        if kind == "Z":
            x, y = start_x, start_y
            continue
        nums = _numbers(args)
        size = _PATH_ARGS[kind]
        for i in range(0, len(nums) - size + 1, size):
            step = nums[i : i + size]
            from_x, from_y = (x, y) if command.islower() else (0.0, 0.0)
            if kind == "H":
                pairs = [(from_x + step[0], y)]
            elif kind == "V":
                pairs = [(x, from_y + step[0])]
            else:
                coords = step[-2:] if kind == "A" else step
                pairs = [(from_x + px, from_y + py) for px, py in zip(coords[::2], coords[1::2])]
            points.extend(pairs)
            x, y = pairs[-1]
            if kind == "M" and i == 0:
                start_x, start_y = x, y
    return points


def _local_box(elem: ET.Element) -> Box | None:
    tag = elem.tag.rsplit("}", 1)[-1]

    def value(name: str) -> float:
        return _length(elem.get(name))

    if tag == "rect":
        box = value("x"), value("y"), value("width"), value("height")
    elif tag in ("circle", "ellipse"):
        rx, ry = (value("r"),) * 2 if tag == "circle" else (value("rx"), value("ry"))
        box = value("cx") - rx, value("cy") - ry, 2 * rx, 2 * ry
    elif tag in ("path", "polygon"):
        if tag == "path":
            points = _path_points(elem.get("d", ""))
        else:
            flat = _numbers(elem.get("points", ""))
            points = list(zip(flat[::2], flat[1::2]))
        if not points:
            return None
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        box = min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)
    else:
        return None
    return box if box[2] > 0 and box[3] > 0 else None


# --- markers -----------------------------------------------------------------


def _declarations(css: str) -> dict[str, str]:
    pairs = (part.split(":", 1) for part in css.split(";") if ":" in part)
    return {name.strip().lower(): value.strip() for name, value in pairs}


def _resolve_classes(root: ET.Element) -> None:
    """Copy the rules of a style sheet to the elements. Illustrator puts its colours there."""
    rules: dict[str, dict[str, str]] = {}
    for sheet in root.iter(f"{{{SVG_NS}}}style"):
        css = re.sub(r"/\*.*?\*/", "", "".join(sheet.itertext()), flags=re.S)
        for selectors, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
            for name in re.findall(r"(?:^|,)\s*\.([\w-]+)\s*(?=,|$)", selectors):
                rules.setdefault(name, {}).update(_declarations(body))
    for elem in root.iter():
        style: dict[str, str] = {}
        for name in elem.get("class", "").split():
            style.update(rules.get(name, {}))
        if style:
            style.update(_declarations(elem.get("style", "")))
            elem.set("style", ";".join(f"{name}:{value}" for name, value in style.items()))


def _property(elem: ET.Element, name: str) -> str:
    """Value of an attribute that may also stand in ``style``, where it wins."""
    found = re.search(rf"(?:^|;)\s*{name}\s*:\s*([^;]+)", elem.get("style", ""), re.I)
    return (found.group(1) if found else elem.get(name, "")).strip()


def _is_marker(elem: ET.Element) -> bool:
    fill = _property(elem, "fill").lower()
    if re.fullmatch(r"#[0-9a-f]{3}", fill):
        fill = "#" + "".join(c * 2 for c in fill[1:])
    if not re.fullmatch(r"#[0-9a-f]{6}", fill):
        return False
    rgb = [int(fill[i : i + 2], 16) for i in (1, 3, 5)]
    return all(abs(a - b) <= 30 for a, b in zip(rgb, MARKER_COLOR))


def _find_markers(root: ET.Element) -> list[tuple[ET.Element, Box, Matrix]]:
    """Markers with their box before, and the matrix after, all transformations."""
    found: list[tuple[ET.Element, Box, Matrix]] = []

    def walk(elem: ET.Element, matrix: Matrix) -> None:
        matrix = _multiply(matrix, _parse_transform(elem.get("transform", "")))
        if _is_marker(elem):
            box = _local_box(elem)
            if box:
                found.append((elem, box, matrix))
        for child in elem:
            walk(child, matrix)

    walk(root, _IDENTITY)
    return found


def _make_hole(marker: ET.Element) -> None:
    for name in list(marker.attrib):
        if name not in _OUTLINE:
            del marker.attrib[name]
    marker.set("fill", "#000000")
    marker.set("comp-op", "dst-out")  # understood by Qt: takes away what is below


# --- texts -------------------------------------------------------------------


def _keep_language(root: ET.Element, lang: str) -> None:
    for parent in list(root.iter()):
        for child in list(parent):
            if child.get("data-lang", lang) != lang:
                parent.remove(child)


def _fill_in_texts(root: ET.Element, texts: dict[str, str]) -> None:
    """Replace texts by their outlines where Qt's SVG support is not enough.

    That is every text with a placeholder, a letter spacing or a ``data-max-width``,
    the width in the units of the drawing that a long text is shrunk to. With
    ``data-lines="2"`` it may take two lines before it gets too small.
    """
    parents = {child: parent for parent in root.iter() for child in parent}
    for elem in list(root.iter(f"{{{SVG_NS}}}text")):
        content = "".join(elem.itertext())
        has_placeholder = any("{%s}" % name in content for name in texts)
        if not has_placeholder and not (
            _length(_property(elem, "letter-spacing")) or elem.get("data-max-width")
        ):
            continue
        for name, value in texts.items():
            content = content.replace("{%s}" % name, value)
        parent = parents[elem]
        outline = _text_outline(elem, " ".join(content.split()))
        place = list(parent).index(elem)
        if outline is None:
            parent.remove(elem)
        else:
            parent[place] = outline


def _text_outline(elem: ET.Element, content: str) -> ET.Element | None:
    from PyQt5.QtGui import QFont, QFontMetricsF, QPainterPath

    if not content:
        return None
    span = next(iter(elem), None)  # some programs put the position on a <tspan>

    def value(name: str) -> str:
        return _property(elem, name) or (_property(span, name) if span is not None else "")

    size = _length(value("font-size")) or 16.0
    font = QFont(value("font-family").split(",")[0].strip(" '\"") or "Rubik")
    font.setPixelSize(200)  # outlines scale, so measure and draw them at a good size
    font.setHintingPreference(QFont.PreferNoHinting)
    font.setWeight(_qt_weight(value("font-weight")))
    font.setItalic(value("font-style") in ("italic", "oblique"))
    spacing = _length(value("letter-spacing")) * (size if "em" in value("letter-spacing") else 1)
    font.setLetterSpacing(QFont.AbsoluteSpacing, spacing * 200 / size)

    metrics = QFontMetricsF(font)

    def width(line: str) -> float:
        # The space after the last letter does not count, or centred text looks shifted.
        return metrics.horizontalAdvance(line) - spacing * 200 / size

    limit = _length(elem.get("data-max-width")) or math.inf
    lines, scale = [content], min(1.0, limit * 200 / size / max(1.0, width(content)))
    if elem.get("data-lines") == "2" and scale < _TWO_LINES and " " in content:
        cuts = [i for i, c in enumerate(content) if c == " "]
        halves = [(content[:i], content[i + 1 :]) for i in cuts]
        best = min(halves, key=lambda pair: max(map(width, pair)))
        fits = limit * 200 / size / max(map(width, best))
        if fits > scale:
            lines, scale = list(best), min(_TWO_LINES, fits)
    scale *= size / 200
    anchor = {"middle": 0.5, "end": 1.0}.get(value("text-anchor"), 0.0)
    path = QPainterPath()
    for i, line in enumerate(lines):
        # Two lines sit a little high, to keep off what the design has below the text.
        y = (i - 0.62 * (len(lines) - 1)) * 200 * _LINE_HEIGHT
        path.addText(-anchor * width(line), y, font, line)

    result = ET.Element(f"{{{SVG_NS}}}path")
    for name, text in elem.attrib.items():
        if name not in _TEXT_ONLY and name != "transform" and not name.startswith("{"):
            result.set(name, text)
    if span is not None and not _property(elem, "fill") and _property(span, "fill"):
        result.set("fill", _property(span, "fill"))
    if _length(value("stroke-width")):
        # The path is drawn at another scale than the text was.
        result.set("stroke-width", f"{_length(value('stroke-width')) / scale:.3f}")
    place = f"translate({_length(value('x')):.3f} {_length(value('y')):.3f}) scale({scale:.6f})"
    result.set("transform", f"{elem.get('transform', '')} {place}".strip())
    result.set("d", _path_data(path))
    return result


def _qt_weight(value: str) -> int:
    css = {"": 400, "normal": 400, "bold": 700}.get(value, int(_length(value)) or 400)
    steps = ((100, 0), (200, 12), (300, 25), (400, 50), (500, 57), (600, 63), (700, 75),
             (800, 81), (900, 87))  # fmt: skip
    return min(steps, key=lambda step: abs(step[0] - css))[1]


def _path_data(path) -> str:
    """A QPainterPath in SVG notation."""
    out = []
    i, count = 0, path.elementCount()
    while i < count:
        e = path.elementAt(i)
        if e.isMoveTo():
            out.append(f"M{e.x:.2f} {e.y:.2f}")
        elif e.isLineTo():
            out.append(f"L{e.x:.2f} {e.y:.2f}")
        else:  # a curve takes three elements
            e2, e3 = path.elementAt(i + 1), path.elementAt(i + 2)
            out.append(f"C{e.x:.2f} {e.y:.2f} {e2.x:.2f} {e2.y:.2f} {e3.x:.2f} {e3.y:.2f}")
            i += 2
        i += 1
    return "".join(out)
