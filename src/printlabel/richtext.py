"""Label text: escapes, **bold** markup, emoji segments, and drawing them."""
import re

# Characters that never start a segment on their own: they extend the
# preceding character's cluster (ZWJ, variation selectors, combining keycap).
EMOJI_JOINERS = {0x200D, 0xFE0E, 0xFE0F, 0x20E3}


def is_emoji(char):
    """Return True if char is an emoji / pictographic symbol."""
    cp = ord(char)
    return (
        0x1F000 <= cp <= 0x1FFFF or  # Pictographs, emoticons, transport, regional indicators (flags), etc.
        0x2300 <= cp <= 0x27BF or    # Misc technical, symbols, dingbats
        0x2B00 <= cp <= 0x2BFF or    # Misc symbols and arrows
        cp in (0x00A9, 0x00AE)       # © ®
    )


def split_text_emoji(text):
    """Split text into list of (segment, is_emoji_segment) tuples."""
    if not text:
        return []
    segments = []
    current = ""
    current_is_emoji = False
    for char in text:
        if current and ord(char) in EMOJI_JOINERS:
            current += char
            continue
        char_is_emoji = is_emoji(char)
        if not current:
            current, current_is_emoji = char, char_is_emoji
        elif char_is_emoji == current_is_emoji:
            current += char
        else:
            segments.append((current, current_is_emoji))
            current, current_is_emoji = char, char_is_emoji
    segments.append((current, current_is_emoji))
    return segments


ESCAPE_PATTERN = re.compile(r'\\(u[0-9A-Fa-f]{4}|U[0-9A-Fa-f]{8}|x[0-9A-Fa-f]{2}|[nrt0\\])')


ESCAPE_SHORTHAND = {'n': '\n', 'r': '\r', 't': '\t', '0': '\0', '\\': '\\'}


def decode_escapes(text):
    """Expand \\uXXXX / \\xNN / \\n-style escapes, leaving other characters
    untouched. Unlike codecs' unicode_escape this does not mangle non-ASCII
    input such as "äöü €"."""
    def replace(match):
        token = match.group(1)
        if token[0] in 'uUx':
            value = int(token[1:], 16)
            if value > 0x10FFFF or 0xD800 <= value <= 0xDFFF:
                raise ValueError(
                    f'escape "\\{token}" is not a valid Unicode code point')
            return chr(value)
        return ESCAPE_SHORTHAND[token]

    return ESCAPE_PATTERN.sub(replace, text)


def strip_style_markup(text):
    return text.replace("**", "")


def split_rich_text(text):
    if not text:
        return []
    segments = []
    bold = False
    parts = re.split(r"(\*\*)", text)
    for part in parts:
        if not part:
            continue
        if part == "**":
            bold = not bold
            continue
        for segment, seg_is_emoji in split_text_emoji(part):
            segments.append((segment, seg_is_emoji, bold))
    return segments


def get_segment_font(segment_is_emoji, segment_is_bold, font, bold_font, emoji_font):
    if segment_is_emoji and emoji_font is not None:
        return emoji_font
    if segment_is_bold and bold_font is not None:
        return bold_font
    return font


def get_mixed_width(text, font, bold_font=None, emoji_font=None):
    """Total pixel width of text rendered with regular, bold, and emoji fonts."""
    total = 0
    for segment, seg_is_emoji, seg_is_bold in split_rich_text(text):
        f = get_segment_font(seg_is_emoji, seg_is_bold, font, bold_font, emoji_font)
        total += f.getbbox(segment, anchor="lt")[2]
    return total


def draw_mixed_text(draw, pos, text, font, bold_font, emoji_font, fill,
                    anchor="lt", stroke_width=0, stroke_fill=None):
    """Draw text using regular, bold, and emoji fonts.

    Emoji glyphs are vertically centered against the main font's cap-height
    midpoint so mixed runs like '🍒Keyb' align naturally.
    """
    if emoji_font is None and bold_font is None and "**" not in text:
        draw.text(pos, text, font=font, fill=fill, anchor=anchor,
                  stroke_width=stroke_width, stroke_fill=stroke_fill)
        return
    x, y = pos

    # Reference midpoint: vertical centre of a capital letter in the main font
    ref_bbox = font.getbbox("Ag", anchor="lt")
    font_mid = (ref_bbox[1] + ref_bbox[3]) / 2

    for segment, seg_is_emoji, seg_is_bold in split_rich_text(text):
        f = get_segment_font(seg_is_emoji, seg_is_bold, font, bold_font, emoji_font)
        segment_stroke_width = stroke_width
        if seg_is_bold and bold_font is None and not seg_is_emoji:
            segment_stroke_width = max(stroke_width, 1)
        if seg_is_emoji:
            # Shift emoji so its vertical centre aligns with the main font midpoint
            # f, not emoji_font: without an emoji font the segment falls back
            # to the regular font, and emoji_font is then None.
            seg_bbox = f.getbbox(segment, anchor="lt")
            seg_mid = (seg_bbox[1] + seg_bbox[3]) / 2
            y_off = int(round(font_mid - seg_mid))
            draw.text((x, y + y_off), segment, font=f, fill=fill, anchor=anchor,
                      stroke_width=segment_stroke_width, stroke_fill=stroke_fill)
        else:
            draw.text((x, y), segment, font=f, fill=fill, anchor=anchor,
                      stroke_width=segment_stroke_width, stroke_fill=stroke_fill)
        x += f.getbbox(segment, anchor="lt")[2]


def split_lines(text):
    """The lines of a multiline label; a literal backslash-n also breaks."""
    return text.replace("\\n", "\n").split("\n")


def is_multiline(text):
    return "\n" in text or "\\n" in text


def line_pitch(font, spacing):
    """Height of one line ("Ag") and the distance from one line to the next."""
    top, bottom = font.getbbox("Ag", anchor="lt")[1::2]
    line_height = bottom - top
    return line_height, line_height * spacing


def measure_lines(lines, font, bold_font, emoji_font, spacing):
    """(width, height) of a block of lines.

    The height counts each line once plus the extra gap between neighbours,
    summed line by line so the float result is the same wherever it is used.
    """
    line_height, pitch = line_pitch(font, spacing)
    width = max((get_mixed_width(line, font, bold_font, emoji_font) for line in lines),
                default=0)
    height = 0
    for index in range(len(lines)):
        height += line_height
        if index < len(lines) - 1:
            height += pitch - line_height
    return width, int(round(height))


def draw_lines(draw, lines, pos, font, bold_font, emoji_font, spacing, fill,
               align="left", block=None, center_width=None, stroke_width=0, stroke_fill=None):
    """Draw lines top to bottom from pos; blank lines only advance.

    align "center" centres each line within center_width pixels; "right" ends
    each line at the right edge of block, the (x, width) of the widest line.
    Anything else starts every line at pos's x.
    """
    if not lines:
        return
    x, y = pos
    _, pitch = line_pitch(font, spacing)
    for line in lines:
        if line.strip():
            line_x = x
            if align == "center" and center_width is not None:
                line_x = (center_width - get_mixed_width(line, font, bold_font, emoji_font)) // 2
            elif align == "right" and block is not None:
                line_x = block[0] + block[1] - get_mixed_width(line, font, bold_font, emoji_font)
            draw_mixed_text(draw, (line_x, y), line, font, bold_font, emoji_font, fill,
                            anchor="lt", stroke_width=stroke_width, stroke_fill=stroke_fill)
        y += pitch

