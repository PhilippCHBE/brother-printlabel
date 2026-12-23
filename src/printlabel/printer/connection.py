import socket
import time

import serial

from ..discovery import serial_permission_hint


def open_serial_with_retry(port, timeout=5, attempts=3, retry_delay=2.0):
    """Open a serial port, retrying on transient Bluetooth errors.

    The PT-P300BT virtual COM port intermittently fails with OSError 121
    ("semaphore timeout") right after the printer wakes up; a short retry
    usually succeeds.
    """
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            return serial.Serial(port, timeout=timeout, write_timeout=timeout)
        except (serial.SerialException, OSError) as e:
            last_error = e
            hint = serial_permission_hint(port, e)
            if hint:
                # Waiting does not change the user's groups, and the usual
                # advice (printer on, paired) would point the wrong way.
                raise RuntimeError(hint) from e
            if attempt < attempts:
                print(
                    f"=> Could not open {port} ({e}); "
                    f"retrying in {retry_delay:g}s (attempt {attempt}/{attempts})..."
                )
                time.sleep(retry_delay)
    raise RuntimeError(
        f'Cannot open serial port "{port}" after {attempts} attempts: {last_error}. '
        'Check that the printer is on and the Bluetooth COM port is paired.'
    ) from last_error


class PrinterConnection:
    def write(self, data):
        raise NotImplementedError

    def read(self, size):
        raise NotImplementedError

    def close(self):
        raise NotImplementedError


class SerialPrinterConnection(PrinterConnection):
    def __init__(self, port, timeout=5):
        self.port = port
        self._serial = open_serial_with_retry(port, timeout=timeout)

    def write(self, data):
        self._serial.write(data)

    def read(self, size):
        data = self._serial.read(size)
        if len(data) != size:
            raise TimeoutError(
                f"Timed out reading {size} bytes from serial printer on {self.port}."
            )
        return data

    def close(self):
        if getattr(self, "_serial", None) is not None:
            self._serial.close()
            self._serial = None


class NetworkPrinterConnection(PrinterConnection):
    def __init__(self, host, port=9100, timeout=5):
        self.host = host
        self.port = port
        self._socket = socket.create_connection((host, port), timeout=timeout)
        self._socket.settimeout(timeout)
        self._socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

    def write(self, data):
        self._socket.sendall(data)

    def read(self, size):
        chunks = []
        remaining = size
        while remaining > 0:
            chunk = self._socket.recv(remaining)
            if not chunk:
                raise ConnectionError(
                    f"Printer {self.host}:{self.port} closed the connection while reading."
                )
            chunks.append(chunk)
            remaining -= len(chunk)
        return b"".join(chunks)

    def close(self):
        if getattr(self, "_socket", None) is not None:
            self._socket.close()
            self._socket = None


def open_printer_connection(args):
    if getattr(args, "host", None):
        return NetworkPrinterConnection(args.host, getattr(args, "port", 9100))
    return SerialPrinterConnection(args.comport)
