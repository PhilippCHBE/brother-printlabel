"""The dialog that lists printed labels."""
import tkinter as tk
from tkinter import messagebox, ttk

from .. import history as label_history
from ..printer import profiles
from .i18n import tr
from .theme import THEMES


def remove_history_entry(entries, target):
    """Return entries with exactly the selected record removed."""
    result = list(entries)
    for index, item in enumerate(result):
        if item is target:
            del result[index]
            return result
    for index, item in enumerate(result):
        if item == target:
            del result[index]
            break
    return result


class HistoryMixin:
    """Part of LabelApp; see app.py."""

    # ── History browser ───────────────────────────────────────────────────
    def show_history(self):
        entries = label_history.load_history()
        if not entries:
            self.log(tr("History is empty ({path}).",
                        path=label_history.history_path()))
            return
        all_entries = list(reversed(entries))
        shown = list(all_entries)

        win = tk.Toplevel(self)
        win.title(tr("Print history ({n} labels)", n=len(entries)))
        win.transient(self)
        palette = THEMES.get(self.theme_var.get(), THEMES["light"])
        win.configure(background=palette["bg"])

        search_row = ttk.Frame(win)
        search_row.pack(fill="x", padx=6, pady=(6, 0))
        ttk.Label(search_row, text=tr("Filter:")).pack(side="left")
        search_var = tk.StringVar()
        search_entry = ttk.Entry(search_row, textvariable=search_var)
        search_entry.pack(side="left", fill="x", expand=True, padx=6)
        count_var = tk.StringVar()
        ttk.Label(search_row, textvariable=count_var).pack(side="left")

        listbox = tk.Listbox(win, width=90, height=18,
                             background=palette["field"],
                             foreground=palette["field_fg"],
                             selectbackground=palette["select"])
        listbox.pack(fill="both", expand=True, padx=6, pady=6)

        def refill(*_args):
            needle = search_var.get().strip().lower()
            shown.clear()
            listbox.delete(0, "end")
            for entry in all_entries:
                line = (f"{entry.get('timestamp', '?')}  "
                        f"{label_history.describe_history_entry(entry)}")
                if needle and needle not in line.lower():
                    continue
                shown.append(entry)
                listbox.insert("end", line)
            count_var.set(tr("{shown} of {total}", shown=len(shown),
                             total=len(all_entries)))

        search_var.trace_add("write", refill)
        refill()

        def load_selected(_event=None):
            selection = listbox.curselection()
            if not selection:
                return
            settings = shown[selection[0]].get("settings", {})
            text = " ".join(settings.get("text_to_print") or [])
            self.text_box.delete("1.0", "end")
            self.text_box.insert("1.0", text.replace("\\n", "\n"))
            if settings.get("fontname"):
                self.font_var.set(settings["fontname"])
            if settings.get("font_scale") is not None:
                self.scale_var.set(round(float(settings["font_scale"])))
            for key, _code, label, _link in profiles.model_choices():
                if settings.get("model") == key:
                    self.model_var.set(label)
                    break
            if settings.get("tape_width") in self.model_widths():
                self.tape_var.set(settings["tape_width"])
            self.qr_var.set(settings.get("qr") or "")
            self.barcode_var.set(settings.get("barcode") or "")
            self.repeat_var.set(settings.get("repeat") or 1)
            self.copies_var.set(settings.get("copies") or 1)
            self.feed_var.set(not settings.get("no_feed", True))
            self.thirdparty_var.set(bool(settings.get("ignore_media_error")))
            align = settings.get("align")
            self.align_var.set(align if align in ("left", "center", "right") else "left")
            self.fixed_length_var.set(str(settings.get("fixed_length") or ""))
            merge = settings.get("merge")
            if isinstance(merge, list):
                merge = merge[0] if merge else ""
            self.merge_var.set(merge or settings.get("image") or "")
            win.destroy()
            self.schedule_preview()
            self.log(tr("Loaded label from history."))

        def delete_selected():
            selection = listbox.curselection()
            if not selection:
                return
            entry = shown[selection[0]]
            label = label_history.describe_history_entry(entry)
            if not messagebox.askyesno(
                    tr("Delete history entry"),
                    tr("Remove this entry from the history?") + f"\n\n{label}",
                    parent=win):
                return
            remaining = remove_history_entry(entries, entry)
            entries[:] = remaining
            label_history.write_history(remaining)
            all_entries[:] = list(reversed(remaining))
            refill()
            self.log(tr("Removed one entry from the history."))

        listbox.bind("<Double-Button-1>", load_selected)
        win.bind("<Escape>", lambda _e: win.destroy())
        win.bind("<Return>", load_selected)
        row = ttk.Frame(win)
        row.pack(pady=(0, 6))
        ttk.Button(row, text=tr("Load"), command=load_selected).pack(side="left", padx=4)
        ttk.Button(row, text=tr("Delete"), command=delete_selected).pack(side="left", padx=4)
        ttk.Button(row, text=tr("Close"), command=win.destroy).pack(side="left", padx=4)
        search_entry.focus_set()
        win.grab_set()  # modal: the form behind it must not change underneath
