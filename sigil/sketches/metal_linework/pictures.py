"""Things photographed side by side, and what is read from the pixels of the picture."""

from collections.abc import Sequence
from math import cos, radians, sin
from typing import NamedTuple

import numpy as np

from sigil import Session, io, sketch
from sigil.elements import box, image
from sigil.world import camera, group

from metal_linework.light import EXPOSURE, felt, lit

LOW = 1.6                                       # how far the felt lies below the ground the lines are on
HELD = 14                                       # how far the light has swung in every small picture, which is still


class Shot(NamedTuple):
    """A row of cells in one picture: how large a cell is on the page, how many millimetres it is across and from how high it is seen."""
    count: int
    wide: float
    high: float
    across: float
    up: float = 40
    over: float = 0                             # how high above the ground the middle of the picture is
    away: float = 1600                          # far, so that every cell is seen from one side

    def camera(self):
        up, fov = radians(self.up), 2 * np.arctan(self.high / self.wide * self.across / 2 / self.away)
        return camera((0, self.over + self.away * sin(up), self.away * cos(up)), (0, self.over, 0),
                      up=(0, 0, -1) if self.up > 80 else (0, 1, 0), fov=float(fov), near=self.away - 80, far=self.away + 160)

    def spot(self, points) -> np.ndarray:
        """Where in its cell each point of the middle one is seen, in the units of the page."""
        x, y, z = np.asarray(points, float).T
        y, up = y - self.over, radians(self.up)
        larger = self.wide / self.across / (1 - (y * sin(up) + z * cos(up)) / self.away)
        return np.stack([self.wide / 2 + larger * x, self.high / 2 - larger * (y * cos(up) - z * sin(up))], 1)

    def taken(self, cells: Sequence, **said) -> list[np.ndarray]:
        """The pixels of each cell, its things about the middle of it."""
        apart = round(1.4 * self.wide)          # cells stand further apart than they are wide, so none has its neighbour in it

        @sketch(size=(apart * self.count, self.high))
        def row():
            stood = (group(*things, position=((at - (self.count - 1) / 2) * self.across * apart / self.wide, 0, 0))
                     for at, things in enumerate(cells))
            return box(lit(*stood, felt(LOW, 700), self.camera(), width=apart * self.count, height=self.high,
                           **{"turn": radians(HELD), "exposure": 0.86 * EXPOSURE} | said))

        picture = Session(row).frame(0).draw("device", pixel_ratio=2).image()
        pixels = np.frombuffer(picture.rgba8(), np.uint8).reshape(picture.height, picture.width, 4)
        edge = apart - self.wide
        return [cell[:, edge:edge + 2 * self.wide] for cell in np.split(pixels, self.count, axis=1)]


def shown(pixels: np.ndarray):
    return image(io.image(pixels.copy()), width="100%")


def light(colors: np.ndarray) -> np.ndarray:
    """How much light colours are, as a part of white."""
    return (colors[..., :3] / 255.0) ** 2.2 @ (0.2126, 0.7152, 0.0722)


def read_at(pixels: np.ndarray, spots: np.ndarray) -> np.ndarray:
    """The colour at each spot of a cell, a mean of the nine pixels about it."""
    x, y = (2 * spots).astype(int).T
    seen = (x > 1) & (y > 1) & (x < pixels.shape[1] - 2) & (y < pixels.shape[0] - 2)
    x, y = x[seen], y[seen]
    return sum(pixels[y + down, x + across, :3].astype(float) for down in (-1, 0, 1) for across in (-1, 0, 1)) / 9
