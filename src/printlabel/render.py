"""Turning the parsed options into the label image."""
import tempfile
from pathlib import Path
from typing import NamedTuple

from PIL import Image, ImageDraw, ImageOps

from . import code128
from .fonts import load_font, load_optional_font, resolve_emoji_font_path, resolve_font_path
from .richtext import (
    decode_escapes,
    draw_lines,
    draw_mixed_text,
    get_mixed_width,
    is_multiline,
    measure_lines,
    split_lines,
    strip_style_markup,
)


def generate_qr_image(data, band_height):
    """Render data as a square QR code image sized to the printable height."""
    try:
        import qrcode
    except ModuleNotFoundError as e:
        raise ModuleNotFoundError(
            'The "qrcode" package is only required for --qr. '
            'Install it with: pip install qrcode'
        ) from e
    qr = qrcode.QRCode(border=1, error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert("L")
    return img.resize((band_height, band_height), Image.Resampling.NEAREST)


# Target width of one barcode module (the narrowest bar). Handheld scanners
# want about 0.25 mm or more; at 0.3 mm the PT-P300BT uses 2 dots per module
# and the PT-P950NW 4.
BARCODE_MODULE_MM = 0.3


def generate_barcode_image(data, geometry):
    """Render data as a Code 128 barcode as tall as the printable area.

    Built at its final size and never resized, so every module is a whole
    number of dots along the tape and the bar widths keep their exact ratios.
    The quiet zones are part of the image, which keeps the text that follows
    clear of the bars.
    """
    pattern = code128.modules(data)
    module_dots = max(1, round(BARCODE_MODULE_MM / geometry.feed_dot_mm))
    quiet = code128.QUIET_ZONE_MODULES * module_dots
    height = geometry.printable_height
    img = Image.new("L", (2 * quiet + len(pattern) * module_dots, height), 255)
    draw = ImageDraw.Draw(img)
    for index, module in enumerate(pattern):
        if module == "1":
            x = quiet + index * module_dots
            draw.rectangle((x, 0, x + module_dots - 1, height - 1), fill=0)
    return img


def resolve_label_fonts(p, args):
    """Font files for the regular, bold and emoji faces; the last two are optional."""
    try:
        resolved_fontname = resolve_font_path(args.fontname)
    except Exception as e:
        p.error(e)
    try:
        resolved_bold_fontname = resolve_font_path(args.fontname, style="Bold")
    except Exception:
        resolved_bold_fontname = None
    resolved_emoji_font = None
    if args.emoji_font:
        try:
            resolved_emoji_font = resolve_emoji_font_path(args.emoji_font)
        except Exception:
            resolved_emoji_font = None

    return resolved_fontname, resolved_bold_fontname, resolved_emoji_font


def tile_repeats(image, repeat, strip_height):
    """--repeat: place several copies of the label side by side."""
    gap = 8
    single_w = image.width
    total_w = single_w * repeat + gap * (repeat - 1)
    tiled = Image.new("RGB", (total_w, strip_height), "white")
    for i in range(repeat):
        tiled.paste(image, (i * (single_w + gap), 0))
    return tiled


def collect_merge_sources(p, args, geometry):
    """The QR code, barcode and images that go in front of the text, in order."""
    band_height = geometry.printable_height
    merge_sources = []
    if args.qr:
        try:
            merge_sources.append(generate_qr_image(args.qr, band_height))
        except Exception as e:
            p.error(e)
    if args.barcode:
        try:
            merge_sources.append(generate_barcode_image(args.barcode, geometry))
        except ValueError as e:
            p.error(f"--barcode: {e}")
    for image_path in (args.merge or []):
        try:
            picture = load_merge_image(
                image_path,
                args.resize,
                white_level=args.white_level,
                band_height=band_height,
            )
        except Exception as e:
            p.error(f'Cannot read image "{image_path}": {e}')
        if not picture:
            p.error(f'Invalid image "{image_path}"')
        merge_sources.append(picture)
    return merge_sources


def load_merge_image(path, resize, white_level=240, band_height=64):
    """Load an image (or page 1 of a PDF) for -M, cropped to its content.

    Transparent areas count as white. The crop keeps the pixels darker than
    white_level and is scaled to band_height, then by resize. Returns None
    if there is nothing to crop to.
    """
    if Path(path).suffix.lower() == ".pdf":
        path = render_pdf_first_page(Path(path))

    with Image.open(path) as opened:
        rgba = opened.convert("RGBA")
    flattened = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
    flattened.paste(rgba, (0, 0), rgba)
    grey = flattened.convert("L")

    content = grey.point(lambda value: 255 if value < white_level else 0)
    box = content.getbbox()
    if not box or box[2] - box[0] <= 1 or box[3] - box[1] <= 1:
        print(f'Note: "{path}" has no content darker than the white level {white_level}.')
        return None

    cropped = grey.crop(box)
    width = int(band_height * (cropped.width / cropped.height))
    return cropped.resize(
        (max(1, int(width * resize)), max(1, int(band_height * resize))),
        Image.Resampling.LANCZOS,
    )


def render_pdf_first_page(path):
    """Save page 1 of a PDF as a PNG in the temp folder and return its path."""
    try:
        from pdf2image import convert_from_path
    except ModuleNotFoundError as e:
        raise ModuleNotFoundError(
            'Merging a PDF needs the "pdf2image" package and poppler. '
            'Install it with: pip install pdf2image'
        ) from e
    page = convert_from_path(str(path), dpi=300, first_page=1, last_page=1)[0]
    png_path = Path(tempfile.gettempdir()) / f"{path.stem}-page1.png"
    page.save(png_path, "PNG")
    return png_path


def dots(mm, geometry):
    """A length along the tape in printer dots."""
    return int(round(mm / geometry.feed_dot_mm))


def unprintable_border(geometry):
    """Rows above (and below) the printable area. Can be a half row, so it stays a float."""
    return (geometry.image_height - geometry.printable_height) / 2


class FontFit(NamedTuple):
    font: object
    bold_font: object
    size: int
    width: int
    height: int


def fit_font_size(p, args, regular_path, bold_path, measure, target, shrink_spacing):
    """Find the font size whose text fills `target` dots of height.

    measure(font, bold_font, spacing) returns (width, height). The search
    doubles the size until the text is at least as high as the target, then
    bisects. If no size hits the target exactly and shrink_spacing is set, it
    tightens the line spacing (by at most 10 %) at the next larger size before
    settling for the largest size that fits.
    """
    def load(size):
        return (load_font(regular_path, args.fontname, size, p),
                load_optional_font(bold_path, size))

    def probe(size):
        font, bold_font = load(size)
        width, height = measure(font, bold_font, args.line_spacing)
        return FontFit(font, bold_font, size, width, height)

    if args.fixed_font_size:
        fit = probe(args.fixed_font_size)
        if fit.height > target:
            print(f"Warning: at font size {fit.size} the text is {fit.height} dots high, "
                  f"more than the printable height of {target} dots.")
        return fit

    fit = probe(1)
    if fit.height >= target:
        if fit.height > target:
            print(f"Warning: the text does not fit even at the minimum font size 1 "
                  f"({fit.height} dots high, printable height {target}).")
        return fit

    cap = max(4 * target, 16)
    low = high = 1
    while fit.height < target:
        low, high = high, high * 2
        if high > cap:
            high = cap
            fit = probe(high)
            if fit.height < target:
                print(f"Warning: the text has no measurable height; using font size {cap}.")
                return fit
            break
        fit = probe(high)
    if fit.height == target:
        return fit

    while high - low > 1:
        middle = (low + high) // 2
        fit = probe(middle)
        if fit.height <= target:
            low = middle
            if fit.height == target:
                return fit
        else:
            high = middle

    if shrink_spacing:
        font, bold_font = load(high)
        spacing = args.line_spacing
        floor = 0.9 * args.line_spacing
        while spacing > floor:
            spacing -= 0.01
            width, height = measure(font, bold_font, spacing)
            if height == target:
                args.line_spacing = spacing
                print(f"Note: line spacing reduced to {spacing:.2f} so the lines fill the "
                      "printable height.")
                return FontFit(font, bold_font, high, width, height)

    fit = probe(low)
    if fit.height != target:
        print(f'Note: with font "{args.fontname}" the text is {fit.height} dots high; '
              f"the printable height is {target} dots.")
    return fit


def render_text(p, args, geometry, text, font_paths):
    """Draw the label text on a canvas as high as the label. Returns (image, font size)."""
    regular_path, bold_path, emoji_file = font_paths
    if args.unicode:
        try:
            text = decode_escapes(text)
        except ValueError as e:
            p.error(f"Invalid Unicode escape: {e}")
    plain = strip_style_markup(text)
    lines = split_lines(text) if is_multiline(text) else None
    border = unprintable_border(geometry)
    target = geometry.printable_height

    def measure(font, bold_font, spacing, emoji_font=None):
        if lines is not None:
            return measure_lines(lines, font, bold_font, emoji_font, spacing)
        return font.getbbox(plain or "Ag", anchor="lt")[2:]

    fit = fit_font_size(p, args, regular_path, bold_path, measure, target,
                        shrink_spacing=lines is not None and len(lines) > 1)
    font, size = fit.font, fit.size

    # --font-scale draws at a fraction of the fitted size, centred vertically.
    y = border
    draw_size = size
    if args.font_scale:
        draw_size = int(round(size * (args.font_scale / 100.0)))
        font = load_font(regular_path, args.fontname, draw_size, p)
        bold_font = load_optional_font(bold_path, draw_size)
        _, height = measure(font, bold_font, args.line_spacing)
        y = border + (target - height) // 2
    else:
        bold_font = load_optional_font(bold_path, size)
    emoji_font = load_optional_font(emoji_file, draw_size) if args.emoji_font else None

    if lines is not None:
        text_width, _ = measure_lines(lines, font, bold_font, emoji_font, args.line_spacing)
    else:
        text_width = get_mixed_width(text, font, bold_font, emoji_font)

    image = Image.new(
        "RGB",
        (text_width + 2 * args.h_padding + 1 + args.end_margin, geometry.image_height),
        "white",
    )
    draw = ImageDraw.Draw(image)
    origin = (args.h_padding, y + args.v_shift)
    try:
        if lines is not None:
            draw_lines(draw, lines, origin, font, bold_font, emoji_font, args.line_spacing,
                       args.fill, align=args.align, block=(args.h_padding, text_width),
                       center_width=image.width,
                       stroke_width=args.stroke_width, stroke_fill=args.stroke_fill)
        else:
            draw_mixed_text(draw, origin, text, font, bold_font, emoji_font, args.fill,
                            anchor="lt", stroke_width=args.stroke_width,
                            stroke_fill=args.stroke_fill)
    except Exception as e:
        p.error(f"Cannot draw the text with these settings: {e}")

    if args.text_length:
        image = stretch_text(p, args, geometry, image, text_width)
    return image, size


def stretch_text(p, args, geometry, image, text_width):
    """--text-length: scale the text horizontally to the given length in mm."""
    available = dots(args.text_length, geometry) - args.h_padding - args.end_margin
    if available < 1:
        p.error(f"--text-length {args.text_length} mm minus the padding ({args.h_padding} dots) "
                f"and end margin ({args.end_margin} dots) leaves no room for text.")
    factor = text_width / available
    stretched = image.transform(
        (available + args.end_margin + args.h_padding, geometry.image_height),
        Image.Transform.AFFINE,
        (factor, 0, 0, 0, 1, 0),
    )
    # The transform fills the part beyond the source with black; trim it.
    removable = max(0, stretched.width - (available + args.end_margin))
    width = stretched.width
    while (width > 1 and stretched.width - width < removable
           and stretched.getpixel((width - 1, 0)) == (0, 0, 0)):
        width -= 1
    if width < stretched.width:
        stretched = stretched.crop((0, 0, width, stretched.height))
    return stretched


def prepend_merge_sources(image, sources, args, geometry):
    """Place the merge sources left of the label, the first one leftmost."""
    y = args.y_merge if args.y_merge is not None else int(round(unprintable_border(geometry)))
    for source in reversed(sources):
        combined = Image.new("RGB", (source.width + image.width, geometry.image_height), "white")
        combined.paste(source, (args.x_merge, y))
        combined.paste(image, (source.width, 0))
        image = combined
    return image


def pad_to_fixed_length(image, args, geometry):
    """--fixed-length: widen a shorter label with white, placed by --align."""
    width = dots(args.fixed_length, geometry)
    if image.width >= width:
        return image
    padded = Image.new("RGB", (width, image.height), "white")
    x = {"center": (width - image.width) // 2, "right": width - image.width}.get(args.align, 0)
    padded.paste(image, (x, 0))
    return padded


def draw_guides(image, geometry):
    """-l: inch and centimetre scales, the printable area and the tape edges."""
    draw = ImageDraw.Draw(image)
    height, width = geometry.image_height, image.width
    border = unprintable_border(geometry)

    draw.text((0, 1), "in", fill="magenta", anchor="la")
    draw.text((0, height - 12), "cm", fill="magenta", anchor="la")

    # Quarter inches above the printable area, a longer tick every inch.
    x, step = -1, 25.4 / geometry.feed_dot_mm / 4.0
    tick = 0
    while x < width:
        if x > 0:
            length = 9 if tick % 4 == 0 else 4
            draw.line((int(x), border - length, int(x), border - 2), fill="magenta", width=2)
        x += step
        tick += 1

    # Centimetres below it, a longer tick every 10 cm.
    x, step = -1, 10.0 / geometry.feed_dot_mm
    tick = 0
    while x < width:
        if x > 0:
            length = 9 if tick % 10 == 0 else 5
            draw.line((int(x), height - border + 1, int(x), height - border + length),
                      fill="magenta", width=2)
        x += step
        tick += 1

    for x in range(0, width, 5):
        draw.line((x, border - 1, x + 1, border - 1), fill="red", width=1)
        draw.line((x, height - border, x + 1, height - border), fill="red", width=1)

    tape_edge = int((height - geometry.tape_height) / 2)
    if tape_edge > 0:
        draw.line((0, tape_edge - 1, width, tape_edge - 1), fill="cyan", width=1)
        draw.line((0, height - tape_edge, width, height - tape_edge), fill="cyan", width=1)


def render_text_label(p, args, geometry):
    """The label as an RGB image: text, repeats, merged images and guides."""
    text = " ".join(args.text_to_print)
    # Resolve first: a bad font name must stop the run even without text.
    font_paths = resolve_label_fonts(p, args)
    if text:
        image, size = render_text(p, args, geometry, text, font_paths)
    else:
        image, size = Image.new("RGB", (0, geometry.image_height), "white"), 0
    if not args.fixed_font_size:
        # The GUI reads the size from this line.
        print("Font size determined:", size)

    if args.repeat > 1:
        image = tile_repeats(image, args.repeat, geometry.image_height)
    image = prepend_merge_sources(image, collect_merge_sources(p, args, geometry), args, geometry)
    if args.fixed_length:
        image = pad_to_fixed_length(image, args, geometry)
    if args.lines:
        draw_guides(image, geometry)
    return image


def head_raster(image, geometry, threshold):
    """The label as print-head rows: one row per dot along the tape, ink as 1,
    centred across the head's total_pins columns."""
    rows = ImageOps.invert(image.convert("L").transpose(Image.Transpose.TRANSPOSE))
    rows = rows.point(lambda value: 255 if value > threshold else 0).convert("1")
    raster = Image.new("1", (geometry.total_pins, rows.height))
    raster.paste(rows, ((geometry.total_pins - rows.width) // 2, 0))
    return raster
