"""Colours of the GUI themes, status states and tape cassettes."""



# State colours are always paired with a distinct shape, so the indicators stay
# readable without colour vision.
STATE_STYLE = {
    "unknown": ("#9e9e9e", "ring"),
    "ok": ("#2e7d32", "dot"),
    "warn": ("#ef6c00", "triangle"),
    "error": ("#c62828", "cross"),
    "busy": ("#1565c0", "dot"),
}


# Approximate ink/tape colours for the cassette colours the printer reports.
# Longest/most specific names first: "Clear (White text)" must match "clear".
TAPE_RGB = {
    "matte white": (243, 243, 238),
    "matte clear": (226, 232, 236),
    "matte silver": (198, 200, 203),
    "satin gold": (203, 170, 92),
    "satin silver": (200, 203, 208),
    "clear": (229, 236, 241),
    "white": (255, 255, 255),
    "black": (26, 26, 26),
    "red": (198, 40, 40),
    "blue": (30, 80, 180),
    "yellow": (248, 212, 42),
    "green": (46, 140, 70),
    "orange": (240, 130, 30),
    "pink": (228, 108, 158),
    "gold": (200, 165, 80),
    "silver": (198, 201, 206),
    "gray": (170, 172, 176),
    "lime": (150, 200, 60),
    "berry": (214, 80, 140),
}


def tape_rgb(name, default):
    """Map a reported cassette colour ("Satin gold", "Blue (F)") to RGB."""
    if not name:
        return default
    lowered = name.lower()
    for key, rgb in TAPE_RGB.items():
        if key in lowered:
            return rgb
    return default


# Light and dark palettes. ttk has no dark theme of its own, so the widget
# colours are set explicitly; classic tk widgets (Text, Listbox) need their own.
THEMES = {
    "light": {
        "bg": "#f0f0f0", "fg": "#1a1a1a", "field": "#ffffff",
        "field_fg": "#1a1a1a", "muted": "#666666", "select": "#cde3ff",
        "error": "#c62828", "warn": "#ef6c00", "step": "#666666",
        "accent": "#1565c0", "ok": "#2e7d32",
        "accent_fg": "#ffffff", "accent_active": "#0f4f9c",
        "accent_disabled": "#a9c4e6", "panel": "#e2e5ea", "panel_fg": "#3f4852", "border": "#adb3bc",
    },
    "dark": {
        "bg": "#242629", "fg": "#e8e8e8", "field": "#1b1d20",
        "field_fg": "#e8e8e8", "muted": "#9aa0a6", "select": "#31456b",
        "error": "#ef7b7b", "warn": "#f0a45a", "step": "#9aa0a6",
        "accent": "#7fb0ef", "ok": "#7bc47f",
        "accent_fg": "#14171a", "accent_active": "#a3c6f4",
        "accent_disabled": "#4a607c", "panel": "#131517", "panel_fg": "#b3bac3", "border": "#5a626c",
    },
}
