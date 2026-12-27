"""The window's translation layer: complete catalog, matching placeholders, English by default.

The tests that need a window are in test_gui_smoke.py, which owns the one
window a test process may open.
"""
import ast
import string
from pathlib import Path

import pytest

from printlabel.gui import i18n, lang_de

GUI_SOURCE = Path(i18n.__file__).parent


def placeholders(text):
    return {name for _literal, name, _spec, _conversion in string.Formatter().parse(text)
            if name is not None}


def tr_calls():
    """Every tr(...) call in the GUI source: (file:line, call node)."""
    calls = []
    for path in sorted(GUI_SOURCE.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = getattr(node.func, "id", None) or getattr(node.func, "attr", None)
            if name == "tr":
                calls.append((f"{path.name}:{node.lineno}", node))
    return calls


def source_texts():
    texts = {}
    for where, node in tr_calls():
        first = node.args[0] if node.args else None
        if isinstance(first, ast.Constant) and isinstance(first.value, str):
            texts.setdefault(first.value, where)
    return texts


@pytest.fixture
def german():
    i18n.set_language("de")
    yield
    i18n.set_language("en")


def test_the_source_is_scanned_at_all():
    assert len(source_texts()) > 100


def test_tr_is_only_called_with_one_literal_text():
    """A computed text could not be found by the scan below, nor translated."""
    for where, node in tr_calls():
        assert len(node.args) == 1, where
        assert isinstance(node.args[0], ast.Constant), where
        assert isinstance(node.args[0].value, str), where
        assert all(keyword.arg for keyword in node.keywords), where


def test_every_text_has_a_german_entry():
    missing = {text: where for text, where in source_texts().items()
               if text not in lang_de.TRANSLATIONS}
    assert not missing


def test_the_german_catalog_has_no_entries_the_source_no_longer_uses():
    assert not set(lang_de.TRANSLATIONS) - set(source_texts())


def test_german_placeholders_match_the_english_ones():
    for english, translated in lang_de.TRANSLATIONS.items():
        assert placeholders(translated) == placeholders(english), english


def test_each_call_passes_the_values_its_text_needs():
    for where, node in tr_calls():
        given = {keyword.arg for keyword in node.keywords}
        assert given == placeholders(node.args[0].value), where


def test_german_uses_swiss_spelling_and_guillemets():
    for english, translated in lang_de.TRANSLATIONS.items():
        assert translated.strip(), english
        for unwanted in "ß„“”\"":
            assert unwanted not in translated, (english, unwanted)
        assert translated.count("«") == translated.count("»"), english


def test_german_mnemonics_point_into_their_labels():
    for english, position in lang_de.UNDERLINES.items():
        assert 0 <= position < len(lang_de.TRANSLATIONS[english]), english


def test_english_is_the_default_whatever_the_system_says():
    assert i18n.DEFAULT_LANGUAGE == "en"
    assert list(i18n.LANGUAGES) == ["en", "de"]
    assert i18n.LANGUAGES == {"en": "English", "de": "Deutsch"}
    # No setting at all, and a German system locale.
    assert i18n.resolve_language({}, {}) == "en"
    assert i18n.resolve_language(None, {"LANG": "de_CH.UTF-8", "LC_ALL": "de_CH"}) == "en"


@pytest.mark.parametrize("config, environ, expected", [
    ({"language": "de"}, {}, "de"),
    ({"language": "en"}, {}, "en"),
    ({"language": "de"}, {"PRINTLABEL_LANG": "en"}, "en"),   # the variable wins
    ({"language": "en"}, {"PRINTLABEL_LANG": "de"}, "de"),
    ({}, {"PRINTLABEL_LANG": "DE"}, "de"),
    ({}, {"PRINTLABEL_LANG": "de_CH"}, "de"),
    ({"language": "de"}, {"PRINTLABEL_LANG": "fr"}, "de"),   # unknown: next source
    ({"language": "fr"}, {}, "en"),
    ({"language": 7}, {"PRINTLABEL_LANG": ""}, "en"),
])
def test_language_comes_from_the_variable_then_the_config(config, environ, expected):
    assert i18n.resolve_language(config, environ) == expected


def test_tr_returns_the_english_text_by_default():
    assert i18n.get_language() == "en"
    assert i18n.tr("Print") == "Print"
    assert i18n.tr("Size {n} %", n=50) == "Size 50 %"


def test_tr_translates_and_fills_placeholders(german):
    assert i18n.get_language() == "de"
    assert i18n.tr("Print") == "Drucken"
    assert i18n.tr("Size {n} %", n=50) == "Grösse 50 %"
    assert i18n.tr("Save PNG…") == "Als PNG speichern…"


def test_a_text_without_german_entry_falls_back_to_english(german):
    assert i18n.tr("Not in the catalog {n}", n=3) == "Not in the catalog 3"


def test_an_unknown_language_means_english():
    try:
        assert i18n.set_language("fr") == "en"
        assert i18n.tr("Print") == "Print"
    finally:
        i18n.set_language("en")
