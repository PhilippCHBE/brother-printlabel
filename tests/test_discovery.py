"""The Linux hint that lists the steps to set up a Bluetooth printer."""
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
    assert hint.startswith("No Bluetooth printer is set up")
    assert "Install the rfcomm tool" not in hint
    assert "usermod" not in hint
    assert "  3. Create the serial device: sudo rfcomm bind 0 <MAC>" in hint
    assert "  4. Check with: printlabel --status" in hint


def test_hint_starts_with_the_missing_tool_and_names_the_group(monkeypatch):
    fake_linux(monkeypatch, rfcomm_tool=False, group="uucp")
    hint = discovery.bluetooth_setup_hint()
    assert "  1. Install the rfcomm tool, which is missing" in hint
    assert "  4. Create the serial device: sudo rfcomm bind 0 <MAC>" in hint
    assert "  5. Allow yourself to use it: sudo usermod -aG uucp" in hint
    assert "  6. Check with: printlabel --status" in hint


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
