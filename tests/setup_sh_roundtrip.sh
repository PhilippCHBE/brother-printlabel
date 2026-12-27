#!/usr/bin/env bash
# Installs with setup.sh and removes the install again, in a scratch folder
# with HOME redirected there. Run by the tests workflow on Linux; it also runs
# in Git Bash, where setup.sh creates no menu entry.
#
#   bash tests/setup_sh_roundtrip.sh
set -euo pipefail

repo=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
T=$(mktemp -d)
trap 'rm -rf -- "${T:?}"' EXIT

fail() { echo "FAIL: $*" >&2; exit 1; }
gone() { [ ! -e "$1" ] || fail "still there: $1"; }
kept() { [ -e "$1" ] || fail "missing: $1"; }

export HOME="$T/home"
export XDG_DATA_HOME="$T/home/xdg data"
mkdir -p "$HOME"
unset PT_BIN_DIR
linux=0
[ "$(uname -s)" = "Linux" ] && linux=1

echo "== default locations"
inst="$HOME/.local/share/pt-p300bt"
bin="$HOME/.local/bin"
desktop="$XDG_DATA_HOME/applications/printlabel.desktop"
bash "$repo/setup.sh" >/dev/null
"$bin/print-label" --version
kept "$bin/print-label-gui"
kept "$inst/uninstall.sh"
[ "$linux" = 0 ] || kept "$desktop"
echo '{}' > "$HOME/.printlabel.json"
echo "mine" > "$bin/other-tool"
# The copy in the install folder, as someone without the download would run it.
bash "$inst/uninstall.sh"
gone "$inst"
gone "$bin/print-label"
gone "$bin/print-label-gui"
gone "$desktop"
kept "$bin/other-tool"
kept "$HOME/.printlabel.json"

echo "== custom folders with spaces, a file of the user in the install folder"
inst="$T/my tools/pt"
bin="$T/my bin"
PT_BIN_DIR="$bin" bash "$repo/setup.sh" "$inst" >/dev/null
"$bin/print-label" --version
echo "keep me" > "$inst/notes.txt"
bash "$repo/setup.sh" --uninstall "$inst"
gone "$inst/venv"
gone "$inst/print-label.sh"
gone "$inst/install-manifest"
kept "$inst/notes.txt"
gone "$bin/print-label"
gone "$bin/print-label-gui"
gone "$desktop"

echo "== a command and a menu entry of another install are kept"
inst="$T/first"
bin="$T/shared bin"
PT_BIN_DIR="$bin" bash "$repo/setup.sh" "$inst" >/dev/null
PT_BIN_DIR="$bin" bash "$repo/setup.sh" "$T/second" >/dev/null
bash "$inst/uninstall.sh"
gone "$inst"
kept "$bin/print-label"
[ "$linux" = 0 ] || kept "$desktop"
"$bin/print-label" --version

echo "== a folder that setup.sh did not install is refused"
mkdir -p "$T/not ours"
echo "data" > "$T/not ours/file"
if bash "$repo/setup.sh" --uninstall "$T/not ours" 2>/dev/null; then
    fail "uninstalled a folder without an install"
fi
kept "$T/not ours/file"

echo "OK"
