#!/usr/bin/env bash
# Thin cross-platform wrapper around printlabel (Linux, WSL, macOS, Git Bash).
# Applies the same friendly defaults as print-label.ps1 (calibri, 50% scale,
# chaining/no-feed) and delegates everything else to printlabel.
#
# Usage:
#   ./print-label.sh "text"                    # print a label
#   ./print-label.sh "text" --feed             # print and eject tape
#   ./print-label.sh --feed                    # eject tape only
#   ./print-label.sh "text" -f "Arial Bold"    # choose font (friendly names OK)
#   ./print-label.sh "text" -s 80              # font scale % (default: 50)
#   ./print-label.sh "text" -c 3               # print 3 copies
#   ./print-label.sh "text" -x 3               # repeat text 3x on one label
#   ./print-label.sh "text" --qr "https://…"   # add a QR code before the text
#   ./print-label.sh "text" --barcode AB-1234  # add a Code 128 barcode before the text
#   ./print-label.sh "text" --preview          # preview only, no print
#   ./print-label.sh "text" --preview-fonts    # compare all fonts
#   ./print-label.sh --status                  # query cassette/printer status
#   ./print-label.sh --history=10              # show the last printed labels
#   ./print-label.sh --reprint 1               # reprint the most recent label
#   ./print-label.sh --gui                     # launch the graphical interface
#   ./print-label.sh --pair                    # show pairing instructions
#   ./print-label.sh --version                 # show version
#   ./print-label.sh -p /dev/rfcomm0 "text"    # explicit serial port
#   ./print-label.sh --host 192.168.1.50 "text"          # network printer
#   ./print-label.sh --model pt-p950nw --tape-width 24 … # pick the model
#   ./print-label.sh "text" --tape-width 12 --ignore-media-error
#                                              # third-party tape the printer
#                                              # cannot identify
#   ./print-label.sh -- "--text"               # text that looks like an option
# Any option not listed above is passed through to printlabel unchanged.

set -euo pipefail

script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)

# Locate a Python interpreter (python3 on Linux/macOS, python on Windows).
# PRINTLABEL_PYTHON overrides the search (used by the setup.sh venv launchers).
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

# In a source checkout the package runs from src without being installed.
if [ -d "$script_dir/src" ]; then
    export PYTHONPATH="$script_dir/src"
fi

font="calibri.ttf"
font_scale=50
feed=0
copies=1
repeat=1
text=""
passthrough=()

# Prints the header comment block above, ending at the first line that is not
# a comment. A fixed line range would silently truncate the help text whenever
# an option is documented up there (it did: --model, --tape-width and the
# passthrough note were cut off).
usage() {
    sed -n '2,${/^#/!q; s/^# \{0,1\}//p;}' "${BASH_SOURCE[0]}"
}

# Options that take a value; under `set -u` a missing value would otherwise
# abort with "$2: unbound variable" instead of a usable message.
need_value() {
    if [ $# -lt 2 ] || [ -z "${2+set}" ]; then
        echo "Error: $1 needs a value." >&2
        exit 2
    fi
}

while [ $# -gt 0 ]; do
    case "$1" in
        -h|--help)          usage; exit 0 ;;
        --gui)              exec "$python" -m printlabel.gui ;;
        -f|--font)          need_value "$@"; font=$2; shift 2 ;;
        -s|--scale|--font-scale) need_value "$@"; font_scale=$2; shift 2 ;;
        -c|--copies)        need_value "$@"; copies=$2; shift 2 ;;
        -x|--repeat)        need_value "$@"; repeat=$2; shift 2 ;;
        # --port is printlabel's network TCP port; keep it as passthrough.
        -p|--comport)       need_value "$@"; passthrough+=(--comport "$2"); shift 2 ;;
        --port)             need_value "$@"; passthrough+=(--port "$2"); shift 2 ;;
        --feed)             feed=1; shift ;;
        # printlabel options that take a value
        --qr|--barcode|--host|--model|--tape-width|--config|--emoji-font|--save|-S|--merge|-M|\
        --image|-i|--resize|-R|--x-merge|-X|--y-merge|-Y|--end-margin|-m|\
        --reprint|--align|--fixed-length|--fixed-font-size|--text-length|--line-spacing|\
        --fill-color|--stroke-fill|--stroke-width|--white-level|--threshold|\
        --h-padding|--v-shift|--write-config)
                            need_value "$@"; passthrough+=("$1" "$2"); shift 2 ;;
        # Everything after -- is label text, also when it starts with a hyphen.
        --)                 shift
                            while [ $# -gt 0 ]; do text="${text:+$text }$1"; shift; done ;;
        --*|-[a-zA-Z]) passthrough+=("$1"); shift ;;
        *)  if [ -z "$text" ]; then text=$1; else text="$text $1"; fi; shift ;;
    esac
done

# -x N: single-line text is repeated inline ("KEY KEY KEY"); multiline text is
# tiled at render level via --repeat for pixel-perfect column alignment.
if [ "$repeat" -gt 1 ] && [ -n "$text" ]; then
    case "$text" in
        *'\n'*) passthrough+=(--repeat "$repeat") ;;
        *)  base=$text
            for _ in $(seq 2 "$repeat"); do text="$text $base"; done ;;
    esac
fi

cmd=("$python" -m printlabel --font "$font" --font-scale "$font_scale")
# --feed is passed explicitly with text too: merely omitting --no-feed lets a
# config file with "no_feed": true silently override --feed.
if [ "$feed" -eq 1 ]; then
    cmd+=(--feed)
else
    cmd+=(--no-feed)
fi
[ "$copies" -gt 1 ] && cmd+=(--copies "$copies")
[ ${#passthrough[@]} -gt 0 ] && cmd+=("${passthrough[@]}")
[ -n "$text" ] && cmd+=(-- "$text")

exec "${cmd[@]}"
