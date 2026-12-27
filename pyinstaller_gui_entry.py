"""Start script of the window for the PyInstaller build (printlabel-app.spec)."""
import ctypes
import sys

from printlabel.gui.app import main

# While this named mutex exists, the installer and the uninstaller ask to
# close the window first (AppMutex in installer/printlabel.iss). Otherwise an
# uninstall would leave the files behind that the running window keeps open.
if sys.platform == "win32":
    _running = ctypes.windll.kernel32.CreateMutexW(None, False, "brother-printlabel-gui")

main()
