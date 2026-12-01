"""Software 3D renderer for flet.canvas.

Flet has no 3D control, so the scene is projected in Python (numpy) and drawn
as 2D canvas shapes every frame: flat-shaded polygons ordered with the
painter's algorithm, 1 px line batches and round point batches.

Coordinates: Z-up millimetres (shared/mock-data).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import flet as ft
import flet.canvas as cv
import numpy as np

from .data import TOKENS, ease, hex_rgb, mix, rgb_hex

DEG = math.pi / 180
LIGHT = np.array([0.42, -0.6, 0.68])
LIGHT /= np.linalg.norm(LIGHT)
FILL_LIGHT = np.array([-0.55, 0.5, 0.35])
FILL_LIGHT /= np.linalg.norm(FILL_LIGHT)

SCENE_KEYS = list(TOKENS["themes"]["dark"]["scene"].keys())


def palette(theme: str) -> dict[str, tuple[float, ...]]:
    t = TOKENS["themes"][theme]
    p: dict[str, tuple[float, ...]] = {k: hex_rgb(v) for k, v in t["scene"].items()}
    p["viewport"] = hex_rgb(t["viewport"])
    p["foreground"] = hex_rgb(t["foreground"])
    return p


def rot_z(deg: float) -> np.ndarray:
    a = deg * DEG
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


# ---------------------------------------------------------------- geometry
def box_faces(center, size) -> list[tuple[np.ndarray, np.ndarray]]:
    cx, cy, cz = center
    hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
    v = np.array([[cx + x, cy + y, cz + z] for z in (-hz, hz) for y in (-hy, hy) for x in (-hx, hx)])
    quads = [
        ((0, 2, 3, 1), (0, 0, -1)),
        ((4, 5, 7, 6), (0, 0, 1)),
        ((0, 1, 5, 4), (0, -1, 0)),
        ((2, 6, 7, 3), (0, 1, 0)),
        ((0, 4, 6, 2), (-1, 0, 0)),
        ((1, 3, 7, 5), (1, 0, 0)),
    ]
    return [(v[list(q)], np.array(n, dtype=float)) for q, n in quads]


def box_edges(size, cz: float = 0.0) -> np.ndarray:
    hx, hy, hz = size[0] / 2, size[1] / 2, size[2] / 2
    c = np.array([[x, y, z + cz] for z in (-hz, hz) for y in (-hy, hy) for x in (-hx, hx)])
    idx = [(0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7), (0, 4), (1, 5), (2, 6), (3, 7)]
    return np.array([[c[a], c[b]] for a, b in idx])


def cylinder_faces(r: float, z0: float, z1: float, n: int) -> list[tuple[np.ndarray, np.ndarray]]:
    faces = []
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        m = (a + b) / 2
        # slightly overlapping quads hide anti-aliasing seams
        a -= 0.004
        b += 0.004
        q = np.array(
            [
                [r * math.cos(a), r * math.sin(a), z0],
                [r * math.cos(b), r * math.sin(b), z0],
                [r * math.cos(b), r * math.sin(b), z1],
                [r * math.cos(a), r * math.sin(a), z1],
            ]
        )
        faces.append((q, np.array([math.cos(m), math.sin(m), 0.0])))
    ring = np.array(
        [[r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z1] for i in range(n)]
    )
    faces.append((ring, np.array([0.0, 0.0, 1.0])))
    return faces


def circle_segs(r: float, z: float, n: int = 96) -> np.ndarray:
    a = np.linspace(0, 2 * math.pi, n + 1)
    p = np.stack([r * np.cos(a), r * np.sin(a), np.full_like(a, z)], axis=1)
    return np.stack([p[:-1], p[1:]], axis=1)


def segs(pairs) -> np.ndarray:
    return np.asarray(pairs, dtype=float).reshape(-1, 2, 3)


# ---------------------------------------------------------------- camera
@dataclass
class Camera:
    az: float
    el: float
    dist: float
    target: np.ndarray
    fov: float = 30.0
    width: float = 1016.0
    height: float = 600.0

    def basis(self):
        a, b = self.az * DEG, self.el * DEG
        d = np.array([math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b)])
        pos = self.target + self.dist * d
        f = -d
        r = np.array([-math.sin(a), math.cos(a), 0.0])
        u = np.cross(r, f)
        return pos, r, u, f

    def prepare(self) -> None:
        self.pos, self.r, self.u, self.f = self.basis()
        self.focal = (self.height / 2) / math.tan(self.fov * DEG / 2)

    def project(self, p: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        d = p - self.pos
        z = d @ self.f
        zs = np.maximum(z, 1e-3)
        x = self.width / 2 + (d @ self.r) * self.focal / zs
        y = self.height / 2 - (d @ self.u) * self.focal / zs
        return x, y, z


@dataclass
class View:
    """Per-frame visual state computed from the simulation."""

    angle: float = 0.0
    uangle: float = -1.0
    sample: tuple[float, float] | None = None
    e_model: float = 0.0
    e_box: float = 0.0
    e_dims: float = 0.0
    solid: float = 1.0
    points: float = 1.0


@dataclass
class Renderer:
    mock: dict
    theme: str = "dark"
    colors: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        cfg = self.mock["config"]
        self.cfg = cfg
        cam = TOKENS["camera"]
        self.cam = Camera(
            cam["views"]["3d"]["az"],
            cam["views"]["3d"]["el"],
            cam["distance"],
            np.array(cam["target"], float),
            cam["fov"],
        )
        self.colors = palette("dark")
        plat = cfg["platform"]
        r = plat["diameter"] / 2
        t = plat["thickness"]
        self.R = r

        # floor grid
        minor, major = [], []
        z = plat["floorZ"]
        for v in range(-300, 401, 25):
            (major if v % 100 == 0 else minor).append([[v, -300, z], [v, 300, z]])
        for v in range(-300, 301, 25):
            (major if v % 100 == 0 else minor).append([[-300, v, z], [400, v, z]])
        self.grid_minor, self.grid_major = segs(minor), segs(major)

        # static solids
        frame = {b["name"]: b for b in cfg["frame"]}
        self.rail = box_faces(frame["rail"]["center"], frame["rail"]["size"])
        self.hub = cylinder_faces(plat["hubRadius"], plat["floorZ"], -t, 24)
        self.platform = cylinder_faces(r, -t, 0, 48)
        self.upper = [box_faces(b["center"], b["size"]) for n, b in frame.items() if n != "rail"]
        self.sensors = [box_faces(s["body"]["center"], s["body"]["size"]) for s in cfg["sensors"].values()]

        # rotating details (platform frame)
        ticks = []
        for d in range(0, 360, 15):
            a = d * DEG
            ln = 9 if d % 90 == 0 else 4
            ticks.append(
                [
                    [(r - 2) * math.cos(a), (r - 2) * math.sin(a), 0.15],
                    [(r - 2 - ln) * math.cos(a), (r - 2 - ln) * math.sin(a), 0.15],
                ]
            )
        self.marks = np.concatenate([circle_segs(r, 0.15, 96), segs(ticks)])
        self.center = np.concatenate(
            [segs([[[-7, 0, 0.2], [7, 0, 0.2]], [[0, -7, 0.2], [0, 7, 0.2]]]), circle_segs(3, 0.2, 24)]
        )

        o = cfg["object"]
        self.obj = o
        L, W, H = o["length"], o["width"], o["height"]
        self.obj_rot = rot_z(o["orientation"])
        self.obj_pos = np.array([o["x"], o["y"], 0.0])
        self.obj_faces = box_faces([0, 0, H / 2], [L, W, H])
        self.obj_edges = box_edges([L, W, H], H / 2)
        bb = self.mock["result"]["boundingBox"]
        self.bbox_edges = box_edges(bb["size"], bb["size"][2] / 2)
        hx, hy, off = L / 2, W / 2, 18.0
        d = off * 0.7
        self.dims = segs(
            [
                [[-hx, -hy - 3, 0], [-hx, -hy - off - 4, 0]],
                [[hx, -hy - 3, 0], [hx, -hy - off - 4, 0]],
                [[-hx, -hy - off, 0], [hx, -hy - off, 0]],
                [[-hx - 2, -hy - off - 2, 0], [-hx + 2, -hy - off + 2, 0]],
                [[hx - 2, -hy - off - 2, 0], [hx + 2, -hy - off + 2, 0]],
                [[hx + 3, -hy, 0], [hx + off + 4, -hy, 0]],
                [[hx + 3, hy, 0], [hx + off + 4, hy, 0]],
                [[hx + off, -hy, 0], [hx + off, hy, 0]],
                [[hx + off - 2, -hy - 2, 0], [hx + off + 2, -hy + 2, 0]],
                [[hx + off - 2, hy - 2, 0], [hx + off + 2, hy + 2, 0]],
                [[-hx - 2, -hy - 2, H], [-hx - d - 3, -hy - d - 3, H]],
                [[-hx - 2, -hy - 2, 0], [-hx - d - 3, -hy - d - 3, 0]],
                [[-hx - d, -hy - d, 0], [-hx - d, -hy - d, H]],
                [[-hx - d - 2, -hy - d, -2], [-hx - d + 2, -hy - d, 2]],
                [[-hx - d - 2, -hy - d, H - 2], [-hx - d + 2, -hy - d, H + 2]],
            ]
        )
        self.center_mark = np.concatenate(
            [segs([[[-6, 0, 0.3], [6, 0, 0.3]], [[0, -6, 0.3], [0, 6, 0.3]]]), circle_segs(3.5, 0.3, 24)]
        )
        self.anchors = np.array(
            [[0, -hy - off - 7, 0], [hx + off + 9, 0, 0], [-hx - d - 9, -hy - d - 9, H / 2]]
        )
        self.labels = [f"{L:.1f}", f"{W:.1f}", f"{H:.1f}"]

        cloud = np.asarray(self.mock["cloud"], dtype=float)
        self.cloud = cloud[:, :3]
        self.reveal = cloud[:, 3]

    # ------------------------------------------------------------ colours
    def lerp_theme(self, k: float) -> bool:
        target = palette(self.theme)
        moving = False
        for key, t in target.items():
            c = self.colors[key]
            if sum(abs(a - b) for a, b in zip(c[:3], t[:3], strict=False)) > 0.003:
                self.colors[key] = mix(c, t, k)
                moving = True
            else:
                self.colors[key] = t
        return moving

    def col(self, key: str, alpha: float = 1.0) -> str:
        return rgb_hex(self.colors[key], alpha)

    def shade(self, key: str, n: np.ndarray, alpha: float = 1.0) -> str:
        base = self.colors[key]
        k = 0.58 + 0.5 * max(0.0, float(n @ LIGHT)) + 0.12 * max(0.0, float(n @ FILL_LIGHT)) + 0.08 * n[2]
        return rgb_hex(tuple(min(1.0, c * k) for c in base[:3]), alpha)

    # ------------------------------------------------------------ primitives
    def _lines(
        self, pairs: np.ndarray, color: str, width: float = 1.0, dash: list[float] | None = None
    ) -> cv.Shape | None:
        if len(pairs) == 0:
            return None
        flat = pairs.reshape(-1, 3)
        x, y, z = self.cam.project(flat)
        ok = (z[0::2] > 1) & (z[1::2] > 1)
        if not ok.any():
            return None
        xs, ys = x.reshape(-1, 2)[ok], y.reshape(-1, 2)[ok]
        pts: list[ft.Offset | tuple[float, float]] = [
            (float(a), float(b)) for a, b in zip(xs.ravel(), ys.ravel(), strict=False)
        ]
        paint = ft.Paint(color=color, stroke_width=width, stroke_dash_pattern=dash)
        return cv.Points(points=pts, point_mode=cv.PointMode.LINES, paint=paint)

    def _faces(self, faces, key: str, xf=None, alpha: float = 1.0, cull: bool = True):
        """Returns [(depth, shape)] for visible faces."""
        out = []
        for verts, n in faces:
            if xf is not None:
                rmat, tvec = xf
                verts = verts @ rmat.T + tvec
                n = rmat @ n
            c = verts.mean(axis=0)
            if cull and float(n @ (self.cam.pos - c)) <= 0:
                continue
            x, y, z = self.cam.project(verts)
            if (z < 1).any():
                continue
            els: list[cv.Path.PathElement] = [cv.Path.MoveTo(float(x[0]), float(y[0]))]
            els += [cv.Path.LineTo(float(a), float(b)) for a, b in zip(x[1:], y[1:], strict=False)]
            els.append(cv.Path.Close())
            out.append(
                (
                    float((c - self.cam.pos) @ self.cam.f),
                    cv.Path(els, paint=ft.Paint(color=self.shade(key, n, alpha))),
                )
            )
        return out

    def _points(self, p: np.ndarray, color: str, size: float) -> cv.Shape | None:
        if len(p) == 0:
            return None
        x, y, z = self.cam.project(p)
        ok = z > 1
        pts: list[ft.Offset | tuple[float, float]] = [
            (float(a), float(b)) for a, b in zip(x[ok], y[ok], strict=False)
        ]
        return cv.Points(
            points=pts,
            point_mode=cv.PointMode.POINTS,
            paint=ft.Paint(color=color, stroke_width=size, stroke_cap=ft.StrokeCap.ROUND),
        )

    # ------------------------------------------------------------ frame
    def render(self, v: View) -> list[cv.Shape]:
        cam = self.cam
        cam.prepare()
        shapes: list[cv.Shape | None] = []
        add = shapes.append

        add(self._lines(self.grid_minor, self.col("gridMinor")))
        add(self._lines(self.grid_major, self.col("gridMajor")))

        # bottom group: rail, hub, platform (fixed order: they never overlap differently)
        for group, key in ((self.rail, "frame"), (self.hub, "frame"), (self.platform, "platform")):
            for _, s in sorted(self._faces(group, key), key=lambda t: -t[0]):
                add(s)

        prot = rot_z(v.angle)
        zero = np.zeros(3)

        def to_world(local: np.ndarray, obj: bool = False) -> np.ndarray:
            p = local
            if obj:
                p = p @ self.obj_rot.T + self.obj_pos
            return p @ prot.T

        def seg_world(pairs: np.ndarray, obj: bool = False) -> np.ndarray:
            return to_world(pairs.reshape(-1, 3), obj).reshape(-1, 2, 3)

        # upper frame + sensors: split around the object by depth (painter's approximation)
        obj_c = to_world(np.array([[0, 0, self.obj["height"] / 2]]), True)[0]
        obj_depth = float((obj_c - cam.pos) @ cam.f)
        uppers = []
        for faces in self.upper:
            uppers += [(d, s, "frame") for d, s in self._faces(faces, "frame")]
        for faces in self.sensors:
            uppers += [(d, s, "sensor") for d, s in self._faces(faces, "sensor")]
        uppers.sort(key=lambda t: -t[0])
        behind = [s for d, s, _ in uppers if d > obj_depth + 60]
        front = [s for d, s, _ in uppers if d <= obj_depth + 60]
        shapes += behind

        # rotating platform details
        add(self._lines(seg_world(self.marks), self.col("platformEdge")))
        add(self._lines(seg_world(self.center), self.col("bbox", 0.8)))

        # object (translucent) / reconstructed model
        rmat = prot @ self.obj_rot
        tvec = prot @ self.obj_pos
        a_obj = 0.5 * (1 - v.e_model) * v.solid
        if a_obj > 0.01:
            for _, s in sorted(
                self._faces(self.obj_faces, "object", (rmat, tvec), a_obj), key=lambda t: -t[0]
            ):
                add(s)
            add(
                self._lines(
                    seg_world(self.obj_edges, True), self.col("object", 0.75 * (1 - v.e_model) * v.solid)
                )
            )

        # point cloud
        if v.points > 0.01 and v.uangle >= 0:
            vis = self.reveal <= v.uangle
            fresh = vis & (self.reveal > v.uangle - 30)
            old = vis & ~fresh
            pts_c = self.colors["points"]
            add(self._points(to_world(self.cloud[old]), rgb_hex(pts_c, 0.85 * v.points), 2.2))
            add(
                self._points(
                    to_world(self.cloud[fresh]), rgb_hex(mix(pts_c, (1, 1, 1, 1), 0.35), v.points), 3.4
                )
            )

        if v.e_model > 0.001 and v.solid > 0.01:
            sc = np.diag([1, 1, max(0.001, v.e_model)])
            faces = [(f @ sc.T, n) for f, n in self.obj_faces]
            for _, s in sorted(
                self._faces(faces, "model", (rmat, tvec), 0.16 * v.e_model * v.solid), key=lambda t: -t[0]
            ):
                add(s)
            edges = (self.obj_edges.reshape(-1, 3) @ sc.T).reshape(-1, 2, 3)
            add(self._lines(seg_world(edges, True), self.col("model", v.e_model * v.solid), 1.2))

        if v.e_box > 0.001:
            add(self._lines(seg_world(self.bbox_edges, True), self.col("bbox", 0.9 * v.e_box), 1.0, [4, 3]))
        if v.e_dims > 0.001:
            add(self._lines(seg_world(self.dims, True), self.col("dimension", v.e_dims)))
            add(self._lines(seg_world(self.center_mark, True), self.col("dimension", 0.8 * v.e_dims)))

        # beams
        if v.sample is not None:
            sh = self.cfg["sensors"]["horizontal"]["origin"]
            sv = self.cfg["sensors"]["vertical"]["origin"]
            h, vv = v.sample
            beams, dots = [], []
            if h > 0:
                beams.append([sh, [sh[0] - h, sh[1], sh[2]]])
                dots.append([sh[0] - h, sh[1], sh[2]])
            if vv > 0:
                beams.append([sv, [sv[0], sv[1], sv[2] - vv]])
                dots.append([sv[0], sv[1], sv[2] - vv])
            add(self._lines(segs(beams), self.col("beam", 0.85)))
            if dots:
                x, y, z = cam.project(np.array(dots, float))
                for a, b in zip(x, y, strict=False):
                    add(cv.Circle(float(a), float(b), 2.4, paint=ft.Paint(color=self.col("beam"))))

        shapes += front
        _ = zero

        # dimension labels
        if v.e_dims > 0.001:
            x, y, _z = cam.project(to_world(self.anchors, True))
            bg = rgb_hex(self.colors["viewport"], 0.8 * v.e_dims)
            fg = rgb_hex(self.colors["foreground"], v.e_dims)
            for text, a, b in zip(self.labels, x, y, strict=False):
                w = len(text) * 6.6 + 8
                add(cv.Rect(float(a) - w / 2, float(b) - 8, w, 16, border_radius=3, paint=ft.Paint(color=bg)))
                add(
                    cv.Text(
                        float(a),
                        float(b),
                        text,
                        style=ft.TextStyle(size=11, color=fg, font_family="Geist Mono"),
                        alignment=ft.Alignment.CENTER,
                    )
                )

        shapes += self._gizmo()
        return [s for s in shapes if s is not None]

    def _gizmo(self) -> list[cv.Shape]:
        cam = self.cam
        ox, oy = 46.0, cam.height - 46.0
        out: list[cv.Shape] = []
        for vec, label, key in (
            ((1, 0, 0), "X", "axisX"),
            ((0, 1, 0), "Y", "axisY"),
            ((0, 0, 1), "Z", "axisZ"),
        ):
            vv = np.array(vec, float)
            sx, sy = float(vv @ cam.r), -float(vv @ cam.u)
            color = self.col(key)
            out.append(
                cv.Line(ox, oy, ox + sx * 28, oy + sy * 28, paint=ft.Paint(color=color, stroke_width=1.25))
            )
            out.append(
                cv.Text(
                    ox + sx * 38,
                    oy + sy * 38,
                    label,
                    style=ft.TextStyle(
                        size=10, color=color, font_family="Geist Mono", weight=ft.FontWeight.W_500
                    ),
                    alignment=ft.Alignment.CENTER,
                )
            )
        return out


def view_state(sim, show_points: float, show_solid: float) -> View:
    """Map the simulation to renderer parameters (same timings as the other apps)."""
    done = sim.phase == "completed"
    t = sim.reveal_t
    i = sim.sample_index
    sample = (sim.samples["h"][i], sim.samples["v"][i]) if sim.sensors_live else None
    uangle = -1.0 if sim.phase == "idle" else 1e4 if sim.phase in ("processing", "completed") else sim.angle
    return View(
        angle=sim.angle,
        uangle=uangle,
        sample=sample,
        e_model=ease(t / 0.7) if done else 0.0,
        e_box=ease((t - 0.15) / 0.6) if done else 0.0,
        e_dims=ease((t - 0.35) / 0.6) if done else 0.0,
        solid=show_solid,
        points=show_points,
    )
