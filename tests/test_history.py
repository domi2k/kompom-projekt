"""Checks the real sizes and errors kept with the scans.

Run with:  uv run python tests/test_history.py
"""

import os
import tempfile

from measure_qt.history import SCANS, average_error, list_scans, load_scan, save_real_size, save_scan

os.chdir(tempfile.mkdtemp())

for purpose, result in [
    ("empty", None),
    ("box", {"length": 10.0, "width": 8.0, "height": 5.0}),
    ("boxtwo", {"length": 9.0, "width": 8.0, "height": 5.0}),
]:
    save_scan(purpose, {"result": result}, [{"line": "D,side,1,2,3,4"}])
assert average_error(list_scans()) == []

# Other files in the folder must not hide the saved scans.
for name, text in {"old": '{"direction": "rx", "line": "HELLO"}\n', "empty": "", "half": '{"direc'}.items():
    (SCANS / f"2026-12-10_10-00-00_{name}.jsonl").write_text(text)
assert len(list_scans()) == 3

files = {s["purpose"]: s["file"] for s in list_scans()}
save_real_size(files["box"], ["8", "9,5", "5"])  # the longer side becomes the length
save_real_size(files["boxtwo"], ["9.5", "8", "5"])
scans = {s["purpose"]: s for s in list_scans()}
assert scans["box"]["error"] == [0.5, 0.0, 0.0] and scans["boxtwo"]["error"] == [-0.5, 0.0, 0.0]
assert scans["empty"]["error"] == []
# Errors in opposite directions must not cancel out.
assert average_error(list_scans()) == [0.5, 0.0, 0.0]
assert load_scan(files["box"])[1] == ["D,side,1,2,3,4"] and not list(SCANS.glob("*.tmp"))

for size in (["9", "", "5"], ["9", "8", "x"], ["0", "8", "5"], ["nan", "8", "5"]):
    try:
        save_real_size(files["box"], size)
    except ValueError as error:
        print(size, "->", error)
    else:
        raise AssertionError(size)
save_real_size(files["box"], ["", "", ""])
assert average_error(list_scans()) == [0.5, 0.0, 0.0] and len([s for s in list_scans() if s["error"]]) == 1
