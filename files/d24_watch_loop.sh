#!/bin/sh
# Keep the D24 queue watcher running; one instance only.
DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
LOCK="${HOME}/.cut-out/watch-loop.lock"
mkdir -p "${HOME}/.cut-out"
exec 9>"$LOCK"
if ! flock -n 9; then
  echo "CameraCut watcher already running." >&2
  exit 0
fi
while true; do
  python3 "$DIR/d24_watch.py"
  sleep 2
done
