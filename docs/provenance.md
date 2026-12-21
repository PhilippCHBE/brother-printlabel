# Provenance check

This program grew out of a fork of [Ircama/PT-P300BT](https://github.com/Ircama/PT-P300BT), which has no license. Before
the first public release (2.0.0) the code was checked for anything left from that project. This page records how, and
what was found.

## Method

Every non-trivial line of the code, the build files and the workflows (lines of at least 14 characters, comments
included, whitespace normalised) was compared with:

- the gists the protocol code comes from: stecman (CC0), dogtopus (public domain), vsigler, and Ircama's own gist,
  each over its whole revision history;
- Ircama/PT-P300BT at the commit this project forked from (27bb7bc, February 2026) and at its latest commit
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

Of 4,557 non-trivial lines, 88 % match no source and 8 % match the public-domain and CC0 gists. Of the 189 lines that
match Ircama's project:

- 88 were in this project's code before the upstream commit that contains them, so they were written independently.
- 101 are short lines that any implementation of the same behaviour contains:
  - Python idioms: `except Exception as e:`, `if __name__ == "__main__":`, `def write(self, data):`, `for line in lines:`;
  - calls the libraries dictate: `ImageDraw.Draw(image)`, `Image.Transform.AFFINE`, `ptcbp.serialize_control('reset')`;
  - tests of the option names, which are the program's interface: `if args.lines:`, `if args.no_print:`;
  - GitHub Actions and PyInstaller syntax: `runs-on: ubuntu-latest`, `uses: softprops/action-gh-release@v2`;
  - lines that came from the dogtopus gist by way of that project, such as the `read_png` signature;
  - the progress line `Font size determined: N`, which the GUI reads.

No longer passage, no comment and no message text from that project remains. Ideas that go back to it and its
contributors are credited in `THIRD_PARTY_NOTICES.md`.
