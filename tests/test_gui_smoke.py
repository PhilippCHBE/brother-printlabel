"""The window must come up with all its parts, and find the CLI it runs jobs with."""
import subprocess
import sys

import pytest

tk = pytest.importorskip("tkinter")

from printlabel import __version__  # noqa: E402
from printlabel.gui import app, jobs  # noqa: E402


@pytest.fixture(scope="module")
def window():
    # One window per process, like the program: a second Tk in the same process
    # sometimes fails on Windows with "Can't find a usable tk.tcl".
    with pytest.MonkeyPatch.context() as patch:
        # The status strip would query a real printer in the background.
        patch.setattr(app.LabelApp, "refresh_status", lambda self, _event=None: None)
        # On Linux without a bound printer the window opens with a warning,
        # which unfolds the log; the tests start from the folded window.
        patch.setattr(app.discovery, "bluetooth_setup_hint", lambda: None)
        try:
            label_app = app.LabelApp()
        except tk.TclError as e:
            if sys.platform == "win32":
                raise
            pytest.skip(f"no display: {e}")
        yield label_app
        label_app.destroy()


def test_window_builds_and_applies_every_theme(window):
    window.update()
    for theme in app.THEMES:
        window.apply_theme(theme)
    window.update()
    assert __version__ in window.window_title()


def test_window_is_never_smaller_than_its_controls(window):
    def fits():
        window.update()
        needed = window.winfo_reqheight()
        if window.minsize()[1] < needed:
            return False
        # A screen lower than the window (the CI runner's is 768 pixels) caps
        # its height, whatever the minimum size says.
        return (window.winfo_height() >= needed
                or window.winfo_screenheight() < needed + 120)

    for theme in app.THEMES:
        window.apply_theme(theme)
        assert fits()
    window.apply_theme("light")
    # Pinned at its smallest size, it has to grow with what unfolds.
    window.geometry("{}x{}".format(*window.minsize()))
    window.log("Printer offline: no reason given")
    assert fits()
    window.device_box.toggle()
    assert fits()
    window.device_box.toggle()
    window.log_visible.set(False)
    window.toggle_log()
    assert fits()


def test_a_problem_unfolds_the_log_and_reaches_the_status_line(window):
    assert not window.log_visible.get()
    window.log("=== Check printer ===")
    assert not window.log_visible.get()
    window.log("Printer offline: no reason given")
    assert window.log_visible.get()
    assert window.last_message_var.get() == "Printer offline: no reason given"
    window.log_visible.set(False)
    window.toggle_log()


@pytest.mark.parametrize("size, expected", [
    ((100, 30), (400, 120)),      # small label: whole-number zoom, capped at 4
    ((300, 88), (600, 176)),      # 12 mm tape: doubled
    ((500, 100), (500, 100)),     # fits as it is
    ((2000, 88), (720, 31)),      # long label: reduced to the panel width
    ((400, 456), (157, 180)),     # 36 mm tape: reduced to the panel height
])
def test_preview_is_scaled_to_the_panel(size, expected):
    from PIL import Image

    image, _note = app.fit_preview(Image.new("RGB", size))
    assert image.size == expected
    assert image.width <= app.PREVIEW_MAX_WIDTH
    assert image.height <= app.PREVIEW_MAX_HEIGHT


def test_window_has_the_methods_of_all_its_parts(window):
    for name in ("apply_theme", "run_cli", "do_print", "show_history", "update_preview"):
        assert callable(getattr(window, name))


def test_the_installed_windows_build_runs_the_exe_next_to_the_window(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "printlabel-gui.exe"))
    assert jobs.cli_command() == [str(tmp_path / "printlabel.exe")]


def test_jobs_run_the_cli_of_this_package():
    result = subprocess.run(jobs.CLI_COMMAND + ["--version"], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert __version__ in result.stdout
