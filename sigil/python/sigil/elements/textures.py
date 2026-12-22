"""Parts of a tree shown from textures the graphics device keeps.

A tree painted live, as a surface of its own in a frame the device draws
as one of a run, shows a part it kept (a clean element's recording, from
the element's own top left corner) as a surface of the frame instead of
copying the recording into the frame's picture. The device draws the
part once into a texture and keeps it while the recording stands and is
shown, so a frame in which one thing changed draws only that thing
afresh.

A texture holds its part's colour rounded to whole levels, and is
faithful only where its pixels land on the frame's pixels one for one. A
frame that shows parts from textures is within four levels of 255 of the
frame painted from the recordings, in each channel multiplied by its
alpha. So a part is shown from a texture only when all of these hold,
and is painted from its recording when any does not:

- it lies at least partly on the tree's surface, and its texture, which
  covers its ink bounds rounded out to whole pixels, holds no more
  pixels than the surface and is no longer than 8192 of them either way;
- it is placed by a whole number of pixels each way, with no turn, scale
  or skew anywhere above it;
- nothing around it blends otherwise than normally, its own group
  included, since such a blend magnifies the rounding of what it blends;
- fewer than four parts shown from textures before it in the paint lie
  over any one pixel of its texture, since each rounds that pixel again;
- drawing its recording costs more than showing a texture, which is what
  drawing ten glyphs does; an operation counts by the pixels it covers;
- nothing in its recording reads what lies beneath the part otherwise
  than by being laid over it, which a blend outside every group of the
  recording does;
- where something in its recording is blurred, or casts a shadow worked
  out on the pixels of what it is drawn on, its texture lies wholly on
  the surface. Such a texture starts at a multiple of four pixels of the
  surface each way, as the smaller copies a blur is worked out on do, so
  it is another texture once the part has moved by anything else;
- its recording shows no surface of its own, and has ink bounds a texture
  can cover.

Making a texture costs what showing it saves only over many frames, so
which parts become textures, and when, is held to what it can save:

- a part becomes one after it was painted from its recording in a paint
  in which a texture of it could have been shown. Where the last texture
  of its element was let go before it had saved what it cost, the element
  is painted so in twice as many paints one after another as the time
  before, so one that keeps changing soon has no texture made each time
  it rests;
- parts become textures only in the paint after one that looked otherwise
  than the paint before it and made none, so in every other paint of a
  tree that keeps changing, and never in a tree that is painted again and
  again and looks the same, whose surface the device keeps whole;
- in one paint they are no more than cost together what drawing every
  part a texture could be shown of does, though always two, and cover no
  more pixels together than the surface does.

The rest are painted from their recordings and become textures in the
paints after. A part not shown from its texture in one paint starts again
in the next, since the device lets go of a texture no frame reads.

Where a part is not shown whole for what it holds or for its size, or
because it holds a blur and is cut by the surface's edge, the element is
painted afresh and what it holds is shown part by part by the same
rules; once that found nothing to show, it is painted from its recording
while it stands there. A part found to have as many textures under it as
may lie there is painted from its recording for some paints before it is
looked at again.

Whatever groups the part stands in (its own opacity and blur, the clips
of what holds it) stand around the texture as they stood around the
recording.
"""

from __future__ import annotations

import math

from .. import _native
from ..painter import Sized

__all__: list[str] = []

# How many paints one after another a part is painted from its recording in
# before it first becomes a texture.
_WAITED = 1

# What a part costs to draw is counted in glyphs, which most of what a part
# with text in it costs goes to. An operation counts as a quarter of one,
# and as one more for every so many pixels along a side of the square it
# would have if the recording's shared the part's pixels equally.
_OPERATIONS = 4
_SIDE = 28

# What a part shown from a texture costs to draw at the least, what making
# a texture costs, and how many parts become textures in one paint however
# little they cost.
_FEWEST = 10
_MAKING = 800
_NEW = 2

# The most pixels a texture is long, which every graphics device allows.
_LONGEST = 8192

# How many textures may lie over one pixel.
_DEEPEST = 3

# How many paints a part found to have that many under it is painted from
# its recording in before it is looked at again: looking costs more than
# drawing a small part does.
_BURIED = 16

# How far from a whole pixel a part may stand and still be shown from its
# texture, in pixels: placed there instead, it moves by less than any
# level of colour shows.
_WHOLE = 1e-6

# What the corner of a texture that holds a blur is a multiple of, in pixels of the surface.
_GRID = 4

# The side, in pixels, of the squares the surface is divided into to find
# the textures shown over a place.
_CELL = 64


class _Past:
    """How the textures of one element fared, whatever recording each showed."""

    __slots__ = ("waits", "made", "last", "worth")

    def __init__(self):
        #: How many paints it is painted from its recording in before it becomes a texture.
        self.waits = _WAITED
        #: The number of the paint its last texture was made in and of the
        #: last it was shown in, and what the recording was worth; no
        #: number once they were weighed.
        self.made = self.last = -1
        self.worth = 0.0

    def weigh(self) -> None:
        """Has the element wait twice as long again if its last texture went before it saved what it cost to make."""
        if self.made >= 0:
            self.waits = _WAITED if (self.last - self.made) * self.worth >= _MAKING else 2 * self.waits
            self.made = -1


class _Part:
    """What a texture of one recording is, worked out once for it at one scale."""

    __slots__ = ("kept", "scale", "bounds", "filtered", "worth", "apart", "left", "top", "across", "down", "sized",
                 "corner", "covered", "cells", "transform", "ready", "waited", "shown", "barren",
                 "buried")

    def __init__(self, kept: _native.Picture, scale: float):
        self.kept = kept
        self.scale = scale
        #: The recording's ink bounds in pixels from its corner, rounded out to whole ones.
        self.bounds = (0, 0, 0, 0)
        #: Whether something in the recording is worked out on the pixels it is drawn on.
        self.filtered = False
        #: What drawing the recording costs, in glyphs; none when no texture shows it.
        self.worth = 0
        #: Whether what it holds keeps it from being one texture, though a part within it may be.
        self.apart = False
        #: Where the texture's corner stands in the recording, in units, and its size in pixels.
        self.left = self.top = 0.0
        self.across = self.down = 0
        #: The recording moved to start at its texture's corner, with the
        #: texture's size in units, made the first time it is shown.
        self.sized: Sized | None = None
        #: Where the recording's corner was last placed, in units, and what
        #: that comes to: the pixels its texture covers and the squares of
        #: the surface they lie in, none where it is not on whole pixels,
        #: with the transform the texture is shown under.
        self.corner: tuple[float, float] | None = None
        self.covered: tuple[int, int, int, int] | None = None
        self.cells: list[tuple[int, int]] = []
        self.transform: list[float] = []
        #: The number of the last paint a texture of it could be shown in,
        #: in how many before that one after another it was painted from
        #: its recording, and whether it was shown from its texture.
        self.ready = -1
        self.waited = 0
        self.shown = False
        #: Where the recording's corner stood when it was painted afresh and
        #: nothing within it could be shown from a texture.
        self.barren: tuple[float, float] | None = None
        #: The number of the paint before which it is taken to have as many
        #: textures under it as may lie there, while it stands where it does.
        self.buried = -1
        bounds = kept.ink_bounds()
        if bounds is None:
            return
        if kept.surfaces() or kept.reads_beneath() or not all(math.isfinite(side) for side in bounds):
            self.apart = True
            return
        left, top = math.floor(bounds[0] * scale), math.floor(bounds[1] * scale)
        right, bottom = math.ceil(bounds[2] * scale), math.ceil(bounds[3] * scale)
        self.bounds, self.filtered = (left, top, right, bottom), kept.filtered()
        self.left, self.top, self.across, self.down = left / scale, top / scale, right - left, bottom - top
        operations, pixels = len(kept), self.across * self.down
        worth = kept.glyph_count() + operations / _OPERATIONS + math.sqrt(operations * pixels) / _SIDE
        if worth >= _FEWEST:
            self.worth = worth

    def place(self, right: float, below: float) -> None:
        """Works out what the recording's corner standing at ``(right, below)`` units comes to."""
        scale = self.scale
        self.corner, self.covered = (right, below), None
        across, down = right * scale, below * scale
        whole_across, whole_down = round(across), round(down)
        if abs(across - whole_across) > _WHOLE or abs(down - whole_down) > _WHOLE:
            return
        left, top, end, foot = self.bounds
        if self.filtered:
            self._align((whole_across + left) % _GRID, (whole_down + top) % _GRID)
            left, top = end - self.across, foot - self.down
        covered = self.covered = (whole_across + left, whole_down + top, whole_across + end, whole_down + foot)
        self.cells = [(column, row) for column in range(covered[0] // _CELL, (covered[2] - 1) // _CELL + 1)
                      for row in range(covered[1] // _CELL, (covered[3] - 1) // _CELL + 1)]
        self.transform = [1.0, 0.0, 0.0, 1.0, covered[0] / scale, covered[1] / scale]

    def _align(self, across: int, down: int) -> None:
        """Starts the texture ``across`` and ``down`` pixels before the recording's ink: another one if it did not."""
        left, top, end, foot = self.bounds
        left, top = left - across, top - down
        if (end - left, foot - top) != (self.across, self.down):
            self.left, self.top, self.across, self.down = left / self.scale, top / self.scale, end - left, foot - top
            self.sized, self.ready = None, -1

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


def _deepest(over: list[tuple[int, int, int, int]], left: int, top: int) -> int:
    """The most rectangles over one pixel, of some that all reach right of ``left`` and below ``top``."""
    most = 0
    # Where the most lie over one another, some pixel is on the top edge of one and the left edge of one.
    for row in {max(each[1], top) for each in over}:
        across = [each for each in over if each[1] <= row < each[3]]
        if len(across) > most:
            for column in {max(each[0], left) for each in across}:
                most = max(most, sum(each[0] <= column < each[2] for each in across))
    return most


class Run:
    """What a tree keeps from one live paint to the next: which paint was the last, and what it came to."""

    __slots__ = ("how", "frame", "number", "worth", "picture", "changing")

    def __init__(self):
        # The names and the pixels a unit of the frames it is painted for, and the last of them it was shown in.
        self.how: tuple | None = None
        self.frame = 0
        #: The number of the last paint.
        self.number = 0
        #: What every part a texture could be shown of in the last paint is worth together, in glyphs.
        self.worth = 0.0
        #: The picture of the last paint, and whether it was another than
        #: the one before though no part became a texture in it.
        self.picture: _native.Picture | None = None
        self.changing = False

    def follows(self, painter) -> bool:
        """Whether the tree was shown live in the frame before ``painter``'s, or in it, so its textures are kept."""
        return (self.how is not None and self.how[0] is painter.names and self.how[1] == painter.scale
                and painter.names.frame - self.frame <= 1)

    def shown(self, painter) -> None:
        """The tree is shown live in ``painter``'s frame."""
        self.how, self.frame = (painter.names, painter.scale), painter.names.frame

    def paint(self, painter, width: float, height: float) -> "Showing":
        """The next paint, of a surface ``width`` by ``height`` units."""
        if self.follows(painter):
            self.number += 1
        else:
            # No part was ready in the paint before, and nothing shows what changes.
            self.number += 2
            self.picture, self.changing = None, False
        self.shown(painter)
        return Showing(self, painter, width, height)


class Showing:
    """One paint of a tree that shows parts from textures: the painter it is painted by, and what it showed."""

    __slots__ = ("run", "painter", "number", "scale", "across", "down", "parts", "worth", "kept", "made",
                 "_new", "_pixels", "_cells")

    def __init__(self, run: Run, painter, width: float, height: float):
        self.run = run
        self.painter = painter
        self.number = run.number
        self.scale = painter.scale
        #: The tree's surface in pixels.
        self.across, self.down = math.ceil(width * self.scale), math.ceil(height * self.scale)
        #: Each part shown from a texture, by the name the frame has it under.
        self.parts: dict[str, Sized] = {}
        #: What every part a texture could be shown of is worth together, in glyphs.
        self.worth = 0.0
        #: How many recordings were made to be kept in this paint, which may be shown from textures in the next.
        self.kept = 0
        #: Whether a part became a texture in this paint.
        self.made = False
        # How many more parts may become textures, and how many pixels they may cover.
        self._new = max(_NEW, int(run.worth / _MAKING)) if run.changing else 0
        self._pixels = self.across * self.down
        # The textures shown, in pixels of the surface, by each square of it they lie over.
        self._cells: dict[tuple[int, int], list[tuple[int, int, int, int]]] = {}

    def finish(self, picture: _native.Picture) -> None:
        """Leaves the next paint what this one found, ``picture`` being what it painted."""
        run = self.run
        run.changing = not self.made and run.picture is not None and picture != run.picture
        run.worth, run.picture = self.worth, picture

    def show(self, graphics, placed, kept: _native.Picture) -> bool | None:
        """Shows a clean element's recording from a texture where it may be, and says whether it was.

        ``None`` says it was not, for what it holds or how large it is, so
        that a part within it may be.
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
        if not part.worth and not part.apart:
            return False
        if (part.apart or part.across * part.down > self.across * self.down
                or part.across > _LONGEST or part.down > _LONGEST):
            return self._within(part, (right, below))
        if part.corner != (right, below):
            part.place(right, below)
        elif self.number < part.buried:
            return False
        covered = part.covered
        if (covered is None or covered[0] >= self.across or covered[1] >= self.down
                or covered[2] <= 0 or covered[3] <= 0):
            return False
        if part.filtered and (covered[0] < 0 or covered[1] < 0 or covered[2] > self.across or covered[3] > self.down):
            return self._within(part, (right, below))
        cells = self._cells
        for cell in part.cells:
            here = cells.get(cell)
            if here is not None and len(here) >= _DEEPEST:
                over = [other for other in here if covered[0] < other[2] and other[0] < covered[2]
                        and covered[1] < other[3] and other[1] < covered[3]]
                if len(over) >= _DEEPEST and _deepest(over, covered[0], covered[1]) >= _DEEPEST:
                    part.buried = self.number + _BURIED
                    return False
        number = self.number
        if part.ready != number:
            past = placed._past
            if part.ready != number - 1:
                part.waited, part.shown = 0, False
                if past is not None:
                    past.weigh()
            part.ready = number
            self.worth += part.worth
            if not part.shown:
                pixels = part.across * part.down
                if part.waited < (_WAITED if past is None else past.waits) or not self._new or pixels > self._pixels:
                    part.waited += 1
                    return False
                if past is None:
                    past = placed._past = _Past()
                self.made = True
                self._new -= 1
                self._pixels -= pixels
                past.made, past.worth, part.shown = number, part.worth, True
            past.last = number
        elif not part.shown:
            return False
        for cell in part.cells:
            cells.setdefault(cell, []).append(covered)
        sized = part.shown_as()
        painter = self.painter
        name = painter.names.lasting(placed, "part", painter.surfaces)
        self.parts[name] = sized
        graphics.picture.surface(name, sized.width, sized.height, part.transform, 1.0)
        tree._counts.textured += 1
        return True

    @staticmethod
    def _within(part: _Part, corner: tuple[float, float]) -> bool | None:
        """The answer for a part that may not be shown whole: ``None``, unless nothing within it can be shown there."""
        return False if part.barren == corner else None

    def look_within(self, graphics, placed, paint) -> None:
        """Paints a part afresh with ``paint``, and remembers where it stood if nothing within it could be shown."""
        _, _, _, _, right, below = graphics.transform.coefficients
        worth, kept = self.worth, self.kept
        paint(graphics, placed)
        if self.worth == worth and self.kept == kept:
            placed._part.barren = (right, below)
