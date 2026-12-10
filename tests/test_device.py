"""Checks the conversation with the ESP32 on recorded scans, without a window or a cable.

Run with:  uv run python tests/test_device.py
"""

import json
import os
import tempfile
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QEventLoop

from measure_qt.device import Device
from measure_qt.history import list_scans
from measure_qt.settings import Settings

RECORDINGS = Path(__file__).resolve().parent / "recordings"
os.chdir(tempfile.mkdtemp())
app = QCoreApplication([])


class Serial:
    """Stands in for the serial port: `incoming` is read by the app, `sent` is what it wrote."""

    def __init__(self) -> None:
        self.incoming: list[bytes] = []
        self.sent: list[str] = []

    def canReadLine(self) -> bool:
        return bool(self.incoming)

    def readLine(self) -> "Serial":
        self.line = self.incoming.pop(0)
        return self

    def data(self) -> bytes:
        return self.line

    def write(self, data: bytes) -> None:
        self.sent.append(data.decode().strip())

    def close(self) -> None:
        pass


def new_device(settings: Settings) -> tuple[Device, Serial]:
    device, serial = Device(settings), Serial()
    device._serial = serial
    device._set("connecting")
    feed(device, "HELLO", "OK, STOP")
    assert serial.sent == ["STOP"] and device.phase == "idle"
    return device, serial


def feed(device: Device, *lines: str) -> None:
    device._serial.incoming += [f"{line}\r\n".encode() for line in lines]
    device._read()
    while device.phase == "processing":
        app.processEvents(QEventLoop.ProcessEventsFlag.WaitForMoreEvents)


def recording(name: str) -> list[str]:
    entries = map(json.loads, (RECORDINGS / f"{name}.jsonl").read_text().splitlines())
    return [e["line"] for e in entries if e["direction"] == "rx" and e["line"] != "HELLO"]


def scan(device: Device, start, lines: list[str]) -> None:
    device._serial.sent.clear()
    start()
    assert device.phase == "scanning"
    feed(device, *lines)
    assert device._serial.sent == ["STATUS", "SCAN 4096 250"], device._serial.sent


empty, cube = recording("empty"), recording("cube")

# Calibrate, then measure the cube.
device, serial = new_device(Settings())
assert not device.calibrated
scan(device, device.scanEmpty, empty)
assert device.emptyScanned and not device.calibrated, device.message
scan(device, device.scanCube, cube)
assert device.calibrated, device.message
scan(device, device.scanBox, cube)
result = device.result
assert device.phase == "completed", device.message
assert abs(result["length"] - 8.6) < 0.3 and abs(result["height"] - 8.6) < 0.05, result

# The scan is in the history and opens with the same points and result.
cloud = device.cloud
saved = next(s for s in list_scans() if s["purpose"] == "box")
device.openScan(saved["file"], saved["time"])
assert device.opened == saved["time"] and device.phase == "idle"
assert device.result == result and device.cloud == cloud

# Damaged lines are skipped and counted, also a damaged end of the scan.
damaged = ["D,side,1", "D,side,1,x,16,900", "D,si�,1,13100,16,900", "DONE,SCAN", "DONE,SCAN,COMPLETF,1"]
scan(device, device.scanBox, cube[:-1] + damaged)
assert device.phase == "scanning"
feed(device, cube[-1])
assert device.phase == "completed" and device.message == "5 damaged lines skipped", device.message
assert device.result == result

# Stop, ESP32 error, restart of the ESP32.
scan(device, device.scanBox, cube[:500])
device.stop()
assert serial.sent[-1] == "STOP"
feed(device, "DONE,SCAN,STOPPED,14000", "OK, STOP")
assert device.phase == "idle" and device.message == "Stopped" and device.result is None
scan(device, device.scanBox, [cube[0], "ERR,INVALID_RANGE"])
assert device.phase == "idle" and "INVALID_RANGE" in device.message
scan(device, device.scanBox, [*cube[:500], "HELLO"])
assert device.phase == "disconnected" and "restarted" in device.message

# The cube size comes from the settings, also after a stopped try.
device, serial = new_device(Settings(cube_size_cm=10))
scan(device, device.scanEmpty, empty)
scan(device, device.scanCube, [*cube[:500], "DONE,SCAN,STOPPED,14000"])
scan(device, device.scanCube, cube)
scan(device, device.scanBox, cube)
assert abs(device.result["length"] + device.result["width"] - 20) < 0.1, device.result
assert abs(device.result["height"] - 10) < 0.05, device.result
print("ok")
