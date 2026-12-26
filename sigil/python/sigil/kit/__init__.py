"""A house look for sketches: a palette, a type scale, and the pieces a sheet of specimens is made of.

Nothing here is needed to draw. It is what a sketch reaches for when it
wants to look like the others without deciding every colour and size.

The look is ink on warm paper, set in one family on twelve columns, with
heavy rules over the sections of a sheet and hairlines in its tables. It
has one accent, for what is live or spoken of. :data:`PALETTE`, :data:`SANS`
and :data:`MONO` are the look as values, for a graphics, and :data:`DARK`
its colours on a dark field, for what gives off light. For components,
every piece is a function that answers an element of :mod:`sigil.elements`:

- what frames a sheet: :func:`stage`, :func:`columns`, :func:`section`,
  :func:`comparison`, :func:`figure`, :func:`well`, :func:`panel`,
  :func:`title_card`, :func:`instrument` and :func:`thumbnail`;
- what shows values: :func:`numeral`, :func:`table`, :func:`chart`,
  :func:`output`, :func:`meter`, :func:`gauge`, :func:`dial`,
  :func:`scrollbar`, :func:`timeline`, :func:`strip`, :func:`legend` and
  :func:`console`, with :func:`tag` for the number a thing is spoken of by;
- what shows code: :func:`listing`, and :func:`source`, which reads the
  words a call is written in, to label what it made with;
- :func:`ticker`, a strip that runs past.

:data:`STYLESHEET` is the stylesheet that styles them, given to the tree
they stand in, :data:`PLAIN_STYLESHEET` the same with what a well holds at
its top left, and :func:`stylesheet` either in another palette or closer.
For a page of HTML, :func:`page` is the frame and :data:`PAGE_STYLESHEET`
its CSS, in the same names. For a world, :func:`studio` is a scene among
light panels, each a :class:`LightPanel`, with :func:`studio_lamps` and
:func:`studio_surroundings` for the half that lights and the half that is
mirrored, :func:`three_point` is bare lights and :func:`orbit_camera` a
camera that goes round its subject.
"""

from .chart import chart
from .dial import dial
from .document import PAGE_STYLESHEET, page, page_stylesheet
from .instrument import instrument, thumbnail
from .light import orbit_camera, three_point
from .look import DARK, MONO, PALETTE, SANS, Palette
from .numbers import numeral, table, tag
from .pieces import columns, comparison, figure, panel, section, stage, title_card, well
from .readings import console, gauge, legend, meter, output, scrollbar, timeline
from .sheets import PLAIN_STYLESHEET, STYLESHEET, stylesheet
from .source import listing, source
from .strip import strip
from .studio import LIGHT_PANELS, LightPanel, studio, studio_lamps, studio_surroundings
from .ticker import ticker

__all__ = [
    "DARK", "LIGHT_PANELS", "LightPanel", "MONO", "PAGE_STYLESHEET", "PALETTE", "PLAIN_STYLESHEET", "Palette", "SANS",
    "STYLESHEET", "chart", "columns", "comparison", "console", "dial", "figure", "gauge", "instrument", "legend", "listing",
    "meter", "numeral", "orbit_camera", "output", "page", "page_stylesheet", "panel", "scrollbar", "section", "source", "stage",
    "strip", "studio", "studio_lamps", "studio_surroundings", "stylesheet", "table", "tag", "three_point", "thumbnail", "ticker",
    "timeline", "title_card", "well",
]
