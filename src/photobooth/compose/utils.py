from __future__ import annotations

import cv2
import numpy as np

_CUT_LINE = (90, 90, 90)


def mm_to_px(mm: float, dpi: int = 300) -> int:
    return int(round(mm / 25.4 * dpi))


def fit_photo(photo: np.ndarray, width: int, height: int, *, fast: bool = False) -> np.ndarray:
    """Scale ``photo`` to fill width x height; what does not fit is cut off evenly.

    ``fast`` is for moving pictures, where nobody sees the difference.
    """
    h, w = photo.shape[:2]
    scale = max(width / w, height / h)
    # Cut first, so that only pixels somebody will see are scaled.
    cut_w, cut_h = min(w, max(1, round(width / scale))), min(h, max(1, round(height / scale)))
    left, top = (w - cut_w) // 2, (h - cut_h) // 2
    part = photo[top : top + cut_h, left : left + cut_w]
    if (cut_w, cut_h) == (width, height):
        return part.copy()
    how = cv2.INTER_LINEAR
    if not fast:
        how = cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC
    return cv2.resize(part, (width, height), interpolation=how)


def two_strips(strip: np.ndarray, sheet_width: int, dpi: int = 300) -> np.ndarray:
    """Two copies side by side, with a dashed line to cut along."""
    sheet = np.hstack((strip, strip[:, : sheet_width - strip.shape[1]]))
    margin = mm_to_px(4, dpi)
    for y in range(margin, sheet.shape[0] - margin, 18):
        sheet[y : y + 10, strip.shape[1]] = _CUT_LINE
    return sheet
