"""Serial link to the ESP32 and the state of the measurement, exposed to QML as `Device`.

Phases: disconnected -> connecting -> idle -> scanning -> processing -> completed.
"""

from __future__ import annotations

from dataclasses import asdict, fields, replace
from time import time_ns

from PySide6.QtCore import Property, QIODevice, QObject, QTimer, Signal, Slot
from PySide6.QtSerialPort import QSerialPort, QSerialPortInfo

from .history import CALIBRATION, average_error, list_scans, load_scan, save_real_size, save_scan
from .measure import Calibration, Sample, calibrate_with_cube, empty_platform, measure, point_cloud
from .scene_data import box_geometry, platform_geometry
from .settings import Settings


class Device(QObject):
    changed = Signal()
    angleChanged = Signal()
    cloudChanged = Signal()
    scanStarted = Signal()
    sampled = Signal(str, float, int, int, bool)  # sensor, angle, distance [cm], strength, valid

    def __init__(self, settings: Settings) -> None:
        super().__init__()
        self._settings = settings
        self._phase = "disconnected"
        self._message = ""
        self._angle = 0.0
        self._cloud: list[list[float]] = []
        self._result: dict[str, float] | None = None
        self._calibration = Calibration.load(CALIBRATION)
        self._empty: Calibration | None = None  # calibration step 1, waiting for the cube

        self._purpose = "box"  # what the running scan is for: box | empty | cube
        self._shown: Calibration | None = None  # calibration of the scan on screen
        self._opened = ""  # time of the scan opened from the history
        self._origin = 0
        self._steps_per_turn = 0
        self._samples: list[Sample] = []
        self._corrupted = 0
        self._recording: list[dict] = []

        self._serial = QSerialPort(self)
        self._serial.readyRead.connect(self._read)
        self._serial.errorOccurred.connect(self._serial_error)
        self._hello = QTimer(self, singleShot=True, interval=2000)
        self._hello.timeout.connect(self._say_hello)
        self._silence = QTimer(self, singleShot=True, interval=4000)
        self._silence.timeout.connect(lambda: self._disconnect("The ESP32 does not answer"))
        if settings.port:
            self._connect()

    # ------------------------------------------------------------------ properties for QML
    phase = Property(str, lambda self: self._phase, notify=changed)
    port = Property(str, lambda self: self._settings.port, notify=changed)
    message = Property(str, lambda self: self._message, notify=changed)
    opened = Property(str, lambda self: self._opened, notify=changed)
    calibrated = Property(bool, lambda self: self._valid_calibration() is not None, notify=changed)
    calibration = Property(
        "QVariant",  # ty: ignore[invalid-argument-type]
        lambda self: asdict(c) if (c := self._valid_calibration()) else None,
        notify=changed,
    )
    settings = Property(dict, lambda self: asdict(self._settings), notify=changed)
    platform = Property(
        dict, lambda self: platform_geometry(self._settings.platform_radius_cm), notify=changed
    )
    emptyScanned = Property(bool, lambda self: self._empty is not None, notify=changed)
    result = Property("QVariant", lambda self: self._result, notify=changed)  # ty: ignore[invalid-argument-type]
    boxGeometry = Property(dict, lambda self: box_geometry(self._result, self._shown), notify=changed)
    angle = Property(float, lambda self: self._angle, notify=angleChanged)
    cloud = Property(list, lambda self: self._cloud, notify=cloudChanged)

    def _valid_calibration(self) -> Calibration | None:
        c = self._calibration
        return c if c and c.matches(self._settings) else None

    def _set(self, phase: str, message: str = "") -> None:
        self._phase, self._message = phase, message
        if phase not in ("scanning", "processing") and self._recording:
            self._save_recording()
        self.changed.emit()

    # ------------------------------------------------------------------ actions for QML
    @Slot(result=list)
    def ports(self) -> list[str]:
        found = [p.systemLocation() for p in QSerialPortInfo.availablePorts()]
        port = self._settings.port
        return found if not port or port in found else [port, *found]

    @Slot(result=list)
    def options(self) -> list[dict]:
        """Rows of the Settings dialog."""
        return [
            {
                "name": f.name,
                **f.metadata,
                "choices": list(f.metadata["choices"]),
                "isText": isinstance(f.default, str),
            }
            for f in fields(self._settings)
        ]

    @Slot(dict, result=str)
    def saveSettings(self, values: dict) -> str:
        """Returns what is wrong with the values, or nothing."""
        before = self._settings
        try:
            self._settings = Settings(**values)
            self._settings.save()
        except (ValueError, OSError) as error:
            self._settings = before
            return str(error)
        if self._empty and not self._empty.matches(self._settings):
            self._empty = None
        new_link = (before.port, before.baud) != (self._settings.port, self._settings.baud)
        if self._settings.port and (new_link or self._phase == "disconnected"):
            self._connect()
        self.changed.emit()
        return ""

    def _connect(self) -> None:
        self._disconnect("")
        self._serial.setPortName(self._settings.port)
        self._serial.setBaudRate(self._settings.baud)
        if not self._serial.open(QIODevice.OpenModeFlag.ReadWrite):
            self._set("disconnected", f"Cannot open the port: {self._serial.errorString()}")
            return
        # RTS first: the opposite order resets the ESP32.
        self._serial.setRequestToSend(False)
        self._serial.setDataTerminalReady(False)
        self._set("connecting")
        self._hello.start()  # opening the port may still have reset the ESP32, so let it boot

    @Slot()
    def scanBox(self) -> None:
        self._start("box")

    @Slot()
    def scanEmpty(self) -> None:
        self._start("empty")

    @Slot()
    def scanCube(self) -> None:
        self._start("cube")

    @Slot()
    def stop(self) -> None:
        self._send("STOP")

    def _start(self, purpose: str) -> None:
        self._purpose = purpose
        shown = {"box": self._valid_calibration(), "empty": None, "cube": self._empty}[purpose]
        self._clear(shown, self._settings.steps_per_turn)
        self._set("scanning")
        self._send("STATUS")  # samples carry the absolute motor position, so ask where it starts

    def _clear(self, calibration: Calibration | None, steps_per_turn: int, opened: str = "") -> None:
        self._shown, self._steps_per_turn, self._opened = calibration, steps_per_turn, opened
        self._samples, self._cloud, self._result = [], [], None
        self._corrupted = 0
        self._angle = 0.0
        self.angleChanged.emit()
        self.cloudChanged.emit()
        self.scanStarted.emit()

    # ------------------------------------------------------------------ history
    @Slot(result=list)
    def scans(self) -> list[dict]:
        return list_scans()

    @Slot(str, str)
    def openScan(self, file: str, time: str) -> None:
        """Shows a saved scan with the result and calibration it had."""
        summary, lines = load_scan(file)
        c = summary["calibration"]
        self._clear(Calibration.from_dict(c) if c else None, summary["steps_per_turn"], time)
        for line in lines:
            kind, *values = line.split(",")
            try:
                if kind == "STATE":
                    _, step = values
                    self._origin = int(step)
                elif kind == "D":
                    self._read_sample(values)
            except ValueError:
                self._corrupted += 1
        self._result = summary["result"]
        self._update_cloud()
        self._set("idle" if self._phase == "completed" else self._phase, summary["message"])

    @Slot(str, str, str, str, result=str)
    def setRealSize(self, file: str, length: str, width: str, height: str) -> str:
        """Returns what is wrong with the values, or nothing."""
        try:
            save_real_size(file, [length, width, height])
        except (ValueError, OSError) as error:
            return str(error)
        return ""

    @Slot(list, result=list)
    def averageError(self, scans: list[dict]) -> list[float]:
        return average_error(scans)

    @Slot(str)
    def useCalibration(self, file: str) -> None:
        """Goes back to the calibration made by a cube scan, with the settings it was made with."""
        summary, _ = load_scan(file)
        self._calibration = Calibration.from_dict(summary["calibration"])
        self._calibration.save(CALIBRATION)
        self._settings = replace(self._settings, **self._calibration.settings())
        self._settings.save()
        self._empty = None
        self._set(self._phase, "Calibration restored")

    # ------------------------------------------------------------------ serial link
    def _send(self, command: str) -> None:
        self._serial.write(f"{command}\n".encode())
        self._silence.start()

    def _say_hello(self) -> None:
        self._serial.readAll()  # drop the boot messages
        self._send("HELLO")

    def _save_recording(self) -> None:
        """Every scan is kept, also a stopped or failed one."""
        summary = {
            "message": self._message,
            "result": self._result,
            "calibration": asdict(self._shown) if self._shown else None,
            "calibrated": self._purpose == "cube" and self._shown is self._calibration,
            "steps_per_turn": self._steps_per_turn,
        }
        lines, self._recording = self._recording, []
        try:
            save_scan(self._purpose, summary, lines)
        except OSError as error:
            self._message = f"{self._message}\nThe scan is not saved: {error}".strip()

    def _disconnect(self, message: str) -> None:
        self._hello.stop()
        self._silence.stop()
        self._serial.close()
        self._set("disconnected", message)

    def _serial_error(self, error: QSerialPort.SerialPortError) -> None:
        if error == QSerialPort.SerialPortError.ResourceError:
            self._disconnect("The ESP32 was unplugged")

    def _read(self) -> None:
        while not self._hello.isActive() and self._serial.canReadLine():
            raw = bytes(self._serial.readLine().data()).strip()
            line = raw.decode("ascii", errors="replace")
            if self._phase == "scanning":
                self._silence.start()
                entry = {"host_ns": time_ns(), "direction": "rx", "line": line, "hex": raw.hex()}
                self._recording.append(entry)
            try:
                self._handle(line)
            except ValueError:  # a line damaged on the cable
                self._corrupted += 1

    def _handle(self, line: str) -> None:
        kind, *values = line.split(",")
        if kind == "D" and self._phase == "scanning":
            self._read_sample(values)
            if len(self._samples) % 50 == 0:
                self._update_cloud()
        elif kind == "HELLO" and self._phase == "connecting":
            self._send("STOP")  # the motor may still be turning from an earlier session
        elif kind == "OK" and self._phase == "connecting":
            self._silence.stop()
            self._set("idle")
        elif kind == "OK":
            self._silence.stop()
        elif kind == "STATE" and self._phase == "scanning":
            _, step = values
            self._origin = int(step)
            self._send(f"SCAN {self._steps_per_turn} {self._settings.speed}")
        elif kind == "DONE" and self._phase == "scanning":
            _, reason, _ = values
            if reason not in ("COMPLETE", "STOPPED"):
                raise ValueError(reason)
            self._silence.stop()
            if reason == "COMPLETE":
                self._set("processing")
                QTimer.singleShot(50, self._process)  # let the window show the new phase first
            else:
                self._set("idle", "Stopped")
        elif kind == "ERR" and self._phase == "scanning":
            self._silence.stop()
            self._set("idle", f"ESP32 error: {line}")
        elif kind == "HELLO" and self._phase == "scanning":
            self._disconnect("The ESP32 restarted during the scan")

    def _read_sample(self, values: list[str]) -> None:
        sensor, _, *numbers = values
        step, distance, strength = map(int, numbers)
        if sensor not in ("side", "top"):
            raise ValueError(sensor)
        sample = Sample(sensor, (step - self._origin) * 360 / self._steps_per_turn, distance, strength)
        if not 0 <= sample.angle <= 360:
            raise ValueError(step)
        self._samples.append(sample)
        self._angle = sample.angle
        self.angleChanged.emit()
        valid = sample.valid(self._settings.min_strength)
        self.sampled.emit(sensor, sample.angle, distance, strength, valid)

    def _update_cloud(self) -> None:
        if self._shown:
            points = point_cloud(self._samples, self._shown, self._settings.min_strength)
            self._cloud = [[10 * x, 10 * y, 10 * z, angle] for x, y, z, angle in points]  # the scene is in mm
            self.cloudChanged.emit()

    # ------------------------------------------------------------------ calculations
    def _process(self) -> None:
        phase, message = "idle", ""
        try:
            if self._purpose == "box":
                assert self._shown  # the Start button needs a calibration
                self._result = measure(self._samples, self._shown, self._settings.min_strength)
                phase = "completed"
            elif self._purpose == "empty":
                self._empty = self._shown = empty_platform(self._samples, self._settings)
                message = "Empty platform measured"
            else:
                assert self._empty  # the cube is calibration step 2
                c = calibrate_with_cube(
                    self._samples, self._empty, self._settings.cube_size_cm, self._settings.min_strength
                )
                c.save(CALIBRATION)
                self._calibration, self._shown, self._empty = c, c, None
                message = (
                    f"Calibrated: side {c.side_offset_cm:+.1f} cm, top baseline {c.top_baseline_cm:.1f} cm"
                )
        except ValueError as error:
            message = str(error)
        if self._corrupted:
            message = f"{message}\n{self._corrupted} damaged lines skipped".strip()
        self._update_cloud()
        self._set(phase, message)
