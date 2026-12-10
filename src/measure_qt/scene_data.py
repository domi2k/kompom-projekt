"""Line geometry for the 3D scene.

All coordinates are Z-up millimetres. z = 0 is the top of the platform.
"""

from __future__ import annotations

import math

from .measure import Calibration

PLATFORM_THICKNESS = 8.0

Seg = tuple[tuple[float, float, float], tuple[float, float, float]]


def flat(segs: list[Seg]) -> list[float]:
    out: list[float] = []
    for a, b in segs:
        out.extend(a)
        out.extend(b)
    return out


def circle(r: float, z: float, n: int = 96) -> list[Seg]:
    out: list[Seg] = []
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        out.append(((r * math.cos(a), r * math.sin(a), z), (r * math.cos(b), r * math.sin(b), z)))
    return out


def box_edges(sx: float, sy: float, sz: float, cz: float = 0.0) -> list[Seg]:
    hx, hy, hz = sx / 2, sy / 2, sz / 2
    c = [(x, y, z + cz) for z in (-hz, hz) for y in (-hy, hy) for x in (-hx, hx)]
    idx = [(0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7), (0, 4), (1, 5), (2, 6), (3, 7)]
    return [(c[a], c[b]) for a, b in idx]


def platform_geometry(radius_cm: float) -> dict:
    r, t = 10 * radius_cm, PLATFORM_THICKNESS
    ticks: list[Seg] = []
    for d in range(0, 360, 15):
        a = math.radians(d)
        ln = 9 if d % 90 == 0 else 4
        ticks.append(
            (
                ((r - 2) * math.cos(a), (r - 2) * math.sin(a), 0.15),
                ((r - 2 - ln) * math.cos(a), (r - 2 - ln) * math.sin(a), 0.15),
            )
        )
    # Ruler: a ring every 2 cm, a tick every 1 cm on both axes.
    ruler = [((-r, 0, 0.15), (r, 0, 0.15)), ((0, -r, 0.15), (0, r, 0.15))]
    for d in range(10, math.ceil(r), 10):
        if d % 20 == 0:
            ruler += circle(d, 0.15)
        for s in (d, -d):
            ruler += [((s, -2, 0.15), (s, 2, 0.15)), ((-2, s, 0.15), (2, s, 0.15))]
    center = [((-7, 0, 0.2), (7, 0, 0.2)), ((0, -7, 0.2), (0, 7, 0.2))] + circle(3, 0.2, 32)
    return {
        "radius": r,
        "thickness": t,
        "marks": flat(circle(r, 0.15, 128) + circle(r, -t, 128) + ticks),
        "center": flat(center),
        "ruler": flat(ruler),
    }


def box_geometry(result: dict[str, float] | None, c: Calibration | None) -> dict:
    """Edges and dimension lines of the measured box, around its own centre."""
    if result is None or c is None:
        return {"beamHeight": 0, "edges": [], "dims": [], "centerMark": [], "labelAnchors": []}
    length, width, height = (10 * result[key] for key in ("length", "width", "height"))
    hx, hy, off = length / 2, width / 2, 18.0
    d = off * 0.7
    dims: list[Seg] = [
        ((-hx, -hy - 3, 0), (-hx, -hy - off - 4, 0)),
        ((hx, -hy - 3, 0), (hx, -hy - off - 4, 0)),
        ((-hx, -hy - off, 0), (hx, -hy - off, 0)),
        ((-hx - 2, -hy - off - 2, 0), (-hx + 2, -hy - off + 2, 0)),
        ((hx - 2, -hy - off - 2, 0), (hx + 2, -hy - off + 2, 0)),
        ((hx + 3, -hy, 0), (hx + off + 4, -hy, 0)),
        ((hx + 3, hy, 0), (hx + off + 4, hy, 0)),
        ((hx + off, -hy, 0), (hx + off, hy, 0)),
        ((hx + off - 2, -hy - 2, 0), (hx + off + 2, -hy + 2, 0)),
        ((hx + off - 2, hy - 2, 0), (hx + off + 2, hy + 2, 0)),
        ((-hx - 2, -hy - 2, height), (-hx - d - 3, -hy - d - 3, height)),
        ((-hx - 2, -hy - 2, 0), (-hx - d - 3, -hy - d - 3, 0)),
        ((-hx - d, -hy - d, 0), (-hx - d, -hy - d, height)),
        ((-hx - d - 2, -hy - d, -2), (-hx - d + 2, -hy - d, 2)),
        ((-hx - d - 2, -hy - d, height - 2), (-hx - d + 2, -hy - d, height + 2)),
    ]
    center_mark = [((-6, 0, 0.3), (6, 0, 0.3)), ((0, -6, 0.3), (0, 6, 0.3))] + circle(3.5, 0.3, 32)
    return {
        "beamHeight": 10 * c.side_height_cm,
        "edges": flat(box_edges(length, width, height, height / 2)),
        "dims": flat(dims),
        "centerMark": flat(center_mark),
        # label anchors in object-local coordinates
        "labelAnchors": [[0, -hy - off - 7, 0], [hx + off + 9, 0, 0], [-hx - d - 9, -hy - d - 9, height / 2]],
    }
