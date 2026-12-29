# Changelog

## 2026-12-29

- Widened the VBA Settings fields so Order=none fits.

- Order defaults to none; colours with Order=none are skipped when cutting.

- Added a Create layers button for Mark/Cut/Print.

- Add marks no longer creates Mark/Cut/Print layers when Cut has no
  objects; added a workflow hint in the form.

- Added the Move to Cut button in CameraCut; it moves the selection to
  the Cut layer.

## 2026-12-26

- Moved the per-colour/machine mode checkboxes to the main CameraCut form;
  Settings is disabled in machine mode.

- The per-colour and machine force/speed checkboxes are now mutually exclusive.

- Order in the VBA Settings form must be unique; choosing a used order
  swaps it with the previous one and Save refuses duplicates.

- Tool and Order in the VBA Settings form are dropdowns.

- Enabling per-colour settings in the VBA form now automatically unchecks
  Use machine force/speed.

- Added per-colour VBA Settings form inside TraceDraw and a Settings button
  in CameraCut; writes `color_rules.ini`.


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
