"""Translation of the window's own texts.

The English text is the key: ``tr("Print")``, ``tr("Size {n} %", n=50)``. A
language without an entry for a text shows the English one. English is the
default on every system; the system locale is never consulted.

Only texts the window writes itself go through here. Output of the printlabel
command line program is shown as it comes.
"""
import os

from .lang_de import TRANSLATIONS as _GERMAN
from .lang_de import UNDERLINES as _GERMAN_UNDERLINES

# Code -> name shown in the menu, each in its own language.
LANGUAGES = {"en": "English", "de": "Deutsch"}
DEFAULT_LANGUAGE = "en"
# Overrides the stored choice; meant for screenshots and tests.
ENVIRONMENT_VARIABLE = "PRINTLABEL_LANG"

_CATALOGS = {"en": {}, "de": _GERMAN}
_UNDERLINES = {"de": _GERMAN_UNDERLINES}

_current = DEFAULT_LANGUAGE


def normalize(code):
    """A known language code for ``code`` ("DE", "de_CH", " de "), or None."""
    if not isinstance(code, str):
        return None
    code = code.strip().lower().replace("-", "_").split("_")[0]
    return code if code in LANGUAGES else None


def resolve_language(config=None, environ=None):
    """The language to start in: PRINTLABEL_LANG, then the config, then English."""
    environ = os.environ if environ is None else environ
    return (normalize(environ.get(ENVIRONMENT_VARIABLE))
            or normalize((config or {}).get("language"))
            or DEFAULT_LANGUAGE)


def set_language(code):
    """Switch the language of every later tr() call. Unknown codes mean English."""
    global _current
    _current = normalize(code) or DEFAULT_LANGUAGE
    return _current


def get_language():
    return _current


def tr(text, **values):
    """``text`` in the current language, with ``{name}`` placeholders filled in."""
    translated = _CATALOGS.get(_current, {}).get(text, text)
    return translated.format(**values) if values else translated


def underline(text, english_index=0):
    """Index of the keyboard mnemonic in the menu label for ``text``.

    The English index is given at the call; other languages keep theirs next to
    the catalog and use the first letter unless that collides within a menu.
    """
    if _current == DEFAULT_LANGUAGE:
        return english_index
    return _UNDERLINES.get(_current, {}).get(text, 0)
