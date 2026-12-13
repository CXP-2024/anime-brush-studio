"""Brush paths in study coordinates, with optional reflection around a local axis."""

import math
import brushes as pen


class Study:
    def __init__(self, left=0, top=0):
        self.left, self.top = left, top
        self.axis = None

    def xy(self, x, y):
        return ((x if self.axis is None else 2 * self.axis - x) - self.left, y - self.top)

    def points(self, path):
        return [self.xy(*p) for p in pen.pts(path)]

    def line(self, color, width, path, opacity=0.96, pressure=None, brush=7):
        if pressure is None:
            pressure = [0.05, 0.87, 1, 0.66, 0.04]
        for part in pen.paths(path):
            pen.ink(color, width, self.points(part), opacity, pressure, brush)

    def glow(self, color, width, path, opacity=0.45):
        self.line(color, width, path, opacity, False, 8)

    def shape(self, color, path, edge=None, width=0.85, gap=1.35, curve=True):
        for part in pen.paths(path):
            p = self.points(part)
            if len(p) < 3 or gap <= 0:
                raise ValueError("Need a polygon and positive spacing")
            pen.fill(color, p, gap, curve)
            if edge:
                if curve:
                    pen.ink(edge, width, p + [p[0]], 0.98, False, 0)
                else:
                    pen.raw(edge, width * pen.Z, pen.pixels(p + [p[0]]))

    def oval(self, color, x, y, rx, ry):
        if min(rx, ry) <= 0:
            raise ValueError("Positive radii required")
        self.shape(
            color,
            [
                (x + rx * math.cos(n * math.pi / 8), y + ry * math.sin(n * math.pi / 8))
                for n in range(16)
            ],
            gap=min(1.25, min(rx, ry) * pen.Z / 3),
        )

    def dot(self, color, x, y, r):
        pen.dot(color, *self.xy(x, y), r)

    def strand(self, path, color, shade, light, rim, sun=1, fine=3):
        knots = [float(x) for x in path.replace(",", " ").split()]
        if len(knots) < 6 or len(knots) % 3:
            raise ValueError("Expected x y diameter triples")
        data = []
        for i in range(0, len(knots), 3):
            data.extend((*self.xy(*knots[i : i + 2]), knots[i + 2]))
        return pen.lockstrip(" ".join(map(str, data)), color, shade, light, rim, sun, fine)
