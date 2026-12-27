"""Help with pairing a Bluetooth printer on Windows.

Windows does the pairing in its own settings. The window opens them, says what
to do there, and notices by itself when the printer's serial port appears.
"""
import os
import tkinter as tk
from tkinter import ttk

from .. import discovery
from .i18n import tr
from .theme import THEMES

SETTINGS_URI = "ms-settings:bluetooth"
POLL_MS = 2500


class PairingMixin:
    """Part of LabelApp; see app.py."""

    def update_pairing_hint(self, announce=False):
        """Offer the pairing help while Windows has no port for a printer."""
        state, _port = discovery.windows_pairing_state()
        port = self.port_var.get().strip().lower()
        needed = (state in ("unpaired", "no-port") and port in ("", "auto")
                  and self.link_var.get() != "network")
        if needed:
            self.pair_button.pack(side="right", padx=(0, 6))
        else:
            self.pair_button.pack_forget()
        if needed and announce:
            if state == "unpaired":
                self.log(tr("No Bluetooth printer is paired with this PC. "
                            "“Pair printer…” shows how."), tag="warn")
            else:
                self.log(tr("The printer is paired, but Windows has no serial port "
                            "for it. “Pair printer…” shows how to add one."), tag="warn")

    def show_pairing(self):
        if self._pairing_window is not None:
            self._pairing_window.lift()
            return
        palette = THEMES.get(self.theme_var.get(), THEMES["light"])
        background = ttk.Style(self).lookup("TFrame", "background") or palette["bg"]
        win = self._pairing_window = tk.Toplevel(self)
        win.title(tr("Pair printer"))
        win.transient(self)
        win.resizable(False, False)
        win.configure(background=background)

        steps = (
            tr("Switch the printer on and hold its Bluetooth button until the "
               "Bluetooth LED blinks."),
            tr("Open the Bluetooth settings and choose “Add device”, then "
               "“Bluetooth”."),
            tr("Pick the printer. It is listed as PT-P300BT followed by digits."),
            tr("Wait until this window reports the printer's serial port."),
        )
        for number, step in enumerate(steps, 1):
            ttk.Label(win, text=f"{number}.  {step}", wraplength=460,
                      justify="left").pack(anchor="w", padx=14,
                                           pady=(12 if number == 1 else 3, 3))
        result = ttk.Label(win, wraplength=460, justify="left")
        result.pack(anchor="w", padx=14, pady=(10, 4))

        row = ttk.Frame(win)
        row.pack(fill="x", padx=14, pady=(8, 12))
        ttk.Button(row, text=tr("Open Bluetooth settings"),
                   command=self.open_bluetooth_settings).pack(side="left")
        ttk.Button(row, text=tr("Close"), command=win.destroy).pack(side="right")
        win.bind("<Escape>", lambda _e: win.destroy())

        def closed(event):
            if event.widget is win:
                self._pairing_window = None

        win.bind("<Destroy>", closed)

        def poll():
            state, port = discovery.windows_pairing_state()
            if state == "ready":
                result.configure(style="Ok.TLabel", text=tr(
                    "The printer is paired and has the serial port {port}. Close "
                    "this window and press “Check printer”.", port=port))
                self.rescan_ports(quiet=True)
                self.update_pairing_hint()
                return
            if state == "no-port":
                text = tr(
                    "The printer is paired, but has no serial port yet. If none "
                    "appears within a minute, add it by hand: More Bluetooth "
                    "settings, COM Ports tab, Add, Outgoing, then pick the printer.")
            else:
                text = tr("Waiting for the printer…")
            result.configure(style="Muted.TLabel", text=text)
            win.after(POLL_MS, poll)

        poll()

    def open_bluetooth_settings(self):
        try:
            os.startfile(SETTINGS_URI)
        except (AttributeError, OSError) as e:
            self.log(tr("Could not open the Bluetooth settings: {error}", error=e),
                     tag="error")
