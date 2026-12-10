"""Sigil's own components: a tree of elements laid out in boxes and painted by the drawing verbs.

An :class:`Element` is a description and draws nothing: a kind, children
and declarations. A :class:`Kind` is what an element is, and is open: the
box, text, canvas and image here are kinds written the way a sketch writes
its own. A component is any function that returns one. A
:class:`Composer` is where descriptions become boxes with places, and a
maker: a sketch hands it the whole tree in every ``draw`` and returns it,
and the composer keeps what did not change. ::

    box(
        text("Signal", size=24),
        row((text(channel.label, key=channel.id) for channel in channels), gap=8),
        padding=24, gap=12, fill="#101820", ink="#e6edf3",
    )

Three steps make a frame, with plain values between them. *Style*: each
element's declarations are resolved, the type and ink it does not state
coming from the element it is in. *Layout*: the boxes are laid out as flex
containers, grids and blocks, and every element is given a rectangle.
*Paint*: each element paints at its rectangle through a
:class:`~sigil.Graphics`. Because the steps are apart, a sketch can ask
where layout put an element, move it, or paint it itself, between one step
and the next.

Where elements stand is a :class:`Layout`'s to decide, and that is open
too: a composer is given its layout, and :class:`BoxLayout` is the one it
has when given none.

That layout is CSS's box model and its words: ``width``, ``padding``, ``gap``,
``flex_grow``, ``grid_template_columns`` and the rest, a number being a
length in the surface's units. This is not a page: there is no style sheet,
no cascade and no HTML here. A document styled by CSS is a
:class:`sigil.page.Page`.
"""

from .composer import Composer, Placed
from .element import Element, box, canvas, column, each, grid, image, row, text
from .kind import Kind
from .layout import BoxLayout, Layout, Place
from .style import INHERITED, LAYOUT, PAINT

__all__ = [
    "BoxLayout", "Composer", "Element", "INHERITED", "Kind", "LAYOUT", "Layout", "PAINT", "Place", "Placed",
    "box", "canvas", "column", "each", "grid", "image", "row", "text",
]
