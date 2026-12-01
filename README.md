# Measurement

A minimal desktop UI for measuring objects with two TFmini-S LiDAR sensors and a rotating platform. It is built with PySide6, QML / Qt Quick and Qt Quick 3D.

The app shows the round platform with the scanned box, the point cloud as it builds up, the final bounding box with dimension lines, the live sensor charts, and the results: length, width, height, position X/Y and orientation. All measurement data is simulated and deterministic. The app does not talk to the ESP32.

## Running

Requirements: Python 3.12+, [uv](https://docs.astral.sh/uv/).

```bash
uv run measure-qt
```

On Linux the Qt xcb platform plugin needs `libxcb-cursor0`.

## Using it

- **Viewport**: left drag orbits, right or middle drag pans, wheel zooms. The toolbar switches between 3D, top and side views, toggles the point cloud and the solid model, and resets the camera.
- **Right panel**: connection status, settings, results, progress, platform angle, live readings of both sensors, and the Start / Pause / Resume, Stop and Calibrate buttons.
- **Charts**: switch between Distance and Signal strength. Drag the top edge to resize, and click the chevron or double-click the edge to collapse.
- **States**: Idle → Scanning ⇄ Paused → Processing → Completed. Stop returns the platform to 0°.

## Layout

```
src/measure_qt/
  main.py          application entry point, data backend for QML
  geometry.py      custom Qt Quick 3D geometry (lines, cylinder, point cloud)
  scene_data.py    loads the demo data, builds static line geometry
  icons.py         Lucide SVG icons rendered in any colour (image://icon/...)
  qml/             Main window, viewport, panels, dialogs; UI/ holds theme,
                   state machine and the small control library
  shaders/         point cloud shader (reveals points by capture angle)
  data/            design tokens and demo data; generate.py rebuilds the data
  fonts/           Geist and Geist Mono (SIL OFL)
  icons/           Lucide icons (ISC)
```

## Development

```bash
uv run ruff check src && uv run ruff format src
```

```bash
uv run ty check src
```

```bash
uv run python src/measure_qt/data/generate.py
```
