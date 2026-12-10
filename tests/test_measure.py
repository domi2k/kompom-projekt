"""Checks the measurement on scans recorded at the station.

Run with:  uv run python tests/test_measure.py
"""

import json
from dataclasses import replace
from pathlib import Path

import numpy as np

from measure_qt.measure import (
    Calibration,
    Sample,
    calibrate_with_cube,
    edge_distance,
    empty_platform,
    measure,
    point_cloud,
)
from measure_qt.settings import Settings

RECORDINGS = Path(__file__).parent / "recordings"


def load(name: str) -> list[Sample]:
    samples, origin = [], 0
    for entry in map(json.loads, (RECORDINGS / f"{name}.jsonl").read_text().splitlines()):
        kind, *values = entry["line"].split(",")
        if kind == "STATE":
            origin = int(values[1])
        elif kind == "D" and len(values) == 5:  # the cable damaged a few lines
            sensor, _, step, distance, strength = values
            samples.append(Sample(sensor, (int(step) - origin) * 360 / 4096, int(distance), int(strength)))
    return samples


def fails(text: str, function, *args) -> None:
    try:
        function(*args)
    except ValueError as e:
        assert text in str(e), e
    else:
        raise AssertionError(f"expected: {text}")


empty, cube = load("empty"), load("cube")

# The cube scan contains the false 64 cm reading that used to reject the whole result.
assert any(s.sensor == "side" and s.distance == 64 for s in cube)
uncalibrated = empty_platform(empty, Settings())
raw = measure(cube, replace(uncalibrated, far_mode_cm=0), 100)
assert abs(raw["length"] - 10.5) < 0.2 and abs(raw["width"] - 9.5) < 0.2, raw

c = calibrate_with_cube(cube, uncalibrated, 8.6, 100)
result = measure(cube, c, 100)
assert abs((result["length"] + result["width"]) / 2 - 8.6) < 0.05, result
assert abs(result["height"] - 8.6) < 0.05, result

# A wrong side lidar distance is corrected by the calibration, even if it is below the platform radius.
close = calibrate_with_cube(cube, replace(uncalibrated, side_radius_cm=19.6), 8.6, 100)
assert abs(measure(cube, close, 100)["length"] - result["length"]) < 0.1, close

# The same correction must fit another scan of the cube. Without the far mode it is up to 1.6 cm off.
other = measure(load("cube_again"), c, 100)
assert abs(other["length"] - 8.6) < 0.7 and abs(other["width"] - 8.6) < 0.7, other


def roughness(c: Calibration) -> float:
    """Average distance of the drawn points from the measured outline."""
    r = measure(cube, c, 100)
    p = np.array([r["x"], r["y"], r["length"] / 2, r["width"] / 2, np.radians(r["orientation"])])
    return float(np.abs(edge_distance(np.array(point_cloud(cube, c, 100))[:-1, :2], p)).mean())


# The drawn points follow the box instead of forming rings.
assert roughness(c) < 0.3 < roughness(replace(c, far_mode_cm=0)), roughness(c)

fails("No box", measure, empty, c, 100)
fails("something on the platform", empty_platform, cube, Settings())
fails("Too few", measure, [], c, 100)
# A corner inside the sensor's 10 cm dead zone must not give a box that is silently too short.
blind = [s for s in cube if s.sensor == "top" or not 50 < s.angle < 65]
fails("lost the box", measure, blind, c, 100)
print(c, result, other, sep="\n")
