from __future__ import annotations

from photobooth.session import Timing, make_session_id


def test_session_id_is_unique_and_fit_for_a_folder(tmp_path):
    ids = set()
    for _ in range(3):
        session_id = make_session_id("Łódź / Ola & Jan", tmp_path)
        (tmp_path / session_id).mkdir()
        ids.add(session_id)
    assert len(ids) == 3
    assert all(i.startswith("Łódź_Ola_Jan_20") for i in ids)
    assert make_session_id(" /?! ").startswith("photobooth_20")


def test_times_come_from_the_settings(cfg):
    cfg["capture"].update(first_countdown_seconds=7, countdown_seconds=2, show_photo_ms=900)
    cfg["flash"].update(warmup_ms=250, settle_max_ms=800)
    assert Timing.from_config(cfg) == Timing(7, 2, 0.9, 0.25, 0.8)
    assert Timing.from_config({}) == Timing()
