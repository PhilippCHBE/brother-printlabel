import argparse
import contextlib
import json
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

from .discovery import (
    auto_detect_comport,
    missing_rfcomm_device_hint,
    print_pairing_help,
    print_printer_list,
)
from .fonts import COMMON_PREVIEW_FONTS, resolve_font_path
from .history import append_history, apply_history_entry, run_history
from .options import parse_args
from .printer.connection import open_printer_connection
from .printer.job import (
    PrinterNotReady,
    PrintFailed,
    do_print_job,
    query_printer_status,
    reset_printer,
    resolve_printer_context,
)
from .printer.profiles import (
    default_model_code,
    geometry_from_model,
    model_label,
    supported_tape_widths,
)
from .printer.protocol import ptstatus
from .printer.protocol.encode import read_png
from .render import head_raster, render_text_label


def ensure_printer_target(args):
    if args.host:
        return
    if args.comport is None:
        args.comport = auto_detect_comport()
        return
    hint = missing_rfcomm_device_hint(args.comport)
    if hint:
        # Opening it would only fail three times with "No such file".
        raise RuntimeError(hint)


def run_status(p, args):
    """Query the printer. With --json the only thing on stdout is one JSON
    object, so a caller (the GUI) can parse it whatever happens."""
    ser = None
    payload = None
    # In JSON mode everything the connection layer prints (retries, progress)
    # is diverted to stderr so stdout carries the JSON object and nothing else.
    quiet = contextlib.redirect_stdout(sys.stderr) if args.json else contextlib.nullcontext()
    try:
        with quiet:
            try:
                ensure_printer_target(args)
                ser = open_printer_connection(args)
                print("=> Reading the printer's status...")
                status = query_printer_status(ser)
                if args.json:
                    payload = dict(ptstatus.status_to_dict(status), online=True)
                else:
                    ptstatus.print_status(status, verbose=True)
            except Exception as e:
                if not args.json:
                    p.error(e)
                payload = {"online": False, "error": str(e)}
    finally:
        if ser is not None:
            try:
                reset_printer(ser)
            except Exception:
                pass  # a dead link must not mask the status we just read
            finally:
                ser.close()

    if payload is not None:
        payload["target"] = args.host or args.comport
        print(json.dumps(payload, ensure_ascii=False))
        if not payload.get("online"):
            sys.exit(1)


def selected_model(args):
    """Model code chosen with --model / config, or the default model."""
    code = getattr(args, "model_code", None)
    # Looked up rather than taken from the constant: a config entry may give
    # the default model a different model_code.
    return default_model_code() if code is None else code


def offline_geometry(p, args, tape_width):
    """Model geometry for offline rendering, with a clean error for tape widths
    the selected model does not support (18/24/36 mm are PT-P950NW only)."""
    model_code = selected_model(args)
    try:
        return geometry_from_model(model_code, tape_width)
    except ValueError as e:
        supported = ", ".join(str(w) for w in supported_tape_widths(model_code))
        p.error(
            f"{e} Choose one of {supported} mm, or select a different model "
            f"with --model (current: {model_label(model_code)})."
        )


def run_preview_fonts(p, args):
    text = " ".join(args.text_to_print) or "Sample 123"
    font_scale = args.font_scale if args.font_scale is not None else 50
    tape_width = args.tape_width if args.tape_width is not None else 12
    geometry = offline_geometry(p, args, tape_width)
    images = []

    print("=> Rendering font preview...")
    for name, font_ref in COMMON_PREVIEW_FONTS:
        try:
            font_path = resolve_font_path(font_ref)
        except Exception:
            print(f"=> Skipping {name}: font not found.")
            continue

        font_args = argparse.Namespace(**vars(args))
        font_args.fontname = font_path
        font_args.text_to_print = [text]
        font_args.fixed_length = 50
        font_args.font_scale = font_scale
        font_args.tape_width = tape_width
        font_args.lines = False
        font_args.repeat = 1
        try:
            img = render_text_label(p, font_args, geometry)
            images.append((name, img.convert("RGB")))
            print(f"=> OK {name}")
        except SystemExit:
            print(f"=> Skipping {name}: render failed.")
        except Exception as e:
            print(f"=> Skipping {name}: {e}")

    if not images:
        p.error("No font previews generated.")
    n_cols = 10
    pad = 10
    name_h = 26
    name_size = 14
    max_img_w = max(img.width for _, img in images)
    max_img_h = max(img.height for _, img in images)
    cell_w = max_img_w + pad * 2
    cell_h = name_h + max_img_h + pad * 2
    rows = [images[i:i + n_cols] for i in range(0, len(images), n_cols)]
    total_w = max(len(row) for row in rows) * cell_w
    total_h = len(rows) * cell_h
    combined = Image.new("RGB", (total_w, total_h), (210, 210, 210))
    draw = ImageDraw.Draw(combined)
    try:
        label_font = ImageFont.truetype(resolve_font_path("arial bold"), name_size)
    except Exception:
        label_font = ImageFont.load_default()

    for row_idx, row in enumerate(rows):
        for col_idx, (name, img) in enumerate(row):
            cx = col_idx * cell_w
            cy = row_idx * cell_h
            combined.paste((255, 255, 255), (cx + 1, cy + 1, cx + cell_w - 1, cy + cell_h - 1))
            try:
                name_w = draw.textlength(name, font=label_font)
            except Exception:
                name_w = len(name) * (name_size // 2)
            draw.text((cx + (cell_w - name_w) // 2, cy + pad // 2 + 2), name, fill=(20, 20, 20), font=label_font)
            combined.paste(img, (cx + (cell_w - img.width) // 2, cy + name_h + pad // 2))

    # A new name each time: in a temp folder shared with other users, a fixed one
    # could be a link that somebody else has put there.
    with tempfile.NamedTemporaryFile(
            prefix="printlabel-fonts-", suffix=".png", delete=False) as fh:
        combined.save(fh, "PNG")
        out = fh.name
    print(f'=> Saved combined font preview to "{out}".')
    try:
        combined.show()
    except Exception as e:
        print(f"=> Could not open preview image: {e}")


def run_info_command(p, args):
    """Run the options that only report something. True when one of them ran."""
    if args.history is not None:
        run_history(p, args.history)
        return True
    if args.reprint:
        apply_history_entry(p, args)
    if args.list_printers:
        print_printer_list(args._config)
        return True
    if args.pair:
        print_pairing_help()
        return True
    if args.preview_fonts:
        run_preview_fonts(p, args)
        return True
    if args.status and not args.text_to_print and args.image is None:
        run_status(p, args)
        return True

    return False


def connect_to_printer(p, args):
    """Open the printer link when this run needs one, otherwise return None."""
    ser = None
    if args._needs_printer:
        try:
            ensure_printer_target(args)
            ser = open_printer_connection(args)
        except Exception as e:
            p.error(e)

    return ser


def printer_context(p, args, ser):
    """Status, geometry, tape and whether the link answers, online or offline."""
    if ser is not None:
        print("=> Reading the printer's status...")
        try:
            status, geometry, tape_dim, readback = resolve_printer_context(ser, args)
        except (RuntimeError, ValueError, TimeoutError, OSError) as e:
            # An unidentifiable cassette, a powered-off printer or a dropped
            # link: report the advice, not a traceback.
            p.error(e)
    else:
        # Offline preview: use the default model geometry instead of
        # querying the cassette; --tape-width or config may override 12mm.
        tape_width = args.tape_width if args.tape_width else 12
        geometry = offline_geometry(p, args, tape_width)
        status, tape_dim, readback = None, None, False
    return status, geometry, tape_dim, readback


# Tape the printer feeds before and after the printed part of every label.
LEADER_AND_TRAILER_MM = 26
# Longest piece of tape one label may take.
MAX_TAPE_MM = 499


def _length_summary(mm, geometry):
    """'12.3 cm / 4.8 in, about 6.1 s' for a length in millimetres."""
    seconds = mm / geometry.print_speed_mm_per_s
    return f"{mm / 10:.1f} cm / {mm / 25.4:.1f} in, about {seconds:.1f} s"


def print_tape_usage(padded, geometry):
    """Report the label length and the tape it takes; stop if that is too long."""
    printed_mm = padded.size[1] * geometry.feed_dot_mm
    used_mm = printed_mm + LEADER_AND_TRAILER_MM
    print(f"=> Printed length: {_length_summary(printed_mm, geometry)}")
    print(f"=> Tape needed (incl. {LEADER_AND_TRAILER_MM} mm feed): "
          f"{_length_summary(used_mm, geometry)}")
    if used_mm > MAX_TAPE_MM:
        print(f"** Error: the label is too long. The printer takes at most "
              f"{MAX_TAPE_MM / 10:.1f} cm ({MAX_TAPE_MM / 25.4:.1f} in) of tape "
              f"per label; shorten the text or lower the font scale.")
        sys.exit(1)


def save_or_show(p, args, image, padded):
    """Handle -S/--save, -s/--show and -c/--show-conv.

    With -n/--no-print the run ends after the last of these that is used.
    """
    if args.save:
        print(f'=> Writing the label image to "{args.save}".')
        image.save(args.save)
        if args.no_print:
            sys.exit(0)
    if args.show:
        try:
            image.show()
        except Exception as e:
            p.error(f"Cannot display the label image: {e!r}")
        if args.no_print and not args.show_conv:
            sys.exit(0)
    if args.show_conv:
        padded.show()
        if args.no_print:
            sys.exit(0)


def label_raster(p, args, geometry):
    """Raster data of the label, from the text and options or from --image."""
    if args.image is None:
        image = render_text_label(p, args, geometry)

        # Reachable: rendering nothing at all (e.g. bare --preview) yields a
        # zero-width image, which every later step would fail on obscurely.
        if image.width == 0 or image.height == 0:
            p.error("Nothing to print: the label is empty.")

        padded = head_raster(image, geometry, args.threshold)
        print_tape_usage(padded, geometry)
        save_or_show(p, args, image, padded)
        return padded.tobytes()
    try:
        if args.raw:
            data = read_png(args.image, False, False, False)
        else:
            data = read_png(args.image, head_pins=geometry.total_pins)
    except (OSError, ValueError) as e:
        p.error(f'Cannot use image "{args.image}": {e}')

    return data


def print_copies(ser, args, data, status, geometry, tape_dim, readback):
    """Send the job once per copy; a printer problem ends the run with exit code 1."""
    for copy_number in range(1, args.copies + 1):
        if args.copies > 1:
            print(f"=> Printing copy {copy_number} of {args.copies}...")
        try:
            do_print_job(
                ser,
                args,
                data,
                status=status,
                geometry=geometry,
                tape_dim=tape_dim,
                readback=readback,
            )
        except PrinterNotReady as e:
            print(f"** {e} Refusing to continue.")
            sys.exit(1)
        except PrintFailed as e:
            print(f"** {e}")
            sys.exit(1)
        except (TimeoutError, ConnectionError) as e:
            print(f"** Lost contact with the printer: {e}")
            sys.exit(1)


def main():
    # Redirected output on Windows uses the ANSI code page, which has no emoji:
    # print "?" for them instead of stopping with a UnicodeEncodeError.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    p, args = parse_args()

    if run_info_command(p, args):
        return

    ser = connect_to_printer(p, args)

    try:
        status, geometry, tape_dim, readback = printer_context(p, args, ser)
        data = label_raster(p, args, geometry)

        # A real check: assert disappears under python -O.
        if not data:
            p.error("No printable raster data was produced.")
        if ser is None:
            print("=> Preview mode: not sending anything to the printer.")
            return
        print_copies(ser, args, data, status, geometry, tape_dim, readback)
        if args.no_feed and not args.no_print:
            print("=> The label is still in the printer, because feeding is off. The next label"
                  " or a feed (--feed) brings it out.")
        if not args.no_print and not args.no_history:
            append_history(args)
    finally:
        if ser is not None:
            # Close even when the reset write fails on a dropped connection,
            # so the port is not leaked and the original error survives.
            try:
                reset_printer(ser)
            finally:
                ser.close()


if __name__ == "__main__":
    main()
