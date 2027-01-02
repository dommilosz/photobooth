"""Puts photos into a design: small for the screen, or at 300 DPI for the printer.

Pictures are RGB ``uint8`` arrays everywhere.
"""

from __future__ import annotations

import os
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from photobooth.compose.slot_detector import Slot
from photobooth.compose.template_registry import BLEED_PX, TemplateSpec
from photobooth.compose.utils import fit_photo, mm_to_px, two_strips
from photobooth.looks import Look, apply_look

_DPI = 300


def load_photo(path: Path) -> np.ndarray:
    photo = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if photo is None:
        raise RuntimeError(f"Cannot read {path}")
    return cv2.cvtColor(photo, cv2.COLOR_BGR2RGB)


def compose_page(
    spec: TemplateSpec,
    photos: list[np.ndarray],
    size: tuple[int, int],
    texts: dict[str, str],
    look: Look | None = None,
) -> np.ndarray:
    """One strip or one full page with the photos in it."""
    width, height = size
    design = spec.overlay(width, height, texts)
    page = np.full((height, width, 3), 255, np.uint8)
    scale = (width / spec.size[0], height / spec.size[1])
    for slot, index in zip(spec.slots, spec.meta.slot_mapping):
        if index < len(photos):
            _place(page, photos[index], slot, scale, look, design.masks.get(slot.index))
    return cv2.add(cv2.multiply(page, design.see_through, scale=1 / 255), design.colours)


def _place(
    page: np.ndarray,
    photo: np.ndarray,
    slot: Slot,
    scale: tuple[float, float],
    look: Look | None,
    mask: np.ndarray | None,
) -> None:
    sx, sy = scale
    page_h, page_w = page.shape[:2]
    x0 = max(0, int(np.floor(slot.x * sx)) - BLEED_PX)
    y0 = max(0, int(np.floor(slot.y * sy)) - BLEED_PX)
    x1 = min(page_w, int(np.ceil((slot.x + slot.w) * sx)) + BLEED_PX)
    y1 = min(page_h, int(np.ceil((slot.y + slot.h) * sy)) + BLEED_PX)
    if x1 <= x0 or y1 <= y0:
        return
    box = (slice(y0, y1), slice(x0, x1))
    if slot.matrix is None or slot.photo_size is None:
        placed = _finish(photo, x1 - x0, y1 - y0, look)
    else:
        placed = _turned(photo, slot, scale, (x0, y0), page[box].copy(), look)
    if mask is not None:
        placed = np.where(mask[box][:, :, None] > 0, placed, page[box])
    page[box] = placed


def _turned(
    photo: np.ndarray,
    slot: Slot,
    scale: tuple[float, float],
    origin: tuple[int, int],
    below: np.ndarray,
    look: Look | None,
) -> np.ndarray:
    """Finish a tilted photo upright, then turn it into its place on ``below``."""
    sx, sy = scale
    a, b, c, d, e, f = slot.matrix
    grow = float(np.sqrt(abs(a * d - b * c)))
    width = round(slot.photo_size[0] * grow * sx) + 2 * BLEED_PX
    height = round(slot.photo_size[1] * grow * sy) + 2 * BLEED_PX
    upright = _finish(photo, width, height, look)
    a, b, c, d = a / grow, b / grow, c / grow, d / grow
    turn = np.array(
        [
            [a, c, e * sx - (a + c) * BLEED_PX - origin[0]],
            [b, d, f * sy - (b + d) * BLEED_PX - origin[1]],
        ],
        dtype=np.float32,
    )
    return cv2.warpAffine(
        upright,
        turn,
        (below.shape[1], below.shape[0]),
        dst=below,
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_TRANSPARENT,
    )


def _finish(photo: np.ndarray, width: int, height: int, look: Look | None) -> np.ndarray:
    fitted = fit_photo(photo, width, height)
    return apply_look(fitted, look) if look else fitted


def sheet_for_printer(
    spec: TemplateSpec,
    page: np.ndarray,
    printer_px: tuple[int, int] = (0, 0),
    shift_mm: tuple[float, float] = (0.0, 0.0),
) -> np.ndarray:
    """The page as it goes through the printer: an upright sheet.

    A borderless printer draws more than the paper holds, ``printer_px``, and the rest is
    lost. That margin is filled here with the edge of the design, so that the paper shows
    all of the page, and no white line when it lies a little off.
    """
    if spec.meta.category == "strip":
        sheet = two_strips(page, mm_to_px(spec.meta.sheet_mm[0], _DPI), _DPI)
    else:
        sheet = cv2.rotate(page, cv2.ROTATE_90_CLOCKWISE) if spec.landscape else page
    height, width = sheet.shape[:2]
    spare = max(0, printer_px[0] - width), max(0, printer_px[1] - height)
    left, top = (
        min(room, max(0, room // 2 + round(mm / 25.4 * _DPI)))
        for room, mm in zip(spare, shift_mm)
    )
    return cv2.copyMakeBorder(
        sheet, top, spare[1] - top, left, spare[0] - left, cv2.BORDER_REPLICATE
    )


def compose_sheet(
    photos: list[np.ndarray],
    spec: TemplateSpec,
    output: Path,
    texts: dict[str, str] | None = None,
    look: Look | None = None,
    *,
    printer_px: tuple[int, int] = (0, 0),
    shift_mm: tuple[float, float] = (0.0, 0.0),
) -> tuple[Path, Path]:
    """Write the sheet for the printer, and the picture for people, at 300 DPI."""
    if not spec.valid:
        raise RuntimeError(spec.error or f"Template not valid: {spec.mode_id}")
    page = compose_page(spec, photos, spec.page_size_px(_DPI), texts or {}, look)
    output.parent.mkdir(parents=True, exist_ok=True)
    save_jpeg(sheet_for_printer(spec, page, printer_px, shift_mm), output)
    picture = output.with_name(f"{output.stem}_page.jpg")
    save_jpeg(page, picture)
    return output, picture


def save_jpeg(rgb: np.ndarray, path: Path) -> None:
    """Write a JPEG in one step: a full disk or a power cut never leaves half of one.

    The real DPI is in the file, or CUPS assumes 72 and one sheet spills onto several.
    """
    tmp = path.with_name(path.name + ".tmp")
    try:
        with tmp.open("wb") as file:
            Image.fromarray(rgb).save(
                file, "JPEG", quality=93, subsampling=0, dpi=(_DPI, _DPI)
            )
            file.flush()
            os.fsync(file.fileno())
        os.replace(tmp, path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise
