"""Flet implementation: flet-shadcn-ui controls, flet-charts, canvas-based 3D.

Environment variables:
    MEASURE_FPS=1          print the measured 3D frame rate every 2 s
    MEASURE_X / MEASURE_Y  initial window position
"""

from __future__ import annotations

import asyncio
import math
import os
import time
from dataclasses import dataclass
from typing import cast

import flet as ft
import flet.canvas as cv
import flet_charts as fch
import flet_shadcn_ui as shad
import numpy as np

from .data import SHARED, TOKENS, css, ease, fmt, load_mock
from .renderer import Renderer, view_state
from .sim import LABELS, Sim

LUC = shad.LucideIcons
CAM = TOKENS["camera"]
LAYOUT = TOKENS["layout"]
BAR = LAYOUT["chartBarHeight"]
EASE = ft.AnimationCurve.EASE_OUT_CUBIC
MINUS = "—"


@dataclass
class Seg:
    """Segmented control parts that are re-coloured on theme change."""

    box: ft.Container
    indicator: ft.Container
    labels: list[ft.Text]
    options: list[str]
    outlined: bool


class Tween:
    """Number that eases toward its target (Flet has no animated text)."""

    def __init__(self) -> None:
        self.value: float | None = None
        self.start = 0.0
        self.target = 0.0
        self.t0 = 0.0
        self.dur = 0.6

    def set(self, target: float | None, dur: float) -> None:
        if target is None:
            self.value = None
            return
        if self.value is None:
            self.value = self.start = self.target = target
            return
        if target != self.target:
            self.start, self.target, self.t0, self.dur = self.value, target, time.perf_counter(), dur

    def step(self) -> float | None:
        if self.value is None:
            return None
        t = (time.perf_counter() - self.t0) / self.dur if self.dur > 0 else 1
        self.value = self.start + (self.target - self.start) * ease(t)
        return self.value


class App:
    def __init__(self, page: ft.Page) -> None:
        self.page = page
        self.mock = load_mock()
        self.sim = Sim(self.mock)
        self.r = Renderer(self.mock)
        self.theme = "dark"
        self.t = TOKENS["themes"]["dark"]
        self.themed: list[tuple[object, str, str, float | None]] = []
        self.segs: list[Seg] = []
        self.dialogs: list[ft.AlertDialog] = []

        s = self.mock["config"]["settings"]
        self.settings = {k: s[k] for k in ("port", "baud", "rpm", "rate", "minStrength")}
        self.show_points = True
        self.show_solid = True
        self.vis_points = 1.0
        self.vis_solid = 1.0
        self.view = "3d"
        self.chart_mode = "distance"
        self.chart_open = True
        self.chart_h = LAYOUT["chartHeight"]
        self.plotted = -1
        self.shift = False
        self.cam_anim: tuple[float, dict, dict] | None = None
        self.dirty = True
        self.tweens = [Tween() for _ in range(6)]
        self.cal_state = "ready"
        self.cal_progress = 0.0
        self.cal_open = False
        self.fps_frames = 0
        self.fps_t0 = time.perf_counter()

    # ------------------------------------------------------------------ helpers
    def c(self, key: str, alpha: float | None = None) -> str:
        chart = {"chartH": "horizontal", "chartV": "vertical", "chartGrid": "grid"}
        v = self.t["chart"][chart[key]] if key in chart else self.t[key]
        if alpha is None:
            return css(v)
        r, g, b = int(v[1:3], 16), int(v[3:5], 16), int(v[5:7], 16)
        return f"#{round(alpha * 255):02X}{r:02X}{g:02X}{b:02X}"

    def tc(self, control, attr: str, key: str, alpha: float | None = None):
        """Bind a colour attribute to a theme token (re-applied on theme change)."""
        self.themed.append((control, attr, key, alpha))
        setattr(control, attr, self.c(key, alpha))
        return control

    def text(self, value: str, key: str = "muted", size: int = 12, mono: bool = False, **kw) -> ft.Text:
        t = ft.Text(value, size=size, font_family="Geist Mono" if mono else "Geist", no_wrap=True, **kw)
        return self.tc(t, "color", key)

    def segmented(
        self,
        options: list[tuple[str, str]],
        value: str,
        on_change,
        width: float | None = None,
        height: int = 24,
        size: int = 11,
        outlined: bool = False,
    ) -> ft.Container:
        """Segmented control with a sliding indicator (same as the other apps)."""
        n = len(options)
        widths = [((width - 4) / n) if width else len(lbl) * 6.4 + 16 for _, lbl in options]
        lefts = [2 + sum(widths[:i]) for i in range(n)]
        idx = [v for v, _ in options].index(value)
        indicator = ft.Container(
            left=lefts[idx],
            top=2,
            width=widths[idx],
            height=height - 4,
            border_radius=4,
            animate_position=ft.Animation(200, EASE),
        )
        self.tc(indicator, "bgcolor", "pressed" if outlined else "background")
        if not outlined:
            indicator.border = ft.Border.all(1, self.c("border"))
        labels = []

        def pick(i: int):
            def handler(e):
                indicator.left, indicator.width = lefts[i], widths[i]
                for j, t in enumerate(labels):
                    t.color = self.c("foreground" if j == i else "muted")
                box.data = options[i][0]
                box.update()
                on_change(options[i][0])

            return handler

        items = []
        for i, (_v, lbl) in enumerate(options):
            t = ft.Text(
                lbl, size=size, font_family="Geist", color=self.c("foreground" if i == idx else "muted")
            )
            labels.append(t)
            items.append(
                ft.Container(
                    t,
                    left=lefts[i],
                    top=0,
                    width=widths[i],
                    height=height,
                    alignment=ft.Alignment.CENTER,
                    on_click=pick(i),
                )
            )
        box = ft.Container(
            content=ft.Stack([indicator, *items]),
            width=width or (sum(widths) + 4),
            height=height,
            border_radius=6,
            animate=ft.Animation(240, EASE),
            data=value,
        )
        if outlined:
            box.border = ft.Border.all(1, self.c("borderStrong"))
            box.bgcolor = ft.Colors.TRANSPARENT
        else:
            self.tc(box, "bgcolor", "hover")
        self.segs.append(Seg(box, indicator, labels, [v for v, _ in options], outlined))
        return box

    def hairline(self, vertical: bool = False) -> ft.Container:
        box = ft.Container(
            width=1 if vertical else None, height=None if vertical else 1, animate=ft.Animation(240, EASE)
        )
        return self.tc(box, "bgcolor", "border")

    # ------------------------------------------------------------------ layout
    def build(self) -> ft.Control:
        p = self.page
        self.canvas = cv.Canvas(shapes=[], expand=True, on_resize=self.on_resize)
        self.gesture = ft.GestureDetector(
            content=self.canvas,
            expand=True,
            drag_interval=8,
            on_pan_update=self.on_pan,
            on_scroll=self.on_scroll,
            on_secondary_long_press_start=self.on_rpan_start,
            on_secondary_long_press_move_update=self.on_rpan,
            left=0,
            top=0,
            right=0,
            bottom=0,
        )
        self.viewport = ft.Container(
            content=ft.Stack([self.gesture, self.toolbar()], expand=True),
            expand=True,
            animate=ft.Animation(240, EASE),
        )
        self.tc(self.viewport, "bgcolor", "viewport")
        main = ft.Column([self.viewport, self.chart_panel()], spacing=0, expand=True)
        root = ft.Row(
            [main, self.side_panel()],
            spacing=0,
            expand=True,
            vertical_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        self.root_box = self.tc(
            ft.Container(content=root, expand=True, animate=ft.Animation(240, EASE)), "bgcolor", "background"
        )
        self.kb = ft.KeyboardListener(
            content=self.root_box, autofocus=True, on_key_down=self.on_key, on_key_up=self.on_key_up
        )
        self.settings_dialog = self.build_settings()
        self.cal_dialog = self.build_calibration()
        p.on_keyboard_event = lambda e: setattr(self, "shift", bool(e.shift))
        return shad.Theme(
            content=self.kb, color_scheme=shad.ColorScheme.ZINC, radius=ft.BorderRadius.all(6), expand=True
        )

    def tool(self, icon, tip: str, on_click, active: bool = False) -> shad.Tooltip:
        b = shad.IconButton(
            icon=icon, variant=shad.ButtonVariant.GHOST, icon_size=14, width=28, height=28, on_click=on_click
        )
        b.data = active
        self.style_tool(b)
        return shad.Tooltip(content=b, message=tip, wait_duration=ft.Duration(milliseconds=400))

    def btn(self, key: str) -> shad.IconButton:
        return cast(shad.IconButton, self.tools[key].content)

    def style_tool(self, b: shad.IconButton) -> None:
        active = bool(b.data)
        b.bgcolor = self.c("pressed") if active else ft.Colors.TRANSPARENT
        b.hover_bgcolor = self.c("pressed") if active else self.c("hover")
        b.color = self.c("foreground") if active else self.c("muted")
        b.hover_color = self.c("foreground")

    def toolbar(self) -> ft.Container:
        self.tools = {
            "3d": self.tool(LUC.ROTATE_3D, "3D view", lambda e: self.set_view("3d"), True),
            "top": self.tool(LUC.SQUARE_DASHED, "Top view", lambda e: self.set_view("top")),
            "side": self.tool(LUC.RECTANGLE_HORIZONTAL, "Side view", lambda e: self.set_view("side")),
            "points": self.tool(LUC.GRIP, "Point cloud", self.toggle_points, True),
            "solid": self.tool(LUC.BOX, "Solid model", self.toggle_solid, True),
            "reset": self.tool(LUC.ROTATE_CCW, "Reset camera", lambda e: self.set_view("3d")),
        }

        def div() -> ft.Container:
            return ft.Container(
                content=self.hairline(True), height=16, padding=ft.Padding.symmetric(horizontal=2)
            )

        t = self.tools
        bar = ft.Container(
            content=ft.Row(
                [t["3d"], t["top"], t["side"], div(), t["points"], t["solid"], div(), t["reset"]],
                spacing=2,
                tight=True,
            ),
            padding=2,
            border_radius=8,
            left=12,
            top=12,
            animate=ft.Animation(240, EASE),
        )
        self.tc(bar, "bgcolor", "popover", 0.9)
        bar.border = ft.Border.all(1, self.c("border"))
        self.toolbar_box = bar
        return bar

    def row(self, label: str, unit: str) -> tuple[ft.Container, ft.Text]:
        value = self.text(MINUS, "subtle", 12, mono=True)
        box = ft.Container(
            content=ft.Row(
                [
                    ft.Container(self.text(label, "muted", 12), expand=True),
                    value,
                    ft.Container(
                        self.text(unit, "subtle", 11, mono=True), width=28, padding=ft.Padding.only(left=6)
                    ),
                ],
                spacing=0,
            ),
            height=26,
        )
        return box, value

    def side_panel(self) -> ft.Container:
        self.port_text = self.text(self.settings["port"].replace("/dev/", ""), "subtle", 11, mono=True)
        dot = self.tc(ft.Container(width=6, height=6, border_radius=3), "bgcolor", "accent")
        gear = shad.IconButton(
            icon=LUC.SETTINGS,
            variant=shad.ButtonVariant.GHOST,
            icon_size=14,
            width=28,
            height=28,
            on_click=lambda e: self.open_settings(),
        )
        self.gear = gear
        status = ft.Row(
            [dot, self.text("Connected", "foreground", 12), self.port_text, ft.Container(expand=True), gear],
            spacing=8,
            height=32,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

        self.result_rows = []
        result_col = []
        for label, unit in (
            ("Length", "mm"),
            ("Width", "mm"),
            ("Height", "mm"),
            ("Position X", "mm"),
            ("Position Y", "mm"),
            ("Orientation", "°"),
        ):
            box, val = self.row(label, unit)
            self.result_rows.append(val)
            result_col.append(box)

        self.phase_text = self.text("Idle", "muted", 12, animate_opacity=ft.Animation(150, EASE))
        self.pct_text = self.text("0", "foreground", 12, mono=True)
        phase_row = ft.Container(
            ft.Row(
                [
                    ft.Container(self.phase_text, expand=True),
                    self.pct_text,
                    ft.Container(
                        self.text("%", "subtle", 11, mono=True), width=28, padding=ft.Padding.only(left=6)
                    ),
                ],
                spacing=0,
            ),
            height=26,
        )
        self.progress = shad.Progress(value=0, bar_height=4)
        self.tc(self.progress, "color", "accent")
        self.tc(self.progress, "bgcolor", "border")
        self.angle_box, self.angle_text = self.row("Platform", "°")
        self.h_box, self.h_text = self.row("Horizontal", "mm")
        self.v_box, self.v_text = self.row("Vertical", "mm")

        self.start_btn = shad.Button(
            "Start", size=shad.ButtonSize.SM, leading=LUC.PLAY, expand=True, on_click=self.on_primary
        )
        self.stop_btn = shad.Button(
            "Stop",
            size=shad.ButtonSize.SM,
            leading=LUC.SQUARE,
            variant=shad.ButtonVariant.OUTLINE,
            expand=True,
            on_click=self.on_stop,
            disabled=True,
        )
        self.cal_btn = shad.Button(
            "Calibrate",
            size=shad.ButtonSize.SM,
            leading=LUC.CROSSHAIR,
            variant=shad.ButtonVariant.OUTLINE,
            on_click=lambda e: self.open_calibration(),
        )

        col = ft.Column(
            [
                status,
                ft.Container(height=8),
                self.hairline(),
                ft.Container(height=8),
                *result_col,
                ft.Container(height=8),
                self.hairline(),
                ft.Container(height=8),
                phase_row,
                ft.Container(self.progress, padding=ft.Padding.only(top=4, bottom=10)),
                self.angle_box,
                self.h_box,
                self.v_box,
                ft.Container(expand=True),
                ft.Row([self.start_btn, self.stop_btn], spacing=8),
                ft.Row([ft.Container(self.cal_btn, expand=True)], spacing=0),
            ],
            spacing=0,
            expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        )
        panel = ft.Container(
            content=col,
            width=LAYOUT["panelWidth"],
            padding=ft.Padding.only(left=16, top=10, right=16, bottom=16),
            animate=ft.Animation(240, EASE),
        )
        self.tc(panel, "bgcolor", "background")
        panel.border = ft.Border.only(left=ft.BorderSide(1, self.c("border")))
        self.panel = panel
        return panel

    # ------------------------------------------------------------------ charts
    def axis_labels(self, values, suffix_last: str = "", deg: bool = False) -> list[fch.ChartAxisLabel]:
        out = []
        for i, v in enumerate(values):
            txt = (
                f"{v}°" if deg else (f"{v} {suffix_last}" if i == len(values) - 1 and suffix_last else f"{v}")
            )
            out.append(fch.ChartAxisLabel(value=v, label=self.text(txt, "subtle", 10, mono=True)))
        return out

    def chart_panel(self) -> ft.Container:
        self.mode_tabs = self.segmented(
            [("distance", "Distance"), ("strength", "Signal strength")], "distance", self.on_mode
        )

        def legend(label: str, key: str) -> ft.Row:
            mark = ft.Container(width=12, height=1.5)
            self.tc(mark, "bgcolor", key)
            return ft.Row([mark, self.text(label, "muted", 11)], spacing=6, tight=True)

        self.collapse_btn = ft.Container(
            content=shad.IconButton(
                icon=LUC.CHEVRON_DOWN,
                variant=shad.ButtonVariant.GHOST,
                icon_size=14,
                width=28,
                height=28,
                on_click=self.toggle_chart,
            ),
            rotate=ft.Rotate(0),
            animate_rotation=ft.Animation(250, EASE),
        )
        header = ft.Container(
            ft.Row(
                [
                    self.mode_tabs,
                    legend("Horizontal", "chartH"),
                    legend("Vertical", "chartV"),
                    ft.Container(expand=True),
                    self.collapse_btn,
                ],
                spacing=16,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            height=BAR,
            padding=ft.Padding.only(left=12, right=8),
        )
        self.series_h = fch.LineChartData(points=[], stroke_width=1.25, curved=False, point=False)
        self.series_v = fch.LineChartData(points=[], stroke_width=1.25, curved=False, point=False)
        self.chart = fch.LineChart(
            data_series=[self.series_h, self.series_v],
            min_x=0,
            max_x=360,
            min_y=0,
            max_y=300,
            interactive=False,
            animation=ft.Animation(0),
            expand=True,
        )
        self.style_chart()
        handle_line = self.tc(
            ft.Container(height=1, opacity=0, animate_opacity=ft.Animation(150)), "bgcolor", "accent"
        )
        self.handle_line = handle_line
        handle = ft.GestureDetector(
            content=ft.Container(content=handle_line, height=6, alignment=ft.Alignment.TOP_CENTER),
            mouse_cursor=ft.MouseCursor.RESIZE_UP_DOWN,
            on_vertical_drag_start=self.on_handle_start,
            on_vertical_drag_update=self.on_handle,
            on_vertical_drag_end=self.on_handle_end,
            on_double_tap=self.toggle_chart,
            on_enter=lambda e: self.set_handle(0.6),
            on_exit=lambda e: self.set_handle(0),
            top=0,
            left=0,
            right=0,
        )
        body = ft.Container(
            self.chart, padding=ft.Padding.only(left=4, right=16, bottom=8, top=4), expand=True
        )
        content = ft.Stack(
            [ft.Column([header, body], spacing=0, expand=True), handle],
            expand=True,
        )
        self.chart_box = ft.Container(
            content=content,
            height=self.chart_h,
            animate=ft.Animation(280, EASE),
            clip_behavior=ft.ClipBehavior.HARD_EDGE,
        )
        self.tc(self.chart_box, "bgcolor", "background")
        self.chart_box.border = ft.Border.only(top=ft.BorderSide(1, self.c("border")))
        return self.chart_box

    def style_chart(self) -> None:
        dist = self.chart_mode == "distance"
        grid = self.c("chartGrid") if "chartGrid" in self.t else css(self.t["chart"]["grid"])
        ch = self.t["chart"]
        self.series_h.color = css(ch["horizontal"])
        self.series_v.color = css(ch["vertical"])
        self.chart.max_y = 300 if dist else 3000
        self.chart.horizontal_grid_lines = fch.ChartGridLines(
            interval=100 if dist else 1000, color=css(ch["grid"]), width=1
        )
        self.chart.vertical_grid_lines = fch.ChartGridLines(interval=60, color=css(ch["grid"]), width=1)
        ys = [0, 100, 200, 300] if dist else [0, 1000, 2000, 3000]
        self.chart.left_axis = fch.ChartAxis(
            labels=self.axis_labels(ys, "mm" if dist else "a.u."), label_size=52, label_spacing=ys[1]
        )
        self.chart.bottom_axis = fch.ChartAxis(
            labels=self.axis_labels([0, 60, 120, 180, 240, 300, 360], deg=True),
            label_size=18,
            label_spacing=60,
        )
        self.chart.border = ft.Border.only(bottom=ft.BorderSide(1, self.c("borderStrong")))
        _ = grid

    def update_chart(self, force: bool = False) -> None:
        s = self.mock["samples"]
        upto = self.sim.sample_index
        if upto < 0:
            if self.plotted >= 0 or force:
                self.series_h.points.clear()
                self.series_v.points.clear()
                self.plotted = -1
                self.chart.update()
            return
        dist = self.chart_mode == "distance"
        hk, vk = (s["h"], s["v"]) if dist else (s["hs"], s["vs"])
        top = 300 if dist else 3000
        i = 0 if self.plotted < 0 else self.plotted + 2
        added = False
        while i <= upto:
            a = s["angle"][i]
            self.series_h.points.append(fch.LineChartDataPoint(a, min(top, hk[i])))
            self.series_v.points.append(fch.LineChartDataPoint(a, min(top, vk[i])))
            self.plotted = i
            i += 2
            added = True
        if added or force:
            self.chart.update()

    # ------------------------------------------------------------------ dialogs
    def field_row(self, label: str, control: ft.Control) -> ft.Row:
        return ft.Row(
            [ft.Container(self.text(label, "muted", 12), expand=True), ft.Container(control, width=168)],
            height=36,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )

    def dialog(self, title: str, content: ft.Control, on_dismiss=None) -> ft.AlertDialog:
        """Small modal: Material dialog shell restyled to the shared tokens,
        shadcn controls inside (wrapped in their own Theme: dialogs live in the
        overlay, outside the page's shad.Theme)."""
        close = shad.IconButton(
            icon=LUC.X,
            variant=shad.ButtonVariant.GHOST,
            icon_size=14,
            width=24,
            height=24,
            on_click=lambda e: self.page.pop_dialog(),
        )
        head = ft.Row(
            [
                ft.Container(self.text(title, "foreground", 13, weight=ft.FontWeight.W_500), expand=True),
                close,
            ],
            height=24,
        )
        body = shad.Theme(
            content=ft.Column([head, ft.Container(height=8), content], spacing=0, tight=True, width=300),
            color_scheme=shad.ColorScheme.ZINC,
            radius=ft.BorderRadius.all(6),
        )
        d = ft.AlertDialog(
            content=body,
            content_padding=20,
            inset_padding=20,
            actions_padding=0,
            title_padding=0,
            shape=ft.RoundedRectangleBorder(radius=8, side=ft.BorderSide(1, self.c("border"))),
            elevation=24,
            on_dismiss=on_dismiss,
        )
        self.tc(d, "bgcolor", "popover")
        self.tc(d, "barrier_color", "overlay")
        self.dialogs.append(d)
        return d

    def select(self, key: str, options: list, suffix: str = "") -> shad.Select:
        return shad.Select(
            options=[shad.SelectOption(value=str(o), text=f"{o} {suffix}".strip()) for o in options],
            value=str(self.settings[key]),
            min_width=168,
            on_change=lambda e: self.set_setting(key, e.control.value),
        )

    def build_settings(self) -> ft.AlertDialog:
        o = self.mock["config"]["settings"]
        self.theme_tabs = self.segmented(
            [("dark", "Dark"), ("light", "Light")],
            "dark",
            self.set_theme,
            width=168,
            height=32,
            size=12,
            outlined=True,
        )
        min_strength = shad.Input(
            value=str(self.settings["minStrength"]),
            keyboard_type=ft.KeyboardType.NUMBER,
            on_change=lambda e: self.set_setting("minStrength", e.control.value),
        )
        content = ft.Column(
            [
                self.field_row("Port", self.select("port", o["ports"])),
                self.field_row("Baud rate", self.select("baud", o["bauds"])),
                self.field_row("Rotation speed", self.select("rpm", o["rpms"], "RPM")),
                self.field_row("Sampling rate", self.select("rate", o["rates"], "Hz")),
                self.field_row("Min. signal strength", min_strength),
                self.field_row("Theme", self.theme_tabs),
            ],
            spacing=4,
            tight=True,
            width=300,
        )
        return self.dialog("Settings", content)

    def build_calibration(self) -> ft.AlertDialog:
        c = self.mock["config"]["calibration"]
        self.ref_h = shad.Input(
            value=f"{c['referenceHorizontal']:.1f}",
            text_align=ft.TextAlign.RIGHT,
            keyboard_type=ft.KeyboardType.NUMBER,
        )
        self.ref_v = shad.Input(
            value=f"{c['referenceVertical']:.1f}",
            text_align=ft.TextAlign.RIGHT,
            keyboard_type=ft.KeyboardType.NUMBER,
        )

        def ref_row(label: str, inp: shad.Input) -> ft.Row:
            return ft.Row(
                [
                    ft.Container(self.text(label, "muted", 12), expand=True),
                    ft.Container(inp, width=106),
                    ft.Container(self.text("mm", "subtle", 11, mono=True), width=22),
                ],
                height=36,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            )

        self.read_h = self.text("—", "foreground", 12, mono=True)
        self.read_v = self.text("—", "foreground", 12, mono=True)

        def read_row(label: str, t: ft.Text) -> ft.Row:
            return ft.Row(
                [
                    ft.Container(self.text(label, "muted", 12), expand=True),
                    t,
                    ft.Container(self.text("mm", "subtle", 11, mono=True), width=22),
                ],
                height=26,
            )

        self.cal_progress_bar = shad.Progress(value=0, bar_height=4)
        self.tc(self.cal_progress_bar, "color", "accent")
        self.tc(self.cal_progress_bar, "bgcolor", "border")
        self.cal_result = self.text("", "muted", 11, mono=True)
        self.cal_resid = self.text("", "muted", 11, mono=True)
        self.cal_start = shad.Button("Start calibration", on_click=self.on_cal_start, expand=True)
        content = ft.Column(
            [
                ref_row("Horizontal reference", self.ref_h),
                ref_row("Vertical reference", self.ref_v),
                ft.Container(self.hairline(), padding=ft.Padding.symmetric(vertical=6)),
                read_row("Horizontal reading", self.read_h),
                read_row("Vertical reading", self.read_v),
                ft.Container(self.cal_progress_bar, padding=ft.Padding.only(top=10)),
                ft.Row([ft.Container(self.cal_result, expand=True), self.cal_resid], height=24),
                ft.Row([self.cal_start]),
            ],
            spacing=2,
            tight=True,
            width=300,
        )
        return self.dialog("Calibration", content, self.on_cal_dismiss)

    def open_settings(self) -> None:
        self.page.show_dialog(self.settings_dialog)

    def open_calibration(self) -> None:
        if self.sim.running:
            return
        self.cal_open = True
        self.page.show_dialog(self.cal_dialog)

    def on_cal_dismiss(self, e) -> None:
        self.cal_open = False
        if self.cal_state != "running":
            self.cal_state = "ready"
            self.cal_progress = 0.0

    def on_cal_start(self, e) -> None:
        self.cal_state = "running"
        self.cal_progress = 0.0

    # ------------------------------------------------------------------ events
    def on_resize(self, e: cv.CanvasResizeEvent) -> None:
        self.r.cam.width, self.r.cam.height = e.width, e.height
        self.dirty = True

    def on_key(self, e) -> None:
        if "Shift" in e.key:
            self.shift = True

    def on_key_up(self, e) -> None:
        if "Shift" in e.key:
            self.shift = False

    def pan_by(self, dx: float, dy: float) -> None:
        cam = self.r.cam
        cam.prepare()
        k = 2 * cam.dist * math.tan(cam.fov * math.pi / 360) / max(1.0, cam.height)
        cam.target = cam.target + (-dx * cam.r + dy * cam.u) * k
        self.cam_anim = None
        self.dirty = True

    def on_pan(self, e: ft.DragUpdateEvent) -> None:
        d = e.local_delta
        if d is None:
            return
        if self.shift:
            self.pan_by(d.x, d.y)
            return
        cam = self.r.cam
        cam.az -= d.x * 0.3
        cam.el = max(-10.0, min(89.5, cam.el + d.y * 0.3))
        self.cam_anim = None
        self.dirty = True

    def on_rpan_start(self, e) -> None:
        self._rlast = e.local_position

    def on_rpan(self, e) -> None:
        p = e.local_position
        last = getattr(self, "_rlast", p)
        self.pan_by(p.x - last.x, p.y - last.y)
        self._rlast = p

    def on_scroll(self, e: ft.ScrollEvent) -> None:
        cam = self.r.cam
        cam.dist = max(CAM["minDistance"], min(CAM["maxDistance"], cam.dist * 0.999 ** (-e.scroll_delta.y)))
        self.cam_anim = None
        self.dirty = True

    def set_view(self, view: str) -> None:
        self.view = view
        cam = self.r.cam
        v = CAM["views"][view]
        az = cam.az
        while az - v["az"] > 180:
            az -= 360
        while az - v["az"] < -180:
            az += 360
        start = {"az": az, "el": cam.el, "dist": cam.dist, "t": cam.target.copy()}
        end = {"az": v["az"], "el": v["el"], "dist": CAM["distance"], "t": np.array(CAM["target"], float)}
        self.cam_anim = (time.perf_counter(), start, end)
        for k in ("3d", "top", "side"):
            self.btn(k).data = k == view
            self.style_tool(self.btn(k))
        self.toolbar_box.update()

    def toggle_points(self, e) -> None:
        self.show_points = not self.show_points
        b = self.btn("points")
        b.data = self.show_points
        self.style_tool(b)
        b.update()

    def toggle_solid(self, e) -> None:
        self.show_solid = not self.show_solid
        b = self.btn("solid")
        b.data = self.show_solid
        self.style_tool(b)
        b.update()

    def on_mode(self, value: str) -> None:
        self.chart_mode = value
        self.chart_open = True
        self.apply_chart_height()
        self.style_chart()
        self.series_h.points.clear()
        self.series_v.points.clear()
        self.plotted = -1
        self.update_chart(force=True)

    def toggle_chart(self, e=None) -> None:
        self.chart_open = not self.chart_open
        self.apply_chart_height()

    def apply_chart_height(self) -> None:
        self.chart_box.height = self.chart_h if self.chart_open else BAR
        self.collapse_btn.rotate = ft.Rotate(0 if self.chart_open else math.pi)
        self.chart_box.update()
        self.collapse_btn.update()

    def set_handle(self, o: float) -> None:
        self.handle_line.opacity = o
        self.handle_line.update()

    def on_handle_start(self, e) -> None:
        self.chart_box.animate = None
        self._drag_h = self.chart_h if self.chart_open else BAR
        self.set_handle(0.8)

    def on_handle(self, e: ft.DragUpdateEvent) -> None:
        d = e.local_delta.y if e.local_delta else 0
        self._drag_h -= d
        if self._drag_h < LAYOUT["chartMinHeight"] - 40:
            self.chart_open = False
        else:
            self.chart_open = True
            self.chart_h = max(LAYOUT["chartMinHeight"], min(LAYOUT["chartMaxHeight"], self._drag_h))
        self.apply_chart_height()

    def on_handle_end(self, e) -> None:
        self.chart_box.animate = ft.Animation(280, EASE)
        self.set_handle(0)

    def on_primary(self, e) -> None:
        was = self.sim.phase
        self.sim.primary()
        if was in ("idle", "completed") and self.sim.phase == "scanning":
            self.plotted = -1
            self.series_h.points.clear()
            self.series_v.points.clear()
            self.chart.update()
        self.sync_buttons()

    def on_stop(self, e) -> None:
        self.sim.stop()
        self.sync_buttons()

    def set_setting(self, key: str, value) -> None:
        if key in ("baud", "rpm", "rate", "minStrength"):
            try:
                value = int(value)
            except (TypeError, ValueError):
                return
        self.settings[key] = value
        if key == "port":
            self.port_text.value = str(value).replace("/dev/", "")
            self.port_text.update()

    def set_theme(self, theme: str) -> None:
        if theme == self.theme:
            return
        self.theme = theme
        self.t = TOKENS["themes"][theme]
        self.r.theme = theme
        p = self.page
        p.theme_mode = ft.ThemeMode.DARK if theme == "dark" else ft.ThemeMode.LIGHT
        p.bgcolor = self.c("background")
        for control, attr, key, alpha in self.themed:
            setattr(control, attr, self.c(key, alpha))
        self.toolbar_box.border = ft.Border.all(1, self.c("border"))
        for d in self.dialogs:
            d.shape = ft.RoundedRectangleBorder(radius=8, side=ft.BorderSide(1, self.c("border")))
        self.panel.border = ft.Border.only(left=ft.BorderSide(1, self.c("border")))
        self.chart_box.border = ft.Border.only(top=ft.BorderSide(1, self.c("border")))
        for b in [cast(shad.IconButton, t.content) for t in self.tools.values()]:
            self.style_tool(b)
        for seg in self.segs:
            for t, v in zip(seg.labels, seg.options, strict=False):
                t.color = self.c("foreground" if v == seg.box.data else "muted")
            if seg.outlined:
                seg.box.border = ft.Border.all(1, self.c("borderStrong"))
            else:
                seg.indicator.border = ft.Border.all(1, self.c("border"))
        self.style_chart()
        p.update()

    # ------------------------------------------------------------------ per frame
    def sync_buttons(self) -> None:
        ph = self.sim.phase
        self.start_btn.content = "Pause" if ph == "scanning" else "Resume" if ph == "paused" else "Start"
        self.start_btn.leading = LUC.PAUSE if ph == "scanning" else LUC.PLAY
        self.start_btn.disabled = ph == "processing"
        self.stop_btn.disabled = not self.sim.running
        self.cal_btn.disabled = self.sim.running
        for b in (self.start_btn, self.stop_btn, self.cal_btn):
            b.update()

    def update_panel(self) -> None:
        sim = self.sim
        vals = sim.values
        final = sim.phase == "completed"
        keys = ("length", "width", "height", "x", "y", "orientation")
        tone = "subtle" if vals is None else "foreground" if final else "muted"
        changed = []
        for i, (tw, t) in enumerate(zip(self.tweens, self.result_rows, strict=False)):
            tw.set(None if vals is None else vals[keys[i]], 0.7 if final else 0.25)
            v = tw.step()
            txt = MINUS if v is None else fmt(v, 1, signed=i in (3, 4))
            col = self.c(tone)
            if t.value != txt or t.color != col:
                t.value, t.color = txt, col
                changed.append(t)
        label = LABELS[sim.phase]
        if self.phase_text.value != label:
            self.phase_text.value = label
            changed.append(self.phase_text)
            self.sync_buttons()
        pct = str(int(sim.progress * 100))
        if self.pct_text.value != pct:
            self.pct_text.value = pct
            changed.append(self.pct_text)
        if abs((self.progress.value or 0) - sim.progress) > 1e-4 or (
            final and self.progress.color != self.c("foreground", 0.7)
        ):
            self.progress.value = sim.progress
            self.progress.color = self.c("foreground", 0.7) if final else self.c("accent")
            changed.append(self.progress)
        idle0 = sim.phase == "idle" and sim.angle == 0
        a_txt = fmt(sim.angle % 360)
        if self.angle_text.value != a_txt or self.angle_text.color != self.c(
            "subtle" if idle0 else "foreground"
        ):
            self.angle_text.value = a_txt
            self.angle_text.color = self.c("subtle" if idle0 else "foreground")
            changed.append(self.angle_text)
        i = sim.sample_index
        s = self.mock["samples"]
        for t, dk, sk in ((self.h_text, "h", "hs"), (self.v_text, "v", "vs")):
            if i >= 0:
                txt = MINUS if s[sk][i] < self.settings["minStrength"] else fmt(s[dk][i])
                col = self.c("foreground")
            else:
                txt, col = MINUS, self.c("subtle")
            if t.value != txt or t.color != col:
                t.value, t.color = txt, col
                changed.append(t)
        for c in changed:
            c.update()

    def update_calibration(self, now: float, dt: float) -> None:
        c = self.mock["config"]["calibration"]
        if self.cal_state == "running":
            self.cal_progress = min(1.0, self.cal_progress + dt / c["duration"])
            if self.cal_progress >= 1:
                self.cal_state = "done"
        if not self.cal_open:
            return

        def jitter(t: float, k: float) -> float:
            return 0.22 * math.sin(t * 7.3 + k) + 0.12 * math.sin(t * 13.1 + 2 * k)

        done = self.cal_state == "done"
        try:
            rh, rv = float(self.ref_h.value), float(self.ref_v.value)
        except ValueError:
            rh, rv = c["referenceHorizontal"], c["referenceVertical"]
        h = (rh if done else c["rawHorizontal"]) + jitter(now, 0) * (0.4 if done else 1)
        v = (rv if done else c["rawVertical"]) + jitter(now, 1.7) * (0.4 if done else 1)
        self.read_h.value, self.read_v.value = fmt(h), fmt(v)
        self.cal_progress_bar.value = self.cal_progress
        if done:
            self.cal_result.value = (
                f"H {fmt(c['offsetHorizontal'], 1, True)} · V {fmt(c['offsetVertical'], 1, True)} mm"
            )
            self.cal_resid.value = f"±{c['residual']:.1f} mm"
        else:
            self.cal_result.value = f"{int(self.cal_progress * 100)}%" if self.cal_state == "running" else ""
            self.cal_resid.value = ""
        label = (
            "Calibrating…" if self.cal_state == "running" else "Recalibrate" if done else "Start calibration"
        )
        self.cal_start.content = label
        self.cal_start.disabled = self.cal_state == "running"
        for ctl in (
            self.read_h,
            self.read_v,
            self.cal_progress_bar,
            self.cal_result,
            self.cal_resid,
            self.cal_start,
        ):
            ctl.update()

    def step_camera(self) -> bool:
        if not self.cam_anim:
            return False
        t0, a, b = self.cam_anim
        k = ease((time.perf_counter() - t0) / (TOKENS["motion"]["camera"] / 1000))
        cam = self.r.cam
        cam.az = a["az"] + (b["az"] - a["az"]) * k
        cam.el = a["el"] + (b["el"] - a["el"]) * k
        cam.dist = a["dist"] + (b["dist"] - a["dist"]) * k
        cam.target = a["t"] + (b["t"] - a["t"]) * k
        if k >= 1:
            self.cam_anim = None
        return True

    async def run(self) -> None:
        try:
            await self._run()
        except Exception:
            import traceback

            traceback.print_exc()
            raise

    async def _run(self) -> None:
        fps_on = bool(os.environ.get("MEASURE_FPS"))
        last = time.perf_counter()
        chart_t = 0.0
        while True:
            now = time.perf_counter()
            dt = min(0.1, now - last)
            last = now
            sim = self.sim
            before = (sim.phase, sim.angle)
            sim.tick(dt)
            moving = self.step_camera()
            k = min(1.0, dt * 12)
            tp = (0.55 if sim.phase == "completed" else 1.0) if self.show_points else 0.0
            ts = 1.0 if self.show_solid else 0.0
            fading = abs(self.vis_points - tp) > 0.005 or abs(self.vis_solid - ts) > 0.005
            self.vis_points += (tp - self.vis_points) * min(1.0, dt * 6)
            self.vis_solid += (ts - self.vis_solid) * k
            theme_moving = self.r.lerp_theme(min(1.0, dt * 9))
            revealing = sim.phase == "completed" and sim.reveal_t < 1.2
            if (
                self.dirty
                or moving
                or fading
                or theme_moving
                or revealing
                or sim.phase in ("scanning", "processing")
                or before != (sim.phase, sim.angle)
            ):
                self.dirty = False
                self.canvas.shapes = self.r.render(view_state(sim, self.vis_points, self.vis_solid))
                self.canvas.update()
                self.fps_frames += 1
            self.update_panel()
            chart_t += dt
            if chart_t >= 0.1:
                chart_t = 0.0
                self.update_chart()
            self.update_calibration(now, dt)
            if fps_on and now - self.fps_t0 >= 2:
                print(f"fps {self.fps_frames / (now - self.fps_t0):.1f}", flush=True)
                self.fps_frames, self.fps_t0 = 0, now
            spent = time.perf_counter() - now
            await asyncio.sleep(max(0.001, 1 / 60 - spent))


async def app_main(page: ft.Page) -> None:
    page.title = "Measurement"
    page.padding = 0
    page.spacing = 0
    page.fonts = {
        "Geist": "fonts/Geist-Regular.ttf",
        "Geist Medium": "fonts/Geist-Medium.ttf",
        "Geist Mono": "fonts/GeistMono-Regular.ttf",
    }
    page.theme = ft.Theme(font_family="Geist")
    page.dark_theme = ft.Theme(font_family="Geist")
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = css(TOKENS["themes"]["dark"]["background"])
    win = LAYOUT["window"]
    page.window.width = win["width"]
    page.window.height = win["height"]
    page.window.min_width = 960
    page.window.min_height = 600
    if "MEASURE_X" in os.environ:
        page.window.left = int(os.environ["MEASURE_X"])
        page.window.top = int(os.environ.get("MEASURE_Y", 0))
    app = App(page)
    page.add(app.build())
    page.run_task(app.run)


def main() -> None:
    ft.run(app_main, assets_dir=str(SHARED))


if __name__ == "__main__":
    main()
