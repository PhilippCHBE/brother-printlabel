"""The history of printed labels, kept as JSON lines."""
import json
import os
from pathlib import Path

from .printer.profiles import model_code_from_name

# Settings stored with every printed label so it can be reprinted later.
HISTORY_SETTINGS = (
    "text_to_print", "fontname", "font_scale", "model", "tape_width", "qr", "barcode", "repeat",
    "copies", "no_feed", "auto_cut", "end_margin", "h_padding", "v_shift",
    "line_spacing", "align", "text_length", "fill", "stroke_fill",
    "stroke_width", "unicode", "merge", "image", "fixed_length",
    "fixed_font_size", "emoji_font", "no_compression", "raw", "ignore_media_error",
)


HISTORY_MAX_ENTRIES = 500

# Names these settings had in history files written before 2.0.0.
RENAMED_SETTINGS = {
    "fixed_width": "fixed_length",
    "text_size": "text_length",
    "nocomp": "no_compression",
}


def history_path():
    return Path(
        os.environ.get("PRINTLABEL_HISTORY", str(Path.home() / ".printlabel_history.jsonl"))
    )


def write_history(entries):
    """Replace the history file with entries (oldest first), capped."""
    path = history_path()
    trimmed = list(entries)[-HISTORY_MAX_ENTRIES:]
    with path.open("w", encoding="utf-8") as fh:
        for entry in trimmed:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return trimmed


def append_history(args):
    """Record a printed label (timestamp + settings) in the history file."""
    from datetime import datetime

    record = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "settings": {key: getattr(args, key, None) for key in HISTORY_SETTINGS},
    }
    try:
        entries = load_history()
        entries.append(record)
        write_history(entries)
    except Exception as e:
        print(f"Warning: could not write history file {history_path()}: {e}")


def load_history(limit=None):
    """Return history entries, oldest first (optionally only the last limit)."""
    path = history_path()
    if not path.exists():
        return []
    entries = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            entries.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    for entry in entries:
        settings = entry.get("settings") if isinstance(entry, dict) else None
        if isinstance(settings, dict):
            for old, new in RENAMED_SETTINGS.items():
                if old in settings:
                    settings.setdefault(new, settings.pop(old))
            if "center_text" in settings:
                centred = settings.pop("center_text")
                settings.setdefault("align", "center" if centred else "left")
    # limit=None means "everything"; a limit of 0 must return nothing, not
    # everything (entries[-0:] is the whole list).
    if limit is None:
        return entries
    return entries[-limit:] if limit > 0 else []


def describe_history_entry(entry):
    settings = entry.get("settings", {})
    text = " ".join(settings.get("text_to_print") or [])
    parts = [f'"{text}"' if text else "(no text)"]
    if settings.get("qr"):
        parts.append(f'qr="{settings["qr"]}"')
    if settings.get("barcode"):
        parts.append(f'barcode="{settings["barcode"]}"')
    font =settings.get("fontname") or "?"
    parts.append(f"font={Path(font).stem}")
    if settings.get("font_scale") is not None:
        parts.append(f"scale={settings['font_scale']:g}")
    if settings.get("tape_width"):
        parts.append(f"tape={settings['tape_width']}mm")
    if (settings.get("repeat") or 1) > 1:
        parts.append(f"x{settings['repeat']}")
    if (settings.get("copies") or 1) > 1:
        parts.append(f"copies={settings['copies']}")
    return " ".join(parts)


def run_history(p, limit):
    if limit is not None and limit < 1:
        p.error("--history N must be at least 1.")
    entries = load_history()
    if not entries:
        print(f"No print history yet ({history_path()}).")
        return
    print(f"Last {min(limit, len(entries))} of {len(entries)} printed labels"
          f" (1 = most recent, reprint with --reprint N):")
    for index, entry in enumerate(reversed(entries[-limit:]), start=1):
        print(f"{index:3}  {entry.get('timestamp', '?'):19}  {describe_history_entry(entry)}")


def apply_history_entry(p, args):
    """Apply the settings of history entry N (1 = most recent) to args."""
    entries = load_history()
    if not entries:
        p.error(f"No print history yet ({history_path()}).")
    if not 1 <= args.reprint <= len(entries):
        p.error(f"--reprint {args.reprint} is out of range (history has {len(entries)} entries).")
    entry = entries[-args.reprint]
    for key, value in entry.get("settings", {}).items():
        if key in HISTORY_SETTINGS:
            setattr(args, key, value)
    # model_code was derived in parse_args, before this restored args.model.
    try:
        args.model_code = model_code_from_name(args.model)
    except ValueError as e:
        p.error(e)
    print(f"=> Reprinting label from {entry.get('timestamp', '?')}: {describe_history_entry(entry)}")
