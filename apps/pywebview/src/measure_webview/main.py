"""Desktop host for the React frontend.

The window loads the Vite build from ``frontend/dist``. Mock data is read
from ``shared/mock-data`` and handed to the page through the pywebview JS
bridge, which is also where a real ESP32 backend would plug in later.

Environment variables:
    MEASURE_DEV_URL   load this URL instead of the build (e.g. the Vite dev server)
    MEASURE_FPS=1     report the 3D frame rate to stdout every 2 s
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import webview

APP_DIR = Path(__file__).resolve().parents[2]
ROOT = APP_DIR.parents[1]
SHARED = ROOT / "shared"
DIST = APP_DIR / "frontend" / "dist" / "index.html"


class Api:
    """Methods exposed to JavaScript as ``window.pywebview.api.*``."""

    def get_data(self) -> dict:
        mock = SHARED / "mock-data"
        data: dict = {
            name: json.loads((mock / f"{name}.json").read_text())
            for name in ("config", "samples", "cloud", "result", "estimates")
        }
        data["flags"] = {"fps": bool(os.environ.get("MEASURE_FPS"))}
        return data

    def report_fps(self, fps: float) -> None:
        print(f"fps {fps}", flush=True)


def main() -> None:
    url = os.environ.get("MEASURE_DEV_URL")
    if not url:
        if not DIST.exists():
            sys.exit("Frontend build missing - run `pnpm install && pnpm build` in apps/pywebview/frontend")
        url = str(DIST)  # served by pywebview's built-in HTTP server
    tokens = json.loads((SHARED / "design-tokens.json").read_text())
    size = tokens["layout"]["window"]
    webview.create_window(
        "Measurement",
        url=url,
        js_api=Api(),
        width=size["width"],
        height=size["height"],
        x=int(os.environ.get("MEASURE_X", 0)) if "MEASURE_X" in os.environ else None,
        y=int(os.environ.get("MEASURE_Y", 0)) if "MEASURE_Y" in os.environ else None,
        min_size=(960, 600),
        background_color=tokens["themes"]["dark"]["background"],
    )
    webview.start(debug=bool(os.environ.get("MEASURE_DEBUG")), http_server=True)


if __name__ == "__main__":
    main()
