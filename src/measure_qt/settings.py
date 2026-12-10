"""Everything that can be configured, stored in settings.toml.

Each option below is also one line in settings.toml and one row in the Settings dialog.
"""

from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any

SETTINGS = Path("settings.toml")


def option(default: Any, label: str, *, unit: str = "", low: float = 0, high: float = 0, choices: tuple = ()):
    info = {"label": label, "unit": unit, "low": low, "high": high, "choices": choices}
    return field(default=default, metadata=info)


@dataclass(frozen=True)
class Settings:
    port: str = option("", "Port")
    baud: int = option(115200, "Baud rate", low=9600, high=921600)
    speed: int = option(250, "Rotation speed", unit="steps/s", low=50, high=600)
    steps_per_turn: int = option(4096, "Steps per turn", low=100, high=20000)
    rotation_sign: int = option(1, "Rotation (1 = CCW, -1 = CW)", choices=(1, -1))
    side_radius_cm: float = option(20.4, "Side lidar to axis", unit="cm", low=10, high=200)
    side_height_cm: float = option(3.7, "Side beam height", unit="cm", low=0, high=100)
    platform_radius_cm: float = option(10.0, "Platform radius", unit="cm", low=1, high=200)
    cube_size_cm: float = option(8.6, "Calibration cube", unit="cm", low=4, high=14)
    # shortcut: the 2 cm come from two scans of one cube, tune it when there are more.
    far_mode_cm: float = option(2.0, "Far mode correction", unit="cm", low=0, high=10)
    min_strength: int = option(100, "Min. signal strength", low=0, high=65534)
    theme: str = option("dark", "Theme", choices=("dark", "light"))

    def __post_init__(self) -> None:
        for f in fields(self):
            value, info = getattr(self, f.name), f.metadata
            if isinstance(f.default, str):
                ok = isinstance(value, str)
            else:
                ok = isinstance(value, int | float) and not isinstance(value, bool)
                if not info["choices"]:
                    ok = ok and info["low"] <= value <= info["high"]
                ok = ok and value == type(f.default)(value)
            if not ok or (info["choices"] and value not in info["choices"]):
                allowed = " or ".join(map(str, info["choices"])) or f"{info['low']} to {info['high']}"
                if type(f.default) is int and not info["choices"]:
                    allowed = f"a whole number from {allowed}"
                kind = "text" if f.name == "port" else allowed
                raise ValueError(f"{info['label']} ({f.name}) must be {kind}")
            object.__setattr__(self, f.name, type(f.default)(value))  # 20 -> 20.0, 250.0 -> 250

    @classmethod
    def load(cls) -> Settings:
        """Options missing in the file keep their defaults. The first start creates the file."""
        if not SETTINGS.exists():
            cls().save()
        data = tomllib.loads(SETTINGS.read_text(encoding="utf-8"))
        unknown = data.keys() - cls.__dataclass_fields__.keys()
        if unknown:
            raise ValueError(f"Unknown option: {', '.join(sorted(unknown))}")
        return cls(**data)

    def save(self) -> None:
        lines = ["# Settings of the measuring station. The Settings dialog overwrites this file."]
        for f in fields(self):
            unit = f" [{f.metadata['unit']}]" if f.metadata["unit"] else ""
            # A JSON string or number is also valid TOML.
            lines += ["", f"# {f.metadata['label']}{unit}", f"{f.name} = {json.dumps(getattr(self, f.name))}"]
        SETTINGS.write_text("\n".join(lines) + "\n", encoding="utf-8")
