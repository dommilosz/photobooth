from __future__ import annotations

import logging
import re
import threading
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np
import yaml
from PIL import Image

from photobooth.compose.slot_detector import Slot, detect_slots, slot_mask
from photobooth.compose.svg_template import SvgDesign
from photobooth.compose.utils import mm_to_px
from photobooth.config import resolve_templates_dir

log = logging.getLogger(__name__)

DEFAULT_SHEET_MM = [100, 148]  # Canon's postcard paper, in practice 10 x 15 cm
DEFAULT_MEDIA = "Postcard"  # its name in the Gutenprint driver
DEFAULT_DPI = 300
# A PNG marker has blurred green edges. The hole is made this much bigger on every side.
_PNG_BLEED = 7
# Photos reach this far under the design, so that no gap shows at the edge of a hole.
BLEED_PX = 2
_CACHE_BYTES = 64 * 1024 * 1024


@dataclass
class TemplateMeta:
    names: dict[str, str]  # by language; "en" is always there
    capture_count: int
    slot_mapping: list[int]
    sheet_mm: list[int]
    cups_media: str = ""
    category: str = "strip"
    look: str = ""  # photo look that suits the design, offered first


@dataclass
class Overlay:
    """A design at one size, with holes for the photos."""

    colours: np.ndarray  # RGB, already multiplied by the opacity
    see_through: np.ndarray  # for every colour, how much of the photo shows: 0 to 255
    masks: dict[int, np.ndarray]  # outlines of the slots that are not rectangles

    @property
    def nbytes(self) -> int:
        parts = [self.colours, self.see_through, *self.masks.values()]
        return sum(part.nbytes for part in parts)


class _OverlayCache:
    """The last used designs, ready to lay over the photos. Limited by memory."""

    def __init__(self, limit: int = _CACHE_BYTES) -> None:
        self._limit = limit
        self._items: OrderedDict[tuple, Overlay] = OrderedDict()
        self._lock = threading.Lock()

    def get(self, key: tuple, make) -> Overlay:
        with self._lock:
            if key in self._items:
                self._items.move_to_end(key)
                return self._items[key]
        overlay = make()
        with self._lock:
            self._items[key] = overlay
            while len(self._items) > 1 and self._size() > self._limit:
                self._items.popitem(last=False)
        return overlay

    def _size(self) -> int:
        return sum(overlay.nbytes for overlay in self._items.values())


@dataclass
class TemplateSpec:
    mode_id: str
    template_path: Path
    format: str  # "png" or "svg"
    meta: TemplateMeta
    size: tuple[float, float] = (1.0, 1.0)  # of the design, in its own units
    slots: list[Slot] = field(default_factory=list)
    valid: bool = True
    error: str = ""
    inferred: bool = False
    _art: SvgDesign | np.ndarray | None = field(default=None, repr=False)
    _cache: _OverlayCache = field(default_factory=_OverlayCache, repr=False)

    @property
    def capture_count(self) -> int:
        return self.meta.capture_count

    def name(self, lang: str = "en") -> str:
        return self.meta.names.get(lang) or self.meta.names["en"]

    @property
    def landscape(self) -> bool:
        return self.meta.category == "full" and self.size[0] > self.size[1]

    def page_size_px(self, dpi: int = DEFAULT_DPI) -> tuple[int, int]:
        """Size of what the guests get: one strip, or the whole sheet the right way up."""
        w, h = (mm_to_px(mm, dpi) for mm in self.meta.sheet_mm)
        if self.meta.category == "strip":
            return mm_to_px(self.meta.sheet_mm[0] / 2, dpi), h
        return (h, w) if self.landscape else (w, h)

    def photo_aspect(self, photo: int) -> float:
        """Width over height of photo number ``photo`` (from 0) on the print."""
        for slot, index in zip(self.slots, self.meta.slot_mapping):
            if index == photo:
                return slot.aspect
        return 4 / 3

    def overlay(self, width: int, height: int, texts: dict[str, str]) -> Overlay:
        key = (self.mode_id, width, height, tuple(sorted(texts.items())))
        return self._cache.get(key, lambda: self._make_overlay(width, height, texts))

    def _make_overlay(self, width: int, height: int, texts: dict[str, str]) -> Overlay:
        masks: dict[int, np.ndarray] = {}
        if isinstance(self._art, SvgDesign):
            rgba = self._art.render(width, height, texts)
            masks = self._art.masks(width, height, BLEED_PX)
        elif self._art is not None:
            rgba = self._art
            if rgba.shape[:2] != (height, width):
                rgba = cv2.resize(rgba, (width, height), interpolation=cv2.INTER_AREA)
        else:
            raise RuntimeError(self.error or f"Design not loaded: {self.mode_id}")
        see_through = cv2.bitwise_not(rgba[:, :, 3])
        return Overlay(rgba[:, :, :3].copy(), cv2.merge((see_through,) * 3), masks)


def detect_category(size: tuple[float, float]) -> str:
    """A strip is three times as high as wide; everything wider fills a whole sheet."""
    return "strip" if size[0] / size[1] < 0.5 else "full"


def _title_from_mode_id(mode_id: str) -> str:
    return re.sub(r"\s+", " ", mode_id.replace("_", " ")).strip().title()


def _sheet_size(own: list[int] | None) -> list[int]:
    """What is called 10 x 15 cm means the postcard paper, which is a little smaller."""
    if not own or all(abs(a - b) <= 3 for a, b in zip(own, DEFAULT_SHEET_MM)):
        return list(DEFAULT_SHEET_MM)
    return list(own)


def _make_meta(
    mode_id: str, raw: dict, titles: dict[str, str], category: str, slots: int
) -> TemplateMeta:
    cups_media = (raw.get("cups_media") or "").strip()
    # Half-strip / custom sizes are not usable on Selphy — force Postcard.
    if not cups_media or cups_media.startswith("Custom.") or "h" in cups_media[1:]:
        cups_media = DEFAULT_MEDIA
    slot_mapping = list(raw.get("slot_mapping") or range(slots))
    names = {"en": _title_from_mode_id(mode_id), **{k: v for k, v in titles.items() if v}}
    # The first version left such files behind for the designs that are part of the program.
    # Those have a title in each language.
    if raw.get("name") and len(titles) < 2:
        names = {"en": str(raw["name"])}
    return TemplateMeta(
        names=names,
        capture_count=int(raw.get("capture_count") or max(slot_mapping, default=-1) + 1),
        slot_mapping=slot_mapping,
        sheet_mm=_sheet_size(raw.get("sheet_mm")),
        cups_media=cups_media,
        category=category,
    )


def _png_with_holes(image: Image.Image, slots: list[Slot]) -> np.ndarray:
    """Premultiplied RGBA with the slots cut out. Grows the slots to the holes."""
    rgba = np.array(image)
    height, width = rgba.shape[:2]
    rgba[slot_mask(rgba), 3] = 0
    for slot in slots:
        x0, y0 = max(0, int(slot.x) - _PNG_BLEED), max(0, int(slot.y) - _PNG_BLEED)
        x1 = min(width, int(slot.x + slot.w) + _PNG_BLEED)
        y1 = min(height, int(slot.y + slot.h) + _PNG_BLEED)
        rgba[y0:y1, x0:x1, 3] = 0
        slot.x, slot.y, slot.w, slot.h = x0, y0, x1 - x0, y1 - y0
    alpha = cv2.merge((rgba[:, :, 3],) * 3)
    rgba[:, :, :3] = cv2.multiply(rgba[:, :, :3].copy(), alpha, scale=1 / 255)
    return rgba


class TemplateRegistry:
    def __init__(self, cfg: dict) -> None:
        self._dir = resolve_templates_dir(cfg)
        self._cache: dict[str, TemplateSpec] = {}
        self._overlays = _OverlayCache()

    def rescan(self) -> None:
        self._cache.clear()
        self._overlays = _OverlayCache()

    def list_modes(self) -> list[TemplateSpec]:
        mode_ids: set[str] = set()
        for meta_path in self._dir.glob("*.meta.yaml"):
            mode_ids.add(meta_path.name.replace(".meta.yaml", ""))
        for path in self._dir.glob("*.png"):
            mode_ids.add(path.stem)
        for path in self._dir.glob("*.svg"):
            mode_ids.add(path.stem)
        return [self.load(mode_id) for mode_id in sorted(mode_ids)]

    def usable_mode(self, preferred: str) -> str:
        """``preferred``, or the first working template when that one is missing or broken."""
        if self.load(preferred).valid:
            return preferred
        for spec in self.list_modes():
            if spec.valid:
                log.warning(
                    "Template %s: %s — using %s", preferred, self.load(preferred).error, spec.mode_id
                )
                return spec.mode_id
        return preferred

    def load(self, mode_id: str) -> TemplateSpec:
        if mode_id not in self._cache:
            try:
                self._cache[mode_id] = self._read(mode_id)
            except Exception as exc:
                # One bad file must not take the whole booth down.
                log.exception("Template %s cannot be read", mode_id)
                self._cache[mode_id] = self._invalid(mode_id, f"Cannot read template: {exc}")
        return self._cache[mode_id]

    def _invalid(self, mode_id: str, error: str) -> TemplateSpec:
        return TemplateSpec(
            mode_id=mode_id,
            template_path=self._dir / f"{mode_id}.png",
            format="png",
            meta=TemplateMeta(
                {"en": _title_from_mode_id(mode_id)}, 0, [], list(DEFAULT_SHEET_MM)
            ),
            valid=False,
            error=error,
        )

    def _read(self, mode_id: str) -> TemplateSpec:
        path = self._dir / f"{mode_id}.png"
        if not path.exists():
            path = path.with_suffix(".svg")
        if not path.exists():
            return self._invalid(mode_id, "Missing template file (PNG or SVG)")
        meta_path = self._dir / f"{mode_id}.meta.yaml"
        raw = {}
        if meta_path.exists():
            raw = yaml.safe_load(meta_path.read_text(encoding="utf-8")) or {}

        titles: dict[str, str] = {}
        if path.suffix == ".svg":
            svg = SvgDesign(path)
            titles, size = svg.titles, svg.size
            category = raw.get("category") or detect_category(size)
            slots = svg.cut_slots(column_first=category == "strip")
            art: SvgDesign | np.ndarray = svg
        else:
            with Image.open(path) as file:
                image = file.convert("RGBA")
            size = image.size
            category = raw.get("category") or detect_category(size)
            slots = detect_slots(image, column_first=category == "strip")
            art = _png_with_holes(image, slots)

        meta = _make_meta(mode_id, raw, titles, category, len(slots))
        meta.look = raw.get("look") or getattr(art, "look", "")
        error = ""
        if not slots:
            error = "No slots detected"
        elif len(slots) != len(meta.slot_mapping):
            error = f"Expected {len(meta.slot_mapping)} slots, detected {len(slots)}"
        if error:
            log.warning("Template %s: %s", mode_id, error)
        return TemplateSpec(
            mode_id=mode_id,
            template_path=path,
            format=path.suffix[1:],
            meta=meta,
            size=size,
            slots=slots,
            valid=not error,
            error=error,
            inferred=not meta_path.exists(),
            _art=art,
            _cache=self._overlays,
        )
