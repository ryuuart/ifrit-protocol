"""Parts of a tree shown from textures the graphics device keeps.

A tree painted live, as a surface of its own in a frame the device draws
as one of a run, shows a part it kept (a clean element's recording, from
the element's own top left corner) as a surface of the frame instead of
copying the recording into the frame's picture. The device draws the
part once into a texture and keeps it while the recording stands, so a
frame in which one thing changed draws only that thing afresh.

A texture is exact only where its pixels land on the frame's pixels one
for one, so a part is shown from one only when all of these hold, and is
painted from its recording when any does not:

- it lies at least partly on the tree's surface;
- it is placed by a whole number of pixels each way, with no turn, scale
  or skew anywhere above it, and its texture covers its ink bounds
  rounded out to whole pixels;
- nothing in its recording reads what lies beneath the part otherwise
  than by being laid over it, which a blend outside every group of the
  recording does;
- its recording shows no surface of its own, and has ink bounds a texture
  can cover;
- no more than :data:`NEW_IN_A_PAINT` parts become textures for the first
  time in the paint: the rest are painted from their recordings and
  become textures in the paints after.

Whatever groups the part stands in (its own opacity, blend and blur, the
clips of what holds it) stand around the texture as they stood around the
recording.
"""

from __future__ import annotations

import math

from .. import _native
from ..painter import Sized

__all__ = ["NEW_IN_A_PAINT", "Showing"]

#: How many parts become textures for the first time in one paint: a
#: frame in which a still tree starts to change makes no more than these.
NEW_IN_A_PAINT = 8

# The longest side, in pixels, of a texture every graphics device makes.
_LARGEST = 8192

# How far from a whole pixel a part may stand and still be shown from its
# texture, in pixels: placed there instead, it moves by less than any
# level of colour shows.
_WHOLE = 1e-6


class _Part:
    """What a texture of one recording is, worked out once for it at one scale."""

    __slots__ = ("kept", "scale", "sized", "left", "top", "shown")

    def __init__(self, kept: _native.Picture, scale: float):
        self.kept = kept
        self.scale = scale
        #: The recording moved to start at its texture's corner, with the
        #: texture's size in units; ``None`` when no texture shows it.
        self.sized: Sized | None = None
        #: Where the texture's corner stands in the recording, in units.
        self.left = self.top = 0.0
        #: Whether it was shown from its texture since it was worked out.
        self.shown = False
        if kept.surfaces() or kept.reads_beneath():
            return
        bounds = kept.ink_bounds()
        if bounds is None or not all(math.isfinite(side) for side in bounds):
            return
        left, top = math.floor(bounds[0] * scale), math.floor(bounds[1] * scale)
        across, down = math.ceil(bounds[2] * scale) - left, math.ceil(bounds[3] * scale) - top
        if not (0 < across <= _LARGEST and 0 < down <= _LARGEST):
            return
        self.left, self.top = left / scale, top / scale
        moved = _native.Picture()
        moved.append(kept, [1.0, 0.0, 0.0, 1.0, -self.left, -self.top])
        self.sized = Sized(moved, _units(across, scale), _units(down, scale))


def _units(pixels: int, scale: float) -> float:
    """A length in units that is ``pixels`` pixels at ``scale``, never one pixel more when rounded up."""
    length = pixels / scale
    while math.ceil(length * scale) > pixels:
        length = math.nextafter(length, 0.0)
    return length


class Showing:
    """One paint of a tree that shows parts from textures: the painter it is painted by, and what it showed."""

    __slots__ = ("painter", "scale", "parts", "made", "deferred")

    def __init__(self, painter):
        self.painter = painter
        self.scale = painter.scale
        #: Each part shown from a texture, by the name the frame has it under.
        self.parts: dict[str, Sized] = {}
        #: How many parts became textures for the first time in this paint.
        self.made = 0
        #: Whether a part that could have become a texture was left for a later paint.
        self.deferred = False

    def show(self, graphics, placed, kept: _native.Picture) -> bool:
        """Shows a clean element's recording from a texture where it may be, and says whether it was."""
        tree = placed._tree
        if tree._keeping:
            # It is being recorded into a recording kept of what holds it.
            return False
        scale = self.scale
        part = placed._part
        if part is None or part.kept is not kept or part.scale != scale:
            part = placed._part = _Part(kept, scale)
        sized = part.sized
        if sized is None:
            return False
        across, skew, lean, down, right, below = graphics.transform.coefficients
        if (across, skew, lean, down) != (1.0, 0.0, 0.0, 1.0):
            return False
        left, top = (right + part.left) * scale, (below + part.top) * scale
        whole_left, whole_top = round(left), round(top)
        if abs(left - whole_left) > _WHOLE or abs(top - whole_top) > _WHOLE:
            return False
        left, top = whole_left / scale, whole_top / scale
        if left >= tree.width or top >= tree.height or left + sized.width <= 0.0 or top + sized.height <= 0.0:
            return False
        if not part.shown:
            if self.made >= NEW_IN_A_PAINT:
                self.deferred = True
                return False
            self.made += 1
            part.shown = True
        painter = self.painter
        name = painter.names.lasting(placed, "part", painter.surfaces)
        painter.surfaces[name] = self.parts[name] = sized
        graphics.picture.surface(name, sized.width, sized.height, [1.0, 0.0, 0.0, 1.0, left, top], 1.0)
        tree._counts.textured += 1
        return True
