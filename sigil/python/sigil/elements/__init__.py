"""Sigil's own components: a tree of elements laid out in boxes and painted by the drawing verbs.

An :class:`Element` is a description and draws nothing: a kind, children
and declarations. A :class:`Kind` is what an element is, and is open: the
box, text, canvas and image here are kinds written the way a sketch writes
its own. A component is any function that returns one. A
:class:`Tree` is where descriptions become boxes with places, and a
maker: a sketch returns the whole description from every ``draw``, which
is rendered into the tree the sketch is lent, and the tree keeps what did
not change. ::

    box(
        text("Signal", font_size=24),
        row((text(channel.label, key=channel.id) for channel in channels), gap=8),
        padding=24, gap=12, background="#101820", color="#e6edf3",
    )

Three steps make a frame, with plain values between them. *Style*: each
element's declarations are resolved, the rules of the stylesheets in force
that match it beneath its own keywords, and the type and colour neither
states coming from the element it is in. *Layout*: the boxes are laid
out as flex containers, grids and blocks, and every element is given a
rectangle. *Paint*: each element paints at its rectangle through a
:class:`~sigil.Graphics`: its shadows, background and border, its content,
then what it holds, moved by its transform and composited as one group when it
is faded, blended, blurred, filtered or masked. The shadows, background and
border follow the element's outline, which is its box unless it declares a
``border_shape``, and each is a step of :mod:`sigil.elements.paint` that an
element's ``paint`` list states, replaces or adds to. Because the steps are
apart, a sketch can ask where layout put an element, move it, or paint it
itself, between one step and the next.

Where elements stand is a :class:`Layout`'s to decide, and that is open
too: a tree is given its layout, and :class:`BoxLayout` is the one it
has when given none.

That layout is CSS's box model and its words: ``width``, ``padding``, ``gap``,
``flex_grow``, ``grid_template_columns`` and the rest, a number being a
length in the surface's units, and text naming its unit as CSS does:
``"12pt"``, ``"1.5em"``, ``"0.75rem"``. The words are the layout's, not the
element's: an element keeps them as written, each layout states the
settings it takes, and another layout takes others.

A :class:`Stylesheet` of rules styles elements the way a stylesheet does: an
element carries ``classes``, a :func:`rule` states declarations for the
elements its selector matches (a kind name, ``*``, classes and
``:root``), and a stylesheet given to a tree or to any element applies to it
and everything in it. ::

    Tree(480, 180, stylesheet=[rule(":root", font_family="Inter", font_size="16pt"), rule(".title", font_size=32)])
    text("Signal", classes="title")

A value many declarations share is a variable, CSS's custom property: an
element or a rule states ``variables``, and :func:`var` takes one wherever
a declaration takes a value, in that element or in anything in it. ::

    box(text("Signal", color=var("accent")), variables=dict(accent="#61d9cc"))

A declaration may take time to change, as CSS has it: a ``transition``
moves what it names on the clock of the frames a tree is painted in, a
``starting_style`` is what an element enters from, and an
``ending_style`` what it changes to before it is let go. ::

    rule(".card", transition="300ms ease-out", starting_style=dict(opacity=0), ending_style=dict(opacity=0))

This is not a page: rules are Python values, their selectors name the
element alone, never where it stands among others, and there is no
HTML here. A document styled by CSS is a :class:`sigil.page.Page`.
"""

from . import paint
from .tree import Tree
from .counts import Counts
from .element import Element
from .fill import conic_gradient, linear_gradient, radial_gradient
from .kind import Kind
from .layout import LAYOUT, BoxLayout, BoxSettings, Layout
from .making import box, canvas, column, grid, image, row, text
from .placed import Place, Placed
from .shadow import Shadow
from .stylesheet import Rule, Stylesheet, rule
from .span import Ruby, Span, ruby, span
from .stroke import Stroke
from .style import INHERITED, PAINT
from .variable import var

__all__ = [
    "BoxLayout", "BoxSettings", "Counts", "Tree", "Element", "INHERITED", "Kind", "LAYOUT", "Layout", "PAINT", "Place",
    "Placed", "Ruby", "Rule", "Shadow", "Span", "Stroke", "Stylesheet", "box", "canvas", "column", "conic_gradient",
    "grid", "image", "linear_gradient", "paint", "radial_gradient", "row", "ruby", "rule", "span", "text", "var",
]
