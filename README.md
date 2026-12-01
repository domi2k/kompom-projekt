# LiDAR measurement UI: three frontend stacks

This repository holds three independent implementations of the same small desktop app. It is the frontend for a measuring station with a rotating platform, two TFmini-S LiDAR sensors and an ESP32. All measurement data is simulated and deterministic. The goal is to compare what each stack can do visually; see [COMPARISON.md](COMPARISON.md).

| App | Stack | 3D | Charts |
|---|---|---|---|
| [`apps/flet`](apps/flet) | Python, Flet 1.1.4, flet-shadcn-ui | Custom software renderer (numpy projection drawn on `flet.canvas`) | flet-charts `LineChart` |
| [`apps/pyside6`](apps/pyside6) | Python, PySide6 6.12, QML / Qt Quick | Qt Quick 3D (custom geometry, CustomMaterial point shader) | QtGraphs `GraphsView` |
| [`apps/pywebview`](apps/pywebview) | Python, pywebview 6.2 + React 19, TypeScript, Vite 8, Tailwind 4, shadcn/ui, Motion, Lucide | three.js 0.187 + React Three Fiber 9 + Drei 10 | Recharts 3 |

All three apps share:

- `shared/design-tokens.json`: colours (dark and light), typography, spacing, motion timings, camera presets and icon names.
- `shared/mock-data/`: the scan samples (1,000 per sensor at 100 Hz over 10 s, with noise, varying strength and bad readings), the point cloud, the result, the progress estimates and the station config. `generate.py` regenerates them deterministically.
- `shared/fonts/`: Geist and Geist Mono (SIL OFL).

Each app draws its scene with its own technology. There is no shared rendering engine.

## Running

Requirements: Python 3.12+, [uv](https://docs.astral.sh/uv/). The PyWebView app also needs Node 20+ and [pnpm](https://pnpm.io/).

### Flet

```bash
cd apps/flet
```

```bash
uv run measure-flet
```

The first start downloads the Flet desktop client. On Linux the *full* client flavor is required, because the default *light* client has no shadcn or charts extensions. `pyproject.toml` sets `desktop_flavor = "full"`.

### PySide6

```bash
cd apps/pyside6
```

```bash
uv run measure-qt
```

On Linux the Qt xcb plugin needs `libxcb-cursor0`.

### PyWebView

```bash
cd apps/pywebview/frontend
```

```bash
pnpm install && pnpm build
```

```bash
cd .. && uv run measure-webview
```

On Linux pywebview uses GTK + WebKitGTK. You need the system packages `gir1.2-webkit2-4.1` and `libgirepository-2.0-dev` / `libcairo2-dev` (to build PyGObject). On Windows it uses Edge WebView2, and on macOS it uses WKWebView. For frontend work, `pnpm dev` serves the UI in a browser and falls back to the bundled mock data. `MEASURE_DEV_URL=http://localhost:5173 uv run measure-webview` loads the dev server inside the desktop window.

### Environment variables (all apps)

| Variable | Effect |
|---|---|
| `MEASURE_FPS=1` | Prints the measured 3D frame rate to stdout every 2 s |
| `MEASURE_X`, `MEASURE_Y` | Initial window position (used for screenshots) |

## Using the app

- **Viewport**: left drag orbits, wheel zooms. Pan with right drag in Qt and the WebView app. In Flet, pan with Shift + left drag or a right-button press-and-hold drag. The toolbar switches between 3D, top and side views, toggles the point cloud and the solid model, and resets the camera.
- **Right panel**: connection status, settings, the six results (estimates while scanning, exact values when done), progress, platform angle, live sensor readings, and the Start / Pause / Resume, Stop and Calibrate buttons.
- **Charts**: switch between Distance and Signal strength. Drag the top edge to resize, and click the chevron or double-click the edge to collapse.
- **States**: Idle → Scanning ⇄ Paused → Processing (1.2 s) → Completed. Stop returns the platform to 0°.

## Screenshots

`scripts/capture.sh <app>` starts an app on an Xvfb display. It clicks through the states with xdotool and stores real screenshots in `screenshots/<app>/` (`01-idle`, `02-scanning`, `03-completed`, `04-light`). The 3D frame rate measured during that run goes to `fps.txt`.

## Repository layout

```
apps/flet/          Flet implementation
apps/pyside6/       PySide6 / QML implementation
apps/pywebview/     pywebview host + React frontend (frontend/)
shared/             design tokens, mock data, fonts
screenshots/        captured screenshots per app
scripts/capture.sh  screenshot automation
COMPARISON.md       comparison of the three stacks
```

## Tooling

- Python projects use `uv`. Lint and format with `uv run ruff check src` and `uv run ruff format src`. Type-check with `uv run ty check src`.
- The React project uses `pnpm`. `pnpm typecheck` runs TypeScript 7 and `pnpm build` produces `frontend/dist`.
