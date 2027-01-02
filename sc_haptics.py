"""Steam Controller & 2026 IBEX BLE HID haptics (adapted from WinCurl 3 sc_haptics.py)."""

import glob
import os
import queue
import struct
import sys
import threading
import time

try:
    import fcntl
except ImportError:
    fcntl = None

# Steam Controller Vendor/Product IDs
VALVE_VID = 0x28DE
SC_WIRED_PID = 0x1102
SC_WIRELESS_PID = 0x1142
SC_BLE_PID = 0x1304

STEAM_PAD_LEFT = 0
STEAM_PAD_RIGHT = 1
STEAM_PAD_BOTH = 2

_IOC_NRBITS = 8
_IOC_TYPEBITS = 8
_IOC_SIZEBITS = 14
_IOC_NRSHIFT = 0
_IOC_TYPESHIFT = _IOC_NRSHIFT + _IOC_NRBITS
_IOC_SIZESHIFT = _IOC_TYPESHIFT + _IOC_TYPEBITS
_IOC_DIRSHIFT = _IOC_SIZESHIFT + _IOC_SIZEBITS
_IOC_WRITE = 1
_IOC_READ = 2


def _IOC(direction, typ, nr, size):
    return (direction << _IOC_DIRSHIFT) | (typ << _IOC_TYPESHIFT) | (nr << _IOC_NRSHIFT) | (size << _IOC_SIZESHIFT)


def _IOR(typ, nr, size):
    return _IOC(_IOC_READ, typ, nr, size)


def _IOW(typ, nr, size):
    return _IOC(_IOC_WRITE, typ, nr, size)


HIDIOCGRAWINFO = _IOR(ord("H"), 0x03, 8)


def HIDIOCSFEATURE(length):
    return _IOW(ord("H"), 0x06, length)


class SteamControllerHaptics:
    """Thread-safe hidraw haptic driver for Steam Controller (USB, Dongle & IBEX BLE)."""

    def __init__(self):
        self.fds = []
        self.queue = queue.Queue(maxsize=100)
        self._last_grind_t = 0.0
        if fcntl is not None and sys.platform.startswith("linux"):
            self._find_steam_controller()
        if self.fds:
            threading.Thread(target=self._haptic_worker, daemon=True).start()

    def _find_steam_controller(self):
        try:
            for dev in glob.glob("/dev/hidraw*"):
                try:
                    fd = os.open(dev, os.O_RDWR | os.O_NONBLOCK)
                    info = fcntl.ioctl(fd, HIDIOCGRAWINFO, struct.pack("Ihh", 0, 0, 0))
                    _bustype, vendor, product = struct.unpack("Ihh", info)
                    vendor &= 0xFFFF
                    product &= 0xFFFF
                    if vendor == VALVE_VID and product in (SC_WIRED_PID, SC_WIRELESS_PID, SC_BLE_PID):
                        self.fds.append((fd, product))
                    else:
                        os.close(fd)
                except Exception:
                    pass
        except Exception:
            pass

    def connected(self):
        return bool(self.fds)

    def close(self):
        for fd, _ in self.fds:
            try:
                os.close(fd)
            except Exception:
                pass
        self.fds = []

    def _haptic_worker(self):
        while self.fds:
            try:
                item = self.queue.get(timeout=1.0)
                if isinstance(item, (float, int)):
                    time.sleep(item)
                    self.queue.task_done()
                    continue

                pad, duration_us, interval_us, count, gain = item
                for fd, product in self.fds:
                    try:
                        if product == SC_BLE_PID:
                            report = bytearray(
                                [
                                    0x81,
                                    pad,
                                    duration_us & 0xFF,
                                    (duration_us >> 8) & 0xFF,
                                    interval_us & 0xFF,
                                    (interval_us >> 8) & 0xFF,
                                    count & 0xFF,
                                    (count >> 8) & 0xFF,
                                ]
                            )
                            buf = bytearray(65)
                            buf[: len(report)] = report
                            os.write(fd, buf)
                        else:
                            report = bytearray(
                                [
                                    0x00,
                                    0x8F,
                                    8,
                                    pad,
                                    duration_us & 0xFF,
                                    (duration_us >> 8) & 0xFF,
                                    interval_us & 0xFF,
                                    (interval_us >> 8) & 0xFF,
                                    count & 0xFF,
                                    (count >> 8) & 0xFF,
                                    gain & 0xFF,
                                ]
                            )
                            buf = bytearray(65)
                            buf[: len(report)] = report
                            try:
                                os.write(fd, buf)
                            except Exception:
                                if fcntl is not None:
                                    fcntl.ioctl(fd, HIDIOCSFEATURE(65), buf)
                    except Exception:
                        pass
                self.queue.task_done()
            except queue.Empty:
                continue
            except Exception:
                pass

    def pulse(self, pad, duration_us, interval_us=0, count=1, gain=0):
        if not self.fds:
            return
        try:
            self.queue.put_nowait((pad, int(duration_us), int(interval_us), int(count), int(gain)))
        except queue.Full:
            pass

    def pulse_pop(self):
        self.pulse(STEAM_PAD_RIGHT, 18000, 0, 1, 0)

    def pulse_land(self):
        self.pulse(STEAM_PAD_BOTH, 24000, 0, 1, 0)

    def pulse_grind(self):
        now = time.monotonic()
        if now - self._last_grind_t >= 0.08:
            self._last_grind_t = now
            self.pulse(STEAM_PAD_LEFT, 9000, 0, 1, 0)

    def pulse_collision(self, intensity=1.0):
        dur = max(18000, min(65000, int(28000 + 32000 * intensity)))
        self.pulse(STEAM_PAD_BOTH, dur, 0, 1, 0)


_haptics = None


def get_haptics():
    global _haptics
    if _haptics is None:
        _haptics = SteamControllerHaptics()
    return _haptics
