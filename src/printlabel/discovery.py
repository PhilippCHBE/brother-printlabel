"""Finding a printer on serial and Bluetooth ports."""
import platform
import re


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
    print("1. Turn on the printer.")
    print("2. Hold the Bluetooth button until the Bluetooth LED blinks.")
    if system == "windows":
        print("3. Open Windows Settings > Bluetooth & devices > Add device.")
        print("4. Select the PT-P300BT device and wait until Windows creates a COM port.")
        print("5. Run: python printlabel.py --list-printers")
    elif system == "linux":
        print("3. Pair with your desktop Bluetooth settings or bluetoothctl.")
        print("4. Bind an RFCOMM device, for example: sudo rfcomm bind 0 <MAC>")
        print("5. Run: python printlabel.py --list-printers")
    else:
        print("3. Pair using your operating system Bluetooth settings.")
        print("4. Run: python printlabel.py --list-printers")
