"""Small reusable Tk widgets."""
import tkinter as tk
from tkinter import ttk

from .theme import STATE_STYLE


class Indicator(ttk.Frame):
    """Caption + coloured shape + value, e.g.  Printer ● Online.

    The shape can blink, mirroring the printer's own status LED: Brother
    printers blink red for as long as they report an error.
    """

    SIZE = 14
    BLINK_MS = 600

    def __init__(self, master, caption):
        super().__init__(master)
        ttk.Label(self, text=caption).pack(side="left")
        self.canvas = tk.Canvas(self, width=self.SIZE, height=self.SIZE,
                                highlightthickness=0, borderwidth=0)
        self.canvas.pack(side="left", padx=(4, 3))
        self.value = ttk.Label(self, text="—")
        self.value.pack(side="left")
        self.tooltip = Tooltip(self.value, "")
        self._state = "unknown"
        self._blink_job = None
        self._lit = True
        self.bind("<Destroy>", lambda _e: self._stop_blink(), add="+")
        self.set("unknown", "—")

    def set(self, state, text, blink=False, tooltip=""):
        self._state = state
        self._stop_blink()
        self._lit = True
        self._draw()
        self.value.configure(text=text)
        self.tooltip.set_text(tooltip)
        if blink:
            self._blink_job = self.after(self.BLINK_MS, self._blink)

    def redraw(self):
        """Re-paint after a theme change."""
        self._draw()

    def _blink(self):
        self._lit = not self._lit
        self._draw()
        self._blink_job = self.after(self.BLINK_MS, self._blink)

    def _stop_blink(self):
        if self._blink_job is not None:
            try:
                self.after_cancel(self._blink_job)
            except Exception:
                pass
            self._blink_job = None

    def _draw(self):
        colour, shape = STATE_STYLE.get(self._state, STATE_STYLE["unknown"])
        c, s, pad = self.canvas, self.SIZE, 2
        c.delete("all")
        # A dark phase keeps the outline, so the shape never disappears.
        fill = colour if self._lit else ""
        if shape == "ring":
            c.create_oval(pad, pad, s - pad, s - pad, outline=colour, width=2)
        elif shape == "triangle":
            c.create_polygon(s / 2, pad, s - pad, s - pad, pad, s - pad,
                             fill=fill, outline=colour)
        elif shape == "cross":
            c.create_oval(pad, pad, s - pad, s - pad, fill=fill, outline=colour,
                          width=2)
            line = "white" if self._lit else colour
            c.create_line(pad + 3, pad + 3, s - pad - 3, s - pad - 3,
                          fill=line, width=2)
            c.create_line(s - pad - 3, pad + 3, pad + 3, s - pad - 3,
                          fill=line, width=2)
        else:
            c.create_oval(pad, pad, s - pad, s - pad, fill=fill, outline=colour,
                          width=2)


class Tooltip:
    """Hover help, so compact rows keep their explanation."""

    def __init__(self, widget, text):
        self.widget, self.text, self.tip = widget, text, None
        widget.bind("<Enter>", self.show, add="+")
        widget.bind("<Leave>", self.hide, add="+")
        widget.bind("<Destroy>", self.hide, add="+")

    def set_text(self, text):
        self.text = text
        if self.tip is not None:
            self.hide()

    def show(self, _event=None):
        if self.tip is not None or not self.text:
            return
        x = self.widget.winfo_rootx() + 16
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4
        self.tip = tk.Toplevel(self.widget)
        self.tip.wm_overrideredirect(True)
        self.tip.wm_geometry(f"+{x}+{y}")
        tk.Label(self.tip, text=self.text, justify="left", relief="solid",
                 borderwidth=1, background="#ffffe0", padx=6, pady=3).pack()

    def hide(self, _event=None):
        if self.tip is not None:
            self.tip.destroy()
            self.tip = None


class CollapsibleFrame(ttk.Frame):
    """A LabelFrame-like section that folds away, with a summary in the header."""

    def __init__(self, master, title, expanded=False, on_toggle=None):
        super().__init__(master, relief="groove", borderwidth=1, padding=2)
        self.title = title
        self.on_toggle = on_toggle
        self.expanded = bool(expanded)
        header = ttk.Frame(self)
        header.pack(fill="x")
        self.toggle_button = ttk.Button(header, width=2, command=self.toggle)
        self.toggle_button.pack(side="left")
        ttk.Label(header, text=title).pack(side="left", padx=(4, 10))
        self.summary = ttk.Label(header, style="Muted.TLabel")
        self.summary.pack(side="left")
        self.body = ttk.Frame(self)
        self._apply()

    def _apply(self):
        self.toggle_button.configure(text="▾" if self.expanded else "▸")
        if self.expanded:
            self.body.pack(fill="x", pady=(2, 0))
            self.summary.pack_forget()
        else:
            self.body.pack_forget()
            self.summary.pack(side="left")

    def toggle(self):
        self.expanded = not self.expanded
        self._apply()
        if self.on_toggle is not None:
            self.on_toggle(self.expanded)

    def set_summary(self, text):
        self.summary.configure(text=text)
