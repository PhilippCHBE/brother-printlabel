"""Offline regression tests for printlabel.py.

All tests render without a printer. Run with: python -m pytest tests/
"""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]

from printlabel import options
from printlabel import config as config_file
from printlabel import discovery
from printlabel import fonts as font_lookup
from printlabel import history as label_history
from printlabel import richtext
from printlabel.printer.profiles import PT_P300BT_MODEL, PT_P950NW_MODEL, geometry_from_model

GEOMETRY_12MM = geometry_from_model(PT_P300BT_MODEL, 12)

try:
    ARIAL = font_lookup.resolve_font_path("arial.ttf")
except FileNotFoundError:
    ARIAL = None

needs_arial = pytest.mark.skipif(ARIAL is None, reason="arial.ttf not available")


def run_printlabel(extra_args, cwd=ROOT):
    cmd = [sys.executable, "-m", "printlabel"] + extra_args
    return subprocess.run(cmd, capture_output=True, text=True, cwd=str(cwd))


@needs_arial
def test_offline_preview_renders(tmp_path):
    out = tmp_path / "label.png"
    result = run_printlabel(
        ["--preview", "--save", str(out), "--font", ARIAL, "Test 123"]
    )
    assert result.returncode == 0, result.stderr
    assert out.exists()
    with Image.open(out) as img:
        assert img.height == GEOMETRY_12MM.image_height
        assert img.width > 0


@needs_arial
def test_none_port_renders_offline(tmp_path):
    """Regression: the legacy dummy port NONE must render offline instead of
    attempting (and failing) to open a serial port named "NONE"."""
    out = tmp_path / "label.png"
    result = run_printlabel(
        ["--save", str(out), "--no-print", "--font-scale", "50",
         "NONE", ARIAL, "test"]
    )
    assert result.returncode == 0, result.stderr
    assert out.exists()
    assert "Cannot open serial port" not in result.stderr


@needs_arial
def test_render_is_deterministic(tmp_path):
    digests = []
    for name in ("a.png", "b.png"):
        out = tmp_path / name
        result = run_printlabel(
            ["--preview", "--save", str(out), "--font", ARIAL, "Determinism 42"]
        )
        assert result.returncode == 0, result.stderr
        digests.append(hashlib.sha256(out.read_bytes()).hexdigest())
    assert digests[0] == digests[1]


@needs_arial
def test_fixed_length_pads_label(tmp_path):
    out = tmp_path / "label.png"
    result = run_printlabel(
        ["--preview", "--save", str(out), "--font", ARIAL,
         "--fixed-length", "50", "Hi"]
    )
    assert result.returncode == 0, result.stderr
    with Image.open(out) as img:
        expected = int(round(50 / GEOMETRY_12MM.feed_dot_mm))
        assert img.width >= expected


@needs_arial
@pytest.mark.parametrize("flags, placed", [([], "left"), (["--align", "center"], "center"),
                                           (["--align", "right"], "right")])
def test_fixed_length_places_the_text(tmp_path, flags, placed):
    out = tmp_path / "label.png"
    result = run_printlabel(
        ["--preview", "--save", str(out), "--font", ARIAL,
         "--fixed-length", "50", *flags, "Hi"]
    )
    assert result.returncode == 0, result.stderr
    with Image.open(out) as img:
        left, _, right, _ = img.convert("L").point(lambda p: 255 if p < 128 else 0).getbbox()
        margin_left, margin_right = left, img.width - right
    if placed == "center":
        assert abs(margin_left - margin_right) <= 2
    elif placed == "right":
        assert margin_right < margin_left / 4
    else:
        assert margin_left < margin_right / 4


@needs_arial
@pytest.mark.parametrize("align", ["left", "center", "right"])
def test_align_places_the_shorter_line(tmp_path, align):
    out = tmp_path / "label.png"
    result = run_printlabel(["--preview", "--save", str(out), "--font", ARIAL,
                             "--align", align, r"WWWWWWWWWW\ni"])
    assert result.returncode == 0, result.stderr
    with Image.open(out) as img:
        ink = img.convert("L").point(lambda p: 255 if p < 128 else 0)
        left, top, right, bottom = ink.getbbox()
        # The lower half holds only the short second line.
        low_left, _, low_right, _ = ink.crop((0, (top + bottom) // 2 + 4, img.width, bottom)).getbbox()
    gap_left, gap_right = low_left - left, right - low_right
    if align == "left":
        assert gap_left <= 3 < gap_right
    elif align == "right":
        assert gap_right <= 3 < gap_left
    else:
        assert abs(gap_left - gap_right) <= 4


@needs_arial
def test_multiline_preview_renders(tmp_path):
    out = tmp_path / "label.png"
    result = run_printlabel(
        ["--preview", "--save", str(out), "--font", ARIAL, r"Line1\nLine2\nLine3"]
    )
    assert result.returncode == 0, result.stderr
    assert out.exists()


def test_missing_text_is_rejected():
    result = run_printlabel([])
    assert result.returncode != 0
    assert "TEXT_TO_PRINT is required" in result.stderr


def test_empty_preview_is_rejected():
    result = run_printlabel(["--preview"])
    assert result.returncode != 0
    assert "the label is empty" in result.stderr


def test_split_text_emoji_plain_text():
    assert richtext.split_text_emoji("abc") == [("abc", False)]


def test_split_text_emoji_mixed_segments():
    assert richtext.split_text_emoji("Kaffee ☕ OK") == [
        ("Kaffee ", False),
        ("☕", True),
        (" OK", False),
    ]


def test_split_text_emoji_flag_pair_stays_one_segment():
    # Regional indicators D + E (German flag) are emoji, not text.
    flag = "\U0001F1E9\U0001F1EA"
    assert richtext.split_text_emoji(f"DE {flag}") == [
        ("DE ", False),
        (flag, True),
    ]


def test_split_text_emoji_variation_selector_joins_cluster():
    # ⚡ + VS16 must stay in one emoji segment, not split mid-cluster.
    text = "A⚡️B"
    assert richtext.split_text_emoji(text) == [
        ("A", False),
        ("⚡️", True),
        ("B", False),
    ]


def test_split_text_emoji_zwj_sequence_stays_together():
    # Man + ZWJ + laptop (technologist) must remain a single segment.
    seq = "\U0001F468‍\U0001F4BB"
    assert richtext.split_text_emoji(seq) == [(seq, True)]


def test_decode_escapes_rejects_invalid_unicode_code_points():
    for value in (r"\U00110000", r"\U0000D800"):
        with pytest.raises(ValueError, match="valid Unicode code point"):
            richtext.decode_escapes(value)


@needs_arial
def test_invalid_unicode_escape_is_a_clean_cli_error():
    result = run_printlabel([
        "--preview", "--unicode", "--font", ARIAL, r"\U00110000",
    ])
    assert result.returncode != 0
    assert "Invalid Unicode escape" in result.stderr
    assert "Traceback" not in result.stderr


def test_windows_bluetooth_mac_lookup_returns_clean_list():
    import re

    macs = discovery.windows_bluetooth_printer_macs()
    assert isinstance(macs, list)
    for mac in macs:
        assert re.fullmatch(r"[0-9A-F]{12}", mac)


def test_history_append_and_load(tmp_path, monkeypatch):
    monkeypatch.setenv("PRINTLABEL_HISTORY", str(tmp_path / "history.jsonl"))
    parser = options.build_parser()
    args = parser.parse_args(["--font-scale", "50", "--tape-width", "12", "Label A"])
    args.text_to_print = ["Label A"]
    args.fontname = "arial.ttf"
    args.ignore_media_error = True
    label_history.append_history(args)
    args.text_to_print = ["Label B"]
    label_history.append_history(args)

    entries = label_history.load_history()
    assert len(entries) == 2
    assert entries[-1]["settings"]["text_to_print"] == ["Label B"]
    assert entries[-1]["settings"]["font_scale"] == 50
    assert entries[-1]["settings"]["ignore_media_error"] is True
    assert "timestamp" in entries[-1]
    assert "Label B" in label_history.describe_history_entry(entries[-1])


def test_history_is_capped(tmp_path, monkeypatch):
    monkeypatch.setenv("PRINTLABEL_HISTORY", str(tmp_path / "history.jsonl"))
    parser = options.build_parser()
    args = parser.parse_args(["x"])
    args.text_to_print = ["x"]
    args.fontname = "arial.ttf"
    for _ in range(label_history.HISTORY_MAX_ENTRIES + 5):
        label_history.append_history(args)
    assert len(label_history.load_history()) == label_history.HISTORY_MAX_ENTRIES


@needs_arial
def test_history_cli_list_and_reprint_preview(tmp_path):
    import json as json_mod

    history_file = tmp_path / "history.jsonl"
    entry = {
        "timestamp": "2026-07-19 12:00:00",
        "settings": {
            "text_to_print": ["Historic"],
            "fontname": ARIAL,
            "font_scale": 50,
            "tape_width": 12,
        },
    }
    history_file.write_text(json_mod.dumps(entry) + "\n", encoding="utf-8")
    env = dict(os.environ, PRINTLABEL_HISTORY=str(history_file))

    result = subprocess.run(
        [sys.executable, "-m", "printlabel", "--history"],
        capture_output=True, text=True, cwd=str(ROOT), env=env,
    )
    assert result.returncode == 0
    assert "Historic" in result.stdout

    out = tmp_path / "reprint.png"
    result = subprocess.run(
        [sys.executable, "-m", "printlabel",
         "--reprint", "1", "--preview", "--save", str(out)],
        capture_output=True, text=True, cwd=str(ROOT), env=env,
    )
    assert result.returncode == 0, result.stderr
    assert out.exists()
    assert "Reprinting label from 2026-07-19" in result.stdout


def test_history_zero_is_rejected(tmp_path):
    """Regression: entries[-0:] returned every entry under a "Last 0" header."""
    history = tmp_path / "history.jsonl"
    history.write_text(json.dumps({"timestamp": "t", "settings": {}}) + "\n",
                       encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "printlabel", "--history", "0"],
        capture_output=True, text=True, cwd=str(ROOT),
        env=dict(os.environ, PRINTLABEL_HISTORY=str(history)),
    )
    assert result.returncode != 0
    assert "at least 1" in result.stderr
    assert label_history.load_history(limit=0) == []


def test_reprint_empty_history(tmp_path):
    env = dict(os.environ, PRINTLABEL_HISTORY=str(tmp_path / "empty.jsonl"))
    result = subprocess.run(
        [sys.executable, "-m", "printlabel", "--reprint", "1"],
        capture_output=True, text=True, cwd=str(ROOT), env=env,
    )
    assert result.returncode != 0
    assert "No print history" in result.stderr


def test_reprint_out_of_range(tmp_path):
    """A non-empty history with a too-large index must fail cleanly."""
    history = tmp_path / "history.jsonl"
    history.write_text(
        json.dumps({"timestamp": "2026-07-19T10:00:00", "text": ["one"]}) + "\n",
        encoding="utf-8",
    )
    env = dict(os.environ, PRINTLABEL_HISTORY=str(history))
    result = subprocess.run(
        [sys.executable, "-m", "printlabel", "--reprint", "5"],
        capture_output=True, text=True, cwd=str(ROOT), env=env,
    )
    assert result.returncode != 0
    assert "No print history" not in result.stderr


@needs_arial
def test_gui_render_preview_image():
    """The GUI preview helper renders in-process without touching Tk."""
    from printlabel.gui import preview as gui_preview

    img, info = gui_preview.render_preview_image(
        ["--font", ARIAL, "--font-scale", "50", "--tape-width", "12", "GUI"]
    )
    assert img is not None and img.width > 0
    assert "cm" in info


@needs_arial
def test_gui_render_preview_image_reports_errors():
    # An invalid option value must be returned as an error message, not
    # raise SystemExit. (A bogus font name is not portable as an error
    # trigger: on Linux fc-match resolves any pattern to a fallback font.)
    from printlabel.gui import preview as gui_preview

    img, info = gui_preview.render_preview_image(
        ["--font-scale", "not-a-number", "x"]
    )
    assert img is None
    assert "font-scale" in info


@needs_arial
def test_gui_helpers_allow_image_only_and_delete_one_duplicate(tmp_path):
    pytest.importorskip("tkinter")
    from printlabel.gui import history_panel as gui_history, preview as gui_preview

    source = tmp_path / "image.png"
    Image.new("RGB", (20, 20), "black").save(source)
    assert gui_preview.has_render_content("", "", str(source))
    image, info = gui_preview.render_preview_image([
        "--font", ARIAL, "--model", "pt-p300bt", "--tape-width", "12",
        "--merge", str(source),
    ])
    assert image is not None and image.width > 0, info

    first = {"timestamp": "same", "settings": {"text_to_print": ["x"]}}
    second = {"timestamp": "same", "settings": {"text_to_print": ["x"]}}
    remaining = gui_history.remove_history_entry([first, second], second)
    assert len(remaining) == 1
    assert remaining[0] is first


@pytest.mark.parametrize("setting, argv, expected", [
    ({"align": "right"}, [], "right"),
    ({"center_text": True}, [], "center"),      # the setting before 2.0.0
    ({"align": "right"}, ["--align", "left"], "left"),
    ({}, [], "left"),
])
def test_align_is_applied_from_config(tmp_path, setting, argv, expected):
    config = tmp_path / "config.json"
    config.write_text(json.dumps(setting), encoding="utf-8")
    _parser, args = options.parse_args([
        "--preview", "--config", str(config), *argv, r"wide\nnarrow",
    ])
    assert args.align == expected


def test_font_scale_zero_is_rejected():
    """0 used to mean "no scaling"; negatives crashed inside truetype()."""
    for value in ("0", "-20"):
        result = run_printlabel(["--preview", "--font-scale", value, "x"])
        assert result.returncode != 0, value
        assert "--font-scale must be greater than 0" in result.stderr


@needs_arial
def test_text_length_smaller_than_the_margins_is_rejected(tmp_path):
    """Regression: this divided by zero (or a negative) inside the stretch."""
    result = run_printlabel(
        ["--preview", "--save", str(tmp_path / "x.png"), "--font", ARIAL,
         "--text-length", "2", "--h-padding", "40", "Squeeze"])
    assert result.returncode != 0
    assert "leaves no room for text" in result.stderr


def test_image_taller_than_the_print_head_is_rejected(tmp_path):
    """Pillow clipped the negative paste box silently, losing both outer edges
    of an over-wide image instead of saying so."""
    source = tmp_path / "tall.png"
    Image.new("1", (40, 200), 1).save(source)  # 200 dots across the head
    result = run_printlabel(
        ["--preview", "--save", str(tmp_path / "x.png"), "-i", str(source)])
    assert result.returncode != 0
    assert "print head has only" in result.stderr


def test_bold_sibling_is_found_by_windows_naming(tmp_path):
    """calibri.ttf -> calibrib.ttf, comic.ttf -> comicbd.ttf."""
    for name in ("calibri.ttf", "calibrib.ttf", "comic.ttf", "comicbd.ttf"):
        (tmp_path / name).write_bytes(b"stub")
    assert Path(font_lookup.bold_sibling_path(
        str(tmp_path / "calibri.ttf"))).name == "calibrib.ttf"
    assert Path(font_lookup.bold_sibling_path(
        str(tmp_path / "comic.ttf"))).name == "comicbd.ttf"


def test_bold_sibling_is_found_by_regular_suffix(tmp_path):
    for name in ("NotoSans-Regular.ttf", "NotoSans-Bold.ttf"):
        (tmp_path / name).write_bytes(b"stub")
    assert Path(font_lookup.bold_sibling_path(
        str(tmp_path / "NotoSans-Regular.ttf"))).name == "NotoSans-Bold.ttf"


def test_bold_sibling_absent_returns_none(tmp_path):
    """A family without a bold face must report none, so the caller can fall
    back to synthetic bold instead of silently reusing the regular face."""
    (tmp_path / "impact.ttf").write_bytes(b"stub")
    assert font_lookup.bold_sibling_path(str(tmp_path / "impact.ttf")) is None


@needs_arial
def test_bold_lookup_never_returns_the_regular_face():
    """Regression: without fc-match (Windows) the directory search ignored the
    style and returned the regular file, so **bold** rendered as plain text."""
    regular = font_lookup.resolve_font_path("arial.ttf")
    bold = font_lookup.resolve_font_path("arial.ttf", style="Bold")
    if bold is None:
        pytest.skip("no bold face installed for Arial")
    assert Path(bold) != Path(regular)


def test_bold_alias_answered_with_the_regular_face_is_ignored(tmp_path, monkeypatch):
    """Regression: fc-match answers every name, so on Linux the Windows alias
    "arialbd.ttf" resolved to the regular fallback face (DejaVuSans.ttf) and
    was returned as the bold one. Simulated here so Windows catches it too."""
    regular = tmp_path / "Fallback.ttf"
    bold = tmp_path / "Fallback-Bold.ttf"
    for path in (regular, bold):
        path.write_bytes(b"stub")
    monkeypatch.setattr(font_lookup, "resolve_font_path",
                        lambda fontname, style=None: str(regular))
    font_lookup.resolve_bold_font_path.cache_clear()
    try:
        assert Path(font_lookup.resolve_bold_font_path("arial.ttf")) == bold
    finally:
        font_lookup.resolve_bold_font_path.cache_clear()


@needs_arial
def test_bold_markup_prints_heavier_than_plain(tmp_path):
    """The user-visible property, whichever way bold is produced."""
    inks = {}
    for label, text in (("plain", "Bold"), ("bold", "**Bold**")):
        out = tmp_path / f"{label}.png"
        result = run_printlabel(
            ["--preview", "--save", str(out), "--font", ARIAL,
             "--fixed-font-size", "40", text])
        assert result.returncode == 0, result.stderr
        with Image.open(out) as img:
            inks[label] = sum(1 for px in img.convert("L").getdata() if px < 128)
    assert inks["bold"] > inks["plain"] * 1.05, inks


@needs_arial
def test_model_selects_the_printer_geometry(tmp_path):
    """--model must drive the offline geometry, not just the tape choices."""
    out = tmp_path / "p950.png"
    result = run_printlabel(
        ["--preview", "--save", str(out), "--font", ARIAL,
         "--model", "pt-p950nw", "--tape-width", "24", "Wide"]
    )
    assert result.returncode == 0, result.stderr
    expected = geometry_from_model(PT_P950NW_MODEL, 24)
    with Image.open(out) as img:
        assert img.height == expected.image_height
        assert img.height > GEOMETRY_12MM.image_height


@needs_arial
def test_reprint_restores_the_model_geometry(tmp_path):
    """Regression: --model is applied in parse_args, before --reprint restores
    the stored settings, so the model has to be recomputed afterwards."""
    history = tmp_path / "history.jsonl"
    history.write_text(json.dumps({
        "timestamp": "2026-08-13 10:00:00",
        "settings": {
            "text_to_print": ["Wide"], "fontname": ARIAL, "font_scale": 50,
            "model": "pt-p950nw", "tape_width": 24,
        },
    }) + "\n", encoding="utf-8")
    out = tmp_path / "reprint.png"
    result = subprocess.run(
        [sys.executable, "-m", "printlabel", "--reprint", "1",
         "--preview", "--save", str(out)],
        capture_output=True, text=True, cwd=str(ROOT),
        env=dict(os.environ, PRINTLABEL_HISTORY=str(history)),
    )
    assert result.returncode == 0, result.stderr
    expected = geometry_from_model(PT_P950NW_MODEL, 24)
    with Image.open(out) as img:
        assert img.height == expected.image_height


def test_model_rejects_a_tape_it_cannot_take():
    result = run_printlabel(
        ["--preview", "--model", "pt-p300bt", "--tape-width", "24", "x"])
    assert result.returncode != 0
    assert "does not support 24mm tape" in result.stderr


def test_unknown_model_is_rejected():
    result = run_printlabel(["--preview", "--model", "ql-800", "x"])
    assert result.returncode != 0
    assert "--model" in result.stderr


def test_status_json_is_the_only_thing_on_stdout():
    """The GUI parses stdout, so progress and retries must go to stderr."""
    result = run_printlabel(
        ["--status", "--json", "--host", "127.0.0.1", "--port", "9101"])
    assert result.returncode == 1
    payload = json.loads(result.stdout.strip())
    assert payload["online"] is False
    assert payload["target"] == "127.0.0.1"
    assert payload["error"]


@needs_arial
def test_qr_option_renders(tmp_path):
    pytest.importorskip("qrcode")
    out = tmp_path / "label.png"
    result = run_printlabel(
        ["--preview", "--save", str(out), "--font", ARIAL,
         "--qr", "https://example.com", "QR"]
    )
    assert result.returncode == 0, result.stderr
    plain = tmp_path / "plain.png"
    plain_result = run_printlabel(
        ["--preview", "--save", str(plain), "--font", ARIAL, "QR"]
    )
    assert plain_result.returncode == 0, plain_result.stderr
    with Image.open(out) as img, Image.open(plain) as plain_img:
        # The QR block adds roughly a square of the printable height.
        delta = img.width - plain_img.width
        assert delta >= GEOMETRY_12MM.printable_height
        # And it must contain ink, not be a blank spacer.
        qr_region = img.convert("L").crop((0, 0, delta, img.height))
        assert qr_region.getextrema()[0] < 128


@pytest.mark.parametrize("extra", [
    ["--qr", "https://example.com"],
    ["--merge", "MERGE_IMAGE"],
])
def test_feed_does_not_inject_a_dummy_label_over_content(tmp_path, extra):
    """--feed only adds its throwaway dot when there is nothing to render.

    Injecting it into a QR-only or merge-only job lengthens the label, forces
    font_scale to 1 and drops the print from the history.
    """
    image = tmp_path / "merge.png"
    Image.new("1", (40, 40), 1).save(image)
    extra = [str(image) if a == "MERGE_IMAGE" else a for a in extra]
    _p, args = options.parse_args(["--preview", "--feed"] + extra)
    assert args.text_to_print == []
    assert args.font_scale is None
    assert args.no_history is False


def test_feed_alone_still_prints_a_dummy_label():
    _p, args = options.parse_args(["--preview", "--feed"])
    assert args.text_to_print == ["."]
    assert args.no_history is True


def test_merge_alone_is_accepted_without_text(tmp_path):
    image = tmp_path / "merge.png"
    Image.new("1", (40, 40), 1).save(image)
    _p, args = options.parse_args(["--preview", "--merge", str(image)])
    assert args.merge == [str(image)]


def test_written_config_reproduces_the_builtin_geometry(tmp_path):
    """Rounding the dot pitches on the way out changes the 9mm canvas."""
    from printlabel.printer import profiles

    widths = (4, 6, 9, 12)
    before = {w: geometry_from_model(PT_P300BT_MODEL, w) for w in widths}
    target = config_file.write_default_config(tmp_path / "config.json")
    written = json.loads(target.read_text(encoding="utf-8"))
    try:
        profiles.refresh_models(written)
        after = {w: geometry_from_model(PT_P300BT_MODEL, w) for w in widths}
    finally:
        profiles.reset_models()
    assert after == before


def test_history_written_before_the_renaming_is_still_read(tmp_path, monkeypatch):
    from printlabel import history
    path = tmp_path / "history.jsonl"
    path.write_text('{"timestamp": "2026-01-01 10:00:00", "settings": '
                    '{"fixed_width": 50, "text_size": 40, "nocomp": true, "center_text": true}}\n', encoding="utf-8")
    monkeypatch.setenv("PRINTLABEL_HISTORY", str(path))
    (entry,) = history.load_history()
    assert entry["settings"] == {"fixed_length": 50, "text_length": 40, "no_compression": True,
                                 "align": "center"}
