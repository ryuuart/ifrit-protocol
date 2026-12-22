"""A house look for sketches: a palette, a type scale, and the pieces a sheet of specimens is made of.

Nothing here is needed to draw. It is what a sketch reaches for when it
wants to look like the others without deciding every colour and size.

:data:`PALETTE`, :data:`SANS` and :data:`MONO` are the look as values, for
a graphics. For components, :func:`stage`, :func:`section`,
:func:`comparison`, :func:`figure`, :func:`well` and :func:`output` answer
elements of :mod:`sigil.elements`, and :data:`SHEET` is the sheet that
styles them, given to the tree they stand in. For a page of HTML,
:func:`page` is the frame and :data:`STYLESHEET` its CSS, in the same
names. :func:`source` reads the words a call is written in, to label what
it made with, and :func:`three_point` is the look's light, for a world.
"""

from .document import STYLESHEET, page, stylesheet
from .light import three_point
from .look import MONO, PALETTE, SANS, Palette
from .pieces import SHEET, comparison, figure, output, section, sheet, stage, well
from .source import source

__all__ = [
    "MONO", "PALETTE", "Palette", "SANS", "SHEET", "STYLESHEET", "comparison", "figure", "output", "page", "section",
    "sheet", "source", "stage", "stylesheet", "three_point", "well",
]
