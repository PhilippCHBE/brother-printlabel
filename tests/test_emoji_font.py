"""The emoji font installed with the program is found by its bare name."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

from printlabel import fonts
from printlabel.config import write_default_config


@pytest.mark.parametrize("name", [
    "NotoEmoji-Regular.ttf",                      # the starter config
    "/no/longer/there/NotoEmoji-Regular.ttf",     # an old history entry
])
def test_the_bundled_font_stands_in(name):
    assert fonts.resolve_emoji_font_path(name) == str(fonts.BUNDLED_EMOJI_FONT)


def test_another_existing_font_is_kept(tmp_path):
    other = tmp_path / "NotoEmoji-Regular.ttf"
    other.write_bytes(b"")
    assert fonts.resolve_emoji_font_path(str(other)) == str(other)


def test_emoji_print_the_same_with_the_starter_config(tmp_path):
    def run(*argv):
        subprocess.run([sys.executable, "-m", "printlabel", *argv], cwd=tmp_path,
                       check=True, capture_output=True)

    def render(config, name):
        run("--config", config, "--font", "arial.ttf", "--font-scale", "50",
            "--preview", "-S", name, "\U0001f389")
        with Image.open(tmp_path / name) as image:
            return image.convert("L").tobytes()

    run("--write-config", "starter.json")
    assert json.loads((tmp_path / "starter.json").read_text(encoding="utf-8"))["emoji_font"]
    assert render("starter.json", "starter.png") == render("absent.json", "plain.png")


def test_emoji_in_redirected_output_do_not_stop_the_program(tmp_path):
    # Windows writes redirected output in the ANSI code page, which has no emoji.
    history = tmp_path / "history.jsonl"
    history.write_text(json.dumps({"timestamp": "2026-12-27 12:00:00", "settings": {
        "text_to_print": ["Hi \U0001f389 \u00e4"], "fontname": "arial.ttf"}}) + "\n", encoding="utf-8")
    env = dict(os.environ, PYTHONIOENCODING="cp1252", PYTHONUTF8="0",
               PRINTLABEL_HISTORY=str(history))

    def run(*argv):
        result = subprocess.run([sys.executable, "-m", "printlabel", *argv], cwd=tmp_path,
                                env=env, capture_output=True)
        assert result.returncode == 0, result.stderr
        return result.stdout.decode("cp1252")

    assert "Hi ? \u00e4" in run("--history")
    name = "party \U0001f389.png"
    run("--font", "arial.ttf", "--preview", "-S", name, "x")
    assert (tmp_path / name).exists()


def test_starter_and_example_config_feed_the_label_out(tmp_path):
    starter = write_default_config(tmp_path / "starter.json")
    example = Path(__file__).parent.parent / "printlabel.config.example.json"
    for path in (starter, example):
        assert json.loads(path.read_text(encoding="utf-8"))["no_feed"] is False
