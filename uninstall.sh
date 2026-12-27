#!/usr/bin/env bash
# Uninstaller for the PT-P300BT label printer tools (Linux, WSL, macOS).
# Removes what setup.sh installed: the virtualenv and the scripts in the
# install directory, the "print-label" and "print-label-gui" commands and the
# menu entry. Settings (~/.printlabel.json) and the print history stay.
#
# setup.sh copies this script into the install directory, so it also works
# after the download is gone.
#
# Usage:
#   ~/.local/share/pt-p300bt/uninstall.sh    # the copy in the install directory
#   ./setup.sh --uninstall                   # from the download, default location
#   ./setup.sh --uninstall /opt/pt-p300bt    # custom install directory

set -euo pipefail

# The script deletes itself, so it must be read completely before it runs.
main() {
    local here install_dir bin_dir desktop key value name file exec_path left
    here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)

    if [ $# -gt 0 ]; then
        install_dir=$1
    elif [ -f "$here/install-manifest" ]; then
        install_dir=$here
    else
        install_dir="$HOME/.local/share/pt-p300bt"
    fi
    if [ ! -d "$install_dir" ]; then
        echo "Nothing to uninstall: $install_dir does not exist."
        exit 1
    fi
    install_dir=$(cd -- "$install_dir" && pwd)

    # Where the commands and the menu entry went is recorded by setup.sh.
    bin_dir=
    desktop=
    if [ -f "$install_dir/install-manifest" ]; then
        while IFS='=' read -r key value; do
            case $key in
                bin_dir) bin_dir=$value ;;
                desktop) desktop=$value ;;
            esac
        done < "$install_dir/install-manifest"
    elif [ -e "$install_dir/pyproject.toml" ] || [ -e "$install_dir/setup.sh" ] || [ -e "$install_dir/src" ]; then
        # A download or development checkout also holds print-label.sh and
        # perhaps a venv, but nothing in it was installed.
        echo "ERROR: $install_dir is a copy of the source, not an install; nothing removed." >&2
        exit 1
    elif [ -f "$install_dir/venv/pyvenv.cfg" ] && [ -f "$install_dir/print-label.sh" ]; then
        # Installed by a setup.sh that wrote no manifest yet: default locations.
        bin_dir=${PT_BIN_DIR:-"$HOME/.local/bin"}
        desktop="${XDG_DATA_HOME:-$HOME/.local/share}/applications/printlabel.desktop"
    else
        echo "ERROR: $install_dir was not installed by setup.sh; nothing removed." >&2
        exit 1
    fi

    echo "=> Uninstalling from $install_dir"
    cd /

    # The commands and the menu entry are removed only if they belong to this
    # install: another install or the user's own script can have the same name.
    if [ -n "$bin_dir" ]; then
        for name in print-label print-label-gui; do
            file="$bin_dir/$name"
            [ -f "$file" ] || continue
            if grep -qF -- "\"$install_dir/$name.sh\"" "$file"; then
                rm -f -- "$file"
                echo "   removed $file"
            else
                echo "   kept $file (it starts another install)"
            fi
        done
    fi

    # The menu entry starts the print-label-gui command. It goes when that
    # command is gone, and stays while another install still provides it.
    if [ -n "$desktop" ] && [ -f "$desktop" ]; then
        exec_path=$(printf '%s' "$bin_dir/print-label-gui" \
            | sed -e 's/[\\"`$]/\\&/g' -e 's/\\/\\\\/g' -e 's/%/%%/g')
        if [ ! -e "$bin_dir/print-label-gui" ] && grep -qxF -- "Exec=\"$exec_path\"" "$desktop"; then
            rm -f -- "$desktop"
            echo "   removed $desktop"
            if command -v update-desktop-database >/dev/null 2>&1; then
                update-desktop-database "$(dirname -- "$desktop")" >/dev/null 2>&1 || true
            fi
        else
            echo "   kept $desktop (it starts another install)"
        fi
    fi

    # Only the files setup.sh put there, never the directory as a whole: it
    # can be one the user chose and keeps other things in.
    if [ -f "$install_dir/venv/pyvenv.cfg" ]; then
        rm -rf -- "${install_dir:?}/venv"
        echo "   removed $install_dir/venv"
    fi
    for name in print-label.sh print-label-gui.sh README.md CHANGELOG.md uninstall.sh install-manifest; do
        rm -f -- "${install_dir:?}/$name"
    done
    if rmdir -- "$install_dir" 2>/dev/null; then
        echo "   removed $install_dir"
    else
        left=$(ls -A -- "$install_dir" 2>/dev/null | head -n 5 | tr '\n' ' ')
        echo "   kept $install_dir, it holds other files: $left"
    fi

    echo
    echo "Done. Your settings and print history were not touched:"
    echo "  ~/.printlabel.json  ~/.printlabel_history.jsonl"
    exit 0
}

main "$@"
