"""The picture that the three lanterns show."""

from math import pi, radians

import numpy as np

from sigil import Gradient, Graphics, shapes


def bow() -> Graphics:
    """A bow of tartan ribbon on a pale ground: two ends, four loops and a knot, each a length of one ribbon seen from the front."""
    pen = Graphics(1024, 1024)
    pen.clear("#dcd6ca")

    def ribbon(shape, long, wide, folded):
        """A length of ribbon from the knot out, in the shape it is folded to, dark where it goes into the knot and pale over its bend."""
        with pen.layer(clip=shape):
            pen.no_stroke()
            pen.fill("#b91f2b")
            pen.rect(0, -wide, long, 2 * wide)
            for at in range(-1, round(long / (1.5 * wide)) + 1):
                for middle, color, thick in ((0.32, "#17613d", 0.4), (0.62, "#1b3a8c", 0.16), (0.86, "#f5d438", 0.05)):
                    pen.fill(color + "b0")
                    pen.rect(1.5 * wide * (at + middle - thick / 2), -wide, 1.5 * wide * thick, 2 * wide)
            for middle, color, thick in ((-0.5, "#17613d", 0.42), (0.5, "#17613d", 0.42), (0, "#1b3a8c", 0.24),
                                         (-0.14, "#f5d438", 0.06), (0.14, "#f5d438", 0.06)):
                pen.fill(color + "c0")
                pen.rect(0, wide * (middle - thick / 2), long, wide * thick)
            if folded:
                pen.fill(Gradient.linear(0, 0, long, 0, [("#0a0810d0", 0), ("#0a081000", 0.42), ("#fffaf000", 0.6), ("#fffaf070", 0.82),
                                                         ("#0a081060", 1)]))
                pen.rect(0, -wide, long, 2 * wide)
        pen.no_fill()
        pen.stroke("#17101a")
        pen.stroke_width(7)
        pen.path(shape)

    def laid(angle, long, wide, end=False):
        along = np.linspace(0, 1, 40)
        half = wide * (0.22 + 0.78 * np.sin(0.5 * pi * along.clip(0, 0.75) / 0.75)) * (1 - ((along - 0.75).clip(0) / 0.25) ** 3 * 0.75)
        tail = [(0, -0.3 * wide), (long, -wide), (0.86 * long, 0), (long, wide), (0, 0.3 * wide)]
        with pen.state():
            pen.translate(512, 440)
            pen.rotate(radians(angle))
            ribbon(shapes.polygon(tail if end else [*zip(long * along, half), *zip(long * along[::-1], -half[::-1])]), long, wide, not end)

    for angle in (62, 118):
        laid(angle, 520, 105, end=True)
    for angle, long, wide in ((-38, 400, 120), (-142, 400, 120), (4, 470, 150), (176, 470, 150)):
        laid(angle, long, wide)
    with pen.state():
        pen.translate(512, 360)
        pen.rotate(pi / 2)
        ribbon(shapes.xywh(0, -72, 160, 144, corner_radius=34), 160, 100, False)
    return pen
