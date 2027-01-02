"""Photo slots: where the photos go on a design, and how a PNG design marks them."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, TypeVar

import cv2
import numpy as np
from PIL import Image

MARKER_COLOR = (0x88, 0xA2, 0x01)  # #88a201

Matrix = tuple[float, float, float, float, float, float]  # a b c d e f, as in SVG

T = TypeVar("T")


@dataclass
class Slot:
    """Box around a photo on the design, in the units of the design."""

    x: float
    y: float
    w: float
    h: float
    index: int = 0
    # A tilted photo: its own size, and the matrix that takes it to its place.
    photo_size: tuple[float, float] | None = None
    matrix: Matrix | None = None

    @property
    def aspect(self) -> float:
        """Width over height of the photo that fits here."""
        w, h = self.photo_size or (self.w, self.h)
        return w / h if h > 0 else 1.0


def in_capture_order(
    items: list[T],
    position: Callable[[T], tuple[float, float]],
    *,
    row_tol: float,
    col_tol: float,
    column_first: bool,
) -> list[T]:
    """Sort slots column by column (or row by row).

    Slots within the tolerance of each other share a column (row), so a slot drawn a
    pixel off does not jump the queue.
    """
    major, minor, tol = (0, 1, col_tol) if column_first else (1, 0, row_tol)
    groups: list[list[T]] = []
    for item in sorted(items, key=lambda i: position(i)[major]):
        if groups and position(item)[major] - position(groups[-1][0])[major] <= tol:
            groups[-1].append(item)
        else:
            groups.append([item])
    return [i for group in groups for i in sorted(group, key=lambda i: position(i)[minor])]


def slot_mask(
    rgba: np.ndarray, *, alpha_threshold: int = 8, color_tolerance: int = 30
) -> np.ndarray:
    """True where a PNG design leaves room for a photo: transparent or marker green."""
    target = np.array(MARKER_COLOR, dtype=np.int16)
    near = np.abs(rgba[:, :, :3].astype(np.int16) - target) <= color_tolerance
    return (rgba[:, :, 3] < alpha_threshold) | near.all(axis=2)


def detect_slots(
    template: Image.Image,
    min_size: int = 50,
    min_area: int = 1000,
    antialias_pad: int = 2,
    *,
    column_first: bool = False,
) -> list[Slot]:
    mask = slot_mask(np.array(template.convert("RGBA"))).astype(np.uint8)
    h, w = mask.shape

    scale = 1.0
    max_dim = 800
    if max(h, w) > max_dim:
        scale = max_dim / max(h, w)
        mask = cv2.resize(
            mask, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_NEAREST
        )

    min_px = max(4, int(min_size * scale))
    min_area_px = max(1, int(min_area * scale * scale))
    _, _, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=4)
    found: list[tuple[int, int, int, int]] = []
    for x, y, bw, bh, area in stats[1:].tolist():  # 0 is the background
        if bw < min_px or bh < min_px or area < min_area_px:
            continue
        if area / (bw * bh) < 0.95:
            continue
        x, y = int(x / scale) + antialias_pad, int(y / scale) + antialias_pad
        bw, bh = int(bw / scale) - 2 * antialias_pad, int(bh / scale) - 2 * antialias_pad
        if bw < min_size or bh < min_size or bw * bh < min_area:
            continue
        found.append((x, y, min(bw, w - x), min(bh, h - y)))

    found = in_capture_order(
        found,
        lambda r: (r[0], r[1]),
        row_tol=max(20, h // 30),
        col_tol=max(20, w // 30),
        column_first=column_first,
    )
    return [Slot(x, y, bw, bh, index=i) for i, (x, y, bw, bh) in enumerate(found)]
