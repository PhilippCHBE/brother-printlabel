"""Rendering the live preview through the CLI pipeline, off the Tk thread."""
import contextlib
import io
import re
import threading

from .. import cli, render
from ..options import parse_args
from ..printer.profiles import geometry_from_model
from .i18n import tr

# Rendering captures stdout/stderr, which are process-wide, so only one render
# may be in flight at a time. Previews are serialised rather than overlapped.
_RENDER_LOCK = threading.Lock()


def render_preview_image(argv):
    """Render a label offline via the printlabel CLI pipeline.

    argv is a printlabel.py argument list (without --preview). Returns
    (PIL.Image or None, log_text). Errors raised by the argument parser
    are caught and returned as log text instead of exiting.

    Safe to call from a worker thread: argv is passed explicitly (no sys.argv
    swap) and the output capture is guarded by a lock.
    """
    with _RENDER_LOCK:
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                p, args = parse_args(["--preview"] + list(argv))
                tape_width = args.tape_width if args.tape_width else 12
                geometry = geometry_from_model(
                    cli.selected_model(args), tape_width)
                image = render.render_text_label(p, args, geometry)
            length_mm = image.width * geometry.feed_dot_mm
            font_size = re.search(r"Font size determined: (\d+)", buf.getvalue())
            info = (
                f"{length_mm / 10:.1f} cm · "
                f"~{length_mm / geometry.print_speed_mm_per_s:.1f} s · "
                f"{geometry.model_name} {geometry.tape_width_mm} mm"
            )
            if font_size and font_size.group(1) != "0":
                info += " · " + tr("font {n} px", n=font_size.group(1))
            return image, info
        except SystemExit:
            text = buf.getvalue().strip()
            return None, filter_cli_output(text) or tr("Render failed.")
        except Exception as e:
            return None, str(e)


def filter_cli_output(text):
    """Strip the argparse usage block from CLI output.

    A rejected option prints ~16 lines of usage before the one line that says
    what is wrong; in an 8-line log pane that buries the actual error.
    """
    lines = []
    skipping = False
    for line in text.splitlines():
        if line.startswith("usage:"):
            skipping = True
            continue
        if skipping:
            # Usage continuation lines are indented; the error line is not.
            if not line.strip() or line[:1].isspace():
                continue
            skipping = False
        lines.append(line)
    return "\n".join(lines).strip()


def has_render_content(*fields):
    """Whether any form field (text, QR code, barcode, image) has content."""
    return any(str(value or "").strip() for value in fields)
