# Changelog

## 2026-12-26

- Added the CameraCut D24 Settings GUI (General/Colors tabs, writes
  `watch.json`, syncs `form.ini`).

- Added optional per-colour D24 settings in `watch.json`
  (`use_colors`, `color_rules`: tool/force/speed/seq).
- Default remains the old black-P0/other-P1/red-last behaviour.

## 0.1.0

- TraceDraw VBA form: Mark/Remove marks and Send D24.
- Mark / Cut / Print layers; black P0, other colours P1.
- L marks, direction triangle, existing-mark protection.
- Standalone SVG -> D24 HPGL converter, no Inkscape.
- `TB25` and `CMD:32` mark-relative coordinates.
- WiFi queue watcher with atomic VBA export, retries and status.
- Installer and uninstaller.
