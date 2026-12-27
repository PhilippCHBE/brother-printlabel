"""Tkinter GUI for printlabel.py (Brother PT-P300BT / PT-P950NW).

The live preview renders in-process through render.render_text_label(),
so it is instant and pixel-identical to the print. Printing, feeding, and
status queries run printlabel.py as a subprocess in a background thread,
reusing the CLI's connection handling and retry logic unchanged.

The status strip is fed by `printlabel.py --status --json`, so the GUI never
has to scrape human-readable output.

Usage: printlabel-gui
"""
import json
import os
import queue
import sys
import threading
import tkinter as tk
from tkinter import filedialog, ttk

from PIL import Image, ImageDraw, ImageTk

from .. import __version__
from .. import config as config_file
from .. import discovery
from ..printer import profiles
from ..printer.profiles import default_link, model_code_from_name, supported_tape_widths
from . import i18n
from .history_panel import HistoryMixin
from .i18n import tr
from .jobs import JobsMixin
from .layout import LayoutMixin
from .pairing import PairingMixin
from .preview import filter_cli_output, has_render_content, render_preview_image
from .theme import THEMES, tape_rgb

ALIGNMENTS = ("left", "center", "right")

PREVIEW_MAX_WIDTH = 720
# The preview panel has a fixed height, so the form below it stays put.
PREVIEW_MAX_HEIGHT = 180
PREVIEW_DEBOUNCE_MS = 250  # rendering is off-thread now, so react sooner


class LabelApp(LayoutMixin, JobsMixin, HistoryMixin, PairingMixin, tk.Tk):
    def __init__(self):
        super().__init__()
        self._preview_photo = None
        self._preview_job = None
        self._busy = False
        self._proc = None
        self._result_queue = queue.Queue()
        self._preview_queue = queue.Queue()
        self._preview_generation = 0
        self._finish_cb = None
        self._flash_job = None
        self._status = None
        self._pairing_window = None
        self._preview_max_height = PREVIEW_MAX_HEIGHT

        # Prefill from the shared config file (same one the CLI reads).
        config_error = None
        try:
            config = config_file.load_config()
        except Exception as e:
            config, config_error = {}, str(e)
        # Save back to the same file the CLI reads, so the two cannot diverge.
        self._config_path = config_file.config_source()

        # English unless the config or PRINTLABEL_LANG says otherwise. The
        # stored choice is kept apart from the language in use, so a window
        # started with PRINTLABEL_LANG does not write that override back.
        self._stored_language = i18n.normalize(config.get("language"))
        self.language_var = tk.StringVar(
            value=i18n.set_language(i18n.resolve_language(config)))

        # Printer models the config adds or overrides, before any list is built.
        try:
            profiles.refresh_models(config)
        except ValueError as e:
            config_error = tr('Invalid "printers" section: {error}', error=e)
            profiles.reset_models()
        self._config_error = config_error
        # If the user config is invalid, keep the GUI functional with built-in
        # defaults by pointing previews and child processes at a unique path
        # that does not exist. The original file remains untouched for repair.
        self._fallback_config_argv = []
        if config_error:
            disabled = self._config_path.with_name(
                f".printlabel-disabled-{os.getpid()}-{id(self)}.json")
            self._fallback_config_argv = ["--config", str(disabled)]
        self.model_labels = [label for _k, _c, label, _l in profiles.model_choices()]
        self.model_key_by_label = {label: key
                                   for key, _c, label, _l in profiles.model_choices()}

        model_key = profiles.normalize_key(config.get("model") or "pt-p300bt")
        model_label_value = next(
            (label for key, _c, label, _l in profiles.model_choices()
             if key == model_key),
            self.model_labels[0],
        )
        self.model_var = tk.StringVar(value=model_label_value)
        widths = self.model_widths()
        tape = config.get("tape_width", 12)

        self.font_var = tk.StringVar(value=config.get("font") or "Calibri")
        # The slider works in whole percent; round a fractional config value
        # instead of truncating it (67.8 -> 68, not 67).
        self.scale_var = tk.IntVar(value=round(float(config.get("font_scale") or 50)))
        self.tape_var = tk.IntVar(value=tape if tape in widths else widths[0])
        self.repeat_var = tk.IntVar(value=int(config.get("repeat") or 1))
        self.copies_var = tk.IntVar(value=int(config.get("copies") or 1))
        self.qr_var = tk.StringVar()
        self.barcode_var = tk.StringVar()
        self.feed_var = tk.BooleanVar(value=not config.get("no_feed", False))
        self.thirdparty_var = tk.BooleanVar(
            value=bool(config.get("ignore_media_error")))
        self.port_var = tk.StringVar(value=config.get("serial_port") or "auto")
        self.host_var = tk.StringVar(value=config.get("host") or "")
        self.tcp_port_var = tk.StringVar(value=str(config.get("tcp_port") or 9100))
        self.link_var = tk.StringVar(
            value="network" if config.get("host") else default_link(self.model_code())
        )
        self.info_var = tk.StringVar()
        self.busy_var = tk.StringVar(value="")
        self.flash_var = tk.StringVar(value="")
        self.theme_var = tk.StringVar(
            value=config.get("theme") if config.get("theme") in THEMES else "light")
        align = config.get("align")
        if align not in ALIGNMENTS:
            # "center_text" is the setting before 2.0.0, which could only centre.
            align = "center" if config.get("center_text") else "left"
        self.align_var = tk.StringVar(value=align)
        self.fixed_length_var = tk.StringVar(
            # "fixed_width" is the name the setting had before 2.0.0.
            value=str(config.get("fixed_length") or config.get("fixed_width") or ""))
        self.merge_var = tk.StringVar()
        self._device_expanded = bool(config.get("device_expanded", False))
        self._muted_labels = []
        self._menus = []
        self._menu_defaults = {}
        self.last_message_var = tk.StringVar(value="")
        self.size_label_var = tk.StringVar(value="")
        self._flash_style = "Ok.TLabel"
        self._native_theme = ttk.Style(self).theme_use()

        self.title(self.window_title())
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self._build_widgets()
        self._build_menu()
        self._bind_shortcuts()
        self.on_link_change()
        self.apply_theme()

        # Traces are set here, once: the widgets are built again when the
        # language changes, the variables are not.
        for var in (self.font_var, self.scale_var, self.tape_var,
                    self.repeat_var, self.qr_var, self.barcode_var,
                    self.fixed_length_var, self.merge_var, self.align_var):
            var.trace_add("write", lambda *_: self.schedule_preview())
        self.scale_var.trace_add("write", lambda *_: self.update_size_label())
        for var in (self.model_var, self.port_var, self.host_var,
                    self.tcp_port_var, self.link_var):
            var.trace_add("write", lambda *_: self.update_device_summary())
        self.model_var.trace_add("write", lambda *_: self.on_model_change())
        if self._config_error:
            self.log(tr("Config problem — using defaults: {error}",
                        error=self._config_error))
        port = self.port_var.get().strip().lower()
        if self.link_var.get() != "network" and (
                port in ("", "auto") or port.startswith("/dev/rfcomm")):
            hint = discovery.bluetooth_setup_hint()
            if hint:
                self.log(hint, tag="warn")
                # The steps are longer than the log panel: show their start.
                self.show_log_start()
        self.update_pairing_hint(announce=True)
        self.schedule_preview()
        self._poll_results()

    # ── Model helpers ─────────────────────────────────────────────────────
    def model_key(self):
        return self.model_key_by_label.get(self.model_var.get(), "pt-p300bt")

    def model_code(self):
        return model_code_from_name(self.model_key())

    def model_widths(self):
        return supported_tape_widths(self.model_code()) or (12,)

    def window_title(self):
        return (tr("{model} Label Printer", model=self.model_var.get())
                + f"  (printlabel {__version__})")

    # ── Language ──────────────────────────────────────────────────────────
    def change_language(self, code=None):
        """Switch the window to another language at once.

        Without a code the choice comes from the Language menu. Returns
        whether the window now shows that language.
        """
        code = i18n.normalize(code or self.language_var.get())
        if code is None:
            self.language_var.set(i18n.get_language())
            return False
        if code != i18n.get_language() and self._busy:
            # The running job holds on to the buttons and the progress bar.
            self.language_var.set(i18n.get_language())
            self.log(tr("Busy — change the language once the current "
                        "operation has finished."))
            return False
        self._stored_language = code
        self.language_var.set(code)
        if code != i18n.get_language():
            i18n.set_language(code)
            self._rebuild_widgets()
        return True

    def _rebuild_widgets(self):
        """Build the window again in the current language.

        What the user entered lives in Tk variables, which survive. The label
        text, the log and the folded sections live in the widgets and are
        carried over here.
        """
        text = self.text_box.get("1.0", "end-1c")
        cursor = self.text_box.index("insert")
        last_line = int(self.log_box.index("end-1c").split(".")[0])
        log_lines = [(self.log_box.get(f"{line}.0", f"{line}.end"),
                      self.log_box.tag_names(f"{line}.0"))
                     for line in range(1, last_line)]
        log_visible = self.log_visible.get()
        self._device_expanded = self.device_box.expanded
        if self._preview_job is not None:
            self.after_cancel(self._preview_job)
            self._preview_job = None

        if self._pairing_window is not None:
            self._pairing_window.destroy()
        self._outer.destroy()
        self._menubar.destroy()
        # These lists name widgets that are gone now.
        self._muted_labels = []
        self._menus = []
        self._menu_defaults = {}
        self._build_widgets()
        self._build_menu()
        self._bind_shortcuts()
        self.title(self.window_title())

        self.text_box.insert("1.0", text)
        self.text_box.mark_set("insert", cursor)
        self.text_box.edit_reset()
        self.log_box.configure(state="normal")
        for line, tags in log_lines:
            self.log_box.insert("end", line + "\n", tags)
        self.show_log_end()
        self.log_box.configure(state="disabled")
        if log_visible:
            self.log_visible.set(True)
            self.toggle_log()
        self.on_link_change()
        self.update_pairing_hint()
        if self._status is not None:
            self.show_status(self._status)
        self.apply_theme()
        self.text_box.focus_set()


    def clear_log(self):
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")


    # ── Helpers ───────────────────────────────────────────────────────────
    def log(self, message, tag=None):
        """Append to the log. A tag colours the whole message; without one
        each line is coloured by what it says."""
        forced = tag
        problem = False
        last = ""
        self.log_box.configure(state="normal")
        for line in filter_cli_output(message).splitlines() or [""]:
            lower = line.lower()
            if forced is not None:
                tag = forced
            elif ("error:" in lower or "traceback" in lower
                    or "refusing" in lower or "failed" in lower):
                tag = "error"
            elif (lower.startswith("warning") or lower.startswith("** ")
                    or "offline" in lower):
                tag = "warn"
            elif line.startswith("=>") or line.startswith("==="):
                tag = "step"
            else:
                tag = ""
            self.log_box.insert("end", line.rstrip() + "\n", tag)
            problem = problem or tag in ("error", "warn")
            if line.strip() and tag != "step":
                last = line.strip()
        self.show_log_end()
        self.log_box.configure(state="disabled")
        if last:
            # The status line under the buttons repeats the newest message.
            self.last_message_var.set(last if len(last) <= 90 else last[:89] + "…")
        if problem:
            # Problems need their details, so they unfold the log.
            self.show_log()

    def get_text(self):
        """Text box content with real newlines encoded as literal \\n."""
        text = self.text_box.get("1.0", "end").rstrip("\n")
        return text.replace("\n", "\\n")

    def browse_merge(self):
        path = filedialog.askopenfilename(
            title=tr("Image to place before the text"),
            filetypes=[(tr("Images"), "*.png *.jpg *.jpeg *.bmp *.gif *.pdf"),
                       (tr("All files"), "*.*")],
        )
        if path:
            self.merge_var.set(path)

    def wrap_bold(self, _event=None):
        """Wrap the selected label text in ** ** (or insert an empty pair)."""
        try:
            start, end = self.text_box.index("sel.first"), self.text_box.index("sel.last")
            selected = self.text_box.get(start, end)
            self.text_box.delete(start, end)
            self.text_box.insert(start, f"**{selected}**")
        except tk.TclError:  # nothing selected
            self.text_box.insert("insert", "****")
            self.text_box.mark_set("insert", "insert-2c")
        self.schedule_preview()
        return "break"

    def browse_font(self):
        path = filedialog.askopenfilename(
            title=tr("Choose a font file"),
            filetypes=[(tr("Fonts"), "*.ttf *.otf *.ttc"),
                       (tr("All files"), "*.*")],
        )
        if path:
            self.font_var.set(path)

    @staticmethod
    def _int_var(var, fallback):
        """Spinbox/Combobox content can be non-numeric while being typed."""
        try:
            return var.get()
        except tk.TclError:
            return fallback

    def on_model_change(self):
        widths = self.model_widths()
        self.tape_box.configure(values=widths)
        if self._int_var(self.tape_var, 0) not in widths:
            self.tape_var.set(12 if 12 in widths else widths[0])
        self.title(self.window_title())
        if not self.host_var.get():
            self.link_var.set(default_link(self.model_code()))
            self.on_link_change()
        self.schedule_preview()

    def update_device_summary(self):
        """Keep the collapsed Device header informative."""
        if self.link_var.get() == "network":
            host = self.host_var.get().strip() or tr("no IP address")
            target = f"{host}:{self.tcp_port_var.get().strip() or '9100'}"
        else:
            target = self.port_var.get().strip() or "auto"
        self.device_box.set_summary(f"{self.model_var.get()} · {target}")

    def on_link_change(self):
        network = self.link_var.get() == "network"
        for widget in (self.host_entry, self.tcp_entry):
            widget.configure(state="normal" if network else "disabled")
        for widget in (self.port_box, self.rescan_button):
            widget.configure(state="disabled" if network else "normal")
        self.update_pairing_hint()

    def rescan_ports(self, quiet=False):
        try:
            ports = discovery.list_serial_printers()
        except Exception as e:
            if not quiet:
                self.log(tr("Could not list serial ports: {error}", error=e))
            return
        values = ["auto"] + [p["device"] for p in ports]
        self.port_box.configure(values=values)
        if not quiet:
            self.update_pairing_hint()
            named = ", ".join(
                f"{p['device']} ({p['description']})" for p in ports) or tr("none")
            self.log(tr("Serial ports: {ports}", ports=named))

    def connection_argv(self):
        if self.link_var.get() == "network":
            host = self.host_var.get().strip()
            if not host:
                return None
            argv = ["--host", host]
            tcp = self.tcp_port_var.get().strip()
            if tcp and tcp != "9100":
                argv += ["--port", tcp]
            return argv
        port = self.port_var.get().strip()
        return [] if not port or port.lower() == "auto" else ["--comport", port]

    def build_render_argv(self):
        """Rendering arguments shared by preview, save, and print.

        They end with the label text, so nothing may be added after them.
        """
        text = self.get_text()
        repeat = max(1, self._int_var(self.repeat_var, 1))
        argv = list(self._fallback_config_argv) + [
            "--font", self.font_var.get() or "calibri.ttf",
            "--font-scale", str(self._int_var(self.scale_var, 50)),
            "--model", self.model_key(),
            "--tape-width", str(self._int_var(self.tape_var, 12)),
        ]
        if self.qr_var.get():
            argv += ["--qr", self.qr_var.get()]
        if self.barcode_var.get():
            argv += ["--barcode", self.barcode_var.get()]
        if self.merge_var.get().strip():
            argv += ["--merge", self.merge_var.get().strip()]
        if self.align_var.get() != "left":
            argv += ["--align", self.align_var.get()]
        fixed_length = self.fixed_length_var.get().strip()
        if fixed_length:
            argv += ["--fixed-length", fixed_length]
        if repeat > 1 and text:
            argv += ["--repeat", str(repeat)]
        if text:
            # After "--" a text such as "-5°C" is not taken for an option.
            argv += ["--", text]
        return argv

    # ── Preview ───────────────────────────────────────────────────────────
    def schedule_preview(self):
        if self._preview_job is not None:
            self.after_cancel(self._preview_job)
        self._preview_job = self.after(PREVIEW_DEBOUNCE_MS, self.update_preview)

    def update_preview(self):
        """Kick off a render in the background; the UI stays responsive.

        Reading the widgets has to happen here on the main thread; only the
        render itself is handed to a worker.
        """
        self._preview_job = None
        if not has_render_content(
                self.get_text(), self.qr_var.get(), self.barcode_var.get(),
                self.merge_var.get()):
            self.preview_label.configure(image="", text=tr("(enter label text)"))
            self.info_var.set("")
            return
        argv = self.build_render_argv()
        self._preview_generation += 1
        generation = self._preview_generation

        def worker():
            try:
                image, info = render_preview_image(argv)
            except Exception as e:  # never let a render kill the thread
                image, info = None, str(e)
            self._preview_queue.put((generation, image, info))

        threading.Thread(target=worker, daemon=True).start()

    def apply_preview(self, image, info):
        if image is None or image.width == 0:
            self.preview_label.configure(image="", text=tr("(preview unavailable)"))
            self.info_var.set(info)
            return
        image, tape_colour = self.tint_for_tape(image)
        if tape_colour is not None:
            # The colour name is the one the printer status carries.
            info += " · " + tr("{colour} tape",
                               colour=self._status.get("tape_bgcolor"))
        image, zoom_note = fit_preview(image, max_height=self._preview_max_height)
        info += zoom_note
        if tape_colour is not None:
            # Hint the tape edge so the preview reads as a strip of tape.
            edge = tuple(max(0, channel - 45) for channel in tape_colour)
            ImageDraw.Draw(image).rectangle(
                [0, 0, image.width - 1, image.height - 1], outline=edge)
        self._preview_photo = ImageTk.PhotoImage(image)
        self.preview_label.configure(image=self._preview_photo, text="")
        self.info_var.set(info)

    def tint_for_tape(self, image):
        """Recolour the preview in the loaded cassette's colours.

        Returns (image, background_rgb) — background_rgb is None when the tape
        is unknown, so the preview stays honest black-on-white instead of
        inventing a colour.
        """
        status = self._status or {}
        background = status.get("tape_bgcolor")
        if not status.get("online") or not background or background == "None":
            return image, None
        bg = tape_rgb(background, (255, 255, 255))
        fg = tape_rgb(status.get("tape_fgcolor"), (0, 0, 0))
        if bg == fg:  # nothing would be readable
            return image, None
        ink = image.convert("L").point(lambda v: 255 if v < 128 else 0).convert("1")
        tinted = Image.new("RGB", image.size, bg)
        tinted.paste(Image.new("RGB", image.size, fg), mask=ink)
        return tinted, bg


    # ── Settings persistence ──────────────────────────────────────────────
    def collect_config(self):
        return {
            "font": self.font_var.get() or "calibri.ttf",
            "font_scale": self._int_var(self.scale_var, 50),
            "model": self.model_key(),
            "tape_width": self._int_var(self.tape_var, 12),
            "serial_port": self.port_var.get().strip() or "auto",
            "host": self.host_var.get().strip() or None,
            "tcp_port": int(self.tcp_port_var.get().strip() or 9100),
            "ignore_media_error": bool(self.thirdparty_var.get()),
            "device_expanded": bool(self.device_box.expanded),
            "theme": self.theme_var.get(),
            "language": self._stored_language or i18n.DEFAULT_LANGUAGE,
            "align": self.align_var.get(),
            "fixed_length": (int(self.fixed_length_var.get().strip())
                            if self.fixed_length_var.get().strip().isdigit() else None),
            "no_feed": not self.feed_var.get(),
            "copies": self._int_var(self.copies_var, 1),
            "repeat": self._int_var(self.repeat_var, 1),
        }

    def save_settings(self):
        config = {}
        if self._config_path.exists():
            config = json.loads(self._config_path.read_text(encoding="utf-8"))
            if not isinstance(config, dict):
                config = {}
        config.update(self.collect_config())
        self._config_path.write_text(
            json.dumps(config, indent=2) + "\n", encoding="utf-8")

    def on_close(self):
        """Persist settings to the shared config file on exit."""
        try:
            self.save_settings()
        except Exception as e:
            print(f"Warning: could not save settings: {e}")
        self.destroy()


def fit_preview(image, max_width=PREVIEW_MAX_WIDTH, max_height=PREVIEW_MAX_HEIGHT):
    """Scale a label to the preview panel. Returns (image, note for the info line).

    Small labels are enlarged by a whole factor, which keeps the printer dots
    crisp; labels larger than the panel are reduced to fit.
    """
    ratio = min(max_width / max(image.width, 1), max_height / max(image.height, 1))
    if ratio >= 2:
        zoom = min(4, int(ratio))
        image = image.resize((image.width * zoom, image.height * zoom),
                             Image.Resampling.NEAREST)
        return image, " · " + tr("{zoom}× zoom", zoom=zoom)
    if ratio < 1:
        size = (max(1, int(image.width * ratio)), max(1, int(image.height * ratio)))
        return image.resize(size), " · " + tr("{percent} zoom",
                                              percent=f"{ratio:.0%}")
    return image, ""


def enable_hidpi():
    """Ask Windows for per-monitor DPI awareness so the preview stays sharp."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        # System-aware (1), not per-monitor: Tk does not act on WM_DPICHANGED,
        # so under per-monitor awareness the window keeps the first monitor's
        # scale after being dragged to a differently scaled one. System
        # awareness lets Windows stretch it instead — blurry, but the right
        # size.
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def main():
    enable_hidpi()
    app = LabelApp()
    app.mainloop()


if __name__ == "__main__":
    main()
