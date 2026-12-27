"""The command-line options and how they combine with the config file."""
import argparse
import sys
import textwrap
from pathlib import Path

from . import __version__
from .config import apply_config_defaults, load_config, write_default_config
from .discovery import looks_like_serial_port
from .fonts import looks_like_font
from .printer.profiles import (
    model_choice_names,
    model_code_from_name,
    model_label,
    refresh_models,
    supported_tape_widths,
)


_DESCRIPTION = """\
Render text, images, QR codes and barcodes as a label and print it on a
Brother P-touch printer over Bluetooth/serial or the network.

Text can be given in two ways:
  printlabel [options] TEXT...                    (font via --font)
  printlabel [options] COM_PORT FONT_NAME TEXT... (older form)
The TEXT arguments are joined with spaces; a literal \\n in the text starts a
new line."""

_EPILOG = """\
Examples:
  printlabel "Hello world"              one line, printer found automatically
  printlabel --preview -l "Top\\nBottom" two lines with guides, no printer
  printlabel --host 192.0.2.10 --model pt-p950nw "Rack 4"
                                        network printer
  printlabel --qr https://example.org "Scan me"
  printlabel --status --json            printer state as JSON

Defaults for most options can be kept in a JSON config file (see --config and
--write-config)."""


class _HelpFormatter(argparse.RawDescriptionHelpFormatter):
    """Keeps option names such as --tape-width whole when wrapping help text."""

    def _split_lines(self, text, width):
        text = self._whitespace_matcher.sub(" ", text).strip()
        return textwrap.wrap(text, width, break_on_hyphens=False)


def build_parser():
    """Build the argparse parser for the printlabel command line."""
    p = argparse.ArgumentParser(
        prog="printlabel",
        description=_DESCRIPTION,
        epilog=_EPILOG,
        formatter_class=_HelpFormatter,
    )
    p.add_argument(
        "--version", action="version", version=f"printlabel {__version__}",
        help="show the program version and exit",
    )
    p.add_argument(
        "positionals", nargs="*", metavar="TEXT",
        help="label text (write \\n for a line break); the older form puts "
             "COM_PORT and FONT_NAME in front of the text",
    )

    # -- where the printer is and what it is ------------------------------
    conn = p.add_argument_group("printer and connection")
    conn.add_argument(
        "--host", metavar="HOST",
        help="hostname or IP address of a network printer (raw TCP)",
    )
    conn.add_argument(
        "--comport", "--serial-port", metavar="PORT",
        help="serial or Bluetooth RFCOMM device, e.g. COM7 or /dev/rfcomm0; "
             "detected automatically when left out",
    )
    conn.add_argument(
        "--port", type=int, default=9100, metavar="N",
        help="TCP port of the network printer (default: %(default)s)",
    )
    conn.add_argument(
        "--model", metavar="NAME",
        help="printer model for offline rendering and for the tape geometry "
             "when the printer does not report it; built in: "
             + ", ".join(model_choice_names())
             + ", plus any model defined under \"printers\" in the config "
               "file. By default the model is taken from the printer's status",
    )
    conn.add_argument(
        "--tape-width", type=int, metavar="MM",
        help="tape width in mm; used offline, as the fallback when a network "
             "printer sends no status, and for third-party tapes the printer "
             "cannot identify",
    )
    conn.add_argument(
        "--ignore-media-error", action="store_true",
        help="print even though the printer reports \"media not loaded\" or "
             "\"replace media\", as it does for third-party cassettes without "
             "Brother's ID; combine with --tape-width. Other errors still stop "
             "the job",
    )

    # Settings that come from the config file
    cfg = p.add_argument_group("configuration")
    cfg.add_argument(
        "--font", dest="fontname", metavar="FONT",
        help="font name or path to a font file (default: from the config "
             "file, otherwise arial.ttf)",
    )
    cfg.add_argument(
        "--config", metavar="FILE",
        help="JSON file with default settings; when left out, "
             "./printlabel.config.json and then ~/.printlabel.json are used "
             "if they exist",
    )
    cfg.add_argument(
        "--write-config", metavar="FILE",
        help="write a starter config file to FILE and exit",
    )

    # -- what to do --------------------------------------------------------
    cmd = p.add_argument_group("commands")
    cmd.add_argument(
        "--status", action="store_true",
        help="show the printer and cassette status and exit",
    )
    cmd.add_argument(
        "--json", action="store_true",
        help="with --status: write JSON to stdout and progress messages to "
             "stderr; an unreachable printer yields {\"online\": false, ...} "
             "and exit code 1",
    )
    cmd.add_argument(
        "--list-printers", action="store_true",
        help="list the serial printers found and the configured network printer",
    )
    cmd.add_argument(
        "--pair", action="store_true",
        help="explain how to pair the printer over Bluetooth on this platform",
    )
    cmd.add_argument(
        "--feed", action="store_true",
        help="advance the tape without printing any text",
    )
    cmd.add_argument(
        "--print", dest="print_label", action="store_true",
        help="print the label; optional, since giving text prints anyway",
    )
    cmd.add_argument(
        "--preview", action="store_true",
        help="render the label without connecting to a printer",
    )
    cmd.add_argument(
        "--preview-fonts", action="store_true",
        help="render one image with a sample line in each of several common fonts",
    )
    cmd.add_argument(
        "--copies", type=int, default=1, metavar="N",
        help="how many copies to print (default: %(default)s)",
    )

    hist = p.add_argument_group("history")
    hist.add_argument(
        "--history", type=int, nargs="?", const=10, metavar="N",
        help="list the N most recent labels and exit (N defaults to 10)",
    )
    hist.add_argument(
        "--reprint", type=int, metavar="N",
        help="print history entry N again with the settings stored for it "
             "(1 is the newest)",
    )
    hist.add_argument(
        "--no-history", action="store_true",
        help="do not add this label to the history",
    )

    # -- what goes on the label --------------------------------------------
    content = p.add_argument_group("content")
    content.add_argument(
        "-u", "--unicode", action="store_true",
        help="decode Unicode escape sequences in the text",
    )
    content.add_argument(
        "-i", "--image", metavar="FILE",
        help="print this image file as it is; text and font are ignored",
    )
    content.add_argument(
        "-M", "--merge", action="append", metavar="FILE",
        help="place an image in front of the text; may be repeated and works "
             "without text",
    )
    content.add_argument(
        "--qr", metavar="TEXT",
        help="place a QR code with TEXT in front of the label text (requires "
             "the qrcode package); works without text",
    )
    content.add_argument(
        "--barcode", metavar="TEXT",
        help="place a Code 128 barcode with TEXT (printable ASCII) in front of "
             "the label text, after the QR code if there is one; works "
             "without text",
    )
    content.add_argument(
        "-R", "--resize", type=float, default=1.0, metavar="FACTOR",
        help="additional scale factor for merged images (default: %(default)s)",
    )
    content.add_argument(
        "-X", "--x-merge", type=int, default=0, metavar="DOTS",
        help="shift merged images to the right (default: %(default)s)",
    )
    content.add_argument(
        "-Y", "--y-merge", type=int, metavar="DOTS",
        help="shift merged images down; without it they are aligned with the "
             "top of the printable area",
    )

    # -- how the text looks ------------------------------------------------
    look = p.add_argument_group("layout and appearance")
    look.add_argument(
        "--fill-color", dest="fill", default="black", metavar="COLOR",
        help="text colour (default: %(default)s)",
    )
    look.add_argument(
        "--stroke-fill", metavar="COLOR",
        help="colour of the text outline",
    )
    look.add_argument(
        "--stroke-width", type=int, default=0, metavar="N",
        help="width of the text outline (default: %(default)s)",
    )
    look.add_argument(
        "--text-length", type=int, metavar="MM",
        help="stretch the text horizontally to this length",
    )
    look.add_argument(
        "--font-scale", type=float, metavar="PERCENT",
        help="scale the automatically chosen font size by this percentage",
    )
    look.add_argument(
        "--fixed-font-size", type=int, metavar="SIZE",
        help="use this font size instead of fitting the text to the tape",
    )
    look.add_argument(
        "--fixed-length", type=int, metavar="MM",
        help="pad a shorter label with blank tape to exactly this length",
    )
    look.add_argument(
        "--align", choices=("left", "center", "right"), default=None,
        help="align the lines of the text with each other, and the label within "
             "--fixed-length (default: left)",
    )
    look.add_argument(
        "--h-padding", type=int, default=5, metavar="DOTS",
        help="blank space to the left and right of the text "
             "(default: %(default)s)",
    )
    look.add_argument(
        "--v-shift", type=int, default=0, metavar="DOTS",
        help="move the text up (negative) or down (positive) "
             "(default: %(default)s)",
    )
    look.add_argument(
        "-p", "--line-spacing", type=float, default=1.2, metavar="FACTOR",
        help="distance between lines as a multiple of the line height "
             "(default: %(default)s)",
    )
    look.add_argument(
        "--emoji-font", metavar="FILE",
        help="monochrome emoji font (default: the bundled Noto Emoji); an "
             "empty string disables emoji",
    )
    look.add_argument(
        "--repeat", type=int, default=1, metavar="N",
        help="lay out N copies of the label side by side on one strip "
             "(default: %(default)s)",
    )
    look.add_argument(
        "--white-level", type=int, default=240, metavar="N",
        help="grey level from which a pixel of a merged image is treated as "
             "background when cropping (default: %(default)s)",
    )
    look.add_argument(
        "--threshold", type=int, default=75, metavar="N",
        help="cut-off for the conversion to black and white "
             "(default: %(default)s)",
    )

    # -- what happens with the rendered image ------------------------------
    out = p.add_argument_group("output and print job")
    out.add_argument(
        "-l", "--lines", action="store_true",
        help="draw guides: inch and cm scales, the printable area (dotted "
             "red) and the tape edges (cyan)",
    )
    out.add_argument(
        "-s", "--show", action="store_true",
        help="display the rendered image; together with -n the run ends there",
    )
    out.add_argument(
        "-c", "--show-conv", action="store_true",
        help="display the image as converted for the print head; together "
             "with -n the run ends there",
    )
    out.add_argument(
        "-S", "--save", metavar="FILE",
        help="save the rendered image as a PNG file",
    )
    out.add_argument(
        "-n", "--no-print", action="store_true",
        help="send the setup and image data but leave out the print command",
    )
    out.add_argument(
        "-F", "--no-feed", action="store_true",
        help="do not feed the tape after printing, so labels can be chained",
    )
    out.add_argument(
        "-a", "--auto-cut", action="store_true",
        help="cut the tape automatically; models without a cutter print a "
             "cut mark instead",
    )
    out.add_argument(
        "-m", "--end-margin", type=int, default=0, metavar="DOTS",
        help="margin at the end of the label (default: %(default)s)",
    )
    out.add_argument(
        "-r", "--raw", action="store_true",
        help="send the -i image as it is, without any processing",
    )
    out.add_argument(
        "-C", "--no-compression", action="store_true",
        help="send the raster data uncompressed",
    )
    return p


def parse_args(argv=None):
    """Parse argv (defaults to sys.argv[1:]).

    Taking an explicit list lets callers — the GUI's in-process preview —
    parse without swapping sys.argv, which is a process-wide global and so
    cannot be done safely from a worker thread.
    """
    p = build_parser()
    args = p.parse_args(argv)
    if args.write_config:
        target = write_default_config(args.write_config)
        print(f'Wrote starter config to "{target}".')
        sys.exit(0)

    try:
        config = load_config(args.config)
    except Exception as e:
        p.error(e)

    # Printer models the config adds or overrides, before --model is resolved.
    # Parsing can happen repeatedly and concurrently in the GUI process, so the
    # reload is one atomic step: no other thread sees a half-loaded registry.
    try:
        refresh_models(config)
    except ValueError as e:
        p.error(f'Invalid "printers" section in the config file: {e}')

    positionals = list(args.positionals)
    del args.positionals

    explicit_action = (
        args.status or args.list_printers or args.pair or args.feed or
        args.print_label or args.preview or args.preview_fonts or
        args.history is not None or args.reprint
    )

    if args.host:
        args.comport = None
        if args.fontname is None and positionals and looks_like_font(positionals[0]) and len(positionals) > 1:
            args.fontname = positionals.pop(0)
        args.text_to_print = positionals
    else:
        # With an explicit action (e.g. the GUI's --print/--preview) the caller
        # states port and font as options, so label text that happens to look
        # like a port ("COM7", "none") must stay text.
        if (args.comport is None and positionals and not explicit_action
                and looks_like_serial_port(positionals[0])):
            args.comport = positionals.pop(0)
            if args.fontname is None and positionals:
                args.fontname = positionals.pop(0)
        elif args.fontname is None and positionals and looks_like_font(positionals[0]) and len(positionals) > 1:
            args.fontname = positionals.pop(0)
        args.text_to_print = positionals

    apply_config_defaults(args, config)
    args.align = args.align or "left"

    try:
        args.model_code = model_code_from_name(args.model)
    except ValueError as e:
        p.error(e)
    if args.tape_width is not None and args.tape_width < 1:
        p.error("--tape-width must be a positive number of millimetres.")
    if args.model_code is not None and args.tape_width is not None:
        supported = supported_tape_widths(args.model_code)
        if args.tape_width not in supported:
            p.error(
                f"{model_label(args.model_code)} does not support "
                f"{args.tape_width}mm tape. Supported widths: "
                + ", ".join(str(w) for w in supported) + "mm."
            )

    if args.comport and args.comport.strip().lower() == "none":
        # Legacy dummy port used by older wrappers to render without a
        # printer: treat it as an offline preview instead of a real port.
        args.comport = None
        args.preview = True

    if args.emoji_font == "":
        args.emoji_font = None
    elif args.emoji_font is None:
        for candidate in (
            Path(__file__).resolve().parent / "data" / "NotoEmoji-Regular.ttf",
            Path.cwd() / "NotoEmoji-Regular.ttf",
        ):
            if candidate.is_file():
                args.emoji_font = str(candidate)
                break

    if args.fontname is None:
        args.fontname = "arial.ttf"
    if args.copies < 1:
        p.error("--copies must be at least 1.")
    if args.font_scale is not None and args.font_scale <= 0:
        # 0 used to be silently treated as "no scaling"; negatives crashed
        # inside ImageFont.truetype.
        p.error("--font-scale must be greater than 0 (percent).")
    if args.preview:
        args.no_print = True
        if not args.save:
            args.show = True
    # Feed with nothing to render prints a throwaway dot so the tape moves.
    # Every source of content has to be checked here: injecting the dot into a
    # QR-, barcode- or merge-only job would lengthen the label and add a stray
    # glyph the preview never showed.
    if (args.feed and not args.text_to_print and args.image is None
            and not args.qr and not args.barcode and not args.merge):
        args.text_to_print = ["."]
        args.font_scale = 1
        args.no_feed = False
        args.no_history = True  # the feed dummy label is not a real print

    args._config = config
    args._needs_printer = not (args.preview or args.preview_fonts or args.list_printers or args.pair)
    if (not explicit_action and not args.text_to_print and args.image is None
            and not args.qr and not args.barcode and not args.merge):
        p.error("TEXT_TO_PRINT is required unless using --status, --feed, --qr, --barcode, --merge, --preview-fonts, --list-printers, or --pair.")

    return p, args
