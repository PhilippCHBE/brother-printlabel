"""The exact bytes sent to the printer must not change by accident.

The job is driven from a generated image, so no font is involved and the result
is the same on every platform. If this fails, a real printer is what can tell
whether the new stream is right: re-test on hardware before updating the hash.
"""
import hashlib
import sys

import pytest
from PIL import Image

from printlabel import cli
from printlabel import history as label_history
from printlabel.printer import job as labelmaker
from printlabel.printer.profiles import PT_P300BT_MODEL, PT_P950NW_MODEL, geometry_from_model
from printlabel.printer.protocol import ptcbp, ptstatus
from printlabel.printer.protocol.encode import read_png


class Recorder:
    def __init__(self):
        self.written = bytearray()

    def write(self, data):
        self.written += data

    def read(self, size):
        raise TimeoutError("no status in this test")


class Args:
    host = None
    tape_width = None
    ignore_media_error = False
    auto_cut = False
    end_margin = 0
    no_print = False

    def __init__(self, nocomp, no_feed):
        self.no_compression = nocomp
        self.no_feed = no_feed


def test_image(path, height):
    # Runs of white, black and a checker pattern exercise both compression paths.
    image = Image.new("1", (48, height), 1)
    for x in range(48):
        for y in range(height):
            if 8 <= x < 16 or (x >= 24 and (x + y) % 2 == 0):
                image.putpixel((x, y), 0)
    image.save(path)
    return read_png(str(path), head_pins=height)


test_image.__test__ = False


@pytest.mark.parametrize("model, width, nocomp, no_feed, expected_len, expected_sha", [
    (PT_P300BT_MODEL, 12, False, False, 275, "e1244f574bf4664bac58824427189091"),
    (PT_P300BT_MODEL, 12, True, True, 723, "9274a90a8625c978fbd1bb4d497f72bf"),
    (PT_P950NW_MODEL, 24, False, False, 275, "bf8ee96b65f7c94227921c2299eb8ca8"),
])
def test_print_job_byte_stream(tmp_path, model, width, nocomp, no_feed, expected_len, expected_sha):
    geometry = geometry_from_model(model, width)
    data = test_image(tmp_path / "pattern.png", geometry.total_pins)
    conn = Recorder()
    labelmaker.do_print_job(
        conn, Args(nocomp, no_feed), data, status=None, geometry=geometry,
        tape_dim=(ptcbp.MediaType.laminated, width, 0), readback=False,
    )
    written = bytes(conn.written)
    assert (len(written), hashlib.sha256(written).hexdigest()[:32]) == (expected_len, expected_sha)
    assert written.endswith(ptcbp.serialize_control("print"))


def test_status_frame_is_32_bytes():
    assert ptstatus.StatusRegister.status_type.offset == 18
    frame = bytearray(32)
    frame[0:4] = b"\x80\x20B0"
    assert ptstatus.unpack_status(bytes(frame)).status_type == 0


# ── The whole print path through the command line ─────────────────────

class ScriptedPrinter(Recorder):
    """Answers the status query and then plays the notifications of a job."""

    def __init__(self, *status_types):
        super().__init__()
        self.frames = [self.frame(0x00)] + [self.frame(s) for s in status_types]

    @staticmethod
    def frame(status_type):
        data = bytearray(32)
        data[0:4] = b"\x80\x20B0"
        data[4] = PT_P300BT_MODEL
        data[7] = 4
        data[10] = 12
        data[11] = 0x01
        data[ptstatus.StatusRegister.status_type.offset] = status_type
        return bytes(data)

    def read(self, size):
        if not self.frames:
            raise TimeoutError("nothing more to read")
        return self.frames.pop(0)

    def close(self):
        self.closed = True


def run_cli_print(tmp_path, monkeypatch, printer, *options):
    source = tmp_path / "pattern.png"
    test_image(source, 128)
    monkeypatch.setattr(cli, "open_printer_connection", lambda args: printer)
    monkeypatch.setattr(sys, "argv", ["printlabel", "--comport", "FAKE", "-i", str(source), *options])
    cli.main()


def history_entries():
    return label_history.load_history()


def test_cli_prints_and_records_the_job(tmp_path, monkeypatch):
    before = len(history_entries())
    printer = ScriptedPrinter(0x06, 0x01)
    run_cli_print(tmp_path, monkeypatch, printer)
    assert ptcbp.serialize_control("print") in bytes(printer.written)
    assert printer.frames == []
    assert printer.closed
    assert len(history_entries()) == before + 1


@pytest.mark.parametrize("options, stays", [((), False), (("--no-feed",), True)])
def test_cli_says_when_the_label_stays_in_the_printer(tmp_path, monkeypatch, capsys, options, stays):
    run_cli_print(tmp_path, monkeypatch, ScriptedPrinter(0x06, 0x01), *options)
    assert ("still in the printer" in capsys.readouterr().out) is stays


def test_cli_fault_exits_with_an_error_and_is_not_recorded(tmp_path, monkeypatch, capsys):
    before = len(history_entries())
    printer = ScriptedPrinter(0x06, 0x04)
    with pytest.raises(SystemExit) as stop:
        run_cli_print(tmp_path, monkeypatch, printer)
    assert stop.value.code == 1
    assert "powered off" in capsys.readouterr().out
    assert printer.closed
    assert len(history_entries()) == before
