"""Tests for the printer-facing half: raster encoding, status parsing,
connection handling, and the printer-context fallback.

None of these tests touch real hardware. Run with: python -m pytest tests/
"""
import ctypes
import struct
import threading
import time
from pathlib import Path

import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]

from printlabel.printer import job as labelmaker
from printlabel.printer import connection as printer_connection
from printlabel.printer.protocol import ptcbp
from printlabel.printer.protocol import ptstatus
from printlabel.printer import profiles
from printlabel.printer.protocol.encode import encode_raster_transfer, read_png
from printlabel.printer.profiles import PT_P300BT_MODEL, geometry_from_model


# ── Raster encoding ───────────────────────────────────────────────────────

def test_zero_lines_become_zerofill():
    data = bytes(16) + b"\xff" * 16
    chunks = list(encode_raster_transfer(data, line_bytes=16))
    assert len(chunks) == 2
    assert chunks[0] == ptcbp.serialize_control("zerofill")
    assert chunks[1] != chunks[0]


def test_nocomp_chunk_carries_raw_line():
    line = bytes(range(16))
    (chunk,) = list(encode_raster_transfer(line, nocomp=True, line_bytes=16))
    assert chunk == ptcbp.serialize_data(line, "none")
    assert chunk.endswith(line)


def test_rle_chunk_round_trips():
    line = b"\xaa" * 8 + b"\x00\x01\x02\x03\x04\x05\x06\x07"
    (chunk,) = list(encode_raster_transfer(line, line_bytes=16))
    # Header is "G" + 2-byte little-endian payload length.
    assert chunk[0:1] == b"G"
    (payload_len,) = struct.unpack("<H", chunk[1:3])
    payload = chunk[3:]
    assert len(payload) == payload_len
    assert ptcbp.packbits.decode(payload) == line


def test_partial_last_chunk_is_emitted():
    data = b"\xff" * 20
    chunks = list(encode_raster_transfer(data, nocomp=True, line_bytes=16))
    assert len(chunks) == 2
    assert chunks[1].endswith(b"\xff" * 4)


def test_read_png_pads_to_head_pins(tmp_path):
    """Every raster line must be exactly head_pins bits wide."""
    path = tmp_path / "block.png"
    Image.new("1", (7, 40), 1).save(path)  # 40 px tall, rotated to 40 lines
    head_pins = 128
    data = read_png(str(path), head_pins=head_pins)
    line_bytes = head_pins // 8
    assert len(data) % line_bytes == 0
    assert len(data) // line_bytes == 7  # width becomes the raster-line count


def test_read_png_geometry_matches_profile(tmp_path):
    geometry = geometry_from_model(PT_P300BT_MODEL, 12)
    path = tmp_path / "img.png"
    Image.new("1", (5, geometry.image_height), 1).save(path)
    data = read_png(str(path), head_pins=geometry.total_pins)
    assert len(data) == 5 * (geometry.total_pins // 8)


def test_read_png_centers_content(tmp_path):
    """A black stripe must land in the middle of the padded head width."""
    path = tmp_path / "stripe.png"
    Image.new("1", (1, 16), 0).save(path)  # all black, 16 px tall
    data = read_png(str(path), head_pins=128, dither=False)
    line = data[:16]
    set_bytes = [i for i, b in enumerate(line) if b]
    assert set_bytes, "inverted black content should set bits"
    assert 4 <= min(set_bytes) and max(set_bytes) <= 11  # centered in 16 bytes


# ── Status register ───────────────────────────────────────────────────────

def build_status(**overrides):
    fields = bytearray(32)
    fields[0:4] = b"\x80\x20B0"
    fields[4] = overrides.get("model", PT_P300BT_MODEL)
    fields[7] = overrides.get("power", 4)  # AC
    fields[8:10] = int(overrides.get("err", 0)).to_bytes(2, "big")
    fields[10] = overrides.get("tape_width", 12)
    fields[11] = overrides.get("tape_type", 0x01)
    return bytes(fields)


MEDIA_NOT_LOADED = 1 << 8
COVER_OPENED = 1 << 4


def test_status_struct_matches_wire_size():
    """Regression: native alignment made the struct 36 bytes, so unpacking a
    32-byte reply read past the end of the buffer."""
    assert ctypes.sizeof(ptstatus.StatusRegister) == 32
    assert ptstatus.StatusRegister.hw_settings.offset == 26


def test_unpack_status_parses_tape_width():
    status = ptstatus.unpack_status(build_status(tape_width=9))
    assert status.tape_width == 9


def test_unpack_status_rejects_wrong_length():
    with pytest.raises(ValueError):
        ptstatus.unpack_status(b"\x00" * 31)


def test_unpack_status_rejects_garbled_reply():
    garbled = b"\x11\x22\x33\x44" + bytes(28)
    with pytest.raises(ValueError, match="Unexpected status reply"):
        ptstatus.unpack_status(garbled)


# ── Connection layer ──────────────────────────────────────────────────────

class FakeSerial:
    def __init__(self, *_a, **_kw):
        pass


def test_open_serial_retries_then_succeeds(monkeypatch):
    attempts = []

    def flaky(port, **kwargs):
        attempts.append(port)
        if len(attempts) < 3:
            raise OSError(121, "semaphore timeout")
        return FakeSerial()

    monkeypatch.setattr(printer_connection.serial, "Serial", flaky)
    monkeypatch.setattr(printer_connection.time, "sleep", lambda _s: None)
    assert printer_connection.open_serial_with_retry("COM7") is not None
    assert len(attempts) == 3


def test_open_serial_raises_after_last_attempt(monkeypatch):
    def always_fails(port, **kwargs):
        raise OSError(121, "semaphore timeout")

    monkeypatch.setattr(printer_connection.serial, "Serial", always_fails)
    monkeypatch.setattr(printer_connection.time, "sleep", lambda _s: None)
    with pytest.raises(RuntimeError, match="Cannot open serial port"):
        printer_connection.open_serial_with_retry("COM7", attempts=2)


class FakeSocket:
    def __init__(self, chunks):
        self.chunks = list(chunks)

    def recv(self, _size):
        return self.chunks.pop(0) if self.chunks else b""

    def close(self):
        pass


def make_network_connection(chunks):
    conn = printer_connection.NetworkPrinterConnection.__new__(
        printer_connection.NetworkPrinterConnection
    )
    conn.host, conn.port = "printer", 9100
    conn._socket = FakeSocket(chunks)
    return conn


def test_network_read_reassembles_chunks():
    conn = make_network_connection([b"abc", b"de", b"f"])
    assert conn.read(6) == b"abcdef"


def test_network_read_raises_when_closed():
    conn = make_network_connection([b"ab"])
    with pytest.raises(ConnectionError, match="closed the connection"):
        conn.read(4)


# ── Printer-context fallback ──────────────────────────────────────────────

class Args:
    def __init__(self, host=None, tape_width=None, ignore_media_error=False,
                 model_code=None):
        self.host = host
        self.tape_width = tape_width
        self.ignore_media_error = ignore_media_error
        self.model_code = model_code


class FailingConnection:
    def __init__(self, error):
        self.error = error

    def write(self, _data):
        pass

    def read(self, _size):
        raise self.error


@pytest.mark.parametrize(
    "error",
    [TimeoutError("no reply"), ConnectionError("dropped"), OSError("reset")],
)
def test_network_fallback_uses_tape_width(error):
    _status, geometry, tape_dim, readback = labelmaker.resolve_printer_context(
        FailingConnection(error), Args(host="printer", tape_width=24)
    )
    assert readback is False
    assert tape_dim[1] == 24
    assert geometry.printable_height > 0


def test_network_fallback_without_tape_width_explains():
    with pytest.raises(RuntimeError, match="--tape-width"):
        labelmaker.resolve_printer_context(
            FailingConnection(TimeoutError("no reply")), Args(host="printer")
        )


def test_network_fallback_honours_explicit_configured_model():
    profiles.load_models_from_config({"printers": {"custom-net": {
        "label": "Custom Net", "model_code": "0x55",
        "connection": "network", "total_pins": 80,
        "tape_widths": {"12": 56},
    }}})
    code = profiles.model_code_from_name("custom-net")
    _status, geometry, _tape_dim, readback = labelmaker.resolve_printer_context(
        FailingConnection(TimeoutError("no reply")),
        Args(host="printer", tape_width=12, model_code=code),
    )
    assert readback is False
    assert geometry.model_name == "Custom Net"
    assert geometry.total_pins == 80


# ── Third-party ("China") tapes the printer cannot identify ───────────────

def test_status_to_dict_reports_a_healthy_cassette():
    data = ptstatus.status_to_dict(ptstatus.unpack_status(build_status()))
    assert data["model"] == "PT-P300BT"
    assert data["tape_width"] == 12
    assert data["tape_type"] == "Laminated (TZexxx)"
    assert data["errors"] == []
    assert data["ready"] is True
    assert data["media_error_only"] is False
    assert data["power"] == "AC"


def test_status_to_dict_reports_unidentified_cassette():
    status = ptstatus.unpack_status(
        build_status(tape_width=0, tape_type=0x00, err=MEDIA_NOT_LOADED))
    data = ptstatus.status_to_dict(status)
    assert data["errors"] == ["Media not loaded"]
    assert data["tape_width"] == 0
    assert data["ready"] is False
    assert data["media_error_only"] is True


def test_media_error_classification_excludes_real_faults():
    cover = ptstatus.unpack_status(build_status(err=COVER_OPENED))
    assert ptstatus.only_media_errors(cover) is False
    both = ptstatus.unpack_status(build_status(err=COVER_OPENED | MEDIA_NOT_LOADED))
    assert ptstatus.only_media_errors(both) is False


def test_declared_tape_width_rescues_unidentified_cassette():
    status = ptstatus.unpack_status(
        build_status(tape_width=0, tape_type=0x00, err=MEDIA_NOT_LOADED))
    geometry, tape_dim, overridden = labelmaker.geometry_from_status_or_override(
        status, Args(tape_width=9)
    )
    assert overridden is True
    assert geometry.tape_width_mm == 9
    assert geometry.model_code == PT_P300BT_MODEL  # model still comes from the printer
    assert tape_dim == (ptcbp.MediaType.continuous_tape, 9, 0)


def test_unidentified_cassette_without_width_explains_the_fix():
    status = ptstatus.unpack_status(
        build_status(tape_width=0, tape_type=0x00, err=MEDIA_NOT_LOADED))
    with pytest.raises(RuntimeError, match="--ignore-media-error"):
        labelmaker.geometry_from_status_or_override(status, Args())


def test_identified_cassette_is_not_overridden():
    """A real Brother cassette wins over --tape-width."""
    status = ptstatus.unpack_status(build_status(tape_width=12))
    geometry, tape_dim, overridden = labelmaker.geometry_from_status_or_override(
        status, Args(tape_width=6)
    )
    assert overridden is False
    assert geometry.tape_width_mm == 12
    assert tape_dim[1] == 12


# ── do_print_job: which faults block a print ──────────────────────────────

class RecordingConnection:
    """Accepts everything and remembers what was written."""

    def __init__(self, reply=None):
        self.written = bytearray()
        self.reply = reply

    def write(self, data):
        self.written += data

    def read(self, size):
        if self.reply is None:
            raise TimeoutError("no completion status")
        return self.reply[:size]

    def close(self):
        pass


class PrintArgs:
    def __init__(self, ignore_media_error=False):
        self.host = None
        self.tape_width = None
        self.ignore_media_error = ignore_media_error
        self.no_feed = True
        self.auto_cut = False
        self.end_margin = 0
        self.nocomp = False
        self.no_print = True  # never send the print opcode from a test


def run_job(status_bytes, ignore_media_error=False):
    status = ptstatus.unpack_status(status_bytes)
    geometry = geometry_from_model(PT_P300BT_MODEL, 12)
    conn = RecordingConnection()
    labelmaker.do_print_job(
        conn, PrintArgs(ignore_media_error), bytes(geometry.bytes_per_line * 4),
        status=status, geometry=geometry,
        tape_dim=(ptcbp.MediaType.laminated, 12, 0), readback=False,
    )
    return conn


def test_ready_printer_receives_the_job():
    conn = run_job(build_status())
    assert conn.written, "a ready printer must be sent the raster data"


def test_real_fault_blocks_the_job():
    with pytest.raises(labelmaker.PrinterNotReady, match="Cover opened"):
        run_job(build_status(err=COVER_OPENED))


def test_real_fault_is_not_excused_by_the_media_override():
    """--ignore-media-error must never wave through a genuine fault."""
    with pytest.raises(labelmaker.PrinterNotReady, match="Cover opened"):
        run_job(build_status(err=COVER_OPENED), ignore_media_error=True)
    with pytest.raises(labelmaker.PrinterNotReady):
        run_job(build_status(err=COVER_OPENED | MEDIA_NOT_LOADED),
                ignore_media_error=True)


def test_media_error_blocks_without_the_override_and_names_the_fix():
    with pytest.raises(labelmaker.PrinterNotReady, match="--ignore-media-error"):
        run_job(build_status(tape_width=0, tape_type=0x00, err=MEDIA_NOT_LOADED))


def test_media_error_is_excused_with_the_override():
    conn = run_job(build_status(tape_width=0, tape_type=0x00,
                                err=MEDIA_NOT_LOADED), ignore_media_error=True)
    assert conn.written, "the job must be sent once the media error is excused"


def test_refusal_raises_instead_of_exiting():
    """do_print_job is a library function: it must not call sys.exit()."""
    with pytest.raises(labelmaker.PrinterNotReady):
        run_job(build_status(err=COVER_OPENED))


# ── Waiting for the printer to finish a job ───────────────────────────

class ScriptedConnection(RecordingConnection):
    """Replays status frames; an exception in the script is raised instead."""

    def __init__(self, *replies):
        super().__init__()
        self.replies = list(replies)
        self.reads = 0

    def read(self, size):
        self.reads += 1
        if not self.replies:
            raise TimeoutError("nothing more to read")
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def notification(status_type, err=0):
    frame = bytearray(build_status(err=err))
    frame[ptstatus.StatusRegister.status_type.offset] = status_type
    return bytes(frame)


PHASE_CHANGE, COMPLETED, ERROR, POWER_OFF = 0x06, 0x01, 0x02, 0x04


def test_waits_past_the_phase_change_until_completion():
    conn = ScriptedConnection(notification(PHASE_CHANGE), TimeoutError("quiet"),
                              notification(PHASE_CHANGE), notification(COMPLETED))
    assert labelmaker.wait_for_print_completion(conn, PrintArgs()) is True
    assert conn.reads == 4


@pytest.mark.parametrize("frame", [
    notification(ERROR, err=COVER_OPENED),
    notification(PHASE_CHANGE, err=COVER_OPENED),
    notification(ERROR),
    notification(POWER_OFF),
])
def test_faults_during_the_job_are_reported(frame):
    with pytest.raises(labelmaker.PrintFailed):
        labelmaker.wait_for_print_completion(ScriptedConnection(frame), PrintArgs())


def test_third_party_cassette_is_not_a_fault_with_the_override():
    conn = ScriptedConnection(notification(PHASE_CHANGE, err=MEDIA_NOT_LOADED),
                              notification(COMPLETED, err=MEDIA_NOT_LOADED))
    args = PrintArgs(ignore_media_error=True)
    assert labelmaker.wait_for_print_completion(conn, args) is True


def test_override_does_not_excuse_other_faults():
    conn = ScriptedConnection(
        notification(ERROR, err=MEDIA_NOT_LOADED | COVER_OPENED))
    with pytest.raises(labelmaker.PrintFailed):
        labelmaker.wait_for_print_completion(
            conn, PrintArgs(ignore_media_error=True))


@pytest.mark.parametrize("replies, timeout", [
    ([], 0.05),                              # silent printer
    ([b"garbage" * 4 + b"xxxx"], 5),         # out-of-sync frame
    ([ConnectionError("dropped")], 5),       # link lost
])
def test_missing_confirmation_is_not_a_failure(replies, timeout, capsys):
    conn = ScriptedConnection(*replies)
    assert labelmaker.wait_for_print_completion(
        conn, PrintArgs(), timeout=timeout) is False
    assert "may still be coming out" in capsys.readouterr().out


def printing_job(conn, host):
    args = PrintArgs()
    args.host = host
    args.no_print = False
    geometry = geometry_from_model(PT_P300BT_MODEL, 12)
    labelmaker.do_print_job(
        conn, args, bytes(geometry.bytes_per_line * 4),
        status=ptstatus.unpack_status(build_status()), geometry=geometry,
        tape_dim=(ptcbp.MediaType.laminated, 12, 0), readback=True,
    )


def test_bluetooth_job_waits_for_completion():
    conn = ScriptedConnection(notification(PHASE_CHANGE), notification(COMPLETED))
    printing_job(conn, host=None)
    assert conn.reads == 2


def test_network_job_keeps_the_single_read():
    conn = ScriptedConnection(notification(PHASE_CHANGE), notification(COMPLETED))
    printing_job(conn, host="192.0.2.1")
    assert conn.reads == 1


# ── Model registry, and the printers a config file can add ───────────────

@pytest.fixture(autouse=True)
def restore_model_registry():
    """Config-defined printers must not leak between tests."""
    yield
    profiles.reset_models()


def test_config_can_add_a_printer():
    profiles.load_models_from_config({"printers": {"PT-P700": {
        "label": "PT-P700", "model_code": "0x67", "total_pins": 128,
        "connection": "serial", "feed_dot_mm": 0.1411,
        "tape_widths": {"6": 32, "12": 76, "24": 128},
    }}})
    assert "pt-p700" in profiles.model_keys()
    code = profiles.model_code_from_name("pt-p700")
    assert code == 0x67
    assert profiles.supported_tape_widths(code) == (6, 12, 24)
    geometry = profiles.geometry_from_model(code, 24)
    assert geometry.model_name == "PT-P700"
    assert geometry.printable_height == 128
    assert geometry.total_pins == 128


def test_config_can_override_a_builtin_field_only():
    """Calibrating feed_dot_mm must not require restating the whole model."""
    before = profiles.geometry_from_model(PT_P300BT_MODEL, 12)
    profiles.load_models_from_config(
        {"printers": {"pt-p300bt": {"feed_dot_mm": 0.1411}}})
    after = profiles.geometry_from_model(PT_P300BT_MODEL, 12)
    assert before.feed_dot_mm != after.feed_dot_mm == 0.1411
    assert after.printable_height == before.printable_height
    assert after.total_pins == before.total_pins


def test_config_printer_entries_are_validated():
    bad = [
        ({"total_pins": 128}, "tape_widths"),                 # no widths
        ({"tape_widths": {"12": 64}}, "total_pins"),          # no head width
        ({"total_pins": 100, "tape_widths": {"12": 64}}, "multiple of 8"),
        ({"total_pins": 128, "tape_widths": {"12": 999}}, "exceeds"),
        ({"total_pins": 128, "tape_widths": {}}, "non-empty"),
        ({"total_pins": 128, "tape_widths": {"12": 64},
          "feed_dot_mm": -1}, "greater than 0"),
        ({"total_pins": 128, "tape_widths": {"12": 64},
          "connection": "usb"}, "serial"),
    ]
    for definition, expected in bad:
        with pytest.raises(ValueError, match=expected):
            profiles.load_models_from_config({"printers": {"x": definition}})


def test_config_loading_is_atomic():
    config = {"printers": {
        "pt-p300bt": {"label": "Must not leak"},
        "broken": {"total_pins": 7, "tape_widths": {"12": 6}},
    }}
    with pytest.raises(ValueError, match="multiple of 8"):
        profiles.load_models_from_config(config)
    assert profiles.model_label(PT_P300BT_MODEL) == "PT-P300BT"


@pytest.mark.parametrize("field,value", [
    ("total_pins", 128.9),
    ("model_code", 85.9),
    ("model_code", 256),
])
def test_config_rejects_fractional_or_out_of_range_whole_fields(field, value):
    definition = {
        "total_pins": 128,
        "model_code": 85,
        "tape_widths": {"12": 64},
        field: value,
    }
    with pytest.raises(ValueError, match=field):
        profiles.load_models_from_config({"printers": {"x": definition}})


def test_config_rejects_fractional_printable_height():
    with pytest.raises(ValueError, match="tape_widths height"):
        profiles.load_models_from_config({"printers": {"x": {
            "total_pins": 128, "tape_widths": {"12": 64.9},
        }}})


def test_config_notes_are_ignored():
    added = profiles.load_models_from_config(
        {"printers": {"_note": "documentation", "pt-p300bt": {"label": "Mine"}}})
    assert added == ["pt-p300bt"]
    assert profiles.model_label(PT_P300BT_MODEL) == "Mine"


def test_configured_model_label_is_used_in_status_json():
    profiles.load_models_from_config({"printers": {"pt-p700": {
        "label": "PT-P700", "model_code": "0x67", "total_pins": 128,
        "tape_widths": {"12": 76},
    }}})
    status = ptstatus.StatusRegister()
    status.model = 0x67
    assert ptstatus.status_to_dict(status)["model"] == "PT-P700"


# ── Model registry ────────────────────────────────────────────────────────

def test_model_names_map_to_codes():
    assert profiles.model_code_from_name("pt-p300bt") == PT_P300BT_MODEL
    assert profiles.model_code_from_name("PT-P950NW") == profiles.PT_P950NW_MODEL
    assert profiles.model_code_from_name("auto") is None
    with pytest.raises(ValueError, match="unknown printer"):
        profiles.model_code_from_name("ql-800")


def test_supported_widths_differ_per_model():
    assert profiles.supported_tape_widths(PT_P300BT_MODEL) == (4, 6, 9, 12)
    assert 24 in profiles.supported_tape_widths(profiles.PT_P950NW_MODEL)
    assert 24 not in profiles.supported_tape_widths(PT_P300BT_MODEL)


def test_model_geometry_differs():
    p300 = profiles.geometry_from_model(PT_P300BT_MODEL, 12)
    p950 = profiles.geometry_from_model(profiles.PT_P950NW_MODEL, 12)
    assert p300.total_pins == 128 and p950.total_pins == 560
    assert p950.printable_height > p300.printable_height


def test_config_rejects_a_model_code_another_printer_uses():
    """Lookup by code returns the first match, so duplicates print wrong."""
    config = {"printers": {
        "one": {"model_code": "0x50", "total_pins": 128, "tape_widths": {"12": 76}},
        "two": {"model_code": "0x50", "total_pins": 64, "tape_widths": {"12": 60}},
    }}
    with pytest.raises(ValueError, match="already used"):
        profiles.refresh_models(config)
    assert profiles.model_keys() == ["pt-p300bt", "pt-p950nw"]


def test_config_rejects_a_label_another_printer_uses():
    """Duplicate labels collapse the GUI's label-to-model mapping."""
    config = {"printers": {
        "one": {"label": "Mine", "total_pins": 128, "tape_widths": {"12": 76}},
        "two": {"label": "Mine", "total_pins": 64, "tape_widths": {"12": 60}},
    }}
    with pytest.raises(ValueError, match="already used"):
        profiles.refresh_models(config)


def test_redefining_a_builtin_is_not_a_collision():
    """The documented calibration workflow keeps the code and label."""
    profiles.refresh_models({"printers": {"pt-p300bt": {"feed_dot_mm": 0.1411}}})
    assert profiles.model_label(PT_P300BT_MODEL) == "PT-P300BT"


def test_codeless_printers_get_distinct_private_codes():
    """hash() is salted per process, so codes are allocated by scanning."""
    profiles.refresh_models({"printers": {
        "a": {"total_pins": 64, "tape_widths": {"12": 60}},
        "b": {"total_pins": 64, "tape_widths": {"12": 60}},
    }})
    codes = [code for _k, code, _l, _c in profiles.model_choices()]
    assert len(set(codes)) == len(codes)
    assert sorted(codes)[-2:] == [0x100, 0x101]  # outside the one-byte range


def test_re_registering_keeps_an_assigned_private_code():
    profiles.register_model("mine", {"total_pins": 64, "tape_widths": {"12": 60}})
    first = profiles.model_code_for_key("mine")
    profiles.register_model("mine", {"feed_dot_mm": 0.15})
    assert profiles.model_code_for_key("mine") == first


def test_default_model_follows_a_config_model_code_override():
    """DEFAULT_MODEL is a constant; the live code has to be looked up."""
    profiles.refresh_models({"printers": {"pt-p300bt": {"model_code": "0x99"}}})
    assert profiles.default_model_code() == 0x99
    assert profiles.geometry_from_model(profiles.default_model_code(), 12)
    assert profiles.model_code_for_key("pt-p950nw") == profiles.PT_P950NW_MODEL


def test_refresh_models_is_atomic_for_concurrent_readers():
    """The GUI reloads the registry from a preview thread while Tk reads it."""
    config = {"printers": {"extra": {"total_pins": 64,
                                     "tape_widths": {"6": 32, "12": 60}}}}
    profiles.refresh_models(config)
    expected = set(profiles.model_keys())
    problems = []
    stop = threading.Event()

    def reload_registry():
        while not stop.is_set():
            profiles.refresh_models(config)

    def read_registry():
        while not stop.is_set():
            try:
                if set(profiles.model_keys()) != expected:
                    problems.append("partial registry")
                for key, code, _label, _conn in profiles.model_choices():
                    profiles.supported_tape_widths(code)
                    profiles.model_code_from_name(key)
            except Exception as e:  # RuntimeError, ValueError, ...
                problems.append(repr(e))

    threads = ([threading.Thread(target=reload_registry) for _ in range(2)]
               + [threading.Thread(target=read_registry) for _ in range(2)])
    for t in threads:
        t.start()
    time.sleep(0.5)
    stop.set()
    for t in threads:
        t.join()
    assert problems == []
