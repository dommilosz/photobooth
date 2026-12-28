from __future__ import annotations

import numpy as np
import pytest
from PIL import Image

from photobooth.compose.template_composer import compose_sheet
from photobooth.compose.template_registry import TemplateRegistry

SHEET_PX = (1181, 1772)  # 10 x 15 cm at 300 DPI


@pytest.fixture
def folder(cfg, tmp_path):
    path = tmp_path / "templates"
    path.mkdir()
    cfg["layout"]["templates_dir"] = str(path)
    return path


def full_template(path, color=(255, 0, 0), slots=2):
    pixels = np.zeros((*SHEET_PX[::-1], 4), np.uint8)
    pixels[..., :3] = color
    pixels[..., 3] = 255
    for i in range(slots):
        top = 100 + i * 800
        pixels[top : top + 700, 100:1081, 3] = 0
    Image.fromarray(pixels, "RGBA").save(path)


def pixel(path, xy):
    return np.array(Image.open(path).convert("RGB").getpixel(xy)).astype(int)


@pytest.mark.parametrize(
    "mode, photos, category",
    [
        ("strip_3_large", 3, "strip"),
        ("strip_4_classic", 4, "strip"),
        ("full_grid_4", 4, "full"),
        ("full_1_plus_2", 3, "full"),
    ],
)
def test_shipped_templates_give_a_full_sheet(cfg, tmp_path, photo, mode, photos, category):
    registry = TemplateRegistry(cfg)
    spec = registry.load(mode)
    assert (spec.valid, spec.capture_count, spec.meta.category) == (True, photos, category)
    shots = [photo(f"{i}.jpg") for i in range(photos)]
    sheet, _preview = compose_sheet(shots, registry, mode, tmp_path / "sheet.jpg")
    with Image.open(sheet) as image:
        assert image.size == SHEET_PX
        assert image.info["dpi"] == (300, 300)


def test_strip_sheet_holds_two_copies(cfg, tmp_path, photo):
    colors = [(200, 0, 0), (0, 160, 0), (0, 0, 200)]
    shots = [photo(f"{i}.jpg", c) for i, c in enumerate(colors)]
    registry = TemplateRegistry(cfg)
    sheet, preview = compose_sheet(shots, registry, "strip_3_large", tmp_path / "sheet.jpg")
    slot_centres = [(s.x + s.w // 2, s.y + s.h // 2) for s in registry.load("strip_3_large").slots]
    for (x, y), color in zip(slot_centres, colors):
        for column in (x, x + SHEET_PX[0] // 2):
            assert np.abs(pixel(sheet, (column, y)) - color).max() < 12
    assert Image.open(preview).width < SHEET_PX[0] * 0.6


def test_missing_layout_falls_back_to_a_working_one(cfg, folder):
    full_template(folder / "party.png")
    (folder / "broken.png").write_bytes(b"not a picture")
    registry = TemplateRegistry(cfg)
    assert registry.usable_mode("party") == "party"
    assert registry.usable_mode("strip_3_hb") == "party"
    assert registry.usable_mode("broken") == "party"


def test_reload_shows_an_edited_template(cfg, folder, tmp_path, photo):
    registry = TemplateRegistry(cfg)
    shots = [photo("a.jpg"), photo("b.jpg")]
    for color in [(255, 0, 0), (0, 0, 255), (0, 160, 0)]:
        full_template(folder / "party.png", color)
        registry.rescan()
        sheet, _ = compose_sheet(shots, registry, "party", tmp_path / "sheet.jpg")
        assert np.abs(pixel(sheet, (20, 20)) - color).max() < 12


def test_svg_with_rect_markers(cfg, folder, tmp_path, photo, qapp):
    (folder / "svg_party.svg").write_text(
        '<?xml version="1.0"?><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 591 1772"'
        ' width="591" height="1772"><rect width="591" height="1772" fill="#ffeedd"/>'
        '<rect x="40" y="60" width="511" height="380" style="fill:#88a201;stroke:none"/>'
        '<rect x="40" y="500" width="511" height="380" fill="#88A201"></rect></svg>'
    )
    registry = TemplateRegistry(cfg)
    assert len(registry.load("svg_party").slots) == 2
    shots = [photo("a.jpg", (200, 0, 0)), photo("b.jpg", (0, 0, 200))]
    sheet, _ = compose_sheet(shots, registry, "svg_party", tmp_path / "sheet.jpg")
    assert np.abs(pixel(sheet, (295, 250)) - (200, 0, 0)).max() < 12
    assert np.abs(pixel(sheet, (295, 690)) - (0, 0, 200)).max() < 12
