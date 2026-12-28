"""The names on the chart: how one is made up, the line it stands on, and what room there is for it.

Nothing in the library knows what of a page is taken, so the room is kept here: a mask over the chart that each thing takes its
part of in turn, and that whatever comes later is asked against.
"""

from collections.abc import Iterable
from dataclasses import dataclass, field
from math import cos, pi, sin, tau

import numpy as np

from sigil import Graphics, Path, motion, text
from sigil.text import TextLayout

from .field import HEIGHT, WIDTH
from .pen import ENGRAVED, filled, stroked
from .sea import sea
from .survey import FRAME

OPENINGS = "B Br D F G Gr H K L M N R S St T Tr V W".split()
MIDDLES = "a a e i o o u".split()
CLOSINGS = "l ld ll lm n nd nn r rn rr rth st tt th v".split()
ENDINGS = {"island": "ey ay sey holm".split(), "place": "en er ock ow ick an in".split()}

SEED = "compass"                                # which names there are

Box = tuple[float, float, float, float, float]              # the middle, how wide, how high, and how it is turned


def made_up(at: tuple[float, float], kind: str = "place") -> str:
    """A name out of four parts, each of them the one that chance gives this place: the same place has the same name always."""
    address = round(at[0]), round(at[1])
    parts = (("opening", OPENINGS), ("middle", MIDDLES), ("closing", CLOSINGS), (kind, ENDINGS[kind]))
    return "".join(motion.random_item(address, items, seed=f"{SEED} {part}") for part, items in parts)


@dataclass(frozen=True)
class Figure:
    """A short figure that lies along something: its middle, how it is turned, and how large it is."""

    said: str
    at: tuple[float, float]
    turned: float
    size: float = 7.0

    @property
    def box(self) -> Box:
        return (*self.at, 0.46 * self.size * len(self.said) + 3, self.size + 0.5, self.turned)


class Room:
    """What of the chart is taken, in cells of two units, and what is land."""

    CELL = 2.0

    def __init__(self) -> None:
        columns, rows = int(WIDTH / self.CELL), int(HEIGHT / self.CELL)
        x, y = np.meshgrid((np.arange(columns) + 0.5) * self.CELL, (np.arange(rows) + 0.5) * self.CELL)
        self.taken = (x < FRAME + 3) | (x > WIDTH - FRAME - 3) | (y < FRAME + 3) | (y > HEIGHT - FRAME - 3)
        self.height = sea().grid.at(sea().height, np.stack([x, y], axis=-1))
        self.refused = 0

    def under(self, boxes: list[Box]) -> tuple[np.ndarray, np.ndarray]:
        """The rows and the columns of the cells that some boxes lie over."""
        found = []
        for x, y, wide, high, turned in boxes:
            across, down = (each.ravel() for each in np.meshgrid(np.linspace(-wide / 2, wide / 2, max(2, int(wide / 1.5) + 2)), np.linspace(-high / 2, high / 2, max(2, int(high / 1.5) + 2))))
            found.append(np.column_stack([y + across * sin(turned) + down * cos(turned), x + across * cos(turned) - down * sin(turned)]))
        cells = np.clip((np.concatenate(found) / self.CELL).astype(int), 0, (self.taken.shape[0] - 1, self.taken.shape[1] - 1))
        return cells[:, 0], cells[:, 1]

    def is_free(self, boxes: list[Box], low: float = -np.inf, high: float = np.inf) -> bool:
        """Whether nothing lies there yet, and the ground is between two heights all over it."""
        cells = self.under(boxes)
        return not self.taken[cells].any() and bool((self.height[cells] >= low).all() and (self.height[cells] <= high).all())

    def take(self, boxes: list[Box]) -> None:
        if boxes:
            self.taken[self.under(boxes)] = True

    def first(self, figures: Iterable[Figure], low: float = -np.inf, top: float = np.inf) -> Figure | None:
        """The first of some places for a figure that is free, and taken."""
        for figure in figures:
            if self.is_free([figure.box], low, top):
                self.take([figure.box])
                return figure
        return None

    def beside(self, at: tuple[float, float], wide: float, high: float, nearest: float, low: float = -np.inf, top: float = np.inf, farthest: float = 26.0) -> Box | None:
        """The free place for a label that is nearest to something, tried to the right of it first and then round it, and taken."""
        for reach in np.arange(nearest, farthest, 3.0):
            for turn in (0, 0.5, 0.125, 0.875, 0.375, 0.625, 0.25, 0.75):
                x = at[0] + cos(tau * turn) * (reach + wide / 2)
                y = at[1] + sin(tau * turn) * (reach + high / 2)
                box = (x, y, wide, high, 0.0)
                if self.is_free([box], low, top):
                    self.take([box])
                    return box
        self.refused += 1
        return None


def readable(turn: float) -> float:
    """A turn as it is, or half round where words would stand on their heads."""
    return (turn + pi / 2) % pi - pi / 2


@dataclass(frozen=True)
class Name:
    """A name on a line of its own: the outline of its letters where they stand, and the boxes they fill."""

    said: str
    outline: Path
    boxes: list[Box] = field(repr=False)
    is_water: bool
    size: float
    gaps: list[Box] = field(default_factory=list, repr=False)       # the room between its words


def set_in(said: str, size: float, is_water: bool = False, spacing: float = 0.0, weight: int = 400) -> TextLayout:
    """Words in the letter of the chart: what is water slopes, and what is land stands upright."""
    return text.layout(said, font_family=ENGRAVED, font_size=size, font_style="italic" if is_water else "normal", letter_spacing=spacing, font_weight=weight)


def named(said: str, line: np.ndarray, size: float, is_water: bool = False, spacing: float = 0.0, weight: int = 400, shift: float = 0.0, at: float = 0.5) -> Name | None:
    """A name with its middle at a share of a line, or nothing where the line has no room for all of it.

    Letters that would lie past the end of a line are left out of it without a word, so the room is measured before.
    """
    layout = set_in(said, size, is_water, spacing, weight)
    line = np.asarray(line, dtype=float)
    path = Path.polygon(line, closed=False)
    long, wide = path.length(), layout.width - spacing
    if wide > 2 * long * min(at, 1 - at):
        return None
    outline, boxes, gaps = Path(), [], []
    for placed in layout.on_path(path, f"{100 * at}%", text_anchor="middle", baseline_shift=shift):
        shape = layout.outline(placed)
        if not shape.length():                  # a space has nothing in its outline
            x, y = placed.transform.apply(0.14 * size, -0.3 * size)
            gaps.append((x, y, 0.3 * size, 0.9 * size, 0.0))
            continue
        shape = shape.transformed(placed.transform)
        outline.extend(shape)
        x, y, across, down = shape.bounds()
        boxes.append((x + across / 2, y + down / 2, across + 2.5, down + 2.5, 0.0))
    return Name(said, outline, boxes, is_water, size, gaps if spacing < 3 else [])


def level(said: str, at: tuple[float, float], size: float, turned: float = 0.0, **style) -> Name:
    """A name on a straight line, by its middle."""
    wide = set_in(said, size, style.get("is_water", False), style.get("spacing", 0.0), style.get("weight", 400)).width / 2 + 6
    way = np.array([cos(turned), sin(turned)])
    middle = np.array(at) + size * 0.33 * np.array([-way[1], way[0]])
    return named(said, np.array([middle - wide * way, middle + wide * way]), size, **style)


def halo(pen: Graphics, names: list[Name], wide: float = 4.0) -> None:
    """The letters and a little round them, for a layer that is to be cut by them."""
    for name in names:
        stroked(pen, "black", wide)
        pen.path(name.outline)
        filled(pen, "black")
        pen.path(name.outline)
        for x, y, across, down, _ in name.gaps:
            pen.rect(x - across / 2, y - down / 2, across, down)


def lettered_in(pen: Graphics, names: list[Name], land: str, water: str) -> None:
    for name in names:
        filled(pen, water if name.is_water else land)
        pen.path(name.outline)


def eased(line: np.ndarray, times: int = 10) -> np.ndarray:
    """A line with its small turns taken out, its ends left where they are: letters on a crooked line stand anyhow."""
    line = np.array(line, dtype=float)
    for _ in range(times):
        line[1:-1] = (line[:-2] + 2 * line[1:-1] + line[2:]) / 4
    return line


def rightward(line: np.ndarray) -> np.ndarray:
    """A line the way round that is read, from the left."""
    return line if line[-1, 0] >= line[0, 0] else line[::-1]
