#!/usr/bin/env bash
# Installer for the PT-P300BT label printer tools (Linux, WSL, macOS).
# No root required:
#   - creates a private virtualenv in  ~/.local/share/pt-p300bt
#   - installs the program into it and copies the wrapper scripts there
#   - puts "print-label" and "print-label-gui" commands into ~/.local/bin
#   - on Linux, adds the GUI to the applications menu
#     (~/.local/share/applications/printlabel.desktop)
#
# To uninstall, run uninstall.sh in the install directory, or
# "./setup.sh --uninstall" from here. Settings and print history stay.
#
# Usage:
#   ./setup.sh                     # install to the default locations
#   ./setup.sh /opt/pt-p300bt      # custom install directory
#   PT_BIN_DIR=~/bin ./setup.sh    # custom launcher directory
#   ./setup.sh --uninstall [DIR]   # remove the install again

set -euo pipefail
# "python -m" would otherwise look for modules in the working folder first.
export PYTHONSAFEPATH=1

src=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
if [ "${1:-}" = "--uninstall" ]; then
    shift
    exec bash "$src/uninstall.sh" "$@"
fi
install_dir=${1:-"$HOME/.local/share/pt-p300bt"}
bin_dir=${PT_BIN_DIR:-"$HOME/.local/bin"}

if command -v python3 >/dev/null 2>&1; then
    python=python3
elif command -v python >/dev/null 2>&1; then
    python=python
else
    echo "ERROR: Python not found. Install Python 3 first." >&2
    exit 1
fi

# A copy of the source also holds print-label.sh and perhaps a venv, but it
# is not an install: files in it would be overwritten and later removed.
if [ -e "$install_dir/pyproject.toml" ] || [ -e "$install_dir/setup.sh" ] || [ -e "$install_dir/src" ]; then
    echo "ERROR: $install_dir is a copy of the source. Choose another folder to install into." >&2
    exit 1
fi
# Only an empty folder or an earlier install: the uninstaller removes the
# venv and the copied files again, and must not find anything else to take.
if [ -d "$install_dir" ] && [ -n "$(ls -A -- "$install_dir" 2>/dev/null)" ] \
        && [ ! -f "$install_dir/install-manifest" ] \
        && ! { [ -f "$install_dir/venv/pyvenv.cfg" ] && [ -f "$install_dir/print-label.sh" ]; }; then
    echo "ERROR: $install_dir is not empty and holds no earlier install." >&2
    echo "       Move its files away, or name an empty folder: ./setup.sh DIR" >&2
    exit 1
fi
# A command of the same name that this installer did not write stays.
for name in print-label print-label-gui; do
    if { [ -e "$bin_dir/$name" ] || [ -L "$bin_dir/$name" ]; } && ! grep -q '^PRINTLABEL_PYTHON=' "$bin_dir/$name" 2>/dev/null; then
        echo "ERROR: $bin_dir/$name exists and is not from this installer." >&2
        echo "       Move it away, or choose another folder: PT_BIN_DIR=DIR ./setup.sh" >&2
        exit 1
    fi
done

echo "=> Installing to $install_dir"
mkdir -p "$install_dir" "$bin_dir"
# The launchers and the menu entry are started from other folders, so they
# need absolute paths even when a relative one was given.
install_dir=$(cd -- "$install_dir" && pwd)
bin_dir=$(cd -- "$bin_dir" && pwd)
# Modules of older versions would shadow the installed package: "python -m"
# looks in the working folder first.
for old in printlabel.py printlabel_gui.py labelmaker.py labelmaker_encode.py ptcbp.py \
           ptstatus.py printer_connection.py printer_profiles.py code128.py \
           requirements.txt NotoEmoji-Regular.ttf; do
    rm -f "$install_dir/$old"
done
cp "$src"/print-label.sh "$src"/print-label-gui.sh "$src"/uninstall.sh "$install_dir/"
cp "$src"/README.md "$src"/CHANGELOG.md "$install_dir/" 2>/dev/null || true
chmod +x "$install_dir"/print-label.sh "$install_dir"/print-label-gui.sh "$install_dir"/uninstall.sh
# uninstall.sh reads from this file where the commands and the menu entry are.
desktop=
if [ "$(uname -s)" = "Linux" ]; then
    desktop="${XDG_DATA_HOME:-$HOME/.local/share}/applications/printlabel.desktop"
    # A menu entry of the same name that starts something else stays.
    if { [ -e "$desktop" ] || [ -L "$desktop" ]; } && ! grep -q '^Exec=.*print-label-gui' "$desktop" 2>/dev/null; then
        echo "NOTE: $desktop exists and is not from this installer; no menu entry is written."
        desktop=
    fi
fi
printf 'bin_dir=%s\ndesktop=%s\n' "$bin_dir" "$desktop" > "$install_dir/install-manifest"

venv="$install_dir/venv"
if [ ! -d "$venv" ]; then
    echo "=> Creating virtualenv..."
    "$python" -m venv "$venv"
fi
if [ -x "$venv/bin/python" ]; then
    venv_py="$venv/bin/python"
else
    venv_py="$venv/Scripts/python.exe"   # Git Bash on Windows
fi

echo "=> Installing the program..."
"$venv_py" -m pip install --quiet --upgrade pip
# Versions before 2.0.0 were installed under the name brother-labelprinter-cli.
"$venv_py" -m pip uninstall --quiet --yes brother-labelprinter-cli >/dev/null 2>&1 || true
# From inside the folder: Git Bash does not translate a path that ends in "[all]".
(cd -- "$src" && "$venv_py" -m pip install --quiet ".[all]")

echo "=> Creating launchers in $bin_dir"
for name in print-label print-label-gui; do
    cat > "$bin_dir/$name" <<EOF
#!/usr/bin/env bash
PRINTLABEL_PYTHON="$venv_py" exec "$install_dir/$name.sh" "\$@"
EOF
    chmod +x "$bin_dir/$name"
done

# Linux desktops list programs from .desktop files; without one the GUI can
# only be started from a terminal.
if [ -n "$desktop" ]; then
    apps_dir=$(dirname -- "$desktop")
    echo "=> Creating the menu entry in $apps_dir"
    mkdir -p "$apps_dir"
    # Exec is quoted for paths with spaces. Inside the quotes the desktop entry
    # format wants \ before " ` $ and \, then every \ doubled, and % as %%.
    exec_path=$(printf '%s' "$bin_dir/print-label-gui" \
        | sed -e 's/[\\"`$]/\\&/g' -e 's/\\/\\\\/g' -e 's/%/%%/g')
    cat > "$desktop" <<EOF
[Desktop Entry]
Type=Application
Name=P-touch Label Printer
Name[de]=P-touch Etikettendrucker
Comment=Print labels on Brother P-touch printers
Comment[de]=Etiketten auf Brother-P-touch-Druckern drucken
Exec="$exec_path"
Icon=printer
Terminal=false
Categories=Office;
EOF
    if command -v update-desktop-database >/dev/null 2>&1; then
        update-desktop-database "$apps_dir" >/dev/null 2>&1 || true
    fi
fi

if ! "$venv_py" -c "import tkinter" >/dev/null 2>&1; then
    echo "NOTE: Tkinter is missing, the GUI will not start."
    echo "      On Debian/Ubuntu: sudo apt install python3-tk  (then rerun setup.sh)"
fi

case ":$PATH:" in
    *":$bin_dir:"*) ;;
    *) echo "NOTE: $bin_dir is not on your PATH. Add it, e.g.:"
       echo '      echo '\''export PATH="$HOME/.local/bin:$PATH"'\'' >> ~/.bashrc' ;;
esac

echo
echo "Done. Try:  print-label --version   |   print-label \"Hello\" --preview   |   print-label-gui"
echo "To uninstall:  $install_dir/uninstall.sh"
