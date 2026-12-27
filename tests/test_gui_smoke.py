"""The window must come up with all its parts, and find the CLI it runs jobs with."""
import subprocess
import sys

import pytest

tk = pytest.importorskip("tkinter")

from printlabel import __version__  # noqa: E402
from printlabel.gui import app, i18n, jobs, layout, pairing  # noqa: E402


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
        # The same goes for Windows without a paired printer (the CI runner).
        patch.setattr(app.discovery, "windows_pairing_state", lambda: ("ready", "COM3"))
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


def test_a_low_screen_shrinks_the_log_and_the_preview(window, monkeypatch):
    window.apply_theme("dark")
    window.device_box.toggle()
    window.show_log()
    window.update()
    try:
        monkeypatch.setattr(window, "_screen_limit", lambda: 10_000)
        window.update_minsize()
        full = window.winfo_reqheight()
        assert int(window.log_box.cget("height")) == layout.LOG_LINES

        monkeypatch.setattr(window, "_screen_limit", lambda: full - 20)
        window.update_minsize()
        assert window.winfo_reqheight() <= full - 20
        assert int(window.preview_panel.cget("height")) == layout.PREVIEW_PANEL_HEIGHT

        monkeypatch.setattr(window, "_screen_limit", lambda: full - 130)
        window.update_minsize()
        assert window.winfo_reqheight() <= full - 130
        panel = int(window.preview_panel.cget("height"))
        assert panel < layout.PREVIEW_PANEL_HEIGHT
        assert window._preview_max_height < panel

        monkeypatch.setattr(window, "_screen_limit", lambda: 10_000)
        window.update_minsize()
        assert window.winfo_reqheight() == full
        assert window._preview_max_height == app.PREVIEW_MAX_HEIGHT
    finally:
        monkeypatch.undo()
        window.device_box.toggle()
        window.log_visible.set(False)
        window.toggle_log()
        window.apply_theme("light")


def test_a_shrunken_log_shows_its_newest_line(window, monkeypatch):
    window.log("\n".join(f"line {n}" for n in range(1, 13)))
    window.show_log()
    window.update()
    try:
        monkeypatch.setattr(window, "_screen_limit",
                            lambda full=window.winfo_reqheight(): full - 40)
        window.log_visible.set(False)
        window.toggle_log()
        window.update()
        window.log_visible.set(True)
        window.toggle_log()
        window.update()
        assert int(window.log_box.cget("height")) < layout.LOG_LINES
        assert window.log_box.dlineinfo("end-2l")  # None when out of sight
        window.show_log_start()
        monkeypatch.undo()
        window.update_minsize()
        window.update()
        assert window.log_box.dlineinfo("1.0")
    finally:
        monkeypatch.undo()
        window.log_visible.set(False)
        window.toggle_log()


def test_moving_the_window_up_starts_from_the_place_of_its_frame(window, monkeypatch):
    # On X11 winfo_x() and winfo_y() give the inside, geometry() the frame.
    window.update()
    moves = []

    def geometry(new=None):
        if new is None:
            return "800x700+60+40"
        moves.append(new)

    monkeypatch.setattr(window, "geometry", geometry)
    monkeypatch.setattr(window, "winfo_viewable", lambda: True)
    monkeypatch.setattr(window, "winfo_x", lambda: 65)
    monkeypatch.setattr(window, "winfo_y", lambda: 103)
    monkeypatch.setattr(window, "winfo_height", lambda: 700)
    monkeypatch.setattr(window, "winfo_reqheight", lambda: 700)
    monkeypatch.setattr(window, "_screen_limit", lambda: 750)
    window._keep_on_screen()
    assert moves == []  # it fits, although the inside starts at 103
    monkeypatch.setattr(window, "_screen_limit", lambda: 730)
    window._keep_on_screen()
    assert moves == ["+60+30"]


def test_the_pairing_help_follows_the_state_of_the_printer(window, monkeypatch):
    state = ["unpaired", None]
    monkeypatch.setattr(app.discovery, "windows_pairing_state", lambda: tuple(state))
    monkeypatch.setattr(pairing, "POLL_MS", 20)
    window.link_var.set("serial")
    window.port_var.set("auto")
    try:
        window.update_pairing_hint(announce=True)
        assert window.pair_button.winfo_manager() == "pack"
        assert window.log_visible.get()
        window.port_var.set("COM9")   # the user named a port: no nagging
        window.update_pairing_hint()
        assert window.pair_button.winfo_manager() == ""
        window.port_var.set("auto")
        window.update_pairing_hint()

        window.show_pairing()
        dialog = window._pairing_window
        window.show_pairing()
        assert window._pairing_window is dialog

        def texts():
            return " ".join(str(child.cget("text")) for child in dialog.winfo_children()
                            if child.winfo_class() == "TLabel")

        assert "Waiting for the printer" in texts()
        state[:] = ["ready", "COM7"]
        dialog.after(100, lambda: window.setvar("paired", "1"))
        window.wait_variable("paired")
        assert "COM7" in texts()
        assert window.pair_button.winfo_manager() == ""
        dialog.destroy()
        assert window._pairing_window is None
    finally:
        if window._pairing_window is not None:
            window._pairing_window.destroy()
        window.log_visible.set(False)
        window.toggle_log()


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


def test_a_print_job_ends_with_the_text(window, monkeypatch):
    from printlabel.options import parse_args

    jobs_run = []
    monkeypatch.setattr(window, "run_cli", lambda argv, *_a, **_k: jobs_run.append(argv))
    monkeypatch.setattr(window, "get_text", lambda: "-5°C")
    monkeypatch.setattr(window, "connection_argv", lambda: ["--comport", "COM99"])
    copies = window.copies_var.get()
    window.copies_var.set(2)
    try:
        window.do_print()
    finally:
        window.copies_var.set(copies)
    _parser, args = parse_args(jobs_run[0])
    assert args.text_to_print == ["-5°C"]
    assert (args.comport, args.copies) == ("COM99", 2)
    assert args.feed != args.no_feed


def test_jobs_run_the_cli_of_this_package():
    result = subprocess.run(jobs.CLI_COMMAND + ["--version"], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert __version__ in result.stdout


# ── Language ──────────────────────────────────────────────────────────────
# These reuse the one window (see the fixture) and hand it back in English.
def _fits(window):
    """As in test_window_is_never_smaller_than_its_controls."""
    window.update()
    needed = window.winfo_reqheight()
    if window.minsize()[1] < needed or window.minsize()[0] < window.winfo_reqwidth():
        return False
    return (window.winfo_height() >= needed
            or window.winfo_screenheight() < needed + 120)


def _menu_labels(menu):
    labels = []
    for index in range(menu.index("end") + 1):
        if menu.type(index) not in ("separator", "tearoff"):
            labels.append(menu.entrycget(index, "label"))
    return labels


def test_window_feeds_the_label_out_by_default(window):
    assert window.feed_var.get()


def test_window_starts_in_english(window):
    assert i18n.get_language() == "en"
    assert window.print_button.cget("text") == "Print"
    assert window.collect_config()["language"] == "en"


def test_window_builds_in_german_and_fits_its_controls(window):
    try:
        assert window.change_language("de")
        assert i18n.get_language() == "de"
        assert window.print_button.cget("text") == "Drucken"
        assert window.check_button.cget("text") == "Drucker prüfen"
        assert "Etikettendrucker" in window.title()
        assert _menu_labels(window._menubar) == ["Datei", "Drucker", "Ansicht", "Hilfe"]
        assert window.collect_config()["language"] == "de"
        for theme in app.THEMES:
            window.apply_theme(theme)
            assert _fits(window)
        window.apply_theme("light")
        window.geometry("{}x{}".format(*window.minsize()))
        window.show_log()
        assert _fits(window)
        window.device_box.toggle()
        assert _fits(window)
        window.device_box.toggle()
        window.log_visible.set(False)
        window.toggle_log()
        assert _fits(window)
    finally:
        window.change_language("en")
    assert window.print_button.cget("text") == "Print"
    assert _menu_labels(window._menubar) == ["File", "Printer", "View", "Help"]
    assert _fits(window)


def test_german_mnemonics_are_unique_within_each_menu(window):
    def mnemonics(menu):
        letters = []
        for index in range(menu.index("end") + 1):
            if menu.type(index) in ("separator", "tearoff"):
                continue
            position = int(menu.entrycget(index, "underline"))
            if position >= 0:
                letters.append(menu.entrycget(index, "label")[position].lower())
        return letters

    try:
        window.change_language("de")
        bar = window._menubar
        menus = [bar] + [
            window.nametowidget(bar.entrycget(index, "menu"))
            for index in range(bar.index("end") + 1)
            if bar.type(index) == "cascade"]
        for menu in menus:
            letters = mnemonics(menu)
            assert len(letters) == len(set(letters)), letters
    finally:
        window.change_language("en")


def test_switching_the_language_keeps_what_was_entered(window):
    log_before = window.log_box.get("1.0", "end")
    try:
        window.text_box.delete("1.0", "end")
        window.text_box.insert("1.0", "Käse\n**Brot**")
        window.qr_var.set("https://example.org")
        window.copies_var.set(3)
        window.log("Printer offline: no reason given")
        expanded = not window.device_box.expanded
        window.device_box.toggle()

        assert window.change_language("de")
        assert window.text_box.get("1.0", "end-1c") == "Käse\n**Brot**"
        assert window.get_text() == "Käse\\n**Brot**"
        assert window.qr_var.get() == "https://example.org"
        assert window.copies_var.get() == 3
        assert window.device_box.expanded == expanded
        assert window.log_visible.get()
        assert window.log_box.winfo_manager() == "pack"
        # The log keeps its lines, in the language they were written in,
        # and their colours.
        assert window.log_box.get("1.0", "end").endswith(
            "Printer offline: no reason given\n\n")
        last = window.log_box.index("end-2l linestart")
        assert "warn" in window.log_box.tag_names(last)
        # The new text box still feeds the preview and the bold shortcut.
        window.text_box.tag_add("sel", "1.0", "1.4")
        window.wrap_bold()
        assert window.text_box.get("1.0", "1.end") == "**Käse**"

        assert window.change_language("en")
        assert window.text_box.get("1.0", "end-1c") == "**Käse**\n**Brot**"
        assert window.device_box.expanded == expanded
    finally:
        window.change_language("en")
        window.text_box.delete("1.0", "end")
        window.qr_var.set("")
        window.copies_var.set(1)
        if window.device_box.expanded:
            window.device_box.toggle()
        window.log_visible.set(False)
        window.toggle_log()
    assert window.log_box.get("1.0", "end").startswith(log_before.rstrip("\n"))


def test_a_status_reply_is_shown_again_in_the_new_language(window):
    status = {"online": True, "ready": True, "model": "PT-P300BT", "tape_width": 12,
              "tape_type": "Laminated", "tape_fgcolor": "Black",
              "tape_bgcolor": "White", "power": "Battery full", "errors": []}
    window.tape_var.set(12)
    window._status = status
    try:
        window.show_status(status)
        assert window.ind_printer.value.cget("text") == "PT-P300BT ready"
        assert window.ind_power.value.cget("text") == "Battery full"
        window.change_language("de")
        assert window.ind_printer.value.cget("text") == "PT-P300BT bereit"
        assert window.ind_tape.value.cget("text") == "12 mm Laminated (Black auf White)"
        assert window.ind_power.value.cget("text") == "Batterie voll"
    finally:
        window._status = None
        window.change_language("en")
        for indicator in (window.ind_printer, window.ind_tape, window.ind_power):
            indicator.set("unknown", "—")


def test_the_language_cannot_change_under_a_running_job(window):
    window._busy = True
    try:
        assert not window.change_language("de")
        assert i18n.get_language() == "en"
        assert window.language_var.get() == "en"
        assert window.print_button.cget("text") == "Print"
    finally:
        window._busy = False
        window.change_language("en")


def test_problems_are_marked_in_german_too(window):
    """The log colours lines by English keywords, so the window tags its own."""
    try:
        window.change_language("de")
        window.log_visible.set(False)
        window.toggle_log()
        window.show_status({"online": False, "error": "port busy"}, announce=True)
        assert window.log_visible.get()
        assert window.last_message_var.get() == "Drucker offline: port busy"
        last = window.log_box.index("end-2l linestart")
        assert "warn" in window.log_box.tag_names(last)
    finally:
        window._status = None
        window.change_language("en")
        for indicator in (window.ind_printer, window.ind_tape, window.ind_power):
            indicator.set("unknown", "—")
        window.log_visible.set(False)
        window.toggle_log()
