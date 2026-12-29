# TraceDraw extension for SkyCut D24 WiFi

**CameraCut D24** is the internal name of the add-on.

A Linux workflow for cutting and creasing on a **SkyCut D24** with
[TraceDraw](https://github.com/tracedraw/tracedraw). It adds the pieces
TraceDraw's built-in TraceCut does not provide for this machine: P0/P1
colour handling, a `TB25` registration box from real marks, and sending
the job over WiFi.

**Status:** experimental. Tested against one D24. Use scrap material first.

## What it does

- TraceDraw VBA form with **Add marks**, **Remove marks** and **Send D24**.
- `Mark` / `Cut` / `Print` layer workflow.
- Black in `Cut` = **P0** (crease); other colours = **P1** (cut).
- **All colours except black are P1**; only **red** is special: red P1 is always cut last. Green, blue, etc. are ordinary P1 (inner-first).
- L-shaped registration marks + direction triangle.
- Standalone SVG -> D24 HPGL converter (no Inkscape, no `inkex`).
- Watcher: `~/.cut-out/queue` -> WiFi TCP `host:8080`.
- Atomic VBA export, retry on failed connect, `status.json`, desktop
  notifications.
- `install.sh` / `uninstall.sh`.

## Requirements

- Linux (desktop)
- Python **3.8+**
- TraceDraw **0.53+**
- `flock`, `pgrep` (util-linux / procps)
- SkyCut D24 reachable on the local network

Inkscape is **not** required.

## Windows

A Windows sender and installer are in [`windows/`](windows/README-WINDOWS.md).
It uses the same VBA macro and sends through the same D24 TCP port.

```bat
windows\install.bat
```

Requirements: Windows 10/11, TraceDraw, Python 3.8+.

## Install

```bash
git clone <your-repo-url> cameracut-d24
cd cameracut-d24
chmod +x install.sh uninstall.sh
./install.sh
```

The installer creates:

- `~/.config/cameracut/` — watcher, converter, settings
- `~/.cut-out/` — `queue/`, `sent/`, `failed/`
- `~/.config/tracedraw/macros/frmCameraCut.gms` — loaded by TraceDraw
- `~/.config/cameracut/vba/` — `.gms`, `.bas`, `.frm` (fallback)
- `~/.config/autostart/cameracut-watch.desktop`
- `~/Desktop/Start CameraCut Watcher.desktop`

Start TraceDraw and run **Tools > Macros > Run Macro... > ShowCameraCut**.

If the macro is not listed, load `frmCameraCut.gms` manually from
`~/.config/cameracut/vba/`.

## Workflow

1. Put cut paths on a layer named **`Cut`**.
2. Put print-only artwork on **`Print`**.
3. Use **Add marks** to create the `Mark` layer.
4. **Save settings** (writes all form settings to `~/.config/cameracut/form.ini`). The form title shows `P0 black P1 other red last`.
5. **Send D24**.

The watcher converts the SVG and sends it to the D24.

### Layers and colours

| Layer | Behaviour |
|---|---|
| `Mark` | printed, not cut; gives `TB25` |
| `Cut` | cut; black = P0, other colours = P1; red last; CMYK and near-black/near-red accepted |
| `Print` | printed, not cut |

`Add marks` refuses to overwrite existing marks. Use **Remove marks**
first if you want new ones.

## Configuration

`~/.config/cameracut/watch.json` — full settings:

```json
{
  "host": "192.168.0.233",
  "port": 8080,
  "knife": 0.30,
  "knife_mode": "pivot",
  "corner_angle": 30,
  "overcut": 1.00,
  "compensation": "miter",
  "crease_force": 40,
  "crease_speed": 7,
  "cut_force": 55,
  "cut_speed": 7,
  "settle": 1.0,
  "retries": 3,
  "retry_delay": 2.0,
  "use_machine_fs": true,
  "use_colors": false,
  "color_rules": {
    "black":  {"tool": "P0", "force": 40, "speed": 7, "seq": 1},
    "green":  {"tool": "P1", "force": 25, "speed": 7, "seq": 2},
    "yellow": {"tool": "P1", "force": 25, "speed": 7, "seq": 3},
    "other":  {"tool": "P1", "force": 55, "speed": 7, "seq": 4},
    "red":    {"tool": "P1", "force": 52, "speed": 7, "seq": 5}
  },
  "chunk_size": 64,
  "chunk_delay": 0.003,
  "send_timeout": 60
}
```

`knife` is the real blade offset in mm: the distance from the blade tip to
the pivot axis. `knife_mode: "pivot"` keeps the contour nominal and turns the
axis on an arc of that radius around each corner. Other modes:
`"offset"` (old full contour offset), `"ear"` (heuristic), `"none"`.
`corner_angle` is the minimum turn in degrees.

Open P1 slits (straight lines) get a **lead-in/out** of `knife` at both ends so
the tip reaches the end. They get **no overcut**, and their length stays
nominal: a 20 mm slit stays 20 mm.

`use_machine_fs: true` sends no `FS`/`VS`; the cutter uses its own force and
speed settings. Set it to `false` to use `crease_force`/`cut_force` and the
speeds from this file.

### Add marks and empty Cut

**Add marks** first checks that the `Cut` layer exists and has objects.
If it does not, it shows `No objects in Cut. Select paths and press Move
to Cut first.` and does **not** create Mark/Print/Cut layers. The layers
are created only when marks can actually be added.

The form also shows the short workflow:
`1) Select paths and press Move to Cut   2) Add marks   3) Send D24`.

The **Create layers** button creates `Mark`, `Cut` and `Print` in that order
(Mark on top, Cut middle, Print bottom) without adding marks. It does not
delete existing objects.

### Move to Cut

The main CameraCut form has a **Move to Cut** button. Select the paths in
TraceDraw and press it: every selected object is moved into the `Cut`
layer. If the layer does not exist it is created; if nothing is selected a
message is shown. This only moves the objects; it does not create a contour.

### Settings in TraceDraw

The main CameraCut form has the two mode checkboxes:

- **Use per-colour settings**;
- **Use machine force/speed**.

They are mutually exclusive. Enabling per-colour unchecks machine
force/speed and enables the **Settings** button. Enabling machine
force/speed turns per-colour off and disables the **Settings** button
(the old single-pressure mode).

The **Settings** button opens the VBA form for the colors. It contains
tool (`P0`/`P1`), force, speed and order for
black/green/yellow/red/other. Tool and Order are dropdowns (Order can also
be typed).

Order defaults to `none` for every colour. **A colour with Order = `none`
is not cut.** Give a numeric order only to the colours you want to cut
(for example yellow = 1, red = 2). Numeric orders must be unique: choosing
an order already used by another colour swaps the two colours' orders,
and Save rejects duplicates. Multiple colours may stay `none`.

**Save** writes `~/.config/cameracut/color_rules.ini`. The converter reads
this file and it takes precedence over the equivalent fields in
`watch.json`. There are no material profiles and no separate desktop
program. Knife/overcut/marks/host stay in the CameraCut form.

`use_colors: true` enables per-colour cutting (for example a kiss-cut).

- Each rule has `tool` (`P0`/`P1`), `force`, `speed` and `seq` (cut order).
- `black`, `green`, `yellow` and `red` are the built-in colour names;
  `other` is the fallback. A rule key can also be an exact colour such as
  `"#ff8800"`.
- Higher `seq` is cut later. The default puts `red` last (seq 5).
- `use_machine_fs` must be `false` for per-colour `FS`/`VS` to be sent;
  with `true` the D24 panel settings win.
- `use_colors: false` keeps the old behaviour (black P0, other P1, red last).
- If you do not use the VBA Settings form, edit these values in
  `watch.json` and leave `color_rules.ini` absent.

`~/.config/cameracut/form.ini` — all settings written by the VBA form.
The old `form.json` is still read if present, but `form.ini` wins.
(`host`, `port`, `knife`, `overcut`). The watcher merges both files, so
the rest of the settings are kept.

## Large jobs

Large files are sent in 64-byte chunks with a small pause
(`chunk_size`, `chunk_delay`) so the D24 receive buffer does not overflow.
If it still stops, lower `chunk_size` or raise `chunk_delay`.

## Watcher

- `.svg` -> `d24_svg.py` -> `.d24` -> TCP.
- `.d24` -> sent as is.
- Successful jobs go to `~/.cut-out/sent/`; failures to
  `~/.cut-out/failed/`.
- Log: `~/.cut-out/watch.log`; last status: `~/.cut-out/status.json`.

If the watcher is not running, double-click **Start CameraCut Watcher**
or log out and back in.

## Uninstall

```bash
./uninstall.sh
```

It removes the watcher, config, autostart, macro and desktop launchers,
but keeps this repository. It does **not** touch the Inkscape extensions
(`cameracut_d24`, `skycut_v5_*`), which are used separately in Inkscape.

## Limitations

- One active page per **Send**.
- Text and bitmaps in `Cut` are not converted to curves.
- TraceCut itself cannot emit P0/P1 or a second tool; this project uses
  its own D24 encoder instead.
- The D24 protocol has no acknowledgement; "sent" does not mean "cut
  finished".
- One job at a time; the watcher waits 2 s after a send.

## Protocol notes

See [docs/protocol.md](docs/protocol.md).

## License

GPL-3.0 — see [LICENSE](LICENSE). Bundled `svgelements` is MIT; see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

This project is not affiliated with TraceDraw or SkyCut.
