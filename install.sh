#!/usr/bin/env bash
# CameraCut D24: install the VBA macro, the queue watcher and the
# Standalone SVG -> D24 converter for the current user.
set -euo pipefail

HERE="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
FILES="$HERE/files"
HOME_DIR="${HOME:?}"
CFG="$HOME_DIR/.config/cameracut"
CUT="$HOME_DIR/.cut-out"
AUTO="$HOME_DIR/.config/autostart"
DESKTOP_DIR="$HOME_DIR/Desktop"

echo "CameraCut D24 installer"
echo "  home: $HOME_DIR"

if ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: python3 is required (install it with your distribution's package manager)." >&2
  exit 1
fi
if ! python3 -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 8) else 1)'; then
  echo "ERROR: Python 3.8 or newer is required." >&2
  python3 --version >&2 || true
  exit 1
fi
for cmd in flock pgrep; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "ERROR: $cmd is required (util-linux/procps)." >&2
    exit 1
  fi
done
if ! command -v notify-send >/dev/null 2>&1; then
  echo "NOTE: notify-send not found; desktop notifications are skipped (status.json still works)."
fi

mkdir -p "$CFG" "$CUT/queue" "$CUT/sent" "$CUT/failed" "$AUTO" "$DESKTOP_DIR"

# Watcher.
cp "$FILES/d24_watch.py" "$CFG/d24_watch.py"
cp "$FILES/d24_watch_loop.sh" "$CFG/d24_watch_loop.sh"
chmod +x "$CFG/d24_watch_loop.sh"
[ -f "$CFG/watch.json" ] || cp "$FILES/watch.json" "$CFG/watch.json"
[ -f "$CFG/form.ini" ] || cp "$FILES/form.ini" "$CFG/form.ini"

# Standalone SVG -> D24 converter (no Inkscape needed).
cp "$FILES/d24_svg.py" "$CFG/d24_svg.py"
cp "$FILES/cameracut_settings.py" "$CFG/cameracut_settings.py"
rm -rf "$CFG/vendor"
mkdir -p "$CFG/vendor"
cp -a "$FILES/vendor/svgelements" "$CFG/vendor/"

# VBA project and its source files.
TRACE_MACROS="$HOME_DIR/.config/tracedraw/macros"
VBA_DIR="$CFG/vba"
mkdir -p "$VBA_DIR" "$TRACE_MACROS"
cp "$FILES/frmCameraCut.gms" "$VBA_DIR/frmCameraCut.gms"
cp "$FILES/frmCameraCut.gms" "$TRACE_MACROS/frmCameraCut.gms"
cp "$FILES/CameraCutMacros.bas" "$VBA_DIR/CameraCutMacros.bas"
cp "$FILES/frmCameraCut.frm" "$VBA_DIR/frmCameraCut.frm"

# Autostart: the watcher starts with the desktop session.
cat > "$AUTO/cameracut-watch.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=CameraCut D24 Watcher
Exec=$CFG/d24_watch_loop.sh
X-GNOME-Autostart-enabled=true
NoDisplay=true
EOF

# A launcher to start the watcher now.
cat > "$DESKTOP_DIR/Start CameraCut Watcher.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Start CameraCut Watcher
Comment=Send jobs from ~/.cut-out/queue to the SkyCut D24
Exec=$CFG/d24_watch_loop.sh
Terminal=false
Icon=applications-system
Categories=Utility;
EOF
chmod +x "$DESKTOP_DIR/Start CameraCut Watcher.desktop"

# Settings launcher.
cat > "$DESKTOP_DIR/CameraCut D24 Settings.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=CameraCut D24 Settings
Comment=Edit CameraCut D24 colours, knife, force and speed
Exec=python3 "$CFG/cameracut_settings.py"
Terminal=false
Icon=preferences-system
Categories=Utility;
EOF
chmod +x "$DESKTOP_DIR/CameraCut D24 Settings.desktop"

# Start it now unless asked not to or already running.
if [ "${CAMERACUT_NO_START:-0}" != "1" ]; then
  if ! pgrep -f "$CFG/d24_watch.py" >/dev/null 2>&1; then
    nohup "$CFG/d24_watch_loop.sh" >"$CUT/watcher.out" 2>&1 &
    echo "Watcher started."
  else
    echo "Watcher already running."
  fi
else
  echo "Watcher not started (CAMERACUT_NO_START=1)."
fi


cat <<EOF

Installed:
  watcher     $CFG/d24_watch.py
  config      $CFG/watch.json
  queue       $CUT/queue
  VBA files   $VBA_DIR (fallback)
  macro       $TRACE_MACROS/frmCameraCut.gms
  converter   $CFG/d24_svg.py (standalone, no Inkscape)
  settings    CameraCut D24 Settings.desktop

Next:
  1. Start TraceDraw. The macro is already in $TRACE_MACROS.
  2. Tools > Macros > Run Macro... > ShowCameraCut
     (fallback: Load Macro Project from $VBA_DIR)
  3. Add marks, then Send D24.
  4. Start the watcher if it is not running:
     double-click "Start CameraCut Watcher" on the Desktop.

Read README.md for details.
EOF
