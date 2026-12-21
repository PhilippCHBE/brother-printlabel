from . import ptcbp
from PIL import Image, ImageOps

def encode_raster_transfer(data, nocomp=False, line_bytes=16):
    """ Encode 1 bit per pixel image data for transfer over serial to the printer """
    # Send in chunks of 1 raster line.
    chunk_size = line_bytes
    zero_line = bytearray(b'\x00' * chunk_size)

    for i in range(0, len(data), chunk_size):
        chunk = data[i : i + chunk_size]
        if chunk == zero_line:
            yield ptcbp.serialize_control('zerofill')
        else:
            yield ptcbp.serialize_data(chunk, 'none' if nocomp else 'rle')

def read_png(path, transform=True, padding=True, dither=True, head_pins=128):
    """ Read a image and convert to 1bpp raw data

    This should work with any 8 bit PNG. To ensure compatibility, the image can
    be processed with Imagemagick first using the -monochrome flag.
    """
    with Image.open(path) as image:
        tmp = image.convert('1', dither=Image.Dither.FLOYDSTEINBERG if dither else Image.Dither.NONE)
    tmp = ImageOps.invert(tmp.convert('L')).convert('1')
    if transform:
        tmp = tmp.rotate(-90, expand=True)
        tmp = ImageOps.mirror(tmp)
    if padding:
        w, h = tmp.size
        if w > head_pins:
            # Pillow would clip the negative paste box without a word, so the
            # label would silently lose the outer rows on both sides.
            raise ValueError(
                f'Image is {w} dots high but the print head has only '
                f'{head_pins}; scale it down or use a wider tape.'
            )
        padded = Image.new('1', (head_pins, h))
        x, y = (head_pins - w) // 2, 0
        nw, nh = x+w, y+h
        padded.paste(tmp, (x, y, nw, nh))
        tmp = padded
    return tmp.tobytes()
