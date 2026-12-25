"""The calls that make elements: a box, a row and a grid of others, text, a canvas and an image.

Each gathers what it is given into an :class:`~sigil.elements.Element` of
its own kind. In the body of a component it answers the
:class:`~sigil.elements.thing.Thing` that is, which is there from then on
and is changed by assigning to it. A kind of a sketch's own is made by that
class itself, or by a function a sketch writes round it.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Hashable, Iterable, Mapping
from types import MappingProxyType
from typing import TYPE_CHECKING, Any, Literal, TypeAlias, Unpack

from sigil import io
from sigil.draw import Graphics
from sigil.glyphs import Move, Piece
from sigil.signals import Readable
from sigil.signals import owner as owners
from . import following
from . import span as spans
from .element import (
    _NO_OPTIONS, _TEXT_AS_UNASKED, Element, _described, _following, _Made, _new, _spanned, _undeclared,
)
from .keywords import BoxKeywords, Classes, ImageKeywords, Steps, TextKeywords, Words
from .kind import BOX, CANVAS, GRID, IMAGE, ROW, TEXT, _text_options
from .span import Span
from .thing import over

__all__ = ["box", "canvas", "column", "grid", "image", "row", "text"]

if TYPE_CHECKING:
    #: What an element may hold: another, text, a signal or a computed of either, or a list of any of them.
    Child: TypeAlias = "Element | Words | Iterable[Child]"
else:
    # It names itself, which nothing but a type checker works out.
    Child = Any


def box(*children: Child, key: Hashable | object = None, classes: Classes | object = None, paint: Steps | object = None,
        **declared: Unpack[BoxKeywords]) -> Element:
    """A box whose children stack downward."""
    place = owners._place
    if place is not None:
        place.making("box")
    if (not declared and paint is None and (classes is None or classes.__class__ is str)
            and (key is None or key.__class__ is str or key.__class__ is int)):
        for child in children:
            if child.__class__ is not _Made:
                break
        else:
            made = _undeclared(BOX, children, None, _NO_OPTIONS, key, classes)
            return made if place is None else over(made)
    made = _described(_new(Element), BOX, children, None, None, declared, paint, key, None, classes)
    return made if place is None else over(made)


#: A box whose children stack downward, named for what it does.
column = box


def row(*children: Child, key: Hashable | object = None, classes: Classes | object = None, paint: Steps | object = None,
        **declared: Unpack[BoxKeywords]) -> Element:
    """A box whose children run across."""
    place = owners._place
    if place is not None:
        place.making("row")
    made = _described(_new(Element), ROW, children, None, None, declared, paint, key, None, classes)
    return made if place is None else over(made)


def grid(*children: Child, key: Hashable | object = None, classes: Classes | object = None, paint: Steps | object = None,
         **declared: Unpack[BoxKeywords]) -> Element:
    """A box whose children fill the tracks ``grid_template_columns`` and ``grid_template_rows`` state."""
    place = owners._place
    if place is not None:
        place.making("grid")
    made = _described(_new(Element), GRID, children, None, None, declared, paint, key, None, classes)
    return made if place is None else over(made)


def text(*parts: Words, key: Hashable | object = None, classes: Classes | object = None, paint: Steps | object = None, text_wrap: str = "wrap",
         max_lines: int | None = None, text_overflow: str = "clip", writing_mode: str = "horizontal-tb",
         paragraph_spacing: float | str = 0.0, move: Callable[[Piece], Move | Mapping[str, object] | None] | None = None,
         by: Literal["characters", "words", "lines"] = "characters", **declared: Unpack[TextKeywords]) -> Element:
    """Text, set in the type and colour of the element it is in unless it states its own.

    ``parts`` are strings, numbers and what :func:`~sigil.elements.span` and
    :func:`~sigil.elements.ruby` make, read one after the other as one
    paragraph: a span sets its stretch in the type and colour it states, and
    a ruby has a short text set small beside its own. The text breaks into
    lines at the width layout gives it. ``text_wrap``, ``max_lines``,
    ``text_overflow``, ``writing_mode`` and ``paragraph_spacing`` are those
    of :func:`sigil.text.layout`, and are
    refused here when that would refuse them. ``text_align``,
    ``text_align_last``, ``text_justify`` and ``text_box_edge`` are its too,
    stated by the text or by any element it is in, and ``text_box_trim`` by
    the text, whose box is then as tall as its letters.

    Set in a vertical ``writing_mode`` the text stands in columns that
    break at the height layout gives it, and is as wide as its columns
    come to: an element that states a ``height`` is how such text is told
    where to break. Its columns run round what stands in their way as lines do.

    ``move`` paints the text piece by piece. It is a function given each
    :class:`sigil.glyphs.Piece` of it, and answers the
    :class:`sigil.glyphs.Move` that one makes from where it is set, a
    dictionary of what a piece's ``draw`` takes (``move``, ``fill``,
    ``tint``, ``stroke``, ``paint_order``, ``transform_origin``), or
    ``None`` for one that is left as it is set::

        text("arriving", move=lambda piece: glyphs.enter(piece.index, time))

    ``by`` says what a piece is: one of the ``"characters"``, of the
    ``"words"`` or of the ``"lines"``, as :func:`sigil.glyphs.split` parts
    a text. The text is set, measured and laid out as it stands still, and
    only its painting asks the function; the lines of a ``text_decoration``
    and the marks of a ``text_emphasis`` belong to no piece, and are not
    painted, and a text with a ruby in it is not painted so. A function is told from
    another by which it is, as a shape's is, so a text that moves is given
    a new one for each frame, such as a ``lambda`` written where the text
    is described: the same function, or the same method, is taken to
    answer what it did, and is not asked again.
    """
    place = owners._place
    if place is not None:
        place.making("text")
        if move is not None:
            owners.give(move)
    # Made here, so held as they are, read only; text set as it is unasked shares one set of them.
    options = (_TEXT_AS_UNASKED if (text_wrap == "wrap" and max_lines is None and text_overflow == "clip"
                                    and writing_mode == "horizontal-tb"
                                    and paragraph_spacing == 0.0 and paragraph_spacing is not False
                                    and move is None and by == "characters")
               else MappingProxyType(_text_options(text_wrap, max_lines, text_overflow, writing_mode, paragraph_spacing,
                                                  move, by)))
    if len(parts) == 1 and parts[0].__class__ is str:
        if (not declared and paint is None and options is _TEXT_AS_UNASKED
                and (classes is None or classes.__class__ is str)
                and (key is None or key.__class__ is str or key.__class__ is int)):
            made = _undeclared(TEXT, (), parts[0], options, key, classes)
            return made if place is None else over(made)
        made = _described(_new(Element), TEXT, None, parts[0], options, declared, paint, key, None, classes)
        return made if place is None else over(made)
    content = Span(*parts)
    if move is not None and spans.holds_ruby(content):
        raise TypeError("'move' paints a text piece by piece, and the annotation of a ruby belongs to no piece: "
                        "set the text with no ruby in it, or paint it with no 'move'")
    made = _spanned(content, options, declared, key, classes, paint)
    return made if place is None else over(made)


def canvas(draw: Callable[[Graphics], object] | Readable[Any], *, key: Hashable | object = None, classes: Classes | object = None,
           paint: Steps | object = None, **declared: Unpack[BoxKeywords]) -> Element:
    """An element drawn by ``draw(graphics)``, on a graphics the size layout gave its content.

    The graphics starts in the type and colour of the element: its fill is
    that colour, and it sets text in the family, the size and the rest that a
    text there would have. Everything else is as a new graphics has it.

    In a sketch that is a function, ``draw`` is called before the first
    picture and then only when a signal, a computed or the time it called
    has changed, or its size or that colour or type has. In one that is a
    class, and in a tree of your own, it is called for every picture.
    """
    place = owners._place
    if place is not None:
        place.making("canvas")
    if draw.__class__ in following.LIVE:
        made = _following(_described(_new(Element), CANVAS, None, draw, None, declared, paint, key, None, classes))
        return made if place is None else over(made)
    CANVAS.check_content(draw)
    if place is not None:
        owners.give(draw)
    made = _described(_new(Element), CANVAS, None, draw, None, declared, paint, key, None, classes)
    return made if place is None else over(made)


def image(source: Any, *, key: Hashable | object = None, classes: Classes | object = None, paint: Steps | object = None,
          **declared: Unpack[ImageKeywords]) -> Element:
    """An image, or what a maker makes, stretched over the element's content.

    With no size declared the element is as large as the source: an
    image's pixels, or the ``width`` and ``height`` a maker has; but
    where the box it is in stretches what it holds, as a box does across
    itself unless it says otherwise, the element is stretched to it, and
    keeps the source's shape. ``align_self="flex-start"`` on it, or
    ``align_items="flex-start"`` on the box, leaves it at the source's
    size. A composition has no size, and is made at that of the room the
    element declares.

    A picture file is given by its path, a relative one from the sketch's
    own file: ``image("harbour.jpeg")``. It is read here, once however many
    show it, and again by a call made after it has changed on disk. An array
    is read with :func:`sigil.io.image`, and so is a file that a signal is
    to hold; anything else is refused here.
    """
    place = owners._place
    if place is not None:
        place.making("image")
    if isinstance(source, (str, os.PathLike)):
        source = io.image(source)
    if source.__class__ in following.LIVE:
        made = _following(_described(_new(Element), IMAGE, None, source, None, declared, paint, key, None, classes))
        return made if place is None else over(made)
    IMAGE.check_content(source)
    made = _described(_new(Element), IMAGE, None, source, None, declared, paint, key, None, classes)
    return made if place is None else over(made)
