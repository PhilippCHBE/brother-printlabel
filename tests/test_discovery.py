"""The Linux hint that lists the steps to set up a Bluetooth printer."""
import os

import pytest

from printlabel import discovery


def fake_linux(monkeypatch, *, rfcomm_devices=(), rfcomm_tool=True, release="6.9.0", group=None):
    monkeypatch.setattr(discovery.platform, "system", lambda: "Linux")
    monkeypatch.setattr(discovery.platform, "release", lambda: release)
    monkeypatch.setattr(discovery.glob, "glob", lambda pattern: list(rfcomm_devices))
    monkeypatch.setattr(
        discovery.shutil, "which", lambda name: "/usr/bin/rfcomm" if rfcomm_tool else None
    )
    monkeypatch.setattr(discovery, "_serial_group_to_join", lambda: group)


def test_no_hint_outside_linux(monkeypatch):
    monkeypatch.setattr(discovery.platform, "system", lambda: "Windows")
    assert discovery.bluetooth_setup_hint() is None


def test_no_hint_on_wsl(monkeypatch):
    fake_linux(monkeypatch, release="5.15.167.4-microsoft-standard-WSL2")
    assert discovery.bluetooth_setup_hint() is None


def test_no_hint_when_a_device_is_bound(monkeypatch):
    fake_linux(monkeypatch, rfcomm_devices=["/dev/rfcomm0"])
    assert discovery.bluetooth_setup_hint() is None


def test_hint_lists_the_steps(monkeypatch):
    fake_linux(monkeypatch)
    hint = discovery.bluetooth_setup_hint()
    assert hint.startswith("No Bluetooth printer is connected")
    assert "Install the rfcomm tool" not in hint
    assert "usermod" not in hint
    assert "  3. Create the serial device: sudo rfcomm bind 0 <MAC>" in hint
    assert "  4. Check with: printlabel --status" in hint
    assert hint.endswith("repeat step 3 only.")


def test_hint_starts_with_the_missing_tool_and_names_the_group(monkeypatch):
    fake_linux(monkeypatch, rfcomm_tool=False, group="uucp")
    hint = discovery.bluetooth_setup_hint()
    assert "  1. Install the rfcomm tool, which is missing" in hint
    assert "  4. Create the serial device: sudo rfcomm bind 0 <MAC>" in hint
    assert "  5. Allow yourself to use it: sudo usermod -aG uucp" in hint
    assert "  6. Check with: printlabel --status" in hint
    assert hint.endswith("repeat step 4 only.")


def test_named_rfcomm_device_that_does_not_exist(monkeypatch):
    fake_linux(monkeypatch)
    monkeypatch.setattr(discovery.os.path, "exists", lambda path: False)
    hint = discovery.missing_rfcomm_device_hint("/dev/rfcomm0")
    assert hint.startswith("The serial device /dev/rfcomm0 does not exist. No Bluetooth printer")
    assert discovery.missing_rfcomm_device_hint("/dev/ttyUSB0") is None
    assert discovery.missing_rfcomm_device_hint("COM7") is None


def test_named_rfcomm_device_next_to_a_bound_one(monkeypatch):
    fake_linux(monkeypatch, rfcomm_devices=["/dev/rfcomm1"])
    monkeypatch.setattr(discovery.os.path, "exists", lambda path: path == "/dev/rfcomm1")
    assert discovery.missing_rfcomm_device_hint("/dev/rfcomm1") is None
    assert discovery.missing_rfcomm_device_hint("/dev/rfcomm0") == (
        "The serial device /dev/rfcomm0 does not exist. Bound devices: /dev/rfcomm1."
    )


def test_pairing_help_on_linux_uses_the_same_steps(monkeypatch, capsys):
    fake_linux(monkeypatch, rfcomm_tool=False, group="dialout")
    discovery.print_pairing_help()
    out = capsys.readouterr().out
    assert "1. Install the rfcomm tool" in out
    assert "5. Allow yourself to use it: sudo usermod -aG dialout" in out
    assert "repeat step 4" in out
    assert "printlabel.py" not in out


def test_auto_detection_reports_the_steps_instead_of_the_port_list(monkeypatch):
    fake_linux(monkeypatch, rfcomm_tool=False)
    ports = [
        {"device": f"/dev/ttyS{n}", "description": "n/a", "hwid": "n/a",
         "matched": False, "bluetooth": False}
        for n in range(4)
    ]
    monkeypatch.setattr(discovery, "list_serial_printers", lambda: ports)
    with pytest.raises(RuntimeError) as error:
        discovery.auto_detect_comport()
    message = str(error.value)
    assert "Install the rfcomm tool" in message
    assert "/dev/ttyS1" not in message
    assert "--comport" in message and "--host" in message


def test_permission_hint_only_for_permission_errors():
    assert discovery.serial_permission_hint("/dev/rfcomm0", OSError(2, "No such file")) is None
    assert discovery.serial_permission_hint("/dev/rfcomm0", RuntimeError("x")) is None


posix_only = pytest.mark.skipif(os.name != "posix", reason="groups own serial devices on POSIX only")


@posix_only
def test_permission_hint_when_the_session_already_has_the_group(tmp_path):
    device = tmp_path / "rfcomm0"
    device.write_bytes(b"")
    hint = discovery.serial_permission_hint(str(device), PermissionError(13, "Permission denied"))
    assert hint.endswith(f"Check its owner and permissions: ls -l {device}")
    assert "usermod" not in hint and "newgrp" not in hint


@posix_only
def test_permission_hint_does_not_suggest_joining_root(tmp_path, monkeypatch):
    import grp
    from types import SimpleNamespace

    device = tmp_path / "rfcomm0"
    device.write_bytes(b"")
    monkeypatch.setattr(
        grp, "getgrgid", lambda gid: SimpleNamespace(gr_name="root", gr_gid=0, gr_mem=[])
    )
    hint = discovery.serial_permission_hint(str(device), PermissionError(13, "Permission denied"))
    assert "usermod" not in hint and "ls -l" in hint


@posix_only
def test_permission_hint_for_a_member_whose_session_is_older(tmp_path, monkeypatch):
    import grp
    import pwd
    from types import SimpleNamespace

    device = tmp_path / "rfcomm0"
    device.write_bytes(b"")
    me = pwd.getpwuid(os.getuid()).pw_name
    monkeypatch.setattr(
        grp, "getgrgid", lambda gid: SimpleNamespace(gr_name="uucp", gr_gid=-1, gr_mem=[me])
    )
    hint = discovery.serial_permission_hint(str(device), PermissionError(13, "Permission denied"))
    assert "You are in its group uucp" in hint
    assert "a new terminal is not enough" in hint
    assert "newgrp" in hint


@posix_only
def test_permission_hint_names_the_group_to_join(tmp_path, monkeypatch):
    import grp
    from types import SimpleNamespace

    device = tmp_path / "rfcomm0"
    device.write_bytes(b"")
    monkeypatch.setattr(
        grp, "getgrgid", lambda gid: SimpleNamespace(gr_name="uucp", gr_gid=-1, gr_mem=[])
    )
    hint = discovery.serial_permission_hint(str(device), PermissionError(13, "Permission denied"))
    assert 'sudo usermod -aG uucp "$USER"' in hint
    assert '"newgrp uucp"' in hint


def test_permission_problem_is_not_retried(monkeypatch):
    from printlabel.printer import connection

    attempts = []

    def denied(port, **kwargs):
        attempts.append(port)
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(connection.serial, "Serial", denied)
    monkeypatch.setattr(connection, "serial_permission_hint", lambda port, error: "join the group")
    with pytest.raises(RuntimeError, match="join the group"):
        connection.open_serial_with_retry("/dev/rfcomm0")
    assert len(attempts) == 1


@pytest.mark.parametrize("system, macs, ports, expected", [
    ("Linux", ["AABBCCDDEEFF"], [("COM3", "BTHENUM\\AABBCCDDEEFF", False)], (None, None)),
    ("Windows", [], [("COM4", "BTHENUM\\001122334455", False)], ("unpaired", None)),
    ("Windows", ["AABBCCDDEEFF"], [("COM4", "BTHENUM\\001122334455", False)], ("no-port", None)),
    ("Windows", ["AABBCCDDEEFF"], [("COM3", "BTHENUM\\aabbccddeeff_C", False)], ("ready", "COM3")),
    ("Windows", [], [("COM5", "USB Brother", True)], ("ready", "COM5")),
])
def test_windows_pairing_state(monkeypatch, system, macs, ports, expected):
    monkeypatch.setattr(discovery.platform, "system", lambda: system)
    monkeypatch.setattr(discovery, "windows_bluetooth_printer_macs", lambda _name="": macs)
    monkeypatch.setattr(discovery, "list_serial_printers", lambda: [
        {"device": device, "hwid": hwid, "matched": matched} for device, hwid, matched in ports])
    assert discovery.windows_pairing_state() == expected
