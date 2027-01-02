"""A sheet with rulers, to see how much the printer cuts off and on which side."""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from photobooth.compose.utils import mm_to_px
from photobooth.paths import app_root

_DPI = 300
_INK = (20, 17, 15)


def make_test_sheet(
    sheet_mm: tuple[float, float],
    printer_px: tuple[int, int],
    shift_mm: tuple[float, float],
    lines: list[str],
) -> np.ndarray:
    """Rulers that count from the edges of the design, as the printer gets them.

    The number at the edge of the paper is what was cut off there, in mm. Negative numbers
    lie in the margin that the printer is meant to lose.
    """
    width, height = (mm_to_px(mm, _DPI) for mm in sheet_mm)
    spare = max(0, printer_px[0] - width), max(0, printer_px[1] - height)
    left, top = (
        min(room, max(0, room // 2 + round(mm / 25.4 * _DPI)))
        for room, mm in zip(spare, shift_mm)
    )
    image = Image.new("RGB", (width + spare[0], height + spare[1]), "white")
    draw = ImageDraw.Draw(image)
    numbers, words = _font(30), _font(38)
    right, bottom = left + width, top + height
    middle = (left + right) // 2, (top + bottom) // 2
    draw.rectangle((left, top, right, bottom), outline=(190, 60, 50), width=2)
    for mm in range(-6, 16):
        step = mm_to_px(mm, _DPI) if mm >= 0 else -mm_to_px(-mm, _DPI)
        long = mm_to_px(8 if mm % 5 == 0 else 5, _DPI)
        for x in (left + step, right - step):
            draw.line((x, middle[1] - long, x, middle[1] + long), fill=_INK, width=3)
        for y in (top + step, bottom - step):
            draw.line((middle[0] - long, y, middle[0] + long, y), fill=_INK, width=3)
        if mm % 2 == 0 and -6 < mm <= 14:
            far = mm_to_px(11 if mm % 4 == 0 else 14, _DPI)  # in two rows, or they touch
            for x in (left + step, right - step):
                draw.text((x, middle[1] - far), str(mm), _INK, numbers, anchor="mm")
            for y in (top + step, bottom - step):
                draw.text((middle[0] + far, y), str(mm), _INK, numbers, anchor="mm")
    y = top + mm_to_px(30, _DPI)
    for line in lines:
        draw.text((middle[0], y), line, _INK, words, anchor="mm")
        y += 54
    _color_bars(image, (middle[0], bottom - mm_to_px(36, _DPI)))
    return np.array(image)


def _color_bars(image: Image.Image, center: tuple[int, int]) -> None:
    """Yellow, magenta and cyan show an ink that is missing, the ramp a colour cast."""
    draw = ImageDraw.Draw(image)
    size = mm_to_px(8, _DPI)
    x = center[0] - 4 * size
    for color in ((255, 237, 0), (230, 0, 126), (0, 158, 224)):
        draw.rectangle((x, center[1], x + size, center[1] + size), fill=color)
        x += size
    for step in range(5):
        draw.rectangle((x, center[1], x + size, center[1] + size), fill=(step * 60,) * 3)
        x += size


def _font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(app_root() / "assets" / "fonts" / "Rubik_500Medium.ttf"), size)
