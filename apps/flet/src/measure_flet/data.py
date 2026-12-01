"""Shared mock data, design tokens and colour helpers."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SHARED = ROOT / "shared"


def load_json(name: str):
    return json.loads((SHARED / name).read_text())


def load_mock() -> dict:
    names = ("config", "samples", "cloud", "result", "estimates")
    return {n: load_json(f"mock-data/{n}.json") for n in names}


TOKENS = load_json("design-tokens.json")


def hex_rgb(h: str) -> tuple[float, float, float, float]:
    h = h.lstrip("#")
    a = int(h[6:8], 16) / 255 if len(h) == 8 else 1.0
    return int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a


def rgb_hex(c: tuple[float, ...], alpha: float | None = None) -> str:
    """CSS-style #RRGGBBAA -> Flutter wants #AARRGGBB."""
    r, g, b = (max(0, min(255, round(v * 255))) for v in c[:3])
    a = c[3] if alpha is None and len(c) > 3 else (alpha if alpha is not None else 1.0)
    a = max(0, min(255, round(a * 255)))
    return f"#{a:02X}{r:02X}{g:02X}{b:02X}"


def css(h: str) -> str:
    """Token hex (#RRGGBB or #RRGGBBAA) -> Flet colour string."""
    return rgb_hex(hex_rgb(h))


def mix(a: tuple[float, ...], b: tuple[float, ...], t: float) -> tuple[float, ...]:
    return tuple(x + (y - x) * t for x, y in zip(a, b, strict=False))


def fmt(v: float, decimals: int = 1, signed: bool = False) -> str:
    s = f"{abs(v):.{decimals}f}"
    if signed:
        return ("−" if v < 0 else "+") + s
    return ("−" + s) if v < 0 else s


def ease(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3
