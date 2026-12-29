#!/usr/bin/env python3
"""Standalone SVG -> SkyCut D24 HPGL. No Inkscape/inkex needed."""
import argparse
import colorsys
import json
import math
import re
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent / "vendor"))
import svgelements as se

SCALE = 40.0  # D24 units per mm (0.025 mm/unit)
LOG_PATH = str(Path(tempfile.gettempdir()) / "cameracut_d24.log")

def _log(msg):
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(msg + "\n")
    except Exception:
        pass



# ---------------------------------------------------------------- geometry
def _dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _sample_cubic(p0, c1, c2, p1, n=None):
    if n is None:
        n = _cubic_steps(p0, c1, c2, p1)
    out = []
    for i in range(1, n + 1):
        t = i / n
        mt = 1.0 - t
        x = (mt ** 3) * p0[0] + 3 * (mt ** 2) * t * c1[0] + 3 * mt * (t ** 2) * c2[0] + (t ** 3) * p1[0]
        y = (mt ** 3) * p0[1] + 3 * (mt ** 2) * t * c1[1] + 3 * mt * (t ** 2) * c2[1] + (t ** 3) * p1[1]
        out.append((x, y))
    return out


def _subpath_points(sub):
    pts = [tuple(sub[0][0])]
    for i in range(len(sub) - 1):
        p0 = tuple(sub[i][0])
        c1 = tuple(sub[i][2])
        c2 = tuple(sub[i + 1][1])
        p1 = tuple(sub[i + 1][0])
        if _dist(c1, p0) < 1e-9 and _dist(c2, p1) < 1e-9:
            pts.append(p1)
        else:
            pts.extend(_sample_cubic(p0, c1, c2, p1))
    return pts


def _cubic_steps(p0, c1, c2, p1):
    L = _dist(p0, c1) + _dist(c1, c2) + _dist(c2, p1)
    return max(4, min(96, int(math.ceil(L / 0.2))))


def element_contours(el, uu_per_mm):
    """Return a list of dicts: pts (mm), closed, area, bbox, centroid.

    Arcs are sampled with the real Arc.point() (Path.to_superpath() does not
    handle SVG arcs correctly), curves are flattened by length.
    """
    try:
        p = el.path.to_absolute()
        p = p.transform(el.composed_transform())
    except Exception:
        return []

    subpaths = []
    cur = None
    first = prev = pc = 0j
    closed = False

    def flush():
        nonlocal cur, closed
        if cur and len(cur) >= 2:
            pts = list(cur)
            # A path whose first and last point coincide is geometrically
            # closed even without an explicit Z/ClosePath command.
            if len(pts) >= 3 and _dist(pts[0], pts[-1]) < 1e-6:
                pts = pts[:-1]
                closed = True
            if len(pts) >= 2:
                subpaths.append((pts, closed))
        cur = None

    for seg in p:
        n = type(seg).__name__
        if n == 'Move':
            flush()
            x, y = seg.args[-2:]
            cur = [(x, y)]
            first = prev = pc = complex(x, y)
            closed = False
        elif n == 'Line':
            x, y = seg.args[-2:]
            if cur is None:
                cur = [(x, y)]
                first = complex(x, y)
            else:
                cur.append((x, y))
            pc = prev
            prev = complex(x, y)
        elif n == 'Curve':
            c1 = seg.args[0:2]
            c2 = seg.args[2:4]
            x, y = seg.args[4:6]
            if cur is None:
                cur = [(prev.real, prev.imag)]
            for q in _sample_cubic((prev.real, prev.imag), c1, c2, (x, y)):
                cur.append(q)
            pc = complex(c2[0], c2[1])
            prev = complex(x, y)
        elif n == 'Arc':
            x, y = seg.args[-2:]
            if cur is None:
                cur = [(prev.real, prev.imag)]
                first = prev
            N = 32
            for i in range(1, N + 1):
                q = seg.point(first, prev, pc, i / N)
                cur.append((q.x, q.y))
            prev = complex(x, y)
            pc = prev
        elif n in ('ClosePath', 'ZoneClose'):
            closed = True
    flush()

    out = []
    for pts, is_closed in subpaths:
        pts = [(x / uu_per_mm, y / uu_per_mm) for x, y in pts]
        area = 0.0
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            area += x1 * y2 - x2 * y1
        area = abs(area) / 2.0
        xs = [q[0] for q in pts]
        ys = [q[1] for q in pts]
        out.append({
            'pts': pts, 'closed': is_closed, 'area': area,
            'bbox': (min(xs), min(ys), max(xs), max(ys)),
            'cx': sum(xs) / len(xs), 'cy': sum(ys) / len(ys),
            'el': el,
        })
    return out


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


# ---------------------------------------------------------------- offset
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


def add_corner_ears(points, closed, r, min_turn_deg=30.0):
    """Keep the nominal contour; add a small outside ear at sharp corners."""
    if r <= 0 or len(points) < 3:
        return list(points)
    pts = list(points)
    if closed and len(pts) > 1 and _dist(pts[0], pts[-1]) < 1e-9:
        pts = pts[:-1]
    n = len(pts)
    if n < 3:
        return list(points)
    out = []
    for i in range(n):
        v = pts[i]
        out.append(v)
        if not closed and (i == 0 or i == n - 1):
            continue
        a = pts[i - 1]
        c = pts[(i + 1) % n]
        t1 = (v[0] - a[0], v[1] - a[1])
        t2 = (c[0] - v[0], c[1] - v[1])
        l1 = math.hypot(*t1)
        l2 = math.hypot(*t2)
        if l1 < 1e-12 or l2 < 1e-12:
            continue
        t1 = (t1[0] / l1, t1[1] / l1)
        t2 = (t2[0] / l2, t2[1] / l2)
        cross = t1[0] * t2[1] - t1[1] * t2[0]
        dot = t1[0] * t2[0] + t1[1] * t2[1]
        turn = math.degrees(math.atan2(abs(cross), dot))
        if turn < min_turn_deg:
            continue
        bx, by = t1[0] - t2[0], t1[1] - t2[1]
        bl = math.hypot(bx, by)
        if bl < 1e-9:
            continue
        e = (v[0] + r * bx / bl, v[1] + r * by / bl)
        out.extend([e, v])
    if closed and len(out) > 1 and _dist(out[0], out[-1]) > 1e-9:
        out.append(out[0])
    return out


def pivot_path(points, closed, b, min_sweep_deg=20.0):
    """Drag-knife center path: lead the tip by b along each tangent,
    and swing on a radius-b arc around every corner (the ear)."""
    pts = list(points)
    if closed and len(pts) > 1 and _dist(pts[0], pts[-1]) < 1e-9:
        pts = pts[:-1]
    n = len(pts)
    if n < 2 or b <= 0:
        return list(points)
    seg_count = n if closed else n - 1
    tang = []
    for i in range(seg_count):
        a = pts[i]
        c = pts[(i + 1) % n]
        dx, dy = c[0] - a[0], c[1] - a[1]
        L = math.hypot(dx, dy)
        if L < 1e-12:
            return list(points)
        tang.append((dx / L, dy / L))
    if not tang:
        return list(points)
    out = []
    t0 = tang[0]
    out.append((pts[0][0] + b * t0[0], pts[0][1] + b * t0[1]))
    for i in range(len(tang)):
        a = pts[i]
        c = pts[(i + 1) % n]
        t = tang[i]
        out.append((c[0] + b * t[0], c[1] + b * t[1]))
        if i < len(tang) - 1 or closed:
            tn = tang[(i + 1) % len(tang)]
            a0 = math.atan2(t[1], t[0])
            sweep = math.atan2(t[0] * tn[1] - t[1] * tn[0], t[0] * tn[0] + t[1] * tn[1])
            if abs(sweep) > 1e-6 and abs(math.degrees(sweep)) >= min_sweep_deg:
                N = max(2, int(abs(sweep) / (math.pi / 12)) + 1)
                for k in range(1, N + 1):
                    ang = a0 + sweep * k / N
                    out.append((c[0] + b * math.cos(ang), c[1] + b * math.sin(ang)))
    if closed and len(out) > 1 and _dist(out[0], out[-1]) > 1e-9:
        out.append(out[0])
    return out


def ear_points(points, closed, b, min_turn_deg=30.0):
    """Mid-arc points of the pivot ears at sharp corners."""
    pts = list(points)
    if closed and len(pts) > 1 and _dist(pts[0], pts[-1]) < 1e-9:
        pts = pts[:-1]
    n = len(pts)
    if n < 3:
        return []
    out = []
    rng = range(n) if closed else range(1, n - 1)
    for i in rng:
        a = pts[i - 1]
        v = pts[i]
        c = pts[(i + 1) % n]
        t1 = (v[0] - a[0], v[1] - a[1])
        t2 = (c[0] - v[0], c[1] - v[1])
        l1 = math.hypot(*t1)
        l2 = math.hypot(*t2)
        if l1 < 1e-12 or l2 < 1e-12:
            continue
        t1 = (t1[0] / l1, t1[1] / l1)
        t2 = (t2[0] / l2, t2[1] / l2)
        sweep = math.atan2(t1[0] * t2[1] - t1[1] * t2[0], t1[0] * t2[0] + t1[1] * t2[1])
        if abs(math.degrees(sweep)) >= min_turn_deg:
            a0 = math.atan2(t1[1], t1[0])
            ang = a0 + sweep / 2.0
            out.append((v[0] + b * math.cos(ang), v[1] + b * math.sin(ang)))
    return out


def sharpest_corner(points, closed, b):
    pts = list(points)
    if closed and len(pts) > 1 and _dist(pts[0], pts[-1]) < 1e-9:
        pts = pts[:-1]
    n = len(pts)
    if n < 3:
        return None
    best = None
    rng = range(n) if closed else range(1, n - 1)
    for i in rng:
        a, v, c = pts[i - 1], pts[i], pts[(i + 1) % n]
        t1 = (v[0] - a[0], v[1] - a[1])
        t2 = (c[0] - v[0], c[1] - v[1])
        l1 = math.hypot(*t1)
        l2 = math.hypot(*t2)
        if l1 < 1e-12 or l2 < 1e-12:
            continue
        t1 = (t1[0] / l1, t1[1] / l1)
        t2 = (t2[0] / l2, t2[1] / l2)
        sweep = math.atan2(t1[0] * t2[1] - t1[1] * t2[0], t1[0] * t2[0] + t1[1] * t2[1])
        if best is None or abs(sweep) > abs(best[3]):
            best = (v, t1, t2, sweep)
    if best is None:
        return None
    return best


# ---------------------------------------------------------------- colour
def _style_color(el, prop):
    try:
        s = el.get_computed_style(prop)
    except Exception:
        s = el.get(prop) or el.style.get(prop)
    if not s or s in ('none', 'transparent'):
        return None
    try:
        c = inkex.Color(s)
        if getattr(c, 'alpha', 1.0) == 0:
            return None
        return c
    except Exception:
        return None


def element_color(el):
    return _style_color(el, 'stroke') or _style_color(el, 'fill')


def is_black(c):
    return c is not None and c.red < 16 and c.green < 16 and c.blue < 16


# ---------------------------------------------------------------- layers
SODIPODI_NS = 'http://sodipodi.sourceforge.net/DTD/sodipodi-0.0.dtd'
try:
    inkex.etree.register_namespace('sodipodi', SODIPODI_NS)
except Exception:
    pass


def set_layer_hidden(layer, hidden):
    style = layer.get('style') or ''
    parts = [p.strip() for p in style.split(';') if p.strip() and not p.strip().startswith('display')]
    if hidden:
        parts.append('display:none')
    layer.set('style', ';'.join(parts))


def set_layer_locked(layer, locked):
    key = '{%s}insensitive' % SODIPODI_NS
    if locked:
        layer.set(key, 'true')
    else:
        layer.attrib.pop(key, None)


def in_layer(el, layer):
    return layer is not None and (el is layer or layer in el.ancestors())

def find_layer(svg, name):
    target = name.strip().lower()
    for el in svg.iterdescendants():
        if not isinstance(el, inkex.Group):
            continue
        label = (getattr(el, 'label', '') or el.get('inkscape:label') or el.get('label') or '').strip().lower()
        if label == target:
            return el
    return None


def get_or_create_layer(svg, name):
    lay = find_layer(svg, name)
    if lay is not None:
        return lay
    lay = inkex.Layer.new(name)
    lay.set('inkscape:label', name)
    svg.append(lay)
    return lay


# ---------------------------------------------------------------- marks
def _lmark_paths(cx, cy, size, corner):
    # corner: 'tl','tr','bl','br'; arms point inward
    sx = 1 if corner in ('tl', 'bl') else -1
    sy = 1 if corner in ('tl', 'tr') else -1
    return (f"M {cx:.6f},{cy:.6f} L {cx + sx * size:.6f},{cy:.6f} "
            f"M {cx:.6f},{cy:.6f} L {cx:.6f},{cy + sy * size:.6f}")


def mark_centers(bbox, mx, my):
    x0, y0, x1, y1 = bbox
    left, right = x0 - mx, x1 + mx
    top, bottom = y0 - my, y1 + my
    return {'tl': (left, top), 'tr': (right, top),
            'bl': (left, bottom), 'br': (right, bottom)}


def add_marks(svg, content_bbox, opts):
    layer = get_or_create_layer(svg, opts.mark_layer)
    m = mark_centers(content_bbox, opts.mark_x, opts.mark_y)
    color = '#ffffff' if opts.mark_white else '#000000'
    for i, (corner, (cx, cy)) in enumerate(m.items()):
        d = _lmark_paths(cx, cy, opts.mark_size, corner)
        el = PathElement()
        el.set('d', d)
        el.set('style', f"fill:none;stroke:{color};stroke-width:{opts.mark_thickness};stroke-linecap:square")
        el.set('id', f"LMarkLine{i}<{cx:.2f},{cy:.2f}>")
        el.set('inkscape:label', el.get('id'))
        layer.append(el)
    if getattr(opts, 'mark_triangle', True):
        bottom = m['bl'][1]
        cx = (m['bl'][0] + m['br'][0]) / 2.0
        size = getattr(opts, 'mark_triangle_size', 5.0)
        # apex exactly on the bottom marker line, body below it
        d = (f"M {cx - size/2:.6f},{bottom + size:.6f} "
             f"L {cx + size/2:.6f},{bottom + size:.6f} "
             f"L {cx:.6f},{bottom:.6f} Z")
        el = PathElement()
        el.set('d', d)
        el.set('style', f"fill:{color};stroke:none")
        el.set('id', 'TMark')
        el.set('inkscape:label', 'TMark')
        layer.append(el)
    return layer, m


def marks_bbox_from_layer(layer, uu_per_mm, thickness=0.0):
    xs, ys = [], []
    for el in layer.iterdescendants():
        if not hasattr(el, 'path'):
            continue
        name = (el.get('id') or '') + ' ' + (getattr(el, 'label', '') or '')
        if 'TMark' in name or 'ArrowMark' in name:
            continue
        for c in element_contours(el, uu_per_mm):
            x0, y0, x1, y1 = c['bbox']
            xs += [x0, x1]
            ys += [y0, y1]
    if not xs:
        return None
    t = thickness / 2.0
    return (min(xs) - t, min(ys) - t, max(xs) + t, max(ys) + t)


# ---------------------------------------------------------------- HPGL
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


def build_hpgl(crease, cuts, page_w, page_h, opts, mark_box=None, groups=None):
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

    if groups is not None:
        for g in groups:
            tool = int(g["tool"])
            emit_group(g["contours"], tool, int(g["force"]), int(g["speed"]),
                       close=(tool == 1),
                       overcut=(opts.overcut_mm if tool == 1 else 0.0))
    elif opts.crease_first:
        emit_group(crease, 0, opts.crease_force, opts.crease_speed, close=False, overcut=0.0)
        emit_group(cuts, 1, opts.cut_force, opts.cut_speed, close=True, overcut=opts.overcut_mm)
    else:
        emit_group(cuts, 1, opts.cut_force, opts.cut_speed, close=True, overcut=opts.overcut_mm)
        emit_group(crease, 0, opts.crease_force, opts.crease_speed, close=False, overcut=0.0)

    lines.append("U0,0;")
    lines.append("@;@;")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- transport
def send_tcp(data, ip, port, timeout=15.0):
    with socket.create_connection((ip, port), timeout=timeout) as s:
        s.sendall(data.encode('ascii'))
        try:
            s.shutdown(socket.SHUT_WR)
        except OSError:
            pass


# ---------------------------------------------------------------- preview
def _render_points(c, close, overcut):
    pts = list(c['pts'])
    if close and pts and _dist(pts[0], pts[-1]) > 1e-9:
        pts.append(pts[0])
    if overcut > 0 and len(pts) >= 2:
        if _dist(pts[0], pts[-1]) < 1e-6:
            ring = pts[:-1]
            pts = list(pts) + _contour_tail(ring, overcut)
    return pts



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


def _parse_color(c):
    """Return ('rgb', r, g, b) or ('cmyk', c, m, y, k), or None."""
    s = str(c).strip().lower()
    if s in ("black", "red", "green", "lime", "yellow"):
        if s == "black": return ("rgb", 0, 0, 0)
        if s == "red": return ("rgb", 255, 0, 0)
        if s in ("green", "lime"): return ("rgb", 0, 255, 0)
        return ("rgb", 255, 255, 0)
    if s.startswith("#"):
        h = s[1:]
        if len(h) in (3, 4):
            h = "".join(ch * 2 for ch in h[:3])
        if len(h) in (6, 8):
            try:
                return ("rgb", int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
            except ValueError:
                return None
        return None
    m = re.match(r"(?:rgb|rgba)\(([^)]*)\)", s)
    if m:
        parts = [x.strip() for x in m.group(1).split(",")[:3]]
        try:
            vals = []
            for x in parts:
                if x.endswith("%"):
                    vals.append(round(float(x[:-1]) * 2.55))
                else:
                    vals.append(round(float(x)))
            if len(vals) == 3:
                return ("rgb", *[max(0, min(255, v)) for v in vals])
        except ValueError:
            return None
        return None
    m = re.match(r"(?:device-)?cmyk\(([^)]*)\)", s)
    if m:
        parts = [x.strip() for x in m.group(1).split(",")[:4]]
        try:
            vals = []
            for x in parts:
                if x.endswith("%"):
                    vals.append(float(x[:-1]) / 100.0)
                else:
                    v = float(x)
                    vals.append(v / 100.0 if v > 1 else v)
            if len(vals) == 4:
                return ("cmyk", *vals)
        except ValueError:
            return None
    return None


def _is_black(c):
    v = _parse_color(c)
    if v is None:
        return False
    if v[0] == "cmyk":
        _, cy, mg, ye, k = v
        return cy <= 0.15 and mg <= 0.15 and ye <= 0.15 and k >= 0.65
    _, r, g, b = v
    return max(r, g, b) <= 45 and max(r, g, b) - min(r, g, b) <= 15


def _is_red(c):
    v = _parse_color(c)
    if v is None:
        return False
    if v[0] == "cmyk":
        _, cy, mg, ye, k = v
        return cy <= 0.25 and mg >= 0.65 and ye >= 0.55 and k <= 0.35
    _, r, g, b = v
    h, sat, val = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    h *= 360.0
    return (h <= 20 or h >= 340) and sat >= 0.5 and val >= 0.25


def _is_green(c):
    v = _parse_color(c)
    if v is None:
        return False
    if v[0] == "cmyk":
        _, cy, mg, ye, k = v
        return cy >= 0.40 and mg <= 0.35 and ye >= 0.40 and k <= 0.45
    _, r, g, b = v
    h, sat, val = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    h *= 360.0
    return 70 <= h <= 165 and sat >= 0.35 and val >= 0.20


def _is_yellow(c):
    v = _parse_color(c)
    if v is None:
        return False
    if v[0] == "cmyk":
        _, cy, mg, ye, k = v
        return cy >= 0.30 and mg >= 0.15 and ye >= 0.45 and k <= 0.35
    _, r, g, b = v
    h, sat, val = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    h *= 360.0
    return 35 <= h <= 75 and sat >= 0.35 and val >= 0.25


def _color_rgb(v):
    if v is None:
        return None
    if v[0] == "rgb":
        return v[1], v[2], v[3]
    _, cy, mg, ye, k = v
    return (round(255 * (1 - cy) * (1 - k)),
            round(255 * (1 - mg) * (1 - k)),
            round(255 * (1 - ye) * (1 - k)))


def _same_color(a, b):
    ra, rb = _color_rgb(_parse_color(a)), _color_rgb(_parse_color(b))
    if not ra or not rb:
        return False
    return all(abs(x - y) <= 8 for x, y in zip(ra, rb))


def _rule_tool(v):
    t = str(v).strip().upper()
    if t in ("P0", "0", "TOOL0"):
        return 0
    if t in ("P1", "1", "TOOL1"):
        return 1
    raise ValueError("color rule tool must be P0 or P1")


def _rule_seq(key, value):
    if value is None:
        return None
    if isinstance(value, str) and value.strip().lower() in ("none", "", "auto"):
        return None
    return float(value)


def color_rules(cfg):
    cf = int(cfg.get("crease_force", 40))
    cs = int(cfg.get("crease_speed", 7))
    cutf = int(cfg.get("cut_force", 55))
    cuts = int(cfg.get("cut_speed", 7))
    rules = {
        "black":  {"tool": 0, "force": cf,  "speed": cs,   "seq": 1},
        "green":  {"tool": 1, "force": 25,  "speed": 7,    "seq": 2},
        "yellow": {"tool": 1, "force": 25,  "speed": 7,    "seq": 3},
        "other":  {"tool": 1, "force": cutf, "speed": cuts, "seq": 4},
        "red":    {"tool": 1, "force": 52,  "speed": 7,    "seq": 5},
    }
    raw = cfg.get("color_rules") or cfg.get("colors") or {}
    if not isinstance(raw, dict):
        raise ValueError("color_rules must be an object")
    for key, val in raw.items():
        if not isinstance(val, dict):
            raise ValueError(f"color rule {key!r} must be an object")
        base = dict(rules.get(key, rules["other"]))
        base.update(val)
        base["tool"] = _rule_tool(base.get("tool", "P1"))
        base["force"] = int(base.get("force", cutf))
        base["speed"] = int(base.get("speed", cuts))
        base["seq"] = _rule_seq(key, base.get("seq", 4))
        rules[key] = base
    for r in rules.values():
        r["tool"] = _rule_tool(r.get("tool", "P1"))
    return rules


def match_color_rule(col, rules):
    col = col or ""
    # Explicit colour rules win over the named/default rules.
    for key, rule in rules.items():
        k = str(key).lower()
        if k in ("black", "green", "yellow", "red", "other"):
            continue
        if _same_color(col, key):
            return key, rule
    if _is_black(col) and "black" in rules:
        return "black", rules["black"]
    if _is_green(col) and "green" in rules:
        return "green", rules["green"]
    if _is_yellow(col) and "yellow" in rules:
        return "yellow", rules["yellow"]
    if _is_red(col) and "red" in rules:
        return "red", rules["red"]
    return "other", rules.get("other", {"tool": 1, "force": 55, "speed": 7, "seq": 4})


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


def load_vba_color_file(cfg, config_path):
    """Merge color_rules.ini written by the TraceDraw VBA settings form."""
    p = Path(config_path).with_name("color_rules.ini")
    if not p.exists():
        return cfg
    rules = {}
    try:
        for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip().lower()
            val = val.strip()
            if key == "use_colors":
                cfg["use_colors"] = val in ("1", "true", "True", "yes")
            elif key == "use_machine_fs":
                cfg["use_machine_fs"] = val in ("1", "true", "True", "yes")
            elif key in ("black", "green", "yellow", "red", "other"):
                a = [x.strip() for x in val.split(",")]
                if len(a) >= 4:
                    rules[key] = {"tool": a[0].upper(), "force": int(float(a[1])),
                                  "speed": int(float(a[2])),
                                  "seq": _rule_seq(key, a[3])}
    except (OSError, ValueError):
        return cfg
    if rules:
        cfg["color_rules"] = rules
    return cfg


def convert(svg_path, out_path, cfg):
    svg = se.SVG.parse(str(svg_path))
    mm = MM_PER_PX
    page_w = float(svg.width) * mm
    page_h = float(svg.height) * mm
    crease, cuts = [], []
    color_paths = []
    use_colors = bool(cfg.get("use_colors", False))
    mark = None

    # Walk the tree so a shape inherits its layer from its group. A CDR
    # box often names every path ("path15") inside a group named "Cut".
    shapes = []

    def collect(node, layer=''):
        if isinstance(node, (se.SVG, se.Group)):
            g = _label(node).lower()
            nxt = g if (g in ('cut', 'mark', 'print') or not layer) else layer
            for child in node:
                collect(child, nxt)
        else:
            shapes.append((node, layer))

    collect(svg)

    for el, layer in shapes:
        own = _label(el).lower()
        is_mark = (
            layer == 'mark'
            or own.startswith('lmark')
            or own.startswith('tmark')
            or own.startswith('arrowmark')
        )
        if is_mark:
            nm = str(getattr(el, 'id', '') or '') + ' ' + own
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
        if layer != 'cut' and own != 'cut':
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
        if use_colors:
            for c in cs:
                c['color'] = col
            color_paths.extend(cs)
        elif _is_black(col):
            crease.extend(cs)
        else:
            for c in cs:
                c['color'] = col
            cuts.extend(cs)

    if use_colors:
        rules = color_rules(cfg)
        for c in color_paths:
            key, rule = match_color_rule(c.get("color"), rules)
            if rule.get("seq") is None:
                continue
            c["_rule"] = rule
            c["_rule_key"] = key
            (cuts if int(rule["tool"]) == 1 else crease).append(c)

    if not crease and not cuts:
        if use_colors:
            raise RuntimeError("no Cut paths found (all colours may have Order=none)")
        raise RuntimeError("no Cut paths found")

    knife = float(cfg.get('knife', 0.30))
    overcut = float(cfg.get('overcut', 1.0))
    knife_mode = str(cfg.get('knife_mode', 'pivot')).lower()
    corner_angle = float(cfg.get('corner_angle', 30.0))
    for c in cuts:
        c['orig_pts'] = list(c['pts'])
        c['tip_pts'] = list(c['pts'])
        c['tip_closed'] = c['closed']
    build_depth(cuts)
    if knife > 0:
        for c in cuts:
            if not c['tip_closed']:
                # Open cuts (slits): lead the axis in and out by b so the
                # tip traverses the full line. No overcut for an open path.
                if knife_mode == 'pivot':
                    c['pts'] = pivot_path(c['tip_pts'], False, knife, corner_angle)
                continue
            if knife_mode == 'pivot':
                pts = pivot_path(c['tip_pts'], c['tip_closed'], knife, corner_angle)
            elif knife_mode == 'ear':
                pts = add_corner_ears(c['tip_pts'], c['tip_closed'], knife, corner_angle)
            elif knife_mode == 'offset':
                d = knife if c['depth'] == 0 else -knife
                pts = offset_polygon(c['tip_pts'], d, 10.0)
            else:
                pts = list(c['tip_pts'])
            c['pts'] = pts
            c['closed'] = True
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            c['bbox'] = (min(xs), min(ys), max(xs), max(ys))
            c['cx'] = sum(xs) / len(xs)
            c['cy'] = sum(ys) / len(ys)
    groups = None
    if use_colors:
        buckets = {}
        for c in crease + cuts:
            r = c["_rule"]
            key = (float(r["seq"]), int(r["tool"]), int(r["force"]), int(r["speed"]))
            buckets.setdefault(key, []).append(c)
        groups = []
        for key in sorted(buckets):
            cs = order_contours(buckets[key], 'all_inner_first')
            groups.append({"tool": key[1], "force": key[2], "speed": key[3],
                           "seq": key[0], "contours": cs})
    else:
        red = [c for c in cuts if _is_red(c.get('color', ''))]
        other = [c for c in cuts if not _is_red(c.get('color', ''))]
        cuts = order_contours(other, 'all_inner_first') + order_contours(red, 'all_inner_first')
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
        use_machine_fs=bool(cfg.get('use_machine_fs', False)),
    )
    text = build_hpgl(crease, cuts, page_w, page_h, opts, mark_box, groups=groups)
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
    cfg = load_vba_color_file(cfg, a.config)
    n = convert(a.svg, a.out, cfg)
    print(f"CameraCut: wrote {n} bytes to {a.out}")


if __name__ == '__main__':
    main()
