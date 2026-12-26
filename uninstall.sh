#!/usr/bin/env bash
# CameraCut D24: remove what install.sh put on this computer.
# Keeps this installer folder and its ZIP.
set -uo pipefail

HOME_DIR="${HOME:?}"
CFG="$HOME_DIR/.config/cameracut"
CUT="$HOME_DIR/.cut-out"
AUTO="$HOME_DIR/.config/autostart/cameracut-watch.desktop"
LAUNCHER="$HOME_DIR/Desktop/Start CameraCut Watcher.desktop"
SETTINGS_LAUNCHER="$HOME_DIR/Desktop/CameraCut D24 Settings.desktop"
MACRO="$HOME_DIR/.config/tracedraw/macros/frmCameraCut.gms"
VBA_DIR="$HOME_DIR/Desktop/CameraCut D24 VBA"

if [ "${1:-}" != "--yes" ]; then
  echo "This removes the CameraCut D24 watcher, config, macro and launchers."
  echo "The installer folder itself is kept."
  printf "Type yes to continue: "
  read -r answer
  [ "$answer" = "yes" ] || { echo "Cancelled."; exit 0; }
fi

echo "Stopping watcher..."
pkill -f "$CFG/d24_watch.py" 2>/dev/null || true
pkill -f "$CFG/d24_watch_loop.sh" 2>/dev/null || true
sleep 1
pkill -9 -f "$CFG/d24_watch.py" 2>/dev/null || true
pkill -9 -f "$CFG/d24_watch_loop.sh" 2>/dev/null || true

echo "Removing files..."
rm -rf "$CFG"
rm -rf "$CUT"
rm -f "$AUTO"
rm -f "$LAUNCHER"
rm -f "$SETTINGS_LAUNCHER"
rm -f "$MACRO"
rm -rf "$VBA_DIR"

# Older helper; leave Inkscape extensions alone.
rm -f "$HOME_DIR/.local/bin/d24-send"
rm -f "$HOME_DIR/.config/systemd/user/cameracut-watch.service"
rm -f "$HOME_DIR/.config/systemd/user/default.target.wants/cameracut-watch.service"

# TraceDraw settings: remove only this project's entries.
if command -v python3 >/dev/null 2>&1; then
  python3 - "$HOME_DIR/.config/tracedraw/settings.json" <<'PY'
import json, shutil, sys, time
from pathlib import Path
p = Path(sys.argv[1])
if not p.is_file():
    raise SystemExit(0)
try:
    d = json.loads(p.read_text())
except Exception:
    raise SystemExit(0)
backup = p.with_name(p.name + ".cameracut-uninstall-" + time.strftime("%Y%m%d_%H%M%S"))
try:
    shutil.copy2(p, backup)
except OSError:
    pass
d["plugins"] = [x for x in d.get("plugins", []) if x.get("name") != "CameraCut D24"]
d["script_filters"] = [x for x in d.get("script_filters", []) if x.get("name") != "SkyCut D24 (CameraCut)"]
d.get("bar_items", {}).pop("custom1", None)
bars = d.get("bars", {})
if isinstance(bars, dict):
    bars["custom"] = [x for x in bars.get("custom", []) if x.get("name") != "CameraCut"]
    if not bars["custom"]:
        bars.pop("custom", None)
    bars.get("rows", {}).pop("custom1", None)
d["shortcuts"] = [x for x in d.get("shortcuts", []) if not any(k in str(x) for k in ("CameraCut", "D24", "SkyCut"))]
p.write_text(json.dumps(d, indent=2, ensure_ascii=False))
PY
fi

echo "CameraCut D24 removed."
echo "Kept: $HOME_DIR/Desktop/CameraCut_D24_Install"
