"""Test isolation.

printlabel.py merges defaults from ~/.printlabel.json (and ./printlabel.config.json)
into every run, so a developer's real configuration used to leak into the tests:
a config with `"tape_width": 9` made the 12 mm geometry assertions fail on that
machine while CI stayed green. Every test — in-process and subprocess — runs
against an empty, throwaway configuration and history instead.
"""
import os

import pytest



@pytest.fixture(autouse=True, scope="session")
def isolated_user_state(tmp_path_factory):
    home = tmp_path_factory.mktemp("home")
    overrides = {
        # Consulted by printlabel.default_config_paths() / history_path(),
        # and inherited by the printlabel.py subprocesses the tests spawn.
        "PRINTLABEL_CONFIG": str(home / "absent.json"),
        "PRINTLABEL_HISTORY": str(home / "history.jsonl"),
        "HOME": str(home),
        "USERPROFILE": str(home),
        # The window tests look up English texts; a developer's own
        # PRINTLABEL_LANG must not turn the window German under them.
        "PRINTLABEL_LANG": "en",
    }
    saved = {key: os.environ.get(key) for key in overrides}
    os.environ.update(overrides)
    yield home
    for key, value in saved.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value
