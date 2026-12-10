"""Entry point: Qt Quick application with a Qt Quick 3D scene.

Usage:  scanner [PORT]
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import Property, QObject, QUrl
from PySide6.QtGui import QFontDatabase, QGuiApplication, QSurfaceFormat
from PySide6.QtQml import QQmlApplicationEngine, qmlRegisterSingletonInstance
from PySide6.QtQuick3D import QQuick3D

from . import geometry  # noqa: F401  (registers the QML types)
from .device import Device
from .icons import IconProvider
from .settings import SETTINGS, Settings

HERE = Path(__file__).resolve().parent


class Backend(QObject):
    """Constant data handed to QML."""

    def __init__(self) -> None:
        super().__init__()
        self._tokens = json.loads((HERE / "data" / "tokens.json").read_text())

    def _get_tokens(self) -> dict:
        return self._tokens

    def _get_shader_dir(self) -> str:
        return QUrl.fromLocalFile(str(HERE / "shaders") + "/").toString()

    tokens = Property(dict, _get_tokens, constant=True)
    shaderDir = Property(str, _get_shader_dir, constant=True)


def main() -> None:
    app = QGuiApplication(sys.argv)
    QSurfaceFormat.setDefaultFormat(QQuick3D.idealSurfaceFormat(4))
    app.setApplicationName("Measurement")
    for font in sorted((HERE / "fonts").glob("*.ttf")):
        QFontDatabase.addApplicationFont(str(font))

    try:
        settings = Settings.load()
    except ValueError as error:
        sys.exit(f"{SETTINGS}: {error}")
    if sys.argv[1:]:
        settings = replace(settings, port=sys.argv[1])
    device = Device(settings)
    qmlRegisterSingletonInstance(Device, "Measure", 1, 0, "Device", device)  # ty: ignore[invalid-argument-type]
    engine = QQmlApplicationEngine()
    engine.addImageProvider("icon", IconProvider())
    backend = Backend()
    engine.setInitialProperties({"backend": backend})
    engine.addImportPath(str(HERE / "qml"))
    engine.load(QUrl.fromLocalFile(str(HERE / "qml" / "Main.qml")))
    if not engine.rootObjects():
        sys.exit(1)
    code = app.exec()
    del engine
    sys.exit(code)


if __name__ == "__main__":
    main()
