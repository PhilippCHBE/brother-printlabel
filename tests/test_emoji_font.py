"""The emoji font installed with the program is found by its bare name."""
import json
import subprocess
import sys

import pytest
from PIL import Image

from printlabel import fonts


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
