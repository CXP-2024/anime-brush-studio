import json, sys, math, random, collections

random = random.Random(32)
ops = []
L = "01 Light"

basic = "b) Basic-5 Size"
pens = [
    basic,
    "e) Marker Chisel Smooth",
    "f) Bristles-2 Flat Rough",
    "f) Bristles-4 Glaze",
    "h) Chalk Grainy",
    "g) Dry Bristles Eroded",
    "j) WaterC Basic Round-Grain",
    "d) Ink-3 Gpen",
    "b) Airbrush Soft",
    "f) Bristles-3 Large Smooth",
    "b) Basic-5 Size Opacity",
]


def layer(name):
    global L
    L = name


def parse(s):
    return (
        [
            [int(i[:-3]), int(i[-3:])] if ":" not in i else list(map(float, i.split(":")))
            for i in s.split()
        ]
        if isinstance(s, str)
        else s
    )


def smooth(p):
    q = []
    for i, (u, v) in enumerate(zip(p, p[1:])):
        a = p[max(0, i - 1)]
        d = p[min(len(p) - 1, i + 2)]
        n = max(3, math.ceil(math.dist(u, v) / 4))
        for j in range(n):
            r = j / n
            z = 1 - r
            q.append(
                [
                    round(
                        b * z * z * (1 + 2 * r)
                        + e * r * r * (1 + 2 * z)
                        + 0.43 * r * z * (z * (e - x) - r * (y - b)),
                        2,
                    )
                    for x, b, e, y in zip(a, u, v, d)
                ]
            )
    return q + [p[-1]]


def raw(c, w, q, o=1, t=None, k=0):
    if len(q) < 2:
        raise ValueError("stroke needs two points")

    def pr(i):
        z = i / (len(q) - 1)
        if isinstance(t, list):
            m = z * (len(t) - 1)
            j = int(m)
            return (1 - m + j) * t[j] + (m - j) * t[min(j + 1, len(t) - 1)]
        return 0.05 + 0.95 * abs(math.sin(math.pi * z)) ** 0.64 if t else 1

    ops.append(
        (
            L,
            dict(
                preset_name=pens[k],
                coord_space="document",
                dispatch_mode="engine_stroke",
                size=w,
                opacity=o,
                color="#" + c,
                points=[
                    dict(x=x, y=y, pressure=round(pr(i), 3), dt_ms=4) for i, (x, y) in enumerate(q)
                ],
            ),
        )
    )


def b(c, w, s, o=1, t=True, k=0):
    for p in s.split("|") if isinstance(s, str) else [s]:
        raw(c, w, smooth(parse(p)), o, t, k)


def d(c, x, y, r):
    raw(c, 2 * r, [[x, y], [x + 0.7, y]])


def a(c, w, s, o):
    b(c, w, s, o, False, 8)


def f(c, s, gap=3):
    for path in s.split("|") if isinstance(s, str) else [s]:
        p = parse(path)
        y0 = min(y for x, y in p)
        y1 = max(y for x, y in p)
        q = []
        active = []
        width = max(2.65, gap * 2.28)
        for i in range(1, math.ceil((y1 - y0) / gap)):
            y = y0 + i * gap
            xs = sorted(
                x + (y - v) * (z - x) / (u - v)
                for (x, v), (z, u) in zip(p, p[1:] + p[:1])
                if min(v, u) <= y < max(v, u)
            )
            after = []
            for x, z in zip(xs[::2], xs[1::2]):
                if z - x < gap:
                    continue
                q = min(active, key=lambda a: min(abs(a[-1][0] - x), abs(a[-1][0] - z)), default=[])
                if q and (
                    min(abs(q[-1][0] - x), abs(q[-1][0] - z)) > gap * 7
                    or q[-1][0] < x - gap * 7
                    or q[-1][0] > z + gap * 7
                    or len(q) > 180
                ):
                    q = []
                if q:
                    active.remove(q)
                q.extend(
                    [[x, y], [z, y]]
                    if not q or abs(q[-1][0] - x) < abs(q[-1][0] - z)
                    else [[z, y], [x, y]]
                )
                after.append(q)
            for q in active:
                raw(c, width, q)
            active = after
        for q in active:
            raw(c, width, q)
        raw(c, gap * 1.65, p + [p[0]])
