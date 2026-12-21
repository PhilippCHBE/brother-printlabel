# Third-party notices

The code of this project is under the MIT License (`LICENSE`), except for the parts listed here.

## Printer protocol code

`src/printlabel/printer/protocol/` (`ptcbp.py`, `ptstatus.py` and `encode.py`) is based on two gists:

- [stecman's gist](https://gist.github.com/stecman/ee1fd9a8b1b6f0fdd170ee87ba2ddafd), released under
  [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) by its author (stated in the gist's readme and in
  [a comment](https://gist.github.com/stecman/ee1fd9a8b1b6f0fdd170ee87ba2ddafd?permalink_comment_id=2819519#gistcomment-2819519)).
- [dogtopus's gist](https://gist.github.com/dogtopus/64ae743825e42f2bb8ec79cea7ad2057), a fork and rewrite of it,
  which its author released into the public domain on 2026-11-05
  ([comment](https://gist.github.com/dogtopus/64ae743825e42f2bb8ec79cea7ad2057?permalink_comment_id=6458249#gistcomment-6458249)).

The changes made to that code in this project are under the MIT License.

## Earlier project

This program grew out of a fork of [Ircama/PT-P300BT](https://github.com/Ircama/PT-P300BT), which has no license.
The parts that had come from that project (the command-line options, the text and image rendering, the printer job
steps and the build files) were rewritten for version 2.0.0 from written specifications of their behaviour. What
remains in common are short, generic statements that any implementation of the same behaviour would contain. The
rewrite was done by people who had seen the earlier code, so it is not a clean-room implementation.
`docs/provenance.md` describes how the code was checked for remains of that project and what was found.

Some features go back to ideas from that project and its contributors, credited here without any of their code:
the original `printlabel` program and most of its options (Ircama), `--fixed-width` and `--fixed-font-size`
(redstreet), PDF input (thewrz), and waiting for a label to finish printing (Bartosz Fenski).

## Noto Emoji

`src/printlabel/data/NotoEmoji-Regular.ttf` is Copyright 2013 Google LLC and is licensed under the SIL Open Font
License, Version 1.1. The license text is in `src/printlabel/data/OFL.txt` and is installed with the font.
