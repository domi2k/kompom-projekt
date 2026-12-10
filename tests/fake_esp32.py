"""Pretends to be the ESP32: replays recorded scans over a virtual serial port (Linux / WSL).

Usage:  python3 tests/fake_esp32.py RECORDING.jsonl [RECORDING.jsonl ...]

Every SCAN command plays the next recording at its original speed; the last one repeats.
"""

import json
import os
import select
import sys
import time
import tty
from pathlib import Path

LINK = Path("/tmp/fake-esp32")


def load(path: str) -> tuple[int, list[tuple[float, bytes]]]:
    """Motor position before the scan, and the lines from START on with seconds since START."""
    entries = [json.loads(line) for line in Path(path).read_text().splitlines()]
    received = [e for e in entries if e["direction"] == "rx"]
    first = next(i for i, e in enumerate(received) if e["line"] == "START,SCAN")
    start = received[first]["host_ns"]
    position = int(received[first - 1]["line"].split(",")[2])  # STATE,IDLE,position
    return position, [((e["host_ns"] - start) / 1e9, bytes.fromhex(e["hex"])) for e in received[first:]]


recordings = [load(path) for path in sys.argv[1:]]
if not recordings:
    sys.exit(__doc__)

device, port = os.openpty()
tty.setraw(port)
LINK.unlink(missing_ok=True)
LINK.symlink_to(os.ttyname(port))
print(f"Fake ESP32 ready on {LINK}", flush=True)

scan: list[tuple[float, bytes]] = []  # lines still to send
started = 0.0
position, upcoming = recordings.pop(0)
received = b""


def send(line: bytes) -> None:
    os.write(device, line + b"\r\n")


while True:
    wait = max(0, started + scan[0][0] - time.monotonic()) if scan else None
    if not select.select([device], [], [], wait)[0]:
        send(scan.pop(0)[1])
        continue

    received += os.read(device, 256)
    while b"\n" in received:
        command, received = received.split(b"\n", 1)
        print(command.decode(), flush=True)
        if command == b"HELLO":
            send(b"HELLO")
        elif command == b"STATUS":
            send(b"STATE,%s,%d" % (b"SCAN" if scan else b"IDLE", position))
        elif command == b"STOP":
            if scan:
                send(b"DONE,SCAN,STOPPED,%d" % position)
            scan = []
            send(b"OK, STOP")
        elif command.startswith(b"SCAN ") and not scan:
            scan = list(upcoming)
            if recordings:
                position, upcoming = recordings.pop(0)
            started = time.monotonic()
        else:
            send(b"ERR,BUSY" if scan else b"ERR,UNKNOWN_COMMAND")
