# PyInstaller recipe for the folder the Windows installer packs: the command
# line program and the window, sharing one set of libraries.
#
#   python -m PyInstaller --noconfirm printlabel-app.spec
#
# The result is dist/printlabel-app/ with printlabel.exe (console) and
# printlabel-gui.exe (no console window). The window runs its print jobs
# through the printlabel.exe next to it. installer/printlabel.iss turns the
# folder into a setup program; printlabel.spec builds the single-file program.
from pathlib import Path

root = Path(SPECPATH)
package_dir = root / 'src' / 'printlabel'

# The emoji font and its licence, found next to the package at run time.
package_data = [
    (str(path), 'printlabel/data')
    for path in sorted((package_dir / 'data').iterdir())
    if path.suffix.lower() in ('.ttf', '.txt')
]


def analyse(script):
    return Analysis([str(root / script)], pathex=[str(root / 'src')], datas=package_data)


cli = analyse('pyinstaller_entry.py')
gui = analyse('pyinstaller_gui_entry.py')

cli_exe = EXE(PYZ(cli.pure), cli.scripts, [], exclude_binaries=True,
              name='printlabel', console=True, upx=False)
gui_exe = EXE(PYZ(gui.pure), gui.scripts, [], exclude_binaries=True,
              name='printlabel-gui', console=False, upx=False)

COLLECT(cli_exe, cli.binaries, cli.datas, gui_exe, gui.binaries, gui.datas,
        name='printlabel-app', upx=False)
