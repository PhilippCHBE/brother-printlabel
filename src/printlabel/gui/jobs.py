"""Running the CLI for print and status jobs in a worker thread."""
import json
import queue
import subprocess
import sys
import threading
from pathlib import Path
from tkinter import filedialog

from .preview import has_render_content, render_preview_image

def cli_command():
    """How to start the command line program from the window.

    In the installed Windows build (PyInstaller) there is no Python to run a
    module with: printlabel.exe sits next to the window's own executable.
    """
    if getattr(sys, "frozen", False):
        return [str(Path(sys.executable).with_name("printlabel.exe"))]
    return [sys.executable, "-m", "printlabel"]


CLI_COMMAND = cli_command()

# The frozen window has no console, so a console child would open one of its own.
POPEN_FLAGS = (subprocess.CREATE_NO_WINDOW
               if getattr(sys, "frozen", False) and sys.platform == "win32" else 0)


STATUS_TIMEOUT_S = 90


PRINT_TIMEOUT_S = 300


class JobsMixin:
    """Part of LabelApp; see app.py."""

    # ── Actions (printlabel.py subprocess in a worker thread) ─────────────
    def run_cli(self, argv, title, timeout=PRINT_TIMEOUT_S, on_success=None,
                quiet=False):
        if self._busy:
            self.log("Busy — wait for the current operation to finish.")
            return
        argv = list(argv)
        if self._fallback_config_argv and "--config" not in argv:
            argv = list(self._fallback_config_argv) + argv
        self._busy = True
        for b in self.action_buttons:
            b.configure(state="disabled")
        self.check_button.configure(state="disabled")
        self.cancel_button.configure(state="normal")
        self.show_job_controls(True)
        self.busy_var.set(title)
        self.progress.configure(mode="indeterminate")
        self.progress.start(12)
        if not quiet:
            self.log(f"=== {title} ===")

        def worker():
            stdout = stderr = ""
            try:
                self._proc = subprocess.Popen(
                    CLI_COMMAND + argv,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                    stdin=subprocess.DEVNULL, creationflags=POPEN_FLAGS,
                )
                try:
                    stdout, stderr = self._proc.communicate(timeout=timeout)
                    returncode = self._proc.returncode
                except subprocess.TimeoutExpired:
                    self._proc.kill()
                    stdout, stderr = self._proc.communicate()
                    stderr += f"\nTimed out after {timeout} s — job aborted."
                    returncode = -9
            except Exception as e:  # printlabel.py missing, broken interpreter
                stderr, returncode = f"Could not run printlabel.py: {e}", -1
            finally:
                self._proc = None
            # Hand the result to the main thread; tkinter must not be
            # touched from a worker thread.
            self._result_queue.put((stdout, stderr, returncode))

        def finish(stdout, stderr, returncode):
            if not quiet:
                text = ((stdout or "") + (stderr or "")).strip()
                self.log(text or "(no output)")
                self.log("=== done ===" if returncode == 0
                         else f"=== FAILED (exit {returncode}) ===")
            self._busy = False
            for b in self.action_buttons:
                b.configure(state="normal")
            self.check_button.configure(state="normal")
            self.cancel_button.configure(state="disabled")
            self.show_job_controls(False)
            self.busy_var.set("")
            self.progress.stop()
            # Park the bar empty; a stopped indeterminate bar keeps its block.
            self.progress.configure(mode="determinate", value=0)
            if not quiet:
                # Success used to be a line in a log pane nobody watches.
                if returncode == 0:
                    self.flash(f"✓ {title} — done", "Ok.TLabel")
                else:
                    self.flash(f"✗ {title} failed", "Fail.TLabel")
            if on_success is not None:
                on_success(stdout, stderr, returncode)

        self._finish_cb = finish
        threading.Thread(target=worker, daemon=True).start()

    def flash(self, message, style, seconds=6):
        """Show a short-lived outcome next to the buttons."""
        if self._flash_job is not None:
            self.after_cancel(self._flash_job)
        self.flash_label.configure(style=style)
        self.flash_var.set(message)

        def clear():
            self._flash_job = None
            self.flash_var.set("")

        self._flash_job = self.after(int(seconds * 1000), clear)

    def cancel_job(self):
        proc = self._proc
        if proc is None:
            return
        self.log("Cancelling…")
        try:
            proc.terminate()
        except Exception as e:
            self.log(f"Could not cancel: {e}")

    def _poll_results(self):
        """Main-thread pump for worker results (tkinter is not thread-safe).

        A single callback slot suffices: _busy allows only one worker at a time.
        """
        try:
            while True:
                stdout, stderr, returncode = self._result_queue.get_nowait()
                if self._finish_cb is not None:
                    callback, self._finish_cb = self._finish_cb, None
                    callback(stdout, stderr, returncode)
        except queue.Empty:
            pass
        try:
            while True:
                generation, image, info = self._preview_queue.get_nowait()
                # Drop renders the user has already typed past.
                if generation == self._preview_generation:
                    self.apply_preview(image, info)
        except queue.Empty:
            pass
        self.after(60, self._poll_results)

    # ── Printer status ────────────────────────────────────────────────────
    def refresh_status(self, _event=None):
        connection = self.connection_argv()
        if connection is None:
            self.log("Enter the printer's IP address first.")
            return
        self.ind_printer.set("busy", "checking…")
        # Always quiet: the indicators are the output, and the raw JSON has no
        # business in the log. apply_status_json reports anything unexpected.
        self.run_cli(["--status", "--json"] + connection, "Checking printer",
                     timeout=STATUS_TIMEOUT_S, quiet=True,
                     on_success=self.apply_status_json)

    def apply_status_json(self, stdout, stderr, returncode):
        try:
            status = json.loads((stdout or "").strip().splitlines()[-1])
        except Exception:
            self.ind_printer.set("unknown", "unreadable reply")
            self.log(f"Status check failed (exit {returncode}):")
            self.log(((stdout or "") + (stderr or "")).strip() or "(no output)")
            return
        self._status = status
        if not status.get("online"):
            self.ind_printer.set("error", "offline")
            self.ind_tape.set("unknown", "—")
            self.ind_power.set("unknown", "—")
            self.log(f"Printer offline: {status.get('error', 'no reason given')}")
            return

        errors = status.get("errors") or []
        model = status.get("model") or f"0x{status.get('model_code', 0):02x}"
        phase = status.get("phase") or ""
        # The printer blinks its status LED red for as long as it reports an
        # error, so the indicator blinks in step with the device.
        if status.get("ready"):
            self.ind_printer.set("ok", f"{model} ready",
                                 tooltip="No errors reported; the printer's "
                                         "status LED is steady.")
        elif status.get("media_error_only"):
            hint = (" — printing anyway" if self.thirdparty_var.get()
                    else " — tick “Third-party tape” to print anyway")
            self.ind_printer.set(
                "warn", f"{model} — {', '.join(errors)}{hint}", blink=True,
                tooltip=(
                    "The printer's LED blinks red because it cannot identify "
                    "the cassette\n"
                    "(“media not loaded” / “replace media”). Third-party tapes "
                    "lack the ID\n"
                    "resistor that Brother cassettes carry, so this blinking "
                    "continues for as\n"
                    "long as such a tape is loaded — printing still works with "
                    "“Third-party\n"
                    "tape” ticked. Only a genuine Brother cassette clears it."
                ))
        else:
            detail = ", ".join(errors) or (phase if phase else "not ready")
            self.ind_printer.set(
                "error", f"{model} — {detail}", blink=True,
                tooltip="The printer's LED blinks red while this fault is "
                        "present.\nFix it on the device, then press "
                        "“Check printer”.")

        width = status.get("tape_width") or 0
        tape_type = status.get("tape_type") or "unknown"
        if width:
            colours = f"{status.get('tape_fgcolor')} on {status.get('tape_bgcolor')}"
            state = "ok" if width == self._int_var(self.tape_var, width) else "warn"
            text = f"{width} mm {tape_type} ({colours})"
            if state == "warn":
                text += f" — {self._int_var(self.tape_var, width)} mm selected"
            self.ind_tape.set(state, text)
        elif self.thirdparty_var.get():
            self.ind_tape.set(
                "warn", f"not identified — using {self._int_var(self.tape_var, 12)} mm",
                tooltip="The printer reports no cassette, so the width "
                        "selected above is used.\nMeasure the tape if the "
                        "label comes out the wrong size.")
        else:
            self.ind_tape.set("error", "not identified (third-party tape?)",
                              tooltip="Either the cassette bay is empty, or "
                                      "the tape has no Brother ID resistor.")

        power = status.get("power") or "unknown"
        power_state = {"AC": "ok", "Battery full": "ok", "Battery half": "ok",
                       "Battery low": "warn", "Battery critical": "error"}
        self.ind_power.set(
            power_state.get(power, "unknown"), power,
            tooltip="Reported by the printer. On the PT-P300BT this byte is "
                    "documented as reserved\nand has read 0x00 (“Battery "
                    "full”) in every sample, so treat it as advisory.")

        # Offer the fix for a cassette the printer cannot identify.
        if not width and not self.thirdparty_var.get():
            self.log(
                "The printer cannot identify the cassette. If this is a "
                "third-party tape, tick “Third-party tape”, select the real "
                "width, and print again."
            )

    def do_status(self):
        self.refresh_status()

    def do_print(self):
        if self._busy:
            return
        if not has_render_content(
                self.get_text(), self.qr_var.get(), self.barcode_var.get(),
                self.merge_var.get()):
            self.log("Nothing to print — enter label text first.")
            return
        connection = self.connection_argv()
        if connection is None:
            self.log("Enter the printer's IP address first.")
            return
        argv = ["--print"] + self.build_render_argv() + connection
        # Pass the feed choice explicitly: merely omitting --no-feed lets a
        # config file with "no_feed": true override the checkbox.
        argv.append("--feed" if self.feed_var.get() else "--no-feed")
        if self.thirdparty_var.get():
            argv.append("--ignore-media-error")
        copies = max(1, self._int_var(self.copies_var, 1))
        if copies > 1:
            argv += ["--copies", str(copies)]
        self.run_cli(argv, f"Printing ({copies} cop{'ies' if copies > 1 else 'y'})",
                     on_success=self.after_job)

    def do_save(self):
        if not has_render_content(
                self.get_text(), self.qr_var.get(), self.barcode_var.get(),
                self.merge_var.get()):
            self.log("Nothing to save — enter label text first.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".png", filetypes=[("PNG image", "*.png")])
        if not path:
            return
        # Saved in-process: this is the very image the preview already rendered,
        # so a subprocess round-trip would only be slower and could diverge.
        image, info = render_preview_image(self.build_render_argv())
        if image is None:
            self.log(f"Nothing saved — {info}")
            return
        try:
            image.save(path)
        except Exception as e:
            self.log(f"Could not save {path}: {e}")
            return
        self.log(f"Saved {path}  ({info})")

    def do_feed(self):
        connection = self.connection_argv()
        if connection is None:
            self.log("Enter the printer's IP address first.")
            return
        argv = [
            "--feed", "--model", self.model_key(),
            "--tape-width", str(self._int_var(self.tape_var, 12)),
        ]
        if self.thirdparty_var.get():
            argv.append("--ignore-media-error")
        self.run_cli(argv + connection, "Feeding tape",
                     on_success=self.after_job)

    def after_job(self, _stdout, _stderr, _returncode):
        """Refresh the status strip once a device job has finished."""
        self.after(200, self.refresh_status)
