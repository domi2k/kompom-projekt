"""Entry point: Qt Quick application with a Qt Quick 3D scene."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Property, QObject, QUrl
from PySide6.QtGui import QFontDatabase, QGuiApplication, QSurfaceFormat
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick3D import QQuick3D

from . import geometry  # noqa: F401  (registers the QML types)
from .icons import IconProvider
from .scene_data import build_geometry, load_json, load_mock

HERE = Path(__file__).resolve().parent


class Backend(QObject):
    """Read-only data handed to QML. A real ESP32 link would live here."""

    def __init__(self) -> None:
        super().__init__()
        self._mock = load_mock()
        self._geometry = build_geometry(self._mock)
        self._tokens = load_json("tokens.json")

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


def main() -> None:
    app = QGuiApplication(sys.argv)
    QSurfaceFormat.setDefaultFormat(QQuick3D.idealSurfaceFormat(4))
    app.setApplicationName("Measurement")
    for font in sorted((HERE / "fonts").glob("*.ttf")):
        QFontDatabase.addApplicationFont(str(font))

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
