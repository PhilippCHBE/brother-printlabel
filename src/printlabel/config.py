"""Config files: where they are found and how they fill in option defaults."""
import json
import os
from pathlib import Path

DEFAULT_CONFIG_NAMES = ("printlabel.config.json", ".printlabel.json")


def default_config_paths():
    """Config files searched when --config is not given.

    Resolved per call, not at import time, and overridable with
    PRINTLABEL_CONFIG (like PRINTLABEL_HISTORY) so a test run or a script can
    be isolated from the user's own configuration.
    """
    override = os.environ.get("PRINTLABEL_CONFIG")
    if override:
        return [Path(override)]
    return [
        Path.cwd() / DEFAULT_CONFIG_NAMES[0],
        Path.home() / DEFAULT_CONFIG_NAMES[1],
    ]


def config_source(path=None):
    """The config file actually in use, or the one that would be written.

    Kept separate from load_config() so the returned settings stay exactly what
    the file contains — a private "_path" key used to ride along in them and
    had to be stripped again before saving.
    """
    paths = [Path(path)] if path else default_config_paths()
    for candidate in paths:
        if candidate.exists():
            return candidate
    return paths[-1]


def load_config(path=None):
    paths = [Path(path)] if path else default_config_paths()
    for candidate in paths:
        if not candidate.exists():
            continue
        try:
            with candidate.open("r", encoding="utf-8") as fh:
                data = json.load(fh)
            if not isinstance(data, dict):
                raise ValueError("config root must be a JSON object")
            return data
        except Exception as e:
            raise RuntimeError(f'Cannot read config "{candidate}": {e}') from e
    return {}


def write_default_config(path):
    """Write a starter config: the defaults, plus the printer definitions.

    The "printers" block spells out the built-in models, so it doubles as the
    schema for adding your own: copy an entry, rename it, and adjust. Keys
    starting with "_" are ignored, which is how the notes below survive.
    """
    from .printer.profiles import BUILTIN_MODELS

    printers = {
        "_note": "Add printers here. tape_widths maps tape width in mm to the "
                 "printable height in dots. Redefining a built-in name (e.g. "
                 "pt-p300bt) overrides only the fields you list — handy for "
                 "calibrating feed_dot_mm against your own unit. Each model_code "
                 "and label must be unique; omit model_code for a second profile "
                 "of the same printer.",
        "_pinning": "The built-ins below are written out in full so they double "
                    "as the schema. Every field listed here overrides the value "
                    "in the code, so delete the ones you are not changing if you "
                    "want later versions of printlabel to correct them.",
    }
    for key, spec in BUILTIN_MODELS.items():
        printers[key] = {
            "label": spec["label"],
            "model_code": spec["model_code"],
            "connection": spec["connection"],
            "total_pins": spec["total_pins"],
            # Written at full precision on purpose: rounding tape_dots_per_mm
            # to 6 places moves 86/12 across a rounding boundary and changes
            # the 9mm canvas height, so the starter config would silently
            # print differently from the built-in defaults.
            "feed_dot_mm": spec["feed_dot_mm"],
            "tape_dots_per_mm": spec["tape_dots_per_mm"],
            "print_speed_mm_per_s": spec["print_speed_mm_per_s"],
            "tape_widths": {str(width): dots
                            for width, dots in sorted(spec["printable_heights"].items())},
        }

    config = {
        "font": "calibri.ttf",
        "font_scale": 50,
        "no_feed": False,
        "model": "auto",
        "tape_width": 12,
        "serial_port": "auto",
        "host": None,
        "tcp_port": 9100,
        "ignore_media_error": False,
        "emoji_font": "NotoEmoji-Regular.ttf",
        "align": "left",
        "theme": "light",
        "language": "en",
        "printers": printers,
    }
    target = Path(path).expanduser()
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as fh:
        json.dump(config, fh, indent=2)
        fh.write("\n")
    return target


def apply_config_defaults(args, config):
    if not config:
        return
    if getattr(args, "fontname", None) is None and config.get("font"):
        args.fontname = config["font"]
    if args.comport is None and config.get("serial_port") not in (None, "auto"):
        args.comport = config["serial_port"]
    if args.host is None and config.get("host"):
        args.host = config["host"]
    if args.port == 9100 and config.get("tcp_port"):
        args.port = int(config["tcp_port"])
    if args.tape_width is None and config.get("tape_width"):
        args.tape_width = int(config["tape_width"])
    if getattr(args, "model", None) is None and config.get("model"):
        args.model = config["model"]
    if not getattr(args, "ignore_media_error", False) and config.get("ignore_media_error"):
        args.ignore_media_error = True
    if getattr(args, "align", None) is None:
        if config.get("align") in ("left", "center", "right"):
            args.align = config["align"]
        elif config.get("center_text"):
            # The setting before 2.0.0, which could only centre.
            args.align = "center"
    if args.font_scale is None and config.get("font_scale") is not None:
        args.font_scale = float(config["font_scale"])
    if args.emoji_font is None and config.get("emoji_font"):
        args.emoji_font = config["emoji_font"]
    if not args.no_feed and config.get("no_feed") and not args.feed:
        args.no_feed = True
