# PyInstaller recipe for a single-file console build of the printlabel CLI.
#
#   python -m PyInstaller --noconfirm printlabel.spec [-- --release-tag vX.Y.Z]
#
# The result is dist/printlabel.exe (dist/printlabel elsewhere). With
# --release-tag, as the release workflow passes it, the build stops unless the
# tag names the version in src/printlabel/__init__.py.
import argparse
import re
from pathlib import Path

root = Path(SPECPATH)
package_dir = root / 'src' / 'printlabel'

spec_options = argparse.ArgumentParser(prog='printlabel.spec')
spec_options.add_argument('--release-tag', help='git tag being released, e.g. v2.0.0')
options = spec_options.parse_args()

if options.release_tag:
    init_text = (package_dir / '__init__.py').read_text(encoding='utf-8')
    version = re.search(r'^__version__\s*=\s*["\']([^"\']+)["\']', init_text, re.M).group(1)
    if options.release_tag.lstrip('v') != version:
        raise SystemExit(
            f'Tag {options.release_tag} does not match the package version {version}.')

# The emoji font and its licence, found next to the package at run time.
package_data = [
    (str(path), 'printlabel/data')
    for path in sorted((package_dir / 'data').iterdir())
    if path.suffix.lower() in ('.ttf', '.txt')
]

analysis = Analysis(
    [str(root / 'pyinstaller_entry.py')],
    pathex=[str(root / 'src')],
    datas=package_data,
)
bundle = PYZ(analysis.pure)

exe = EXE(
    bundle,
    analysis.scripts,
    analysis.binaries,
    analysis.datas,
    [],
    name='printlabel',
    console=True,
    upx=False,
)
