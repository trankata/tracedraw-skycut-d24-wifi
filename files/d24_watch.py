#!/usr/bin/env python3
"""Watch ~/.cut-out/queue and send SkyCut D24 jobs over WiFi.

A .d24 file is sent as is. A .svg file is converted first with the
standalone d24_svg.py (no Inkscape), then sent.

Settings: ~/.config/cameracut/watch.json (full)
          ~/.config/cameracut/form.ini   (all VBA form settings)
"""
import csv
import json
import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

try:
    import fcntl
except ImportError:          # Windows
    fcntl = None
try:
    import msvcrt
except ImportError:          # Linux/macOS
    msvcrt = None

CONFIG = Path.home() / ".config/cameracut/watch.json"
FORM = Path.home() / ".config/cameracut/form.json"
FORM_INI = Path.home() / ".config/cameracut/form.ini"
STATUS = Path.home() / ".cut-out/status.json"
CONVERTER = Path(__file__).resolve().parent / "d24_svg.py"
DEFAULTS = {
    "host": "192.168.0.233",
    "port": 8080,
    "queue": str(Path.home() / ".cut-out/queue"),
    "sent": str(Path.home() / ".cut-out/sent"),
    "failed": str(Path.home() / ".cut-out/failed"),
    "knife": 0.30,
    "overcut": 1.00,
    "compensation": "miter",
    "crease_force": 40,
    "crease_speed": 7,
    "cut_force": 55,
    "cut_speed": 7,
    "settle": 1.0,
    "retries": 3,
    "retry_delay": 2.0,
    "post_send_delay": 2.0,
    "chunk_size": 64,
    "chunk_delay": 0.003,
    "send_timeout": 60,
    "notify": True,
}


def log(msg):
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    print(line, flush=True)
    try:
        with open(Path.home() / ".cut-out" / "watch.log", "a") as f:
            f.write(line + "\n")
    except OSError:
        pass


def load():
    cfg = dict(DEFAULTS)
    for path in (CONFIG, FORM):
        try:
            with open(path) as f:
                data = json.load(f)
            if isinstance(data, dict):
                cfg.update(data)
        except (OSError, ValueError):
            pass
    # The VBA form writes all its settings here. It wins over form.json.
    try:
        with open(FORM_INI, newline="") as f:
            row = next(csv.reader(f), None)
        if row and len(row) >= 4:
            cfg["host"] = row[0].strip()
            cfg["port"] = int(float(row[1]))
            cfg["knife"] = float(row[2])
            cfg["overcut"] = float(row[3])
    except (OSError, ValueError, IndexError):
        pass
    return cfg


def notify(title, msg):
    if not shutil.which("notify-send"):
        return
    try:
        subprocess.run(["notify-send", "-a", "CameraCut D24", title, msg],
                       timeout=4, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def set_status(state, name, message, cfg):
    obj = {
        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
        "state": state,
        "file": name,
        "message": message,
        "host": cfg.get("host"),
        "port": cfg.get("port"),
    }
    try:
        STATUS.parent.mkdir(parents=True, exist_ok=True)
        tmp = STATUS.with_suffix(".tmp")
        tmp.write_text(json.dumps(obj, ensure_ascii=False))
        tmp.replace(STATUS)
    except OSError:
        pass
    if cfg.get("notify", True):
        notify("CameraCut D24: " + state, f"{name}: {message}")


def stable(path, settle=1.0):
    try:
        a = path.stat().st_size
        time.sleep(max(0.2, float(settle)))
        return a == path.stat().st_size
    except OSError:
        return False


def send(path, cfg):
    data = path.read_bytes()
    if not data:
        raise RuntimeError("empty file")
    attempts = max(1, int(cfg.get("retries", 3)) + 1)
    delay = max(0.0, float(cfg.get("retry_delay", 2.0)))
    last = None
    for attempt in range(attempts):
        try:
            s = socket.create_connection((cfg["host"], int(cfg["port"])), timeout=15)
        except OSError as e:
            last = e
            if attempt + 1 < attempts:
                log(f"connect attempt {attempt + 1}/{attempts} failed: {e}")
                time.sleep(delay)
                continue
            raise RuntimeError(f"connect failed after {attempts} attempts: {e}")
        try:
            # The D24 has a small receive buffer: send it in 64-byte
            # chunks (like the original CutToolPro) and let it drain.
            chunk = max(1, int(cfg.get("chunk_size", 64)))
            pause = max(0.0, float(cfg.get("chunk_delay", 0.003)))
            s.settimeout(max(1.0, float(cfg.get("send_timeout", 60))))
            for off in range(0, len(data), chunk):
                s.sendall(data[off:off + chunk])
                if pause and off + chunk < len(data):
                    time.sleep(pause)
            try:
                s.shutdown(socket.SHUT_WR)
            except OSError:
                pass
        except OSError as e:
            # Bytes may already be on the wire: never retry a partial send.
            raise RuntimeError(f"send failed (not retried): {e}")
        finally:
            try:
                s.close()
            except OSError:
                pass
        log(f"sent {len(data)} bytes from {path.name} to {cfg['host']}:{cfg['port']}")
        return
    raise RuntimeError(f"connect failed: {last}")


def convert_svg(svg, out_plt, cfg):
    r = subprocess.run(
        [sys.executable, str(CONVERTER), "--svg", str(svg), "--out", str(out_plt),
         "--config", str(CONFIG)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    if r.returncode != 0 or not out_plt.exists() or out_plt.stat().st_size == 0:
        err = r.stderr.decode(errors="replace")[-1000:]
        raise RuntimeError(f"conversion failed: {err}")
    log(f"converted {svg.name} -> {out_plt.name} ({out_plt.stat().st_size} bytes)")


def main():
    lock_path = Path.home() / ".cut-out" / "watcher.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock = open(lock_path, "w")
    if msvcrt is not None:
        lock.write("x")
        lock.flush()
        lock.seek(0)
    try:
        if fcntl is not None:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        elif msvcrt is not None:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
    except (BlockingIOError, OSError):
        log("another watcher is already running")
        return
    cfg = load()
    for key in ("queue", "sent", "failed"):
        Path(cfg[key]).mkdir(parents=True, exist_ok=True)
    log(f"watching {cfg['queue']} -> {cfg['host']}:{cfg['port']}")
    while True:
        cfg = load()
        queue = Path(cfg["queue"])
        sent = Path(cfg["sent"])
        failed = Path(cfg["failed"])
        try:
            files = sorted(queue.iterdir(), key=lambda p: p.stat().st_mtime)
        except OSError:
            time.sleep(1.0)
            continue
        for path in files:
            if path.suffix.lower() not in (".d24", ".svg") or not path.is_file():
                continue
            if ".tmp." in path.name:
                continue
            if not stable(path, cfg.get("settle", 1.0)):
                continue
            try:
                if path.suffix.lower() == ".svg":
                    out = queue / (path.stem + ".d24")
                    convert_svg(path, out, cfg)
                    size = out.stat().st_size
                    send(out, cfg)
                    shutil.move(str(path), sent / path.name)
                    shutil.move(str(out), sent / out.name)
                    set_status("sent", path.name, f"{size} bytes", cfg)
                else:
                    size = path.stat().st_size
                    send(path, cfg)
                    shutil.move(str(path), sent / path.name)
                    set_status("sent", path.name, f"{size} bytes", cfg)
                time.sleep(max(0.0, float(cfg.get("post_send_delay", 2.0))))
            except Exception as e:
                log(f"FAILED {path.name}: {e}")
                set_status("failed", path.name, str(e), cfg)
                try:
                    shutil.move(str(path), failed / path.name)
                    out = queue / (path.stem + ".d24")
                    if out.exists():
                        shutil.move(str(out), failed / out.name)
                except OSError:
                    pass
                time.sleep(1.0)
        time.sleep(1.0)


if __name__ == "__main__":
    main()
