"""Calibration and all scans, kept in the data/ folder.

data/calibration.json              the calibration in use
data/scans/<date>_<time>_<purpose>.jsonl   one scan; the purpose is empty, cube or box

The first line of a scan is a summary, with the real size of the box if it was entered. The rest
is every line the ESP32 sent, so a scan can be opened again here or replayed with fake_esp32.py.
"""

from __future__ import annotations

import json
import math
import os
from datetime import datetime
from pathlib import Path

CALIBRATION = Path("data/calibration.json")
SCANS = Path("data/scans")


def save_scan(purpose: str, summary: dict, lines: list[dict]) -> None:
    SCANS.mkdir(parents=True, exist_ok=True)
    entries = [{"direction": "summary", **summary}, *lines]
    path = SCANS / f"{datetime.now():%Y-%m-%d_%H-%M-%S}_{purpose}.jsonl"
    write(path, "".join(json.dumps(e) + "\n" for e in entries))


def write(path: Path, text: str) -> None:
    """A crash while writing cannot leave a half-written scan."""
    new = path.with_suffix(".tmp")
    new.write_text(text, encoding="utf-8")
    os.replace(new, path)


def list_scans() -> list[dict]:
    """Summaries of all scans, newest first."""
    scans = []
    for path in sorted(SCANS.glob("*_*_*.jsonl"), reverse=True):
        with path.open(encoding="utf-8") as f:
            first = f.readline()
        if not first.startswith('{"direction": "summary"'):
            continue  # not a scan saved by this app
        summary = json.loads(first)
        date, time, purpose = path.stem.split("_", 2)
        about = {"file": path.name, "time": f"{date} {time.replace('-', ':')}", "purpose": purpose}
        scans.append({"real": [], **summary, **about, "error": size_error(summary)})
    return scans


def size_error(summary: dict) -> list[float]:
    """Measured minus real length, width and height; empty if the real size is not known."""
    real, result = summary.get("real"), summary["result"]
    return [result[k] - r for k, r in zip(("length", "width", "height"), real, strict=True)] if real else []


def average_error(scans: list[dict]) -> list[float]:
    """Average of the absolute errors of length, width and height; empty without any real size."""
    errors = [s["error"] for s in scans if s["error"]]
    return [sum(map(abs, column)) / len(errors) for column in zip(*errors, strict=True)]


def save_real_size(file: str, size: list[str]) -> None:
    """Keeps the real length, width and height [cm] with a scan. Three empty texts remove them."""
    real = []
    if any(text.strip() for text in size):
        try:
            real = [float(text.replace(",", ".")) for text in size]
        except ValueError:
            raise ValueError("Enter length, width and height in cm") from None
        if not all(math.isfinite(v) and v > 0 for v in real):
            raise ValueError("The real size must be above 0 cm")
        # The result always has the longer side as its length.
        real = [max(real[:2]), min(real[:2]), real[2]]
    path = SCANS / file
    first, rest = path.read_text(encoding="utf-8").split("\n", 1)
    write(path, json.dumps({**json.loads(first), "real": real}) + "\n" + rest)


def load_scan(file: str) -> tuple[dict, list[str]]:
    """Summary and the lines from the ESP32."""
    with (SCANS / file).open(encoding="utf-8") as f:
        summary, *lines = map(json.loads, f)
    return summary, [entry["line"] for entry in lines]
