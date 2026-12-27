"""Nothing from the working folder is run, and label text is never taken for an option."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

import printlabel
from printlabel.gui import jobs
from printlabel.options import parse_args
from printlabel.render import load_merge_image

ROOT = Path(__file__).resolve().parents[1]
TEXTS = ["-Lager", "-5°C", "--feed", "--", "COM7", "Lager"]


@pytest.fixture
def hostile_folder(tmp_path):
    for name in ("serial", "printlabel", "tkinter", "PIL"):
        (tmp_path / f"{name}.py").write_text("print('HOSTILE'); raise SystemExit(7)\n")
    return tmp_path


def run_in(folder, command, **env):
    return subprocess.run(
        command, cwd=folder, capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=60, env={**os.environ, "PRINTLABEL_PYTHON": sys.executable, **env})


def test_the_window_starts_the_program_and_not_the_folder(hostile_folder):
    result = run_in(hostile_folder, jobs.cli_command() + ["--version"])
    assert result.returncode == 0, result.stdout + result.stderr
    assert printlabel.__version__ in result.stdout


@pytest.mark.skipif(sys.platform == "win32", reason="bash on Windows may be the one of WSL")
def test_the_shell_wrapper_starts_the_program_and_not_the_folder(hostile_folder):
    result = run_in(hostile_folder, ["bash", str(ROOT / "print-label.sh"), "--version"])
    assert printlabel.__version__ in result.stdout, result.stdout + result.stderr


@pytest.mark.skipif(sys.platform != "win32", reason="Windows PowerShell")
def test_the_powershell_wrapper_starts_the_program_and_not_the_folder(hostile_folder):
    result = run_in(hostile_folder, [
        "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
        "-File", str(ROOT / "print-label.ps1"), "-Version"])
    assert "HOSTILE" not in result.stdout
    assert f"printlabel {printlabel.__version__}" in result.stdout, result.stdout + result.stderr


@pytest.mark.skipif(sys.platform != "win32", reason="Windows searches the working folder")
def test_helper_programs_are_not_taken_from_the_folder(tmp_path):
    system = Path(os.environ["SystemRoot"], "System32", "whoami.exe")
    shutil.copy(system, tmp_path / "printlabel-helper.exe")
    code = ("import subprocess, printlabel\n"
            "try: subprocess.run(['printlabel-helper'], stdin=subprocess.DEVNULL, timeout=20)\n"
            "except FileNotFoundError: print('not found')\n")
    env = {k: v for k, v in os.environ.items() if k.lower() != "nodefaultcurrentdirectoryinexepath"}
    result = subprocess.run([sys.executable, "-P", "-c", code], cwd=tmp_path, env=env,
                            capture_output=True, text=True, timeout=60)
    assert result.stdout.strip() == "not found", result.stdout + result.stderr


@pytest.mark.parametrize("text", TEXTS)
@pytest.mark.parametrize("before", [
    ["--print", "--comport", "COM99", "--no-feed", "--copies", "2", "--font", "arial.ttf"],
    ["--comport", "COM99", "--no-feed", "--copies", "2", "--font", "arial.ttf"],
])
def test_text_after_two_hyphens_stays_text(before, text):
    _parser, args = parse_args(before + ["--", text])
    assert args.text_to_print == [text]
    assert (args.comport, args.copies, args.no_feed, args.feed) == ("COM99", 2, True, False)


def test_a_pdf_leaves_nothing_in_the_temp_folder():
    pytest.importorskip("pdf2image")
    if not shutil.which("pdftoppm"):
        pytest.skip("poppler is not installed")
    before = set(os.listdir(tempfile.gettempdir()))
    assert load_merge_image(ROOT / "resources" / "sample-icon.pdf", 1.0)
    new = set(os.listdir(tempfile.gettempdir())) - before
    assert not [name for name in new if "sample-icon" in name]
