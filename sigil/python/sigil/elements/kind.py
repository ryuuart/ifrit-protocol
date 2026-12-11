"""Kinds: what an element is.

A :class:`Kind` answers the three questions the tree asks of an
element: what its box is before anything is declared, how large its own
content is, and how it is painted. The kinds this package offers (a box,
text, a canvas, an image) are written against this interface and nothing
else, so a sketch that needs another kind writes one the same way::

    class Meter(Kind):
        name = "meter"
        layout = {"height": "8px"}
        declares = PAINT | {"level"}

        def paint(self, graphics, placed):
            super().paint(graphics, placed)
            x, y, width, height = placed.inner
            graphics.no_stroke()
            graphics.fill(placed.ink)
            graphics.rect(x, y, width * placed.element.own["level"], height)

    METER = Meter()

    def meter(level, **declared):
        return Element(METER, level=level, **declared)
"""

from __future__ import annotations

import math

from .. import _native
from .. import text as typesetting
from ..draw import Graphics
from ..painter import Painter
from . import paint as painting
from .style import PAINT

__all__ = ["BOX", "CANVAS", "GRID", "IMAGE", "Kind", "ROW", "TEXT"]

# The declarations of an element's that decide how its text is set.
_TYPE = frozenset(typesetting.STYLE) - {"color"}


class Kind:
    """What an element is: its box by default, the size of its content, and its painting.

    An instance is shared by every element of the kind and keeps nothing
    about any one of them. What it works out for one element it keeps in
    that element's ``placed.state``, which is emptied whenever
    :meth:`depends` changes its answer.
    """

    #: What the kind is called where an element is named to its author.
    name = "element"
    #: The layout settings every element of the kind starts from. A layout
    #: takes the ones it knows and passes over the rest, so a kind written
    #: with boxes in mind still mounts under a layout that has none.
    layout: dict = {}
    #: The declarations an element of the kind may state besides layout settings and type.
    declares: frozenset[str] = PAINT
    #: Whether the kind has content of its own whose size layout must ask for.
    measured = False

    def depends(self, placed) -> object:
        """What the size of the element's content depends on.

        The tree compares the answer with the last one: when it
        differs, the content is measured anew and ``placed.state`` starts
        empty.
        """
        return None

    def measure(self, placed, known_width: float | None, known_height: float | None,
                width: float, height: float) -> tuple[float, float]:
        """The size of the element's content, asked only of a kind that is :attr:`measured`.

        A known length is one layout has already decided. Otherwise the
        room on offer along an axis is a length, zero for the least the
        content can take, or infinity for all it wants.
        """
        return (0.0, 0.0)

    def paint(self, graphics: Graphics, placed) -> None:
        """Paints the element's own box, with the box's top left corner at the origin: its fill and its border."""
        painting.box(graphics, placed)

    def __repr__(self) -> str:
        return f"<kind {self.name}>"


class _Container(Kind):
    def __init__(self, name: str, **layout: str):
        self.name = name
        self.layout = layout


#: A box whose children stack downward.
BOX = _Container("box", display="flex", flex_direction="column")
#: A box whose children run across.
ROW = _Container("row", display="flex", flex_direction="row")
#: A box whose children fill the tracks it declares.
GRID = _Container("grid", display="grid")


class _Text(Kind):
    """Text set in the type the element inherits, broken at the width layout gives it."""

    name = "text"
    measured = True

    def depends(self, placed) -> object:
        inherited = placed.inherited
        style = {name: value for name, value in inherited.items() if name in _TYPE}
        return (placed.element.content, {**placed.element.options, "align": inherited["align"]}, style)

    def set(self, placed, width: float | None) -> typesetting.Layout:
        """The element's text broken at ``width``, set once for each width asked."""
        set_text = placed.state.get(width)
        if set_text is None:
            content, options, style = placed.depends
            set_text = placed.state[width] = typesetting.layout(content, width=width, **options, **style)
        return set_text

    def measure(self, placed, known_width, known_height, width, height):
        if known_width is not None:
            return (known_width, self.set(placed, known_width).height)
        set_text = self.set(placed, None if math.isinf(width) else width)
        longest = max((line.width for line in set_text.lines), default=0.0)
        # A whole number of units, so that a box rounded to the surface's
        # grid is never narrower than the lines set in it.
        return (math.ceil(longest), set_text.height)

    def paint(self, graphics, placed):
        painting.box(graphics, placed)
        x, y, width, _ = placed.inner
        graphics.no_stroke()
        graphics.fill(placed.ink)
        graphics.text_align("left", "top")
        graphics.text(self.set(placed, width), x, y)


class _Canvas(Kind):
    """An element drawn by a function of a graphics the size of its content."""

    name = "canvas"

    def paint(self, graphics, placed):
        painting.box(graphics, placed)
        x, y, width, height = placed.inner
        if width > 0 and height > 0:
            surface = Graphics(width, height)
            placed.element.content(surface)
            graphics.draw(surface.finish(), x, y)


class _Image(Kind):
    """An image, or what a maker makes, stretched over the element's content."""

    name = "image"
    measured = True

    @staticmethod
    def natural(source) -> tuple[float, float]:
        return (float(getattr(source, "width", 0.0)), float(getattr(source, "height", 0.0)))

    def depends(self, placed) -> object:
        return self.natural(placed.element.content)

    def measure(self, placed, known_width, known_height, width, height):
        natural_width, natural_height = placed.depends
        if known_width is not None and natural_width > 0:
            return (known_width, known_width * natural_height / natural_width)
        if known_height is not None and natural_height > 0:
            return (known_height * natural_width / natural_height, known_height)
        return (natural_width, natural_height)

    def paint(self, graphics, placed):
        painting.box(graphics, placed)
        x, y, width, height = placed.inner
        if width <= 0 or height <= 0:
            return
        source = placed.element.content
        is_maker = callable(getattr(source, "_paint", None))
        made = Painter.current().content(source) if is_maker else source
        if isinstance(made, _native.Image):
            graphics.image(made, x, y, width, height)
        elif isinstance(made, _native.Picture):
            natural_width, natural_height = placed.depends
            graphics.translate(x, y)
            if natural_width > 0 and natural_height > 0:
                graphics.scale(width / natural_width, height / natural_height)
            graphics.draw(made)
        else:
            raise TypeError(f"an image element shows an image or a maker, not {source!r}")


TEXT = _Text()
CANVAS = _Canvas()
IMAGE = _Image()
