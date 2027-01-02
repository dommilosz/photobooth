"""Designs of every kind, and the prints that are made with them."""

from __future__ import annotations

import shutil
from pathlib import Path

import numpy as np
import pytest
from conftest import plain
from PIL import Image

from photobooth.compose.template_composer import compose_page, compose_sheet
from photobooth.compose.template_registry import TemplateRegistry
from photobooth.looks import look_by_id

pytestmark = pytest.mark.usefixtures("qapp")  # Qt draws the SVG files

TEXTS = {"event": "Anna & Tom", "date": "2 January 2027", "lang": "en"}
COLOURS = [(200, 0, 0), (0, 160, 0), (0, 0, 200), (200, 160, 0)]
GREEN = "#88a201"  # marks the place of a photo


@pytest.fixture
def folder(cfg, tmp_path):
    """An empty folder for designs of the test."""
    path = tmp_path / "templates"
    path.mkdir()
    cfg["layout"]["templates_dir"] = str(path)
    return path


@pytest.fixture
def own_svg(cfg, folder):
    """Makes a design of 100 x 100 units and returns what the booth reads from it."""

    def make(content: str, head: str = 'viewBox="0 0 100 100"'):
        (folder / "own.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" {head}>{content}</svg>', encoding="utf-8"
        )
        registry = TemplateRegistry(cfg)
        return registry.load("own")

    return make


def shipped(cfg):
    return TemplateRegistry(cfg).list_modes()


def photos_for(spec) -> list[np.ndarray]:
    return [plain(COLOURS[n % 4], (960, 540)) for n in range(spec.capture_count)]


def middle_of(spec, number: int, width: int, height: int) -> tuple[int, int]:
    slot = next(s for s, n in zip(spec.slots, spec.meta.slot_mapping) if n == number)
    x = (slot.x + slot.w / 2) * width / spec.size[0]
    y = (slot.y + slot.h / 2) * height / spec.size[1]
    return round(y), round(x)


def near(pixel, colour, by: int = 10) -> bool:
    return np.abs(pixel.astype(int) - colour).max() <= by


# --- the designs in the repository ---------------------------------------------------------


def test_shipped_designs_show_every_photo_at_every_size(cfg):
    """The same design is drawn for the list, the result page and the printer."""
    specs = shipped(cfg)
    assert len(specs) == 14 and all(spec.valid for spec in specs)
    for spec in specs:
        photos = photos_for(spec)
        for dpi in (45, 90, 300):
            size = spec.page_size_px(dpi)
            page = compose_page(spec, photos, size, TEXTS)
            assert page.shape == (size[1], size[0], 3)
            for number in range(spec.capture_count):
                pixel = page[middle_of(spec, number, *size)]
                assert near(pixel, COLOURS[number], 60), (spec.mode_id, size, number, pixel)


def test_shipped_designs_speak_both_languages(cfg):
    for spec in shipped(cfg):
        assert set(spec.meta.names) == {"en", "pl"}
        assert spec.name("pl") and spec.name("de") == spec.name("en")


def test_event_and_date_are_on_every_shipped_design(cfg):
    for spec in shipped(cfg):
        size, photos = spec.page_size_px(90), photos_for(spec)
        page = compose_page(spec, photos, size, TEXTS)
        for change in ({"event": "Maya turns 30"}, {"date": "14 June 2027"}):
            other = compose_page(spec, photos, size, {**TEXTS, **change})
            assert (page != other).any(), (spec.mode_id, change)


def test_strip_sheet_holds_two_strips_to_cut_apart(cfg, tmp_path):
    spec = TemplateRegistry(cfg).load("strip_3_large")
    sheet, picture = compose_sheet(photos_for(spec), spec, tmp_path / "x_sheet.jpg", TEXTS)
    with Image.open(sheet) as image, Image.open(picture) as strip:
        assert image.size == (1181, 1748) and image.info["dpi"] == (300, 300)
        assert strip.size == (591, 1748)
        pixels = np.array(image)
    for number in range(3):
        y, x = middle_of(spec, number, 591, 1748)
        assert near(pixels[y, x], COLOURS[number]) and near(pixels[y, x + 591], COLOURS[number])


def test_wide_design_is_turned_for_the_printer(cfg, tmp_path):
    spec = TemplateRegistry(cfg).load("full_grid_4")
    sheet, picture = compose_sheet(photos_for(spec), spec, tmp_path / "x_sheet.jpg", TEXTS)
    with Image.open(sheet) as image, Image.open(picture) as page:
        assert image.size == (1181, 1748) and page.size == (1748, 1181)


@pytest.mark.parametrize("shift, left, top", [((0, 0), 33, 62), ((1, -2), 45, 38), ((90, 90), 67, 124)])
def test_what_hangs_over_the_paper_is_filled(cfg, tmp_path, shift, left, top):
    """The CP1500 draws 1248 x 1872 dots, more than a sheet of 1181 x 1748."""
    spec = TemplateRegistry(cfg).load("strip_3_large")
    sheet, _ = compose_sheet(
        photos_for(spec), spec, tmp_path / "s.jpg", TEXTS, printer_px=(1248, 1872), shift_mm=shift
    )
    pixels = np.array(Image.open(sheet))
    assert pixels.shape == (1872, 1248, 3)
    y, x = middle_of(spec, 0, 591, 1748)
    slot = spec.slots[0]
    edge = left + round(slot.x * 591 / spec.size[0])
    row = pixels[top + y].astype(int)
    assert near(row[left + x], COLOURS[0])
    assert near(row[edge + 6], COLOURS[0]) and not near(row[edge - 6], COLOURS[0], 40)


def test_look_changes_photos_but_not_the_design(cfg):
    spec = TemplateRegistry(cfg).load("full_grid_4")
    size = spec.page_size_px(90)
    page = compose_page(spec, photos_for(spec), size, TEXTS)
    grey = compose_page(spec, photos_for(spec), size, TEXTS, look_by_id("mono"))
    at = middle_of(spec, 0, *size)
    assert np.ptp(page[at]) > 100 and np.ptp(grey[at].astype(int)) < 8
    assert (page[2, 2] == grey[2, 2]).all()


# --- designs made by somebody else -----------------------------------------------------------


@pytest.mark.parametrize(
    "marker",
    [
        f'<rect x="20" y="10" width="40" height="30" fill="{GREEN}"/>',
        f'<rect x="20" y="10" width="40" height="30" style="fill:{GREEN.upper()};stroke:none"/>',
        f'<g transform="translate(10 0)"><rect x="10" y="10" width="40" height="30" fill="{GREEN}"/></g>',
        f'<path d="M20 10h40v30h-40z" fill="{GREEN}"/>',
        f'<polygon points="20,10 60,10 60,40 20,40" fill="{GREEN}" opacity="0.5"/>',
        # Illustrator writes its colours like this.
        "<style>.st0, .st1 {stroke: none} /* .st1 {fill: red} */ .st1{fill:#88A201;}</style>"
        '<rect class="st1" x="20" y="10" width="40" height="30"/>',
    ],
)
def test_markers(own_svg, marker):
    spec = own_svg(f'<rect width="100" height="100" fill="#ffeedd"/>{marker}')
    assert spec.valid and spec.capture_count == 1
    page = compose_page(spec, [plain(COLOURS[0])], (300, 300), {})
    assert near(page[75, 120], COLOURS[0])
    assert near(page[34, 64], COLOURS[0]) and near(page[116, 176], COLOURS[0])  # up to the corners
    assert near(page[75, 50], (0xFF, 0xEE, 0xDD)) and near(page[130, 120], (0xFF, 0xEE, 0xDD))


def test_tilted_photo_stays_in_its_frame(own_svg):
    spec = own_svg(
        '<rect width="100" height="100" fill="#fff"/>'
        f'<rect x="30" y="30" width="40" height="40" transform="rotate(45 50 50)" fill="{GREEN}"/>'
    )
    page = compose_page(spec, [plain(COLOURS[2])], (300, 300), {})
    assert near(page[150, 150], COLOURS[2]) and near(page[150, 75], COLOURS[2])
    assert near(page[80, 80], (255, 255, 255))  # inside the box around it, but not in the frame


def test_slanted_neighbours_do_not_overlap(own_svg):
    """Their boxes do. Shape 2 must not paint over photo 1, at any size."""
    spec = own_svg(
        '<rect width="100" height="100" fill="#fff"/>'
        f'<path d="M5 5L70 5L30 95L5 95Z" fill="{GREEN}"/><path d="M75 5L95 5L95 95L35 95Z" fill="{GREEN}"/>'
    )
    for side in (120, 300, 900):
        page = compose_page(spec, [plain(COLOURS[0]), plain(COLOURS[1])], (side, side), {})
        unit = side / 100
        assert near(page[round(10 * unit), round(60 * unit)], COLOURS[0])
        assert near(page[round(90 * unit), round(60 * unit)], COLOURS[1])


def test_what_comes_later_in_the_file_lies_on_the_photo(own_svg):
    spec = own_svg(
        f'<rect width="100" height="100" fill="{GREEN}"/>'
        '<rect x="40" y="40" width="20" height="20" fill="#000"/>'
    )
    page = compose_page(spec, [plain(COLOURS[0])], (200, 200), {})
    assert near(page[100, 100], (0, 0, 0)) and near(page[20, 20], COLOURS[0])


def test_long_name_is_made_smaller(own_svg):
    spec = own_svg(
        f'<rect width="100" height="40" fill="{GREEN}"/>'
        '<text x="50" y="70" text-anchor="middle" font-size="20" data-max-width="80">{event}</text>'
    )
    for event in ("Jo", "A very long name of an event <that> needs & fills a lot of room"):
        page = compose_page(spec, [plain(COLOURS[0])], (400, 400), {"event": event})
        dark = np.nonzero(page[170:].max(axis=2) < 255)[1]
        assert dark.size == 0 or (dark.min() > 30 and dark.max() < 370)


def test_words_in_another_language_are_left_out(own_svg):
    spec = own_svg(
        f'<rect width="100" height="40" fill="{GREEN}"/>'
        '<rect data-lang="pl" y="40" width="50" height="60" fill="#f00"/>'
        '<rect data-lang="en" x="50" y="40" width="50" height="60" fill="#00f"/>'
    )
    for lang, filled, empty in (("pl", 50, 150), ("en", 150, 50)):
        page = compose_page(spec, [plain(COLOURS[0])], (200, 200), {"lang": lang})
        assert page[150, filled].min() == 0 and not near(page[150, empty], page[150, filled], 40)


def png_design(path, color=(255, 0, 0), green: bool = False) -> None:
    """A whole sheet with two places, transparent or marked in green."""
    pixels = np.zeros((1772, 1181, 4), np.uint8)
    pixels[...] = (*color, 255)
    for top in (100, 900):
        pixels[top : top + 700, 100:1081] = (0x88, 0xA2, 0x01, 255) if green else 0
    Image.fromarray(pixels).save(path)


@pytest.mark.parametrize("green", [False, True])
def test_png_design(cfg, folder, green):
    png_design(folder / "party.png", green=green)
    spec = TemplateRegistry(cfg).load("party")
    assert (spec.valid, spec.capture_count, spec.meta.category) == (True, 2, "full")
    page = compose_page(spec, [plain(COLOURS[1]), plain(COLOURS[2])], spec.page_size_px(), {})
    assert near(page[440, 590], COLOURS[1]) and near(page[1230, 590], COLOURS[2])
    assert near(page[20, 20], (255, 0, 0))
    near_green = np.abs(page.astype(int) - (0x88, 0xA2, 0x01)).max(axis=2) < 20
    assert not near_green.any()  # nothing of the marker is left at the edges


def test_png_design_with_a_file_about_it(cfg, folder):
    """Both photos twice, in another order, with a name."""
    png_design(folder / "party.png")
    (folder / "party.meta.yaml").write_text(
        "name: Our party\ncapture_count: 1\nslot_mapping: [0, 0]\nsheet_mm: [100, 150]\n"
        "category: full\ncups_media: Postcard\n"
    )
    spec = TemplateRegistry(cfg).load("party")
    assert (spec.name("pl"), spec.capture_count, spec.meta.cups_media) == ("Our party", 1, "Postcard")
    assert spec.meta.sheet_mm == [100, 148]  # the paper that is sold as 10 x 15 cm
    page = compose_page(spec, [plain(COLOURS[0])], (400, 592), {})
    assert near(page[150, 200], COLOURS[0]) and near(page[420, 200], COLOURS[0])


def test_leftover_file_of_the_first_version(cfg, folder):
    """It wrote one for each of its four designs. They stay when a booth is updated."""
    shutil.copy(Path(__file__).parents[1] / "templates/strip_4_classic.svg", folder)
    fresh = TemplateRegistry(cfg).load("strip_4_classic")
    (folder / "strip_4_classic.meta.yaml").write_text(
        "name: 4 Classic\ncapture_count: 4\nslot_mapping: [0, 1, 2, 3]\nsheet_mm: [100, 150]\n"
        "cups_media: Postcard\ncategory: strip\n"
    )
    spec = TemplateRegistry(cfg).load("strip_4_classic")
    assert spec.valid and spec.meta == fresh.meta and spec.name("pl") == "Klasyczny"


def test_missing_or_broken_design_falls_back_to_a_working_one(cfg, folder):
    png_design(folder / "party.png")
    (folder / "broken.png").write_bytes(b"not a picture")
    (folder / "empty.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"/>')
    (folder / "half.svg").write_text("<svg")
    registry = TemplateRegistry(cfg)
    assert [spec.mode_id for spec in registry.list_modes() if spec.valid] == ["party"]
    for name in ("party", "strip_3_hb", "broken", "empty", "half"):
        assert registry.usable_mode(name) == "party"


def test_edited_design_is_read_again(cfg, folder):
    registry = TemplateRegistry(cfg)
    for color in [(255, 0, 0), (0, 0, 255), (0, 160, 0)]:
        png_design(folder / "party.png", color)
        registry.rescan()
        page = compose_page(registry.load("party"), [plain(COLOURS[0])] * 2, (400, 592), {})
        assert near(page[5, 5], color)
