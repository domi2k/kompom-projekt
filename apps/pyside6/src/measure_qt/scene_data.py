"""Loads the shared mock data and prepares static line geometry for the scene.

All coordinates are Z-up millimetres (see shared/mock-data/generate.py).
"""

from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SHARED = ROOT / "shared"

Seg = tuple[tuple[float, float, float], tuple[float, float, float]]


def load_json(name: str):
    return json.loads((SHARED / name).read_text())


def load_mock() -> dict:
    return {
        name: load_json(f"mock-data/{name}.json")
        for name in ("config", "samples", "cloud", "result", "estimates")
    }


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


def build_geometry(mock: dict) -> dict:
    cfg = mock["config"]
    plat = cfg["platform"]
    o = cfg["object"]
    bb = mock["result"]["boundingBox"]
    r = plat["diameter"] / 2
    t = plat["thickness"]

    minor: list[Seg] = []
    major: list[Seg] = []
    z = plat["floorZ"]
    for v in range(-300, 401, 25):
        (major if v % 100 == 0 else minor).append(((v, -300, z), (v, 300, z)))
    for v in range(-300, 301, 25):
        (major if v % 100 == 0 else minor).append(((-300, v, z), (400, v, z)))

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
    marks = circle(r, 0.15, 128) + circle(r, -t, 128) + ticks
    center = [((-7, 0, 0.2), (7, 0, 0.2)), ((0, -7, 0.2), (0, 7, 0.2))] + circle(3, 0.2, 32)

    length, width, height = o["length"], o["width"], o["height"]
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
        "gridMinor": flat(minor),
        "gridMajor": flat(major),
        "platformMarks": flat(marks),
        "platformCenter": flat(center),
        "objectEdges": flat(box_edges(length, width, height, height / 2)),
        "bbox": flat(box_edges(*bb["size"], bb["size"][2] / 2)),
        "dims": flat(dims),
        "centerMark": flat(center_mark),
        # label anchors in object-local coordinates
        "labelAnchors": [[0, -hy - off - 7, 0], [hx + off + 9, 0, 0], [-hx - d - 9, -hy - d - 9, height / 2]],
    }
