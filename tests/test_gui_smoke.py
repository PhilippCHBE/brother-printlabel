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


def test_window_has_the_methods_of_all_its_parts(window):
    for name in ("apply_theme", "run_cli", "do_print", "show_history", "update_preview"):
        assert callable(getattr(window, name))


def test_jobs_run_the_cli_of_this_package():
    result = subprocess.run(jobs.CLI_COMMAND + ["--version"], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert __version__ in result.stdout
