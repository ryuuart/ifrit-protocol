"""Dies: what touches a sheet, each able to fill all it touches with an amount.

A die is filled with a paint for each of its colours, for a page is printed
from as many plates as it has inks. ``None`` stands for every colour that
none is named for, and for a die that has no colours it is the one there is.
"""

from __future__ import annotations

from collections.abc import Mapping
from random import Random
from typing import Protocol, TypeAlias

from sigil._native import Path
from sigil.compositor import is_maker, wanted
from sigil.draw import Graphics
from sigil.elements.tree import Tree
from .amounts import Bounds, Over
from .finish import OWN
from .page import Swatch, print_page

__all__ = ["Die", "Drawn", "Outlined", "Page", "Paint", "Paints", "leaves"]

#: What a die is filled with: a colour, one paint for the whole sheet or one laid over what it fills, and ``None`` for
#: nothing at all. ``"currentcolor"`` is the colours the die has.
Paint: TypeAlias = object
Paints: TypeAlias = Mapping[Swatch | None, Paint]


class Die(Protocol):
    """What is laid on a sheet."""

    def fill(self, pen: Graphics, paints: Paints) -> None:
        """Fills all it touches."""

    def wants(self, time: float) -> bool:
        """Whether it may be another at ``time``."""


class Outlined:
    """A die cut along a path."""

    def __init__(self, path: Path):
        self.path = path

    def fill(self, pen: Graphics, paints: Paints) -> None:
        paint = paints[None]
        if paint is not None:
            pen.fill(paint.over(self.path.bounds()) if isinstance(paint, Over) else paint)
            pen.path(self.path)

    def wants(self, time: float) -> bool:
        return False


class Drawn:
    """A drawing as one die: whatever its colours are, it touches the sheet as far as it is opaque."""

    def __init__(self, drawing, wide: float, high: float):
        self.drawing, self.wide, self.high = drawing, wide, high

    def fill(self, pen: Graphics, paints: Paints) -> None:
        paint = paints[None]
        if paint is None:
            return
        with pen.layer():
            pen.image(self.drawing, 0, 0, self.wide, self.high)
            if paint != OWN:
                whole = (0.0, 0.0, self.wide, self.high)
                with pen.layer(blend_mode="source-in"):
                    pen.fill(paint.over(whole) if isinstance(paint, Over) else paint)
                    pen.rect(*whole)

    def wants(self, time: float) -> bool:
        return is_maker(self.drawing) and wanted(self.drawing, time)


class Page:
    """A tree as a die for each of its colours."""

    def __init__(self, tree: Tree):
        self.tree = tree

    def fill(self, pen: Graphics, paints: Paints) -> None:
        if any(paint is not None for paint in paints.values()):
            print_page(pen, self.tree, paints)

    def wants(self, time: float) -> bool:
        return wanted(self.tree, time)


def leaves(bounds: Bounds, leaf: float, seed: int) -> tuple[Path, Path]:
    """What leaf laid by hand over ``bounds`` covers, in squares that lap one another and tear, and where two of them lie."""
    chance, laid, laps = Random(seed), Path(), Path()
    left, top, wide, high = bounds
    down = top - 0.3 * leaf
    while down < top + high:
        place = left - chance.uniform(0.2, 0.6) * leaf
        while place < left + wide:
            ragged = [(place + step * leaf / 6, down + chance.uniform(-0.5, 0.5)) for step in range(7)]
            ragged += [(place + leaf + chance.uniform(-0.7, 0.7), down + leaf + chance.uniform(-0.6, 0.6)), (place, down + leaf)]
            laid.extend(Path.polygon(ragged))
            step = leaf * chance.uniform(0.9, 1.012)
            if step < leaf:
                laps.extend(Path.rect(place + step, down, leaf - step, leaf))
            place += step
        down += leaf * chance.uniform(0.93, 1.01)
    return laid, laps
