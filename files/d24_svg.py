#!/usr/bin/env python3
"""Standalone SVG -> SkyCut D24 HPGL. No Inkscape needed."""
import argparse
import json
import math
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent / "vendor"))
import svgelements as se

SCALE = 40.0

def _dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])

def point_in_poly(pt, poly):
    x, y = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if ((y1 > y) != (y2 > y)) and (x < (x2 - x1) * (y - y1) / (y2 - y1) + x1):
            inside = not inside
    return inside

def _contains(a, b):
    # a contains b if b's first point is inside a (closed tip polygon)
    if not a.get('tip_closed', a['closed']) or not b.get('tip_closed', b['closed']):
        return False
    ax0, ay0, ax1, ay1 = a['bbox']
    bx0, by0, bx1, by1 = b['bbox']
    if bx0 < ax0 - 1e-6 or by0 < ay0 - 1e-6 or bx1 > ax1 + 1e-6 or by1 > ay1 + 1e-6:
        return False
    return point_in_poly(b['pts'][0], a['pts'])

def build_depth(contours):
    for c in contours:
        c['depth'] = sum(1 for o in contours if o is not c and _contains(o, c))
    return contours

def order_contours(contours, mode):
    build_depth(contours)
    if mode == 'per_island':
        # root = containing contour with minimum depth (outermost)
        roots = {}
        for c in contours:
            parents = [o for o in contours if o is not c and _contains(o, c)]
            root = min(parents, key=lambda o: o['depth']) if parents else c
            roots.setdefault(id(root), []).append(c)
        groups = []
        for g in roots.values():
            g.sort(key=lambda c: (-c['depth'], c['cy'], c['cx']))
            groups.append(g)
        groups.sort(key=lambda g: (min(c['cy'] for c in g), min(c['cx'] for c in g)))
        out = []
        for g in groups:
            out.extend(g)
        return out
    # all inner first
    return sorted(contours, key=lambda c: (-c['depth'], c['cy'], c['cx'], c['area']))

def _line_intersect(a, da, b, db):
    det = da[0] * (-db[1]) - da[1] * (-db[0])
    if abs(det) < 1e-12:
        return None
    rx, ry = b[0] - a[0], b[1] - a[1]
    t = (rx * (-db[1]) - ry * (-db[0])) / det
    return (a[0] + t * da[0], a[1] + t * da[1])

def offset_polygon(pts, d, miter_limit=10.0):
    """Miter offset of a closed polygon. Positive d = outward for CCW."""
    if len(pts) < 3 or abs(d) < 1e-9:
        return list(pts)
    area = 0.0
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        area += x1 * y2 - x2 * y1
    if area < 0:
        pts = list(reversed(pts))
    segs = []
    for i in range(len(pts)):
        p = pts[i]
        q = pts[(i + 1) % len(pts)]
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy)
        if L < 1e-9:
            continue
        segs.append((p, q, (dx, dy), (dy / L, -dx / L)))
    if len(segs) < 3:
        return list(pts)
    out = []
    for i in range(len(segs)):
        p_prev, q_prev, dir_prev, n_prev = segs[i - 1]
        p_cur, q_cur, dir_cur, n_cur = segs[i]
        A = (p_prev[0] + d * n_prev[0], p_prev[1] + d * n_prev[1])
        B = (p_cur[0] + d * n_cur[0], p_cur[1] + d * n_cur[1])
        X = _line_intersect(A, dir_prev, B, dir_cur)
        if X is None:
            out.append(B)
            continue
        vx, vy = X[0] - p_cur[0], X[1] - p_cur[1]
        miter = math.hypot(vx, vy) / max(abs(d), 1e-9)
        if miter > miter_limit:
            L = math.hypot(vx, vy)
            k = (miter_limit * abs(d)) / L if L else 1.0
            X = (p_cur[0] + vx * k, p_cur[1] + vy * k)
        out.append(X)
    return out

def _hpgl_xy(x, y, page_w, page_h, origin=None, work_w=None, work_h=None):
    if origin is not None:
        x0, y0 = origin
        return (int(round((work_h - (y - y0)) * SCALE)),
                int(round((work_w - (x - x0)) * SCALE)))
    return int(round((page_h - y) * SCALE)), int(round((page_w - x) * SCALE))

def _contour_tail(ring, overcut):
    """Points along the contour for `overcut` mm, starting at ring[0]."""
    if len(ring) < 2 or overcut <= 0:
        return []
    out = []
    acc = 0.0
    for i in range(len(ring)):
        p = ring[i]
        q = ring[(i + 1) % len(ring)]
        L = _dist(p, q)
        if L < 1e-12:
            continue
        if acc + L >= overcut:
            t = (overcut - acc) / L
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
            break
        out.append(q)
        acc += L
    return out

def _emit_contour(pts, page_w, page_h, up='U', down='D', close=False, overcut=0.0, **tf):
    if close and pts and _dist(pts[0], pts[-1]) > 1e-9:
        pts = list(pts) + [pts[0]]
    if overcut > 0 and len(pts) >= 2:
        if _dist(pts[0], pts[-1]) < 1e-6:
            ring = pts[:-1]
            pts = list(pts) + _contour_tail(ring, overcut)
    if not pts:
        return []
    out = []
    X, Y = _hpgl_xy(pts[0][0], pts[0][1], page_w, page_h, **tf)
    out.append(f"{up}{X},{Y};")
    for p in pts[1:]:
        X, Y = _hpgl_xy(p[0], p[1], page_w, page_h, **tf)
        out.append(f"{down}{X},{Y};")
    X, Y = _hpgl_xy(pts[-1][0], pts[-1][1], page_w, page_h, **tf)
    out.append(f"{up}{X},{Y};")
    return out

def build_hpgl(crease, cuts, page_w, page_h, opts, mark_box=None):
    tf = {}
    if mark_box:
        x0, y0, x1, y1 = mark_box
        ww = x1 - x0
        wh = y1 - y0
        tf = {'origin': (x0, y0), 'work_w': ww, 'work_h': wh}
        ox = int(round(x0 * SCALE))
        oy = int(round(y0 * SCALE))
        mw = int(round(ww * SCALE))
        mh = int(round(wh * SCALE))
    else:
        ox = oy = 0
        mw = mh = 0
    lines = [
        "IN;", "PA;",
        f"FSIZE{int(round(page_h * SCALE))},{int(round(page_w * SCALE))};",
        f"CMD:32,{int(round(page_h * SCALE))},{int(round(page_w * SCALE))},{ox},{oy};",
        "CMD:18,1;",
        "CMD:35,1,2,0;",
    ]
    if mark_box:
        lines.append(f"TB25,{mh},{mw};CT1;")
    up, down = 'U', 'D'

    def emit_group(contours, tool, force, speed, close, overcut=0.0):
        if not contours:
            return
        lines.append(f"P{tool};")
        if not getattr(opts, 'use_machine_fs', False):
            lines.append(f"FS{force};")
            lines.append(f"VS{speed};")
        for c in contours:
            lines.extend(_emit_contour(c['pts'], page_w, page_h, up, down, close=c.get('closed', close), overcut=overcut, **tf))

    if opts.crease_first:
        emit_group(crease, 0, opts.crease_force, opts.crease_speed, close=False, overcut=0.0)
        emit_group(cuts, 1, opts.cut_force, opts.cut_speed, close=True, overcut=opts.overcut_mm)
    else:
        emit_group(cuts, 1, opts.cut_force, opts.cut_speed, close=True, overcut=opts.overcut_mm)
        emit_group(crease, 0, opts.crease_force, opts.crease_speed, close=False, overcut=0.0)

    lines.append("U0,0;")
    lines.append("@;@;")
    return "\n".join(lines) + "\n"

MM_PER_PX = 25.4 / 96.0

def _label(el):
    for key in ("{http://www.inkscape.org/namespaces/inkscape}label", "label", "data-name"):
        v = el.values.get(key)
        if v:
            return str(v)
    return ""

def _color(el):
    for key in ("stroke", "fill"):
        v = el.values.get(key)
        if v and str(v).lower() not in ("none", "transparent", ""):
            return str(v)
    return None

def _is_black(c):
    s = str(c).strip().lower()
    return s in ("#000", "#000000", "black", "rgb(0,0,0)", "rgba(0,0,0,1)")

def shape_contours(el, mm_per_px):
    p = se.Path(el)
    subs = []
    cur = None
    closed = False

    def flush():
        nonlocal cur, closed
        if cur and len(cur) >= 2:
            pts = list(cur)
            if len(pts) >= 3 and _dist(pts[0], pts[-1]) < 1e-6:
                pts = pts[:-1]
                closed = True
            if len(pts) >= 2:
                subs.append((pts, closed))
        cur = None
        closed = False

    for seg in p:
        n = type(seg).__name__
        if n == 'Move':
            flush()
            cur = [(seg.end.x * mm_per_px, seg.end.y * mm_per_px)]
        elif n == 'Line':
            if cur is None:
                cur = [(seg.start.x * mm_per_px, seg.start.y * mm_per_px)]
            cur.append((seg.end.x * mm_per_px, seg.end.y * mm_per_px))
        elif n in ('CubicBezier', 'QuadraticBezier', 'Arc'):
            if cur is None:
                cur = [(seg.start.x * mm_per_px, seg.start.y * mm_per_px)]
            length_mm = abs(seg.length()) * mm_per_px
            steps = max(4, min(96, int(math.ceil(length_mm / 0.2))))
            for i in range(1, steps + 1):
                q = seg.point(i / steps)
                cur.append((q.x * mm_per_px, q.y * mm_per_px))
        elif n == 'Close':
            closed = True
    flush()

    out = []
    for pts, is_closed in subs:
        area = 0.0
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            area += x1 * y2 - x2 * y1
        xs = [q[0] for q in pts]
        ys = [q[1] for q in pts]
        out.append({
            'pts': pts, 'closed': is_closed, 'area': abs(area) / 2.0,
            'bbox': (min(xs), min(ys), max(xs), max(ys)),
            'cx': sum(xs) / len(xs), 'cy': sum(ys) / len(ys),
        })
    return out

def convert(svg_path, out_path, cfg):
    svg = se.SVG.parse(str(svg_path))
    mm = MM_PER_PX
    page_w = float(svg.width) * mm
    page_h = float(svg.height) * mm
    crease, cuts = [], []
    mark = None

    for el in svg.elements():
        if isinstance(el, se.Group):
            continue
        label = _label(el).lower()
        is_mark = (
            label == 'mark'
            or label.startswith('lmark')
            or label.startswith('tmark')
            or label.startswith('arrowmark')
        )
        if is_mark:
            nm = str(getattr(el, 'id', '') or '') + ' ' + label
            if 'tmark' in nm or 'arrowmark' in nm:
                continue
            try:
                b = el.bbox()
            except Exception:
                continue
            if b and b[2] > b[0] and b[3] > b[1]:
                x0, y0, x1, y1 = b[0] * mm, b[1] * mm, b[2] * mm, b[3] * mm
                mark = (x0, y0, x1, y1) if mark is None else (
                    min(mark[0], x0), min(mark[1], y0), max(mark[2], x1), max(mark[3], y1))
            continue
        if label != 'cut':
            continue
        col = _color(el)
        if col is None:
            continue
        try:
            cs = shape_contours(el, mm)
        except Exception:
            continue
        if not cs:
            continue
        (crease if _is_black(col) else cuts).extend(cs)

    if not crease and not cuts:
        raise RuntimeError("no Cut paths found")

    knife = float(cfg.get('knife', 0.30))
    overcut = float(cfg.get('overcut', 1.0))
    for c in cuts:
        c['orig_pts'] = list(c['pts'])
        c['tip_pts'] = list(c['pts'])
        c['tip_closed'] = c['closed']
    build_depth(cuts)
    if knife > 0:
        for c in cuts:
            if not c['tip_closed']:
                continue
            d = knife if c['depth'] == 0 else -knife
            pts = offset_polygon(c['tip_pts'], d, 10.0)
            c['pts'] = pts
            c['closed'] = True
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            c['bbox'] = (min(xs), min(ys), max(xs), max(ys))
            c['cx'] = sum(xs) / len(xs)
            c['cy'] = sum(ys) / len(ys)
    cuts = order_contours(cuts, 'all_inner_first')
    crease.sort(key=lambda c: (c['cy'], c['cx']))

    mark_box = None
    if mark:
        t = float(cfg.get('mark_thickness', 1.0)) / 2.0
        mark_box = (mark[0] - t, mark[1] - t, mark[2] + t, mark[3] + t)

    opts = SimpleNamespace(
        do_offset=True, compensation='miter', offset_mm=knife,
        overcut_mm=overcut, crease_first=True,
        crease_force=int(cfg.get('crease_force', 40)),
        crease_speed=int(cfg.get('crease_speed', 7)),
        cut_force=int(cfg.get('cut_force', 55)),
        cut_speed=int(cfg.get('cut_speed', 7)),
        use_machine_fs=False,
    )
    text = build_hpgl(crease, cuts, page_w, page_h, opts, mark_box)
    Path(out_path).write_text(text, encoding='ascii')
    return len(text)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--svg', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--config', default=str(Path.home() / '.config/cameracut/watch.json'))
    a = ap.parse_args()
    cfg = {}
    try:
        cfg = json.loads(Path(a.config).read_text())
    except Exception:
        pass
    try:
        form = Path(a.config).with_name("form.json")
        if form.exists():
            extra = json.loads(form.read_text())
            if isinstance(extra, dict):
                cfg.update(extra)
    except Exception:
        pass
    n = convert(a.svg, a.out, cfg)
    print(f"CameraCut: wrote {n} bytes to {a.out}")

if __name__ == '__main__':
    main()
