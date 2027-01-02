from __future__ import annotations

import numpy as np
import pytest

from photobooth.looks import LOOKS, ORIGINAL, apply_look, look_by_id


@pytest.fixture(scope="module")
def picture():
    """Every kind of colour, from dark to light."""
    y, x = np.mgrid[0:120, 0:180]
    return np.dstack((x * 255 // 179, y * 255 // 119, (x + y) * 255 // 298)).astype(np.uint8)


@pytest.mark.parametrize("look", LOOKS, ids=lambda look: look.id)
def test_every_look(picture, look):
    before = picture.copy()
    result = apply_look(picture, look)
    assert result.shape == picture.shape and result.dtype == np.uint8
    assert (picture == before).all()
    if look.id == ORIGINAL:
        assert (result == picture).all()
    else:
        assert np.abs(result.astype(int) - picture).mean() > 2
    light = result.astype(int).sum(axis=2)
    assert light[100:, 150:].mean() > light[:20, :30].mean() + 150  # light stays lighter than dark


def test_black_and_white_has_no_colour(picture):
    assert np.ptp(apply_look(picture, look_by_id("mono")).astype(int), axis=2).max() <= 6


def test_unknown_look_changes_nothing(picture):
    assert look_by_id("from an older version").id == ORIGINAL


def test_small_and_grey_photos():
    for look in LOOKS:
        assert apply_look(np.full((2, 3, 3), 128, np.uint8), look).shape == (2, 3, 3)
