from tlib import *
import tlib

Z = 1
pens.append("c) Pencil-2")


def edit(l, **kw):
    ops.append((l, dict(update=kw)))


def pts(path):
    if type(path) == str:
        v = list(map(float, path.replace(",", " ").split()))
        if not v or len(v) % 2:
            raise ValueError("expected pairs of x y")
        return list(zip(v[::2], v[1::2]))
    return path


def pixels(p):
    return [[round(Z * x, 2), round(Z * y, 2)] for x, y in p]


def paths(s):
    return s.split("|") if isinstance(s, str) else [s]


def ink(c, w, s, o=0.96, t=[0.06, 0.9, 1, 0.64, 0.045], k=7):
    for path in paths(s):
        b(c, Z * w, pixels(pts(path)), o, t, k)


def wash(c, w, s, o=0.5, t=[0.18, 0.79, 1, 0.75, 0.12]):
    ink(c, w, s, o, t, 3)


def air(c, w, s, o=0.36, t=False):
    ink(c, w, s, o, t, 8)


def fill(c, s, g=3, curve=True):
    for p in paths(s):
        q = pixels(pts(p))
        f(c, smooth(q + [q[0]]) if curve else q, g)


def lock(l, v=True):
    if v and (l != tlib.L or not any(label == l and "update" not in cmd for label, cmd in ops)):
        raise ValueError(f"Lock the current painted layer {tlib.L!r}, got {l!r}")
    edit(l, alpha_locked=v)


def dot(c, x, y, r):
    d(c, x * Z, y * Z, r * Z)


# Variable-width strand. Each knot defines x, y and diameter.
def flow(s):
    m = list(map(float, s.replace(",", " ").split()))
    assert len(m) % 3 == 0
    kn = [m[j : j + 3] for j in range(0, len(m), 3)]
    out = []
    for i, (a, e) in enumerate(zip(kn, kn[1:])):
        u = kn[max(0, i - 1)]
        v = kn[min(i + 2, len(kn) - 1)]
        steps = max(5, math.ceil(math.dist(a[:2], e[:2]) / 3))
        for j in range(steps):
            r = j / steps
            z = 1 - r
            out.append(
                [
                    b * z * z * (1 + 2 * r)
                    + h * r * r * (1 + 2 * z)
                    + 0.45 * r * z * (z * (h - p) - r * (q - b))
                    for p, b, h, q in zip(u, a, e, v)
                ]
            )
    return out + [kn[-1]]


def shift(curve, off, fac=1, start=0, end=1):
    out = []
    for i, (x, y, w) in enumerate(curve):
        a = curve[max(0, i - 1)]
        e = curve[min(len(curve) - 1, i + 1)]
        dx = e[0] - a[0]
        dy = e[1] - a[1]
        dist = max(0.01, math.hypot(dx, dy))
        t = i / (len(curve) - 1)
        if start <= t <= end:
            delta = w * (off(t) if callable(off) else off)
            out.append((x - dy * delta / dist, y + dx * delta / dist, max(0.3, w * fac)))
    return out


def band(c, q, o=1, k=0):
    w = max(p[2] for p in q)
    ops.append(
        (
            __import__("tlib").L,
            dict(
                preset_name=pens[k],
                coord_space="document",
                dispatch_mode="engine_stroke",
                size=w * Z,
                opacity=o,
                color="#" + c,
                points=[
                    dict(x=x, y=y, pressure=round(r[2] / w, 4), dt_ms=6)
                    for (x, y), r in zip(pixels([p[:2] for p in q]), q)
                ],
            ),
        )
    )


def trace(q, c, offset, width, alpha=0.9, start=0, end=1, k=7, t=[0.045, 0.88, 0.93, 0.51, 0.01]):
    seq = shift(q, offset, 1, start, end)
    raw(c, width * Z, pixels([p[:2] for p in seq]), alpha, t, k)


def lockstrip(s, base="38303a", shade="191720", shine="625560", edge="19151f", sun=1, fine=4):
    q = flow(s)
    band(edge, [(x, y, w + 2) for x, y, w in q])
    band(base, q)
    band(shade, shift(q, -0.25 * sun, 0.43), 0.68)
    band(shine, shift(q, 0.24 * sun, 0.32), 0.5, 3)
    for j in range(fine):
        start = random.uniform(0.01, 0.25)
        end = random.uniform(0.64, 0.99)
        off = random.uniform(-0.44, 0.44)
        dr = random.uniform(-0.06, 0.06)
        trace(
            q,
            random.choice([shine, shade, edge]),
            lambda t: off + dr * math.sin(t * 5),
            random.uniform(0.75, 2.35),
            random.uniform(0.42, 0.83),
            start,
            end,
        )
    return q

def _hair_path(q):
    q = [tuple(map(float, p)) for p in q]
    if len(q) < 2 or any(len(p) != 3 or p[2] <= 0 or not all(map(math.isfinite, p)) for p in q):
        raise ValueError("positive diameters and finite xy required")
    dist = [0.]
    for a, b in zip(q, q[1:]):
        dist.append(dist[-1] + math.dist(a[:2], b[:2]))
    if dist[-1] <= 0:
        raise ValueError("no length")
    return q, [d / dist[-1] for d in dist]


def hair_mass(q, color, rim=None, edge=0.0):
    """Plain mass without automatic strands. Edge is a single-side width in study units."""
    q, _ = _hair_path(q)
    if not math.isfinite(edge) or edge < 0:
        raise ValueError("invalid rim")
    if rim and edge:
        band(rim, [(x, y, w + 2 * min(edge, .25 * w)) for x, y, w in q])
    band(color, q)
    return q


def hair_plane(q, color, start, end, side0, side1, width, opacity=1., brush=0, taper=.15):
    """Paint a user-chosen interval. Offsets and width are fractions of local diameter.
    Position by arclength, interpolate between the chosen sides and ease the ends.
    For close turns work alpha-locked on the active mass; this is not a clipping mask.
    """
    q, dist = _hair_path(q)
    if not (0 <= start < end <= 1 and 0 < width <= 1 and 0 < taper <= .5
            and 0 < opacity <= 1 and 0 <= brush < len(pens)
            and max(abs(side0), abs(side1)) + width / 2 <= .500001):
        raise ValueError("invalid interval, material, or plane outside mass")
    seq = []
    for i, ((x, y, w), t) in enumerate(zip(q, dist)):
        if not start <= t <= end:
            continue
        a, b = q[max(0, i - 1)], q[min(len(q) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        u = (t - start) / (end - start)
        off = side0 + (side1 - side0) * u * u * (3 - 2 * u)
        d = off * w / max(1e-9, math.hypot(dx, dy))
        seq.append((x - dy * d, y + dx * d, w * width, u))
    if len(seq) < 3:
        raise ValueError("add intermediate knots or choose a longer interval")
    lo, hi = seq[0][3], seq[-1][3]
    if hi <= lo:
        raise ValueError("zero length section")
    out = [(x, y, w * max(.015, min(1., (u-lo)/taper, (hi-u)/taper))) for x,y,w,u in seq]
    band(color, out, opacity, brush)
    return out


def curves(path, step=2.0, tension=0.432, close=False):
    """Catmull-Rom spline over 2D (x, y) or 3D (x, y, width) knots.
    In string paths, place '!' immediately after a knot to mark a crisp sharp corner."""
    if isinstance(path, str):
        tokens = path.replace(",", " ").replace("!", " ! ").split()
        raw_vals, corners = [], set()
        # Detect 2D vs 3D from tokens without '!'
        nums = [t for t in tokens if t != "!"]
        if len(nums) < 4:
            raise ValueError("Need at least 2 knots")
        dim = 3 if (len(nums) % 3 == 0 and len(nums) % 2 != 0) else 2
        pts_list = []
        i = 0
        while i < len(tokens):
            if tokens[i] == "!":
                if not pts_list:
                    raise ValueError("Corner marker '!' must follow a knot")
                corners.add(len(pts_list) - 1)
                i += 1
                continue
            if i + dim > len(tokens):
                raise ValueError(f"Expected {dim}-tuple knot coordinates")
            pts_list.append(tuple(float(tokens[i + j]) for j in range(dim)))
            i += dim
        p = pts_list
    else:
        p = [tuple(map(float, pt)) for pt in path]
        corners = set()
    if len(p) < 2 or step <= 0:
        raise ValueError("Need at least 2 knots and positive step")
    if close and p[0] != p[-1]:
        p = p + [p[0]]
    q = []
    n = len(p)
    for i in range(n - 1):
        b_pt, c_pt = p[i], p[i + 1]
        a_pt = p[i - 1] if i else (p[-2] if close else b_pt)
        d_pt = p[i + 2] if i < n - 2 else (p[1] if close else c_pt)
        l1 = math.dist(b_pt[:2], c_pt[:2])
        l0 = math.dist(a_pt[:2], b_pt[:2])
        l2 = math.dist(c_pt[:2], d_pt[:2])
        m = max(3, math.ceil(l1 / step))
        fa = 0.0 if i in corners else min(1.32, 2.0 * l1 / max(0.01, l0 + l1)) * tension
        fd = (
            0.0
            if (i + 1 in corners or (close and i + 1 == n - 1 and 0 in corners))
            else min(1.32, 2.0 * l1 / max(0.01, l1 + l2)) * tension
        )
        for j in range(m):
            t = j / m
            z = 1.0 - t
            q.append(
                tuple(
                    y * z * z * (1.0 + 2.0 * t)
                    + u * t * t * (1.0 + 2.0 * z)
                    + z * t * (z * fa * (u - x) - t * fd * (v - y))
                    for x, y, u, v in zip(a_pt, b_pt, c_pt, d_pt)
                )
            )
    return q + [p[-1]]


def _knots3(path):
    """Parse 'x y w [!] ...' triples (preserving sharp '!' corners) into a 3D spline."""
    tokens = path.replace(",", " ").replace("!", " ! ").split()
    pts_list, corners = [], set()
    i = 0
    while i < len(tokens):
        if tokens[i] == "!":
            if not pts_list:
                raise ValueError("Corner marker '!' must follow a knot")
            corners.add(len(pts_list) - 1)
            i += 1
            continue
        if i + 3 > len(tokens):
            raise ValueError("Expected x y width triples")
        pts_list.append((float(tokens[i]), float(tokens[i + 1]), float(tokens[i + 2])))
        i += 3
    if len(pts_list) < 2:
        raise ValueError("Need at least 2 (x, y, width) knots")
    # Run corner-aware interpolation directly on 3D tuples
    q, n = [], len(pts_list)
    for idx in range(n - 1):
        b_pt, c_pt = pts_list[idx], pts_list[idx + 1]
        a_pt = pts_list[idx - 1] if idx else b_pt
        d_pt = pts_list[idx + 2] if idx < n - 2 else c_pt
        l1 = math.dist(b_pt[:2], c_pt[:2])
        l0 = math.dist(a_pt[:2], b_pt[:2])
        l2 = math.dist(c_pt[:2], d_pt[:2])
        m = max(3, math.ceil(l1 / 1.55))
        fa = 0.0 if idx in corners else min(1.32, 2.0 * l1 / max(0.01, l0 + l1)) * 0.456
        fd = 0.0 if (idx + 1) in corners else min(1.32, 2.0 * l1 / max(0.01, l1 + l2)) * 0.456
        for j in range(m):
            t = j / m
            z = 1.0 - t
            x = b_pt[0]*z*z*(1+2*t) + c_pt[0]*t*t*(1+2*z) + z*t*(z*fa*(c_pt[0]-a_pt[0]) - t*fd*(d_pt[0]-b_pt[0]))
            y = b_pt[1]*z*z*(1+2*t) + c_pt[1]*t*t*(1+2*z) + z*t*(z*fa*(c_pt[1]-a_pt[1]) - t*fd*(d_pt[1]-b_pt[1]))
            w = b_pt[2]*z*z*(1+2*t) + c_pt[2]*t*t*(1+2*z) + z*t*(z*fa*(c_pt[2]-a_pt[2]) - t*fd*(d_pt[2]-b_pt[2]))
            q.append((x, y, max(0.04, w)))
    q.append((pts_list[-1][0], pts_list[-1][1], max(0.04, pts_list[-1][2])))
    return q


def tip(color, path, opacity=0.98, brush=0):
    """Variable-width hand-authored brush band from 'x y width' triples ('|' separates strokes)."""
    for seg in paths(path):
        if isinstance(seg, str):
            if not seg.strip():
                continue
            q = _knots3(seg)
        else:
            q = [(x, y, max(0.04, w)) for x, y, w in curves(seg, 1.55, 0.456)]
        band(color, q, opacity, brush)


def veil(color, path, opacity=0.40):
    """Variable-width bristles glaze band (f) Bristles-4 Glaze)."""
    tip(color, path, opacity, 3)


def bloom(color, path, opacity=0.33):
    """Variable-width soft airbrush veil (b) Airbrush Soft)."""
    tip(color, path, opacity, 8)


def mass(color, path, gap=2.1):
    """Closed silhouette fill supporting smooth curves and '!' sharp corners."""
    for seg in paths(path):
        if isinstance(seg, str) and not seg.strip():
            continue
        q = curves(seg, 2.15, 0.455, close=True)
        f(color, pixels(q[:-1]), gap)
