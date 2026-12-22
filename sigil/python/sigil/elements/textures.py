"""Parts of a tree shown from textures the graphics device keeps.

A tree painted live, as a surface of its own in a frame the device draws
as one of a run, shows a part it kept (a clean element's recording, from
the element's own top left corner) as a surface of the frame instead of
copying the recording into the frame's picture. The device draws the
part once into a texture and keeps it while the recording stands, so a
frame in which one thing changed draws only that thing afresh.

A texture holds its part's colour rounded to whole levels, and is exact
only where its pixels land on the frame's pixels one for one. So a part
is shown from one only when all of these hold, and is painted from its
recording when any does not:

- it lies at least partly on the tree's surface, and its texture, which
  covers its ink bounds rounded out to whole pixels, is no larger than
  the surface either way;
- it is placed by a whole number of pixels each way, with no turn, scale
  or skew anywhere above it;
- nothing around it blends otherwise than normally, its own group
  included, since such a blend magnifies the rounding of what it blends;
- no part shown from a texture before it in the paint lies under any of
  its texture, so no pixel shows the rounding of two;
- its recording holds four operations or more, and its texture covers at
  least a square 48 pixels on a side: what holds less draws from its
  operations for no more than its texture would cost;
- nothing in its recording reads what lies beneath the part otherwise
  than by being laid over it, which a blend outside every group of the
  recording does, nor is blurred or casts a shadow, which is worked out
  on the pixels of whatever the part is drawn on;
- its recording shows no surface of its own, and has ink bounds a texture
  can cover;
- the parts that become textures for the first time in one paint are no
  more than eight and cover no more pixels than the surface does: the
  rest are painted from their recordings and become textures in the
  paints after.

Where a part is not shown whole for what it holds, for its size or for
a texture shown under it, the element is painted afresh and what it
holds is shown part by part by the same rules.

Whatever groups the part stands in (its own opacity and blur, the clips
of what holds it) stand around the texture as they stood around the
recording.
"""

from __future__ import annotations

import math

from .. import _native
from ..painter import Sized

__all__: list[str] = []

# How many parts become textures for the first time in one paint.
_NEW_IN_A_PAINT = 8

# The fewest operations and pixels a part shown from a texture holds.
_FEWEST_OPERATIONS = 4
_FEWEST_PIXELS = 48 * 48

# How far from a whole pixel a part may stand and still be shown from its
# texture, in pixels: placed there instead, it moves by less than any
# level of colour shows.
_WHOLE = 1e-6

# The side, in pixels, of the squares the surface is divided into to find
# the textures shown over a place.
_CELL = 128


class _Part:
    """What a texture of one recording is, worked out once for it at one scale."""

    __slots__ = ("kept", "scale", "left", "top", "across", "down", "sized", "shown", "apart",
                 "corner", "covered", "cells", "transform")

    def __init__(self, kept: _native.Picture, scale: float):
        self.kept = kept
        self.scale = scale
        #: Where the texture's corner stands in the recording, in units.
        self.left = self.top = 0.0
        #: The texture's size in pixels; none when no texture shows the recording.
        self.across = self.down = 0
        #: The recording moved to start at its texture's corner, with the
        #: texture's size in units, made the first time it is shown.
        self.sized: Sized | None = None
        #: Whether it was shown from its texture since it was worked out.
        self.shown = False
        #: Whether what it holds keeps it from being one texture, though a part within it may be.
        self.apart = False
        #: Where the recording's corner was last placed, in units, and what
        #: that comes to: the pixels its texture covers and the squares of
        #: the surface they lie in, none where it is not on whole pixels,
        #: with the transform the texture is shown under.
        self.corner: tuple[float, float] | None = None
        self.covered: tuple[int, int, int, int] | None = None
        self.cells: list[tuple[int, int]] = []
        self.transform: list[float] = []
        if len(kept) < _FEWEST_OPERATIONS:
            return
        bounds = kept.ink_bounds()
        if (kept.surfaces() or kept.reads_beneath() or kept.filtered() or bounds is None
                or not all(math.isfinite(side) for side in bounds)):
            self.apart = True
            return
        left, top = math.floor(bounds[0] * scale), math.floor(bounds[1] * scale)
        across, down = math.ceil(bounds[2] * scale) - left, math.ceil(bounds[3] * scale) - top
        if across * down >= _FEWEST_PIXELS:
            self.left, self.top, self.across, self.down = left / scale, top / scale, across, down

    def place(self, right: float, below: float) -> None:
        """Works out what the recording's corner standing at ``(right, below)`` units comes to."""
        scale = self.scale
        self.corner, self.covered = (right, below), None
        left, top = (right + self.left) * scale, (below + self.top) * scale
        whole_left, whole_top = round(left), round(top)
        if abs(left - whole_left) > _WHOLE or abs(top - whole_top) > _WHOLE:
            return
        covered = self.covered = (whole_left, whole_top, whole_left + self.across, whole_top + self.down)
        self.cells = [(column, row) for column in range(covered[0] // _CELL, (covered[2] - 1) // _CELL + 1)
                      for row in range(covered[1] // _CELL, (covered[3] - 1) // _CELL + 1)]
        self.transform = [1.0, 0.0, 0.0, 1.0, whole_left / scale, whole_top / scale]

    def shown_as(self) -> Sized:
        """The recording as the device takes it to draw into the texture."""
        if self.sized is None:
            moved = _native.Picture()
            moved.append(self.kept, [1.0, 0.0, 0.0, 1.0, -self.left, -self.top])
            self.sized = Sized(moved, _units(self.across, self.scale), _units(self.down, self.scale))
        return self.sized


def _units(pixels: int, scale: float) -> float:
    """A length in units that is ``pixels`` pixels at ``scale``, never one pixel more when rounded up."""
    length = pixels / scale
    while math.ceil(length * scale) > pixels:
        length = math.nextafter(length, 0.0)
    return length


class Showing:
    """One paint of a tree that shows parts from textures: the painter it is painted by, and what it showed."""

    __slots__ = ("painter", "scale", "across", "down", "parts", "made", "pixels", "deferred", "_cells")

    def __init__(self, painter, width: float, height: float):
        self.painter = painter
        self.scale = painter.scale
        #: The tree's surface in pixels.
        self.across, self.down = math.ceil(width * self.scale), math.ceil(height * self.scale)
        #: Each part shown from a texture, by the name the frame has it under.
        self.parts: dict[str, Sized] = {}
        #: How many parts became textures for the first time in this paint, and how many pixels they cover.
        self.made = self.pixels = 0
        #: Whether a part that could have become a texture was left for a later paint.
        self.deferred = False
        # The textures shown, in pixels of the surface, by each square of it they lie over.
        self._cells: dict[tuple[int, int], list[tuple[int, int, int, int]]] = {}

    def show(self, graphics, placed, kept: _native.Picture) -> bool | None:
        """Shows a clean element's recording from a texture where it may be, and says whether it was.

        ``None`` says it was not, for what it holds, how large it is or
        what was shown under it, so that a part within it may be.
        """
        tree = placed._tree
        if tree._keeping or graphics._blended:
            # It is being recorded into a recording kept of what holds it,
            # or a blend around it would magnify its texture's rounding.
            return False
        across, skew, lean, down, right, below = graphics.transform.coefficients
        if (across, skew, lean, down) != (1.0, 0.0, 0.0, 1.0):
            return False
        scale = self.scale
        part = placed._part
        if part is None or part.kept is not kept or part.scale != scale:
            part = placed._part = _Part(kept, scale)
        if part.apart or part.across > self.across or part.down > self.down:
            return None
        if not part.across:
            return False
        if part.corner != (right, below):
            part.place(right, below)
        covered = part.covered
        if covered is None or covered[0] >= self.across or covered[1] >= self.down or covered[2] <= 0 or covered[3] <= 0:
            return False
        for cell in part.cells:
            for other in self._cells.get(cell, ()):
                if covered[0] < other[2] and other[0] < covered[2] and covered[1] < other[3] and other[1] < covered[3]:
                    return None
        if not part.shown:
            pixels = part.across * part.down
            if self.made >= _NEW_IN_A_PAINT or self.pixels + pixels > self.across * self.down:
                self.deferred = True
                return False
            self.made += 1
            self.pixels += pixels
            part.shown = True
        for cell in part.cells:
            self._cells.setdefault(cell, []).append(covered)
        sized = part.shown_as()
        painter = self.painter
        name = painter.names.lasting(placed, "part", painter.surfaces)
        self.parts[name] = sized
        graphics.picture.surface(name, sized.width, sized.height, part.transform, 1.0)
        tree._counts.textured += 1
        return True
