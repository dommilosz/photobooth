from __future__ import annotations

import re
import string
from datetime import date
from pathlib import Path

import pytest

from photobooth import i18n
from photobooth.looks import LOOKS
from photobooth.print_queue import PROBLEMS

SOURCES = Path(__file__).parents[1] / "src" / "photobooth"


def used_keys() -> set[str]:
    """Texts that the program asks for, also those whose names are put together."""
    code = "\n".join(path.read_text(encoding="utf-8") for path in SOURCES.rglob("*.py"))
    calls = re.findall(r"\b(?:tr|choices)\(([^()]*)", code)
    keys = {key for call in calls for key in re.findall(r'(?<!f)"([a-z_0-9]+)"', call)}
    keys |= {f"look_{look.id}" for look in LOOKS}
    keys |= {f"printer_{problem}{end}" for problem in PROBLEMS for end in ("", "_fix")}
    return keys


def test_every_text_that_is_used_exists():
    missing = used_keys() - set(i18n._TEXTS)
    assert not missing


def test_both_languages_fill_in_the_same_things():
    def places(text: str) -> set[str]:
        return {name for _, name, _, _ in string.Formatter().parse(text) if name}

    for key, (english, polish) in i18n._TEXTS.items():
        assert english and polish
        for form in polish.split("|"):
            assert places(form) == places(english.split("|")[-1]), key


@pytest.mark.parametrize(
    "language, n, text",
    [
        ("en", 1, "1 photo"),
        ("en", 3, "3 photos"),
        ("pl", 1, "1 zdjęcie"),
        ("pl", 3, "3 zdjęcia"),
        ("pl", 5, "5 zdjęć"),
        ("pl", 12, "12 zdjęć"),
        ("pl", 22, "22 zdjęcia"),
    ],
)
def test_plurals(language, n, text):
    i18n.set_language(language)
    assert i18n.tr("photos", n=n) == text


def test_dates_and_numbers():
    assert i18n.format_date(date(2027, 1, 2)) == "2 January 2027"
    assert i18n.format_number(0.5, "+.1f") == "+0.5"
    i18n.set_language("pl")
    assert i18n.format_date(date(2027, 9, 30)) == "30 września 2027"
    assert i18n.format_number(41.26) == "41,3"


def test_unknown_language_is_english():
    i18n.set_language("xx")
    assert i18n.language() == "en"
