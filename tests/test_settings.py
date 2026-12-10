"""Checks that settings survive a round trip and that mistakes in the file are reported.

Run with:  uv run python tests/test_settings.py
"""

import os
import tempfile
from dataclasses import asdict

from measure_qt.settings import SETTINGS, Settings

os.chdir(tempfile.mkdtemp())

assert Settings.load() == Settings() and SETTINGS.exists()
changed = Settings(port='C:\\weird "port"', speed=200, side_radius_cm=21, theme="light")
changed.save()
assert Settings.load() == changed
# QML sends every number as a float.
assert Settings(**{**asdict(changed), "speed": 200.0}) == changed

SETTINGS.write_text("platform_radius_cm = 15\n")
assert Settings.load() == Settings(platform_radius_cm=15.0)

mistakes = [
    "speed = 601",
    "speed = 99.5",
    'speed = "250"',
    "speed = true",
    "rotation_sign = 0",
    "theme = 1",
    "port = 5",
    "side_radius_cm = nan",
    "typo = 1",
    "speed = ",
]
for text in mistakes:
    SETTINGS.write_text(text + "\n")
    try:
        Settings.load()
    except ValueError as error:
        print(f"{text:26} -> {error}")
    else:
        raise AssertionError(text)
