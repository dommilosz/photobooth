"""Photo looks (filters) that guests can choose on the result screen.

A look is data, not code: a colour matrix, one curve per channel, and a few finishing
touches. Every look therefore costs about the same, and a new one is a few lines in
``LOOKS``. Pictures are RGB ``uint8`` arrays.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

import cv2
import numpy as np

ORIGINAL = "original"

Point = tuple[int, int]
Row = tuple[float, float, float]

_LUMA: Row = (0.299, 0.587, 0.114)
_GREY = (_LUMA, _LUMA, _LUMA)
_STRAIGHT: tuple[Point, ...] = ((0, 0), (255, 255))


@dataclass(frozen=True)
class Look:
    id: str
    # Rows give the new red, green and blue as a mix of the old ones.
    matrix: tuple[Row, Row, Row] | None = None
    # Curves through (input, output) points, for red, green and blue.
    curves: tuple[tuple[Point, ...], ...] | None = None
    # Dark to light: replaces the colours by a gradient between these.
    gradient: tuple[tuple[int, int, int], ...] | None = None
    soften: float = 0.0  # 0..1, evens out skin
    glow: float = 0.0  # 0..1, light that spills over
    vignette: float = 0.0  # 0..1, darker corners
    grain: float = 0.0  # 0..1, film grain


def _saturate(amount: float) -> tuple[Row, Row, Row]:
    keep = [[amount if i == j else 0.0 for j in range(3)] for i in range(3)]
    return tuple(  # type: ignore[return-value]
        tuple(keep[i][j] + (1 - amount) * _LUMA[j] for j in range(3)) for i in range(3)
    )


def _all(*points: Point) -> tuple[tuple[Point, ...], ...]:
    return (points, points, points)


LOOKS: tuple[Look, ...] = (
    Look(ORIGINAL),
    Look(
        "glow",
        matrix=_saturate(1.05),
        curves=(
            ((0, 4), (64, 74), (128, 145), (192, 206), (255, 255)),
            ((0, 3), (64, 71), (128, 141), (192, 202), (255, 255)),
            ((0, 4), (64, 71), (128, 140), (192, 201), (255, 252)),
        ),
        soften=0.7,
        glow=0.3,
    ),
    Look(
        "vivid",
        matrix=_saturate(1.38),
        curves=_all((0, 0), (48, 38), (128, 134), (208, 222), (255, 255)),
    ),
    Look(
        "golden",
        matrix=_saturate(1.1),
        curves=(
            ((0, 8), (64, 80), (128, 152), (192, 218), (255, 255)),
            ((0, 2), (64, 62), (128, 127), (192, 192), (255, 244)),
            ((0, 4), (64, 52), (128, 103), (192, 158), (255, 214)),
        ),
        vignette=0.18,
    ),
    Look(
        "vintage",
        matrix=_saturate(0.72),
        curves=(
            ((0, 26), (64, 80), (128, 148), (192, 212), (255, 248)),
            ((0, 26), (64, 76), (128, 136), (192, 196), (255, 236)),
            ((0, 46), (64, 84), (128, 126), (192, 172), (255, 208)),
        ),
        vignette=0.3,
        grain=0.13,
    ),
    Look(
        "sepia",
        gradient=((28, 16, 8), (112, 78, 50), (200, 164, 122), (252, 240, 216)),
        vignette=0.28,
        grain=0.08,
    ),
    Look(
        "mono",
        matrix=_GREY,
        curves=_all((0, 0), (48, 32), (128, 134), (200, 220), (255, 255)),
        vignette=0.14,
        grain=0.1,
    ),
    Look(
        "pop",
        gradient=((38, 14, 92), (196, 24, 124), (255, 122, 72), (255, 236, 150)),
    ),
)

_BY_ID = {look.id: look for look in LOOKS}


def look_by_id(look_id: str) -> Look:
    return _BY_ID.get(look_id, LOOKS[0])


def apply_look(rgb: np.ndarray, look: Look) -> np.ndarray:
    """Return ``rgb`` with the look on it. The input is left as it was."""
    out = rgb
    if look.soften:
        out = _soften(out, look.soften)
    if look.gradient:
        grey = cv2.cvtColor(out, cv2.COLOR_RGB2GRAY)
        out = cv2.LUT(cv2.merge((grey, grey, grey)), _gradient_table(look))
    if look.matrix:
        out = cv2.transform(out, np.array(look.matrix, dtype=np.float32))
    if look.curves:
        out = cv2.LUT(out, _curve_table(look))
    if look.glow:
        out = _glow(out, look.glow)
    if look.vignette:
        mask = _vignette_mask(out.shape[1], out.shape[0], look.vignette)
        out = cv2.multiply(out, mask, scale=1 / 255)
    if look.grain:
        out = _grain(out, look.grain)
    return out


def _spline(points: tuple[Point, ...]) -> np.ndarray:
    """256 values of a smooth curve through ``points`` that never overshoots them."""
    x = np.array([p[0] for p in points], dtype=float)
    y = np.array([p[1] for p in points], dtype=float)
    h, slope = np.diff(x), np.diff(y) / np.diff(x)
    # Fritsch-Carlson tangents keep the curve monotone between the points.
    tangent = np.concatenate(([slope[0]], (slope[:-1] + slope[1:]) / 2, [slope[-1]]))
    for i, s in enumerate(slope):
        if s == 0:
            tangent[i] = tangent[i + 1] = 0
            continue
        a, b = tangent[i] / s, tangent[i + 1] / s
        r = np.hypot(a, b)
        if r > 3:
            tangent[i], tangent[i + 1] = 3 * a / r * s, 3 * b / r * s
    at = np.arange(256, dtype=float)
    i = np.clip(np.searchsorted(x, at, side="right") - 1, 0, len(h) - 1)
    t = (at - x[i]) / h[i]
    return (
        (2 * t**3 - 3 * t**2 + 1) * y[i]
        + (t**3 - 2 * t**2 + t) * h[i] * tangent[i]
        + (-2 * t**3 + 3 * t**2) * y[i + 1]
        + (t**3 - t**2) * h[i] * tangent[i + 1]
    )


def _as_table(channels: list[np.ndarray]) -> np.ndarray:
    table = np.clip(np.rint(np.stack(channels, axis=-1)), 0, 255).astype(np.uint8)
    return table.reshape(1, 256, 3)


@lru_cache(maxsize=None)
def _curve_table(look: Look) -> np.ndarray:
    return _as_table([_spline(c) for c in look.curves or (_STRAIGHT,) * 3])


@lru_cache(maxsize=None)
def _gradient_table(look: Look) -> np.ndarray:
    stops = np.array(look.gradient, dtype=float)
    at = np.linspace(0, 255, len(stops))
    return _as_table([np.interp(np.arange(256), at, stops[:, c]) for c in range(3)])


@lru_cache(maxsize=8)
def _vignette_mask(w: int, h: int, strength: float) -> np.ndarray:
    """Brightness of every pixel, 255 in the middle. Kept, because slots share sizes."""
    x = np.linspace(-1, 1, w, dtype=np.float32)[None, :]
    y = np.linspace(-1, 1, h, dtype=np.float32)[:, None]
    far = np.clip((np.sqrt(x * x + y * y) - 0.55) / 0.86, 0, 1)
    mask = np.rint(255 * (1 - strength * far * far * (3 - 2 * far))).astype(np.uint8)
    return cv2.merge((mask, mask, mask))


@lru_cache(maxsize=1)
def _noise() -> np.ndarray:
    """Grey film grain around 128, the same on every print."""
    noise = np.random.default_rng(7).normal(0, 1, (720, 960)).astype(np.float32)
    noise = cv2.GaussianBlur(noise, (0, 0), 0.8)
    return np.clip(128 + noise / noise.std() * 32, 0, 255).astype(np.uint8)


def _grain(rgb: np.ndarray, strength: float) -> np.ndarray:
    h, w = rgb.shape[:2]
    noise = _noise()
    if h > noise.shape[0] or w > noise.shape[1]:
        noise = cv2.resize(noise, (w, h), interpolation=cv2.INTER_LINEAR)
    else:
        noise = noise[:h, :w]
    noise3 = cv2.merge((noise, noise, noise))
    return cv2.addWeighted(rgb, 1.0, noise3, strength, -128 * strength)


def _soften(rgb: np.ndarray, strength: float) -> np.ndarray:
    """Smooth skin, keep the edges. Done on a small copy, because the filter is slow."""
    h, w = rgb.shape[:2]
    scale = min(1.0, 420 / max(h, w))
    size = (max(1, round(w * scale)), max(1, round(h * scale)))
    small = cv2.resize(rgb, size, interpolation=cv2.INTER_AREA)
    even = cv2.bilateralFilter(small, 9, 28, 5)
    # Only what the filter took away is removed from the big picture, so hair and eyes
    # stay as sharp as they were.
    change = cv2.resize(
        cv2.subtract(even.astype(np.int16), small.astype(np.int16)),
        (w, h),
        interpolation=cv2.INTER_LINEAR,
    )
    out = rgb.astype(np.int16) + (change * strength).astype(np.int16)
    return np.clip(out, 0, 255).astype(np.uint8)


def _glow(rgb: np.ndarray, strength: float) -> np.ndarray:
    h, w = rgb.shape[:2]
    small = cv2.resize(rgb, (max(1, w // 8), max(1, h // 8)), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), max(1.0, max(small.shape[:2]) / 30))
    light = cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR)
    # Screen blend: 1 - (1 - a)(1 - b)
    dark = cv2.multiply(cv2.bitwise_not(rgb), cv2.bitwise_not(light), scale=1 / 255)
    return cv2.addWeighted(rgb, 1 - strength, cv2.bitwise_not(dark), strength, 0)
