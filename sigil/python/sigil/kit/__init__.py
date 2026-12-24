"""A house look for sketches: a palette, a type scale, and the pieces a sheet of specimens is made of.

Nothing here is needed to draw. It is what a sketch reaches for when it
wants to look like the others without deciding every colour and size.

:data:`PALETTE`, :data:`SANS` and :data:`MONO` are the look as values, for
a graphics. For components, every piece is a function that answers an
element of :mod:`sigil.elements`:

- what frames a sheet: :func:`stage`, :func:`section`, :func:`comparison`,
  :func:`figure`, :func:`well`, :func:`panel`, :func:`title_card`,
  :func:`instrument` and :func:`thumbnail`;
- what shows values: :func:`output`, :func:`meter`, :func:`gauge`,
  :func:`scrollbar`, :func:`timeline`, :func:`legend` and :func:`console`;
- :func:`ticker`, a strip that runs past.

:data:`STYLESHEET` is the stylesheet that styles them, given to the tree
they stand in, :data:`PLAIN_STYLESHEET` the plainer look of a technical
sheet, and :func:`stylesheet` either in another palette or closer. For a
page of HTML, :func:`page` is the frame and :data:`PAGE_STYLESHEET` its CSS,
in the same names. :func:`source` reads the words a call is written in, to
label what it made with. For a world, :func:`three_point` is the look's
light and :func:`orbit_camera` a camera that goes round its subject.
"""

from .document import PAGE_STYLESHEET, page, page_stylesheet
from .instrument import instrument, thumbnail
from .light import orbit_camera, three_point
from .look import MONO, PALETTE, SANS, Palette
from .pieces import comparison, figure, panel, section, stage, title_card, well
from .readings import console, gauge, legend, meter, output, scrollbar, timeline
from .sheets import PLAIN_STYLESHEET, STYLESHEET, stylesheet
from .source import source
from .ticker import ticker

__all__ = [
    "MONO", "PAGE_STYLESHEET", "PALETTE", "PLAIN_STYLESHEET", "Palette", "SANS", "STYLESHEET", "comparison", "console",
    "figure", "gauge", "instrument", "legend", "meter", "orbit_camera", "output", "page", "page_stylesheet", "panel",
    "scrollbar", "section", "source", "stage", "stylesheet", "three_point", "thumbnail", "ticker", "timeline",
    "title_card", "well",
]
