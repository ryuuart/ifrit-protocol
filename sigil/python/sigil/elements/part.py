"""What a texture of a part of a tree is: the recording it holds, the pixels it covers, and where it lies.

A part is all that an element which is as it was before draws, with what it
holds, from the element's own top left corner. A texture of it covers its ink bounds rounded out to whole
pixels, and is laid on the pixels of the tree's surface one for one.
"""

from __future__ import annotations

import math

from sigil import _native
from sigil.painter import Sized

__all__: list[str] = []

# How far from a whole pixel a part may stand and still be shown from its
# texture, in pixels: placed there instead, it moves by less than any
# level of colour shows.
_WHOLE = 1e-6

# The side, in pixels, of the squares the surface is divided into to find
# the textures shown over a place.
_CELL = 64

#: The number of a paint after every other.
NEVER = math.inf


def whole(pixels: float) -> bool:
    """Whether a length in pixels is a whole number of them, but for what no level of colour shows."""
    return abs(pixels - round(pixels)) <= _WHOLE


class Part:
    """What a texture of one recording is, worked out once for it at one pixel ratio."""

    __slots__ = ("kept", "pixel_ratio", "edges", "grid", "worth", "apart", "left", "top", "across", "down", "sized",
                 "corner", "covered", "cells", "transform", "ready", "waited", "shown", "barren",
                 "stood", "buried", "rests")

    def __init__(self, kept: _native.Picture, pixel_ratio: float, fewest: float):
        self.kept = kept
        self.pixel_ratio = pixel_ratio
        alone = kept.alone(pixel_ratio)
        #: Whether what it holds keeps it from being one texture, though a part within it may be.
        self.apart = alone is None
        left, top, right, bottom, grid, worth = alone or (0, 0, 0, 0, 1, 0.0)
        #: The left, top, right and bottom of the recording's ink, in pixels from its corner, rounded out to whole
        #: ones.
        self.edges = (left, top, right, bottom)
        #: What the corner of its texture is a multiple of, in pixels of the surface.
        self.grid = grid
        #: What drawing the recording costs, in glyphs.
        self.worth = worth
        #: Where the texture's corner stands in the recording, in units, and its size in pixels.
        self.left, self.top, self.across, self.down = left / pixel_ratio, top / pixel_ratio, right - left, bottom - top
        #: The recording moved to start at its texture's corner, with the
        #: texture's size in units, made the first time it is shown.
        self.sized: Sized | None = None
        #: Where the recording's corner was last placed, in units, and the
        #: pixels its texture covers there, none where it is not on whole ones.
        self.corner: tuple[float, float] | None = None
        self.covered: tuple[int, int, int, int] | None = None
        #: The squares of the surface those lie in, and the transform the
        #: texture is shown under: none until :meth:`lay` is asked for them.
        self.cells: list[tuple[int, int]] | None = None
        self.transform: list[float] = []
        #: The number of the last paint a texture of it could be shown in,
        #: in how many before that one after another it was painted from
        #: its recording, and whether it was shown from its texture.
        self.ready = -1
        self.waited = 0
        self.shown = False
        #: Where the recording's corner stood, in pixels, when nothing
        #: within it could be shown from a texture.
        self.barren: tuple[float, float] | None = None
        #: The number of the last paint it stood on whole pixels in, where a
        #: part within it might be shown.
        self.stood = -2
        #: The number of the paint before which it is taken to have as many
        #: textures under it as may lie there, while it stands where it does.
        self.buried = -1
        #: The number of the paint before which it is painted from its
        #: recording wherever it stands: every one, where drawing it costs
        #: less than ``fewest`` glyphs do.
        self.rests: float = -1 if self.apart or worth >= fewest else NEVER

    def place(self, right: float, below: float) -> None:
        """Works out which pixels it covers with the recording's corner at ``(right, below)`` units."""
        pixel_ratio = self.pixel_ratio
        self.corner, self.covered, self.cells = (right, below), None, None
        across, down = right * pixel_ratio, below * pixel_ratio
        if not (whole(across) and whole(down)):
            return
        across, down = round(across), round(down)
        left, top, end, foot = self.edges
        if self.grid > 1:
            self._align((across + left) % self.grid, (down + top) % self.grid)
            left, top = end - self.across, foot - self.down
        self.covered = (across + left, down + top, across + end, down + foot)

    def lay(self) -> None:
        """Works out the squares of the surface it lies in, and the transform its texture is shown under."""
        left, top, end, foot = self.covered
        self.cells = [(column, row) for column in range(left // _CELL, (end - 1) // _CELL + 1)
                      for row in range(top // _CELL, (foot - 1) // _CELL + 1)]
        self.transform = [1.0, 0.0, 0.0, 1.0, left / self.pixel_ratio, top / self.pixel_ratio]

    def _align(self, across: int, down: int) -> None:
        """Starts the texture ``across`` and ``down`` pixels before the recording's ink: another one if it did not."""
        left, top, end, foot = self.edges
        left, top = left - across, top - down
        if (end - left, foot - top) != (self.across, self.down):
            self.left, self.top = left / self.pixel_ratio, top / self.pixel_ratio
            self.across, self.down = end - left, foot - top
            self.sized, self.ready = None, -1

    def shown_as(self) -> Sized:
        """The recording as the device takes it to draw into the texture."""
        if self.sized is None:
            moved = _native.Picture()
            moved.append(self.kept, [1.0, 0.0, 0.0, 1.0, -self.left, -self.top])
            self.sized = Sized(moved, _units(self.across, self.pixel_ratio), _units(self.down, self.pixel_ratio))
        return self.sized


def _units(pixels: int, pixel_ratio: float) -> float:
    """A length in units that is ``pixels`` pixels at ``pixel_ratio``, never one pixel more when rounded up."""
    length = pixels / pixel_ratio
    while math.ceil(length * pixel_ratio) > pixels:
        length = math.nextafter(length, 0.0)
    return length


def deepest(over: list[tuple[int, int, int, int]], left: int, top: int) -> int:
    """The most rectangles over one pixel, of some that all reach right of ``left`` and below ``top``."""
    most = 0
    # Where the most lie over one another, some pixel is on the top edge of one and the left edge of one.
    for row in {max(each[1], top) for each in over}:
        across = [each for each in over if each[1] <= row < each[3]]
        if len(across) > most:
            for column in {max(each[0], left) for each in across}:
                most = max(most, sum(each[0] <= column < each[2] for each in across))
    return most
