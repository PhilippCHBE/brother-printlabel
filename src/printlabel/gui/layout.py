"""Building the window: widgets, menu, theme and shortcuts."""
import tkinter as tk
from tkinter import font as tkfont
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

# Room for the tallest preview (see app.PREVIEW_MAX_HEIGHT) and the line under it.
PREVIEW_PANEL_HEIGHT = 240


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
            style.configure("TMenubutton", background=palette["field"],
                            foreground=palette["fg"], arrowcolor=palette["fg"])
            style.map("TMenubutton",
                      background=[("active", palette["select"])],
                      foreground=[("disabled", palette["muted"])])
            style.configure("Toolbutton", background=palette["bg"],
                            foreground=palette["fg"])
            style.map("Toolbutton",
                      background=[("selected", palette["select"]),
                                  ("active", palette["select"])])
            style.configure("Horizontal.TScale", background=palette["bg"],
                            troughcolor=palette["field"])
        else:
            self.configure(background=palette["bg"])
        self._theme_menus(palette if dark else None)
        style.configure("Muted.TLabel", background=palette["bg"],
                        foreground=palette["muted"])
        style.configure("Busy.TLabel", background=palette["bg"],
                        foreground=palette["accent"])
        style.configure("Preview.TLabel", background=palette["panel"],
                        foreground=palette["panel_fg"])
        style.configure("PreviewInfo.TLabel", background=palette["panel"],
                        foreground=palette["panel_fg"])
        self.preview_panel.configure(background=palette["panel"])
        self.print_button.configure(
            background=palette["accent"], foreground=palette["accent_fg"],
            activebackground=palette["accent_active"],
            activeforeground=palette["accent_fg"],
            disabledforeground=palette["accent_disabled"])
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
        self.text_box.configure(highlightbackground=palette["border"],
                                highlightcolor=palette["accent"])
        self.log_box.tag_configure("error", foreground=palette["error"])
        self.log_box.tag_configure("warn", foreground=palette["warn"])
        self.log_box.tag_configure("step", foreground=palette["step"])
        for indicator in (self.ind_printer, self.ind_tape, self.ind_power):
            indicator.canvas.configure(background=palette["bg"])
            indicator.redraw()
        for label in self._muted_labels:
            label.configure(style="Muted.TLabel")
        self.schedule_preview()
        self.update_minsize()

    def _theme_menus(self, palette):
        """Colour the menus in the dark theme; None restores their own look.

        Windows draws the menu bar itself and ignores this, the drop-down
        menus and every menu on Linux follow it.
        """
        for menu in self._menus:
            if menu not in self._menu_defaults:
                self._menu_defaults[menu] = {
                    option: menu.cget(option) for option in
                    ("background", "foreground", "activebackground",
                     "activeforeground")}
            if palette is None:
                options = self._menu_defaults[menu]
            else:
                options = {"background": palette["bg"], "foreground": palette["fg"],
                           "activebackground": palette["select"],
                           "activeforeground": palette["fg"]}
            try:
                menu.configure(**options)
            except tk.TclError:
                pass

    # ── Layout ────────────────────────────────────────────────────────────
    def _build_widgets(self):
        pad = {"padx": 6, "pady": 3}
        outer = ttk.Frame(self)
        outer.pack(fill="both", expand=True, padx=10, pady=8)

        # ── Status strip ──────────────────────────────────────────────────
        strip = ttk.Frame(outer)
        strip.pack(side="top", fill="x", pady=(0, 8))
        self.ind_printer = Indicator(strip, "Printer")
        self.ind_printer.pack(side="left", padx=(0, 16))
        self.ind_tape = Indicator(strip, "Tape")
        self.ind_tape.pack(side="left", padx=(0, 16))
        self.ind_power = Indicator(strip, "Power")
        self.ind_power.pack(side="left", padx=(0, 16))
        self.check_button = ttk.Button(strip, text="Check printer",
                                       command=self.refresh_status)
        self.check_button.pack(side="right")

        # ── Preview: on top, at a fixed height so typing moves nothing ────
        self.preview_panel = tk.Frame(outer, height=PREVIEW_PANEL_HEIGHT,
                                      borderwidth=0, highlightthickness=0)
        self.preview_panel.pack(side="top", fill="x")
        self.preview_panel.pack_propagate(False)
        self.info_label = ttk.Label(self.preview_panel, textvariable=self.info_var,
                                    style="PreviewInfo.TLabel", anchor="center")
        self.info_label.pack(side="bottom", fill="x", pady=(0, 8))
        self.preview_label = ttk.Label(self.preview_panel, anchor="center",
                                       style="Preview.TLabel")
        self.preview_label.pack(fill="both", expand=True, padx=10, pady=(10, 4))

        # The rows below are packed bottom-up before the form, so a small
        # window squeezes the form and never hides the buttons.
        # ── Status line: last message, job progress, log switch ───────────
        self.status_bar = ttk.Frame(outer)
        self.status_bar.pack(side="bottom", fill="x", pady=(6, 0))
        self.log_visible = tk.BooleanVar(value=False)
        ttk.Checkbutton(self.status_bar, text="Log", style="Toolbutton",
                        variable=self.log_visible,
                        command=self.toggle_log).pack(side="right")
        self.cancel_button = ttk.Button(self.status_bar, text="Cancel",
                                        command=self.cancel_job, state="disabled")
        # Starts empty: an indeterminate bar parks a filled block when stopped.
        self.progress = ttk.Progressbar(self.status_bar, mode="determinate",
                                        value=0, length=110)
        # Cancel and the progress bar only show while a job runs.
        ttk.Label(self.status_bar, textvariable=self.busy_var,
                  style="Busy.TLabel").pack(side="left")
        self.flash_label = ttk.Label(self.status_bar, textvariable=self.flash_var,
                                     style="Ok.TLabel")
        self.flash_label.pack(side="left", padx=(0, 6))
        last = ttk.Label(self.status_bar, textvariable=self.last_message_var)
        last.pack(side="left", fill="x", expand=True)
        self._muted_labels.append(last)

        # ── Log: folded away until asked for or until something goes wrong ─
        self.log_box = scrolledtext.ScrolledText(outer, height=7, state="disabled",
                                                 wrap="word")
        self.log_box.tag_configure("error", foreground="#c62828")
        self.log_box.tag_configure("warn", foreground="#ef6c00")
        self.log_box.tag_configure("step", foreground="#666666")

        # ── Actions: output settings left, one main button right ──────────
        self.action_bar = ttk.Frame(outer)
        self.action_bar.pack(side="bottom", fill="x", pady=(10, 0))
        bar = self.action_bar
        ttk.Label(bar, text="Copies").pack(side="left", padx=(0, 4))
        copies = ttk.Spinbox(bar, from_=1, to=20, textvariable=self.copies_var,
                             width=4)
        copies.pack(side="left", padx=(0, 12))
        Tooltip(copies, "Number of separate labels to print.")
        ttk.Label(bar, text="Repeat").pack(side="left", padx=(0, 4))
        repeat = ttk.Spinbox(bar, from_=1, to=20, textvariable=self.repeat_var,
                             width=4)
        repeat.pack(side="left", padx=(0, 12))
        Tooltip(repeat, "Tile the text this many times on one single label.")
        feed = ttk.Checkbutton(bar, text="Feed after print", variable=self.feed_var)
        feed.pack(side="left")
        Tooltip(feed, "Eject the label after printing, so it can be cut off.")

        # A classic tk button: the native ttk themes ignore colours, and the
        # main action should be the one thing that stands out.
        self.print_button = tk.Button(
            bar, text="Print", command=self.do_print, relief="flat",
            borderwidth=0, padx=26, pady=5, cursor="hand2",
            font=self._bold_font())
        self.print_button.pack(side="right")
        save_button = ttk.Button(bar, text="Save PNG…", command=self.do_save)
        save_button.pack(side="right", padx=(6, 8))
        # Earlier labels are one click away: reprinting is the common case.
        history_button = ttk.Button(bar, text="History…", command=self.show_history)
        history_button.pack(side="right")
        Tooltip(history_button, "Earlier labels, to print again or edit (Ctrl+H).")
        more = ttk.Button(bar, text="More ▾")
        more_menu = tk.Menu(more, tearoff=0)
        more_menu.add_command(label="Feed tape", command=self.do_feed)
        more_menu.add_command(label="Printer status", command=self.do_status)
        more.configure(command=lambda: more_menu.tk_popup(
            more.winfo_rootx(), more.winfo_rooty() + more.winfo_height()))
        more.pack(side="right", padx=(0, 6))
        self._menus.append(more_menu)
        self.action_buttons = [self.print_button, save_button, history_button, more]

        # ── Form: text, codes and image, then the style card ──────────────
        form = ttk.Frame(outer)
        form.pack(side="top", fill="both", expand=True, pady=(10, 0))
        for column in range(3):
            form.columnconfigure(column, weight=1, uniform="codes")
        form.rowconfigure(1, weight=1)
        ttk.Label(form, text="Label text").grid(row=0, column=0, sticky="w")
        self.text_box = tk.Text(form, width=52, height=3, undo=True, wrap="word",
                                relief="flat", borderwidth=0, highlightthickness=1,
                                padx=6, pady=4)
        self.text_box.grid(row=1, column=0, columnspan=3, sticky="nsew", pady=(2, 2))
        self.text_box.bind("<KeyRelease>", lambda _e: self.schedule_preview())
        self.text_box.bind("<<Paste>>", lambda _e: self.after(1, self.schedule_preview))
        hint = ttk.Label(form, text="**bold** (Ctrl+B)  ·  Enter = new line  ·  "
                                    "emoji supported")
        hint.grid(row=2, column=0, columnspan=3, sticky="w")
        self._muted_labels.append(hint)

        ttk.Label(form, text="QR code").grid(
            row=3, column=0, sticky="w", pady=(10, 2))
        ttk.Label(form, text="Barcode (Code 128)").grid(
            row=3, column=1, sticky="w", padx=(8, 0), pady=(10, 2))
        ttk.Label(form, text="Image").grid(
            row=3, column=2, sticky="w", padx=(8, 0), pady=(10, 2))
        ttk.Entry(form, textvariable=self.qr_var).grid(row=4, column=0, sticky="ew")
        barcode_entry = ttk.Entry(form, textvariable=self.barcode_var)
        barcode_entry.grid(row=4, column=1, sticky="ew", padx=(8, 0))
        Tooltip(barcode_entry, "Code 128 barcode, placed after the QR code and before\n"
                               "the text. ASCII letters, digits, spaces and punctuation;\n"
                               "repeat the value as label text to make it readable.")
        image_row = ttk.Frame(form)
        image_row.grid(row=4, column=2, sticky="ew", padx=(8, 0))
        image_row.columnconfigure(0, weight=1)
        ttk.Entry(image_row, textvariable=self.merge_var).grid(
            row=0, column=0, sticky="ew")
        ttk.Button(image_row, text="Browse…", width=9,
                   command=self.browse_merge).grid(row=0, column=1, padx=(4, 0))

        # ── Style card: font and size, then model, tape and length ────────
        box = ttk.LabelFrame(form, text="Style", padding=(8, 4))
        box.grid(row=5, column=0, columnspan=3, sticky="ew", pady=(12, 0))
        for column in range(4):
            box.columnconfigure(column, weight=1, uniform="style")
        ttk.Label(box, text="Font").grid(
            row=0, column=0, columnspan=2, sticky="w", padx=6)
        ttk.Label(box, textvariable=self.size_label_var).grid(
            row=0, column=2, columnspan=2, sticky="w", padx=6)
        font_row = ttk.Frame(box)
        font_row.grid(row=1, column=0, columnspan=2, sticky="ew", **pad)
        font_row.columnconfigure(0, weight=1)
        ttk.Combobox(font_row, textvariable=self.font_var,
                     values=FRIENDLY_FONTS).grid(row=0, column=0, sticky="ew")
        ttk.Button(font_row, text="Browse…", width=9,
                   command=self.browse_font).grid(row=0, column=1, padx=(4, 0))
        ttk.Scale(box, from_=10, to=100, variable=self.scale_var,
                  command=lambda v: self.scale_var.set(round(float(v)))).grid(
            row=1, column=2, columnspan=2, sticky="ew", **pad)

        # The model sets the tape widths on offer, so the two sit side by side.
        ttk.Label(box, text="Model").grid(row=2, column=0, sticky="w", padx=6,
                                          pady=(6, 0))
        ttk.Label(box, text="Tape (mm)").grid(row=2, column=1, sticky="w", padx=6,
                                              pady=(6, 0))
        ttk.Label(box, text="Fixed length (mm)").grid(
            row=2, column=2, sticky="w", padx=6, pady=(6, 0))
        model_box = ttk.Combobox(box, textvariable=self.model_var,
                                 values=self.model_labels, state="readonly")
        model_box.grid(row=3, column=0, sticky="ew", **pad)
        Tooltip(model_box, "Printer model. Sets the tape widths on offer, the\n"
                           "preview geometry and the default connection type.")
        self.tape_box = ttk.Combobox(box, textvariable=self.tape_var,
                                     values=self.model_widths(), state="readonly")
        self.tape_box.grid(row=3, column=1, sticky="ew", **pad)
        width_entry = ttk.Entry(box, textvariable=self.fixed_width_var)
        width_entry.grid(row=3, column=2, sticky="ew", **pad)
        Tooltip(width_entry, "Pad the label to exactly this length in mm.\n"
                             "Leave empty to size it to the text.")
        checks = ttk.Frame(box)
        checks.grid(row=2, column=3, rowspan=2, sticky="sw", padx=6, pady=(0, 3))
        ttk.Checkbutton(checks, text="Center text", variable=self.center_var,
                        command=self.schedule_preview).pack(anchor="w")
        third = ttk.Checkbutton(checks, variable=self.thirdparty_var,
                                text="Third-party tape")
        third.pack(anchor="w")
        Tooltip(third, "Print with the tape width selected here even though the\n"
                       "printer reports “media not loaded”. Clone cassettes lack\n"
                       "Brother's ID resistor — but so does an empty cassette bay,\n"
                       "so this stays off by default.")
        self.fixed_width_var.trace_add("write", lambda *_: self.schedule_preview())
        self.merge_var.trace_add("write", lambda *_: self.schedule_preview())
        self.scale_var.trace_add("write", lambda *_: self.update_size_label())
        self.update_size_label()

        # ── Connection: collapsible, remembers its state ──────────────────
        self.device_box = CollapsibleFrame(
            form, "Connection", expanded=self._device_expanded,
            on_toggle=lambda _expanded: self.update_minsize())
        self.device_box.grid(row=6, column=0, columnspan=3, sticky="ew", pady=(8, 0))
        box = self.device_box.body
        box.columnconfigure(2, weight=1)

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

        self.rescan_ports(quiet=True)

    def _bold_font(self):
        font = tkfont.nametofont("TkDefaultFont").copy()
        font.configure(weight="bold")
        return font

    def update_size_label(self):
        self.size_label_var.set(f"Size {self._int_var(self.scale_var, 50)} %")

    def show_job_controls(self, running):
        """Cancel and the progress bar sit in the status line during a job."""
        if running:
            self.cancel_button.pack(side="right", padx=6)
            self.progress.pack(side="right", padx=4)
        else:
            self.cancel_button.pack_forget()
            self.progress.pack_forget()

    def update_minsize(self):
        """Keep the window at least as large as its controls need right now.

        Called whenever that changes: theme, log and Connection section. A
        window that is too small grows; one that is larger keeps its size.
        """
        self.update_idletasks()
        self.minsize(max(720, self.winfo_reqwidth()), self.winfo_reqheight())

    def toggle_log(self):
        """Show or fold the log, following the Log switch."""
        if self.log_visible.get():
            self.log_box.pack(side="bottom", fill="x", pady=(6, 0),
                              after=self.status_bar)
            self.log_box.see("end")
        else:
            self.log_box.pack_forget()
        self.update_minsize()

    def show_log(self):
        if not self.log_visible.get():
            self.log_visible.set(True)
            self.toggle_log()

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

        self._menus += [menubar, file_menu, printer_menu, view_menu, help_menu]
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
