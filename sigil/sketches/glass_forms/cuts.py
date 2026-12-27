"""A cut through a body, with the way that light takes there."""

from collections.abc import Callable
from typing import NamedTuple

import numpy as np

from sigil import Graphics, Image, Path, kit
from sigil.elements import canvas

from .light import AIR, WATER, Cell, follow, within
from .seen import pixels

INK, PALE, RED = kit.PALETTE.figure, kit.PALETTE.background, kit.PALETTE.warm


class Cut(NamedTuple):
    """A drawing of what is on one level through a body, and lines of light in it. Across is across, and up is up."""

    left: float
    right: float
    foot: float
    top: float
    level: float = 0
    upright: bool = False                       # cut from the top to the foot, not flat

    def point(self, across, up) -> np.ndarray:
        level = np.full_like(np.asarray(across, float), self.level)
        return np.stack([across, up, level] if self.upright else [across, level, up], -1)

    def flat(self, points) -> np.ndarray:
        return np.asarray(points)[..., [0, 1 if self.upright else 2]]

    def section(self, cells: list[Cell], dots: int = 260) -> Image:
        """The body itself, glass darker than what is in it."""
        high = round(dots * (self.top - self.foot) / (self.right - self.left))
        across, up = np.meshgrid(np.linspace(self.left, self.right, dots), np.linspace(self.top, self.foot, high))
        what = np.zeros(across.size, int)
        for at, cell in enumerate(cells):
            what[within(self.point(across.ravel(), up.ravel()), [cell]) > 0] = at + 1
        tints = np.array([(244, 242, 237)] + [(244, 242, 237) if cell.stuff == AIR else (207, 222, 230) if cell.stuff == WATER else
                                              (197, 202, 204) for cell in cells]) / 255
        return pixels(tints[what].reshape(high, dots, 3))

    def draw(self, pen: Graphics, cells: list[Cell]):
        """The body, with the pen left so that a unit of it is a unit of the scene."""
        pen.image(self.section(cells, round(2 * pen.width)), 0, 0, pen.width, pen.height)
        size = pen.width / (self.right - self.left)
        pen.translate(-self.left * size, self.top * size)
        pen.scale(size, -size)
        pen.no_fill()
        pen.stroke_width(0.9 / size)

    def light(self, pen: Graphics, cells: list[Cell], across, up, way, ends: float, color=INK, bluer: float = 0, marked: bool = False):
        """Rays that start on a line and go one way, each to where it leaves the drawing or comes to ``ends``."""
        size = pen.width / (self.right - self.left)
        across, up = np.broadcast_arrays(np.asarray(across, float), np.asarray(up, float))
        start, ways = self.point(across, up), np.tile(self.point(way[0], way[1]) - self.point(0, 0), (len(across), 1))
        found = follow(start, ways, cells, bluer)
        last, going = self.flat(found.corners[-1]), self.flat(found.way)
        falls = np.where(going[:, 1] < -1e-3, (ends - last[:, 1]) / np.minimum(going[:, 1], -1e-3), 6)
        stops = last + going * np.where(found.ended, 0, np.maximum(falls, 0))[:, None]
        pen.stroke(color)
        for path in np.stack([*map(self.flat, found.corners), stops], 1):
            pen.polygon(path, closed=False)
        if marked:
            pen.no_stroke()
            pen.fill(RED)
            for (x, y), fell in zip(stops, falls):
                if 0 < fell < 6 and self.left < x < self.right:
                    pen.circle(x, y, 2.2 / size)
            pen.no_fill()
        return found, stops


def cutting(cut: Cut, draw: Callable, wide: float):
    """A canvas in the measure of a cut."""
    high = wide * (cut.top - cut.foot) / (cut.right - cut.left)

    def inside(pen):
        with pen.layer(clip=Path.rect(0, 0, wide, high)):
            draw(pen, cut)
    return canvas(inside, width=wide, height=high)


def ground(pen: Graphics, cut: Cut, up: float, color=INK, left=None, right=None):
    size = pen.width / (cut.right - cut.left)
    pen.stroke(color)
    pen.stroke_width(2.4 / size)
    pen.line(cut.left if left is None else left, up, cut.right if right is None else right, up)
    pen.stroke_width(0.9 / size)
