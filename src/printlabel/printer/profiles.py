import threading
from dataclasses import dataclass

from .protocol import ptstatus


PT_P300BT_MODEL = 0x72
PT_P950NW_MODEL = 0x70

PT_P300BT_PRINTABLE_HEIGHTS = {
    4: 21,
    6: 32,
    9: 48,
    12: 64,
}

PT_P950NW_PRINTABLE_HEIGHTS = {
    4: 48,
    6: 64,
    9: 106,
    12: 150,
    18: 234,
    24: 320,
    36: 454,
}


@dataclass(frozen=True)
class PrinterGeometry:
    model_code: int
    model_name: str
    tape_width_mm: int
    total_pins: int
    printable_height: int
    tape_height: int
    image_height: int
    feed_dot_mm: float
    print_speed_mm_per_s: float = 20.0

    @property
    def bytes_per_line(self):
        return self.total_pins // 8


BUILTIN_MODELS = {
    "pt-p300bt": {
        "label": "PT-P300BT",
        "model_code": PT_P300BT_MODEL,
        "connection": "serial",
        "total_pins": 128,
        "printable_heights": PT_P300BT_PRINTABLE_HEIGHTS,
        # Two different dot pitches on purpose. Along the tape (feed direction)
        # 0.149 mm/dot is the empirical value that makes the printed length
        # match reality; across the tape 86 dots per 12 mm is what the print
        # head actually covers. Both differ from the nominal 180 dpi
        # (0.1411 mm), so length estimates carry a few percent of error.
        "feed_dot_mm": 0.149,
        "tape_dots_per_mm": 86.0 / 12.0,
        "print_speed_mm_per_s": 20.0,
    },
    "pt-p950nw": {
        "label": "PT-P950NW",
        "model_code": PT_P950NW_MODEL,
        "connection": "network",
        "total_pins": 560,
        "printable_heights": PT_P950NW_PRINTABLE_HEIGHTS,
        "feed_dot_mm": 25.4 / 360.0,
        "tape_dots_per_mm": 360.0 / 25.4,
        "print_speed_mm_per_s": 20.0,
    },
}

# Keep the protocol module's built-in names as the base for status output.
# Configured models are mirrored into that table by _sync_status_models(), so
# human-readable and JSON status use the same labels as geometry selection.
BUILTIN_STATUS_MODELS = dict(ptstatus.MODELS)

# The live registry: the built-ins above, plus whatever the config file adds
# or overrides. Ordered, because the GUI lists models in this order.
MODELS = {key: dict(spec) for key, spec in BUILTIN_MODELS.items()}

# The registry is process-wide and reloaded on every parse_args(), which the
# GUI calls from its preview worker while the Tk main thread reads the same
# dict. Every read and every write goes through this lock. It is re-entrant
# because loading nests: refresh -> register_model -> _sync_status_models.
_REGISTRY_LOCK = threading.RLock()

DEFAULT_MODEL_KEY = "pt-p300bt"
DEFAULT_MODEL = PT_P300BT_MODEL

REQUIRED_MODEL_FIELDS = ("total_pins", "tape_widths")


def _sync_status_models():
    ptstatus.MODELS.clear()
    ptstatus.MODELS.update(BUILTIN_STATUS_MODELS)
    for spec in MODELS.values():
        code = spec["model_code"]
        if 0 <= code <= 0xFF:
            ptstatus.MODELS[code] = spec["label"]


def reset_models():
    """Drop config-defined models and restore the built-in definitions."""
    with _REGISTRY_LOCK:
        MODELS.clear()
        MODELS.update({key: dict(spec) for key, spec in BUILTIN_MODELS.items()})
        _sync_status_models()


def refresh_models(config):
    """Reload the registry from a config dict, atomically.

    reset + load as two separate calls would leave a window in which another
    thread sees the built-ins only, so callers must use this instead.
    Returns the list of keys the config added or overrode; on error the
    previous registry is left in place.
    """
    with _REGISTRY_LOCK:
        snapshot = {key: dict(spec) for key, spec in MODELS.items()}
        reset_models()
        try:
            return load_models_from_config(config)
        except Exception:
            MODELS.clear()
            MODELS.update(snapshot)
            _sync_status_models()
            raise


def model_keys():
    with _REGISTRY_LOCK:
        return list(MODELS)


def model_choices():
    """(key, model_code, label, connection) per model, in listing order."""
    with _REGISTRY_LOCK:
        return tuple(
            (key, spec["model_code"], spec["label"], spec.get("connection", "serial"))
            for key, spec in MODELS.items()
        )


def model_choice_names():
    """CLI values accepted by --model (plus "auto")."""
    return ["auto"] + model_keys()


def normalize_key(name):
    return str(name).strip().lower().replace("_", "-").replace(" ", "-")


def model_code_from_name(name):
    """Map a --model value / GUI label to a model code ("auto" -> None)."""
    if name is None:
        return None
    key = normalize_key(name)
    if key in ("", "auto"):
        return None
    with _REGISTRY_LOCK:
        if key in MODELS:
            return MODELS[key]["model_code"]
        for spec in MODELS.values():
            if normalize_key(spec["label"]) == key:
                return spec["model_code"]
    raise ValueError(
        f'--model: unknown printer "{name}". Choose one of: '
        + ", ".join(model_choice_names())
        + '. Further models can be defined under "printers" in the config file.'
    )


def model_code_for_key(key, default=None):
    """The code currently registered for a built-in key, e.g. "pt-p950nw".

    Config entries may override a built-in's model_code, so code that needs a
    specific model must look it up here rather than use the module constant.
    """
    with _REGISTRY_LOCK:
        spec = MODELS.get(normalize_key(key))
    return spec["model_code"] if spec else default


def default_model_code():
    """Code of the model used when nothing else selects one."""
    return model_code_for_key(DEFAULT_MODEL_KEY, DEFAULT_MODEL)


def spec_for_code(model_code):
    with _REGISTRY_LOCK:
        for spec in MODELS.values():
            if spec["model_code"] == model_code:
                return spec
    return None


def model_label(model_code):
    spec = spec_for_code(model_code)
    if spec is not None:
        return spec["label"]
    return ptstatus.MODELS.get(model_code, f"Unknown (0x{model_code:02x})")


def supported_tape_widths(model_code):
    """Tape widths (mm) the given model can print, smallest first."""
    spec = spec_for_code(model_code)
    if spec is None:
        return ()
    return tuple(sorted(spec["printable_heights"]))


def default_link(model_code):
    """How this model is normally reached: "serial" or "network"."""
    spec = spec_for_code(model_code)
    return spec.get("connection", "serial") if spec else "serial"


def _positive_number(definition, key, name, required=True, default=None):
    if key not in definition:
        if required:
            raise ValueError(f'printer "{name}": "{key}" is required.')
        return default
    try:
        value = float(definition[key])
    except (TypeError, ValueError):
        raise ValueError(f'printer "{name}": "{key}" must be a number.') from None
    if value <= 0:
        raise ValueError(f'printer "{name}": "{key}" must be greater than 0.')
    return value


def _whole_number(value, field, name, allow_hex=False):
    """Parse an integer without silently truncating fractional JSON values."""
    try:
        if isinstance(value, bool):
            raise ValueError
        if isinstance(value, str):
            base = 16 if allow_hex and value.lower().startswith("0x") else 10
            parsed = int(value, base)
        elif isinstance(value, int):
            parsed = value
        elif isinstance(value, float) and value.is_integer():
            parsed = int(value)
        else:
            raise ValueError
    except (TypeError, ValueError):
        kind = "a whole number"
        if allow_hex:
            kind += ' (decimal or e.g. "0x72")'
        raise ValueError(
            f'printer "{name}": "{field}" must be {kind} (got {value!r}).'
        ) from None
    return parsed


def _free_private_code():
    """A model code outside the one-byte range no other entry is using."""
    taken = {spec["model_code"] for spec in MODELS.values()}
    code = 0x100
    while code in taken:
        code += 1
    return code


def _check_unique(key, field, value, name, hint, shown=None):
    """Refuse a model_code or label a different entry already claims.

    Both are used to look models up, and the lookup returns the first match,
    so a duplicate would silently print with the other printer's geometry.
    Redefining an entry under its own key is the documented way to calibrate
    a built-in, so the entry's own key never counts as a collision.
    """
    for other_key, spec in MODELS.items():
        if other_key != key and spec[field] == value:
            raise ValueError(
                f'printer "{name}": "{field}" {shown or repr(value)} is already '
                f'used by "{other_key}". {hint}')


def register_model(name, definition):
    """Add or override one printer model. Returns its normalized key.

    definition keys:
      tape_widths          {mm: printable height in dots}   (required)
      total_pins           print-head width in dots         (required)
      label                shown in the GUI                 (default: name)
      model_code           byte the printer reports         (default: derived)
      connection           "serial" | "network"             (default: serial)
      feed_dot_mm          dot pitch along the tape         (default: 25.4/180)
      tape_dots_per_mm     dots across the tape per mm      (default: from head)
      print_speed_mm_per_s used for the time estimate       (default: 20)
    """
    key = normalize_key(name)
    if not key:
        raise ValueError("printer entries need a name.")
    if not isinstance(definition, dict):
        raise ValueError(f'printer "{name}": definition must be a JSON object.')

    with _REGISTRY_LOCK:
        spec = _build_spec(key, name, definition)
        _check_unique(
            key, "model_code", spec["model_code"], name,
            'Leave "model_code" out to have a private code assigned instead.',
            shown=f'0x{spec["model_code"]:02x}')
        _check_unique(
            key, "label", spec["label"], name,
            "Labels identify printers in the GUI, so give this one its own.")
        MODELS[key] = spec
        _sync_status_models()
    return key


def _build_spec(key, name, definition):
    """Validate one printer definition into a registry entry.

    Fields the definition leaves out fall back to the entry already registered
    under this key, so redefining a built-in overrides only what it lists.
    Call with _REGISTRY_LOCK held.
    """
    base = dict(MODELS.get(key) or {})
    missing = [f for f in REQUIRED_MODEL_FIELDS
               if f not in definition and not base]
    if missing:
        raise ValueError(
            f'printer "{name}": missing required field(s) {", ".join(missing)}.')

    heights = base.get("printable_heights")
    if "tape_widths" in definition:
        raw = definition["tape_widths"]
        if not isinstance(raw, dict) or not raw:
            raise ValueError(
                f'printer "{name}": "tape_widths" must be a non-empty object '
                'mapping tape width in mm to printable height in dots.')
        heights = {}
        for width, height in raw.items():
            width_mm = _whole_number(width, "tape_widths width", name)
            dots = _whole_number(height, "tape_widths height", name)
            if width_mm <= 0 or dots <= 0:
                raise ValueError(
                    f'printer "{name}": tape width and printable height must '
                    'be greater than 0.')
            heights[width_mm] = dots

    total_pins = definition.get("total_pins", base.get("total_pins"))
    total_pins = _whole_number(total_pins, "total_pins", name)
    if total_pins <= 0 or total_pins % 8:
        raise ValueError(
            f'printer "{name}": "total_pins" must be a positive multiple of 8 '
            f'(got {total_pins}).')

    tallest = max(heights.values())
    if tallest > total_pins:
        raise ValueError(
            f'printer "{name}": printable height {tallest} dots exceeds the '
            f'{total_pins}-dot print head.')

    if definition.get("model_code") is not None:
        # A printer reports its model in one status byte, so a code the user
        # writes down has to fit in one.
        model_code = _whole_number(definition["model_code"], "model_code", name,
                                   allow_hex=True)
        if not 0 <= model_code <= 0xFF:
            raise ValueError(
                f'printer "{name}": "model_code" must fit in one byte '
                f'(0..255; got {model_code}).')
    elif base.get("model_code") is not None:
        # Keep the code this key already has, private ones included, so that
        # re-registering an entry does not move it.
        model_code = base["model_code"]
    else:
        # No reported code: use a private value above the one-byte range so it
        # never collides with a real printer. Allocated by scanning, not by
        # hash(), which is salted per process and only has 255 buckets.
        model_code = _free_private_code()

    feed_dot_mm = _positive_number(definition, "feed_dot_mm", name, required=False,
                                   default=base.get("feed_dot_mm", 25.4 / 180.0))
    tape_dots_per_mm = _positive_number(
        definition, "tape_dots_per_mm", name, required=False,
        default=base.get("tape_dots_per_mm"))
    if tape_dots_per_mm is None:
        widest = max(heights)
        tape_dots_per_mm = heights[widest] / widest
    speed = _positive_number(definition, "print_speed_mm_per_s", name,
                             required=False,
                             default=base.get("print_speed_mm_per_s", 20.0))

    connection = str(definition.get("connection",
                                    base.get("connection", "serial"))).lower()
    if connection not in ("serial", "network"):
        raise ValueError(
            f'printer "{name}": "connection" must be "serial" or "network".')

    return {
        "label": str(definition.get("label", base.get("label", name))),
        "model_code": model_code,
        "connection": connection,
        "total_pins": total_pins,
        "printable_heights": heights,
        "feed_dot_mm": feed_dot_mm,
        "tape_dots_per_mm": tape_dots_per_mm,
        "print_speed_mm_per_s": speed,
    }


def load_models_from_config(config):
    """Register the models defined under "printers" in the config file.

    Keys starting with "_" are ignored, so a config can carry notes.
    Returns the list of keys added or overridden.
    """
    printers = (config or {}).get("printers")
    if not printers:
        return []
    if not isinstance(printers, dict):
        raise ValueError('"printers" must be a JSON object keyed by model name.')
    with _REGISTRY_LOCK:
        snapshot = {key: dict(spec) for key, spec in MODELS.items()}
        try:
            return [register_model(name, definition)
                    for name, definition in printers.items()
                    if not str(name).startswith("_")]
        except Exception:
            # Loading is transactional: one bad entry must not leave earlier
            # entries installed in the process-wide registry.
            MODELS.clear()
            MODELS.update(snapshot)
            _sync_status_models()
            raise


def _geometry_from_map(model_code, tape_width, total_pins, printable_heights,
                       feed_dot_mm, tape_dots_per_mm, model_name=None,
                       print_speed_mm_per_s=20.0):
    if model_name is None:
        model_name = ptstatus.MODELS.get(model_code, f"Unknown (0x{model_code:02x})")
    if tape_width not in printable_heights:
        supported = ", ".join(str(width) for width in sorted(printable_heights))
        raise ValueError(
            f"Unsupported tape width {tape_width}mm for {model_name}. "
            f"Supported widths: {supported}mm."
        )

    tape_height = int(round(tape_width * tape_dots_per_mm))
    image_height = max(tape_height + 2, printable_heights[tape_width] + 2)
    return PrinterGeometry(
        model_code=model_code,
        model_name=model_name,
        tape_width_mm=tape_width,
        total_pins=total_pins,
        printable_height=printable_heights[tape_width],
        tape_height=tape_height,
        image_height=image_height,
        feed_dot_mm=feed_dot_mm,
        print_speed_mm_per_s=print_speed_mm_per_s,
    )


def geometry_from_model(model_code, tape_width):
    spec = spec_for_code(model_code)
    if spec is None:
        model_name = ptstatus.MODELS.get(model_code, f"Unknown (0x{model_code:02x})")
        raise ValueError(
            f"Unsupported printer model: {model_name} (0x{model_code:02x}). "
            'Add it under "printers" in the config file to use it.')

    return _geometry_from_map(
        model_code,
        int(tape_width),
        spec["total_pins"],
        spec["printable_heights"],
        spec["feed_dot_mm"],
        spec["tape_dots_per_mm"],
        model_name=spec["label"],
        print_speed_mm_per_s=spec.get("print_speed_mm_per_s", 20.0),
    )


def geometry_from_status(status):
    return geometry_from_model(status.model, status.tape_width)
