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
