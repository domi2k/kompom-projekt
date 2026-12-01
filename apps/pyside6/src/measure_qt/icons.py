"""Lucide icons rendered from SVG in any color: image://icon/<name>/<#rrggbb>/<stroke>."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QByteArray, QSize, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtQuick import QQuickImageProvider
from PySide6.QtSvg import QSvgRenderer

ICONS = Path(__file__).resolve().parent / "icons"


class IconProvider(QQuickImageProvider):
    def __init__(self) -> None:
        super().__init__(QQuickImageProvider.ImageType.Image)
        self._svg = {p.stem: p.read_text() for p in ICONS.glob("*.svg")}

    def requestImage(self, id: str, size: QSize, requestedSize: QSize) -> QImage:  # noqa: A002
        parts = id.split("/")
        name = parts[0]
        color = "#" + parts[1] if len(parts) > 1 else "#ffffff"
        stroke = parts[2] if len(parts) > 2 else "2"
        fill = parts[3] == "fill" if len(parts) > 3 else False
        svg = self._svg.get(name, self._svg["x"]).replace("currentColor", color)
        svg = svg.replace('stroke-width="2"', f'stroke-width="{stroke}"')
        if fill:
            svg = svg.replace('fill="none"', f'fill="{color}"')
        w = requestedSize.width() if requestedSize.width() > 0 else 32
        h = requestedSize.height() if requestedSize.height() > 0 else w
        img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(Qt.GlobalColor.transparent)
        painter = QPainter(img)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        QSvgRenderer(QByteArray(svg.encode())).render(painter)
        painter.end()
        if size is not None:
            size.setWidth(w)
            size.setHeight(h)
        return img
