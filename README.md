# Printing to Brother P-Touch label printers from a computer

**English** | [Deutsch](https://github.com/PhilippCHBE/brother-printlabel/blob/main/README.de.md)

[![tests](https://github.com/PhilippCHBE/brother-printlabel/actions/workflows/tests.yml/badge.svg)](https://github.com/PhilippCHBE/brother-printlabel/actions/workflows/tests.yml)

Type a text, see the label as it will print, and print it: from a window or from the console, on Windows and Linux.

| Light | Dark |
|---|---|
| ![The window in the light theme](https://raw.githubusercontent.com/PhilippCHBE/brother-printlabel/main/docs/images/window-en-light.png) | ![The window in the dark theme](https://raw.githubusercontent.com/PhilippCHBE/brother-printlabel/main/docs/images/window-en-dark.png) |

A Python-based label printing utility for Brother P-touch printers. It started with the PT-P300BT Bluetooth printer and now also supports network printing to the PT-P950NW. The program creates custom labels with text, images, and advanced formatting options, automatically optimizing content to fit within the connected printer's specifications.

Any TrueType or OpenType font can be used. Unless you fix the size yourself, the program searches for the largest size at which the text still fits the printable height of the tape. For a single line the height is measured on the text you actually print, so a line without descenders (all capitals, for example) comes out larger than one containing "g" or "y". Before printing, it reports how much tape the label takes and roughly how long printing will last. Pictures, PDF pages, QR codes and barcodes can be placed in front of the text.

## Introduction

Brother designed the [P-touch Cube PT-P300BT](https://support.brother.com/g/b/producttop.aspx?c=gb&lang=en&prod=p300bteuk) to be used from a phone or tablet, with its P-touch Design&Print 2 app for [Android](https://play.google.com/store/apps/details?id=com.brother.ptouch.designandprint2) and [iOS](https://apps.apple.com/us/app/brother-p-touch-design-print-2/id1468451451). Brother offers no program for a computer: its [list of supported systems](https://support.brother.com/g/b/oslist.aspx?c=gb&lang=en&prod=p300bteuk) for this printer names only iOS and Android (checked in December 2026).

This repository fills that gap with a window (GUI) and a command-line tool, both in pure Python, for Windows and Linux. The same project can now target both:

- **PT-P300BT** over Bluetooth/serial COM or RFCOMM ports
- **PT-P950NW** over the network via raw TCP printing on port `9100`

## Quick start

Install the program (see [Installation](#installation); on Windows the installer needs no Python) and pair the
printer once ([Windows](#pairing-over-bluetooth-on-windows), [Linux](#pairing-over-bluetooth-on-linux)). Then print
either way; both give the same label.

### With the window

1. Start *P-touch Label Printer* from the Start menu or the applications menu, or run `printlabel-gui`.
2. Press *Check printer*. The status strip shows the printer, the tape in it and the battery.
3. Type the label text. The preview on top shows the label as it will print, on the tape that is loaded.
4. Optionally add a QR code, a barcode or a picture, and choose font and size under *Style*.
5. Press *Print*.

*Save PNG…* stores the label as a picture without printing, and *History…* brings back earlier labels. More in
[Graphical interface](#graphical-interface-printlabel-gui).

### From the console

```
printlabel --font arial.ttf "Hello world"                # the printer is found automatically
printlabel --font arial.ttf --preview "Hello world"      # show the label without printing
printlabel --font arial.ttf --qr https://example.org "Scan me"
printlabel --status                                      # printer, tape and battery
```

A font set in the [configuration file](#configuration-file) makes `--font` unnecessary. All options are listed under
[Command Line Arguments](#command-line-arguments).

## Features

### Text
- **Any font**: give a font file (`.ttf`, `.otf`) or a family name such as `Calibri Bold`
- **Size found for you**: the text is made as large as the tape allows; `--font-scale` shrinks or enlarges it from there, `--fixed-font-size` switches the search off
- **Text with a leading hyphen**: put `--` before it, as in `printlabel --preview -- "-5°C"`, and all options before the `--`; the window does it by itself
- **Several lines**: `\n` in the text starts a new line; `--line-spacing` sets the distance and `--align` puts the lines left, centred or right
- **Unicode and emoji**: UTF-8 text as typed, `\uXXXX` escapes with `-u`, and emoji drawn with the bundled Noto Emoji font
- **Appearance**: text colour, an outline (`--stroke-width`, `--stroke-fill`), and `**bold**` for parts of a line

### Pictures
- **Placed before the text**: `-M FILE` adds a picture; repeat it to add several, in the order given
- **PNG, JPEG, PDF, …**: whatever Pillow opens, plus the first page of a PDF (needs `pdf2image` and poppler); transparent areas turn white
- **Fitted automatically**: the white border around the content is cut away and the rest is scaled to the printable height without distortion; `-R`, `-X` and `-Y` adjust size and position by hand

### Label size and finish
- **Exact lengths**: `--text-length MM` stretches or squeezes the text to a length, `--fixed-length MM` pads the whole label to one
- **Margins**: `--h-padding` for the space left and right of the text, `--end-margin` for extra space at the end, `--v-shift` to move the text up or down
- **Cutting**: `-a` asks for a cut after the label, or a printed cut mark on printers without a cutter such as the PT-P300BT
- **Strips of labels**: `-F` leaves the finished label in the printer instead of feeding it out, so the next one follows with less tape lost in between

### More
- **QR Codes**: `--qr TEXT` renders a QR code before the label text (optional `qrcode` package)
- **Barcodes**: `--barcode TEXT` renders a Code 128 barcode before the label text, after the QR code if there is one. Every bar is a whole number of printer dots (0.3 mm modules: 2 dots on the PT-P300BT, 4 on the PT-P950NW), with quiet zones on both sides; no extra package is needed. Put the value in the label text too if people should read it. `--repeat` repeats only the text, as with the QR code
- **Print History**: every printed label is recorded with its settings; list with `--history`, reprint with `--reprint N`, browse and reload in the GUI via *History…*
- **Tighter lines when needed**: if several lines would just fit one size larger, the line spacing is reduced by up to 10 % to allow it
- **Guides on screen**: `-l` draws inch and centimetre scales and marks the printable area and the tape edges, for checking a layout
- **Black and white conversion**: `--threshold` decides which grey values print as black
- **Uncompressed transfer**: `-C` turns off the run-length compression of the raster lines, e.g. for debugging
- **Preview**: `--preview` renders without a printer; `-s`, `-c` and `-S` show or save the image
- **Network Printing**: Print directly to a PT-P950NW with `--host`
- **Printer-aware Geometry**: Raster size and printable area adapt to the connected printer model
- **Model Selection**: `--model pt-p300bt|pt-p950nw|<your own>` picks the geometry for offline rendering and previews (default: taken from the printer); further models are added in the config file
- **Third-party Tapes**: `--tape-width MM --ignore-media-error` prints on cassettes without the Brother ID resistor, which the printer reports as "media not loaded"
- **Machine-readable Status**: `--status --json` prints the printer/cassette state as JSON (used by the GUI status strip)

## Usage

Serial/Bluetooth usage: `printlabel COM_PORT FONT_NAME TEXT_TO_PRINT`

PT-P950NW network usage: `printlabel --host PRINTER_IP --tape-width 24 FONT_NAME TEXT_TO_PRINT`

### Basic Text Label

```
printlabel -sl COM7 "arial.ttf" "Lorem Ipsum"
```

The Windows executable from the releases page (see [Creating an executable](#creating-an-executable)) takes the same
arguments:

```
.\printlabel.exe COM7 arial.ttf "Shelf 4"
```

### PT-P950NW over Network

```bash
printlabel --host 192.168.1.50 --tape-width 24 "arial.ttf" "Office Label"
printlabel --host 192.168.1.50 --tape-width 24 -M logo.png "arial.ttf" "Rack A"
labelmaker --host 192.168.1.50 --tape-width 24 -i label.png
```

No separate project is required for the PT-P950NW. This repository now uses a shared print pipeline with:

- a connection backend for **serial/Bluetooth** and **TCP network**
- printer-specific geometry for **PT-P300BT** and **PT-P950NW**
- an explicit `--tape-width` fallback for network printers that accept print data on port `9100` but do not return status

### Multiline Text Label

Type a backslash followed by `n` wherever a new line should start; a real line break in the argument works as well. All
lines share one font size, chosen so that the whole block fits the tape. `--line-spacing` is the distance from one line
to the next as a multiple of the line height (1.2 unless you change it), and `--align center` or `--align right`
centres the lines or lines them up on the right instead of the left. With `--fixed-length`, the same option places
the label within that length.

```bash
printlabel -sl COM3 arial.ttf "Line 1\nLine 2\nLine 3"
```

### Inline Bold Text

Use Markdown-style `**bold**` markers inside the label text to render only part of the line in bold:

```bash
printlabel --host 192.168.1.50 --tape-width 12 "arial.ttf" "Normal **Bold** text"
printlabel COM7 "arial.ttf" "**WARN** Room 3"
```

The bold face is looked up next to the regular font file, using the naming conventions Windows and the common open fonts follow (`calibri.ttf` → `calibrib.ttf`, `comic.ttf` → `comicbd.ttf`, `cour.ttf` → `courbd.ttf`, `NotoSans-Regular.ttf` → `NotoSans-Bold.ttf`); on Linux/macOS `fc-match` is asked as well. If the family ships no bold face at all (Impact, for example), the text is stroked instead, so `**…**` always comes out heavier than the surrounding text.

## Command Line Arguments

Text can be given on its own (`printlabel "Text"`, with the font from `--font` or the config file) or in the older
form `printlabel COM_PORT FONT_NAME TEXT`. With `--host` the printer is reached over the network instead of a serial
port. This is the output of `printlabel --help`:

```
usage: printlabel [-h] [--version] [--host HOST] [--comport PORT] [--port N] [--model NAME]
                  [--tape-width MM] [--ignore-media-error] [--font FONT] [--config FILE]
                  [--write-config FILE] [--status] [--json] [--list-printers] [--pair] [--feed]
                  [--print] [--preview] [--preview-fonts] [--copies N] [--history [N]]
                  [--reprint N] [--no-history] [-u] [-i FILE] [-M FILE] [--qr TEXT]
                  [--barcode TEXT] [-R FACTOR] [-X DOTS] [-Y DOTS] [--fill-color COLOR]
                  [--stroke-fill COLOR] [--stroke-width N] [--text-length MM]
                  [--font-scale PERCENT] [--fixed-font-size SIZE] [--fixed-length MM]
                  [--align {left,center,right}] [--h-padding DOTS] [--v-shift DOTS] [-p FACTOR]
                  [--emoji-font FILE] [--repeat N] [--white-level N] [--threshold N] [-l] [-s]
                  [-c] [-S FILE] [-n] [-F] [-a] [-m DOTS] [-r] [-C]
                  [TEXT ...]

Render text, images, QR codes and barcodes as a label and print it on a
Brother P-touch printer over Bluetooth/serial or the network.

Text can be given in two ways:
  printlabel [options] TEXT...                    (font via --font)
  printlabel [options] COM_PORT FONT_NAME TEXT... (older form)
The TEXT arguments are joined with spaces; a literal \n in the text starts a
new line.

positional arguments:
  TEXT                  label text (write \n for a line break); the older form puts COM_PORT and
                        FONT_NAME in front of the text

options:
  -h, --help            show this help message and exit
  --version             show the program version and exit

printer and connection:
  --host HOST           hostname or IP address of a network printer (raw TCP)
  --comport, --serial-port PORT
                        serial or Bluetooth RFCOMM device, e.g. COM7 or /dev/rfcomm0; detected
                        automatically when left out
  --port N              TCP port of the network printer (default: 9100)
  --model NAME          printer model for offline rendering and for the tape geometry when the
                        printer does not report it; built in: auto, pt-p300bt, pt-p950nw, plus any
                        model defined under "printers" in the config file. By default the model is
                        taken from the printer's status
  --tape-width MM       tape width in mm; used offline, as the fallback when a network printer
                        sends no status, and for third-party tapes the printer cannot identify
  --ignore-media-error  print even though the printer reports "media not loaded" or "replace
                        media", as it does for third-party cassettes without Brother's ID; combine
                        with --tape-width. Other errors still stop the job

configuration:
  --font FONT           font name or path to a font file (default: from the config file, otherwise
                        arial.ttf)
  --config FILE         JSON file with default settings; when left out, ./printlabel.config.json
                        and then ~/.printlabel.json are used if they exist
  --write-config FILE   write a starter config file to FILE and exit

commands:
  --status              show the printer and cassette status and exit
  --json                with --status: write JSON to stdout and progress messages to stderr; an
                        unreachable printer yields {"online": false, ...} and exit code 1
  --list-printers       list the serial printers found and the configured network printer
  --pair                explain how to pair the printer over Bluetooth on this platform
  --feed                advance the tape without printing any text
  --print               print the label; optional, since giving text prints anyway
  --preview             render the label without connecting to a printer
  --preview-fonts       render one image with a sample line in each of several common fonts
  --copies N            how many copies to print (default: 1)

history:
  --history [N]         list the N most recent labels and exit (N defaults to 10)
  --reprint N           print history entry N again with the settings stored for it (1 is the
                        newest)
  --no-history          do not add this label to the history

content:
  -u, --unicode         decode Unicode escape sequences in the text
  -i, --image FILE      print this image file as it is; text and font are ignored
  -M, --merge FILE      place an image in front of the text; may be repeated and works without
                        text
  --qr TEXT             place a QR code with TEXT in front of the label text (requires the qrcode
                        package); works without text
  --barcode TEXT        place a Code 128 barcode with TEXT (printable ASCII) in front of the label
                        text, after the QR code if there is one; works without text
  -R, --resize FACTOR   additional scale factor for merged images (default: 1.0)
  -X, --x-merge DOTS    shift merged images to the right (default: 0)
  -Y, --y-merge DOTS    shift merged images down; without it they are aligned with the top of the
                        printable area

layout and appearance:
  --fill-color COLOR    text colour (default: black)
  --stroke-fill COLOR   colour of the text outline
  --stroke-width N      width of the text outline (default: 0)
  --text-length MM      stretch the text horizontally to this length
  --font-scale PERCENT  scale the automatically chosen font size by this percentage
  --fixed-font-size SIZE
                        use this font size instead of fitting the text to the tape
  --fixed-length MM     pad a shorter label with blank tape to exactly this length
  --align {left,center,right}
                        align the lines of the text with each other, and the label within
                        --fixed-length (default: left)
  --h-padding DOTS      blank space to the left and right of the text (default: 5)
  --v-shift DOTS        move the text up (negative) or down (positive) (default: 0)
  -p, --line-spacing FACTOR
                        distance between lines as a multiple of the line height (default: 1.2)
  --emoji-font FILE     monochrome emoji font (default: the bundled Noto Emoji); an empty string
                        disables emoji
  --repeat N            lay out N copies of the label side by side on one strip (default: 1)
  --white-level N       grey level from which a pixel of a merged image is treated as background
                        when cropping (default: 240)
  --threshold N         cut-off for the conversion to black and white (default: 75)

output and print job:
  -l, --lines           draw guides: inch and cm scales, the printable area (dotted red) and the
                        tape edges (cyan)
  -s, --show            display the rendered image; together with -n the run ends there
  -c, --show-conv       display the image as converted for the print head; together with -n the
                        run ends there
  -S, --save FILE       save the rendered image as a PNG file
  -n, --no-print        send the setup and image data but leave out the print command
  -F, --no-feed         do not feed the tape after printing, so labels can be chained
  -a, --auto-cut        cut the tape automatically; models without a cutter print a cut mark
                        instead
  -m, --end-margin DOTS
                        margin at the end of the label (default: 0)
  -r, --raw             send the -i image as it is, without any processing
  -C, --no-compression  send the raster data uncompressed

Examples:
  printlabel "Hello world"              one line, printer found automatically
  printlabel --preview -l "Top\nBottom" two lines with guides, no printer
  printlabel --host 192.0.2.10 --model pt-p950nw "Rack 4"
                                        network printer
  printlabel --qr https://example.org "Scan me"
  printlabel --status --json            printer state as JSON

Defaults for most options can be kept in a JSON config file (see --config and
--write-config).
```

### Print History

Every successfully printed label is recorded (timestamp + all settings) in `~/.printlabel_history.jsonl`; set the `PRINTLABEL_HISTORY` environment variable to use a different file. The history is capped at 500 entries. Feed-only operations and previews are not recorded, and `--no-history` skips recording for a single print.

```bash
printlabel --history            # list the last 10 printed labels
printlabel --history=25         # list more
printlabel --reprint 1          # reprint the most recent label
printlabel --reprint 3 --preview  # inspect entry 3 before printing
```

In the GUI, the *History…* button opens a browser of past labels; double-clicking an entry loads its text and settings back into the form.

### Configuration file

Defaults are read from `./printlabel.config.json` if the current directory has one, otherwise from `~/.printlabel.json`; `--config FILE` overrides both, and `printlabel --write-config printlabel.config.json` writes a starter file containing every CLI setting **and** the printer definitions. Command line options always win over the config, and the GUI reads and writes the same file. The `PRINTLABEL_CONFIG` environment variable pins the search to a single file (or, pointing at a path that does not exist, disables config loading entirely) — useful for scripts and test runs that must not inherit your personal defaults.

[`printlabel.config.example.json`](https://github.com/PhilippCHBE/brother-printlabel/blob/main/printlabel.config.example.json) is that same starter file plus the four GUI-only keys, a printer template, and a `_documentation` section, if you would rather copy one than generate it. It is self-documenting strict JSON: `_documentation` explains every setting, shows both the generated/GUI default and the behavior when no config exists, documents all printer-profile fields, and includes minimal, network, calibration and third-party-tape examples. The local `printlabel.config.json` is ignored by Git because it contains machine-specific ports, addresses and preferences; the documented example remains tracked.

```jsonc
{
  "font": "Calibri",              // font name or path
  "font_scale": 50,               // percent
  "model": "auto",                // auto | pt-p300bt | pt-p950nw | your own
  "tape_width": 12,               // mm
  "serial_port": "auto",          // e.g. "COM3" or "/dev/rfcomm0"
  "host": null,                   // network printer IP, e.g. "192.168.1.50"
  "tcp_port": 9100,
  "no_feed": false,               // true: keep the label in the printer, to chain the next one
  "ignore_media_error": false,    // third-party cassettes, see above
  "align": "left",                // left | center | right
  "emoji_font": "NotoEmoji-Regular.ttf",
  "theme": "light",               // GUI: light | dark
  "language": "en",               // GUI: en | de
  "printers": { }                 // see below
}
```

The GUI additionally stores `copies`, `repeat`, `fixed_length` and `device_expanded` here.

A `host` in the config sends every job over the network instead of Bluetooth. If the address is wrong, printing stops with
`getaddrinfo failed`; set `"host": null` to print over Bluetooth again. Because `~/.printlabel.json` only applies where the
current directory has no `printlabel.config.json`, the same command can behave differently from one folder to another.

### Defining printers

The `printers` section is the list of models the tool knows. `--write-config` writes the two built-ins into it fully spelled out, so the file doubles as the schema: copy an entry, rename it, and adjust. Entries whose name starts with `_` are ignored, so you can keep notes in the file.

```jsonc
"printers": {
  "pt-p700": {
    "label": "PT-P700",           // shown in the GUI dropdown
    "model_code": "0x67",         // the byte this printer reports in its status
    "connection": "serial",       // serial | network - the GUI's default for it
    "total_pins": 128,            // print-head width in dots (multiple of 8)
    "feed_dot_mm": 0.1411,        // dot pitch along the tape (length estimates)
    "tape_dots_per_mm": 7.087,    // dots across the tape (optional, derived)
    "print_speed_mm_per_s": 20,   // for the time estimate (optional)
    "tape_widths": {              // tape width in mm -> printable height in dots
      "6": 32, "12": 76, "24": 128
    }
  }
}
```

- The new name is immediately usable: `--model pt-p700`, and it appears in the GUI's *Model* dropdown with its own tape widths.
- **Redefining a built-in overrides only the fields you list.** `"pt-p300bt": { "feed_dot_mm": 0.1411 }` recalibrates the length estimate for your unit and leaves everything else untouched.
- `model_code` is what the printer sends in its status reply, so a connected printer is recognised automatically. Accepts decimal (`103`) or hex (`"0x67"`), and has to fit in the one byte the printer sends (0…255). Omit it for a printer you only ever render for offline — a private code outside that range is assigned instead.
- **`model_code` and `label` have to be unique.** Both are used to look a model up, and a lookup returns the first match, so a duplicate would quietly print with the other printer's raster width. Copying an entry and forgetting to change its code is the easy mistake here: leave `model_code` out to get a second profile of the same hardware.
- **Values listed here override the code.** `--write-config` spells the built-ins out in full so the file works as the schema, but that also pins them: delete the fields you are not changing if you want later versions to correct them.
- Definitions are validated on load: a printable height taller than the head, a `total_pins` that is not a positive multiple of 8, a fractional dot count, a negative pitch or an unknown `connection` are rejected naming the printer and the field. Loading is all-or-nothing — one bad entry leaves the previous set of printers in place. The GUI reports the same problem in its log, keeps working on the built-ins, and leaves the file untouched for you to repair.

Only **PT-P300BT** (Bluetooth/serial) and **PT-P950NW** (network) have been tested against real hardware; anything you add here is at your own measurements.

### Other Brother models

Nobody has tried the models below with this program. The estimates come from how the printers are built, not from a
test, so expect to adjust things:

| Chance | Models | Why |
|---|---|---|
| Good | PT-P710BT (Cube Plus), PT-P910BT (Cube Pro) | Same family as the PT-P300BT, also Bluetooth serial. Their wider tapes need a printer definition of their own. |
| Likely | PT-P750W, PT-E550W, PT-P900W | Same family as the PT-P950NW, over the network on port 9100. |
| Not without new code | PT-P700, PT-H500, PT-E500, PT-D600 | USB only; the program has no USB connection. |
| No | QL series | Paper labels with another protocol. |

To try one:

1. Run `printlabel --status --json` with the printer on (add `--host IP` for a network printer). If it answers,
   `model_code` in the output is the byte this model reports.
2. Add the printer to the `printers` section of your config file as described above, with that `model_code` and the
   print-head values from Brother's raster command reference for the model.
   On Linux the PT-P710BT is reported to answer on RFCOMM channel 2 instead of 1: `sudo rfcomm bind 0 <MAC> 2`.
3. Look at the result with `--preview` first, then print one short label.

Please report what happened, also when nothing printed, as a
[printer report](https://github.com/PhilippCHBE/brother-printlabel/issues/new?template=printer-report.yml).

### Printer model

Brother printers report their model in the status reply, so with a printer connected everything (raster width, printable height, dots per mm) is derived automatically. `--model` matters when the tool renders **without** a printer — offline previews, `--save`, `--preview-fonts` — or when a network printer answers nothing:

```bash
printlabel --model pt-p950nw --tape-width 24 --preview "Wide label"
```

Tested models: **PT-P300BT** (4/6/9/12 mm, 128 pins) and **PT-P950NW** (4…36 mm, 560 pins). The default is `auto`, which means "use what the printer reports, and PT-P300BT when rendering offline". A tape width the selected model cannot take is rejected with the list of widths it can.

The PT-P300BT is tested on hardware with every release. The PT-P950NW last printed on real hardware in April 2026, before
version 2.0. Network printing didn't change in 2.0 and is checked against a simulated printer.

### Waiting for the label to finish

Over Bluetooth, `printlabel` waits up to 60 seconds until the printer reports that the label is finished, and only then
resets the printer and closes the port.

- If the printer reports a fault during the job, such as an open cover or a power-off, the program prints the fault and
  exits with code 1. The label isn't added to the history.
- If the printer stays silent or the connection drops, a notice says that the label may still be coming out. This doesn't
  count as a failure.
- With `--ignore-media-error`, the media error that a third-party cassette keeps reporting during the job is ignored too.

Network printing doesn't wait: it reads one status reply after the print command.

### Third-party ("China") tapes

Genuine Brother cassettes carry an ID resistor that tells the printer the width, type and colours of the tape. Most clone cassettes omit it, so the printer answers:

```
Errors: Media not loaded
Tape width: 0mm
Tape type: Not loaded (0x00)
```

This is byte-for-byte what an **empty cassette bay** reports, so the tool cannot tell the two apart and refuses to print by default. Declare the width yourself and allow the media error explicitly:

```bash
printlabel --tape-width 12 --ignore-media-error "Works with clone tape"
```

- `--tape-width` is used only when the printer cannot identify the cassette; a genuine cassette always wins, so the flag is safe to keep in your config.
- `--ignore-media-error` excuses **only** the "media not loaded" / "replace media" bits. Cover open, cutter jam, overheating, low battery and every other fault still abort the print.
- The tape is then driven as continuous tape of the declared width. Getting the width wrong prints a label that is too small (harmless) or clipped at the edges — measure the cassette if unsure.
- **The printer's status LED keeps blinking red.** That is the printer signalling the very media error being overridden ("media not loaded" right after inserting the tape, "replace media" once it has printed). It is not a fault of the print: printing works, and the blinking stops only when a cassette the printer can identify is inserted. The GUI mirrors it — the *Printer* indicator blinks in step with the device, and its tooltip explains why.
- In the GUI: tick **Third-party tape**, pick the real width, print. In the wrappers: `.\print-label.ps1 "text" -TapeWidth 12 -ThirdPartyTape` or `./print-label.sh "text" --tape-width 12 --ignore-media-error`.
- Persist it with `"tape_width": 12, "ignore_media_error": true` in the config file.

### Machine-readable status

```bash
printlabel --status --json
```

prints a single JSON object on stdout (all progress and retry messages go to stderr), so scripts and the GUI can consume it directly. An unreachable printer yields `{"online": false, "error": "…"}` and exit code 1. Abridged, the object looks like this — it also carries the raw `*_code` values, the tape colours, `tape_length`, `phase`, `notification` and `print_flags`:

```json
{"model": "PT-P300BT", "errors": ["Media not loaded"], "media_error_only": true,
 "tape_width": 0, "tape_type": "Not loaded", "power": "AC", "ready": false,
 "online": true, "target": "COM3"}
```

## Usage details

### Trying a layout

`--preview -s -l` renders the label without contacting the printer and opens it in the image viewer with guides drawn
on it: magenta scales in inches (top) and centimetres (bottom), a dotted red line along each edge of the printable area,
and cyan lines at the edges of the tape. With `-S file.png` the picture is saved to that file instead of shown.

With a printer connected, `-n` combined with `-s`, `-c` or `-S` ends the run once the image has been shown or saved.
`-n` on its own still configures the printer and transfers the raster; it only leaves out the final print command.

### Pictures and text together

Each `-M FILE` puts a picture in front of the text, in the order given. The picture is trimmed to its content (pixels at
least as light as `--white-level` count as background) and scaled to the printable height with its proportions kept. `-R`
multiplies that size. `-X` moves the picture right by a number of dots, and `-Y` moves it down by a number
of dots from the top of the printable area, where it sits otherwise. A label saved with `-S` can be
fed back in with `-M`; pass `""` as the text to reprint it without adding anything.

### Length and spacing

- `--text-length MM` stretches or compresses the text horizontally to the given length. The length counts the text with
  its padding and `--end-margin`, but not the pictures in front of it, which keep their proportions.
- `--font-scale` is a percentage of the size found automatically. Values above 100 are allowed, even though the text may
  then be cut off at the tape edges.
- `--h-padding` puts the same amount of space (in dots) before and after the text; `--end-margin` adds space after it
  only, so the two together give different left and right margins. `--v-shift` moves the text down (positive) or up
  (negative).

`-i FILE` skips all of this and prints an existing image file, the way the *labelmaker* command does: the image is only
fitted to the print head, or sent untouched with `-r`. Text and font arguments are then ignored.

## Further examples

The tag icon in `resources/` serves as a sample picture. Icon and text on one label; the icon is trimmed and scaled to
the tape by itself:

```bash
printlabel -sl -M resources/sample-icon.png COM7 "Gabriola.ttf" "Hello!"
```

The same icon from a one-page PDF, the usual way to bring in vector artwork such as a logo:

```bash
printlabel -sl -M resources/sample-icon.pdf COM7 "Gabriola.ttf" "Hello!"
```

The text squeezed or stretched to 7 cm after the icon, with 10 dots of blank tape at the end:

```bash
printlabel -sl -M resources/sample-icon.png --text-length 70 --end-margin 10 COM7 "micross.ttf" "lorem ipsum dolor sit amet"
```

Characters given as Unicode escapes (`-u`), here a circled number and an accented letter:

```bash
printlabel -s -u --preview --font calibri.ttf "\u2469 Note"
printlabel -sl -u COM3 arial.ttf "Caf\u00e9"
```

Outlined text, once as heavier black text and once as white letters with a black outline:

```bash
printlabel -s --preview --stroke-width 2 -m 10 --font arial.ttf "Heavy text"
printlabel -s --preview --stroke-width 1 --fill-color white --stroke-fill black -m 10 --font Gabriola.ttf "Outlined"
```

## Installation

Python 3.11 or newer. Windows and Linux are tested.

### Windows installer

The simplest way on Windows: download `printlabel-setup-<version>.exe` from the
[releases page](https://github.com/PhilippCHBE/brother-printlabel/releases) and run it. It needs no Python and no
administrator rights, and installs for the current user into `%LOCALAPPDATA%\Programs\brother-printlabel`.

- **Start the window** from the Start menu: press the Windows key and type *P-touch*. The installer's last page can
  start it right away, and a desktop icon is optional.
- **In a terminal**, `printlabel` and `printlabel-gui` work if you left *Make the printlabel command available in
  terminals* ticked; open a new terminal after installing. Without it, call the program by its path, in PowerShell:
  `& "$env:LOCALAPPDATA\Programs\brother-printlabel\printlabel.exe" --version`
- **Uninstall** under *Settings → Apps*. It asks you to close the window first if it is still open. Your settings
  in `~/.printlabel.json` and the print history stay.

The installer and the programs in it are not code-signed, so Windows SmartScreen may warn before the first start:
choose *More info*, then *Run anyway*. The PowerShell and shell wrappers aren't part of it; for those, take the
installer scripts below.

### With pipx

```
pipx install "brother-printlabel[all] @ git+https://github.com/PhilippCHBE/brother-printlabel"
printlabel --version
```

This installs the current state from GitHub and needs `git`; the program is not on PyPI. It gives you `printlabel`,
`printlabel-gui`, `labelmaker` and `ptstatus`. The `all` extra adds QR codes (`qrcode`) and
PDF input (`pdf2image`, which also needs poppler); leave it out if you need neither. The PowerShell and shell wrappers
aren't part of the package. To use them, take the installer scripts below.

### Installer scripts

After downloading (git clone or ZIP), run the installer for your platform:

**Windows**: double-click `setup.cmd`, or run it in a terminal. It creates a virtual environment in
`%USERPROFILE%\PT-P300BT`, installs the program into it, copies the wrapper scripts there and creates a desktop shortcut
for the GUI.

**Linux / WSL**: run `./setup.sh`. It installs to `~/.local/share/pt-p300bt` with a private virtualenv (no root needed) and
puts `print-label` and `print-label-gui` into `~/.local/bin`. On Linux it also adds the GUI to the applications menu as
*P-touch Label Printer* (`~/.local/share/applications/printlabel.desktop`, or under `$XDG_DATA_HOME` if that is set).

A folder you name yourself has to be empty or hold an earlier install, and a command called `print-label` that the
installer did not write is not overwritten; `setup.sh` stops with a message in both cases.

**Uninstalling.** On Linux, run `~/.local/share/pt-p300bt/uninstall.sh`, or `./setup.sh --uninstall` from the download
(add the folder if you installed to another one). It removes the virtual environment, the scripts, the two commands
and the menu entry, and nothing it did not install: other files in the install folder stay, and so does a command of
the same name that belongs to another install. On Windows, delete the folder `%USERPROFILE%\PT-P300BT` and the desktop
shortcut *PT-P300BT Label Printer*. Either way your settings and print history stay in `~/.printlabel.json` and
`~/.printlabel_history.jsonl`.

```bash
./setup.sh
print-label "Hello World"
print-label-gui
```

### From a checkout

```
git clone https://github.com/PhilippCHBE/brother-printlabel && cd brother-printlabel
pip install -e ".[all]"
```

### Upgrading from 1.x

The program is now a Python package, so `python printlabel.py` becomes `printlabel`, and `python printlabel_gui.py` becomes
`printlabel-gui`. Four options have new names: `--fixed-width` is now `--fixed-length`, `--text-size` is
`--text-length`, `--nocomp` is `--no-compression`, and `--align center` replaces `-H`/`--center-text`. Existing config
and history files are still read. Rerun `setup.cmd` or `setup.sh` to update an installed copy.

The Python distribution is now called `brother-printlabel`. The setup scripts remove the old `brother-labelprinter-cli`
from their environment; with pip or pipx, uninstall it first (`pip uninstall brother-labelprinter-cli`).

## Testing

The repository ships an offline regression test suite (no printer required):

```
pip install -e ".[dev]"
python -m pytest tests/
```

- `tests/test_printlabel.py`: the CLI surface, such as offline preview rendering, deterministic output, config and history.
- `tests/test_barcode.py`: Code 128 encoding and its rendering on both models.
- `tests/test_protocol.py`: raster encoding, status parsing, connections, the printer registry and waiting for a job to finish.
- `tests/test_golden_bytes.py`: the exact bytes sent to the printer, and the whole print path through the command line.
- `tests/test_discovery.py`: finding the printer's serial port, and the help shown when there is none.
- `tests/test_emoji_font.py`: the bundled emoji font is found whatever the config or the history names.
- `tests/test_gui_smoke.py`: the window opens with all its parts, in both themes and languages, and shrinks on a low screen.
- `tests/test_gui_i18n.py`: every text of the window has a German translation.
- `tests/test_safe_start.py`: no code from the working folder is run, and label text is never taken for an option.
- `tests/test_packaging_readme.py`: the README has no relative links, so it also works outside GitHub.
- `tests/setup_sh_roundtrip.sh`: installs and uninstalls with `setup.sh` in a temporary folder; run it with `bash`.

The suite also runs in CI on every push, on Windows and Linux (`.github/workflows/tests.yml`).

## Code structure

```mermaid
graph LR
    gui[gui/]
    cli[cli.py]:::entry
    options[options.py]
    config[config.py]
    history[history.py]
    discovery[discovery.py]
    render[render.py]
    richtext[richtext.py]
    fonts[fonts.py]
    code128[code128.py]
    job[printer/job.py]
    connection[printer/connection.py]
    profiles[printer/profiles.py]
    protocol[printer/protocol/]

    gui --> cli
    gui --> options
    gui --> config
    gui --> history
    gui --> discovery
    gui --> fonts
    gui --> render
    gui --> profiles
    cli --> options
    cli --> history
    cli --> discovery
    cli --> fonts
    cli --> render
    cli --> job
    cli --> connection
    cli --> profiles
    cli --> protocol
    options --> config
    options --> discovery
    options --> fonts
    options --> profiles
    config --> profiles
    history --> profiles
    render --> richtext
    render --> fonts
    render --> code128
    job --> connection
    connection --> discovery
    job --> profiles
    job --> protocol
    profiles --> protocol
    protocol --> connection

    classDef entry fill:#e3f2fd,stroke:#1565c0,stroke-width:2px;
```

Everything is under `src/printlabel/`. `printer/protocol/` holds the code derived from the original gists, kept together
so it can be replaced as a unit.

## PowerShell wrapper: print-label.ps1

`print-label.ps1` is a Windows PowerShell script that wraps `printlabel` with automatic Bluetooth COM-port discovery and colored console output. Font resolution, rendering, previews, status queries, and copies are delegated to `printlabel`, so a label printed through the wrapper is identical to one printed by the CLI.

It covers the Bluetooth/serial workflow only: it exposes the switches listed below and passes nothing else through, so **network printing (`--host`), `--model` and the wider tape widths are CLI-only**. `-TapeWidth` accepts the PT-P300BT widths 4, 6, 9 and 12 mm. For a PT-P950NW, call `printlabel` (or `print-label.sh`) directly.

### Quick start

```powershell
.\print-label.ps1 "Hello World"                    # print a label
.\print-label.ps1 "Hello World" -Preview           # preview without printing
.\print-label.ps1 "Hello World" -Font "Arial Bold" # choose font by friendly name
.\print-label.ps1 "Hello World" -FontScale 80      # larger text (default: 50%)
.\print-label.ps1 "Hello World" -Copies 3          # print 3 separate labels
.\print-label.ps1 "KEY" -X 3                       # one label: "KEY KEY KEY"
.\print-label.ps1 "Hello World" -Feed              # print and eject tape
.\print-label.ps1 -Feed                            # eject tape only
.\print-label.ps1 "Rack A" -QR "https://intra/a"   # add a QR code before the text
.\print-label.ps1 "sw1" -Barcode "AB-1234"         # add a Code 128 barcode before the text
.\print-label.ps1 "Clone tape" -TapeWidth 12 -ThirdPartyTape   # cassette without ID resistor
.\print-label.ps1 -Status                          # query printer / cassette info
.\print-label.ps1 -Gui                             # launch the graphical interface
.\print-label.ps1 -Pair                            # show how to pair, open the Bluetooth settings
.\print-label.ps1 -Version                         # show script version
```

### Key features

| Feature | Details |
|---|---|
| Auto COM-port | Finds the PT-P300BT Bluetooth serial port automatically (also built into `printlabel` itself via registry MAC matching) |
| Font names | Use friendly names like `"Calibri Bold"`, `"Arial Narrow"`, `"Impact"` |
| Emoji support | Emojis render automatically in any font (use **Windows Key + .** to open the emoji picker) |
| `-X <n>` | Repeats text N times on one label — ideal for cutting strips |
| `-Copies <n>` | Prints N separate labels over a single printer connection |
| `-QR <text>` | Adds a QR code before the label text |
| `-Barcode <text>` | Adds a Code 128 barcode before the label text (after the QR code, if any) |
| `-Preview` | Renders and opens a PNG preview without connecting to the printer |
| `-PreviewFonts` | Shows all built-in fonts side-by-side for comparison |
| `-Status` | Displays tape width (highlighted in green), tape type, and printer errors |
| `-Align left\|center\|right` | Aligns the lines of a multi-line text with each other (default: left) |
| `-TapeWidth <mm>` / `-ThirdPartyTape` | Declares the width of a cassette the printer cannot identify and prints anyway (4/6/9/12 mm) |

### Emoji support

The Noto Emoji font comes with the program, so emoji in the text work without any setup. Press Windows key + . to insert
one.

```powershell
.\print-label.ps1 "Kaffee ☕ Raum 3" -Font "Calibri Bold" -Preview
.\print-label.ps1 "Achtung ⚡" -Preview
```

## Graphical interface: printlabel-gui

The screenshots are [at the top of this page](#printing-to-brother-p-touch-label-printers-from-a-computer).

The window is in English. *More → Language* switches it to German at once, and the choice is remembered (`"language"`
in the config file; the environment variable `PRINTLABEL_LANG=en` or `de` overrides it). Messages of the `printlabel`
command in the log stay in English.

A simple Tkinter GUI (no extra dependencies — Tkinter ships with Python; on Debian/Ubuntu install `python3-tk`). Launch it any of these ways:

```
printlabel-gui                  # directly
print-label-gui.cmd             # Windows: double-click, no console window
./print-label-gui.sh            # Linux / WSL / macOS / Git Bash
.\print-label.ps1 -Gui          # via the PowerShell wrapper
./print-label.sh --gui          # via the shell wrapper
```

From top to bottom the window shows the printer status, the live preview, the label text with the QR code, barcode and image fields, the **Style** settings and the **Connection** section. Copies, repeat and feed sit in the bottom row next to *More*, *History…*, *Save PNG…* and the highlighted *Print* button; the status line under it repeats the newest message. The preview has a fixed height, so nothing moves while you type, and the window cannot be made smaller than its controls need. On a low screen the log and the preview shrink to make room. The **Connection** section is collapsible — folded away it shows a one-line summary such as `PT-P300BT · COM3` or `PT-P950NW · 192.168.1.50:9100`, and it remembers whether you left it open.

- **Status strip**: *Printer*, *Tape* and *Power* indicators, each a coloured shape plus text (green dot = ready, amber triangle = warning, red cross = error, grey ring = not checked yet). The *Printer* indicator **blinks whenever the printer reports an error**, mirroring the device's own blinking status LED, and its tooltip explains the cause. Fed by `printlabel --status --json`. Press *Check printer* (or `Ctrl+R`); the strip also refreshes automatically after every print or feed, and never polls on its own
- **Live preview** rendered through the same pipeline as printing, so what you see is pixel-identical to the printed label; the caption shows length, print time, model, tape width, resolved font size, and the preview zoom factor
- **Model** in the *Style* section (PT-P300BT / PT-P950NW, plus models from the config file): switches the tape widths on offer (up to 36 mm on the PT-P950NW), the preview geometry, the window title and the default connection type
- **Connection** section (collapsible): either a serial/Bluetooth port (dropdown of detected ports, *Rescan*, or `auto`) **or** network printing with the printer's **IP address** and TCP port
- **Third-party tape** checkbox: prints with the tape width you selected even though the printer reports "media not loaded". Off by default — an empty cassette bay reports exactly the same thing
- Font picker with the friendly names (`Calibri Bold`, `Impact`, …) or any font file via *Browse…*, font scale slider, copies, repeat-on-one-label, a QR code field and a *Barcode* field (Code 128)
- *Print*, *Save PNG…* and, under *More*, *Feed tape* and *Printer status* run `printlabel` in a background thread with a job timeout; while a job runs, a progress bar and a *Cancel* button appear in the status line
- The **log** is folded away. The *Log* switch at the bottom right shows it, and a warning or an error unfolds it by itself. It drops argparse usage dumps and colours errors and warnings
- *History…* opens the print history; double-clicking an entry loads its text and settings back into the form
- **Menu bar**: *File* (print, save, insert image, history, quit), *Printer* (check, feed, rescan ports, pair on Windows, cancel), *View* (light/dark theme, clear log), *Help* (text formatting, shortcuts)
- **Dark mode** via *View → Dark theme*, remembered between sessions; light mode keeps the platform's native look
- **Label extras**: three buttons to align the text left, centred or right, *Fixed length (mm)*, and an *Image* field that merges a picture before the text — plus `Ctrl+B` to wrap the selected text in `**bold**`. An image, a QR code or a barcode alone is enough to print; the text box may stay empty
- **History** with a filter box, Delete (confirmed), and Enter to load; loading an entry restores its text along with the third-party, alignment, fixed-length and image settings
- The preview renders in a background thread, so typing never blocks the window
- Keyboard: `Ctrl+P` (or `Ctrl+Enter`) print, `Ctrl+S` save, `Ctrl+R` check printer, `Ctrl+B` bold, `Ctrl+H` history, `Esc` cancel
- Font, scale, model, tape width, port, host, TCP port, copies, repeat, feed and the third-party flag are restored from the shared config file at startup and saved on close

## Shell wrapper: print-label.sh (Linux, WSL, macOS, Git Bash)

`print-label.sh` is the cross-platform counterpart of `print-label.ps1`: a thin bash wrapper that applies the same friendly defaults (calibri, 50% font scale, no-feed/chaining) and delegates everything else to `printlabel`. It works on Linux, WSL, macOS, and Git Bash on Windows.

```bash
./print-label.sh "Hello World"                    # print (auto-detects the port)
./print-label.sh "Hello World" --preview          # preview without printing
./print-label.sh "Hello World" -f "Arial Bold"    # friendly font names
./print-label.sh "Hello World" -s 80              # font scale % (default: 50)
./print-label.sh "Hello World" -c 3               # print 3 copies
./print-label.sh "KEY" -x 3                       # one label: "KEY KEY KEY"
./print-label.sh "Rack A" --qr "https://…"        # QR code before the text
./print-label.sh "sw1" --barcode "AB-1234"        # Code 128 barcode before the text
./print-label.sh -p /dev/rfcomm0 "text"           # explicit serial port
./print-label.sh --feed                           # eject tape only
./print-label.sh --status                         # printer/cassette status
./print-label.sh --version                        # show version
```

Options it does not know (e.g. `--save`, `--tape-width`, `--host`) are passed through to `printlabel` unchanged, so network printing to the PT-P950NW also works: `./print-label.sh "Office" --host 192.168.1.50 --tape-width 24`.

## Pairing over Bluetooth on Windows

The window helps with this: while no printer is paired it says so and shows *Pair printer…* next to *Check printer*
(also in the *Printer* menu). The button lists the steps, opens the Windows Bluetooth settings, and reports the serial
port as soon as Windows has created it.

Without the window:

1. Switch the printer on and hold its Bluetooth button until the Bluetooth LED blinks.
2. Open *Settings > Bluetooth & devices*, choose *Add device*, then *Bluetooth*.
3. Pick the printer. It is listed as `PT-P300BT` followed by digits.
4. Wait until Windows has created the serial port, then check with `printlabel --status`.

`printlabel --pair` prints these steps, and `.\print-label.ps1 -Pair` opens the Bluetooth settings as well. `printlabel`
finds the port on its own by the printer's Bluetooth address, so naming it is optional.

If the printer is paired but no port appears, add one by hand: open *More Bluetooth settings*, switch to the *COM Ports*
tab, click *Add...*, choose *Outgoing*, then *Browse...*, pick the printer, keep the *Serial* service and close both dialogs
with *OK*.

### Windows shows the printer as disconnected

After pairing, Windows often drops the connection again at once and lists the printer as "Driver unavailable". That is
harmless: the serial port still works, and the printer connects when `printlabel` opens it. The same behaviour is
described by the [pytouch-cube](https://github.com/piksel/pytouch-cube) project for this printer.

## Usage on WSL

Only WSL 1 can reach serial ports; WSL 2 [does not support them](https://learn.microsoft.com/windows/wsl/compare-versions).
Under WSL 2, print with the Windows version instead, or over the network.

For WSL 1, pair the printer in Windows as described above and note its outgoing COM port. It appears as a serial device
whose number matches the port, `COM5` becoming `/dev/ttyS5`:

```bash
printlabel /dev/ttyS5 FONT_NAME TEXT_TO_PRINT
```

## Pairing over Bluetooth on Linux

Pair the printer with the desktop's Bluetooth settings (on Ubuntu, see the
[Bluetooth help page](https://help.ubuntu.com/stable/ubuntu-help/bluetooth-connect-device.html.en)) or with
`bluetoothctl`, which also shows its address. Then bind a serial device to that address and print through it:

```bash
sudo rfcomm bind 0 AA:BB:CC:DD:EE:FF
printlabel /dev/rfcomm0 FONT_NAME TEXT_TO_PRINT
```

## PT-P950NW on Linux over the network

When the printer is reachable on the network, print directly to its raw TCP socket:

```bash
printlabel --host 192.168.1.50 "arial.ttf" "Office"
labelmaker --host 192.168.1.50 -i label.png
```

## Creating an executable

Two Windows builds are made with [PyInstaller](https://pyinstaller.org/en/stable/): a single-file command line program,
and the [installer](#windows-installer) with the window.

`printlabel.spec` describes the single-file console build. From a checkout:

```
pip install pyinstaller ".[all]"
python -m PyInstaller --noconfirm printlabel.spec
```

This writes `dist\printlabel.exe`, which carries the emoji font and needs no Python on the target machine. For releases
the [build workflow](https://github.com/PhilippCHBE/brother-printlabel/blob/main/.github/workflows/build.yml) does
this when a `v*` tag is pushed, and attaches the executable, alone and zipped, and the installer to the GitHub
release. Started by hand, the workflow builds the same files without a release.

For the installer you also need [Inno Setup](https://jrsoftware.org/isinfo.php) 6:

```
python -m PyInstaller --noconfirm printlabel-app.spec
ISCC /DAppVersion=2.0.0 installer\printlabel.iss
```

The first command writes the folder `dist\printlabel-app` with `printlabel.exe` and `printlabel-gui.exe`, which share
their libraries; the second packs it into `dist\printlabel-setup-2.0.0.exe`. The window of this build runs its print
jobs through the `printlabel.exe` next to it.

## Notes

- **Print heads.** The PT-P300BT has 128 pins and the PT-P950NW 560. Because the program reads the model from the
  printer's status before rendering, the raster always matches the head of the printer that is connected.
- **Resolution and speed.** The PT-P300BT is a 180 dpi printer and moves the tape at about 20 mm per second. Along the
  tape the program counts 0.149 mm per dot instead of the nominal 0.141 mm, because that matches the measured length of
  printed labels; the length and time it reports are estimates within a few percent.
- **Printable height.** On 12 mm tape the PT-P300BT prints 64 dots, about 9 mm; the rest of the tape width stays blank.
  `--write-config` writes the heights for every tape width into the config file.
- **Tape per label.** Besides the printed part, each label takes about 26 mm of extra tape: roughly 25 mm the printer
  feeds before the print starts and about 1 mm after it. The program adds this to the length it reports.
- **Maximum length.** A label may use at most 49.9 cm of tape including that extra. A rendered label that would be
  longer is refused before the job is sent; images given with `-i` are not checked.

## History

This project began as a fork of [Ircama/PT-P300BT](https://github.com/Ircama/PT-P300BT), which drove the PT-P300BT from
a computer with a Python script for rendering text into tape-sized images and printer code taken from public gists by
[Ircama](https://gist.github.com/Ircama/bd53c77c98ecd3d7db340c0398b22d8a),
[dogtopus](https://gist.github.com/dogtopus/64ae743825e42f2bb8ec79cea7ad2057),
[stecman](https://gist.github.com/stecman/ee1fd9a8b1b6f0fdd170ee87ba2ddafd) and
[vsigler](https://gist.github.com/vsigler/98eafaf8cdf2374669e590328164f5fc).

Since then the program has become an installable package with a GUI, network printing for the PT-P950NW, configurable
printer models, a print history, QR codes and barcodes. Version 2.0.0 replaced every part that still came from the fork
with new code; [THIRD_PARTY_NOTICES.md](https://github.com/PhilippCHBE/brother-printlabel/blob/main/THIRD_PARTY_NOTICES.md) says what is derived from where.

## Other resources

Related open-source projects for Brother P-touch printers:
[pytouch-cube](https://github.com/piksel/pytouch-cube) by piksel,
[ptouch-770](https://github.com/probonopd/ptouch-770) by probonopd and
[labelmaker](https://github.com/kacpi2442/labelmaker) by kacpi2442.

## Acknowledgments

The printer protocol code builds on gists by [stecman](https://gist.github.com/stecman/ee1fd9a8b1b6f0fdd170ee87ba2ddafd)
and [dogtopus](https://gist.github.com/dogtopus/64ae743825e42f2bb8ec79cea7ad2057), who released their work into the public
domain. This program grew out of [Ircama/PT-P300BT](https://github.com/Ircama/PT-P300BT); several features follow ideas
from that project and its contributors. [THIRD_PARTY_NOTICES.md](https://github.com/PhilippCHBE/brother-printlabel/blob/main/THIRD_PARTY_NOTICES.md) has the details.

## License

Copyright (c) 2026 PhilippCHBE

Licensed under the EUPL, the European Union Public Licence, version 1.2 only; see [LICENSE](https://github.com/PhilippCHBE/brother-printlabel/blob/main/LICENSE). In short: you
may use, change and pass on the program, and a changed version that you pass on stays under the EUPL or one of the
licences it names as compatible, with its source code. The bundled Noto Emoji font is under the SIL Open Font License
1.1, and the origins of the rest are described in [THIRD_PARTY_NOTICES.md](https://github.com/PhilippCHBE/brother-printlabel/blob/main/THIRD_PARTY_NOTICES.md).

This project is not affiliated with or endorsed by Brother Industries, Ltd. Brother and P-touch are trademarks of their
owner.
