# Provenance check

This program grew out of a fork of [Ircama/PT-P300BT](https://github.com/Ircama/PT-P300BT), which had no license at the
time. Before the first public release (2.0.0) the code was checked for anything left from that project. This page
records how, and what was found.

On 2026-12-24 that project was put under the EUPL-1.2, and this project took the same license. The check below is
from 2026-12-21 and is kept as a record; the license no longer depends on its result.

## Method

Every non-trivial line of the code, the build files and the workflows (lines of at least 14 characters, comments
included, whitespace normalised) was compared with:

- the gists the protocol code comes from: stecman (CC0), dogtopus (public domain), vsigler, and Ircama's own gist,
  each over its whole revision history;
- Ircama/PT-P300BT at the commit this project forked from (27bb7bc, February 2026) and at its latest commit at the time
  (96d3cf4, September 2026), with `git blame` naming the author of each upstream line;
- exact matches first, then near matches (similarity of 0.88 or more for lines of 30 characters or more).

Each remaining match was then checked against this project's own history: a line that this project already had before
the upstream commit that added it cannot have been copied from there.

## Before the rewrite

About 20 % of the lines matched a source. Most of the protocol code came from dogtopus and stecman, which is allowed.
From Ircama's project came the command-line options and their help texts, most of the text and image rendering, the
multi-line text layout, the tape length report, part of the printer job steps, the build spec, four workflows and about
100 lines of the README.

Those parts were rewritten for 2.0.0 from written specifications of their behaviour. The new code was written from the
specifications, not from the old code, but the specifications were written by someone who had read it, so this is not a
clean-room implementation. The output stayed the same: the rendering was compared pixel by pixel in 1,499 cases, the parser
option by option, and the bytes sent to the printer are pinned by `tests/test_golden_bytes.py`.

## After the rewrite

Of 4,557 non-trivial lines, 88 % match no source and 8 % match the public-domain and CC0 gists. 185 lines match
Ircama's project. Each of them was traced:

- **88** were in this project's code before the upstream commit that contains them, so they were written
  independently (checked with `git log -S` against the author dates of this project's history).
- **60** also occur word for word in independent third-party code: the Python standard library, the installed
  packages (Pillow, pip, setuptools and others), GitHub's `actions/starter-workflows`, `github/codeql-action`,
  `softprops/action-gh-release` and PyInstaller. Examples: `except Exception as e:`, `if __name__ == "__main__":`,
  `def write(self, data):`, `runs-on: ubuntu-latest`, `python -m pip install --upgrade pip`.
- **37** are fixed by names that this code has to use:
  - 13 call or define the protocol code from the dogtopus gist (public domain) with that gist's names, e.g.
    `ptcbp.serialize_control('reset')`, `ptcbp.PrintParameterField.quality`, the status header `b'\x80\x20B0'` and
    the `labelmaker` help texts for `--no-feed` and `--auto-cut`;
  - 14 read an option by its name, which is the program's interface for commands, config files and history:
    `if args.lines:`, `if args.no_print:`, `text = " ".join(args.text_to_print)`;
  - 5 name third-party GitHub Actions or the branch: `uses: softprops/action-gh-release@v2`,
    `uses: github/codeql-action/init@v4`, `branches: [main]`;
  - 2 name Pillow API: `image = Image.new(`, `Image.Transform.AFFINE,`;
  - the executable's name `name='printlabel',`, the progress line `Font size determined: N` that the GUI reads, and
    the keyword arguments of this project's own `draw_mixed_text`.

Names were checked as well: of the identifiers this code shares only with that project (not with Python, the installed
packages or the gists), all but three were used here first; those three (`rasterize_label`, `target_height`,
`emoji_path`) were renamed. What remains in common are `labelmaker` (the module name from the dogtopus gist), `raster`
and the option name `text_to_print`.

No passage, comment or message text from that project remains. Ideas that go back to it and its contributors are
credited in `THIRD_PARTY_NOTICES.md`.
