# CameraCut D24 on Windows

This is the Windows sender for the TraceDraw VBA macro. The macro stays the
same: it writes an SVG into:

```
%USERPROFILE%\.cut-out\queue
```

A small Python watcher converts it to HPGL and sends it to the D24 over
TCP (Wi-Fi, port 8080).

## Requirements

- Windows 10/11
- TraceDraw installed
- Python 3.8+ (python.org; no pip packages needed)
- D24 on the same Wi-Fi/LAN

## Install

1. Extract/copy this repository.
2. Run `windows\install.bat`.
3. Restart TraceDraw.
4. In TraceDraw: **Tools → Macros → Run Macro → ShowCameraCut**.
5. Set the D24 IP and port in the form, press **Apply**, then **Send D24**.

The installer:

- sets the user environment variable `HOME` to `%USERPROFILE%`;
- copies the macro to the TraceDraw macros folder;
- copies the watcher/converter to `%USERPROFILE%\.config\cameracut`;
- creates `%USERPROFILE%\.cut-out\{queue,sent,failed}`;
- starts the watcher at login.

## Test the connection

```powershell
Test-NetConnection 192.168.0.233 -Port 8080
```

Use the IP shown on the D24 panel/router; the default port is `8080`.

## Logs

```
%USERPROFILE%\.cut-out\watch.log
%USERPROFILE%\.cut-out\status.json
```

Sent jobs are moved to `%USERPROFILE%\.cut-out\sent`.

## Settings

Run `windows\settings.bat` (after installing Python) to edit the current
per-colour tool/force/speed/order, knife/overcut, IP/port and
`use_machine_fs`. It writes `%USERPROFILE%\.config\cameracut\watch.json`
and keeps `form.ini` in sync. No material profiles are used.

## Start/stop manually

```bat
windows\start-watcher.bat
windows\stop-watcher.bat
```

## Notes

- The VBA macro writes its settings to `%USERPROFILE%\.config\cameracut\form.ini`.
- The watcher reads the same `form.ini`, so the IP/port set in the form is used.
- Per-colour tool/force/speed/order settings live in `%USERPROFILE%\.config\cameracut\watch.json` (`use_colors`, `color_rules`); see the main README.
- Linux install (`install.sh`) is unchanged and separate.
