"""Deterministic demo data shared by all three implementations.

Run with:  uv run --no-project python shared/mock-data/generate.py

Coordinate system (all values in millimetres / degrees):
    * Z points up, the platform's top surface is z = 0.
    * The platform rotates counter-clockwise (seen from +Z) about the Z axis.
    * Object and point-cloud coordinates are given in the *platform* frame,
      i.e. they rotate together with the platform.
    * Sensors and the frame are fixed in the world frame. At angle 0 the
      platform frame equals the world frame.

Nothing here is a reconstruction: the cloud and final geometry are prepared
demo data. Sensor readings are ray-cast against the known box and then
perturbed with noise, varying signal strength and occasional bad readings.
"""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent
SEED = 20261201

# ---------------------------------------------------------------- parameters
OBJECT = {
    "length": 124.6,
    "width": 82.3,
    "height": 65.8,
    "x": 18.4,
    "y": -12.7,
    "orientation": 23.5,
}
PLATFORM = {"diameter": 250.0, "thickness": 8.0, "hubRadius": 34.0, "floorZ": -58.0}
SCAN = {"rpm": 6.0, "range": 360.0, "duration": 10.0, "rate": 100, "processing": 1.2}
SENSORS = {
    "horizontal": {
        "origin": [230.0, 0.0, 32.0],
        "direction": [-1.0, 0.0, 0.0],
        "body": {"center": [241.0, 0.0, 32.0], "size": [22.0, 42.0, 16.0]},
    },
    "vertical": {
        "origin": [0.0, 0.0, 262.0],
        "direction": [0.0, 0.0, -1.0],
        "body": {"center": [0.0, 0.0, 273.0], "size": [42.0, 16.0, 22.0]},
    },
}
# Simplified mounting frame: list of axis-aligned boxes in the world frame.
FRAME = [
    {"name": "rail", "center": [131.0, 0.0, -54.0], "size": [278.0, 28.0, 8.0]},
    {"name": "post", "center": [262.0, 0.0, 121.0], "size": [14.0, 14.0, 342.0]},
    {"name": "arm", "center": [131.0, 0.0, 284.0], "size": [278.0, 14.0, 14.0]},
    {"name": "bracketH", "center": [256.0, 0.0, 32.0], "size": [12.0, 24.0, 20.0]},
    {"name": "bracketV", "center": [0.0, 0.0, 279.0], "size": [24.0, 12.0, 10.0]},
]
CALIBRATION = {
    "referenceHorizontal": 150.0,
    "referenceVertical": 200.0,
    "rawHorizontal": 150.8,
    "rawVertical": 199.6,
    "offsetHorizontal": -0.8,
    "offsetVertical": 0.4,
    "residual": 0.1,
    "duration": 3.0,
}
SETTINGS = {
    "port": "/dev/ttyUSB0",
    "ports": ["/dev/ttyUSB0", "/dev/ttyUSB1", "/dev/ttyACM0"],
    "baud": 115200,
    "bauds": [57600, 115200, 230400, 460800],
    "rpm": 6,
    "rpms": [2, 4, 6, 8, 10],
    "rate": 100,
    "rates": [50, 100, 250, 500],
    "minStrength": 100,
    "theme": "dark",
}


def r1(v: float) -> float:
    return round(v, 1)


def r2(v: float) -> float:
    return round(v, 2)


def rot(x: float, y: float, deg: float) -> tuple[float, float]:
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return x * c - y * s, x * s + y * c


def ray_box_2d(ox: float, oy: float, dx: float, dy: float, theta: float) -> tuple[float, float] | None:
    """Intersect a world-frame 2D ray with the rotated box footprint.

    Returns (distance, cos_incidence) or None.
    """
    # world -> platform frame
    px, py = rot(ox, oy, -theta)
    vx, vy = rot(dx, dy, -theta)
    # platform -> object frame
    px, py = rot(px - OBJECT["x"], py - OBJECT["y"], -OBJECT["orientation"])
    vx, vy = rot(vx, vy, -OBJECT["orientation"])
    hx, hy = OBJECT["length"] / 2, OBJECT["width"] / 2
    tmin, tmax = -math.inf, math.inf
    normal_axis = 0
    for axis, (p, v, h) in enumerate(((px, vx, hx), (py, vy, hy))):
        if abs(v) < 1e-12:
            if abs(p) > h:
                return None
            continue
        t1, t2 = (-h - p) / v, (h - p) / v
        if t1 > t2:
            t1, t2 = t2, t1
        if t1 > tmin:
            tmin, normal_axis = t1, axis
        tmax = min(tmax, t2)
    if tmax < max(tmin, 0):
        return None
    cos_inc = abs(vx) if normal_axis == 0 else abs(vy)
    return tmin, cos_inc


def make_samples(rng: random.Random) -> dict:
    n = int(SCAN["duration"] * SCAN["rate"])
    h_org = SENSORS["horizontal"]["origin"]
    v_org = SENSORS["vertical"]["origin"]
    out: dict[str, list] = {"t": [], "angle": [], "h": [], "v": [], "hs": [], "vs": [], "valid": []}
    drift = rng.uniform(0, math.tau)
    for i in range(n):
        t = i / SCAN["rate"]
        theta = SCAN["range"] * i / n
        hit = ray_box_2d(h_org[0], h_org[1], -1.0, 0.0, theta)
        if hit is None:
            h_true, cos_inc = 600.0, 0.05
        else:
            h_true, cos_inc = hit
        v_true = v_org[2] - OBJECT["height"]

        h = h_true + rng.gauss(0, 0.55)
        v = v_true + rng.gauss(0, 0.45)
        hs = 900 + 1500 * cos_inc**0.7 + 120 * math.sin(theta / 23 + drift) + rng.gauss(0, 70)
        vs = 2350 + 160 * math.sin(theta / 41 + drift * 0.5) + rng.gauss(0, 60)
        valid = 1
        # occasional bad readings (low strength, garbage distance)
        u = rng.random()
        if u < 0.011:
            h = rng.choice([0.0, rng.uniform(320, 1200)])
            hs = rng.uniform(8, 70)
            valid = 0
        elif u < 0.018:
            v = rng.choice([0.0, rng.uniform(300, 900)])
            vs = rng.uniform(8, 70)
            valid = 0
        out["t"].append(r2(t))
        out["angle"].append(r2(theta))
        out["h"].append(r1(max(h, 0)))
        out["v"].append(r1(max(v, 0)))
        out["hs"].append(int(max(hs, 0)))
        out["vs"].append(int(max(vs, 0)))
        out["valid"].append(valid)
    return out


def make_cloud(rng: random.Random) -> list[list[float]]:
    L, W, H = OBJECT["length"], OBJECT["width"], OBJECT["height"]
    hx, hy = L / 2, W / 2
    local: list[tuple[float, float, float, str]] = []

    # side faces: horizontal scan rings
    rows = 12
    step = 3.6
    perimeter = [((-hx, -hy), (hx, -hy)), ((hx, -hy), (hx, hy)), ((hx, hy), (-hx, hy)), ((-hx, hy), (-hx, -hy))]
    for k in range(rows):
        z = 3.0 + k * (H - 6.0) / (rows - 1)
        for (ax, ay), (bx, by) in perimeter:
            seg = math.hypot(bx - ax, by - ay)
            m = max(2, int(seg / step))
            nx, ny = (by - ay) / seg, -(bx - ax) / seg  # outward normal
            for j in range(m):
                f = (j + rng.uniform(0.15, 0.85)) / m
                e = rng.gauss(0, 0.35)
                local.append((ax + (bx - ax) * f + nx * e, ay + (by - ay) * f + ny * e, z + rng.gauss(0, 0.25), "s"))
    # top face: jittered grid
    g = 5.2
    nxg, nyg = int(L / g), int(W / g)
    for a in range(nxg):
        for b in range(nyg):
            x = -hx + (a + rng.uniform(0.2, 0.8)) * L / nxg
            y = -hy + (b + rng.uniform(0.2, 0.8)) * W / nyg
            local.append((x, y, H + rng.gauss(0, 0.3), "t"))
    # a few stray points
    for _ in range(int(len(local) * 0.01)):
        bx, by, bz, _k = local[rng.randrange(len(local))]
        local.append((bx + rng.uniform(-6, 6), by + rng.uniform(-6, 6), bz + rng.uniform(-4, 6), "o"))

    pts: list[list[float]] = []
    for x, y, z, _kind in local:
        px, py = rot(x, y, OBJECT["orientation"])
        px, py = px + OBJECT["x"], py + OBJECT["y"]
        phi = math.degrees(math.atan2(py, px))
        reveal = (-phi) % 360.0
        reveal = min(359.5, max(0.0, reveal + rng.uniform(-4, 4)))
        pts.append([r1(px), r1(py), r1(z), r1(reveal)])
    pts.sort(key=lambda p: p[3])
    return pts


def oriented_bbox(cloud: list[list[float]]) -> dict:
    xs, ys, zs = [], [], []
    for x, y, z, _ in cloud:
        lx, ly = rot(x - OBJECT["x"], y - OBJECT["y"], -OBJECT["orientation"])
        # ignore stray points for the box (they are flagged by distance)
        if abs(lx) > OBJECT["length"] / 2 + 2 or abs(ly) > OBJECT["width"] / 2 + 2 or z > OBJECT["height"] + 2:
            continue
        xs.append(lx)
        ys.append(ly)
        zs.append(z)
    return {
        "center": [OBJECT["x"], OBJECT["y"], r1(OBJECT["height"] / 2)],
        "size": [r1(max(xs) - min(xs)), r1(max(ys) - min(ys)), r1(max(zs))],
        "orientation": OBJECT["orientation"],
    }


def make_estimates() -> list[dict | None]:
    keys = ["length", "width", "height", "x", "y", "orientation"]
    amp = [17.0, 13.0, 8.0, 6.5, 5.0, 7.0]
    phase = [0.3, 1.7, 2.9, 4.1, 5.3, 0.9]
    est: list[dict | None] = []
    for p in range(101):
        if p < 6:
            est.append(None)
            continue
        k = (1 - p / 100) ** 1.6
        row = {}
        for i, key in enumerate(keys):
            row[key] = r1(OBJECT[key] + amp[i] * k * math.sin(phase[i] + p * 0.21))
        est.append(row)
    return est


def main() -> None:
    rng = random.Random(SEED)
    samples = make_samples(rng)
    cloud = make_cloud(rng)
    bbox = oriented_bbox(cloud)
    config = {
        "units": {"length": "mm", "angle": "deg", "time": "s", "strength": "a.u."},
        "object": OBJECT,
        "platform": PLATFORM,
        "scan": SCAN,
        "sensors": SENSORS,
        "frame": FRAME,
        "calibration": CALIBRATION,
        "settings": SETTINGS,
    }
    result = {"dimensions": OBJECT, "model": {"center": [OBJECT["x"], OBJECT["y"], r1(OBJECT["height"] / 2)],
              "size": [OBJECT["length"], OBJECT["width"], OBJECT["height"]], "orientation": OBJECT["orientation"]},
              "boundingBox": bbox}
    dump = {"separators": (",", ":")}
    (OUT / "config.json").write_text(json.dumps(config, indent=2) + "\n")
    (OUT / "samples.json").write_text(json.dumps(samples, **dump) + "\n")
    (OUT / "cloud.json").write_text(json.dumps(cloud, **dump) + "\n")
    (OUT / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    (OUT / "estimates.json").write_text(json.dumps(make_estimates(), **dump) + "\n")
    print(f"samples={len(samples['t'])} cloud={len(cloud)} bbox={bbox['size']}")


if __name__ == "__main__":
    main()
