"""Building the window: widgets, menu, theme and shortcuts."""
import tkinter as tk
from tkinter import scrolledtext, ttk

from .. import fonts as font_lookup
from .theme import THEMES
from .widgets import CollapsibleFrame, Indicator, Tooltip


def available_fonts():
    """Friendly font names that actually resolve on this machine.

    The alias table is Windows-centric; on Linux/macOS most of it does not
    exist, and offering fonts that cannot be loaded is worse than a short list.
    """
    names = []
    for name in sorted({n.title() for n in font_lookup.WINDOWS_FONT_ALIASES},
                       key=str.lower):
        try:
            font_lookup.resolve_font_path(name)
        except Exception:
            continue
        names.append(name)
    return names


FRIENDLY_FONTS = available_fonts()


class LayoutMixin:
    """Part of LabelApp; see app.py."""

    # ── Theme ─────────────────────────────────────────────────────────────
    def apply_theme(self, name=None):
        """Repaint the window in the light or dark palette."""
        if name is not None:
            self.theme_var.set(name)
        dark = self.theme_var.get() == "dark"
        palette = THEMES["dark"] if dark else THEMES["light"]
        style = ttk.Style(self)
        # The native Windows/macOS themes ignore colour options, so dark mode
        # needs "clam"; light mode keeps the platform look.
        try:
            style.theme_use("clam" if dark else self._native_theme)
        except tk.TclError:
            pass
        if dark:
            self.configure(background=palette["bg"])
            style.configure(".", background=palette["bg"],
                            foreground=palette["fg"],
                            fieldbackground=palette["field"])
            for widget in ("TFrame", "TLabelframe", "TLabel", "TCheckbutton",
                           "TRadiobutton", "TLabelframe.Label"):
                style.configure(widget, background=palette["bg"],
                                foreground=palette["fg"])
            style.configure("TButton", background=palette["field"],
                            foreground=palette["fg"])
            style.map("TButton",
                      background=[("active", palette["select"])],
                      foreground=[("disabled", palette["muted"])])
            for widget in ("TEntry", "TCombobox", "TSpinbox"):
                style.configure(widget, fieldbackground=palette["field"],
                                foreground=palette["field_fg"],
                                insertcolor=palette["fg"],
                                background=palette["field"],
                                arrowcolor=palette["fg"])
            # A readonly combobox (tape width, model) has its own state colours;
            # without these it paints as an empty grey box.
            style.map("TCombobox",
                      fieldbackground=[("readonly", palette["field"])],
                      background=[("readonly", palette["field"])],
                      foreground=[("readonly", palette["field_fg"])],
                      selectbackground=[("readonly", palette["field"])],
                      selectforeground=[("readonly", palette["field_fg"])])
            style.map("TSpinbox",
                      fieldbackground=[("readonly", palette["field"])],
                      foreground=[("readonly", palette["field_fg"])])
            # The dropdown list is a classic tk Listbox, styled via options.
            self.option_add("*TCombobox*Listbox.background", palette["field"])
            self.option_add("*TCombobox*Listbox.foreground", palette["field_fg"])
            self.option_add("*TCombobox*Listbox.selectBackground",
                            palette["select"])
            self.option_add("*TCombobox*Listbox.selectForeground",
                            palette["fg"])
        else:
            self.configure(background=palette["bg"])
        style.configure("Muted.TLabel", background=palette["bg"],
                        foreground=palette["muted"])
        style.configure("Busy.TLabel", background=palette["bg"],
                        foreground=palette["accent"])
        style.configure("Preview.TLabel", background=palette["field"])
        style.configure("Ok.TLabel", background=palette["bg"],
                        foreground=palette["ok"])
        style.configure("Fail.TLabel", background=palette["bg"],
                        foreground=palette["error"])
        style.configure("Horizontal.TProgressbar",
                        background=palette["accent"], troughcolor=palette["field"])

        for text_widget in (self.text_box, self.log_box):
            text_widget.configure(background=palette["field"],
                                  foreground=palette["field_fg"],
                                  insertbackground=palette["fg"],
                                  selectbackground=palette["select"])
        self.log_box.tag_configure("error", foreground=palette["error"])
        self.log_box.tag_configure("warn", foreground=palette["warn"])
        self.log_box.tag_configure("step", foreground=palette["step"])
        for indicator in (self.ind_printer, self.ind_tape, self.ind_power):
            indicator.canvas.configure(background=palette["bg"])
            indicator.redraw()
        for label in self._muted_labels:
            label.configure(style="Muted.TLabel")
        self.preview_label.configure(style="Preview.TLabel")
        self.schedule_preview()

    # ── Layout ────────────────────────────────────────────────────────────
    def _build_widgets(self):
        pad = {"padx": 6, "pady": 3}
        outer = ttk.Frame(self)
        outer.pack(fill="both", expand=True, padx=8, pady=6)

        # ── Status strip ──────────────────────────────────────────────────
        strip = ttk.Frame(outer, relief="groove", padding=6)
        strip.pack(fill="x", pady=(0, 6))
        self.ind_printer = Indicator(strip, "Printer")
        self.ind_printer.pack(side="left", padx=(0, 14))
        self.ind_tape = Indicator(strip, "Tape")
        self.ind_tape.pack(side="left", padx=(0, 14))
        self.ind_power = Indicator(strip, "Power")
        self.ind_power.pack(side="left", padx=(0, 14))
        self.check_button = ttk.Button(strip, text="Check printer",
                                       command=self.refresh_status)
        self.check_button.pack(side="right")

        # ── Label ─────────────────────────────────────────────────────────
        box = ttk.LabelFrame(outer, text="Label", padding=4)
        box.pack(fill="x", pady=3)
        box.columnconfigure(1, weight=1)
        ttk.Label(box, text="Text:").grid(row=0, column=0, sticky="nw", **pad)
        self.text_box = tk.Text(box, width=52, height=3, undo=True)
        self.text_box.grid(row=0, column=1, columnspan=3, sticky="ew", **pad)
        self.text_box.bind("<KeyRelease>", lambda _e: self.schedule_preview())
        self.text_box.bind("<<Paste>>", lambda _e: self.after(1, self.schedule_preview))
        hint = ttk.Label(box, text="**bold** (Ctrl+B)  ·  Enter = new line  ·  "
                                   "emoji supported")
        hint.grid(row=1, column=1, sticky="w", padx=6)
        self._muted_labels.append(hint)
        ttk.Label(box, text="QR code:").grid(row=2, column=0, sticky="w", **pad)
        ttk.Entry(box, textvariable=self.qr_var).grid(
            row=2, column=1, columnspan=3, sticky="ew", **pad)
        ttk.Label(box, text="Barcode:").grid(row=3, column=0, sticky="w", **pad)
        barcode_entry = ttk.Entry(box, textvariable=self.barcode_var)
        barcode_entry.grid(row=3, column=1, columnspan=3, sticky="ew", **pad)
        Tooltip(barcode_entry, "Code 128 barcode, placed after the QR code and before\n"
                               "the text. ASCII letters, digits, spaces and punctuation;\n"
                               "repeat the value as label text to make it readable.")
        ttk.Label(box, text="Image:").grid(row=4, column=0, sticky="w", **pad)
        ttk.Entry(box, textvariable=self.merge_var).grid(
            row=4, column=1, columnspan=2, sticky="ew", **pad)
        ttk.Button(box, text="Browse…", command=self.browse_merge).grid(
            row=4, column=3, sticky="w", **pad)

        # ── Style: font + scale on one line, model + tape on the next ────
        box = ttk.LabelFrame(outer, text="Style", padding=4)
        box.pack(fill="x", pady=3)
        box.columnconfigure(4, weight=1)
        ttk.Label(box, text="Font:").grid(row=0, column=0, sticky="w", **pad)
        ttk.Combobox(box, textvariable=self.font_var, values=FRIENDLY_FONTS,
                     width=22).grid(row=0, column=1, sticky="w", **pad)
        ttk.Button(box, text="Browse…", command=self.browse_font).grid(
            row=0, column=2, sticky="w", **pad)
        ttk.Label(box, text="Scale %:").grid(row=0, column=3, sticky="e", **pad)
        ttk.Scale(box, from_=10, to=100, variable=self.scale_var,
                  command=lambda v: self.scale_var.set(round(float(v)))).grid(
            row=0, column=4, sticky="ew", **pad)
        ttk.Label(box, textvariable=self.scale_var, width=4).grid(
            row=0, column=5, sticky="w", **pad)

        # The model sets the tape widths on offer, so the two sit side by
        # side here rather than the model hiding in the folded Device box.
        ttk.Label(box, text="Model:").grid(row=1, column=0, sticky="w", **pad)
        model_box = ttk.Combobox(box, textvariable=self.model_var,
                                 values=self.model_labels, width=14,
                                 state="readonly")
        model_box.grid(row=1, column=1, sticky="w", **pad)
        Tooltip(model_box, "Printer model. Sets the tape widths on offer, the\n"
                           "preview geometry and the default connection type.")
        ttk.Label(box, text="Tape (mm):").grid(row=1, column=2, sticky="e", **pad)
        self.tape_box = ttk.Combobox(box, textvariable=self.tape_var,
                                     values=self.model_widths(), width=5,
                                     state="readonly")
        self.tape_box.grid(row=1, column=3, sticky="w", **pad)
        third = ttk.Checkbutton(box, variable=self.thirdparty_var,
                                text="Third-party tape")
        third.grid(row=1, column=4, columnspan=2, sticky="w", **pad)
        Tooltip(third, "Print with the tape width selected here even though the\n"
                       "printer reports “media not loaded”. Clone cassettes lack\n"
                       "Brother's ID resistor — but so does an empty cassette bay,\n"
                       "so this stays off by default.")

        ttk.Checkbutton(box, text="Center text", variable=self.center_var,
                        command=self.schedule_preview).grid(
            row=2, column=0, columnspan=2, sticky="w", **pad)
        ttk.Label(box, text="Fixed width (mm):").grid(
            row=2, column=2, sticky="e", **pad)
        width_entry = ttk.Entry(box, textvariable=self.fixed_width_var, width=6)
        width_entry.grid(row=2, column=3, sticky="w", **pad)
        Tooltip(width_entry, "Pad the label to exactly this length in mm.\n"
                             "Leave empty to size it to the text.")
        self.fixed_width_var.trace_add("write", lambda *_: self.schedule_preview())
        self.merge_var.trace_add("write", lambda *_: self.schedule_preview())

        # ── Output: copies, repeat and feed on one line ───────────────────
        box = ttk.LabelFrame(outer, text="Output", padding=4)
        box.pack(fill="x", pady=3)
        ttk.Label(box, text="Copies:").pack(side="left", padx=(6, 3), pady=3)
        copies = ttk.Spinbox(box, from_=1, to=20, textvariable=self.copies_var,
                             width=4)
        copies.pack(side="left", padx=(0, 12), pady=3)
        Tooltip(copies, "Number of separate labels to print.")
        ttk.Label(box, text="Repeat ×:").pack(side="left", padx=(0, 3), pady=3)
        repeat = ttk.Spinbox(box, from_=1, to=20, textvariable=self.repeat_var,
                             width=4)
        repeat.pack(side="left", padx=(0, 12), pady=3)
        Tooltip(repeat, "Tile the text this many times on one single label.")
        ttk.Checkbutton(box, text="Feed (eject) after print",
                        variable=self.feed_var).pack(side="left", padx=6, pady=3)

        # ── Device: collapsible, remembers its state ──────────────────────
        self.device_box = CollapsibleFrame(
            outer, "Device", expanded=self._device_expanded)
        self.device_box.pack(fill="x", pady=3)
        box = self.device_box.body
        box.columnconfigure(2, weight=1)

        # The printer model is in the Style section, next to the tape width.
        ttk.Radiobutton(box, text="Serial / Bluetooth", value="serial",
                        variable=self.link_var,
                        command=self.on_link_change).grid(row=0, column=0, sticky="w", **pad)
        self.port_box = ttk.Combobox(box, textvariable=self.port_var, width=22)
        self.port_box.grid(row=0, column=1, sticky="w", **pad)
        self.rescan_button = ttk.Button(box, text="Rescan", command=self.rescan_ports)
        self.rescan_button.grid(row=0, column=2, sticky="w", **pad)

        ttk.Radiobutton(box, text="Network (TCP)", value="network",
                        variable=self.link_var,
                        command=self.on_link_change).grid(row=1, column=0, sticky="w", **pad)
        self.host_entry = ttk.Entry(box, textvariable=self.host_var, width=22)
        self.host_entry.grid(row=1, column=1, sticky="w", **pad)
        tcp = ttk.Frame(box)
        tcp.grid(row=1, column=2, sticky="w")
        ttk.Label(tcp, text="port").pack(side="left")
        self.tcp_entry = ttk.Entry(tcp, textvariable=self.tcp_port_var, width=6)
        self.tcp_entry.pack(side="left", padx=(4, 0))
        ip_hint = ttk.Label(
            box, text="IP address or hostname of the printer, e.g. 192.168.1.50")
        ip_hint.grid(row=2, column=1, columnspan=2, sticky="w", padx=6)
        self._muted_labels.append(ip_hint)
        # The collapsed header carries the settings, so they stay visible.
        for var in (self.model_var, self.port_var, self.host_var,
                    self.tcp_port_var, self.link_var):
            var.trace_add("write", lambda *_: self.update_device_summary())
        self.update_device_summary()

        # ── Actions ───────────────────────────────────────────────────────
        btns = ttk.Frame(outer)
        btns.pack(fill="x", pady=(6, 3))
        self.action_buttons = []
        for label, cmd in (
            ("Print", self.do_print),
            ("Save PNG…", self.do_save),
            ("Feed tape", self.do_feed),
            ("Printer status", self.do_status),
            ("History…", self.show_history),
        ):
            b = ttk.Button(btns, text=label, command=cmd)
            b.pack(side="left", padx=4)
            self.action_buttons.append(b)
        self.action_buttons[0].configure(default="active")
        self.cancel_button = ttk.Button(btns, text="Cancel", command=self.cancel_job,
                                        state="disabled")
        self.cancel_button.pack(side="right", padx=4)
        # Starts empty: an indeterminate bar parks a filled block when stopped.
        self.progress = ttk.Progressbar(btns, mode="determinate", value=0,
                                        length=110)
        self.progress.pack(side="right", padx=4)
        self.flash_label = ttk.Label(btns, textvariable=self.flash_var,
                                     style="Ok.TLabel")
        self.flash_label.pack(side="right", padx=4)
        ttk.Label(btns, textvariable=self.busy_var, style="Busy.TLabel").pack(
            side="right", padx=4)

        # ── Preview + log ─────────────────────────────────────────────────
        self.preview_label = ttk.Label(outer, relief="sunken", anchor="center")
        self.preview_label.pack(fill="both", expand=True, pady=(6, 2))
        ttk.Label(outer, textvariable=self.info_var).pack(anchor="w")

        self.log_box = scrolledtext.ScrolledText(outer, height=7, state="disabled", wrap="word")
        self.log_box.pack(fill="both", expand=True, pady=(4, 0))
        self.log_box.tag_configure("error", foreground="#c62828")
        self.log_box.tag_configure("warn", foreground="#ef6c00")
        self.log_box.tag_configure("step", foreground="#666666")

        self.rescan_ports(quiet=True)

    def _build_menu(self):
        menubar = tk.Menu(self)

        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Print", accelerator="Ctrl+P",
                              command=self.do_print, underline=0)
        file_menu.add_command(label="Save PNG…", accelerator="Ctrl+S",
                              command=self.do_save, underline=0)
        file_menu.add_command(label="Insert image…", command=self.browse_merge,
                              underline=7)
        file_menu.add_separator()
        file_menu.add_command(label="History…", accelerator="Ctrl+H",
                              command=self.show_history, underline=0)
        file_menu.add_separator()
        file_menu.add_command(label="Quit", accelerator="Alt+F4",
                              command=self.on_close, underline=0)
        menubar.add_cascade(label="File", menu=file_menu, underline=0)

        printer_menu = tk.Menu(menubar, tearoff=0)
        printer_menu.add_command(label="Check printer", accelerator="Ctrl+R",
                                 command=self.refresh_status, underline=0)
        printer_menu.add_command(label="Feed tape", command=self.do_feed,
                                 underline=0)
        printer_menu.add_command(label="Rescan serial ports",
                                 command=self.rescan_ports, underline=0)
        printer_menu.add_separator()
        printer_menu.add_command(label="Cancel running job", accelerator="Esc",
                                 command=self.cancel_job, underline=0)
        menubar.add_cascade(label="Printer", menu=printer_menu, underline=0)

        view_menu = tk.Menu(menubar, tearoff=0)
        for name in ("light", "dark"):
            view_menu.add_radiobutton(
                label=f"{name.capitalize()} theme", value=name,
                variable=self.theme_var, command=self.apply_theme)
        view_menu.add_separator()
        view_menu.add_command(label="Clear log", command=self.clear_log)
        menubar.add_cascade(label="View", menu=view_menu, underline=0)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="Label text formatting",
                              command=self.show_formatting_help)
        help_menu.add_command(label="Keyboard shortcuts",
                              command=self.show_shortcut_help)
        menubar.add_cascade(label="Help", menu=help_menu, underline=0)

        self.configure(menu=menubar)

    def show_formatting_help(self):
        self.log(
            "Label text: **bold** marks bold · Enter starts a new line · "
            "emoji are rendered from NotoEmoji · the QR field adds a code "
            "before the text · Repeat tiles the text on one label, Copies "
            "prints separate labels."
        )

    def show_shortcut_help(self):
        self.log(
            "Shortcuts: Ctrl+P or Ctrl+Enter print · Ctrl+S save PNG · "
            "Ctrl+R check printer · "
            "Ctrl+B wrap selection in **bold** · Ctrl+H history · Esc cancel."
        )

    def _bind_shortcuts(self):
        self.bind("<Control-p>", lambda _e: self.do_print())
        self.bind("<Control-s>", lambda _e: self.do_save())
        self.bind("<Control-r>", lambda _e: self.refresh_status())
        self.bind("<Control-h>", lambda _e: self.show_history())
        self.bind("<Control-Return>", lambda _e: self.do_print())
        self.bind("<Escape>", lambda _e: self.cancel_job())
        # Bound on the text widget so it beats the Text default binding.
        self.text_box.bind("<Control-b>", self.wrap_bold)
