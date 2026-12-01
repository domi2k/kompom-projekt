#!/usr/bin/env bash
# Capture the four reference screenshots of one implementation on a virtual
# X display: idle, scanning, completed, light theme.
#
#   scripts/capture.sh flet|pyside6|pywebview
#
# Needs: Xvfb, xdotool, ImageMagick (import). The window is placed at 0,0 and
# driven with real mouse clicks; coordinates follow the shared layout tokens.
set -euo pipefail
APP=${1:?usage: capture.sh flet|pyside6|pywebview}
ROOT=$(cd "$(dirname "$0")/.." && pwd)
OUT="$ROOT/screenshots/$APP"
mkdir -p "$OUT"
DISP=${DISP:-:97}
Xvfb "$DISP" -screen 0 1600x1000x24 >/dev/null 2>&1 &
XVFB=$!
trap 'kill $APP_PID $XVFB 2>/dev/null || true' EXIT
for _ in $(seq 20); do xdpyinfo -display "$DISP" >/dev/null 2>&1 && break; sleep 0.3; done
export DISPLAY=$DISP MEASURE_X=0 MEASURE_Y=0 MEASURE_FPS=1 FLET_DESKTOP_FLAVOR=full
shot() { import -window root -crop 1280x800+0+0 "$OUT/$1.png"; }
click() { xdotool mousemove "$1" "$2" click 1; }

case $APP in
  flet)      (cd "$ROOT/apps/flet" && exec uv run measure-flet) > "$OUT/run.log" 2>&1 & LIGHT_Y=505 ;;
  pyside6)   (cd "$ROOT/apps/pyside6" && exec uv run measure-qt) > "$OUT/run.log" 2>&1 & LIGHT_Y=519 ;;
  pywebview) (cd "$ROOT/apps/pywebview" && exec uv run measure-webview) > "$OUT/run.log" 2>&1 & LIGHT_Y=519 ;;
  *) echo "unknown app $APP"; exit 1 ;;
esac
APP_PID=$!
sleep "${STARTUP:-12}"

shot 01-idle
click 1088 727            # Start
sleep 4.2
shot 02-scanning
# resident memory of every process belonging to the app (MiB)
case $APP in
  flet) PAT='measure-flet|flet/flet' ;;
  pyside6) PAT='measure-qt' ;;
  pywebview) PAT='measure-webview|WebKitWebProcess|WebKitNetworkProcess|WebKitGPUProcess' ;;
esac
ps -eo rss=,args= | grep -E "$PAT" | grep -v grep | awk '{s+=$1} END {printf "rss_mib %.0f\n", s/1024}' > "$OUT/rss.txt"
sleep 9.5                 # remaining scan + processing + reveal
shot 03-completed
click 1252 26             # settings
sleep 1
click 747 "$LIGHT_Y"      # Light
sleep 0.6
xdotool key Escape
sleep 1.2
shot 04-light
kill $APP_PID 2>/dev/null || true
pkill -f "flet/flet" 2>/dev/null || true
grep '^fps' "$OUT/run.log" > "$OUT/fps.txt" || true
rm -f "$OUT/run.log"
echo "saved to $OUT"
