"""Tests for --barcode (Code 128) and the placement of merged images.

The expected symbol values were checked against python-barcode's Code 128
table and by decoding rendered labels with zxing-cpp. The decode test at the
end runs only where zxing-cpp is installed (pip install zxing-cpp).
"""
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]

from printlabel import code128, options
from printlabel import fonts as font_lookup
from printlabel import history as label_history
from printlabel import render
from printlabel.printer.profiles import PT_P300BT_MODEL, PT_P950NW_MODEL, geometry_from_model

try:
    ARIAL = font_lookup.resolve_font_path("arial.ttf")
except FileNotFoundError:
    ARIAL = None

needs_arial = pytest.mark.skipif(ARIAL is None, reason="arial.ttf not available")

MAC = "00:00:5e:00:53:2a"  # RFC 7042 documentation range


def run_printlabel(extra_args):
    cmd = [sys.executable, "-m", "printlabel"] + extra_args
    return subprocess.run(cmd, capture_output=True, text=True, cwd=str(ROOT))


def printable_band(geometry):
    """Image rows the printer can print, as printlabel places merged images."""
    top = int(round((geometry.image_height - geometry.printable_height) / 2))
    return top, top + geometry.printable_height


def test_patterns_are_well_formed():
    assert len(code128.PATTERNS) == 107
    for value, pattern in enumerate(code128.PATTERNS[:106]):
        widths = [int(c) for c in pattern]
        assert len(widths) == 6 and sum(widths) == 11, value
        assert sum(widths[0::2]) % 2 == 0, value  # bar modules are even
    stop = [int(c) for c in code128.PATTERNS[code128.STOP]]
    assert len(stop) == 7 and sum(stop) == 13


@pytest.mark.parametrize("data, values", [
    (MAC, [104, 16, 16, 26, 16, 16, 26, 21, 69, 26, 16, 16, 26, 21, 19, 26, 18, 65, 4, 106]),
    ("192.168.1.70", [104, 17, 25, 18, 14, 17, 22, 24, 14, 17, 14, 23, 16, 74, 106]),
    ("1234567890", [105, 12, 34, 56, 78, 90, 85, 106]),
    # An odd digit run at the end: its first digit stays in code set B.
    ("AB12345", [104, 33, 34, 17, 99, 23, 45, 7, 106]),
    # Digits only: a single pair is already shorter in code set C.
    ("35", [105, 35, 37, 106]),
])
def test_symbol_values(data, values):
    assert code128.symbol_values(data) == values


def test_modules_start_and_length():
    modules = code128.modules("AB")
    # Start B (211214), two data symbols, check symbol: 11 modules each; Stop: 13.
    assert modules.startswith("11010010000")
    assert len(modules) == 4 * 11 + 13
    assert modules.endswith("1100011101011")


@pytest.mark.parametrize("data, needle", [("", "at least one"), ("Grüezi", "'ü' (character 3)"), ("a\tb", "'\\t'")])
def test_rejects_what_code128_b_cannot_encode(data, needle):
    with pytest.raises(ValueError) as excinfo:
        code128.symbol_values(data)
    assert needle in str(excinfo.value)


@pytest.mark.parametrize("model, width, module_dots", [
    (PT_P300BT_MODEL, 12, 2),
    (PT_P300BT_MODEL, 6, 2),
    (PT_P950NW_MODEL, 24, 4),
])
def test_barcode_image_uses_whole_dots_per_module(model, width, module_dots):
    geometry = geometry_from_model(model, width)
    modules = code128.modules(MAC)
    img = render.generate_barcode_image(MAC, geometry)
    quiet = code128.QUIET_ZONE_MODULES * module_dots
    assert img.size == (2 * quiet + len(modules) * module_dots, geometry.printable_height)

    row = [0 if img.getpixel((x, 0)) < 128 else 1 for x in range(img.width)]
    assert set(row[:quiet]) == {1} and set(row[-quiet:]) == {1}
    # Every column matches its module exactly, so no bar was resampled.
    expected = [0 if m == "1" else 1 for m in modules for _ in range(module_dots)]
    assert row[quiet:-quiet] == expected
    # Bars run the full printable height.
    first_bar = quiet
    assert all(img.getpixel((first_bar, y)) < 128 for y in range(img.height))


@needs_arial
def test_barcode_alone_renders_and_stays_in_the_printable_area(tmp_path):
    out = tmp_path / "label.png"
    result = run_printlabel(
        ["--preview", "--save", str(out), "--font", ARIAL,
         "--model", "pt-p300bt", "--tape-width", "6", "--barcode", MAC])
    assert result.returncode == 0, result.stderr
    geometry = geometry_from_model(PT_P300BT_MODEL, 6)
    top, bottom = printable_band(geometry)
    with Image.open(out) as img:
        gray = img.convert("L")
        inked_rows = [y for y in range(gray.height)
                      if gray.crop((0, y, gray.width, y + 1)).getextrema()[0] < 128]
    assert inked_rows, "the barcode left no ink"
    assert top <= inked_rows[0] and inked_rows[-1] < bottom


@needs_arial
def test_barcode_error_names_the_option(tmp_path):
    result = run_printlabel(
        ["--preview", "--save", str(tmp_path / "x.png"), "--font", ARIAL, "--barcode", "Grüezi"])
    assert result.returncode == 2
    assert "--barcode" in result.stderr and "character 3" in result.stderr


def test_barcode_alone_is_accepted_without_text():
    _p, args = options.parse_args(["--preview", "--barcode", "AB-1"])
    assert args.barcode == "AB-1"
    assert args.text_to_print == []


def test_feed_does_not_inject_a_dummy_label_over_a_barcode():
    _p, args = options.parse_args(["--preview", "--feed", "--barcode", "AB-1"])
    assert args.text_to_print == []
    assert args.no_history is False


def test_history_keeps_the_barcode(tmp_path, monkeypatch):
    monkeypatch.setenv("PRINTLABEL_HISTORY", str(tmp_path / "history.jsonl"))
    parser = options.build_parser()
    args = parser.parse_args(["--barcode", MAC, "sw1"])
    args.fontname = "arial.ttf"
    label_history.append_history(args)
    entry = label_history.load_history()[-1]
    assert entry["settings"]["barcode"] == MAC
    assert f'barcode="{MAC}"' in label_history.describe_history_entry(entry)


def test_gui_counts_a_barcode_as_content():
    from printlabel.gui import preview as gui_preview

    assert gui_preview.has_render_content("", "", MAC, "")
    assert not gui_preview.has_render_content("", " ", "", "")


@needs_arial
@pytest.mark.parametrize("width", [6, 9, 12])
def test_merged_image_starts_at_the_printable_area(tmp_path, width):
    """The merge offset used to be a fixed 12 rows, right for 12 mm only."""
    source = tmp_path / "black.png"
    Image.new("RGB", (40, 40), "black").save(source)
    out = tmp_path / "label.png"
    result = run_printlabel(
        ["--preview", "--save", str(out), "--font", ARIAL,
         "--model", "pt-p300bt", "--tape-width", str(width), "--merge", str(source)])
    assert result.returncode == 0, result.stderr
    top, bottom = printable_band(geometry_from_model(PT_P300BT_MODEL, width))
    with Image.open(out) as img:
        column = [img.convert("L").getpixel((5, y)) < 128 for y in range(img.height)]
    inked = [y for y, black in enumerate(column) if black]
    assert inked == list(range(top, bottom))


@needs_arial
@pytest.mark.parametrize("model, width", [
    ("pt-p300bt", 6), ("pt-p300bt", 12), ("pt-p950nw", 24),
])
def test_rendered_barcode_decodes(tmp_path, model, width):
    zxingcpp = pytest.importorskip("zxingcpp")
    out = tmp_path / "label.png"
    result = run_printlabel(
        ["--preview", "--save", str(out), "--font", ARIAL,
         "--model", model, "--tape-width", str(width), "--barcode", MAC, "sw1"])
    assert result.returncode == 0, result.stderr
    code = PT_P300BT_MODEL if model == "pt-p300bt" else PT_P950NW_MODEL
    top, bottom = printable_band(geometry_from_model(code, width))
    with Image.open(out) as img:
        band = img.convert("L").crop((0, top, img.width, bottom))
    found = zxingcpp.read_barcodes(band, formats=zxingcpp.BarcodeFormat.Code128)
    assert [r.text for r in found] == [MAC]
