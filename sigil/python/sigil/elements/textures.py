"""When parts of a tree are shown from textures the graphics device keeps.

A tree painted live, as a surface of its own in a frame the device draws
as one of a run, shows a part of itself that did not change (all an
element and what it holds draw, from the element's own top left corner) as
a surface of the frame in place of its recording. The device draws the
part once into a texture and keeps it while the recording stands and is
shown, so a frame in which one thing changed draws only that thing
afresh.

A texture holds its part's colour rounded to whole levels, and is
faithful only where its pixels land on the frame's pixels one for one. A
frame that shows parts from textures is within four levels of 255 of the
frame painted from the recordings, in each channel multiplied by its
alpha. That is of the tree's own surface: a composition that mixes,
repeats or sharpens the surface (a blend over it, a trail, a shader with
a hard step) can carry the difference further. So a part is shown from a texture only when all of these hold,
and is painted from its recording when any does not:

- it lies at least partly on the tree's surface, and its texture, which
  covers its ink bounds rounded out to whole pixels, holds no more
  pixels than the surface and is no longer than 8192 of them either way;
- it is placed by a whole number of pixels each way, with no turn, scale
  or skew anywhere above it;
- nothing around it blends otherwise than normally, its own group
  included, since such a blend magnifies the rounding of what it blends,
  and nothing around it is blurred by a deviation of more than eight
  pixels, which is worked out on copies so small that the rounding adds
  up;
- no more than three textures lie over any one pixel of it, itself
  among them, since each rounds that pixel again. One that holds a blur
  or a shadow worked out on pixels rounds twice and counts as two;
- drawing its recording costs more than showing a texture, which is what
  drawing ten glyphs does; an operation counts by the pixels it covers;
- nothing in its recording reads what lies beneath the part otherwise
  than by being laid over it, which a blend outside every group of the
  recording does, and it holds no blur or shadow worked out on pixels
  beside a mix of colours;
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
- in one paint they are no more than cost together, the drawing of each
  into its texture counted, what drawing every part a texture could be
  shown of does, though always two, and cover no more pixels together
  than the surface does.

The rest are painted from their recordings and become textures in the
paints after. A part not shown from its texture in one paint starts again
in the next, since the device lets go of a texture no frame reads.

Where a part is not shown whole for what it holds or for its size, or
because it holds a blur and is cut by the surface's edge, what it holds
is shown part by part by the same rules, once it stood on whole pixels in
the paint before too. It is
painted from its recording instead where what of it lies on the surface
is worth less than painting each thing it holds costs, while it stands
where nothing in it could be shown, and for some paints wherever it
stands after what was shown saved too little. A part found to have as
many textures under it as may lie there is painted from its recording
for some paints too before it is looked at again.

Whatever groups the part stands in (its own opacity and blur, the clips
of what holds it) stand around the texture as they stood around the
recording. Nothing in an element with an effect, or in one whose steps
paint what it holds, is shown from a texture: what those make is drawn
from recordings.
"""

from __future__ import annotations

import math

from sigil import _native
from sigil.painter import Sized
from . import effect, transform
from .part import Part, deepest, whole

__all__: list[str] = []

# How many paints one after another a part is painted from its recording in
# before it first becomes a texture.
_WAITED = 1

# What a part shown from a texture costs to draw at the least, what making
# a texture costs beside drawing the part into it, and how many parts
# become textures in one paint whatever they cost. Each cost is in glyphs.
_FEWEST = 10
_MAKING = 1200
_NEW = 2

# The most pixels a texture is long, which every graphics device allows.
_LONGEST = 8192

# How many textures may lie over one pixel, and how many of them one that
# holds a filter counts as.
_DEEPEST = 3
_FILTERED = 2

# How far a blur around a part may reach, as its deviation in pixels, for
# the part to be shown from a texture.
_WIDEST = 8.0

# How many paints a part found to have that many under it is painted from
# its recording in before it is looked at again: looking costs more than
# drawing a small part does.
_BURIED = 16

# What painting one of the things a part holds costs, in glyphs, and how
# many paints a part is painted from its recording in after what showing
# things in it from textures saved was found to be less.
_WALKED = 12
_RESTED = 64

# What stands for the texture of an element in the first live paint that
# finds it as it was in the one before: its recording is shown then, and
# may be a texture from the next on.
_FOUND = object()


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
        return (self.how is not None and self.how[0] is painter.names and self.how[1] == painter.pixel_ratio
                and painter.names.frame - self.frame <= 1)

    def shown(self, painter) -> None:
        """The tree is shown live in ``painter``'s frame."""
        self.how, self.frame = (painter.names, painter.pixel_ratio), painter.names.frame

    def paint(self, painter, engine, width: float, height: float) -> "Showing":
        """The next paint, of a surface ``width`` by ``height`` units."""
        if self.follows(painter):
            self.number += 1
        else:
            # No part was ready in the paint before, and nothing shows what changes.
            self.number += 2
            self.picture, self.changing = None, False
        self.shown(painter)
        return Showing(self, painter, engine, width, height)


class Showing:
    """One paint of a tree that shows parts from textures: the painter it is painted by, and what it showed.

    ``engine`` is the tree of what was painted, whose last paint this
    shows.
    """

    __slots__ = ("run", "painter", "engine", "number", "pixel_ratio", "across", "down", "parts", "shown",
"worth", "kept", "walked", "made", "_new", "_spend", "_pixels", "_cells")

    def __init__(self, run: Run, painter, engine, width: float, height: float):
        self.run = run
        self.painter = painter
        self.engine = engine
        self.number = run.number
        self.pixel_ratio = painter.pixel_ratio
        #: The tree's surface in pixels.
        self.across, self.down = math.ceil(width * self.pixel_ratio), math.ceil(height * self.pixel_ratio)
        #: Each part shown from a texture, by the name the frame has it under.
        self.parts: dict[str, Sized] = {}
        #: The same as the engine takes them: each element so shown, by its
        #: name there, with the picture of its surface alone.
        self.shown: list[tuple[int, _native.Picture]] = []
        #: What every part a texture could be shown of is worth together, in glyphs.
        self.worth = 0.0
        #: How many elements were found as they were for the first time, which may be shown from textures in the next.
        self.kept = 0
        #: How many elements found as they were were come to.
        self.walked = 0
        #: Whether a part became a texture in this paint.
        self.made = False
        # How many more parts may become textures whatever they cost, what
        # any more may cost together, and how many pixels they may cover.
        self._new, self._spend = (_NEW, run.worth) if run.changing else (0, 0.0)
        self._pixels = self.across * self.down
        # The textures shown, in pixels of the surface, by each square of it they lie over.
        self._cells: dict[tuple[int, int], list[tuple[int, int, int, int]]] = {}

    def whole(self, root, picture: _native.Picture) -> _native.Picture:
        """The tree from ``root``, ``picture`` as the engine has it, each part of it that may be shown from its texture."""
        if _painted(root) and not _affected(root):
            self._look_into(root, *_laid(root, (0.0, 0.0), False, 0.0), self.engine.paint - 1)
        if self.shown:
            picture = self.engine.picture_with(self.shown)
        self.finish(picture)
        return picture

    def _look_into(self, placed, corner, blended: bool, blurred: float, last: int) -> None:
        """Shows from textures what an element holds, where it may be.

        ``corner`` is where the element stands on the surface, or ``None``
        where it does not lie on it unturned and as large as it is;
        ``blended`` and ``blurred`` say what is round it, and ``last`` is
        the number of the paint that is shown. An element drawn
        otherwise in that paint is gone into, and one as it was may be a
        texture.
        """
        # A blend or a wide blur around a texture would magnify its rounding.
        if corner is None or blended or blurred * self.pixel_ratio > _WIDEST or placed._draws[2]:
            return
        children = [child for child in placed.children if _painted(child) and not _affected(child)]
        if not children:
            return
        if any(child._place.z_index for child in children):
            children.sort(key=lambda child: child._place.z_index)
        for child, (drawn, _) in zip(children, self.engine.changes([child._node for child in children])):
            laid = _laid(child, corner, blended, blurred)
            if child._drawn_in != drawn:
                child._drawn_in, child._part = drawn, None
            if drawn == last:
                self._look_into(child, *laid, last)
                continue
            self.walked += 1
            part = child._part
            if part is None:
                child._part = _FOUND
                self.kept += 1
            elif (part is _FOUND or self.number >= part.rests or part.pixel_ratio != self.pixel_ratio) and (
                    self._show(child, *laid) is None and child.children and child.element.painters is None):
                self._look_within(child, *laid, last)

    def finish(self, picture: _native.Picture) -> None:
        """Leaves the next paint what this one found, ``picture`` being what it painted."""
        run = self.run
        run.changing = not self.made and run.picture is not None and picture != run.picture
        run.worth, run.picture = self.worth, picture

    def _show(self, placed, corner, blended: bool, blurred: float) -> bool | None:
        """Shows an element that is as it was from a texture where it may be, and says whether it was.

        ``corner`` is where its recording lies. ``None`` says it was not
        shown, for what it holds or how large it is, so that a part within
        it may be.
        """
        pixel_ratio = self.pixel_ratio
        if corner is None or blended or blurred * pixel_ratio > _WIDEST:
            return False
        right, below = corner
        number = self.number
        part = placed._part
        if part is _FOUND or part.pixel_ratio != pixel_ratio:
            part = placed._part = Part(self.engine.inside(placed._node), pixel_ratio, _FEWEST)
            if number < part.rests:
                return False
        if (part.apart or part.across * part.down > self.across * self.down
                or part.across > _LONGEST or part.down > _LONGEST):
            return self._within(part, right, below, len(placed.children))
        if part.corner != (right, below):
            part.place(right, below)
        elif number < part.buried:
            return False
        covered = part.covered
        if (covered is None or covered[0] >= self.across or covered[1] >= self.down
                or covered[2] <= 0 or covered[3] <= 0):
            return False
        filtered = part.grid > 1
        if filtered and (covered[0] < 0 or covered[1] < 0 or covered[2] > self.across or covered[3] > self.down):
            return self._within(part, right, below, len(placed.children))
        past = placed._past
        if part.ready < number - 1:
            # The first paint of some one after another is always painted from the recording.
            part.ready, part.waited, part.shown = number, 1, False
            if past is not None:
                past.weigh()
            self.worth += part.worth
            return False
        if part.cells is None:
            part.lay()
        cells = self._cells
        most = _DEEPEST - _FILTERED if filtered else _DEEPEST - 1
        for cell in part.cells:
            here = cells.get(cell)
            if here is not None and len(here) > most:
                over = [other for other in here if covered[0] < other[2] and other[0] < covered[2]
                        and covered[1] < other[3] and other[1] < covered[3]]
                if len(over) > most and deepest(over, covered[0], covered[1]) > most:
                    part.buried = number + _BURIED
                    return False
        if part.ready != number:
            part.ready = number
            self.worth += part.worth
            if not part.shown:
                pixels, cost = part.across * part.down, _MAKING + part.worth
                if (part.waited < (_WAITED if past is None else past.waits) or pixels > self._pixels
                        or (self._new <= 0 and cost > self._spend)):
                    part.waited += 1
                    return False
                if past is None:
                    past = placed._past = _Past()
                self.made = True
                self._new -= 1
                self._spend -= cost
                self._pixels -= pixels
                past.made, past.worth, part.shown = number, part.worth, True
            past.last = number
        elif not part.shown:
            return False
        lies = (covered,) * _FILTERED if filtered else (covered,)
        for cell in part.cells:
            cells.setdefault(cell, []).extend(lies)
        sized = part.shown_as()
        painter = self.painter
        name = painter.names.lasting(placed, "part", painter.surfaces)
        self.parts[name] = sized
        surface = _native.Picture()
        surface.surface(name, sized.width, sized.height,
                        [1.0, 0.0, 0.0, 1.0, part.transform[4] - right, part.transform[5] - below], 1.0)
        self.shown.append((placed._node, surface))
        return True

    def _within(self, part: Part, right: float, below: float, held: int) -> bool | None:
        """The answer for a part that may not be shown whole: ``None``, unless nothing within it can be shown there.

        Looking into a part costs more than painting its recording, so
        one is that stood on whole pixels in the paint before too, and not
        one that only passes over them, nor one that ``held`` so many
        things that painting each costs more than drawing as much of it as
        lies on the surface.
        """
        right, below = right * self.pixel_ratio, below * self.pixel_ratio
        if not (whole(right) and whole(below)):
            return False
        if not part.apart:
            left, top, end, foot = part.edges
            across = min(right + end, self.across) - max(right + left, 0.0)
            down = min(below + foot, self.down) - max(below + top, 0.0)
            if (across <= 0.0 or down <= 0.0
                    or part.worth * across * down < _WALKED * held * (end - left) * (foot - top)):
                return False
        if part.barren == (right, below):
            return False
        before, part.stood = part.stood, self.number
        return None if before == self.number - 1 else False

    def _look_within(self, placed, corner, blended: bool, blurred: float, last: int) -> None:
        """Shows from textures what a part that may not be shown whole holds, and remembers what was found in it.

        Where what could be shown is worth less than painting what it
        holds costs, it is painted from its recording for some paints
        wherever it goes, and where that was nothing, in every paint it
        stands where it does.
        """
        worth, kept, walked = self.worth, self.kept, self.walked
        self._look_into(placed, corner, blended, blurred, last)
        if self.kept != kept:
            # What was only now found as it was may be shown in the next paint.
            return
        part = placed._part
        if self.worth == worth:
            part.barren = (corner[0] * self.pixel_ratio, corner[1] * self.pixel_ratio)
        if self.worth - worth < _WALKED * (self.walked - walked):
            part.rests = self.number + _RESTED


def _laid(placed, corner, blended: bool, blurred: float) -> tuple[tuple[float, float] | None, bool, float]:
    """What :meth:`Showing._look_into` is told of an element, given what it was told of the one that holds it."""
    own, place = placed.own, placed._place
    if corner is not None:
        corner = (corner[0] + place.x + placed._offset[0], corner[1] + place.y + placed._offset[1])
        moved = transform.matrix(own, place.width, place.height, place.x, place.y) if own else None
        if moved is not None:
            across, skew, lean, down, right, below = moved.coefficients
            corner = (corner[0] + right, corner[1] + below) if (across, skew, lean, down) == (1.0, 0.0, 0.0, 1.0) else None
    return corner, blended or own.get("mix_blend_mode", "normal") != "normal", max(blurred, own.get("blur", 0.0))


def _painted(placed) -> bool:
    """Whether anything of an element is painted."""
    return placed.own.get("opacity", 1.0) > 0.0 and getattr(placed.settings, "display", None) != "none"


def _affected(placed) -> bool:
    """Whether an element is drawn apart for an effect to be made of it."""
    return not placed.own.keys().isdisjoint(effect.STATED)
