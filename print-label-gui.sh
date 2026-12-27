#!/usr/bin/env bash
# Launch the PT-P300BT label printer GUI (Linux, WSL with an X/Wayland server,
# macOS, Git Bash). Requires the Tkinter module (python3-tk on Debian/Ubuntu).
set -euo pipefail

script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)

if [ -n "${PRINTLABEL_PYTHON:-}" ]; then
    python=$PRINTLABEL_PYTHON
elif [ -x "$script_dir/venv/bin/python" ]; then
    python=$script_dir/venv/bin/python
elif [ -x "$script_dir/.venv/bin/python" ]; then
    python=$script_dir/.venv/bin/python
elif command -v python3 >/dev/null 2>&1; then
    python=python3
elif command -v python >/dev/null 2>&1; then
    python=python
else
    echo "ERROR: Python not found. Install Python 3 and ensure it is on PATH." >&2
    exit 1
fi

# "python -m" would otherwise look for modules in the working folder first.
export PYTHONSAFEPATH=1

if ! "$python" -c "import tkinter" >/dev/null 2>&1; then
    echo "ERROR: Tkinter is not available. On Debian/Ubuntu: sudo apt install python3-tk" >&2
    exit 1
fi

# In a source checkout the package runs from src without being installed.
if [ -d "$script_dir/src" ]; then
    export PYTHONPATH="$script_dir/src"
fi

exec "$python" -m printlabel.gui
