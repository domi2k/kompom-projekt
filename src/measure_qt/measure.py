"""Box dimensions from one full turn of the platform. All lengths are centimetres.

The side lidar looks at the rotation axis, so each reading is a point on the box outline:
its distance from the axis is `side_radius - reading`. A rectangle is fitted to that outline.
The top lidar looks down at the axis and gives the height.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, replace
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

from .settings import Settings

TOLERANCE = 2.0
BACKGROUND_MARGIN = 2.0


@dataclass(frozen=True)
class Calibration:
    side_background_cm: float  # side reading when the beam passes the box
    top_baseline_cm: float  # top reading of the empty platform
    side_offset_cm: float  # added to every side reading
    # The settings this calibration was made with. It is only valid together with them.
    side_radius_cm: float  # side lidar to the rotation axis
    side_height_cm: float  # side beam above the platform
    far_mode_cm: float  # how much too far the side lidar reads in its far mode
    rotation_sign: int  # -1 if positive steps turn the platform clockwise seen from above

    def settings(self) -> dict[str, float]:
        names = ("side_radius_cm", "side_height_cm", "far_mode_cm", "rotation_sign")
        return {name: getattr(self, name) for name in names}

    def matches(self, settings: Settings) -> bool:
        return all(getattr(settings, name) == value for name, value in self.settings().items())

    @classmethod
    def load(cls, path: Path) -> Calibration | None:
        """None if there is no calibration yet or it was saved by an older version of the app."""
        data = json.loads(path.read_text()) if path.exists() else {}
        return cls.from_dict(data) if data.keys() >= cls.__dataclass_fields__.keys() else None

    @classmethod
    def from_dict(cls, data: dict) -> Calibration:
        """Older files also hold the platform radius, which the measurement does not need."""
        return cls(**{name: data[name] for name in cls.__dataclass_fields__})

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(asdict(self), indent=2) + "\n")


@dataclass(frozen=True)
class Sample:
    sensor: str  # "side" or "top"
    angle: float  # degrees turned since the scan started
    distance: int
    strength: int

    def valid(self, min_strength: int) -> bool:
        # The sensor reports strength 65535 when it is blinded by glare.
        return 10 <= self.distance <= 1200 and min_strength <= self.strength < 65535


def readings(samples: list[Sample], sensor: str, min_strength: int) -> tuple[np.ndarray, np.ndarray]:
    """Angles [deg] and distances of the valid samples of one sensor."""
    rows = [(s.angle, s.distance) for s in samples if s.sensor == sensor and s.valid(min_strength)]
    if len(rows) < 100:
        raise ValueError(f"Too few valid readings from the {sensor} lidar")
    angle, distance = np.array(rows, dtype=float).T
    return angle, distance


def far_mode(strength: np.ndarray) -> np.ndarray:
    """True where the side lidar is in its far mode.

    The lidar switches its sensitivity by itself. In the far mode it reads about 2 cm too far.
    The switch shows as a sudden jump of the signal strength: up when the signal gets weak,
    down when it gets strong. Strength above 20000 only occurs in the normal mode.
    """
    far = np.zeros(len(strength), dtype=bool)
    known = False
    for i in range(2, len(strength)):
        before, now = strength[i - 2], strength[i]
        if now > 20000:
            was_far, far[i] = False, False
        elif before < 2500 and now > 2.5 * before:
            was_far, far[i] = False, True
        elif before > 9000 and now < 0.5 * before:
            was_far, far[i] = True, False
        else:
            far[i] = far[i - 1]
            continue
        if not known:  # the first switch also tells the mode before it
            far[:i] = was_far
            known = True
    return far


def side_outline(
    samples: list[Sample], c: Calibration, min_strength: int
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Side readings of the box: degrees turned and corrected distances, one per degree.

    The third array holds the degrees where the beam passed the box and hit the background.
    """
    side = [s for s in samples if s.sensor == "side"]
    degree = np.array([int(s.angle) % 360 for s in side], dtype=int)
    raw = np.array([s.distance for s in side], dtype=float)
    valid = np.array([s.valid(min_strength) for s in side], dtype=bool)
    distance = raw + c.side_offset_cm - c.far_mode_cm * far_mode(np.array([s.strength for s in side]))
    # A reading is the box or the background. Anything in between is a glitch and is ignored.
    box = valid & (np.abs(c.side_radius_cm - distance) <= c.side_radius_cm)
    background = valid & (raw >= c.side_background_cm - BACKGROUND_MARGIN)
    degrees = np.unique(degree[box])
    medians = np.array([np.median(distance[box & (degree == d)]) for d in degrees])
    return degrees, medians, np.unique(degree[background])


def beam_angle(degrees: np.ndarray, c: Calibration) -> np.ndarray:
    return np.radians((degrees + 0.5) * c.rotation_sign)


def outline_points(degrees: np.ndarray, distance: np.ndarray, c: Calibration) -> np.ndarray:
    """Points on the box in the platform frame, so they do not move when the platform turns."""
    a, r = beam_angle(degrees, c), c.side_radius_cm - distance
    return np.column_stack((r * np.cos(a), -r * np.sin(a)))


def point_cloud(samples: list[Sample], c: Calibration, min_strength: int) -> list[list[float]]:
    """Points to draw: [x, y, z, degrees turned]."""
    degrees, distance, _ = side_outline(samples, c, min_strength)
    # Whole-centimetre readings draw rings around the axis. Averaging the neighbours removes them.
    apart = np.abs((degrees[:, None] - degrees + 180) % 360 - 180)
    smooth = np.array([distance[near].mean() for near in apart <= 4])
    cloud = [
        [x, y, c.side_height_cm, float(d)]
        for (x, y), d in zip(outline_points(degrees, smooth, c).tolist(), degrees, strict=True)
    ]
    top = [s.distance for s in samples if s.sensor == "top" and s.valid(min_strength)]
    if top:
        cloud.append([0.0, 0.0, c.top_baseline_cm - float(np.mean(top)), 0.0])
    return cloud


def rotate(xy: np.ndarray, a: float | np.ndarray) -> np.ndarray:
    c, s = np.cos(a), np.sin(a)
    return np.column_stack((xy[:, 0] * c - xy[:, 1] * s, xy[:, 0] * s + xy[:, 1] * c))


# A rectangle is p = [centre x, centre y, half length, half width, rotation].


def edge_distance(points: np.ndarray, p: np.ndarray) -> np.ndarray:
    """Distance of each point from the rectangle outline, negative inside."""
    q = np.abs(rotate(points - p[:2], -p[4])) - p[2:4]
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(axis=1), 0)


def expected_reading(angle: np.ndarray, p: np.ndarray, radius: float) -> np.ndarray:
    """Side reading the rectangle would give at each angle; inf where the beam passes it."""
    to_sensor = np.column_stack((np.cos(angle), -np.sin(angle)))
    origin = rotate(radius * to_sensor - p[:2], -p[4])
    direction = rotate(-to_sensor, -p[4])
    direction[np.abs(direction) < 1e-10] = 1e-10
    t1, t2 = (-p[2:4] - origin) / direction, (p[2:4] - origin) / direction
    near, far = np.minimum(t1, t2).max(axis=1), np.maximum(t1, t2).min(axis=1)
    return np.where(far >= near, near, np.inf)


def fit_rectangle(samples: list[Sample], c: Calibration, min_strength: int) -> np.ndarray:
    degrees, d, missed_degrees = side_outline(samples, c, min_strength)
    seen = np.union1d(degrees, missed_degrees)
    if len(seen) < 16:
        raise ValueError("Too few valid readings from the side lidar")
    if len(degrees) < 16:
        raise ValueError("No box found on the platform")
    if np.diff(np.r_[seen, seen[0] + 360]).max() > 10:
        raise ValueError("The side lidar lost the box: a corner is closer than 10 cm, or there is glare")

    a, missed = beam_angle(degrees, c), beam_angle(missed_degrees, c)
    points = outline_points(degrees, d, c)
    limit = c.side_radius_cm  # the box turns in front of the lidar, so it cannot reach further
    best, best_score = np.zeros(5), np.inf
    # The fit only finds the nearest solution, so start it from several rotations.
    for start in np.radians(np.arange(0, 90, 5)):
        low, high = np.percentile(rotate(points, -start), [2, 98], axis=0)
        centre = rotate(((low + high) / 2)[None, :], start)[0]
        half = np.clip((high - low) / 2, 0.3, limit - 0.1)
        p = least_squares(
            lambda p: edge_distance(points, p),
            np.r_[centre, half, start],
            bounds=([-limit, -limit, 0.25, 0.25, -7], [limit, limit, limit, limit, 7]),
            loss="soft_l1",
            f_scale=TOLERANCE,
        ).x
        error = np.abs(expected_reading(a, p, c.side_radius_cm) - d)
        conflict = np.isfinite(expected_reading(missed, p, c.side_radius_cm)).mean() if len(missed) else 0
        score = np.minimum(error, 4 * TOLERANCE).mean() + 2 * TOLERANCE * conflict
        if score < best_score:
            best, best_score, inliers, best_conflict = p, score, (error <= TOLERANCE).mean(), conflict

    corners = rotate(np.array([[1, 1], [1, -1], [-1, 1], [-1, -1]]) * best[2:4], best[4]) + best[:2]
    if inliers < 0.65 or best_conflict > 0.2 or np.linalg.norm(corners, axis=1).max() > limit + TOLERANCE:
        raise ValueError("The outline does not look like a box")
    return best


def measure(samples: list[Sample], c: Calibration, min_strength: int) -> dict[str, float]:
    x, y, half_length, half_width, rotation = fit_rectangle(samples, c, min_strength)
    if half_length < half_width:
        half_length, half_width, rotation = half_width, half_length, rotation + np.pi / 2

    p = np.array([x, y, half_length, half_width, rotation])
    if edge_distance(np.zeros((1, 2)), p)[0] > -1:
        raise ValueError("The box must cover the centre of the platform")
    _, top = readings(samples, "top", min_strength)
    heights = c.top_baseline_cm - top
    close = np.abs(heights - np.median(heights)) <= TOLERANCE
    if np.median(heights) <= BACKGROUND_MARGIN or close.mean() < 0.9:
        raise ValueError("The top lidar does not see a flat box top")

    return {
        "length": 2 * float(half_length),
        "width": 2 * float(half_width),
        # The sensor reports whole centimetres; averaging recovers the fraction.
        "height": float(heights[close].mean()),
        "x": float(x),
        "y": float(y),
        "orientation": float(np.degrees(rotation) % 180),
    }


def empty_platform(samples: list[Sample], s: Settings) -> Calibration:
    """Calibration step 1: what both lidars see without a box."""
    medians = {}
    for sensor in ("side", "top"):
        _, distance = readings(samples, sensor, s.min_strength)
        medians[sensor] = float(np.median(distance))
        if np.percentile(np.abs(distance - medians[sensor]), 90) > BACKGROUND_MARGIN:
            raise ValueError(f"The {sensor} lidar readings vary. Is the platform empty?")
    c = Calibration(
        side_background_cm=medians["side"],
        top_baseline_cm=medians["top"],
        side_offset_cm=0,
        side_radius_cm=s.side_radius_cm,
        side_height_cm=s.side_height_cm,
        far_mode_cm=s.far_mode_cm,
        rotation_sign=s.rotation_sign,
    )
    if c.side_background_cm <= 2 * c.side_radius_cm + BACKGROUND_MARGIN:
        raise ValueError("The side lidar sees something on the platform")
    return c


def calibrate_with_cube(samples: list[Sample], c: Calibration, size: float, min_strength: int) -> Calibration:
    """Calibration step 2: correct both lidars so that a cube of known size measures `size`."""
    # Checks that the cube is in place and gives the height error to correct.
    height = measure(samples, c, min_strength)["height"]
    for _ in range(3):  # an offset error shows up about twice in length and width
        _, _, half_length, half_width, _ = fit_rectangle(samples, c, min_strength)
        c = replace(c, side_offset_cm=c.side_offset_cm + float(half_length + half_width - size) / 2)
    return replace(c, top_baseline_cm=c.top_baseline_cm + size - height)
