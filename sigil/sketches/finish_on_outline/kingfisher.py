"""A kingfisher, drawn: strokes laid over one another and an eye taken out of them. No path here is the edge of the bird."""

import numpy as np

from sigil import Graphics

SIZE = 140, 108


def feather(pen: Graphics, x, y, across, down, bend, width, blunt=0.0):
    """A stroke that leaves its root at a slant, bends by a power and comes to a point, or to a ``blunt`` share of its width."""
    along = np.linspace(0, 1, 24)
    xs, ys = x + across * along, y + down * along ** bend
    way_x, way_y = np.gradient(xs), np.gradient(ys)
    half = 0.5 * width * (np.sin(np.pi * along ** 0.7).clip(0) ** 0.7 * (1 - blunt) + blunt) / np.hypot(way_x, way_y)
    pen.polygon([*zip(xs - way_y * half, ys + way_x * half), *zip((xs + way_y * half)[::-1], (ys - way_x * half)[::-1])])


def kingfisher(opacity: float = 1.0) -> Graphics:
    """The bird on its perch, as opaque as it is said to be."""
    pen = Graphics(*SIZE)
    blue, deep, pale, orange, black = "#1d7fb8", "#0f4f86", "#eef0ea", "#d9702a", "#20222a"
    with pen.layer(opacity=opacity):
        pen.no_stroke()
        pen.fill(black)                         # what it sits on
        feather(pen, 46, 103, 92, -9, 1.2, 7, 0.55)
        pen.fill(deep)                          # the tail, three feathers
        for down in (17, 21, 25):
            feather(pen, 104, 72, 34, down, 1.1, 8, 0.25)
        pen.fill(orange)                        # the breast
        feather(pen, 52, 30, 60, 52, 1.5, 50, 0.1)
        pen.ellipse(72, 62, 27, 31)
        pen.fill(blue)                          # the head and its crest
        pen.ellipse(56, 30, 23, 19)
        for down in (-4, 3, 10):
            feather(pen, 64, 22, 27, down, 1.3, 9)
        pen.fill(black)                         # the bill, longer than the head
        pen.polygon([(40, 21), (40, 32), (1, 37.5)])
        pen.polygon([(41, 30), (43, 39), (4, 39.2)])
        pen.fill(pale)
        pen.ellipse(60, 43, 13, 6)
        for count in range(6):                  # the wing, its longest feather last
            pen.fill(deep if count % 2 else blue)
            feather(pen, 68 + 2 * count, 42 + 2.4 * count, 32 + 5.4 * count, 24 + 4.2 * count, 1.25, 15)
        pen.fill(black)                         # and its feet
        for x in (70, 80):
            feather(pen, x, 88, 1, 14, 1, 4.5, 0.6)
        with pen.layer(blend_mode="destination-out"):
            pen.circle(48, 26, 3.6)
    return pen
