"""Custom Qt Quick 3D geometry exposed to QML (import Measure 1.0)."""

from __future__ import annotations

import math

import numpy as np
from PySide6.QtCore import Property, QByteArray, Signal
from PySide6.QtGui import QVector3D
from PySide6.QtQml import QmlElement
from PySide6.QtQuick3D import QQuick3DGeometry

QML_IMPORT_NAME = "Measure"
QML_IMPORT_MAJOR_VERSION = 1

Attr = QQuick3DGeometry.Attribute
F32 = Attr.ComponentType.F32Type
U32 = Attr.ComponentType.U32Type


def _set_bounds(geom: QQuick3DGeometry, pts: np.ndarray) -> None:
    if len(pts) == 0:
        geom.setBounds(QVector3D(0, 0, 0), QVector3D(0, 0, 0))
        return
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    geom.setBounds(QVector3D(*map(float, lo)), QVector3D(*map(float, hi)))


def _dashify(pairs: np.ndarray, dash: float, gap: float) -> np.ndarray:
    out = []
    for a, b in pairs.reshape(-1, 2, 3):
        length = float(np.linalg.norm(b - a))
        if length == 0:
            continue
        u = (b - a) / length
        s = 0.0
        while s < length:
            e = min(length, s + dash)
            out.append(a + u * s)
            out.append(a + u * e)
            s += dash + gap
    return np.asarray(out, dtype=np.float32).reshape(-1, 3)


@QmlElement
class LineGeometry(QQuick3DGeometry):
    """Line segments from a flat [x1,y1,z1,x2,y2,z2,...] list."""

    segmentsChanged = Signal()
    dashChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._segments: list[float] = []
        self._dash = 0.0

    def _get_segments(self) -> list:
        return self._segments

    def _set_segments(self, value: list) -> None:
        self._segments = list(value)
        self._rebuild()
        self.segmentsChanged.emit()

    def _get_dash(self) -> float:
        return self._dash

    def _set_dash(self, value: float) -> None:
        self._dash = float(value)
        self._rebuild()
        self.dashChanged.emit()

    segments = Property(list, _get_segments, _set_segments, notify=segmentsChanged)
    dash = Property(float, _get_dash, _set_dash, notify=dashChanged)

    def _rebuild(self) -> None:
        pts = np.asarray(self._segments, dtype=np.float32).reshape(-1, 3)
        if self._dash > 0 and len(pts):
            pts = _dashify(pts, self._dash, self._dash * 0.75)
        self.clear()
        self.setPrimitiveType(QQuick3DGeometry.PrimitiveType.Lines)
        self.setStride(12)
        self.addAttribute(Attr.Semantic.PositionSemantic, 0, F32)
        self.setVertexData(QByteArray(pts.tobytes()))
        _set_bounds(self, pts)
        self.update()


@QmlElement
class CylinderGeometry(QQuick3DGeometry):
    """Smooth Z-axis cylinder (with caps) centred on the origin."""

    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._radius = 50.0
        self._height = 100.0
        self._segments = 96

    def _rebuild(self) -> None:
        n, r, h = self._segments, self._radius, self._height / 2
        verts: list[list[float]] = []
        idx: list[int] = []
        # side
        for i in range(n + 1):
            a = 2 * math.pi * i / n
            c, s = math.cos(a), math.sin(a)
            verts += [[r * c, r * s, -h, c, s, 0], [r * c, r * s, h, c, s, 0]]
        for i in range(n):
            b = 2 * i
            idx += [b, b + 2, b + 1, b + 1, b + 2, b + 3]
        # caps
        for z, nz in ((h, 1.0), (-h, -1.0)):
            ci = len(verts)
            verts.append([0, 0, z, 0, 0, nz])
            for i in range(n + 1):
                a = 2 * math.pi * i / n
                verts.append([r * math.cos(a), r * math.sin(a), z, 0, 0, nz])
            for i in range(n):
                if nz > 0:
                    idx += [ci, ci + 1 + i, ci + 2 + i]
                else:
                    idx += [ci, ci + 2 + i, ci + 1 + i]
        v = np.asarray(verts, dtype=np.float32)
        self.clear()
        self.setPrimitiveType(QQuick3DGeometry.PrimitiveType.Triangles)
        self.setStride(24)
        self.addAttribute(Attr.Semantic.PositionSemantic, 0, F32)
        self.addAttribute(Attr.Semantic.NormalSemantic, 12, F32)
        self.addAttribute(Attr.Semantic.IndexSemantic, 0, U32)
        self.setVertexData(QByteArray(v.tobytes()))
        self.setIndexData(QByteArray(np.asarray(idx, dtype=np.uint32).tobytes()))
        _set_bounds(self, v[:, :3])
        self.update()

    def _get_radius(self) -> float:
        return self._radius

    def _set_radius(self, v: float) -> None:
        self._radius = float(v)
        self._rebuild()
        self.changed.emit()

    def _get_height(self) -> float:
        return self._height

    def _set_height(self, v: float) -> None:
        self._height = float(v)
        self._rebuild()
        self.changed.emit()

    radius = Property(float, _get_radius, _set_radius, notify=changed)
    height = Property(float, _get_height, _set_height, notify=changed)


@QmlElement
class PointCloudGeometry(QQuick3DGeometry):
    """One screen-aligned quad per point. The CustomMaterial (points.vert /
    points.frag) expands the quads to round, pixel-sized dots and reveals
    each point once the platform angle passes its capture angle."""

    pointsChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._points: list = []

    def _get_points(self) -> list:
        return self._points

    def _set_points(self, value: list) -> None:
        self._points = list(value)
        self._rebuild()
        self.pointsChanged.emit()

    points = Property(list, _get_points, _set_points, notify=pointsChanged)

    def _rebuild(self) -> None:
        p = np.asarray(self._points, dtype=np.float32).reshape(-1, 4)
        n = len(p)
        corners = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]], dtype=np.float32)
        v = np.zeros((n, 4, 7), dtype=np.float32)
        v[:, :, 0:3] = p[:, None, 0:3]
        v[:, :, 3:5] = corners[None, :, :]
        v[:, :, 5] = p[:, None, 3]
        quad = np.array([0, 1, 2, 0, 2, 3], dtype=np.uint32)
        idx = (np.arange(n, dtype=np.uint32)[:, None] * 4 + quad[None, :]).reshape(-1)
        self.clear()
        self.setPrimitiveType(QQuick3DGeometry.PrimitiveType.Triangles)
        self.setStride(28)
        self.addAttribute(Attr.Semantic.PositionSemantic, 0, F32)
        self.addAttribute(Attr.Semantic.TexCoord0Semantic, 12, F32)
        self.addAttribute(Attr.Semantic.TexCoord1Semantic, 20, F32)
        self.addAttribute(Attr.Semantic.IndexSemantic, 0, U32)
        self.setVertexData(QByteArray(v.tobytes()))
        self.setIndexData(QByteArray(idx.tobytes()))
        _set_bounds(self, p[:, :3] if n else np.zeros((0, 3)))
        self.update()
