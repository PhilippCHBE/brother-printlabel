"""Resolving font names to files and loading them."""
import os
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

BUNDLED_EMOJI_FONT = Path(__file__).resolve().parent / "data" / "NotoEmoji-Regular.ttf"

FONT_ALIASES = {
    "arial.ttf": ["Arial", "Arimo", "Liberation Sans", "DejaVu Sans", "Noto Sans"],
}


WINDOWS_FONT_ALIASES = {
    "arial": "arial.ttf",
    "arial bold": "arialbd.ttf",
    "arial italic": "ariali.ttf",
    "arial narrow": "ARIALN.TTF",
    "calibri": "calibri.ttf",
    "calibri bold": "calibrib.ttf",
    "calibri light": "calibril.ttf",
    "century gothic": "GOTHIC.TTF",
    "consolas": "consola.ttf",
    "courier": "cour.ttf",
    "courier new": "cour.ttf",
    "comic sans": "comic.ttf",
    "comic sans ms": "comic.ttf",
    "franklin gothic": "framd.ttf",
    "bahnschrift": "bahnschrift.ttf",
    "agency fb": "AGENCYR.TTF",
    "agency fb bold": "AGENCYB.TTF",
    "bernard condensed": "BERNHC.TTF",
    "georgia": "georgia.ttf",
    "garamond": "GARA.TTF",
    "impact": "impact.ttf",
    "lucida console": "lucon.ttf",
    "palatino": "pala.ttf",
    "palatino linotype": "pala.ttf",
    "rockwell": "ROCK.TTF",
    "bookman": "BOOKOS.TTF",
    "bookman old style": "BOOKOS.TTF",
    "segoe ui": "segoeui.ttf",
    "segoe ui bold": "segoeuib.ttf",
    "segoe ui light": "segoeuil.ttf",
    "tahoma": "tahoma.ttf",
    "tahoma bold": "tahomabd.ttf",
    "times": "times.ttf",
    "times new roman": "times.ttf",
    "trebuchet": "trebuc.ttf",
    "trebuchet ms": "trebuc.ttf",
    "trebuchet ms bold": "trebucbd.ttf",
    "verdana": "verdana.ttf",
    "verdana bold": "verdanab.ttf",
    "noto emoji": "NotoEmoji-Regular.ttf",
    "noto emoji regular": "NotoEmoji-Regular.ttf",
}


COMMON_PREVIEW_FONTS = [
    ("Arial", "arial.ttf"),
    ("Arial Bold", "arialbd.ttf"),
    ("Arial Narrow", "ARIALN.TTF"),
    ("Calibri", "calibri.ttf"),
    ("Calibri Bold", "calibrib.ttf"),
    ("Calibri Light", "calibril.ttf"),
    ("Segoe UI", "segoeui.ttf"),
    ("Segoe UI Bold", "segoeuib.ttf"),
    ("Segoe UI Light", "segoeuil.ttf"),
    ("Tahoma", "tahoma.ttf"),
    ("Tahoma Bold", "tahomabd.ttf"),
    ("Verdana", "verdana.ttf"),
    ("Verdana Bold", "verdanab.ttf"),
    ("Trebuchet MS", "trebuc.ttf"),
    ("Trebuchet Bold", "trebucbd.ttf"),
    ("Century Gothic", "GOTHIC.TTF"),
    ("Franklin Gothic", "framd.ttf"),
    ("Bahnschrift", "bahnschrift.ttf"),
    ("Agency FB Bold", "AGENCYB.TTF"),
    ("Bernard Condensed", "BERNHC.TTF"),
    ("Times New Roman", "times.ttf"),
    ("Georgia", "georgia.ttf"),
    ("Palatino Linotype", "pala.ttf"),
    ("Garamond", "GARA.TTF"),
    ("Bookman Old Style", "BOOKOS.TTF"),
    ("Rockwell", "ROCK.TTF"),
    ("Consolas", "consola.ttf"),
    ("Courier New", "cour.ttf"),
    ("Lucida Console", "lucon.ttf"),
    ("Impact", "impact.ttf"),
    ("Noto Emoji", "NotoEmoji-Regular.ttf"),
]


def looks_like_font(value):
    if not value:
        return False
    normalized = value.lower()
    return (
        normalized.endswith((".ttf", ".otf", ".ttc")) or
        normalized in WINDOWS_FONT_ALIASES or
        Path(os.path.expanduser(value)).is_file()
    )


def build_font_patterns(fontname):
    expanded = Path(os.path.expanduser(fontname))
    basename = expanded.name
    stem = expanded.stem
    patterns = []

    friendly = fontname.lower()
    if friendly in WINDOWS_FONT_ALIASES:
        patterns.append(WINDOWS_FONT_ALIASES[friendly])
    if stem.lower() in WINDOWS_FONT_ALIASES:
        patterns.append(WINDOWS_FONT_ALIASES[stem.lower()])
    if basename.lower() in FONT_ALIASES:
        patterns.extend(FONT_ALIASES[basename.lower()])
    if stem:
        patterns.extend([stem, stem.replace("-", " "), stem.replace("_", " ")])
    patterns.append(basename)

    seen = set()
    return [pattern for pattern in patterns if not (pattern in seen or seen.add(pattern))]


# Windows ships the bold face as a sibling file with a suffixed name
# (calibri.ttf -> calibrib.ttf, comic.ttf -> comicbd.ttf, cour.ttf -> courbd.ttf).
BOLD_FILENAME_SUFFIXES = ("bd", "b", "-Bold", " Bold", "_Bold", "Bold")


@lru_cache(maxsize=64)
def directory_index(directory):
    """Lower-cased file name -> real name, for case-insensitive lookups."""
    try:
        return {entry.name.lower(): entry.name
                for entry in Path(directory).iterdir() if entry.is_file()}
    except OSError:
        return {}


def bold_sibling_path(regular_path):
    """The bold face sitting next to a regular font file, or None."""
    path = Path(regular_path)
    stem, suffix = path.stem, path.suffix
    index = directory_index(str(path.parent))

    candidates = []
    lowered = stem.lower()
    for marker in ("-regular", "_regular", " regular", "regular"):
        if lowered.endswith(marker) and len(lowered) > len(marker):
            base = stem[: len(stem) - len(marker)]
            candidates += [f"{base}Bold", f"{base}-Bold", f"{base}_Bold"]
            break
    candidates += [f"{stem}{suffix_}" for suffix_ in BOLD_FILENAME_SUFFIXES]

    for candidate in candidates:
        real_name = index.get(f"{candidate}{suffix}".lower())
        if real_name and real_name.lower() != path.name.lower():
            return str(path.with_name(real_name))
    return None


@lru_cache(maxsize=128)
def resolve_bold_font_path(fontname):
    """Path of the bold face for fontname, or None if the family has none.

    Returns None instead of raising so the caller can fall back to synthetic
    bold (a stroke) and so the directory scan stays cached either way. This
    must never return the regular face: the caller cannot tell the difference,
    and "**bold**" would render identically to plain text.
    """
    try:
        regular = resolve_font_path(fontname)
    except FileNotFoundError:
        regular = None

    # fc-match answers every name, so on Linux the Windows alias ("arialbd.ttf")
    # comes back as the regular fallback face - only trust a different file.
    stem = Path(str(fontname)).stem.lower()
    for key in (f"{str(fontname).strip().lower()} bold", f"{stem} bold"):
        alias = WINDOWS_FONT_ALIASES.get(key)
        if alias:
            try:
                resolved = resolve_font_path(alias)
            except FileNotFoundError:
                continue
            if resolved != regular:
                return resolved

    if regular:
        sibling = bold_sibling_path(regular)
        if sibling:
            return sibling

    # fc-match always answers, falling back to the regular face when the
    # family has no bold - so only trust an answer that differs from it.
    if shutil.which("fc-match"):
        for pattern in build_font_patterns(fontname):
            result = subprocess.run(
                ["fc-match", "-f", "%{file}\n", f"{pattern}:style=Bold"],
                capture_output=True, text=True, check=False,
            )
            resolved = result.stdout.strip()
            if (result.returncode == 0 and resolved and os.path.isfile(resolved)
                    and resolved != regular):
                return resolved
    return None


def resolve_emoji_font_path(fontname):
    """Locate the emoji font, falling back to the one installed with the program.

    Config files name it without a path, and history entries hold the path it
    had when they were printed, which may no longer exist.
    """
    expanded = Path(os.path.expanduser(fontname))
    if expanded.is_file():
        return str(expanded)
    if expanded.name == BUNDLED_EMOJI_FONT.name and BUNDLED_EMOJI_FONT.is_file():
        return str(BUNDLED_EMOJI_FONT)
    return resolve_font_path(fontname)


@lru_cache(maxsize=128)
def resolve_font_path(fontname, style=None):
    """Locate a font file. Cached: the fallback scans whole font directories,
    which the GUI would otherwise repeat on every keystroke."""
    if style == "Bold":
        return resolve_bold_font_path(fontname)

    expanded = Path(os.path.expanduser(fontname))
    basename = expanded.name
    if expanded.is_file():
        return str(expanded)

    patterns = build_font_patterns(fontname)

    if shutil.which("fc-match"):
        for pattern in patterns:
            result = subprocess.run(
                ["fc-match", "-f", "%{file}\n", pattern],
                capture_output=True,
                text=True,
                check=False,
            )
            resolved = result.stdout.strip()
            if result.returncode == 0 and resolved and os.path.isfile(resolved):
                return resolved

    search_names = set()
    for candidate in [basename] + patterns:
        lowered = candidate.lower()
        search_names.add(lowered)
        if "." not in lowered:
            search_names.update({f"{lowered}.ttf", f"{lowered}.otf"})

    search_dirs = [
        Path("/usr/share/fonts"),
        Path("/usr/local/share/fonts"),
        Path.home() / ".local/share/fonts",
        Path.home() / ".fonts",
    ]

    windir = os.environ.get("WINDIR")
    if windir:
        search_dirs.append(Path(windir) / "Fonts")

    for directory in search_dirs:
        if not directory.exists():
            continue
        for path in directory.rglob("*"):
            if path.is_file() and path.name.lower() in search_names:
                return str(path)

    raise FileNotFoundError(f'Cannot locate font "{fontname}".')


def load_font(font_path, font_label, size, parser):
    try:
        return ImageFont.truetype(font_path, size, encoding='utf-8')
    except Exception as e:
        parser.error(f'Cannot load font "{font_label}" - {e}')


def load_optional_font(font_path, size):
    if not font_path:
        return None
    try:
        return ImageFont.truetype(font_path, size, encoding='utf-8')
    except Exception as e:
        print(f'Warning: cannot load optional font "{font_path}" - {e}')
        return None
