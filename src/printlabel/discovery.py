"""Finding a printer on serial and Bluetooth ports."""
import errno
import glob
import os
import platform
import re
import shutil


def looks_like_serial_port(value):
    if not value:
        return False
    normalized = value.lower()
    return (
        normalized == "none" or
        re.match(r"^com\d+$", normalized) is not None or
        normalized.startswith("/dev/") or
        normalized.startswith("rfcomm") or
        normalized.startswith("tty")
    )


def list_serial_printers():
    try:
        from serial.tools import list_ports
    except Exception:
        return []

    candidates = []
    for port in list_ports.comports():
        text = " ".join(
            str(part) for part in (port.device, port.description, port.hwid, getattr(port, "manufacturer", ""))
            if part
        )
        lower = text.lower()
        # Strong: the port names the printer itself. Weak: any Bluetooth/RFCOMM
        # serial port (Windows lists one generic entry per paired device).
        is_strong = any(token in lower for token in ("pt-p300", "p-touch", "brother"))
        is_weak = any(token in lower for token in ("bthenum", "rfcomm"))
        candidates.append({
            "device": port.device,
            "description": port.description or "",
            "hwid": port.hwid or "",
            "matched": is_strong,
            "bluetooth": is_weak,
        })
    return candidates


def windows_bluetooth_printer_macs(device_name="PT-P300BT"):
    """Return the MAC addresses of paired Bluetooth devices matching device_name.

    Reads HKLM\\SYSTEM\\...\\BTHPORT\\Parameters\\Devices, where Windows stores
    each paired device under its MAC with the advertised name. No admin rights
    required. Returns [] on other platforms or when nothing matches.
    """
    if platform.system().lower() != "windows":
        return []
    try:
        import winreg
    except ImportError:
        return []
    macs = []
    try:
        devices_key = winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SYSTEM\CurrentControlSet\Services\BTHPORT\Parameters\Devices",
        )
    except OSError:
        return []
    with devices_key:
        index = 0
        while True:
            try:
                mac = winreg.EnumKey(devices_key, index)
            except OSError:
                break
            index += 1
            try:
                with winreg.OpenKey(devices_key, mac) as device_key:
                    name_bytes, _ = winreg.QueryValueEx(device_key, "Name")
            except OSError:
                continue
            name = bytes(name_bytes).split(b"\x00")[0].decode("utf-8", "ignore")
            if device_name.lower() in name.lower():
                macs.append(mac.upper())
    return macs


def windows_pairing_state():
    """Whether Windows is ready for a Bluetooth printer: (state, port).

    "ready"     a serial port belongs to a printer; port names it
    "no-port"   a printer is paired but has no serial port
    "unpaired"  neither
    None        not Windows

    Any P-touch counts ("PT-" in the name), not only the PT-P300BT.
    """
    if platform.system().lower() != "windows":
        return None, None
    macs = windows_bluetooth_printer_macs("PT-")
    for port in list_serial_printers():
        hwid = (port["hwid"] or "").upper()
        if port["matched"] or any(mac in hwid for mac in macs):
            return "ready", port["device"]
    return ("no-port" if macs else "unpaired"), None


def bluetooth_setup_hint():
    """On Linux, say what is missing before a Bluetooth printer can be used.

    The printer is reached through a /dev/rfcomm device that the user binds
    to the paired printer. Returns None when one exists, and on platforms
    that work differently (Windows, macOS, WSL with its /dev/ttyS ports).
    """
    if not _is_native_linux() or glob.glob("/dev/rfcomm*"):
        return None
    steps, bind_step = linux_setup_steps()
    lines = ["No Bluetooth printer is connected: there is no /dev/rfcomm device. To set one up:"]
    lines += [f"  {number}. {step}" for number, step in enumerate(steps, 1)]
    lines.append(
        "The device is gone after a restart. For a printer that is already paired, "
        f"repeat step {bind_step} only."
    )
    return "\n".join(lines)


def missing_rfcomm_device_hint(port):
    """Explain a named /dev/rfcomm port that does not exist, or return None."""
    if not _is_native_linux() or not str(port).startswith("/dev/rfcomm") or os.path.exists(port):
        return None
    hint = bluetooth_setup_hint()
    if hint:
        return f"The serial device {port} does not exist. {hint}"
    bound = ", ".join(sorted(glob.glob("/dev/rfcomm*")))
    return f"The serial device {port} does not exist. Bound devices: {bound}."


def serial_permission_hint(port, error):
    """Explain "Permission denied" on a serial device, or return None.

    Only on POSIX systems: there the cause is the group that owns the device.
    On Windows the same error number means the port is in use.
    """
    if os.name != "posix" or getattr(error, "errno", None) != errno.EACCES:
        return None
    message = f'No permission to open the serial port "{port}".'
    try:
        import grp
        import pwd
        group = grp.getgrgid(os.stat(port).st_gid)
        user = pwd.getpwuid(os.getuid())
        active = set(os.getgroups()) | {os.getegid()}
    except (ImportError, OSError, KeyError):
        return f"{message} Check which group owns it (ls -l {port}) and join that group."
    if group.gr_gid == 0 or group.gr_gid in active:
        # Joining root's group is no advice to give, and a session that already
        # has the group is kept out by the device's mode, not by membership.
        return f"{message} Check its owner and permissions: ls -l {port}"
    relogin = (
        "log out and in again; a new terminal is not enough. "
        f'For the current terminal alone, "newgrp {group.gr_name}" works at once.'
    )
    if user.pw_name in group.gr_mem or user.pw_gid == group.gr_gid:
        return (
            f"{message} You are in its group {group.gr_name}, but this session started "
            f"before you were added: {relogin}"
        )
    return (
        f"{message} It belongs to the group {group.gr_name}. Join it with: "
        f'sudo usermod -aG {group.gr_name} "$USER", then {relogin}'
    )


def _is_native_linux():
    return platform.system().lower() == "linux" and "microsoft" not in platform.release().lower()


def linux_setup_steps():
    """The steps from a new printer to a working /dev/rfcomm device.

    Returns the steps and the number of the one that binds the device.
    """
    steps = []
    if shutil.which("rfcomm") is None:
        steps.append(
            "Install the rfcomm tool, which is missing "
            "(Debian/Ubuntu: sudo apt install bluez; Arch: sudo pacman -S bluez-deprecated-tools)."
        )
    steps += [
        "Switch the printer on and hold its Bluetooth button until the LED blinks.",
        "Pair it in the desktop's Bluetooth settings, or with bluetoothctl "
        "(scan on, pair <MAC>, trust <MAC>). The printer is listed as PT-P300BT with digits; "
        '"bluetoothctl devices" shows its MAC address.',
        "Create the serial device: sudo rfcomm bind 0 <MAC>",
    ]
    bind_step = len(steps)
    group = _serial_group_to_join()
    if group:
        steps.append(
            f'Allow yourself to use it: sudo usermod -aG {group} "$USER", then log out and '
            "in again (a new terminal is not enough)."
        )
    steps.append(
        'Check with: printlabel --status (print-label --status after setup.sh), '
        'or "Check printer" in the GUI.'
    )
    return steps, bind_step


def _serial_group_to_join():
    """Name the group that owns serial devices if the user is not in it.

    The /dev/rfcomm device does not exist yet, so /dev/ttyS0 stands in for it:
    udev gives both the same group (dialout on Debian, uucp on Arch).
    """
    try:
        import grp
        gid = os.stat("/dev/ttyS0").st_gid
        if gid == 0 or os.geteuid() == 0 or gid in os.getgroups():
            return None
        return grp.getgrgid(gid).gr_name
    except (ImportError, OSError, KeyError, AttributeError):
        return None


def auto_detect_comport():
    candidates = list_serial_printers()
    strong = [port for port in candidates if port["matched"]]
    if len(strong) == 1:
        return strong[0]["device"]
    if len(strong) > 1:
        devices = ", ".join(port["device"] for port in strong)
        raise RuntimeError(f"Multiple Brother/P-touch serial ports found: {devices}. Use --comport.")
    # Windows: match the COM port against the MAC of the paired printer.
    # The outgoing RFCOMM port's hwid embeds the remote device address, which
    # uniquely identifies the printer even among many generic Bluetooth ports.
    macs = windows_bluetooth_printer_macs()
    if macs:
        by_mac = [
            port for port in candidates
            if any(mac in (port["hwid"] or "").upper() for mac in macs)
        ]
        if len(by_mac) == 1:
            return by_mac[0]["device"]
        if len(by_mac) > 1:
            devices = ", ".join(port["device"] for port in by_mac)
            raise RuntimeError(
                f"Multiple COM ports match the paired PT-P300BT: {devices}. Use --comport."
            )
    weak = [port for port in candidates if port["bluetooth"]]
    if len(weak) == 1:
        return weak[0]["device"]
    if len(candidates) == 1:
        return candidates[0]["device"]
    hint = bluetooth_setup_hint()
    if hint:
        # Linux lists /dev/ttyS0-31 whether or not anything is attached, so
        # naming the ports would bury the actual cause.
        raise RuntimeError(
            f"{hint}\nFor another serial port use --comport, for a network printer --host."
        )
    if candidates:
        devices = ", ".join(port["device"] for port in candidates)
        raise RuntimeError(
            f"No unique Brother/P-touch port found. Available serial ports: {devices}. "
            'Use --comport, or set "serial_port" in the config file.'
        )
    raise RuntimeError("No serial printer port found. Pair the Bluetooth printer or set --host for network printing.")


def print_printer_list(config):
    print("Serial printers / ports:")
    ports = list_serial_printers()
    if ports:
        for port in ports:
            marker = "*" if port["matched"] else "-"
            details = " ".join(part for part in (port["description"], port["hwid"]) if part)
            print(f"  {marker} {port['device']}  {details}".rstrip())
    else:
        print("  (none found)")
    if config.get("host"):
        tcp_port = config.get("tcp_port", 9100)
        print("Configured network printer:")
        print(f"  {config['host']}:{tcp_port}")


def print_pairing_help():
    system = platform.system().lower()
    print("Pairing help for Brother PT-P300BT")
    if system != "linux":
        print("1. Turn on the printer.")
        print("2. Hold the Bluetooth button until the Bluetooth LED blinks.")
    if system == "windows":
        print("3. Open Windows Settings > Bluetooth & devices > Add device.")
        print("4. Select the PT-P300BT device and wait until Windows creates a COM port.")
        print("5. Run: printlabel --list-printers")
    elif system == "linux":
        steps, bind_step = linux_setup_steps()
        for number, step in enumerate(steps, 1):
            print(f"{number}. {step}")
        print(f"The serial device is gone after a restart: repeat step {bind_step} then.")
        return
    else:
        print("3. Pair using your operating system Bluetooth settings.")
        print("4. Run: printlabel --list-printers")
