# PT-P300BT label printer tools

Python package `printlabel` (under `src/`) with a CLI, a Tkinter GUI and PowerShell/bash wrappers for Brother
P-touch printers. Tested hardware: PT-P300BT over Bluetooth serial, tested on 2.0; PT-P950NW over TCP port 9100, last
printed in April 2026 and only simulated since. Don't change the network print path without such a printer to test on.
EUPL-1.2. It grew out of a fork of Ircama/PT-P300BT, which is under the EUPL-1.2 since 2026-12-24; the code that came
from it was rewritten for 2.0.0 while it had no license (see `THIRD_PARTY_NOTICES.md`). Code from that project may be
ported only if the user asks, with its origin recorded in `THIRD_PARTY_NOTICES.md`. Don't port from unlicensed sources,
and don't change the license back: MIT is not among the EUPL's compatible licenses.

## Git
- Upstream is Ircama/PT-P300BT; don't push there.
- Stage files by name rather than with `git add -A`; the tree can hold uncommitted work from another agent.
- Machine-specific notes, if present, are in `AGENTS.local.md` (git-ignored).

## Tests
- `pip install -e ".[dev]"`, then `python -m pytest tests/ -q` (about 25 s). `tests/conftest.py` isolates config and
  history. `tests/test_golden_bytes.py` pins the bytes sent to the printer: if it fails, re-test on hardware before updating it.
- CI runs the suite on windows-latest and ubuntu-latest. On Linux `fc-match` answers every font name with a fallback
  (DejaVu), so font code can pass on Windows and fail there. A `python:3.12-slim` container with `fontconfig`,
  `fonts-dejavu-core` and `libtk8.6` reproduces the Linux job.
- After pushing, check the run: `gh run list -R PhilippCHBE/brother-printlabel --workflow tests.yml -L 1`.

## Things that break easily
- `print-label.ps1` must parse under Windows PowerShell 5.1 and stay UTF-8 with BOM, because users
  without PowerShell 7 run it there. Avoid PS7-only syntax (`? :`, `?.`, `??`). Parse check:
  `powershell.exe -NoProfile -Command "$e=$null; [void][System.Management.Automation.Language.Parser]::ParseFile((Resolve-Path print-label.ps1).Path,[ref]$null,[ref]$e); $e.Count"`
- `printlabel-gui` ignores command-line arguments; any invocation opens a window. Check it by importing it or
  driving it from a script.
- With a printer connected, its status decides the model and tape; `--model` and the config only count offline. A
  history entry or config can name another model than the one that printed.
- `python -m` and `python -c` look in the working folder first, so a foreign `serial.py` there would run. Start Python with
  `-P` or `PYTHONSAFEPATH=1` (the wrappers and `jobs.py` do), not `-I`, which drops the `PYTHONPATH` of a source checkout.
- Label text goes last on the command line, after `--`; anything added behind it becomes text.
- Render experiments need `--preview`. Without it `printlabel` opens the printer port, and `-n` still sends the job.
- `src/printlabel/printer/protocol/` is derived from two public-domain gists (see `THIRD_PARTY_NOTICES.md`). Keep it behind
  its current interface so it can be replaced as a unit, and don't restructure it.
- Settings live in `~/.printlabel.json`, `printlabel.config.json` and `~/.printlabel_history.jsonl`. Leave them alone;
  for experiments point `PRINTLABEL_CONFIG` and `PRINTLABEL_HISTORY` at scratch files.
- A Windows PC can list many generic Bluetooth COM ports. Auto-detection finds the printer by the paired MAC address
  from the registry (`windows_bluetooth_printer_macs`), not by port name.
- Third-party cassettes report "Media not loaded" / 0 mm, which is indistinguishable from an empty bay. Print with
  `--tape-width MM --ignore-media-error`.

## Release checklist
See `docs/releasing.md`.

## Open items
- EAN-13 barcodes: not built. Code 128 (`--barcode`, 1.8.0) covers the labels in use (hostnames, IPs, MACs); add EAN only
  for a concrete need. `src/printlabel/code128.py` is checked against python-barcode and zxing-cpp, which aren't project dependencies:
  install them in a scratch venv to re-run those checks.

## Decided
- PT-P950NW: use the GUI (Style > Model, which switches the tape list to 4-36 mm and the link to Network) or
  `printlabel --host IP --model pt-p950nw`. `print-label.ps1` stays PT-P300BT-only: its `ValidateSet(4, 6, 9, 12)` matches
  that model, and its extras (pairing, PnP reset) are Bluetooth-only. Don't add `-Host`/`-Model` there.
