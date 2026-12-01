"""Entry point: Qt Quick application with a Qt Quick 3D scene.

Environment variables:
    MEASURE_FPS=1          print the measured frame rate every 2 s
    MEASURE_X / MEASURE_Y  initial window position
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

from PySide6.QtCore import Property, QObject, QUrl, Signal
from PySide6.QtGui import QFontDatabase, QGuiApplication, QSurfaceFormat
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickWindow
from PySide6.QtQuick3D import QQuick3D

from . import geometry  # noqa: F401  (registers the QML types)
from .icons import IconProvider
from .scene_data import SHARED, build_geometry, load_json, load_mock

HERE = Path(__file__).resolve().parent


class Backend(QObject):
    """Read-only data handed to QML. A real ESP32 link would live here."""

    changed = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._mock = load_mock()
        self._geometry = build_geometry(self._mock)
        self._tokens = load_json("design-tokens.json")

    def _get_mock(self) -> dict:
        return self._mock

    def _get_geometry(self) -> dict:
        return self._geometry

    def _get_tokens(self) -> dict:
        return self._tokens

    def _get_shader_dir(self) -> str:
        return QUrl.fromLocalFile(str(HERE / "shaders") + "/").toString()

    mock = Property(dict, _get_mock, constant=True)
    geometry = Property(dict, _get_geometry, constant=True)
    tokens = Property(dict, _get_tokens, constant=True)
    shaderDir = Property(str, _get_shader_dir, constant=True)


class FpsProbe:
    def __init__(self, window: QQuickWindow) -> None:
        self.frames = 0
        self.t0 = time.perf_counter()
        window.frameSwapped.connect(self.on_frame)

    def on_frame(self) -> None:
        self.frames += 1
        now = time.perf_counter()
        if now - self.t0 >= 2.0:
            print(f"fps {self.frames / (now - self.t0):.1f}", flush=True)
            self.frames, self.t0 = 0, now


def main() -> None:
    app = QGuiApplication(sys.argv)
    QSurfaceFormat.setDefaultFormat(QQuick3D.idealSurfaceFormat(4))
    app.setApplicationName("Measurement")
    for f in sorted((SHARED / "fonts").glob("*.ttf")):
        QFontDatabase.addApplicationFont(str(f))

    engine = QQmlApplicationEngine()
    engine.addImageProvider("icon", IconProvider())
    backend = Backend()
    engine.setInitialProperties(
        {
            "backend": backend,
            "startX": int(os.environ.get("MEASURE_X", -1)),
            "startY": int(os.environ.get("MEASURE_Y", -1)),
            "startTheme": os.environ.get("MEASURE_THEME", ""),
        }
    )
    engine.addImportPath(str(HERE / "qml"))
    engine.load(QUrl.fromLocalFile(str(HERE / "qml" / "Main.qml")))
    if not engine.rootObjects():
        sys.exit(1)
    window = engine.rootObjects()[0]
    probe = FpsProbe(window) if os.environ.get("MEASURE_FPS") and isinstance(window, QQuickWindow) else None
    code = app.exec()
    del probe, engine
    sys.exit(code)


if __name__ == "__main__":
    main()
