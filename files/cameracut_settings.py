#!/usr/bin/env python3
"""CameraCut D24 settings editor (GTK/Qt-free Tkinter).

Edits ~/.config/cameracut/watch.json and keeps form.ini's connection values
in sync. One active set of values; no material profiles.
"""
import argparse
import csv
import json
import socket
from pathlib import Path

import tkinter as tk
from tkinter import messagebox, ttk

DEFAULTS = {
    "black":  {"tool": "P0", "force": 40, "speed": 7, "seq": 1},
    "green":  {"tool": "P1", "force": 25, "speed": 7, "seq": 2},
    "yellow": {"tool": "P1", "force": 25, "speed": 7, "seq": 3},
    "other":  {"tool": "P1", "force": 55, "speed": 7, "seq": 4},
    "red":    {"tool": "P1", "force": 52, "speed": 7, "seq": 5},
}
COLORS = ["black", "green", "yellow", "red", "other"]
FORM_DEFAULTS = ["192.168.0.233", "8080", "0.30", "1.00", "1", "10", "1", "3"]


def atomic_write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.replace(path)


def read_form(path):
    try:
        with open(path, newline="") as f:
            row = next(csv.reader(f), None)
        if row and len(row) >= 4:
            vals = [x.strip() for x in row]
            vals += FORM_DEFAULTS[len(vals):]
            return vals[:8]
    except OSError:
        pass
    return list(FORM_DEFAULTS)


def read_watch(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except (OSError, ValueError):
        pass
    return {}


def merged_rules(data):
    rules = {k: dict(v) for k, v in DEFAULTS.items()}
    raw = data.get("color_rules") or data.get("colors") or {}
    if isinstance(raw, dict):
        for key, val in raw.items():
            if isinstance(val, dict):
                q = dict(rules.get(key, rules["other"]))
                q.update(val)
                rules[key] = q
    return rules


class SettingsApp:
    def __init__(self, root, cfg_path, form_path):
        self.root = root
        self.cfg_path = Path(cfg_path)
        self.form_path = Path(form_path)
        self.cfg = read_watch(self.cfg_path)
        self.form = read_form(self.form_path)
        self.rules = merged_rules(self.cfg)
        self.vars = {}
        self.row_vars = {}

        root.title("CameraCut D24 Settings")
        root.geometry("620x460")
        root.minsize(560, 420)

        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=(10, 6))
        self.general = ttk.Frame(self.notebook, padding=14)
        self.colors = ttk.Frame(self.notebook, padding=14)
        self.notebook.add(self.general, text="General")
        self.notebook.add(self.colors, text="Colors")
        self.build_general()
        self.build_colors()
        self.load_values()

        bar = ttk.Frame(root)
        bar.pack(fill="x", padx=10, pady=(0, 10))
        self.status = ttk.Label(bar, text="")
        self.status.pack(side="left")
        ttk.Button(bar, text="Close", command=root.destroy).pack(side="right")
        ttk.Button(bar, text="Save", command=self.save).pack(side="right", padx=(0, 6))
        root.protocol("WM_DELETE_WINDOW", root.destroy)

    def add_var(self, name, var):
        self.vars[name] = var
        return var

    def build_general(self):
        g = self.general
        intro = ttk.Label(g, text="Connection and general cutting settings", font=("TkDefaultFont", 10, "bold"))
        intro.grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 10))

        def row(label, name, r, width=18):
            ttk.Label(g, text=label).grid(row=r, column=0, sticky="w", pady=3)
            v = self.add_var(name, tk.StringVar())
            ttk.Entry(g, textvariable=v, width=width).grid(row=r, column=1, sticky="w", pady=3, padx=(8, 24))
            return v

        row("D24 IP", "host", 1)
        row("Port", "port", 2, 8)
        row("Knife offset (mm)", "knife", 3, 8)
        row("Overcut (mm)", "overcut", 4, 8)
        row("Mark distance (mm)", "dist", 5, 8)
        row("L arm (mm)", "arm", 6, 8)
        row("Line thickness (mm)", "thick", 7, 8)
        row("Triangle (mm)", "tri", 8, 8)

        self.use_colors = self.add_var("use_colors", tk.BooleanVar())
        self.use_machine_fs = self.add_var("use_machine_fs", tk.BooleanVar())
        ttk.Checkbutton(g, text="Use per-colour settings (Colors tab)", variable=self.use_colors,
                        command=self.update_states).grid(row=9, column=0, columnspan=4, sticky="w", pady=(10, 2))
        ttk.Checkbutton(g, text="Use machine force/speed (do not send FS/VS)", variable=self.use_machine_fs,
                        command=self.update_states).grid(row=10, column=0, columnspan=4, sticky="w", pady=2)

        ttk.Separator(g).grid(row=11, column=0, columnspan=4, sticky="ew", pady=10)
        ttk.Label(g, text="Global settings (used when per-colour is off)").grid(row=12, column=0, columnspan=4, sticky="w", pady=(0, 4))
        for i, (label, name) in enumerate([
            ("Crease force", "crease_force"), ("Crease speed", "crease_speed"),
            ("Cut force", "cut_force"), ("Cut speed", "cut_speed"),
        ]):
            ttk.Label(g, text=label).grid(row=13 + i // 2, column=(i % 2) * 2, sticky="w", pady=2)
            v = self.add_var(name, tk.StringVar())
            ttk.Entry(g, textvariable=v, width=8).grid(row=13 + i // 2, column=(i % 2) * 2 + 1, sticky="w", padx=(6, 20), pady=2)

        ttk.Button(g, text="Test connection", command=self.test_connection).grid(row=17, column=0, columnspan=2, sticky="w", pady=(14, 0))
        self.note = ttk.Label(g, text="", wraplength=540)
        self.note.grid(row=18, column=0, columnspan=4, sticky="w", pady=(8, 0))

    def build_colors(self):
        c = self.colors
        ttk.Label(c, text="Per-colour tool, force, speed and order (higher order = later)",
                  font=("TkDefaultFont", 10, "bold")).grid(row=0, column=0, columnspan=5, sticky="w", pady=(0, 8))
        for j, h in enumerate(["Color", "Tool", "Force", "Speed", "Order"]):
            ttk.Label(c, text=h).grid(row=1, column=j, sticky="w", padx=6, pady=3)
        for i, name in enumerate(COLORS):
            r = 2 + i
            ttk.Label(c, text=name).grid(row=r, column=0, sticky="w", padx=6, pady=3)
            rv = self.rules.get(name, DEFAULTS[name])
            tool = tk.StringVar(value=str(rv.get("tool", "P1")).upper())
            force = tk.StringVar(value=str(rv.get("force", 55)))
            speed = tk.StringVar(value=str(rv.get("speed", 7)))
            seq = tk.StringVar(value=str(rv.get("seq", 1)))
            self.row_vars[name] = {"tool": tool, "force": force, "speed": speed, "seq": seq}
            ttk.Combobox(c, textvariable=tool, values=["P0", "P1"], state="readonly", width=5).grid(row=r, column=1, sticky="w", padx=6)
            for j, v in enumerate((force, speed, seq), start=2):
                ttk.Entry(c, textvariable=v, width=7).grid(row=r, column=j, sticky="w", padx=6)
        ttk.Label(c, text="The Colors tab is ignored while 'Use per-colour settings' is off.",
                  wraplength=540).grid(row=8, column=0, columnspan=5, sticky="w", pady=(14, 0))

    def load_values(self):
        f = self.form
        self.vars["host"].set(f[0])
        self.vars["port"].set(f[1])
        self.vars["knife"].set(f[2])
        self.vars["overcut"].set(f[3])
        self.vars["dist"].set(self.cfg.get("mark_distance", f[4]))
        self.vars["arm"].set(self.cfg.get("mark_arm", f[5]))
        self.vars["thick"].set(self.cfg.get("mark_thickness", f[6]))
        self.vars["tri"].set(self.cfg.get("mark_triangle", f[7]))
        self.use_colors.set(bool(self.cfg.get("use_colors", False)))
        self.use_machine_fs.set(bool(self.cfg.get("use_machine_fs", True)))
        for name, key in (("crease_force", "crease_force"), ("crease_speed", "crease_speed"),
                          ("cut_force", "cut_force"), ("cut_speed", "cut_speed")):
            self.vars[name].set(str(self.cfg.get(key, {"crease_force": 40, "crease_speed": 7,
                                                        "cut_force": 55, "cut_speed": 7}[key])))
        self.update_states()

    def update_states(self):
        gstate = "normal" if not self.use_colors.get() else "disabled"
        for name in ("crease_force", "crease_speed", "cut_force", "cut_speed"):
            self.vars[name].set(self.vars[name].get())
        if self.use_colors.get():
            self.note.configure(text="Per-colour mode is ON. The Colors tab is used; keep 'Use machine force/speed' off to send FS/VS.")
        elif self.use_machine_fs.get():
            self.note.configure(text="Old mode: black P0, other P1, red last; the D24 panel sets force/speed.")
        else:
            self.note.configure(text="Old mode: black P0, other P1, red last; global force/speed is sent.")
        # Color rows are only meaningful in per-colour mode.
        for i, name in enumerate(COLORS):
            for j, key in enumerate(("tool", "force", "speed", "seq"), start=1):
                # Find the widget by walking the grid.
                pass

    def _number(self, name, kind, integer=False):
        raw = self.vars[name].get().strip()
        try:
            val = int(raw) if integer else float(raw)
        except ValueError:
            raise ValueError(f"{name}: invalid number")
        if integer and (val < 0 or val > 100000):
            raise ValueError(f"{name}: out of range")
        if not integer and (val < 0 or val > 100000):
            raise ValueError(f"{name}: out of range")
        return val

    def save(self):
        try:
            host = self.vars["host"].get().strip()
            port = self._number("port", int, True)
            if not host or not (1 <= port <= 65535):
                raise ValueError("host/port invalid")
            knife = float(self.vars["knife"].get().replace(",", "."))
            overcut = float(self.vars["overcut"].get().replace(",", "."))
            if knife < 0 or overcut < 0:
                raise ValueError("knife/overcut must be >= 0")
            dist = float(self.vars["dist"].get().replace(",", "."))
            arm = float(self.vars["arm"].get().replace(",", "."))
            thick = float(self.vars["thick"].get().replace(",", "."))
            tri = float(self.vars["tri"].get().replace(",", "."))
            rules = {}
            for name in COLORS:
                q = {}
                q["tool"] = self.row_vars[name]["tool"].get().strip().upper()
                if q["tool"] not in ("P0", "P1"):
                    raise ValueError(f"{name}: tool must be P0 or P1")
                q["force"] = self._row_int(name, "force")
                q["speed"] = self._row_int(name, "speed")
                q["seq"] = self._row_float(name, "seq")
                rules[name] = q
            cfg = dict(self.cfg)
            cfg.update({
                "host": host, "port": port, "knife": knife, "overcut": overcut,
                "use_colors": bool(self.use_colors.get()),
                "use_machine_fs": bool(self.use_machine_fs.get()),
                "color_rules": rules,
                "mark_distance": dist, "mark_arm": arm,
                "mark_thickness": thick, "mark_triangle": tri,
            })
            # Keep the two old-mode force/speed values too.
            for name in ("crease_force", "crease_speed", "cut_force", "cut_speed"):
                raw = self.vars[name].get().strip()
                try:
                    cfg[name] = int(raw)
                except ValueError:
                    raise ValueError(f"{name}: invalid number")
            atomic_write(self.cfg_path, json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
            row = [str(int(port)), f"{knife:.2f}", f"{overcut:.2f}",
                   f"{dist:g}", f"{arm:g}", f"{thick:g}", f"{tri:g}"]
            # form.ini order: host, port, knife, overcut, distance, arm, thickness, triangle
            form_vals = [host, str(int(port)), f"{knife:.2f}", f"{overcut:.2f}",
                         f"{dist:g}", f"{arm:g}", f"{thick:g}", f"{tri:g}"]
            lines = []
            import io
            buf = io.StringIO()
            csv.writer(buf, quoting=csv.QUOTE_ALL, lineterminator="\n").writerow(form_vals)
            lines.append(buf.getvalue())
            atomic_write(self.form_path, "".join(lines))
            self.cfg = cfg
            self.status.configure(text="Saved settings.")
        except Exception as e:
            messagebox.showerror("CameraCut D24", str(e), parent=self.root)

    def _row_int(self, color, key):
        raw = self.row_vars[color][key].get().strip()
        try:
            n = int(raw)
        except ValueError:
            raise ValueError(f"{color}.{key}: invalid integer")
        if n < 0:
            raise ValueError(f"{color}.{key}: must be >= 0")
        return n

    def _row_float(self, color, key):
        raw = self.row_vars[color][key].get().strip().replace(",", ".")
        try:
            n = float(raw)
        except ValueError:
            raise ValueError(f"{color}.{key}: invalid number")
        if n < 0:
            raise ValueError(f"{color}.{key}: must be >= 0")
        return n

    def test_connection(self):
        host = self.vars["host"].get().strip()
        try:
            port = int(self.vars["port"].get())
        except ValueError:
            messagebox.showerror("CameraCut D24", "Invalid port", parent=self.root)
            return
        try:
            with socket.create_connection((host, port), timeout=3):
                self.status.configure(text=f"Connection OK: {host}:{port}")
        except OSError as e:
            self.status.configure(text=f"Connection failed: {e}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(Path.home() / ".config/cameracut/watch.json"))
    ap.add_argument("--form", default=str(Path.home() / ".config/cameracut/form.ini"))
    a = ap.parse_args()
    root = tk.Tk()
    SettingsApp(root, a.config, a.form)
    root.mainloop()


if __name__ == "__main__":
    main()
