# Changelog

## [2.0.0] - 2026-12-27

The program is now an installable Python package. Four options have new names (see *Changed*); existing config and history files are still read.

The project is published under the European Union Public Licence 1.2 (EUPL-1.2), the license of the earlier project
Ircama/PT-P300BT since 2026-12-24. The code that had come from that project was rewritten from specifications of its
behaviour while it had no license; see `THIRD_PARTY_NOTICES.md`.

Tested on a PT-P300BT with the command line, including `--no-feed`, and the GUI, also after the rewrite (2026-12-21, 6 mm tape: multi-line text, bold markup, waiting for the label to finish). The PT-P950NW was not available: its network path is unchanged and checked against a simulated printer.

The Windows installer was built by the release workflow, which installs it, runs the installed command, checks that the running window blocks an uninstall and uninstalls it again. On Windows 11 it was installed by hand, a two-line label with the new alignment was printed from the installed window on a PT-P300BT, and it was uninstalled while the window was open: the uninstaller asked to close the window and then removed the folder, the Start menu entry, the desktop icon and the `PATH` entry, keeping settings and history (2026-12-27). Pairing with the help in the window was tried with a real PT-P300BT: Windows created the serial port and the window reported it.

### License
- **EUPL-1.2** (`LICENSE`). `THIRD_PARTY_NOTICES.md` records the origin and terms of the protocol code (CC0 and
  public domain) and of the bundled font.
- **Rewritten:** the command-line parser and its help texts, the text and image rendering, the printer job steps, the
  tape length report, `ptstatus`, the PyInstaller spec, the release and CodeQL workflows and the README passages taken
  from the earlier project. Labels come out as before: the new rendering was checked pixel by pixel against the old one.
- Removed `resources/happy-sun.pdf`; the README examples use `resources/sample-icon.png` and `.pdf` instead.
- Removed the `stale` and `python-syntax-checker` workflows; the `tests` workflow covers the syntax check.

### Added
- **Windows installer** (`printlabel-setup-<version>.exe` on the releases page): installs the window and the
  `printlabel` command for the current user, without Python and without administrator rights, with a Start menu
  entry, an optional `PATH` entry and an uninstaller. `printlabel-app.spec` and `installer/printlabel.iss` build it.
- **German as a second language of the window:** *More → Language* switches between English, the default, and
  German at once. `README.de.md` is a German translation of the README.
- **Text alignment:** `--align left`, `center` or `right` aligns the lines of a text with each other and places the
  label within `--fixed-length`; the window has three buttons for it. It replaces `-H`/`--center-text` and the
  config key `center_text`, which existing config and history files may still contain.
- **Pairing help on Windows:** without a paired printer the window says so and shows *Pair printer…*, which lists the
  steps, opens the Windows Bluetooth settings and reports the printer's serial port once it exists.
- **Uninstaller for Linux:** `setup.sh` puts an `uninstall.sh` into the install folder, and `./setup.sh --uninstall`
  does the same from the download. It removes the virtual environment, the scripts, the two commands and the menu
  entry, and leaves alone what it did not install, the settings and the print history.
  `setup.sh` in turn installs only into an empty folder or over an earlier install, and does not overwrite a
  `print-label` command it did not write.

### Changed
- **New window layout.** The preview is on top at a fixed height, so the form no longer moves while typing. *Print*
  is the one highlighted button; *Feed tape* and *Printer status* moved under *More*. The log is folded into a status
  line that shows the newest message, and unfolds by itself on a warning or an error. The window can no longer be made
  smaller than its controls need; on a low screen the log and the preview shrink. The dark theme also colours the menus and the size slider.
- **The code moved to `src/printlabel/`** and installs with `pip` or `pipx`, as the commands `printlabel`, `printlabel-gui`, `labelmaker` and `ptstatus`. `python printlabel.py` no longer exists; `python -m printlabel` does the same as `printlabel`.
- The large modules are split by responsibility: `cli`, `options`, `config`, `history`, `discovery`, `fonts`, `richtext` and `render`; the printer code is under `printer/` and the GUI under `gui/`.
- `setup.cmd` and `setup.sh` install into a virtual environment and remove the modules of older versions from the install folder. The wrappers find that environment by themselves, and still run from a checkout.
- `setup.sh` adds the GUI to the applications menu on Linux (`~/.local/share/applications/printlabel.desktop`), as `setup.cmd` creates a desktop shortcut on Windows.
- **Four options have new names:** `--fixed-width` is now `--fixed-length`, `--text-size` is `--text-length`,
  `--nocomp` is `--no-compression` (`-C` stays), and `--align center` replaces `-H`/`--center-text`. The old names
  are gone. The config key `fixed_width` is now `fixed_length`; the window and the history still read the old names from existing files.
- **Labels are fed out by default** in the window and with a config file from `--write-config`, as on the plain command
  line. Existing config files keep their setting. If feeding is off, `printlabel` says after printing that the label is
  still in the printer.
- Python 3.11 and Pillow 13 or newer are required; older Pillow versions have known security holes in reading images.
- `printlabel --help` groups the options by topic and has new help texts.
- While the image data is sent, a plain ASCII progress bar replaces the old digit display.
- The project is named `brother-printlabel`; the setup scripts remove the old
  `brother-labelprinter-cli` distribution from their environment.
- The release workflow attaches the Windows executable as well as the zip, and stops when the tag doesn't match the
  version in the package.
- The Noto Emoji font is installed with the package, together with its license (`THIRD_PARTY_NOTICES.md`).

### Security
- The wrappers and the window no longer run Python files from the folder they are started in, such as a foreign
  `serial.py` among the downloads. On Windows the program no longer starts `fc-match.exe` or `pdftoppm.exe` from there.
- A PDF given to `--merge` is no longer written to the temp folder, and `--preview-fonts` uses a new file name each
  time. The fixed names could be misused on a computer shared with other users.
- The workflows name the exact commit of every action they use.

### Documentation
- The README explains the new installation, waiting for a label to finish, and the tested hardware.
- The README explains why a `host` in a config file can make printing fail with `getaddrinfo failed` in some folders.
- The README says that serial printing from WSL needs WSL 1, and links the current iOS app.
- The structure diagram matches the real imports. `docs/releasing.md` lists the release steps.
- The README starts with a quick start for the window and for the console, shows the window in both themes, and
  says that Brother offers no program for a computer for the PT-P300BT.
- The README lists other Brother models that may work, untested, and how to try one. Results can be sent with the
  new *Printer report* issue form.

### Removed
- `requirements.txt` and `requirements-dev.txt`: dependencies are in `pyproject.toml`, with the extras `qr`, `pdf`, `all` and `dev`.
- The `old/` scripts, and the release step that deleted all but the newest GitHub release.

### Fixed
- Text that starts with a hyphen, such as `-5°C`, was taken for an option. The window and the wrappers now handle it; on
  the command line put `--` before the text.
- **`print-label.ps1 -Pair` failed with an error** and then said no printer was found. It now lists the steps and opens
  the Windows Bluetooth settings; Windows does the pairing.
- **Emoji were missing with a config file from `--write-config`**, which names the emoji font without a path, and for
  history entries whose stored path no longer exists. Both now use the font installed with the program.
- **Emoji in redirected output stopped the program on Windows**, for example `--history` or `--reprint` of a label with an
  emoji, or saving a PNG under such a name. The messages now show `?` in their place.
- **Bluetooth printing waits for the printer to finish** (up to 60 s) before it resets the printer and closes the port; the reply to the print command only meant that printing had started. A fault during the job now ends with an error message and exit code 1, and a failed label is not added to the history. If the printer stays silent, a notice says the label may still be coming out. `--ignore-media-error` also covers the media error a third-party cassette keeps reporting during the job. Network printing is unchanged. The idea comes from a change by Bartosz Fenski to the earlier project.
- **Centred text stays centred on a label of fixed length** (`--align center` with `--fixed-length`, before `--center-text` with `--fixed-width`). The idea comes from a change by Ircama to the earlier project.
- **Linux without a Bluetooth printer set up:** when there is no `/dev/rfcomm` device, the GUI says so at startup and `printlabel` says so when it looks for the port, both with the steps to take: install the `rfcomm` tool if it is missing, pair the printer, bind the device (again after every restart), join the group that owns serial devices, check with `--status`. Before, the error listed `/dev/ttyS0` to `ttyS31`. A named `/dev/rfcomm` port that does not exist gets the same steps at once instead of three failed attempts to open it. `--pair` prints these steps on Linux and no longer names `python printlabel.py`. The GUI log wraps at word boundaries.
- **"Permission denied" on a serial port (Linux, macOS)** is reported at once with its cause: the group that owns the device, the command to join it, and that the membership needs a new login (`newgrp` for the current terminal). It used to be retried three times and end with the advice to check that the printer is on and paired.

## [1.8.0] - 2026-10-15

Barcodes: Code 128 next to the QR code, in the CLI, the GUI and both wrappers. Along the way, QR codes and merged images now land inside the printable area on every tape width, not only on 12 mm.

### Added
- **`--barcode TEXT` renders a Code 128 barcode** before the label text, after the QR code if there is one, and works without label text. A new module, `code128.py`, encodes printable ASCII in code set B and packs digit runs two per symbol in code set C (four or more at the start or end, six or more in between); no extra package is needed. The bars are drawn at their final size and never resized: a module is 0.3 mm rounded to whole printer dots (2 on the PT-P300BT, 4 on the PT-P950NW), the barcode is as tall as the printable area, and 10-module quiet zones keep the text clear of it. A MAC address takes about 72 mm on the PT-P300BT. Characters outside ASCII 32-126 (umlauts, tabs) stop with an error that names the character and its position
- GUI: a *Barcode* field under *QR code*; history entries keep the barcode and reload it. `print-label.ps1 -Barcode` and `print-label.sh --barcode` pass it on
- `tests/test_barcode.py`: the 107 patterns are well formed (before the release they were also compared with python-barcode's table: no difference); symbol values for a MAC, an IP address and digit-only data; every column of the rendered barcode matches its module on both models; the barcode, QR code and images stay inside the printable area. Where zxing-cpp is installed, the rendered labels are decoded (PT-P300BT 6 and 12 mm, PT-P950NW 24 mm); before the release 815 sample strings decoded correctly

### Fixed
- **QR codes and merged images were placed for the 12 mm PT-P300BT tape only.** `--y-merge` defaulted to 12 dots, which is where the printable area starts on that tape alone (6 mm: 6.5, 9 mm: 9, PT-P950NW 12 mm: 11). On 6 mm tape a QR code lost its bottom rows to the unprintable edge and no longer scanned. Without `-Y` they now start where the printable area starts; 12 mm PT-P300BT labels are unchanged, and an explicit `-Y` still wins

## [1.7.3] - 2026-10-14

A GUI layout change: the printer model is chosen where the tape width is.

### Changed
- **GUI: *Model* moved from the *Device* section to the *Style* section, next to *Tape (mm)*.** The model decides which tape widths the list offers (PT-P950NW: up to 36 mm), but it sat in *Device*, which starts folded, so the wider tapes were easy to miss. *Device* now holds only the connection: serial/Bluetooth port or IP address and TCP port. Its folded summary still names the model
- `AGENTS.md`: the PT-P950NW is driven through the GUI or `printlabel --host`; `print-label.ps1` stays serial/Bluetooth-only for the PT-P300BT

## [1.7.2] - 2026-09-25

A Linux fix: bold text prints bold there again, and the Linux CI job, red since 1.4.0, passes.

### Added
- **`AGENTS.md` for coding agents** (Codex reads it, Claude Code too, also through `CLAUDE.md`): the repo layout and remotes, how to test and release, how to refresh the installed copy, and the pitfalls earlier sessions ran into — the PowerShell 5.1/BOM rule, the GUI's missing argument parser, Google Drive quirks and which config files belong to the user

### Fixed
- **`**bold**` printed as plain text on Linux when the font was given by name** (the default `arial.ttf`, `--font Calibri`, the GUI's font list). The bold lookup tries the Windows file name first (`arial bold` → `arialbd.ttf`), and on Linux `fc-match` answers every name with some font — here the regular fallback face, which was then taken as the bold one, so the sibling search that finds `DejaVuSans-Bold.ttf` never ran. An alias that resolves to the regular face is now ignored. Fonts given as a file path were not affected. A new test simulates the `fc-match` answer, so the Windows test run catches this as well

## [1.7.1] - 2026-08-13

A documentation pass: the config example documents itself, and the claims the README made about the tooling were checked against it.

### Added
- **`printlabel.config.example.json` documents itself.** A `_documentation` section names the type, the generated default and the no-config behaviour of every setting, describes each printer-profile field with its default, and carries minimal / network / calibration / third-party-tape examples. The local `printlabel.config.json` is gitignored now — it holds machine-specific ports and addresses — while the documented example stays tracked

### Fixed
- **`print-label.sh --help` no longer truncates.** It printed a fixed line range of its own header comment, which stopped before the `--model`, `--tape-width`, third-party-tape and passthrough lines added later; it now prints the comment block up to the first non-comment line (measured: 21 lines of help before, 28 after)
- The README dependency graph was missing five real imports (`printlabel.py → ptstatus.py`, `printlabel.py → labelmaker_encode.py`, `printer_profiles.py → ptstatus.py`, `labelmaker_encode.py → ptcbp.py`, `ptstatus.py → ptcbp.py`)
- Corrected README claims: `--model` also takes config-defined models (since 1.6.0); `--write-config` writes the CLI settings, not the four GUI-only keys as well; the `--status --json` sample is abridged, not the whole object; `printlabel.exe` is built by the tag workflow and is not checked in; and `print-label.ps1` wraps the serial/Bluetooth workflow only — `--host`, `--model` and tape widths above 12 mm are CLI-only, which the README claimed was interface parity
- `Ctrl+Enter` (print) was bound but listed in neither the README nor the GUI's own *Keyboard shortcuts* help
- Two slips in the new `_documentation` block itself: a printer's default `label` is its entry name as written, not the normalized key, and the config search order left out `PRINTLABEL_CONFIG`

## [1.7.0] - 2026-08-13

Hardening of the configurable-printer registry from 1.6.0, plus the GUI and CLI edge cases found alongside it.

### Added
- **Image-only labels.** `--merge FILE` no longer needs label text, and the GUI's *Image* field prints, previews and saves on its own — Print/Save used to refuse with "enter label text first" whenever the text box was empty
- The GUI's **Feed** button passes the selected model, tape width and *Third-party tape* flag, so feeding works on a printer whose cassette is not recognised. `print-label.ps1` passes `-TapeWidth` and `-ThirdPartyTape` through on feed-only runs for the same reason
- History entries restore the *Third-party tape*, *Center text*, *Fixed width* and *Image* settings as well, and `ignore_media_error` is recorded with each print
- `center_text` is read from the config file, like the other defaults

### Fixed
- **`--feed` no longer damages QR-only or image-only jobs.** Feed with nothing to render prints a throwaway dot so the tape moves; that dot was being injected into any job without label text, which stretched the label (measured: 64 → 76 dots), forced the font scale to 1 and dropped the print from the history
- **Duplicate `model_code` or `label` in the `printers` section is rejected.** Both are used to look a printer up and the lookup takes the first match, so a copied entry with an unchanged code silently printed at the other model's raster width. Omitting `model_code` now assigns a private one by scanning for a free value, instead of hashing the name — `hash()` is salted per process, so the same config could produce different codes on different runs
- **`--write-config` no longer changes the geometry it writes.** The dot pitches were rounded to six decimals on the way out, which moved 86/12 across a rounding boundary and made 9 mm tape render one dot taller than the built-in default once the file was read back
- **Overriding a built-in's `model_code` no longer breaks `--model auto`.** The default and the network fallback were module constants, so pointing `pt-p300bt` at a different code made every offline render fail with "Unsupported printer model"; both are looked up by name now
- **The model registry is reloaded atomically.** It is reloaded on every `parse_args()`, which the GUI calls from its preview worker while the main thread reads the same table — changing the model dropdown mid-render could hit the reset-then-load window and raise "unknown printer" or "dictionary changed size during iteration". Reload and every read now share a lock. Measured over 5 s of continuous reloading: 15 259 partial-registry observations and 2 284 errors before, 0 and 0 after
- Re-registering a printer that was assigned a private code keeps that code instead of failing validation for not fitting in one byte
- The GUI stays usable when the config's `printers` section is invalid: it falls back to the built-ins and leaves the file untouched for repair, instead of listing no models
- `--repeat` is used for every repeat count, so repeating single-line text works in the GUI as it does for multi-line
- Deleting a history entry removes exactly the selected record; identical labels printed in the same second no longer take each other down
- `--unicode` reports an invalid escape (out of range, or a surrogate) instead of raising a bare `ValueError`
- The GUI reverts to system DPI awareness. Per-monitor awareness leaves the window at the first monitor's scale when it is dragged to a differently scaled one, because Tk does not act on `WM_DPICHANGED`

## [1.6.0] - 2026-08-13

### Added
- **Printers are configurable.** The model table was hardcoded; a `"printers"` section in the config file now adds new models or overrides the built-in ones. Each entry gives the print-head width, the tape widths with their printable heights, the dot pitch and the status byte the printer reports. A model defined there is immediately usable as `--model <name>`, appears in the GUI's *Printer model* dropdown with its own tape widths, and is recognised automatically when such a printer is connected
- Overriding a built-in changes **only the fields listed**, so `"pt-p300bt": {"feed_dot_mm": 0.1411}` recalibrates the length estimate for one unit without restating the model
- `--write-config` now writes the whole settings file *including* both built-in printer definitions, so it doubles as the schema for adding your own. Entries whose name starts with `_` are ignored and can hold notes
- Printer definitions are validated on load — a printable height taller than the print head, a `total_pins` that is not a positive multiple of 8, a non-positive pitch or an unknown `connection` are rejected naming the printer and the field. The GUI reports the problem in its log and falls back to the built-ins

### Changed
- `--model` no longer uses a fixed argparse choice list (the config is read after the command line, so config-defined models were being rejected); unknown names are reported afterwards with the full list of what is available. `--tape-width` likewise accepts any positive width and is validated against the selected model
- **CodeQL workflow is manual-only.** Repairing its trigger in 1.4.0 made it run for the first time — and fail on every push, because code scanning needs a public repository or GitHub Advanced Security, and this repository is private. It is now `workflow_dispatch` only, with the steps to re-enable recorded in the file
- All workflows moved to `actions/checkout@v5`, `actions/setup-python@v6` and `codeql-action@v4`, clearing the Node 20 deprecation warnings

## [1.5.0] - 2026-08-13

The GUI polish tier of the design review of 2026-08-13.

### Added
- **Dark mode**: *View → Dark theme*, remembered in the config. Light mode keeps the platform's native look; dark switches to the `clam` theme, which is the only stock one that accepts colours
- **Menu bar** (File / Printer / View / Help) with accelerators, plus *Help → Label text formatting* and *Keyboard shortcuts*
- **`Ctrl+B` wraps the selected label text in `**…**`**, so bold is discoverable without knowing the markup
- **Center text**, **Fixed width (mm)** and an **Image** field with a file picker — three CLI features (`--center-text`, `--fixed-width`, `--merge`) that had no GUI control
- **History dialog**: a filter box that narrows the list as you type, a Delete button (with confirmation), Enter to load, and it is modal now so the form cannot change underneath it
- `printlabel.write_history()` for rewriting the history file, used by the delete action

### Changed
- **The preview renders in a worker thread.** It ran on the UI thread, so every keystroke froze the window for the length of a render — worst on a first-time font lookup that walks whole font directories. A generation counter discards renders the user has already typed past, and the debounce dropped from 400 ms to 250 ms since the UI no longer blocks. Measured: 301 UI updates served during a render that previously blocked
- `printlabel.parse_args()` accepts an explicit argv. The GUI used to swap `sys.argv` around each in-process render, which is a process-wide global and unsafe from a worker thread
- The font dropdown lists only fonts that actually resolve on this machine, instead of the full Windows-centric alias table
- Colours moved out of the widgets into the theme, so the log, indicators, hints and preview follow the selected palette

## [1.4.2] - 2026-08-13

The remaining low-severity findings from the code review of 2026-08-13.

### Fixed
- `--text-size` smaller than `--h-padding` + `--end-margin` divided by zero (or stretched by a negative factor); it now explains what to change. The trailing-black trim after the stretch is bounded to the padding area, so ink reaching the top-right corner is no longer eaten
- `--font-scale 0` was silently treated as "no scaling" and negative values crashed inside `ImageFont.truetype`; both are rejected now
- An image taller than the print head was silently clipped on both edges by `read_png` (Pillow accepts a negative paste box); it now reports the size and the head width. Image errors on the `--image` path reach `p.error()` instead of a traceback
- `ptcbp.Opcode.deserialize` parsed parameters in native byte order while the serializer writes little-endian
- `process_image` and `read_png` kept the source file open until garbage collection, which on Windows can block renaming or deleting it; the unused `pixels = img.load()` is gone
- `print-label.sh`: an option missing its value died with `$2: unbound variable` under `set -u`; it now names the option and exits 2
- `print-label.ps1`: `-X N` without text printed a blank label (a run of spaces is truthy, so it slipped past the usage guard); the elevation tip escapes apostrophes and suggests the PowerShell that is actually installed
- `setup.cmd`: the desktop-shortcut step was unchecked and quote-fragile, and "Done" was printed even when it failed
- GUI: a fractional `font_scale` from the config or history was truncated rather than rounded

### Changed
- The misleading `dither=FLOYDSTEINBERG` on a `convert('L')` is gone — Pillow ignores it there; binarisation is the `--threshold` comparison, which is deliberate for label text. The PT-P300BT's two different dot pitches are documented where they are defined
- Removed `Improvements.txt` (a fully completed work order, still in git history) and an unused `import serial`

## [1.4.1] - 2026-08-13

Follow-up on the two code reviews of 2026-08-13: the highest-value items that were still open.

### Added
- The GUI preview is drawn in the **loaded cassette's colours** (black on yellow, white on black, black on clear …) with a hinted tape edge, once the printer has reported them; an unknown cassette keeps the honest black-on-white preview. The caption names the tape ("· Yellow tape")
- Tests for `do_print_job`'s refusal logic — untested until now, and the branch `--ignore-media-error` had extended: a ready printer receives the job, a genuine fault blocks it, `--ignore-media-error` never waves a genuine fault through (alone or combined with a media error), and a media error is excused only with the flag

### Fixed
- `do_print_job` called `sys.exit(1)` from inside a library function; it now raises `PrinterNotReady`, which the CLI turns into the same message and exit code. A dropped link mid-print is reported instead of raising a traceback
- `assert data is not None` in both entry points disappeared under `python -O`; replaced with real checks
- A powered-off printer could still raise a raw `TimeoutError` traceback from the status query
- `--history 0` printed "Last 0 of 13 printed labels" and then listed all of them; a non-positive count is now rejected, and `load_history(limit=0)` returns nothing rather than everything

## [1.4.0] - 2026-08-13

Device awareness, printer-model selection, and support for tapes the printer cannot identify. Based on the GUI design review of 2026-08-13.

### Added
- **Device status strip in the GUI**: *Printer*, *Tape* and *Power* indicators, each a coloured shape plus text (green dot ready, amber triangle warning, red cross error, grey ring unchecked), so the connection and cassette state are visible without reading the log. Refreshed by the *Check printer* button (`Ctrl+R`) and automatically after every print or feed; the GUI never polls the printer on its own
- **`--status --json`**: the status reply as a single JSON object on stdout (progress and retries go to stderr); an unreachable printer yields `{"online": false, "error": …}` and exit code 1. `ptstatus.status_to_dict()` provides the same data programmatically
- **Third-party ("China") tape support**: clone cassettes have no ID resistor, so the printer reports "media not loaded" and 0 mm — indistinguishable from an empty bay. `--tape-width MM` now supplies the geometry when the cassette cannot be identified (a genuine cassette still wins), and the new `--ignore-media-error` allows printing despite the media error. Only the "media not loaded"/"replace media" bits are excused; cover open, cutter jam, overheating and every other fault still abort. Exposed as a *Third-party tape* checkbox in the GUI, `-TapeWidth`/`-ThirdPartyTape` in `print-label.ps1`, and passthrough in `print-label.sh`
- **`--model pt-p300bt|pt-p950nw`**: selects the printer geometry for offline rendering, previews and `--preview-fonts`, and validates the tape width against that model. Default `auto` = whatever the printer reports. Stored in the config and in the print history
- **Network printing in the GUI**: a Device section with a serial/network choice, the printer's IP address and TCP port, and a dropdown of detected serial ports with *Rescan*
- Job **progress bar, Cancel button and timeout** (90 s for status, 300 s for print), plus keyboard shortcuts (`Ctrl+P`, `Ctrl+S`, `Ctrl+R`, `Ctrl+H`, `Esc`)
- **Blinking status indicator**: the *Printer* indicator blinks whenever the printer reports an error, in step with the device's own blinking red status LED, and its tooltip names the cause. With a third-party cassette the LED blinks for as long as the tape is loaded ("media not loaded" after insertion, "replace media" after printing) — the GUI now says so instead of leaving the user to wonder, and adds "— printing anyway" when the override is active. Tooltips were added to the tape indicator as well
- Tests for the raster/status/model/tape-override paths (53 tests total)

### Fixed
- **The test suite inherited the developer's own `~/.printlabel.json`**, so a personal config (for example `"tape_width": 9`) silently changed the rendered geometry and made assertions fail locally while CI stayed green. Config paths are now resolved per call instead of at import time, the new `PRINTLABEL_CONFIG` environment variable pins or disables the config search, and `tests/conftest.py` runs the whole suite against a throwaway home, config and history
- **`**bold**` markup had no effect on Windows.** The bold lookup fell through to a directory search that ignored the requested style, so it returned the *regular* file (`calibri.ttf` instead of `calibrib.ttf`) — and because a font was returned, the synthetic-bold fallback never engaged either, leaving bold text identical to plain. Bold faces are now found by their Windows sibling names (`calibri.ttf`→`calibrib.ttf`, `comic.ttf`→`comicbd.ttf`, `cour.ttf`→`courbd.ttf`, `NotoSans-Regular.ttf`→`NotoSans-Bold.ttf`), `fc-match` results are only accepted when they differ from the regular face, and a family with no bold (e.g. Impact) now correctly reports none so the stroke fallback applies. Measured ink increase: Arial +57%, Comic Sans MS +33%, Consolas +30%, Impact +43% (synthetic)

### Changed
- **GUI restructured** into *Label*, *Style*, *Output* and *Device* sections with a status strip on top; the window title and tape widths follow the selected model
- **Compact layout**: font + font scale on one line, tape width next to the third-party checkbox, copies + repeat + feed on one line. The *Device* section (printer model, serial port or IP address) collapses to a one-line summary like `PT-P300BT · COM3` and remembers its open/closed state in the config (`device_expanded`). Hover tooltips explain copies vs. repeat and the third-party checkbox
- `labelmaker.py` no longer claims "did not return completion status **over TCP**" when the printer is connected over Bluetooth/serial
- The GUI log now drops argparse usage dumps (16 lines of noise that used to bury the real error) and colours errors, warnings and progress steps
- The preview caption reports model, tape width, resolved font size and zoom factor in addition to length and print time
- All GUI settings are persisted, not just four: model, host, TCP port, copies, repeat, feed and the third-party flag were previously lost on exit
- Per-monitor DPI awareness on Windows, so the preview stays sharp on scaled displays
- `--write-config` now also writes `model`, `tcp_port` and `ignore_media_error`

## [1.3.1] - 2026-08-13

Fixes from the deep code review of 2026-08-13.

### Fixed
- **Status register read out of bounds**: `StatusRegister` was 36 bytes because of native struct alignment, so unpacking the 32-byte reply copied 4 bytes past the buffer and parsed `hw_settings` from the wrong offset. The struct is now `_pack_ = 1`
- A label longer than 49.9 cm refused to print but exited with status 0, so wrappers reported success. It now exits 1
- Font auto-sizing looped forever for text with no measurable height (e.g. whitespace only); the size search is now capped
- `--unicode` mangled non-ASCII input (`äöü €`) and swallowed line breaks; escapes are now expanded with a targeted replacement
- Emoji text with bold markup crashed when no emoji font was available
- Unreadable or invalid `--merge` images, and unsupported `--tape-width` values in offline rendering, now produce a clean error instead of a traceback
- PDF input no longer writes (and overwrites) `<name>.png` next to the source file; the page is rendered into the temp directory
- The serial port / socket is now closed even when the closing printer reset fails on a dropped link
- A garbled status reply now reports a descriptive error, and the network status fallback also handles dropped connections
- **GUI**: a failing subprocess launch no longer leaves the window permanently busy; worker results are handed to the main thread through a queue instead of calling tkinter from the worker; non-numeric spinbox content no longer raises; the "Feed after print" checkbox is no longer overridden by a config file; label text that looks like a port (`COM7`, `none`) is treated as text
- **`print-label.ps1`**: COM-port detection returned a garbage port (e.g. `COMEC7949655451`) when Bluetooth exposed two port entries; the install directory is taken from `$PSScriptRoot`; a missing Python is detected; the script exits non-zero when printing or feeding fails
- **`print-label.sh`**: unknown short options are passed through instead of being printed on the label; `--port` now maps to the network TCP port, not `--comport`; `--feed` is passed explicitly so a config file cannot override it
- CodeQL workflow ran on the non-existent `master` branch with retired actions and `write-all` permissions
- README pointed at the upstream repository, which lacks most of this fork's features, and documented only part of the CLI options
- Repo-wide `*.png` / `*.jpg` gitignore rules removed; `pytest` moved to `requirements-dev.txt`

### Added
- `tests/test_protocol.py`: tests for raster encoding, status-register parsing, the connection layer, and the network printer-context fallback. The QR and reprint tests now assert what their names claim

## [1.3.0] - 2026-07-19

### Fixed
- `print-label.ps1` failed to parse under Windows PowerShell 5.1, which silently broke `-Pair` (the pairing code re-launches itself under 5.1 for WinRT access). Two causes: the file was saved as UTF-8 without BOM (5.1 misreads the encoding and produces phantom syntax errors) and one PS7-only ternary. The file now ships with a BOM and 5.1-compatible syntax, verified with both parsers

### Added
- **MAC-based COM port auto-detection on Windows**: `printlabel.py` now reads the paired printer's Bluetooth MAC from the registry (`BTHPORT\Parameters\Devices`, no admin rights needed) and matches it against the serial ports' hardware IDs. Auto-detection now works even with many generic Bluetooth COM ports, without the PowerShell wrapper
- **GUI settings persistence**: font, font scale, tape width, and port are loaded from the shared config file (`printlabel.config.json` / `~/.printlabel.json`) at startup and saved back on close — the CLI reads the same file
- **CI test workflow** (`.github/workflows/tests.yml`): the pytest suite runs on every push/PR on Windows and Linux; the GUI error-path test was made portable (on Linux, fc-match resolves any font pattern to a fallback, so a bogus font name is not a usable error trigger)

## [1.2.0] - 2026-07-19

### Added
- **Print history**: every successfully printed label is recorded with its timestamp and full settings (text, font, scale, tape width, QR, repeat, copies, margins, …) in `~/.printlabel_history.jsonl` (override with the `PRINTLABEL_HISTORY` environment variable; capped at 500 entries)
- `--history [N]` lists the last N printed labels (default: 10)
- `--reprint N` reprints history entry N (1 = most recent) with its stored settings; combine with `--preview` to inspect it first
- `--no-history` skips recording for a single print
- GUI **History…** button: browse past labels and load one back into all fields with a double-click
- History works through every interface (CLI, PowerShell wrapper, shell wrapper, GUI) since all printing goes through `printlabel.py`; feed-only dummy labels are not recorded

## [1.1.0] - 2026-07-19

### Added
- `printlabel_gui.py`: Tkinter GUI with live preview (in-process via the shared render pipeline, pixel-identical to the print), font picker with friendly names, font scale slider, tape width, repeat/copies, QR code field, and Print / Save PNG / Feed / Status buttons running the CLI in a background thread
- `print-label.sh`: cross-platform shell wrapper (Linux, WSL, macOS, Git Bash) with the same defaults as `print-label.ps1`; unknown options pass through to `printlabel.py`
- GUI launchers: `print-label-gui.cmd` (Windows double-click, no console window via `pythonw`), `print-label-gui.sh` (Linux/macOS with a Tkinter availability check), plus `-Gui` in `print-label.ps1` and `--gui` in `print-label.sh`
- Installers: `setup.cmd` (Windows: pip dependencies, copy to `%USERPROFILE%\PT-P300BT`, desktop shortcut for the GUI) and `setup.sh` (Linux/WSL/macOS: private virtualenv in `~/.local/share/pt-p300bt`, `print-label`/`print-label-gui` commands in `~/.local/bin`); wrapper scripts accept a `PRINTLABEL_PYTHON` override so the launchers can pin the venv interpreter
- `--qr TEXT` option (and `-QR` in `print-label.ps1`): renders a QR code before the label text; requires the optional `qrcode` package
- `--version` option in `printlabel.py`; `print-label.ps1 -Version` now shows both the wrapper and the Python tool versions from a single source
- Automatic emoji font detection: `NotoEmoji-Regular.ttf` next to `printlabel.py` (or in the current directory) is used without passing `--emoji-font`; pass `--emoji-font ""` to disable
- Offline regression test suite in `tests/` (`python -m pytest tests/`): preview rendering, deterministic output, emoji segmentation, QR, and the `NONE`-port regression

### Fixed
- `print-label.ps1 -Preview` and `-PreviewFonts` were broken: they passed the dummy port `NONE`, which the retry logic tried to open as a real serial port (~8 s failure). The wrapper now uses `--preview`/`--preview-fonts`, and `printlabel.py` additionally treats port `NONE` as an offline preview for older wrappers
- Emoji segmentation now handles flags (regional indicators), variation selectors, ZWJ sequences, and keycaps as single clusters instead of splitting them between fonts
- Mixed-text vertical alignment now measures the whole emoji segment instead of only its first character
- Auto font sizing no longer risks probing size 0/negative when the text cannot fit; a warning is printed instead
- `--text-size` no longer hangs or crashes on labels whose right edge is fully black

### Changed
- `print-label.ps1` is now a thin wrapper (~440 → ~380 lines, no duplicated logic): font resolution, previews, status queries, feeding, and copies are delegated to `printlabel.py`. Bluetooth pairing (WinRT), PnP device reset, COM-port discovery, and colored output remain in PowerShell
- `-Copies` now uses `printlabel.py --copies`, printing all copies over a single printer connection instead of reconnecting per copy
- `--preview-fonts` renders all fonts in-process instead of spawning one Python subprocess per font (~30 s → ~4 s)
- Auto font sizing uses binary search instead of growing the size one point at a time

## [1.0.1] - 2026-03-20

### Added
- `-Version` switch: shows script version and exits; version is also shown in the help text
- `-X <n>` parameter: repeats the label text N times on a single label (e.g. `.\print-label.ps1 "MYTEXT" -X 3` prints `MYTEXT MYTEXT MYTEXT`); works with `-Preview`
- Emoji support via NotoEmoji-Regular.ttf: preflight check now reports whether emoji rendering is active and how to open the emoji picker (Windows Key + .)
- Help text updated: `[text]` is shown as optional and all new options documented

### Fixed
- `-Status` output: Python tracebacks and `SerialException` errors are now shown in **red**; `Extended error:` and other non-error lines remain normal color
- `-Status` mode now retries once automatically on Bluetooth semaphore timeout (`OSError 121`) before reporting failure
- `Errors:` field in status output is highlighted in red only when it contains an actual error (not `None`)

### Changed
- `[text]` (formerly `-MyInput`) is now clearly documented as optional in the help text
