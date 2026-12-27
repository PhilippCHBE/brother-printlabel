# Vom Computer aus auf Brother-P-touch-Etikettendruckern drucken

[English](README.md) | **Deutsch**

[![tests](https://github.com/PhilippCHBE/brother-printlabel/actions/workflows/tests.yml/badge.svg)](https://github.com/PhilippCHBE/brother-printlabel/actions/workflows/tests.yml)

Text eingeben, das Etikett sehen, wie es gedruckt wird, und drucken: mit einem Fenster oder auf der Konsole, unter Windows
und Linux.

| Hell | Dunkel |
|---|---|
| ![Das Fenster im hellen Design](docs/images/window-de-light.png) | ![Das Fenster im dunklen Design](docs/images/window-de-dark.png) |

Ein Python-Programm zum Drucken von Etiketten auf Brother-P-touch-Druckern. Angefangen hat es mit dem Bluetooth-Drucker PT-P300BT; inzwischen druckt es auch über das Netzwerk auf den PT-P950NW. Das Programm erstellt eigene Etiketten mit Text, Bildern und vielen Gestaltungsmöglichkeiten und passt den Inhalt automatisch an die Eigenschaften des angeschlossenen Druckers an.

Jede TrueType- oder OpenType-Schrift lässt sich verwenden. Wenn du die Grösse nicht selbst festlegst, sucht das Programm die grösste Schrift, mit der der Text noch in die druckbare Höhe des Bandes passt. Bei einer einzelnen Zeile wird die Höhe am tatsächlich gedruckten Text gemessen. Eine Zeile ohne Unterlängen (zum Beispiel nur Grossbuchstaben) wird deshalb grösser als eine mit «g» oder «y». Vor dem Druck meldet das Programm, wie viel Band das Etikett braucht und wie lange der Druck ungefähr dauert. Bilder, PDF-Seiten, QR-Codes und Strichcodes lassen sich vor den Text setzen.

## Einführung

Brother hat den [P-touch Cube PT-P300BT](https://support.brother.com/g/b/producttop.aspx?c=gb&lang=en&prod=p300bteuk) für die Bedienung mit Telefon oder Tablet entworfen, und zwar mit der App P-touch Design&Print 2 für [Android](https://play.google.com/store/apps/details?id=com.brother.ptouch.designandprint2) und [iOS](https://apps.apple.com/us/app/brother-p-touch-design-print-2/id1468451451). Ein Programm für den Computer bietet Brother nicht an: Die [Liste der unterstützten Systeme](https://support.brother.com/g/b/oslist.aspx?c=gb&lang=en&prod=p300bteuk) für diesen Drucker nennt nur iOS und Android (geprüft im Dezember 2026).

Dieses Repository schliesst die Lücke mit einem Fenster (grafische Oberfläche, GUI) und einem Kommandozeilenprogramm, beide in reinem Python, für Windows und Linux. Dasselbe Projekt unterstützt jetzt beide Drucker:

- **PT-P300BT** über Bluetooth, also über serielle COM- oder RFCOMM-Ports
- **PT-P950NW** über das Netzwerk, mit direktem TCP-Druck auf Port `9100`

## Schnelleinstieg

Installiere das Programm (siehe [Installation](#installation); unter Windows braucht das Installationsprogramm kein Python)
und kopple den Drucker einmal ([Windows](#kopplung-über-bluetooth-unter-windows),
[Linux](#kopplung-über-bluetooth-unter-linux)). Danach druckst du auf dem einen oder dem anderen Weg; beide ergeben dasselbe
Etikett.

### Mit dem Fenster

1. Starte *P-touch Label Printer* über das Startmenü oder das Anwendungsmenü, oder führe `printlabel-gui` aus.
2. Drück *Check printer*. Die Statusleiste zeigt den Drucker, das eingelegte Band und die Batterie.
3. Gib den Etikettentext ein. Die Vorschau oben zeigt das Etikett so, wie es gedruckt wird, auf dem eingelegten Band.
4. Füge bei Bedarf einen QR-Code, einen Strichcode oder ein Bild hinzu und wähle Schrift und Grösse unter *Style*.
5. Drück *Print*.

*Save PNG…* speichert das Etikett als Bild, ohne zu drucken, und *History…* holt frühere Etiketten zurück. Mehr dazu unter
[Grafische Oberfläche](#grafische-oberfläche-printlabel-gui).

### Auf der Konsole

```
printlabel --font arial.ttf "Hello world"                # der Drucker wird automatisch gefunden
printlabel --font arial.ttf --preview "Hello world"      # das Etikett anzeigen, ohne zu drucken
printlabel --font arial.ttf --qr https://example.org "Scan me"
printlabel --status                                      # Drucker, Band und Batterie
```

Mit einer Schrift in der [Konfigurationsdatei](#konfigurationsdatei) kannst du `--font` weglassen. Alle Optionen stehen unter
[Kommandozeilenargumente](#kommandozeilenargumente).

## Funktionen

### Text
- **Beliebige Schrift**: Gib eine Schriftdatei (`.ttf`, `.otf`) oder einen Schriftnamen wie `Calibri Bold` an
- **Automatische Grösse**: Der Text wird so gross, wie es das Band zulässt; `--font-scale` verkleinert oder vergrössert ihn von dort aus, `--fixed-font-size` schaltet die Suche ab
- **Text mit Bindestrich am Anfang**: setze `--` davor, z. B. `printlabel --preview -- "-5°C"`, und alle Optionen vor das `--`; das Fenster macht das von selbst
- **Mehrere Zeilen**: `\n` im Text beginnt eine neue Zeile; `--line-spacing` legt den Abstand fest und `--align` richtet die Zeilen links, zentriert oder rechts aus
- **Unicode und Emoji**: UTF-8-Text wie eingegeben, `\uXXXX`-Escapes mit `-u` und Emoji aus der mitgelieferten Schrift Noto Emoji
- **Aussehen**: Textfarbe, Umrandung (`--stroke-width`, `--stroke-fill`) und `**bold**` für fette Teile einer Zeile

### Bilder
- **Vor dem Text**: `-M FILE` fügt ein Bild hinzu; mehrfach angegeben fügt es mehrere Bilder in dieser Reihenfolge ein
- **PNG, JPEG, PDF, …**: alles, was Pillow öffnen kann, dazu die erste Seite eines PDF (braucht `pdf2image` und poppler); transparente Flächen werden weiss
- **Automatisch eingepasst**: Der weisse Rand um den Inhalt wird abgeschnitten und der Rest ohne Verzerrung auf die druckbare Höhe skaliert; mit `-R`, `-X` und `-Y` passt du Grösse und Position von Hand an

### Etikettengrösse und Abschluss
- **Genaue Längen**: `--text-length MM` streckt oder staucht den Text auf eine Länge, `--fixed-length MM` füllt das ganze Etikett auf eine Länge auf
- **Ränder**: `--h-padding` für den Abstand links und rechts vom Text, `--end-margin` für zusätzlichen Platz am Ende, `--v-shift` zum Verschieben des Textes nach oben oder unten
- **Schneiden**: `-a` verlangt einen Schnitt nach dem Etikett oder eine gedruckte Schnittmarke bei Druckern ohne Schneidwerk wie dem PT-P300BT
- **Etikettenstreifen**: `-F` lässt das fertige Etikett im Drucker, statt es auszugeben; so folgt das nächste mit weniger Bandverlust dazwischen

### Weiteres
- **QR-Codes**: `--qr TEXT` setzt einen QR-Code vor den Etikettentext (optionales Paket `qrcode`)
- **Strichcodes**: `--barcode TEXT` setzt einen Code-128-Strichcode vor den Etikettentext, nach dem QR-Code, falls es einen gibt. Jeder Strich ist eine ganze Zahl von Druckpunkten breit (Module von 0,3 mm: 2 Punkte beim PT-P300BT, 4 beim PT-P950NW), mit Ruhezonen auf beiden Seiten; ein zusätzliches Paket ist nicht nötig. Schreib den Wert auch in den Etikettentext, wenn Menschen ihn lesen sollen. `--repeat` wiederholt nur den Text, wie beim QR-Code
- **Druckverlauf**: Jedes gedruckte Etikett wird mit seinen Einstellungen gespeichert; `--history` zeigt die Liste, `--reprint N` druckt erneut, und in der grafischen Oberfläche kannst du über *History…* blättern und Einträge wieder laden
- **Engere Zeilen bei Bedarf**: Wenn mehrere Zeilen eine Stufe grösser nur knapp nicht passen, wird der Zeilenabstand um bis zu 10 % verkleinert, damit es geht
- **Hilfslinien am Bildschirm**: `-l` zeichnet Massstäbe in Zoll und Zentimetern und markiert den druckbaren Bereich und die Bandkanten, um ein Layout zu prüfen
- **Umwandlung in Schwarzweiss**: `--threshold` bestimmt, welche Grauwerte schwarz gedruckt werden
- **Unkomprimierte Übertragung**: `-C` schaltet die Lauflängenkomprimierung der Rasterzeilen ab, z. B. für die Fehlersuche
- **Vorschau**: `--preview` erzeugt das Etikett ohne Drucker; `-s`, `-c` und `-S` zeigen oder speichern das Bild
- **Netzwerkdruck**: Mit `--host` druckst du direkt auf einem PT-P950NW
- **An den Drucker angepasste Geometrie**: Rastergrösse und druckbarer Bereich richten sich nach dem angeschlossenen Druckermodell
- **Modellwahl**: `--model pt-p300bt|pt-p950nw|<your own>` wählt die Geometrie für Vorschauen und das Erzeugen ohne Drucker (Standard: vom Drucker übernommen); weitere Modelle trägst du in der Konfigurationsdatei ein
- **Bänder von Drittanbietern**: `--tape-width MM --ignore-media-error` druckt auf Kassetten ohne den Brother-Kennwiderstand, die der Drucker als «media not loaded» meldet
- **Maschinenlesbarer Status**: `--status --json` gibt den Zustand von Drucker und Kassette als JSON aus (davon lebt die Statusleiste der grafischen Oberfläche)

## Verwendung

Über Bluetooth oder seriell: `printlabel COM_PORT FONT_NAME TEXT_TO_PRINT`

PT-P950NW über das Netzwerk: `printlabel --host PRINTER_IP --tape-width 24 FONT_NAME TEXT_TO_PRINT`

### Einfaches Textetikett

```
printlabel -sl COM7 "arial.ttf" "Lorem Ipsum"
```

Die ausführbare Windows-Datei von der Release-Seite (siehe [Ausführbare Datei erstellen](#ausführbare-datei-erstellen))
nimmt dieselben Argumente entgegen:

```
.\printlabel.exe COM7 arial.ttf "Shelf 4"
```

### PT-P950NW über das Netzwerk

```bash
printlabel --host 192.168.1.50 --tape-width 24 "arial.ttf" "Office Label"
printlabel --host 192.168.1.50 --tape-width 24 -M logo.png "arial.ttf" "Rack A"
labelmaker --host 192.168.1.50 --tape-width 24 -i label.png
```

Für den PT-P950NW ist kein eigenes Projekt nötig. Dieses Repository verwendet jetzt einen gemeinsamen Druckablauf mit:

- einer Verbindungsschicht für **seriell/Bluetooth** und **TCP-Netzwerk**
- einer druckerspezifischen Geometrie für **PT-P300BT** und **PT-P950NW**
- der ausdrücklichen Angabe `--tape-width` als Ausweg für Netzwerkdrucker, die Druckdaten auf Port `9100` annehmen, aber keinen Status zurückmelden

### Mehrzeiliges Textetikett

Gib dort, wo eine neue Zeile beginnen soll, einen Backslash gefolgt von `n` ein; ein echter Zeilenumbruch im Argument
funktioniert auch. Alle Zeilen haben dieselbe Schriftgrösse. Sie wird so gewählt, dass der ganze Block auf das Band
passt. `--line-spacing` ist der Abstand von einer Zeile zur nächsten als Vielfaches der Zeilenhöhe (1,2, wenn du nichts
änderst). `--align center` oder `--align right` zentriert die Zeilen oder richtet sie rechtsbündig aus statt linksbündig. Mit
`--fixed-length` bestimmt dieselbe Option, wo das Etikett innerhalb dieser Länge sitzt.

```bash
printlabel -sl COM3 arial.ttf "Line 1\nLine 2\nLine 3"
```

### Fetter Text innerhalb einer Zeile

Mit `**bold**`-Markierungen wie in Markdown setzt du nur einen Teil der Zeile fett:

```bash
printlabel --host 192.168.1.50 --tape-width 12 "arial.ttf" "Normal **Bold** text"
printlabel COM7 "arial.ttf" "**WARN** Room 3"
```

Der fette Schnitt wird neben der normalen Schriftdatei gesucht, nach den Namensregeln von Windows und den verbreiteten freien Schriften (`calibri.ttf` → `calibrib.ttf`, `comic.ttf` → `comicbd.ttf`, `cour.ttf` → `courbd.ttf`, `NotoSans-Regular.ttf` → `NotoSans-Bold.ttf`); unter Linux/macOS wird zusätzlich `fc-match` gefragt. Hat die Schriftfamilie gar keinen fetten Schnitt (zum Beispiel Impact), wird der Text stattdessen mit einer Umrandung verstärkt. `**…**` wirkt also immer kräftiger als der Text darum herum.

## Kommandozeilenargumente

Der Text kann allein stehen (`printlabel "Text"`, mit der Schrift aus `--font` oder der Konfigurationsdatei) oder in der
älteren Form `printlabel COM_PORT FONT_NAME TEXT`. Mit `--host` wird der Drucker über das Netzwerk statt über einen
seriellen Port angesprochen. Das ist die Ausgabe von `printlabel --help`:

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

### Druckverlauf

Jedes erfolgreich gedruckte Etikett wird (mit Zeitstempel und allen Einstellungen) in `~/.printlabel_history.jsonl` gespeichert; mit der Umgebungsvariable `PRINTLABEL_HISTORY` verwendest du eine andere Datei. Der Verlauf ist auf 500 Einträge begrenzt. Reine Bandvorschübe und Vorschauen werden nicht gespeichert, und `--no-history` lässt den Eintrag für einen einzelnen Druck weg.

```bash
printlabel --history            # die letzten 10 gedruckten Etiketten auflisten
printlabel --history=25         # mehr auflisten
printlabel --reprint 1          # das neueste Etikett erneut drucken
printlabel --reprint 3 --preview  # Eintrag 3 vor dem Druck ansehen
```

In der grafischen Oberfläche öffnet die Schaltfläche *History…* eine Übersicht der bisherigen Etiketten; ein Doppelklick auf einen Eintrag lädt Text und Einstellungen zurück ins Formular.

### Konfigurationsdatei

Die Standardwerte werden aus `./printlabel.config.json` gelesen, wenn es diese Datei im aktuellen Ordner gibt, sonst aus `~/.printlabel.json`; `--config FILE` hat Vorrang vor beiden, und `printlabel --write-config printlabel.config.json` schreibt eine Startdatei mit allen Einstellungen der Kommandozeile **und** den Druckerdefinitionen. Optionen auf der Kommandozeile gehen der Konfiguration immer vor, und die grafische Oberfläche liest und schreibt dieselbe Datei. Die Umgebungsvariable `PRINTLABEL_CONFIG` beschränkt die Suche auf eine einzige Datei (oder schaltet das Laden der Konfiguration ganz ab, wenn sie auf einen Pfad zeigt, den es nicht gibt). Das ist nützlich für Skripte und Testläufe, die deine persönlichen Standardwerte nicht übernehmen dürfen.

[`printlabel.config.example.json`](printlabel.config.example.json) ist dieselbe Startdatei, ergänzt um die vier Schlüssel, die nur die grafische Oberfläche verwendet, eine Druckervorlage und einen Abschnitt `_documentation`, falls du lieber eine Datei kopierst als eine erzeugst. Sie ist striktes JSON und dokumentiert sich selbst: `_documentation` erklärt jede Einstellung, zeigt sowohl den Standardwert der erzeugten Datei und der grafischen Oberfläche als auch das Verhalten ohne Konfiguration, beschreibt alle Felder der Druckerprofile und enthält Beispiele für eine minimale Konfiguration, Netzwerk, Kalibrierung und Bänder von Drittanbietern. Die lokale `printlabel.config.json` wird von Git ignoriert, weil sie Ports, Adressen und Vorlieben des jeweiligen Rechners enthält; das dokumentierte Beispiel bleibt versioniert.

```jsonc
{
  "font": "Calibri",              // Schriftname oder Pfad
  "font_scale": 50,               // Prozent
  "model": "auto",                // auto | pt-p300bt | pt-p950nw | dein eigenes
  "tape_width": 12,               // mm
  "serial_port": "auto",          // z. B. "COM3" oder "/dev/rfcomm0"
  "host": null,                   // IP des Netzwerkdruckers, z. B. "192.168.1.50"
  "tcp_port": 9100,
  "no_feed": false,               // true: Etikett im Drucker lassen, das nächste schliesst an
  "ignore_media_error": false,    // Kassetten von Drittanbietern, siehe oben
  "align": "left",                // left | center | right
  "emoji_font": "NotoEmoji-Regular.ttf",
  "theme": "light",               // grafische Oberfläche: light | dark
  "language": "en",               // grafische Oberfläche: en | de
  "printers": { }                 // siehe unten
}
```

Die grafische Oberfläche speichert hier zusätzlich `copies`, `repeat`, `fixed_length` und `device_expanded`.

Ein `host` in der Konfiguration schickt jeden Auftrag über das Netzwerk statt über Bluetooth. Ist die Adresse falsch, bricht
der Druck mit `getaddrinfo failed` ab; setze `"host": null`, um wieder über Bluetooth zu drucken. Weil `~/.printlabel.json`
nur gilt, wenn im aktuellen Ordner keine `printlabel.config.json` liegt, kann sich derselbe Befehl je nach Ordner anders
verhalten.

### Drucker definieren

Der Abschnitt `printers` ist die Liste der Modelle, die das Programm kennt. `--write-config` schreibt die beiden eingebauten Modelle vollständig ausformuliert hinein, die Datei dient also zugleich als Schema: Eintrag kopieren, umbenennen, anpassen. Einträge, deren Name mit `_` beginnt, werden ignoriert; so kannst du Notizen in der Datei aufbewahren.

```jsonc
"printers": {
  "pt-p700": {
    "label": "PT-P700",           // erscheint in der Auswahlliste der grafischen Oberfläche
    "model_code": "0x67",         // das Byte, das dieser Drucker in seinem Status meldet
    "connection": "serial",       // serial | network - Vorgabe der grafischen Oberfläche dafür
    "total_pins": 128,            // Breite des Druckkopfs in Punkten (Vielfaches von 8)
    "feed_dot_mm": 0.1411,        // Punktabstand entlang des Bandes (Längenschätzung)
    "tape_dots_per_mm": 7.087,    // Punkte quer zum Band (optional, wird abgeleitet)
    "print_speed_mm_per_s": 20,   // für die Zeitschätzung (optional)
    "tape_widths": {              // Bandbreite in mm -> druckbare Höhe in Punkten
      "6": 32, "12": 76, "24": 128
    }
  }
}
```

- Der neue Name ist sofort verwendbar: `--model pt-p700`, und er erscheint mit seinen eigenen Bandbreiten in der Auswahlliste *Model* der grafischen Oberfläche.
- **Wenn du ein eingebautes Modell neu definierst, werden nur die aufgeführten Felder überschrieben.** `"pt-p300bt": { "feed_dot_mm": 0.1411 }` kalibriert die Längenschätzung für dein Gerät neu und lässt alles andere unverändert.
- `model_code` ist der Wert, den der Drucker in seiner Statusantwort sendet; ein angeschlossener Drucker wird deshalb automatisch erkannt. Erlaubt sind Dezimalzahlen (`103`) oder Hexadezimalzahlen (`"0x67"`), und der Wert muss in das eine Byte passen, das der Drucker sendet (0…255). Lass ihn weg bei einem Drucker, für den du nur ohne Verbindung Etiketten erzeugst; dann wird ein interner Code ausserhalb dieses Bereichs vergeben.
- **`model_code` und `label` müssen eindeutig sein.** Über beide wird ein Modell nachgeschlagen, und es gilt der erste Treffer. Ein Duplikat würde also unbemerkt mit der Rasterbreite des anderen Druckers drucken. Leicht passiert ist das, wenn du einen Eintrag kopierst und vergisst, den Code zu ändern: Lass `model_code` weg, wenn du ein zweites Profil für dasselbe Gerät willst.
- **Hier aufgeführte Werte haben Vorrang vor denen im Programmcode.** `--write-config` schreibt die eingebauten Modelle vollständig aus, damit die Datei als Schema taugt, aber damit sind die Werte auch festgeschrieben: Lösche die Felder, die du nicht änderst, wenn spätere Versionen sie korrigieren können sollen.
- Die Definitionen werden beim Laden geprüft: Eine druckbare Höhe, die grösser ist als der Druckkopf, ein `total_pins`, das kein positives Vielfaches von 8 ist, eine gebrochene Punktzahl, ein negativer Punktabstand oder eine unbekannte `connection` werden abgelehnt, mit Angabe des Druckers und des Feldes. Geladen wird alles oder nichts: Ein fehlerhafter Eintrag lässt die bisherigen Drucker unverändert bestehen. Die grafische Oberfläche meldet dasselbe Problem in ihrem Protokoll, arbeitet mit den eingebauten Modellen weiter und lässt die Datei unberührt, damit du sie reparieren kannst.

Nur **PT-P300BT** (Bluetooth/seriell) und **PT-P950NW** (Netzwerk) wurden an echten Geräten getestet; alles, was du hier hinzufügst, beruht auf deinen eigenen Messungen.

### Andere Brother-Modelle

Die Modelle unten hat noch niemand mit diesem Programm ausprobiert. Die Einschätzungen stützen sich auf die Bauart der
Drucker, nicht auf einen Test. Rechne also damit, dass du etwas anpassen musst:

| Chance | Modelle | Grund |
|---|---|---|
| Gut | PT-P710BT (Cube Plus), PT-P910BT (Cube Pro) | Dieselbe Familie wie der PT-P300BT, ebenfalls seriell über Bluetooth. Ihre breiteren Bänder brauchen eine eigene Druckerdefinition. |
| Wahrscheinlich | PT-P750W, PT-E550W, PT-P900W | Dieselbe Familie wie der PT-P950NW, über das Netzwerk auf Port 9100. |
| Nicht ohne neuen Code | PT-P700, PT-H500, PT-E500, PT-D600 | Nur USB; das Programm hat keine USB-Verbindung. |
| Nein | QL-Serie | Papieretiketten mit einem anderen Protokoll. |

So probierst du eines aus:

1. Führe bei eingeschaltetem Drucker `printlabel --status --json` aus (bei einem Netzwerkdrucker mit `--host IP`). Wenn er
   antwortet, ist `model_code` in der Ausgabe das Byte, das dieses Modell meldet.
2. Trag den Drucker wie oben beschrieben im Abschnitt `printers` deiner Konfigurationsdatei ein, mit diesem `model_code` und
   den Druckkopfwerten aus Brothers Raster-Befehlsreferenz für das Modell.
   Unter Linux antwortet der PT-P710BT laut Berichten auf RFCOMM-Kanal 2 statt 1: `sudo rfcomm bind 0 <MAC> 2`.
3. Schau dir das Ergebnis zuerst mit `--preview` an und drucke dann ein kurzes Etikett.

Bitte melde, was passiert ist, auch wenn nichts gedruckt wurde, und zwar als
[Druckerbericht](https://github.com/PhilippCHBE/brother-printlabel/issues/new?template=printer-report.yml).

### Druckermodell

Brother-Drucker melden ihr Modell in der Statusantwort. Mit einem angeschlossenen Drucker wird deshalb alles (Rasterbreite, druckbare Höhe, Punkte pro mm) automatisch abgeleitet. `--model` ist wichtig, wenn das Programm **ohne** Drucker arbeitet (Vorschauen, `--save`, `--preview-fonts`) oder wenn ein Netzwerkdrucker nicht antwortet:

```bash
printlabel --model pt-p950nw --tape-width 24 --preview "Wide label"
```

Getestete Modelle: **PT-P300BT** (4/6/9/12 mm, 128 Pins) und **PT-P950NW** (4…36 mm, 560 Pins). Der Standard ist `auto`. Das bedeutet: «Nimm, was der Drucker meldet, und ohne Drucker den PT-P300BT.» Eine Bandbreite, die das gewählte Modell nicht aufnehmen kann, wird abgelehnt, mit der Liste der möglichen Breiten.

Der PT-P300BT wird mit jedem Release am Gerät getestet. Der PT-P950NW hat zuletzt im April 2026 auf einem echten Gerät
gedruckt, vor Version 2.0. Der Netzwerkdruck hat sich in 2.0 nicht geändert und wird mit einem simulierten Drucker geprüft.

### Warten, bis das Etikett fertig ist

Über Bluetooth wartet `printlabel` bis zu 60 Sekunden, bis der Drucker das Etikett als fertig meldet. Erst dann setzt es den
Drucker zurück und schliesst den Port.

- Meldet der Drucker während des Auftrags einen Fehler, etwa eine offene Abdeckung oder das Ausschalten, gibt das Programm
  den Fehler aus und endet mit Exit-Code 1. Das Etikett kommt nicht in den Verlauf.
- Meldet sich der Drucker nicht oder bricht die Verbindung ab, weist eine Meldung darauf hin, dass das Etikett vielleicht
  noch herauskommt. Das gilt nicht als Fehler.
- Mit `--ignore-media-error` wird auch der Medienfehler ignoriert, den eine Kassette eines Drittanbieters während des
  Auftrags ständig meldet.

Beim Netzwerkdruck wird nicht gewartet: Das Programm liest nach dem Druckbefehl eine einzige Statusantwort.

### Bänder von Drittanbietern («China-Bänder»)

Originalkassetten von Brother enthalten einen Kennwiderstand, der dem Drucker Breite, Art und Farben des Bandes mitteilt. Bei den meisten Nachbauten fehlt er, und der Drucker antwortet:

```
Errors: Media not loaded
Tape width: 0mm
Tape type: Not loaded (0x00)
```

Byte für Byte dasselbe meldet ein **leeres Kassettenfach**. Das Programm kann die beiden Fälle also nicht unterscheiden und verweigert standardmässig den Druck. Gib die Breite selbst an und lass den Medienfehler ausdrücklich zu:

```bash
printlabel --tape-width 12 --ignore-media-error "Works with clone tape"
```

- `--tape-width` wird nur verwendet, wenn der Drucker die Kassette nicht erkennt; eine Originalkassette hat immer Vorrang, du kannst die Angabe also bedenkenlos in der Konfiguration lassen.
- `--ignore-media-error` übergeht **nur** die Bits «media not loaded» / «replace media». Offene Abdeckung, blockiertes Schneidwerk, Überhitzung, schwache Batterie und jeder andere Fehler brechen den Druck weiterhin ab.
- Das Band wird dann als Endlosband der angegebenen Breite angesteuert. Bei falscher Breite wird das Etikett zu klein (harmlos) oder an den Rändern abgeschnitten; miss die Kassette im Zweifelsfall nach.
- **Die Status-LED des Druckers blinkt weiter rot.** Damit zeigt der Drucker genau den Medienfehler an, der hier übergangen wird («media not loaded» direkt nach dem Einsetzen des Bandes, «replace media» nach dem Druck). Mit dem Druck ist alles in Ordnung: Er funktioniert, und das Blinken hört erst auf, wenn eine Kassette eingesetzt ist, die der Drucker erkennt. Die grafische Oberfläche bildet das nach: Die Anzeige *Printer* blinkt im gleichen Takt wie das Gerät, und ihr Tooltip erklärt den Grund.
- In der grafischen Oberfläche: **Third-party tape** ankreuzen, die tatsächliche Breite wählen, drucken. In den Wrappern: `.\print-label.ps1 "text" -TapeWidth 12 -ThirdPartyTape` oder `./print-label.sh "text" --tape-width 12 --ignore-media-error`.
- Dauerhaft geht es mit `"tape_width": 12, "ignore_media_error": true` in der Konfigurationsdatei.

### Maschinenlesbarer Status

```bash
printlabel --status --json
```

gibt auf stdout ein einzelnes JSON-Objekt aus (alle Fortschritts- und Wiederholungsmeldungen gehen nach stderr), sodass Skripte und die grafische Oberfläche es direkt verarbeiten können. Ein nicht erreichbarer Drucker ergibt `{"online": false, "error": "…"}` und Exit-Code 1. Gekürzt sieht das Objekt so aus; es enthält ausserdem die rohen `*_code`-Werte, die Bandfarben, `tape_length`, `phase`, `notification` und `print_flags`:

```json
{"model": "PT-P300BT", "errors": ["Media not loaded"], "media_error_only": true,
 "tape_width": 0, "tape_type": "Not loaded", "power": "AC", "ready": false,
 "online": true, "target": "COM3"}
```

## Einzelheiten zur Verwendung

### Ein Layout ausprobieren

`--preview -s -l` erzeugt das Etikett, ohne den Drucker anzusprechen, und öffnet es im Bildbetrachter mit eingezeichneten
Hilfslinien: Massstäbe in Magenta in Zoll (oben) und Zentimetern (unten), eine gepunktete rote Linie an jeder Kante des
druckbaren Bereichs und cyanfarbene Linien an den Bandkanten. Mit `-S file.png` wird das Bild in diese Datei gespeichert
statt angezeigt.

Bei angeschlossenem Drucker beendet `-n` zusammen mit `-s`, `-c` oder `-S` den Lauf, sobald das Bild angezeigt oder
gespeichert ist. `-n` allein konfiguriert den Drucker trotzdem und überträgt das Raster; nur der abschliessende Druckbefehl
fehlt.

### Bilder und Text zusammen

Jedes `-M FILE` setzt ein Bild vor den Text, in der angegebenen Reihenfolge. Das Bild wird auf seinen Inhalt zugeschnitten
(Pixel, die mindestens so hell sind wie `--white-level`, gelten als Hintergrund) und mit gleichbleibenden Proportionen auf
die druckbare Höhe skaliert. `-R` multipliziert diese Grösse. `-X` verschiebt das Bild um eine Anzahl Punkte nach rechts, und
`-Y` schiebt es um eine Anzahl Punkte nach unten; ohne `-Y` sitzt es am oberen Rand des druckbaren Bereichs. Ein mit `-S` gespeichertes Etikett kannst du
mit `-M` wieder einlesen; gib `""` als Text an, um es ohne Zusatz erneut zu drucken.

### Länge und Abstände

- `--text-length MM` streckt oder staucht den Text horizontal auf die angegebene Länge. Zur Länge zählen der Text mit seinem
  Abstand und `--end-margin`, nicht aber die Bilder davor, die ihre Proportionen behalten.
- `--font-scale` ist ein Prozentsatz der automatisch gefundenen Grösse. Werte über 100 sind erlaubt, auch wenn der Text dann
  an den Bandkanten abgeschnitten werden kann.
- `--h-padding` setzt vor und nach dem Text gleich viel Abstand (in Punkten); `--end-margin` fügt nur danach Abstand hinzu.
  Zusammen ergeben die beiden also unterschiedliche Ränder links und rechts. `--v-shift` verschiebt den Text nach unten
  (positiv) oder nach oben (negativ).

`-i FILE` überspringt all das und druckt eine vorhandene Bilddatei, so wie der Befehl *labelmaker*: Das Bild wird nur an den
Druckkopf angepasst oder mit `-r` unverändert gesendet. Text- und Schriftargumente werden dann ignoriert.

## Weitere Beispiele

Das Etikettensymbol in `resources/` dient als Beispielbild. Symbol und Text auf einem Etikett; das Symbol wird von selbst
zugeschnitten und an das Band angepasst:

```bash
printlabel -sl -M resources/sample-icon.png COM7 "Gabriola.ttf" "Hello!"
```

Dasselbe Symbol aus einem einseitigen PDF, dem üblichen Weg für Vektorgrafiken wie ein Logo:

```bash
printlabel -sl -M resources/sample-icon.pdf COM7 "Gabriola.ttf" "Hello!"
```

Der Text nach dem Symbol, auf 7 cm gestaucht oder gestreckt, mit 10 Punkten leerem Band am Ende:

```bash
printlabel -sl -M resources/sample-icon.png --text-length 70 --end-margin 10 COM7 "micross.ttf" "lorem ipsum dolor sit amet"
```

Zeichen als Unicode-Escapes (`-u`), hier eine eingekreiste Zahl und ein Buchstabe mit Akzent:

```bash
printlabel -s -u --preview --font calibri.ttf "\u2469 Note"
printlabel -sl -u COM3 arial.ttf "Caf\u00e9"
```

Text mit Umrandung, einmal als kräftigerer schwarzer Text und einmal als weisse Buchstaben mit schwarzem Umriss:

```bash
printlabel -s --preview --stroke-width 2 -m 10 --font arial.ttf "Heavy text"
printlabel -s --preview --stroke-width 1 --fill-color white --stroke-fill black -m 10 --font Gabriola.ttf "Outlined"
```

## Installation

Python 3.11 oder neuer. Windows und Linux sind getestet.

### Windows-Installationsprogramm

Der einfachste Weg unter Windows: Lade `printlabel-setup-<version>.exe` von der
[Release-Seite](https://github.com/PhilippCHBE/brother-printlabel/releases) herunter und führe die Datei aus. Sie braucht
weder Python noch Administratorrechte und installiert für den aktuellen Benutzer nach
`%LOCALAPPDATA%\Programs\brother-printlabel`.

- **Das Fenster startest du** über das Startmenü: Drück die Windows-Taste und tippe *P-touch*. Auf der letzten Seite des
  Installationsprogramms kannst du es auch gleich starten; ein Desktopsymbol ist freiwillig.
- **In einem Terminal** funktionieren `printlabel` und `printlabel-gui`, wenn du *Make the printlabel command available in
  terminals* angekreuzt gelassen hast; öffne nach der Installation ein neues Terminal. Ohne diese Option rufst du das Programm
  über seinen Pfad auf, in PowerShell:
  `& "$env:LOCALAPPDATA\Programs\brother-printlabel\printlabel.exe" --version`
- **Deinstallieren** kannst du unter *Settings → Apps*. Ist das Fenster noch offen, wirst du gebeten, es zuerst zu schliessen.
  Deine Einstellungen in `~/.printlabel.json` und der Druckverlauf bleiben erhalten.

Das Installationsprogramm und die Programme darin sind nicht signiert, deshalb warnt Windows SmartScreen vielleicht vor dem
ersten Start: Wähle *More info*, dann *Run anyway*. Die PowerShell- und Shell-Wrapper gehören nicht dazu; nimm dafür die
Installationsskripte weiter unten.

### Mit pipx

```
pipx install "brother-printlabel[all] @ git+https://github.com/PhilippCHBE/brother-printlabel"
printlabel --version
```

Das installiert den aktuellen Stand von GitHub und braucht `git`; auf PyPI ist das Programm nicht. Damit bekommst du
`printlabel`, `printlabel-gui`, `labelmaker` und `ptstatus`. Das Extra `all` ergänzt QR-Codes (`qrcode`) und
PDF-Eingabe (`pdf2image`, das zusätzlich poppler braucht); lass es weg, wenn du beides nicht brauchst. Die PowerShell- und
Shell-Wrapper gehören nicht zum Paket. Nimm dafür die Installationsskripte weiter unten.

### Installationsskripte

Führe nach dem Herunterladen (git clone oder ZIP) das Installationsskript für deine Plattform aus:

**Windows**: Doppelklicke auf `setup.cmd` oder führe es in einem Terminal aus. Es legt in `%USERPROFILE%\PT-P300BT` eine
virtuelle Umgebung an, installiert das Programm darin, kopiert die Wrapper-Skripte dorthin und erstellt eine
Desktopverknüpfung für die grafische Oberfläche.

**Linux / WSL**: Führe `./setup.sh` aus. Es installiert nach `~/.local/share/pt-p300bt` mit einem eigenen virtualenv (ohne
Root-Rechte) und legt `print-label` und `print-label-gui` in `~/.local/bin` ab. Unter Linux trägt es die grafische Oberfläche
ausserdem als *P-touch Label Printer* ins Anwendungsmenü ein (`~/.local/share/applications/printlabel.desktop`, oder unter
`$XDG_DATA_HOME`, falls gesetzt).

Ein Ordner, den du selbst angibst, muss leer sein oder eine frühere Installation enthalten, und ein Befehl namens
`print-label`, den das Installationsskript nicht geschrieben hat, wird nicht überschrieben; `setup.sh` bricht in beiden
Fällen mit einer Meldung ab.

**Deinstallieren.** Führe unter Linux `~/.local/share/pt-p300bt/uninstall.sh` aus oder `./setup.sh --uninstall` aus dem
heruntergeladenen Ordner (gib den Zielordner dazu an, wenn du in einen anderen installiert hast). Das entfernt die virtuelle
Umgebung, die Skripte, die beiden Befehle und den Menüeintrag, und nichts, was nicht von der Installation stammt: Andere
Dateien im Installationsordner bleiben, ebenso ein gleichnamiger Befehl, der zu einer anderen Installation gehört. Lösche
unter Windows den Ordner `%USERPROFILE%\PT-P300BT` und die Desktopverknüpfung *PT-P300BT Label Printer*. In beiden Fällen
bleiben deine Einstellungen und der Druckverlauf in `~/.printlabel.json` und `~/.printlabel_history.jsonl` erhalten.

```bash
./setup.sh
print-label "Hello World"
print-label-gui
```

### Aus einem Checkout

```
git clone https://github.com/PhilippCHBE/brother-printlabel && cd brother-printlabel
pip install -e ".[all]"
```

### Umstieg von 1.x

Das Programm ist jetzt ein Python-Paket: Aus `python printlabel.py` wird `printlabel`, und aus `python printlabel_gui.py` wird
`printlabel-gui`. Vier Optionen heissen neu: `--fixed-width` ist jetzt `--fixed-length`, `--text-size` ist
`--text-length`, `--nocomp` ist `--no-compression`, und `--align center` ersetzt `-H`/`--center-text`. Bestehende
Konfigurations- und Verlaufsdateien werden weiterhin gelesen. Führe `setup.cmd` oder `setup.sh` erneut aus, um eine
installierte Kopie zu aktualisieren.

Das Python-Paket heisst jetzt `brother-printlabel`. Die Setup-Skripte entfernen das alte `brother-labelprinter-cli` aus ihrer
Umgebung; mit pip oder pipx deinstallierst du es zuerst selbst (`pip uninstall brother-labelprinter-cli`).

## Tests

Das Repository enthält Regressionstests, die ohne Drucker laufen:

```
pip install -e ".[dev]"
python -m pytest tests/
```

- `tests/test_printlabel.py`: die Kommandozeile, etwa Vorschau ohne Drucker, gleichbleibende Ausgabe, Konfiguration und Verlauf.
- `tests/test_barcode.py`: die Code-128-Kodierung und ihre Darstellung auf beiden Modellen.
- `tests/test_protocol.py`: Rasterkodierung, Auswertung des Status, Verbindungen, das Druckerverzeichnis und das Warten auf das Ende eines Auftrags.
- `tests/test_golden_bytes.py`: die genauen Bytes, die an den Drucker gehen, und der ganze Druckweg über die Kommandozeile.
- `tests/test_discovery.py`: die Suche nach dem seriellen Port des Druckers und die Hilfe, wenn es keinen gibt.
- `tests/test_emoji_font.py`: Die mitgelieferte Emoji-Schrift wird gefunden, egal was Konfiguration oder Verlauf nennen.
- `tests/test_gui_smoke.py`: Das Fenster öffnet sich mit allen Teilen, in beiden Designs und Sprachen, und schrumpft auf einem niedrigen Bildschirm.
- `tests/test_gui_i18n.py`: Jeder Text des Fensters hat eine deutsche Übersetzung.
- `tests/test_safe_start.py`: Es läuft kein Code aus dem Arbeitsordner, und Etikettentext gilt nie als Option.
- `tests/test_packaging_readme.py`: Das englische README hat keine relativen Links und taugt so auch ausserhalb von GitHub.
- `tests/setup_sh_roundtrip.sh`: installiert und deinstalliert mit `setup.sh` in einem temporären Ordner; Aufruf mit `bash`.

Die Tests laufen auch in der CI bei jedem Push, unter Windows und Linux (`.github/workflows/tests.yml`).

## Aufbau des Codes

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

Alles liegt unter `src/printlabel/`. `printer/protocol/` enthält den Code, der von den ursprünglichen Gists abgeleitet ist. Er
bleibt beisammen, damit er sich als Ganzes ersetzen lässt.

## PowerShell-Wrapper: print-label.ps1

`print-label.ps1` ist ein Windows-PowerShell-Skript, das `printlabel` um die automatische Suche nach dem Bluetooth-COM-Port und farbige Konsolenausgabe ergänzt. Schriftsuche, Darstellung, Vorschauen, Statusabfragen und Kopien übernimmt `printlabel`; ein über den Wrapper gedrucktes Etikett ist deshalb identisch mit einem, das die Kommandozeile druckt.

Er deckt nur den Weg über Bluetooth/seriell ab: Er bietet die unten aufgeführten Schalter und reicht sonst nichts weiter. **Netzwerkdruck (`--host`), `--model` und die breiteren Bänder gibt es also nur auf der Kommandozeile.** `-TapeWidth` akzeptiert die Breiten des PT-P300BT: 4, 6, 9 und 12 mm. Für einen PT-P950NW rufst du `printlabel` (oder `print-label.sh`) direkt auf.

### Schnellstart

```powershell
.\print-label.ps1 "Hello World"                    # ein Etikett drucken
.\print-label.ps1 "Hello World" -Preview           # Vorschau ohne Druck
.\print-label.ps1 "Hello World" -Font "Arial Bold" # Schrift über ihren verständlichen Namen wählen
.\print-label.ps1 "Hello World" -FontScale 80      # grösserer Text (Standard: 50%)
.\print-label.ps1 "Hello World" -Copies 3          # 3 einzelne Etiketten drucken
.\print-label.ps1 "KEY" -X 3                       # ein Etikett: "KEY KEY KEY"
.\print-label.ps1 "Hello World" -Feed              # drucken und Band ausgeben
.\print-label.ps1 -Feed                            # nur Band ausgeben
.\print-label.ps1 "Rack A" -QR "https://intra/a"   # QR-Code vor den Text setzen
.\print-label.ps1 "sw1" -Barcode "AB-1234"         # Code-128-Strichcode vor den Text setzen
.\print-label.ps1 "Clone tape" -TapeWidth 12 -ThirdPartyTape   # Kassette ohne Kennwiderstand
.\print-label.ps1 -Status                          # Drucker und Kassette abfragen
.\print-label.ps1 -Gui                             # grafische Oberfläche starten
.\print-label.ps1 -Pair                            # Kopplung erklären, Bluetooth-Einstellungen öffnen
.\print-label.ps1 -Version                         # Skriptversion anzeigen
```

### Wichtigste Funktionen

| Funktion | Einzelheiten |
|---|---|
| Automatischer COM-Port | Findet den seriellen Bluetooth-Port des PT-P300BT automatisch (auch in `printlabel` selbst eingebaut, über den Abgleich der MAC-Adresse in der Registry) |
| Schriftnamen | Verständliche Namen wie `"Calibri Bold"`, `"Arial Narrow"`, `"Impact"` |
| Emoji | Emoji werden in jeder Schrift automatisch dargestellt (**Windows-Taste + .** öffnet die Emoji-Auswahl) |
| `-X <n>` | Wiederholt den Text N-mal auf einem Etikett, ideal zum Schneiden von Streifen |
| `-Copies <n>` | Druckt N einzelne Etiketten über eine einzige Druckerverbindung |
| `-QR <text>` | Setzt einen QR-Code vor den Etikettentext |
| `-Barcode <text>` | Setzt einen Code-128-Strichcode vor den Etikettentext (nach dem QR-Code, falls vorhanden) |
| `-Preview` | Erzeugt und öffnet eine PNG-Vorschau, ohne sich mit dem Drucker zu verbinden |
| `-PreviewFonts` | Zeigt alle eingebauten Schriften zum Vergleich nebeneinander |
| `-Status` | Zeigt Bandbreite (grün hervorgehoben), Bandart und Druckerfehler |
| `-Align left\|center\|right` | Richtet die Zeilen eines mehrzeiligen Textes aneinander aus (Standard: left) |
| `-TapeWidth <mm>` / `-ThirdPartyTape` | Gibt die Breite einer Kassette an, die der Drucker nicht erkennt, und druckt trotzdem (4/6/9/12 mm) |

### Emoji verwenden

Die Schrift Noto Emoji wird mit dem Programm geliefert; Emoji im Text funktionieren also ohne Einrichtung. Mit der
Windows-Taste + . fügst du eines ein.

```powershell
.\print-label.ps1 "Kaffee ☕ Raum 3" -Font "Calibri Bold" -Preview
.\print-label.ps1 "Achtung ⚡" -Preview
```

## Grafische Oberfläche: printlabel-gui

Die Bildschirmfotos stehen [oben auf dieser Seite](#vom-computer-aus-auf-brother-p-touch-etikettendruckern-drucken).

Das Fenster ist auf Englisch. *More → Language* stellt es sofort auf Deutsch um, wie in den Bildern oben, und die Wahl bleibt
gespeichert (`"language"` in der Konfigurationsdatei; die Umgebungsvariable `PRINTLABEL_LANG=en` oder `de` hat Vorrang).
Meldungen des Befehls `printlabel` im Protokoll bleiben englisch. Die Namen der Bedienelemente stehen in diesem Dokument
auf Englisch, so wie das Fenster sie ohne Umstellung zeigt.

Eine einfache Oberfläche mit Tkinter (ohne zusätzliche Abhängigkeiten: Tkinter wird mit Python geliefert; unter Debian/Ubuntu installierst du `python3-tk`). Du kannst sie auf jede dieser Arten starten:

```
printlabel-gui                  # direkt
print-label-gui.cmd             # Windows: Doppelklick, ohne Konsolenfenster
./print-label-gui.sh            # Linux / WSL / macOS / Git Bash
.\print-label.ps1 -Gui          # über den PowerShell-Wrapper
./print-label.sh --gui          # über den Shell-Wrapper
```

Von oben nach unten zeigt das Fenster den Druckerstatus, die Live-Vorschau, den Etikettentext mit den Feldern für QR-Code, Strichcode und Bild, die Einstellungen unter **Style** und den Abschnitt **Connection**. Kopien, Wiederholung und Vorschub liegen in der untersten Reihe neben *More*, *History…*, *Save PNG…* und der hervorgehobenen Schaltfläche *Print*; die Statuszeile darunter wiederholt die neueste Meldung. Die Vorschau hat eine feste Höhe, damit sich beim Tippen nichts verschiebt, und das Fenster lässt sich nicht kleiner machen, als seine Bedienelemente es brauchen. Auf einem niedrigen Bildschirm schrumpfen Protokoll und Vorschau, damit alles Platz hat. Der Abschnitt **Connection** ist einklappbar. Eingeklappt zeigt er eine einzeilige Zusammenfassung wie `PT-P300BT · COM3` oder `PT-P950NW · 192.168.1.50:9100`, und er merkt sich, ob du ihn offen gelassen hast.

- **Statusleiste**: die Anzeigen *Printer*, *Tape* und *Power*, jede als farbige Form mit Text (grüner Punkt = bereit, oranges Dreieck = Warnung, rotes Kreuz = Fehler, grauer Ring = noch nicht geprüft). Die Anzeige *Printer* **blinkt, solange der Drucker einen Fehler meldet**, wie die blinkende Status-LED am Gerät, und ihr Tooltip erklärt die Ursache. Die Daten kommen von `printlabel --status --json`. Drück *Check printer* (oder `Ctrl+R`); die Leiste aktualisiert sich auch nach jedem Druck oder Vorschub automatisch, fragt aber nie von sich aus regelmässig ab
- **Live-Vorschau**, erzeugt auf demselben Weg wie der Druck: Was du siehst, stimmt Pixel für Pixel mit dem gedruckten Etikett überein; die Beschriftung zeigt Länge, Druckzeit, Modell, Bandbreite, ermittelte Schriftgrösse und den Zoomfaktor der Vorschau
- **Model** im Abschnitt *Style* (PT-P300BT / PT-P950NW und die Modelle aus der Konfigurationsdatei): wechselt die angebotenen Bandbreiten (beim PT-P950NW bis 36 mm), die Geometrie der Vorschau, den Fenstertitel und die vorgegebene Verbindungsart
- Abschnitt **Connection** (einklappbar): entweder ein serieller oder Bluetooth-Port (Auswahlliste der gefundenen Ports, *Rescan* oder `auto`) **oder** Netzwerkdruck mit der **IP-Adresse** und dem TCP-Port des Druckers
- Kontrollkästchen **Third-party tape**: druckt mit der gewählten Bandbreite, obwohl der Drucker «media not loaded» meldet. Standardmässig aus, denn ein leeres Kassettenfach meldet genau dasselbe
- Schriftauswahl mit den verständlichen Namen (`Calibri Bold`, `Impact`, …) oder einer beliebigen Schriftdatei über *Browse…*, Schieberegler für die Schriftgrösse, Kopien, Wiederholung auf einem Etikett, ein Feld für den QR-Code und ein Feld *Barcode* (Code 128)
- *Print*, *Save PNG…* und, unter *More*, *Feed tape* und *Printer status* führen `printlabel` in einem Hintergrund-Thread mit Zeitlimit aus; während ein Auftrag läuft, erscheinen in der Statuszeile ein Fortschrittsbalken und die Schaltfläche *Cancel*
- Das **Protokoll** ist eingeklappt. Der Schalter *Log* unten rechts zeigt es an, und bei einer Warnung oder einem Fehler klappt es von selbst auf. Es lässt die Aufrufhilfe von argparse weg und färbt Fehler und Warnungen ein
- *History…* öffnet den Druckverlauf; ein Doppelklick auf einen Eintrag lädt Text und Einstellungen zurück ins Formular
- **Menüleiste**: *File* (drucken, speichern, Bild einfügen, Verlauf, beenden), *Printer* (prüfen, Vorschub, Ports neu suchen, unter Windows koppeln, abbrechen), *View* (helles/dunkles Design, Protokoll leeren), *Help* (Textformatierung, Tastenkürzel)
- **Dunkles Design** über *View → Dark theme*, das bis zum nächsten Start erhalten bleibt; das helle Design behält das gewohnte Aussehen der Plattform
- **Zusätze fürs Etikett**: drei Knöpfe, die den Text links, zentriert oder rechts ausrichten, *Fixed length (mm)* und ein Feld *Image*, das ein Bild vor den Text setzt; dazu `Ctrl+B`, um den markierten Text in `**bold**` einzuschliessen. Ein Bild, ein QR-Code oder ein Strichcode allein reicht zum Drucken; das Textfeld darf leer bleiben
- **Verlauf** mit Filterfeld, Löschen mit Delete (mit Rückfrage) und Laden mit Enter; beim Laden eines Eintrags kommen neben dem Text auch die Einstellungen für Drittanbieterband, Ausrichtung, feste Länge und Bild zurück
- Die Vorschau entsteht in einem Hintergrund-Thread, das Tippen blockiert das Fenster also nie
- Tastatur: `Ctrl+P` (oder `Ctrl+Enter`) drucken, `Ctrl+S` speichern, `Ctrl+R` Drucker prüfen, `Ctrl+B` fett, `Ctrl+H` Verlauf, `Esc` abbrechen
- Schrift, Skalierung, Modell, Bandbreite, Port, Host, TCP-Port, Kopien, Wiederholung, Vorschub und die Einstellung für Drittanbieterbänder werden beim Start aus der gemeinsamen Konfigurationsdatei geladen und beim Schliessen gespeichert

## Shell-Wrapper: print-label.sh (Linux, WSL, macOS, Git Bash)

`print-label.sh` ist das plattformübergreifende Gegenstück zu `print-label.ps1`: ein schlanker Bash-Wrapper, der dieselben praktischen Standardwerte setzt (calibri, 50 % Schriftgrösse, kein Vorschub, damit Etiketten aneinander anschliessen) und alles andere `printlabel` überlässt. Er läuft unter Linux, WSL, macOS und Git Bash unter Windows.

```bash
./print-label.sh "Hello World"                    # drucken (findet den Port automatisch)
./print-label.sh "Hello World" --preview          # Vorschau ohne Druck
./print-label.sh "Hello World" -f "Arial Bold"    # verständliche Schriftnamen
./print-label.sh "Hello World" -s 80              # Schriftgrösse in % (Standard: 50)
./print-label.sh "Hello World" -c 3               # 3 Kopien drucken
./print-label.sh "KEY" -x 3                       # ein Etikett: "KEY KEY KEY"
./print-label.sh "Rack A" --qr "https://…"        # QR-Code vor dem Text
./print-label.sh "sw1" --barcode "AB-1234"        # Code-128-Strichcode vor dem Text
./print-label.sh -p /dev/rfcomm0 "text"           # serieller Port ausdrücklich angegeben
./print-label.sh --feed                           # nur Band ausgeben
./print-label.sh --status                         # Status von Drucker und Kassette
./print-label.sh --version                        # Version anzeigen
```

Optionen, die er nicht kennt (z. B. `--save`, `--tape-width`, `--host`), reicht er unverändert an `printlabel` weiter. Damit funktioniert auch der Netzwerkdruck auf dem PT-P950NW: `./print-label.sh "Office" --host 192.168.1.50 --tape-width 24`.

## Kopplung über Bluetooth unter Windows

Das Fenster hilft dabei: Solange kein Drucker gekoppelt ist, meldet es das und zeigt neben *Check printer* den Knopf
*Pair printer…* (auch im Menü *Printer*). Er führt die Schritte auf, öffnet die Bluetooth-Einstellungen von Windows und
meldet den seriellen Port, sobald Windows ihn angelegt hat.

Ohne das Fenster:

1. Schalte den Drucker ein und halte seine Bluetooth-Taste, bis die Bluetooth-LED blinkt.
2. Öffne *Settings > Bluetooth & devices*, wähle *Add device* und dann *Bluetooth*.
3. Wähle den Drucker aus. Er erscheint als `PT-P300BT`, gefolgt von Ziffern.
4. Warte, bis Windows den seriellen Port angelegt hat, und prüfe mit `printlabel --status`.

`printlabel --pair` gibt diese Schritte aus, und `.\print-label.ps1 -Pair` öffnet zusätzlich die Bluetooth-Einstellungen.
`printlabel` findet den Port selbst über die Bluetooth-Adresse des Druckers; du musst ihn also nicht angeben.

Ist der Drucker gekoppelt, aber es erscheint kein Port, legst du ihn von Hand an: Öffne *More Bluetooth settings*, wechsle zur
Registerkarte *COM Ports*, klick auf *Add...*, wähle *Outgoing* und dann *Browse...*, wähle den Drucker aus, behalte den
Dienst *Serial* bei und schliess beide Dialoge mit *OK*.

### Windows zeigt den Drucker als getrennt an

Nach der Kopplung trennt Windows die Verbindung oft gleich wieder und führt den Drucker als «Driver unavailable» auf. Das ist
harmlos: Der serielle Port funktioniert trotzdem, und der Drucker verbindet sich, wenn `printlabel` ihn öffnet. Dasselbe
Verhalten beschreibt das Projekt [pytouch-cube](https://github.com/piksel/pytouch-cube) für diesen Drucker.

## Verwendung unter WSL

Nur WSL 1 erreicht serielle Ports; WSL 2 [unterstützt sie nicht](https://learn.microsoft.com/windows/wsl/compare-versions).
Drucke unter WSL 2 stattdessen mit der Windows-Version oder über das Netzwerk.

Für WSL 1 koppelst du den Drucker wie oben beschrieben in Windows und notierst seinen ausgehenden COM-Port. Er erscheint als
serielles Gerät, dessen Nummer der des Ports entspricht; aus `COM5` wird `/dev/ttyS5`:

```bash
printlabel /dev/ttyS5 FONT_NAME TEXT_TO_PRINT
```

## Kopplung über Bluetooth unter Linux

Kopple den Drucker in den Bluetooth-Einstellungen der Desktopumgebung (für Ubuntu siehe die
[Hilfeseite zu Bluetooth](https://help.ubuntu.com/stable/ubuntu-help/bluetooth-connect-device.html.en)) oder mit
`bluetoothctl`, das auch seine Adresse anzeigt. Binde dann ein serielles Gerät an diese Adresse und drucke darüber:

```bash
sudo rfcomm bind 0 AA:BB:CC:DD:EE:FF
printlabel /dev/rfcomm0 FONT_NAME TEXT_TO_PRINT
```

## PT-P950NW unter Linux über das Netzwerk

Wenn der Drucker im Netzwerk erreichbar ist, druckst du direkt auf seinen TCP-Socket:

```bash
printlabel --host 192.168.1.50 "arial.ttf" "Office"
labelmaker --host 192.168.1.50 -i label.png
```

## Ausführbare Datei erstellen

Mit [PyInstaller](https://pyinstaller.org/en/stable/) entstehen zwei Windows-Builds: ein Kommandozeilenprogramm in einer
einzigen Datei und das [Installationsprogramm](#windows-installationsprogramm) mit dem Fenster.

`printlabel.spec` beschreibt den Konsolen-Build in einer einzigen Datei. Aus einem Checkout:

```
pip install pyinstaller ".[all]"
python -m PyInstaller --noconfirm printlabel.spec
```

Das schreibt `dist\printlabel.exe`. Die Datei enthält die Emoji-Schrift und braucht auf dem Zielrechner kein Python. Für
Releases erledigt das der
[Build-Workflow](https://github.com/PhilippCHBE/brother-printlabel/blob/main/.github/workflows/build.yml), wenn ein `v*`-Tag
gepusht wird. Er hängt die ausführbare Datei, einzeln und als ZIP, sowie das Installationsprogramm an das GitHub-Release an.
Von Hand gestartet, erstellt der Workflow dieselben Dateien ohne Release.

Für das Installationsprogramm brauchst du zusätzlich [Inno Setup](https://jrsoftware.org/isinfo.php) 6:

```
python -m PyInstaller --noconfirm printlabel-app.spec
ISCC /DAppVersion=2.0.0 installer\printlabel.iss
```

Der erste Befehl schreibt den Ordner `dist\printlabel-app` mit `printlabel.exe` und `printlabel-gui.exe`, die sich ihre
Bibliotheken teilen; der zweite packt ihn in `dist\printlabel-setup-2.0.0.exe`. Das Fenster dieses Builds führt seine
Druckaufträge über die `printlabel.exe` daneben aus.

## Hinweise

- **Druckköpfe.** Der PT-P300BT hat 128 Pins, der PT-P950NW 560. Weil das Programm das Modell vor dem Erzeugen des Etiketts aus
  dem Status des Druckers liest, passt das Raster immer zum Kopf des angeschlossenen Druckers.
- **Auflösung und Geschwindigkeit.** Der PT-P300BT druckt mit 180 dpi und bewegt das Band mit etwa 20 mm pro Sekunde. Entlang
  des Bandes rechnet das Programm mit 0,149 mm pro Punkt statt mit den nominellen 0,141 mm, weil das der gemessenen Länge
  gedruckter Etiketten entspricht; die gemeldete Länge und Zeit sind Schätzungen, die auf wenige Prozent genau sind.
- **Druckbare Höhe.** Auf 12-mm-Band druckt der PT-P300BT 64 Punkte, etwa 9 mm; der Rest der Bandbreite bleibt leer.
  `--write-config` schreibt die Höhen für alle Bandbreiten in die Konfigurationsdatei.
- **Band pro Etikett.** Neben dem bedruckten Teil braucht jedes Etikett etwa 26 mm zusätzliches Band: rund 25 mm, die der
  Drucker vor dem Druckbeginn vorschiebt, und etwa 1 mm danach. Das Programm rechnet das in die gemeldete Länge ein.
- **Maximale Länge.** Ein Etikett darf einschliesslich dieses Zuschlags höchstens 49,9 cm Band brauchen. Ein erzeugtes Etikett,
  das länger würde, wird abgelehnt, bevor der Auftrag gesendet wird; mit `-i` angegebene Bilder werden nicht geprüft.

## Geschichte

Dieses Projekt begann als Fork von [Ircama/PT-P300BT](https://github.com/Ircama/PT-P300BT), das den PT-P300BT vom Computer aus
ansteuerte: mit einem Python-Skript, das Text in Bilder in Bandgrösse umwandelte, und mit Druckercode aus öffentlichen Gists von
[Ircama](https://gist.github.com/Ircama/bd53c77c98ecd3d7db340c0398b22d8a),
[dogtopus](https://gist.github.com/dogtopus/64ae743825e42f2bb8ec79cea7ad2057),
[stecman](https://gist.github.com/stecman/ee1fd9a8b1b6f0fdd170ee87ba2ddafd) und
[vsigler](https://gist.github.com/vsigler/98eafaf8cdf2374669e590328164f5fc).

Seither ist daraus ein installierbares Paket geworden, mit grafischer Oberfläche, Netzwerkdruck für den PT-P950NW,
konfigurierbaren Druckermodellen, Druckverlauf, QR-Codes und Strichcodes. Version 2.0.0 hat alle Teile, die noch aus dem Fork
stammten, durch neuen Code ersetzt; in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) steht, was woher abgeleitet ist.

## Weitere Quellen

Verwandte Open-Source-Projekte für Brother-P-touch-Drucker:
[pytouch-cube](https://github.com/piksel/pytouch-cube) von piksel,
[ptouch-770](https://github.com/probonopd/ptouch-770) von probonopd und
[labelmaker](https://github.com/kacpi2442/labelmaker) von kacpi2442.

## Dank

Der Code für das Druckerprotokoll baut auf Gists von
[stecman](https://gist.github.com/stecman/ee1fd9a8b1b6f0fdd170ee87ba2ddafd) und
[dogtopus](https://gist.github.com/dogtopus/64ae743825e42f2bb8ec79cea7ad2057) auf, die ihre Arbeit gemeinfrei veröffentlicht
haben. Dieses Programm ist aus [Ircama/PT-P300BT](https://github.com/Ircama/PT-P300BT) hervorgegangen; mehrere Funktionen
folgen Ideen aus jenem Projekt und von seinen Mitwirkenden. Einzelheiten stehen in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Lizenz

Copyright (c) 2026 PhilippCHBE

Lizenziert unter der EUPL, der Open-Source-Lizenz der Europäischen Union (European Union Public Licence), ausschliesslich in
Version 1.2 (EUPL-1.2); siehe [LICENSE](LICENSE). Kurz gesagt: Du darfst das Programm verwenden, ändern und weitergeben. Eine
geänderte Version, die du weitergibst, bleibt unter der EUPL oder einer der Lizenzen, die sie als kompatibel nennt, und zwar
mit ihrem Quellcode. Die mitgelieferte Schrift Noto Emoji steht unter der SIL Open Font License 1.1, und die Herkunft der
übrigen Teile ist in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) beschrieben.

Dieses Projekt steht in keiner Verbindung zu Brother Industries, Ltd. und wird von dieser Firma nicht unterstützt. Brother und
P-touch sind Marken ihres Inhabers.
