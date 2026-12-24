"""Generated and repeating fills: each function answers a paint a graphics device works out pixel by pixel.

A fill is what :func:`sigil.compositor.shader` answers, so it goes
wherever that does: the pen's ``fill`` and ``stroke``, for shapes,
outlines and text; ``graphics.image``; the ``background`` of an element; a
layer of a ``stack``, where a see-through fill lies over another; and the
input of a shader of the sketch's own::

    canvas.fill(stripes("gold", "navy", size=8, angle="45deg"))
    canvas.fill(turbulence("#0b1e26", "#8bd0bd", type="fractalNoise", base_frequency=0.01, num_octaves=4))
    canvas.fill(tile(leaf, size=24))

:func:`region` and :func:`frame` answer an image, cut from another, which
needs no device and goes wherever an image does. :class:`Spritesheet`
holds those of a sheet that TexturePacker or Aseprite packed, by name.

Every length is in units, or text such as ``"8px"``, and every fill looks
the same at any scale. A fill is laid from ``(x, y)``, in the units of
what it fills, so moving that point moves the fill and not the shape.
Angles are read as :func:`sigil.elements.linear_gradient` reads them:
radians, or text such as ``"45deg"``, clockwise from straight up.

A colour is any the package reads, ``"transparent"`` among them, and
colours are mixed in sRGB with each multiplied by its alpha. An edge
between two colours is softened by the pixel it falls in and no more, so
a pattern finer than the pixels turns into its mean colour.

A program's text depends only on how many colours it is given and all
else is a uniform, so a fill whose numbers move with the clock is one
program and one composition from frame to frame.
"""

from .patterns import checker, distance, dots, grain, rays, rings, stripes, turbulence
from .sheets import frame, region
from .spritesheet import Spritesheet
from .tiles import tile

__all__ = ["Spritesheet", "checker", "distance", "dots", "frame", "grain", "rays", "region", "rings", "stripes", "tile",
           "turbulence"]
