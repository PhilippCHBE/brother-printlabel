#!/usr/bin/env python3

import ctypes
import sys
import contextlib
from . import ptcbp

# Wire bytes 6 and 7 (_err2 / _power). The ptouch-print reference documents
# both as reserved, and a PT-P300BT answered 0x00 in every sample taken here
# (battery and USB powered alike), which decodes to "Battery full" whatever the
# real state is. Treat the power reading as advisory on this model.
POWER = {
    0: 'Battery full',
    1: 'Battery half',
    2: 'Battery low',
    3: 'Battery critical',
    4: 'AC',
}

MODELS = {
    0x38: 'QL-800',
    0x39: 'QL-810W',
    0x41: 'QL-820NWB',
    0x66: 'PT-E550W',
    0x68: 'PT-P750W',
    0x6f: 'PT-P900W',
    0x70: 'PT-P950NW',
    0x72: 'PT-P300BT',
}

ERR_FLAGS = {
    0: 'Replace media',
    1: 'Expansion buffer full',
    2: 'Communication error',
    3: 'Communication buffer full',
    4: 'Cover opened',
    5: 'Overheat/Cancelled on printer side',
    6: 'Feed error',
    7: 'General system error',
    8: 'Media not loaded',
    9: 'End of media (Page too long)',
    10: 'Cutter jammed',
    11: 'Low battery',
    12: 'Printer in use',
    13: 'Printer not powered',
    14: 'Overvoltage',
    15: 'Fan error',
}

TAPE_TYPE = {
    0x00: 'Not loaded',
    0x01: 'Laminated (TZexxx)',
    0x03: 'Non-laminated (TZeNxxx)',
    0x11: 'Heat shrink tube (HSexxx)',
    0x4a: 'Continuous tape',
    0x4b: 'Die-cut labels',
    0xff: 'Unsupported',
}

PHASES = {
    0x000000: 'Ready',
    0x000001: 'Feed',
    0x010000: 'Printing',
    0x010014: 'Cover open while receiving',
}

TAPE_BGCOLORS = {
    0x00: 'None',
    0x01: 'White',
    0x02: 'Other',
    0x03: 'Clear',
    0x04: 'Red',
    0x05: 'Blue',
    0x06: 'Yellow',
    0x07: 'Green',
    0x08: 'Black',
    0x09: 'Clear (White text)',
    0x20: 'Matte white',
    0x21: 'Matte clear',
    0x22: 'Matte silver',
    0x23: 'Satin gold',
    0x24: 'Satin silver',
    0x30: 'Blue (D)',
    0x31: 'Red (D)',
    0x40: 'Fluorescent orange',
    0x41: 'Fluorescent yellow',
    0x50: 'Berry pink (S)',
    0x51: 'Light gray (S)',
    0x52: 'Lime green (S)',
    0x60: 'Yellow (F)',
    0x61: 'Pink (F)',
    0x62: 'Blue (F)',
    0x70: 'White (Heat shrink tube)',
    0x90: 'White (Flex ID)',
    0x91: 'Yellow (Flex ID)',
    0xf0: 'Printing head cleaner',
    0xf1: 'Stencil',
    0xff: 'Unsupported',
}

TAPE_FGCOLORS = {
    0x00: 'None',
    0x01: 'White',
    0x02: 'Other',
    0x04: 'Red',
    0x05: 'Blue',
    0x08: 'Black',
    0x0a: 'Gold',
    0x62: 'Blue (F)',
    0xf0: 'Printing head cleaner',
    0xf1: 'Stencil',
    0xff: 'Unsupported',
}

PRINT_FLAGS = {
    6: 'Auto cut',
    7: 'Hardware mirroring',
}

STATUS_TYPE = {
    0x00: "Reply to status request",
    0x01: "Printing completed",
    0x02: "Error occured",
    0x03: "IF mode finished",
    0x04: "Power off",
    0x05: "Notification",
    0x06: "Phase change",
}

NOTIFICATIONS = {
    0x00: 'N/A',
    0x01: 'Cover open',
    0x02: 'Cover close',
}

class StatusRegister(ctypes.BigEndianStructure):
    # Without explicit packing, native alignment pads hw_settings from wire
    # offset 26 to 28, making sizeof() 36 while the wire reply is 32 bytes.
    _pack_ = 1
    _fields_ = (
        ('magic', ctypes.c_char * 4),
        ('model', ctypes.c_uint8),
        ('country', ctypes.c_uint8),
        ('_err2', ctypes.c_uint8),
        ('_power', ctypes.c_uint8),
        ('err', ctypes.c_uint16),
        ('tape_width', ctypes.c_uint8),
        ('tape_type', ctypes.c_uint8),
        ('colors', ctypes.c_uint8),
        ('fonts', ctypes.c_uint8),
        ('_sbz0', ctypes.c_uint8),
        ('mode', ctypes.c_uint8),
        ('density', ctypes.c_uint8),
        ('tape_length', ctypes.c_uint8),
        ('status_type', ctypes.c_uint8),
        ('phase_type', ctypes.c_uint8),
        ('phase', ctypes.c_uint16),
        ('notification', ctypes.c_uint8),
        ('expansion_area', ctypes.c_uint8),
        ('tape_bgcolor', ctypes.c_uint8),
        ('tape_fgcolor', ctypes.c_uint8),
        ('hw_settings', ctypes.c_uint32),
        ('_sbz1', ctypes.c_uint8 * 2),
    )

describe_code = lambda code, table: f'{table.get(code, "Unknown")} (0x{code:02x})'

def describe_flag(flagset, descset):
    flags = []
    ctr = 0
    if flagset == 0:
        return 'None'
    while flagset != 0:
        flag = flagset & 1
        if flag:
            flags.append(descset.get(ctr, 'bit{}'.format(ctr)))
        ctr += 1
        flagset >>= 1
    return ', '.join(flags)

# Error bits that mean "the printer cannot identify the cassette". Clone
# ("China") tapes usually lack the ID resistor Brother cassettes carry, so the
# printer reports these together with tape width 0 — exactly like an empty bay.
MEDIA_ERROR_BITS = (0, 8)  # Replace media, Media not loaded
MEDIA_ERROR_MASK = sum(1 << bit for bit in MEDIA_ERROR_BITS)


def error_list(flagset, descset=None):
    """Error/print flags as a list of names ([] when none are set)."""
    descset = ERR_FLAGS if descset is None else descset
    names = []
    bit = 0
    while flagset:
        if flagset & 1:
            names.append(descset.get(bit, f'bit{bit}'))
        bit += 1
        flagset >>= 1
    return names


def is_ready(stat):
    """True when the printer reports no error and an idle phase."""
    return stat.err == 0 and stat.phase_type == 0 and stat.phase == 0


def only_media_errors(stat):
    """True when every error bit set is a cassette-identification bit."""
    return stat.err != 0 and (stat.err & ~MEDIA_ERROR_MASK) == 0


def status_to_dict(stat):
    """Status register as plain JSON-serializable data.

    Used by `printlabel.py --status --json` and by the GUI status strip, so
    neither has to scrape the human-readable printout.
    """
    return {
        'model': MODELS.get(stat.model),
        'model_code': stat.model,
        'country': stat.country,
        'power': POWER.get(stat._power),
        'power_code': stat._power,
        'errors': error_list(stat.err),
        'error_code': stat.err,
        'media_error_only': only_media_errors(stat),
        'tape_width': stat.tape_width,
        'tape_type': TAPE_TYPE.get(stat.tape_type),
        'tape_type_code': stat.tape_type,
        'tape_length': stat.tape_length,
        'tape_bgcolor': TAPE_BGCOLORS.get(stat.tape_bgcolor),
        'tape_fgcolor': TAPE_FGCOLORS.get(stat.tape_fgcolor),
        'print_flags': error_list(stat.mode, PRINT_FLAGS),
        'status_type': STATUS_TYPE.get(stat.status_type),
        'phase': PHASES.get(stat.phase_type << 16 | stat.phase),
        'notification': NOTIFICATIONS.get(stat.notification),
        'ready': is_ready(stat),
    }


def print_status(stat, verbose=False):
    # 0:4
    if bytes(stat.magic) != b'\x80\x20B0':
        raise RuntimeError('Invalid magic')
    # 4
    print(f'Model: {describe_code(stat.model, MODELS)}')

    # 5:8
    if (verbose):
        print(f'Country: 0x{stat.country:02x}')
        print(f'Extended error: 0x{stat._err2:02x}')
        print(f'Power: {describe_code(stat._power, POWER)}')
    # 8:12
    print(f'Errors: {describe_flag(stat.err, ERR_FLAGS)}')
    print(f'Tape width: {stat.tape_width}mm')
    print(f'Tape type: {describe_code(stat.tape_type, TAPE_TYPE)}')
    # 12:15
    if (verbose):
        pass
    # 15
    print(f'Print flags: {describe_flag(stat.mode, PRINT_FLAGS)}')
    # 16
    if (verbose):
        pass
    # 17
    # This would be uglier if written as an f string, so just leave as-is
    print('Fixed label length: {}'.format('{}mm'.format(stat.tape_length) if stat.tape_length != 0 else 'N/A'))
    # 18
    print(f'Status: {describe_code(stat.status_type, STATUS_TYPE)}')
    # 19:22
    print(f'Phase: {describe_code(stat.phase_type << 16 | stat.phase, PHASES)}')
    # 22
    print(f'Notification: {describe_code(stat.notification, NOTIFICATIONS)}')
    # 23
    if (verbose):
        print(f'Expansion size: 0x{stat.expansion_area:02x}')
    # 24:26
    print(f'Tape background: {describe_code(stat.tape_bgcolor, TAPE_BGCOLORS)}')
    print(f'Tape foreground: {describe_code(stat.tape_fgcolor, TAPE_FGCOLORS)}')
    # 26
    if (verbose):
        print(f'Hardware settings: 0x{stat.hw_settings:08x}')

def unpack_status(bytes_):
    if len(bytes_) != 32:
        raise ValueError('Status must be exactly 32 bytes long.')
    status = StatusRegister()
    ctypes.memmove(ctypes.addressof(status), bytes_, ctypes.sizeof(status))
    if bytes(status.magic) != b'\x80\x20B0':
        raise ValueError(
            'Unexpected status reply from the printer '
            f'(header {bytes(status.magic)!r}). The connection may be out of '
            'sync; switch the printer off and on and retry.'
        )
    return status

def main():
    """`ptstatus PORT`: ask a serial printer for its status and show all of it."""
    import os
    from ..connection import open_serial_with_retry

    if len(sys.argv) < 2:
        program = os.path.basename(sys.argv[0]) or 'ptstatus'
        print(f'usage: {program} PORT   (e.g. COM7 or /dev/rfcomm0)')
        sys.exit(1)

    port = open_serial_with_retry(sys.argv[1])
    with contextlib.closing(port):
        port.write(bytes(64))
        port.write(ptcbp.serialize_control('reset'))
        port.write(ptcbp.serialize_control('get_status'))
        reply = bytes(port.read(32))

    print(f'Raw reply ({len(reply)} bytes): {reply.hex(" ")}')
    expected = ctypes.sizeof(StatusRegister)
    if len(reply) != expected:
        print(f'Expected {expected} bytes; the printer did not answer in full.')
        sys.exit(1)

    # Decoded here rather than with unpack_status, so that a reply with an
    # unexpected header is still shown field by field instead of raising.
    status = StatusRegister.from_buffer_copy(reply)
    if bytes(status.magic) != b'\x80\x20B0':
        print(f'Unexpected header {bytes(status.magic)!r}; this does not look '
              'like a status reply. Fields as they would decode:')
        for name, value in status_to_dict(status).items():
            print(f'  {name}: {value}')
        sys.exit(1)
    print_status(status, verbose=True)


if __name__ == '__main__':
    main()
