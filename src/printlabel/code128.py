"""Code 128 barcodes for printlabel's --barcode option.

Covers what labels need: printable ASCII (code set B) with runs of digits
packed two per symbol (code set C). The result is a string of modules, "1" for
bar and "0" for space; printlabel turns each module into whole printer dots,
because the right module width depends on the printer's dot pitch.
"""

# Bar and space widths, in modules, of symbol values 0-105 and of Stop (106).
# A symbol is bar, space, bar, space, bar, space and spans 11 modules; Stop
# adds a closing two-module bar and spans 13.
PATTERNS = (
    "212222", "222122", "222221", "121223", "121322", "131222", "122213", "122312",
    "132212", "221213", "221312", "231212", "112232", "122132", "122231", "113222",
    "123122", "123221", "223211", "221132", "221231", "213212", "223112", "312131",
    "311222", "321122", "321221", "312212", "322112", "322211", "212123", "212321",
    "232121", "111323", "131123", "131321", "112313", "132113", "132311", "211313",
    "231113", "231311", "112133", "112331", "132131", "113123", "113321", "133121",
    "313121", "211331", "231131", "213113", "213311", "213131", "311123", "311321",
    "331121", "312113", "312311", "332111", "314111", "221411", "431111", "111224",
    "111422", "121124", "121421", "141122", "141221", "112214", "112412", "122114",
    "122411", "142112", "142211", "241211", "221114", "413111", "241112", "134111",
    "111242", "121142", "121241", "114212", "124112", "124211", "411212", "421112",
    "421211", "212141", "214121", "412121", "111143", "111341", "131141", "114113",
    "114311", "411113", "411311", "113141", "114131", "311141", "411131", "211412",
    "211214", "211232", "2331112",
)

CODE_C = 99   # switch to code set C
CODE_B = 100  # switch to code set B
START_B = 104
START_C = 105
STOP = 106

# Blank space a scanner needs on each side of the symbol, in modules.
QUIET_ZONE_MODULES = 10


def _digit_run(data, start):
    end = start
    while end < len(data) and "0" <= data[end] <= "9":
        end += 1
    return end - start


def symbol_values(data):
    """Symbol values for data: start, data symbols, check symbol, Stop.

    Digits switch to code set C when that makes the symbol shorter: four or
    more at the start or end of the data, six or more in between, and any pair
    when the data is nothing but digits.
    """
    if not data:
        raise ValueError("A barcode needs at least one character.")
    for position, char in enumerate(data, 1):
        if not " " <= char <= "~":
            raise ValueError(
                f"Code 128 can't encode {char!r} (character {position}). "
                "Use ASCII letters, digits, spaces and punctuation.")

    values = []
    code_set = None
    i = 0
    while i < len(data):
        run = _digit_run(data, i)
        if run == len(data):
            threshold = 2
        elif i == 0 or i + run == len(data):
            threshold = 4
        else:
            threshold = 6
        if run >= threshold:
            if run % 2 and code_set is not None:
                # An odd run after other characters: its first digit goes out
                # in code set B, so code set C can take the rest in pairs.
                values.append(ord(data[i]) - 32)
                i += 1
                run -= 1
            if code_set != "C":
                values.append(START_C if code_set is None else CODE_C)
                code_set = "C"
            for _ in range(run // 2):
                values.append(int(data[i:i + 2]))
                i += 2
        else:
            if code_set != "B":
                values.append(START_B if code_set is None else CODE_B)
                code_set = "B"
            values.append(ord(data[i]) - 32)
            i += 1

    check = sum(value * max(position, 1) for position, value in enumerate(values)) % 103
    return values + [check, STOP]


def modules(data):
    """data as Code 128 modules ("1" bar, "0" space), without quiet zones."""
    out = []
    for value in symbol_values(data):
        for index, width in enumerate(PATTERNS[value]):
            out.append(("1" if index % 2 == 0 else "0") * int(width))
    return "".join(out)
