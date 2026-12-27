"""German texts of the window, keyed by the English text (see i18n.py).

Swiss spelling: "ss" throughout, guillemets for quotes. Names of products,
formats and options stay as they are (Bluetooth, QR, PNG, Code 128), and so
do the messages the printlabel command line program writes: where a text
quotes one of those («media not loaded»), it quotes it in English.

A text that names a control (the «Fremdband» box, «Drucker prüfen») has to
use the German label of that control.
"""

TRANSLATIONS = {
    # ── Window, status strip ──────────────────────────────────────────────
    "{model} Label Printer": "{model} Etikettendrucker",
    "Printer": "Drucker",
    "Tape": "Band",
    "Power": "Strom",
    "Check printer": "Drucker prüfen",
    "checking…": "wird geprüft…",
    "unreadable reply": "Antwort nicht lesbar",
    "offline": "offline",
    "unknown": "unbekannt",
    "not ready": "nicht bereit",
    "{model} ready": "{model} bereit",
    "No errors reported; the printer's status LED is steady.":
        "Keine Fehler gemeldet; die Status-LED des Druckers leuchtet dauernd.",
    "printing anyway": "es wird trotzdem gedruckt",
    "tick “Third-party tape” to print anyway":
        "für den Druck «Fremdband» ankreuzen",
    "The printer's LED blinks red because it cannot identify the cassette\n"
    "(“media not loaded” / “replace media”). Third-party tapes lack the ID\n"
    "resistor that Brother cassettes carry, so this blinking continues for as\n"
    "long as such a tape is loaded — printing still works with “Third-party\n"
    "tape” ticked. Only a genuine Brother cassette clears it.":
        "Die LED des Druckers blinkt rot, weil er die Kassette nicht erkennt\n"
        "(«media not loaded» / «replace media»). Fremdbändern fehlt der\n"
        "Kennwiderstand der Brother-Kassetten; die LED blinkt deshalb, solange\n"
        "ein solches Band eingelegt ist. Mit angekreuztem «Fremdband» lässt\n"
        "sich trotzdem drucken. Erst eine Originalkassette von Brother beendet\n"
        "das Blinken.",
    "The printer's LED blinks red while this fault is present.\n"
    "Fix it on the device, then press “Check printer”.":
        "Die LED des Druckers blinkt rot, solange dieser Fehler besteht.\n"
        "Am Gerät beheben, dann «Drucker prüfen» wählen.",
    "{foreground} on {background}": "{foreground} auf {background}",
    "{width} mm selected": "{width} mm gewählt",
    "not identified — using {width} mm":
        "nicht erkannt — es gelten {width} mm",
    "The printer reports no cassette, so the width selected above is used.\n"
    "Measure the tape if the label comes out the wrong size.":
        "Der Drucker meldet keine Kassette, deshalb gilt die oben gewählte\n"
        "Breite. Band nachmessen, falls das Etikett die falsche Grösse hat.",
    "not identified (third-party tape?)": "nicht erkannt (Fremdband?)",
    "Either the cassette bay is empty, or the tape has no Brother ID resistor.":
        "Entweder ist das Kassettenfach leer, oder dem Band fehlt der\n"
        "Kennwiderstand von Brother.",
    "AC": "Netzteil",
    "Battery full": "Batterie voll",
    "Battery half": "Batterie halb voll",
    "Battery low": "Batterie schwach",
    "Battery critical": "Batterie fast leer",
    "Reported by the printer. On the PT-P300BT this byte is documented as reserved\n"
    "and has read 0x00 (“Battery full”) in every sample, so treat it as advisory.":
        "Vom Drucker gemeldet. Beim PT-P300BT gilt dieses Byte laut Dokumentation\n"
        "als reserviert und war bisher immer 0x00 («Batterie voll»); die Angabe\n"
        "ist deshalb nur ein Hinweis.",

    # ── Preview ───────────────────────────────────────────────────────────
    "(enter label text)": "(Etikettentext eingeben)",
    "(preview unavailable)": "(keine Vorschau möglich)",
    "{colour} tape": "Band {colour}",
    "{zoom}× zoom": "Zoom {zoom}×",
    "{percent} zoom": "Zoom {percent}",
    "font {n} px": "Schrift {n} px",
    "Render failed.": "Das Etikett liess sich nicht aufbereiten.",

    # ── Form ──────────────────────────────────────────────────────────────
    "Label text": "Etikettentext",
    "**bold** (Ctrl+B)  ·  Enter = new line  ·  emoji supported":
        "**fett** (Ctrl+B)  ·  Enter = neue Zeile  ·  Emojis möglich",
    "QR code": "QR-Code",
    "Barcode (Code 128)": "Strichcode (Code 128)",
    "Image": "Bild",
    "Browse…": "Durchsuchen…",
    "Code 128 barcode, placed after the QR code and before\n"
    "the text. ASCII letters, digits, spaces and punctuation;\n"
    "repeat the value as label text to make it readable.":
        "Strichcode nach Code 128; er steht nach dem QR-Code und vor\n"
        "dem Text. ASCII-Buchstaben, Ziffern, Leerzeichen und Satzzeichen.\n"
        "Soll der Wert lesbar sein, ihn zusätzlich als Etikettentext eingeben.",
    "Image to place before the text": "Bild, das vor dem Text stehen soll",
    "Images": "Bilder",
    "All files": "Alle Dateien",
    "Choose a font file": "Schriftdatei wählen",
    "Fonts": "Schriften",

    # ── Style card ────────────────────────────────────────────────────────
    "Style": "Darstellung",
    "Font": "Schrift",
    "Size {n} %": "Grösse {n} %",
    "Model": "Modell",
    "Tape (mm)": "Band (mm)",
    "Fixed length (mm)": "Feste Länge (mm)",
    "Align left": "Linksbündig",
    "Center": "Zentriert",
    "Align right": "Rechtsbündig",
    "Third-party tape": "Fremdband",
    "Printer model. Sets the tape widths on offer, the\n"
    "preview geometry and the default connection type.":
        "Druckermodell. Es bestimmt die wählbaren Bandbreiten, die Masse\n"
        "der Vorschau und die vorgeschlagene Verbindungsart.",
    "Pad the label to exactly this length in mm.\n"
    "Leave empty to size it to the text.":
        "Das Etikett auf genau diese Länge in mm auffüllen.\n"
        "Leer lassen, damit sich die Länge nach dem Text richtet.",
    "Print with the tape width selected here even though the\n"
    "printer reports “media not loaded”. Clone cassettes lack\n"
    "Brother's ID resistor — but so does an empty cassette bay,\n"
    "so this stays off by default.":
        "Mit der hier gewählten Bandbreite drucken, obwohl der Drucker\n"
        "«media not loaded» meldet. Nachbaukassetten fehlt der\n"
        "Kennwiderstand von Brother, einem leeren Kassettenfach aber\n"
        "auch; deshalb ist das Feld anfangs nicht angekreuzt.",

    # ── Connection ────────────────────────────────────────────────────────
    "Connection": "Verbindung",
    "Serial / Bluetooth": "Seriell / Bluetooth",
    "Rescan": "Neu suchen",
    "Network (TCP)": "Netzwerk (TCP)",
    "port": "Port",
    "IP address or hostname of the printer, e.g. 192.168.1.50":
        "IP-Adresse oder Hostname des Druckers, z. B. 192.168.1.50",
    "no IP address": "keine IP-Adresse",
    "none": "keine",
    "Serial ports: {ports}": "Serielle Ports: {ports}",
    "Could not list serial ports: {error}":
        "Die seriellen Ports liessen sich nicht auflisten: {error}",

    # ── Actions ───────────────────────────────────────────────────────────
    "Copies": "Exemplare",
    "Number of separate labels to print.":
        "Anzahl einzelner Etiketten, die gedruckt werden.",
    "Repeat": "Wiederholen",
    "Tile the text this many times on one single label.":
        "Den Text so oft nebeneinander auf ein einziges Etikett setzen.",
    "Feed after print": "Nach Druck vorschieben",
    "Eject the label after printing, so it can be cut off.":
        "Das Etikett nach dem Druck herausschieben, damit es sich\n"
        "abschneiden lässt.",
    "Print": "Drucken",
    "Save PNG…": "Als PNG speichern…",
    "History…": "Verlauf…",
    "Earlier labels, to print again or edit (Ctrl+H).":
        "Frühere Etiketten, um sie erneut zu drucken oder zu ändern (Ctrl+H).",
    "More ▾": "Mehr ▾",
    "Feed tape": "Band vorschieben",
    "Printer status": "Druckerstatus",
    "Language": "Sprache",
    "Busy — change the language once the current operation has finished.":
        "Beschäftigt — die Sprache lässt sich ändern, sobald der laufende "
        "Vorgang beendet ist.",

    # ── Status line and log ───────────────────────────────────────────────
    "Log": "Protokoll",
    "Cancel": "Abbrechen",
    "Cancelling…": "Wird abgebrochen…",
    "Could not cancel: {error}": "Abbrechen nicht möglich: {error}",
    "Busy — wait for the current operation to finish.":
        "Beschäftigt — bitte warten, bis der laufende Vorgang beendet ist.",
    "done": "fertig",
    "FAILED (exit {code})": "FEHLGESCHLAGEN (Exit-Code {code})",
    "(no output)": "(keine Ausgabe)",
    "✓ {title} — done": "✓ {title} — fertig",
    "✗ {title} failed": "✗ {title} fehlgeschlagen",
    "Timed out after {timeout} s — job aborted.":
        "Nach {timeout} s keine Antwort — Auftrag abgebrochen.",
    "Could not run printlabel.py: {error}":
        "printlabel.py liess sich nicht starten: {error}",
    "Config problem — using defaults: {error}":
        "Problem mit der Konfiguration — es gelten die Standardwerte: {error}",
    'Invalid "printers" section: {error}':
        "Abschnitt «printers» ungültig: {error}",

    # ── Jobs ──────────────────────────────────────────────────────────────
    "Checking printer": "Drucker wird geprüft",
    "Status check failed (exit {code}):":
        "Statusabfrage fehlgeschlagen (Exit-Code {code}):",
    "no reason given": "kein Grund angegeben",
    "Printer offline: {reason}": "Drucker offline: {reason}",
    "The printer cannot identify the cassette. If this is a third-party tape, "
    "tick “Third-party tape”, select the real width, and print again.":
        "Der Drucker erkennt die Kassette nicht. Ist es ein Fremdband: "
        "«Fremdband» ankreuzen, die tatsächliche Breite wählen und erneut "
        "drucken.",
    "Enter the printer's IP address first.":
        "Zuerst die IP-Adresse des Druckers eingeben.",
    "Nothing to print — enter label text first.":
        "Nichts zu drucken — zuerst einen Etikettentext eingeben.",
    "Printing ({n} copies)": "Druck ({n} Exemplare)",
    "Printing (1 copy)": "Druck (1 Exemplar)",
    "Feeding tape": "Band wird vorgeschoben",
    "Nothing to save — enter label text first.":
        "Nichts zu speichern — zuerst einen Etikettentext eingeben.",
    "PNG image": "PNG-Bild",
    "Nothing saved — {reason}": "Nichts gespeichert — {reason}",
    "Could not save {path}: {error}":
        "{path} liess sich nicht speichern: {error}",
    "Saved {path}  ({info})": "Gespeichert: {path}  ({info})",

    # ── Menu bar ──────────────────────────────────────────────────────────
    "File": "Datei",
    "Insert image…": "Bild einfügen…",
    "Quit": "Beenden",
    "Rescan serial ports": "Serielle Ports neu suchen",
    "Pair printer…": "Drucker koppeln…",
    "Cancel running job": "Laufenden Auftrag abbrechen",
    "View": "Ansicht",
    "Light theme": "Helles Design",
    "Dark theme": "Dunkles Design",
    "Clear log": "Protokoll leeren",
    "Help": "Hilfe",
    "Label text formatting": "Formatierung des Etikettentexts",
    "Keyboard shortcuts": "Tastenkürzel",
    "Label text: **bold** marks bold · Enter starts a new line · emoji are "
    "rendered from NotoEmoji · the QR field adds a code before the text · "
    "Repeat tiles the text on one label, Copies prints separate labels.":
        "Etikettentext: **fett** setzt Text fett · Enter beginnt eine neue "
        "Zeile · Emojis stammen aus der Schrift NotoEmoji · das Feld QR-Code "
        "setzt einen Code vor den Text · «Wiederholen» setzt den Text mehrmals "
        "auf ein Etikett, «Exemplare» druckt einzelne Etiketten.",
    "Shortcuts: Ctrl+P or Ctrl+Enter print · Ctrl+S save PNG · Ctrl+R check "
    "printer · Ctrl+B wrap selection in **bold** · Ctrl+H history · Esc cancel.":
        "Tastenkürzel: Ctrl+P oder Ctrl+Enter drucken · Ctrl+S als PNG "
        "speichern · Ctrl+R Drucker prüfen · Ctrl+B Auswahl mit **fett** "
        "auszeichnen · Ctrl+H Verlauf · Esc abbrechen.",

    # ── Pairing ───────────────────────────────────────────────────────────
    "No Bluetooth printer is paired with this PC. “Pair printer…” shows how.":
        "Mit diesem PC ist kein Bluetooth-Drucker gekoppelt. «Drucker "
        "koppeln…» zeigt, wie es geht.",
    "The printer is paired, but Windows has no serial port for it. “Pair "
    "printer…” shows how to add one.":
        "Der Drucker ist gekoppelt, aber Windows hat keinen seriellen Port "
        "dafür. «Drucker koppeln…» zeigt, wie du einen hinzufügst.",
    "Pair printer": "Drucker koppeln",
    "Switch the printer on and hold its Bluetooth button until the Bluetooth "
    "LED blinks.":
        "Schalte den Drucker ein und halte seine Bluetooth-Taste gedrückt, "
        "bis die Bluetooth-LED blinkt.",
    "Open the Bluetooth settings and choose “Add device”, then “Bluetooth”.":
        "Öffne die Bluetooth-Einstellungen und wähle «Gerät hinzufügen», "
        "dann «Bluetooth».",
    "Pick the printer. It is listed as PT-P300BT followed by digits.":
        "Wähle den Drucker aus. Er erscheint als PT-P300BT, gefolgt von Ziffern.",
    "Wait until this window reports the printer's serial port.":
        "Warte, bis dieses Fenster den seriellen Port des Druckers meldet.",
    "Open Bluetooth settings": "Bluetooth-Einstellungen öffnen",
    "The printer is paired and has the serial port {port}. Close this window "
    "and press “Check printer”.":
        "Der Drucker ist gekoppelt und hat den seriellen Port {port}. "
        "Schliesse dieses Fenster und klicke auf «Drucker prüfen».",
    "The printer is paired, but has no serial port yet. If none appears within "
    "a minute, add it by hand: More Bluetooth settings, COM Ports tab, Add, "
    "Outgoing, then pick the printer.":
        "Der Drucker ist gekoppelt, hat aber noch keinen seriellen Port. "
        "Erscheint innert einer Minute keiner, füge ihn von Hand hinzu: Weitere "
        "Bluetooth-Einstellungen, Registerkarte COM-Anschlüsse, Hinzufügen, "
        "Ausgehend, dann den Drucker auswählen.",
    "Waiting for the printer…": "Warte auf den Drucker…",
    "Could not open the Bluetooth settings: {error}":
        "Die Bluetooth-Einstellungen liessen sich nicht öffnen: {error}",

    # ── History ───────────────────────────────────────────────────────────
    "History is empty ({path}).": "Der Verlauf ist leer ({path}).",
    "Print history ({n} labels)": "Druckverlauf ({n} Etiketten)",
    "Filter:": "Filter:",
    "{shown} of {total}": "{shown} von {total}",
    "Loaded label from history.": "Etikett aus dem Verlauf geladen.",
    "Delete history entry": "Verlaufseintrag löschen",
    "Remove this entry from the history?":
        "Diesen Eintrag aus dem Verlauf entfernen?",
    "Removed one entry from the history.":
        "Ein Eintrag wurde aus dem Verlauf entfernt.",
    "Load": "Laden",
    "Delete": "Löschen",
    "Close": "Schliessen",
}

# Position of the keyboard mnemonic in a German menu label, where the first
# letter is already taken in the same menu. Keyed by the English text.
UNDERLINES = {
    "Printer": 1,  # Datei and Drucker share the menu bar
    "Pair printer…": 8,  # Drucker prüfen has the D
    "Quit": 1,     # Bild einfügen… and Beenden share the File menu
}
