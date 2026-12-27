"""Print labels on Brother P-touch printers."""
import os

# Windows looks for programs in the working folder before PATH. Without this, an
# fc-match.exe or pdftoppm.exe lying in a download folder would be started there.
# Other systems ignore the variable.
os.environ.setdefault("NoDefaultCurrentDirectoryInExePath", "1")

__version__ = "2.0.0"
