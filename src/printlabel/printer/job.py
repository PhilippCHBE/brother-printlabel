#!/usr/bin/env python

from .protocol.encode import encode_raster_transfer, read_png

import argparse
import sys
import time
from .protocol import ptcbp, ptstatus

from .connection import open_printer_connection
from .profiles import (PT_P950NW_MODEL, geometry_from_model,
                              geometry_from_status, model_code_for_key)

SUPPORTED_TAPE_WIDTHS = sorted({4, 6, 9, 12, 18, 24, 36})


# Status types the printer sends while a job runs (ptstatus.STATUS_TYPE).
STATUS_COMPLETED = 0x01
STATUS_ERROR = 0x02
STATUS_POWER_OFF = 0x04


class PrintFailed(RuntimeError):
    """The printer reported a fault after the job was sent."""


class PrinterNotReady(RuntimeError):
    """The printer reports a fault that blocks printing.

    Raised rather than exiting, so do_print_job stays usable as a library
    function; the CLI turns it into a clean error message and exit code 1.
    """

def parse_args():
    p = argparse.ArgumentParser(prog="labelmaker")
    p.add_argument('--host', help='Network printer hostname or IP address.')
    p.add_argument('--port', help='Network printer TCP port.', default=9100, type=int)
    p.add_argument('--tape-width', help='Tape width in mm for network fallback mode.', choices=SUPPORTED_TAPE_WIDTHS, type=int)
    p.add_argument('-i', '--image', help='Image file to print.')
    p.add_argument('-n', '--no-print', help='Only configure the printer and send the image but do not send print command.', action='store_true')
    p.add_argument('-F', '--no-feed', help='Disable feeding at the end of the print (chaining).', action='store_true')
    p.add_argument('-a', '--auto-cut', help='Enable auto-cutting (or print label boundary on e.g. PT-P300BT).', action='store_true')
    p.add_argument('-m', '--end-margin', help='End margin (in dots).', default=0, type=int)
    p.add_argument('-r', '--raw', help='Send the image to printer as-is without any pre-processing.', action='store_true')
    p.add_argument('-C', '--no-compression', help='Disable compression.', action='store_true')
    args, positional = p.parse_known_args()

    if args.host:
        if positional:
            p.error('Unexpected positional arguments when using --host.')
        args.comport = None
    else:
        if len(positional) != 1:
            p.error('A printer COM port is required unless --host is used.')
        args.comport = positional[0]

    return p, args

def send_command(ser, name, *values):
    """Write one PTCBP control command, given by its mnemonic in ptcbp."""
    ser.write(ptcbp.serialize_control(name, *values))


# Enough zero bytes to complete any command the printer may still be
# waiting on, e.g. after an aborted transfer.
FLUSH_BYTES = bytes(64)


def reset_printer(ser):
    """Return the printer to a known state, ready for raster commands."""
    ser.write(FLUSH_BYTES)
    send_command(ser, 'reset')
    send_command(ser, 'use_command_set', ptcbp.CommandSet.ptcbp)


def configure_printer(ser, raster_lines, tape_dim, compress=True, chaining=False, auto_cut=False, end_margin=0):
    """Send the page setup that precedes the raster lines of one label.

    tape_dim is (media_type, width_mm, length_mm) of the loaded tape.
    """
    media_type, width_mm, length_mm = tape_dim
    reset_printer(ser)

    fields = (ptcbp.PrintParameterField.width
              | ptcbp.PrintParameterField.quality
              | ptcbp.PrintParameterField.recovery)
    parameters = ptcbp.PrintParameters(
        active_fields=fields,
        media_type=media_type,
        width_mm=width_mm,
        length_mm=length_mm,
        length_px=raster_lines,
        is_follow_up=0,
        sbz=0,
    )
    ser.write(ptcbp.serialize_control_obj('set_print_parameters', parameters))

    advanced = 0 if chaining else ptcbp.PageModeAdvanced.no_page_chaining
    send_command(ser, 'set_page_mode_advanced', advanced)
    send_command(ser, 'set_page_mode', ptcbp.PageMode.auto_cut if auto_cut else 0)
    send_command(ser, 'set_page_margin', end_margin)
    compression = ptcbp.CompressionType.rle if compress else ptcbp.CompressionType.none
    send_command(ser, 'compression', compression)


def query_printer_status(ser):
    """Ask for one status frame and return it decoded."""
    reset_printer(ser)
    send_command(ser, 'get_status')
    return ptstatus.unpack_status(ser.read(32))

def geometry_from_status_or_override(status, args):
    """Geometry from the loaded cassette, falling back to --tape-width.

    A third-party ("China") cassette usually has no ID resistor, so the printer
    reports tape width 0 and "Media not loaded". The width the user declares
    with --tape-width is then the only information available; the tape is
    driven as continuous tape of that width.
    """
    try:
        geometry = geometry_from_status(status)
        return geometry, (status.tape_type, status.tape_width, status.tape_length), False
    except ValueError:
        tape_width = getattr(args, 'tape_width', None)
        if not tape_width:
            raise RuntimeError(
                f'The printer reports no usable cassette (tape width '
                f'{status.tape_width}mm, {ptstatus.TAPE_TYPE.get(status.tape_type, "unknown")}). '
                'Insert a Brother cassette, or - for a third-party tape that the '
                'printer cannot identify - repeat with --tape-width <mm> '
                '--ignore-media-error.'
            ) from None
        geometry = geometry_from_model(status.model, tape_width)
        print(
            f'=> Cassette not identified by the printer; using the declared '
            f'{tape_width}mm tape width.'
        )
        return geometry, (ptcbp.MediaType.continuous_tape, tape_width, 0), True


def resolve_printer_context(ser, args):
    if not getattr(args, 'host', None):
        status = query_printer_status(ser)
        geometry, tape_dim, _overridden = geometry_from_status_or_override(status, args)
        return status, geometry, tape_dim, True

    try:
        status = query_printer_status(ser)
        geometry, tape_dim, _overridden = geometry_from_status_or_override(status, args)
        return status, geometry, tape_dim, True
    except (TimeoutError, ConnectionError, OSError, ValueError):
        # A network printer may also drop the TCP session or answer with a
        # garbled frame instead of timing out.
        if args.tape_width is None:
            raise RuntimeError(
                'The network printer did not return status on port 9100. '
                'Retry with --tape-width <mm> using the cassette width in the printer '
                '(for example 18, 24, or 36).'
            )
        # An explicit --model is authoritative when status is unavailable.
        # Keep PT-P950NW as the legacy/default network fallback for "auto".
        fallback_model = getattr(args, 'model_code', None)
        if fallback_model is None:
            # Looked up by key, because a config entry may have given the
            # PT-P950NW a different model_code.
            fallback_model = model_code_for_key('pt-p950nw', PT_P950NW_MODEL)
        geometry = geometry_from_model(fallback_model, args.tape_width)
        tape_dim = (ptcbp.MediaType.continuous_tape, args.tape_width, 0)
        print(
            '=> Printer did not return status over TCP; '
            f'using {geometry.model_name} fallback with {args.tape_width}mm tape.'
        )
        return None, geometry, tape_dim, False

def wait_until_printed(ser, args, timeout=60):
    """Follow the status frames of a running job until the printer is done.

    The answer to the print command only says that printing has begun. True
    means the printer reported the label finished; False means it went quiet
    (or the link failed) before saying so. A fault raises PrintFailed.
    """
    excuse_media = getattr(args, 'ignore_media_error', False)
    give_up_at = time.monotonic() + timeout
    while time.monotonic() < give_up_at:
        try:
            status = ptstatus.unpack_status(ser.read(32))
        except TimeoutError:
            # Nothing yet; a long label takes a while. (Checked before
            # OSError, of which TimeoutError is a subclass.)
            continue
        except (OSError, ValueError):
            # Link gone, or a frame that is out of step: stop listening.
            break

        ptstatus.print_status(status)

        if status.status_type == STATUS_POWER_OFF:
            raise PrintFailed(
                'The printer was powered off before the label was finished.')

        faulty = status.err != 0 or status.status_type == STATUS_ERROR
        if faulty and not (excuse_media and ptstatus.only_media_errors(status)):
            problems = ', '.join(ptstatus.error_list(status.err)) or 'unknown error'
            raise PrintFailed(f'The printer stopped the job: {problems}.')

        if status.status_type == STATUS_COMPLETED:
            return True

    print('=> The printer did not confirm that the job is finished; '
          'the label may still be coming out.')
    return False


PROGRESS_WIDTH = 40


def send_raster_lines(ser, data, nocomp, line_bytes, total_lines):
    """Send the raster lines, drawing a fixed-width ASCII progress bar.

    One '#' stands for an equal share of the lines, so the bar has the same
    length for every label; it is written on a single line without carriage
    returns, which keeps captured output (GUI log, wrappers) readable.
    """
    sys.stdout.write('   |')
    sys.stdout.flush()
    drawn = 0
    sent = 0
    for chunk in encode_raster_transfer(data, nocomp, line_bytes=line_bytes):
        ser.write(chunk)
        sent += 1
        due = sent * PROGRESS_WIDTH // max(total_lines, 1)
        if due > drawn:
            sys.stdout.write('#' * (min(due, PROGRESS_WIDTH) - drawn))
            sys.stdout.flush()
            drawn = min(due, PROGRESS_WIDTH)
    sys.stdout.write('#' * (PROGRESS_WIDTH - drawn) + f'| {sent} lines\n')
    sys.stdout.flush()


def do_print_job(ser, args, data, status=None, geometry=None, tape_dim=None, readback=True):
    if status is None and (geometry is None or tape_dim is None):
        print("=> Reading the printer's status...")
        status, geometry, tape_dim, readback = resolve_printer_context(ser, args)
    elif status is not None and (geometry is None or tape_dim is None):
        geometry, tape_dim, _overridden = geometry_from_status_or_override(status, args)

    if status is not None:
        ptstatus.print_status(status)

    if status is not None and not ptstatus.is_ready(status):
        # A cassette the printer cannot identify reports the same error bits as
        # an empty bay, so overriding it stays an explicit choice.
        excused = (
            getattr(args, 'ignore_media_error', False)
            and ptstatus.only_media_errors(status)
            and status.phase_type == 0x00 and status.phase == 0x0000
        )
        if not excused:
            message = (
                'Printer indicates that it is not ready: '
                f'{", ".join(ptstatus.error_list(status.err)) or "busy"}.'
            )
            if ptstatus.only_media_errors(status):
                message += (
                    ' For a third-party tape the printer cannot identify, '
                    'retry with --tape-width <mm> --ignore-media-error.'
                )
            raise PrinterNotReady(message)
        print(
            '** Ignoring media error '
            f'({", ".join(ptstatus.error_list(status.err))}) as requested.'
        )

    print('=> Configuring printer...')

    raster_lines = len(data) // geometry.bytes_per_line
    configure_printer(ser, raster_lines, tape_dim,
                      chaining=args.no_feed,
                      auto_cut=args.auto_cut,
                      end_margin=args.end_margin,
                      compress=not args.no_compression)

    print(f"=> Sending image data ({raster_lines} lines)...")
    send_raster_lines(ser, data, args.no_compression, geometry.bytes_per_line, raster_lines)
    print("=> Image data was sent successfully. Printing will begin soon.")

    if not args.no_print:
        # Print the page and feed it out.
        send_command(ser, 'print')

        if readback and not getattr(args, 'host', None):
            print('=> Waiting for the printer to finish...')
            wait_until_printed(ser, args)
        elif readback:
            # Network printers keep the single read: their completion
            # notifications have not been verified on hardware.
            try:
                status = ptstatus.unpack_status(ser.read(32))
                ptstatus.print_status(status)
            except TimeoutError:
                # Reached over Bluetooth too, so do not claim TCP here.
                print(
                    '=> Printer did not report print completion; '
                    'the label may still be coming out.'
                )

    print("=> All done.")

def main():
    p, args = parse_args()

    try:
        ser = open_printer_connection(args)
    except Exception as e:
        p.error(e)

    try:
        if args.image is None:
            p.error('An image must be specified for printing job.')

        print("=> Reading the printer's status...")
        status, geometry, tape_dim, readback = resolve_printer_context(ser, args)

        if args.raw:
            data = read_png(args.image, False, False, False)
        else:
            data = read_png(args.image, head_pins=geometry.total_pins)

        # A real check: assert disappears under python -O.
        if not data:
            p.error(f'No printable raster data produced from "{args.image}".')
        try:
            do_print_job(
                ser,
                args,
                data,
                status=status,
                geometry=geometry,
                tape_dim=tape_dim,
                readback=readback,
            )
        except PrinterNotReady as e:
            print(f'** {e} Refusing to continue.')
            sys.exit(1)
        except PrintFailed as e:
            print(f'** {e}')
            sys.exit(1)
    finally:
        # Initialize; close even if the reset write fails on a dead link.
        try:
            reset_printer(ser)
        finally:
            ser.close()

if __name__ == '__main__':
    main()
