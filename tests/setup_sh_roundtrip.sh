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

echo "== a copy of the source with its own venv is refused"
mkdir -p "$T/checkout/src" "$T/checkout/venv"
touch "$T/checkout/venv/pyvenv.cfg" "$T/checkout/print-label.sh" "$T/checkout/pyproject.toml"
if bash "$repo/setup.sh" --uninstall "$T/checkout" 2>/dev/null; then
    fail "uninstalled a source checkout"
fi
kept "$T/checkout/venv/pyvenv.cfg"
kept "$T/checkout/print-label.sh"

echo "== installing into a folder with other files is refused"
mkdir -p "$T/documents"
echo "mine" > "$T/documents/README.md"
if PT_BIN_DIR="$T/bin3" bash "$repo/setup.sh" "$T/documents" >/dev/null 2>&1; then
    fail "installed into a folder that holds other files"
fi
[ "$(cat "$T/documents/README.md")" = "mine" ] || fail "README.md of the user was overwritten"
gone "$T/documents/venv"

echo "== a command of the user with the same name is not overwritten"
mkdir -p "$T/bin4"
echo "echo mine" > "$T/bin4/print-label"
if PT_BIN_DIR="$T/bin4" bash "$repo/setup.sh" "$T/fresh" >/dev/null 2>&1; then
    fail "overwrote a command of the user"
fi
[ "$(cat "$T/bin4/print-label")" = "echo mine" ] || fail "the command of the user was changed"
gone "$T/fresh/venv"

echo "== a copy of the source is no place to install into, with or without a manifest"
touch "$T/checkout/install-manifest"
if PT_BIN_DIR="$T/bin5" bash "$repo/setup.sh" "$T/checkout" >/dev/null 2>&1; then
    fail "installed into a source checkout"
fi
if bash "$repo/setup.sh" --uninstall "$T/checkout" 2>/dev/null; then
    fail "uninstalled a source checkout that holds a manifest"
fi
kept "$T/checkout/venv/pyvenv.cfg"
kept "$T/checkout/print-label.sh"

echo "== a dangling link with the name of the command is not written through"
mkdir -p "$T/bin6"
ln -s "$T/bin6/missing" "$T/bin6/print-label" 2>/dev/null || true
if [ -L "$T/bin6/print-label" ]; then
    if PT_BIN_DIR="$T/bin6" bash "$repo/setup.sh" "$T/fresh2" >/dev/null 2>&1; then
        fail "wrote through a dangling link"
    fi
    gone "$T/bin6/missing"
fi

if [ "$linux" = 1 ]; then
    echo "== a menu entry of the user with the same name is kept"
    mkdir -p "$(dirname -- "$desktop")"
    printf '[Desktop Entry]\nType=Application\nName=Mine\nExec=mine\n' > "$desktop"
    PT_BIN_DIR="$T/bin7" bash "$repo/setup.sh" "$T/fresh3" >/dev/null
    grep -q '^Exec=mine$' "$desktop" || fail "the menu entry of the user was overwritten"
    bash "$T/fresh3/uninstall.sh" >/dev/null
    grep -q '^Exec=mine$' "$desktop" || fail "the menu entry of the user was removed"
    gone "$T/fresh3"
fi

echo "OK"
