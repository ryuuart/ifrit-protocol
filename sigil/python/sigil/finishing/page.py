"""A tree printed: the marks of its elements filled by their colours, each with what its finish comes to.

A tree is painted once for every drawing of a sheet, and in each its
colours stand for other amounts. What a tree keeps of its own painting is
in the colours it states, so its elements are gone through here, one in
another and back to front, each where its tree has it stand. What each
draws is what its own painting draws, with a pen that puts an amount
wherever a colour is named: that lists the marks of a box and those under
the letters of a text, each with the paints it is in. A mark in no plain
colour, a picture or a gradient, a shadow, and what an effect makes of an
element and all in it, is printed as it is, in ink.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from contextlib import nullcontext
from typing import TypeAlias

from sigil import color as colors
from sigil._native import Path
from sigil.draw import Graphics
from sigil.elements import filtering, paint as painting
from sigil.elements.decorating import AROUND
from sigil.elements.drawing import _placing
from sigil.elements.kind import CANVAS, TEXT
from sigil.elements.placed import Placed
from sigil.elements.span import flat
from sigil.elements.tree import Tree
from sigil.signals import owner as owners
from .amounts import Bounds, Over
from .finish import OWN

__all__ = ["Swatch", "print_page", "swatch"]

#: A colour as what tells one ink of a page from another: its channels and its alpha in 256 levels.
Swatch: TypeAlias = tuple[int, int, int, int]

_NOTHING = "transparent"
# Further than anything on a page reaches, whichever box the pen stands in.
_EVERYWHERE = Path.rect(-20000, -20000, 40000, 40000)


def swatch(color) -> Swatch | None:
    """The ink a paint is, or ``None`` for one that is no plain colour."""
    if not isinstance(color, str) and not (isinstance(color, (tuple, list)) and all(hasattr(each, "__float__") for each in color)):
        return None
    try:
        red, green, blue, alpha = (round(255 * each) for each in colors.rgba(color))
    except (TypeError, ValueError):
        return None
    return (red, green, blue, alpha)


def print_page(pen: Graphics, tree: Tree, paints: Mapping) -> set[Swatch]:
    """Fills every mark of a tree, laid out as it is now, with what ``paints`` has for its colour, and answers the colours met."""
    met: set[Swatch] = set()
    if tree.root is not None:
        printing = _Pen(tree.width, tree.height, paints, met)
        _element(printing, tree.root)
        pen.draw(printing)
    return met


class _Pen(Graphics):
    """A pen that fills with an amount wherever it is told a colour."""

    def __init__(self, width: float, height: float, paints: Mapping | None, met: set[Swatch]):
        super().__init__(width, height)
        #: Every colour it was told.
        self.met = met
        #: What each ink is filled with, or ``None`` while the pen draws in the colours it is told.
        self.paints = paints
        #: The box a paint that runs from side to side is laid over.
        self.over = (0.0, 0.0, width, height)

    def amount(self, color):
        """What stands for a colour: its finish's paint, or what an ink of no finish has, as much as it covers."""
        found = swatch(color)
        if found is not None and found[3]:
            self.met.add(found)
        if found in self.paints:
            paint = self.paints[found]
            return _NOTHING if paint is None else color if paint == OWN else self.laid(paint)
        return self.inked(color)

    def inked(self, color):
        """What an ink of no finish has, as much as a colour covers."""
        rest = self.paints[None]
        if rest == OWN:
            return color
        found = swatch(color)
        return _NOTHING if rest is None else colors.with_alpha(rest, 1.0 if found is None else found[3] / 255)

    def laid(self, paint):
        """A paint as this pen takes it, one that runs from side to side laid over the box the pen is in."""
        return paint.over(self.over) if isinstance(paint, Over) else paint

    def _ink(self, paint):
        if self.paints is None or paint is None:
            return paint
        # An amount is laid from the corner the pen is at and as large as the sheet, not made to the size of a mark, so
        # that a grain is as fine in a small one and leaf is as large.
        return self._made_whole(self.amount(paint))

    def _in_its_colors(self, draw: Callable[[], object]) -> None:
        """Has what ``draw`` draws printed in ink, as it is: in its own colours, or filled with what ink has."""
        rest, paints = (OWN if self.paints is None else self.paints[None]), self.paints
        if rest is None:
            return
        with nullcontext() if rest == OWN else self.layer():
            self.paints = None
            try:
                draw()
            finally:
                self.paints = paints
            if rest != OWN:
                self.over_all(rest)

    def over_all(self, paint) -> None:
        """Fills all that the layer the pen is in holds so far."""
        with self.state(), self.layer(blend_mode="source-in"):
            self.no_stroke()
            self.picture.fill(_EVERYWHERE, self._made_whole(self.laid(paint)), self.transform.coefficients)

    def layer(self, *, shadow: tuple | None = None, **said):
        if shadow is not None and self.paints is not None:
            # What casts it is printed in its finishes, so its colour alone is that of an ink.
            *cast, color = shadow
            shadow = (*cast, self.inked(color))
        return Graphics.layer(self, shadow=shadow, **said)

    # What puts down something that was drawn already, whose colours are no longer told, or a colour for each of many.

    def image(self, *given, **named) -> None:
        self._in_its_colors(lambda: Graphics.image(self, *given, **named))

    def draw(self, *given, **named) -> None:
        self._in_its_colors(lambda: Graphics.draw(self, *given, **named))

    def _compose(self, *given) -> None:
        self._in_its_colors(lambda: Graphics._compose(self, *given))

    def lines(self, ends, *, stroke=None, **named) -> None:
        def draw() -> None:
            Graphics.lines(self, ends, stroke=stroke, **named)

        draw() if stroke is None else self._in_its_colors(draw)

    def instances(self, mark, position, *, fill=None, stroke=None, tint=None, **named) -> None:
        def draw() -> None:
            Graphics.instances(self, mark, position, fill=fill, stroke=stroke, tint=tint, **named)

        if isinstance(mark, Path) and fill is None and stroke is None and tint is None:
            draw()
        else:
            self._in_its_colors(draw)


def _element(pen: _Pen, placed: Placed) -> None:
    """Prints an element and what it holds, with the pen at the corner of the box it is in."""
    _, standing, _, opacity, blend, blur, hidden = _placing(placed)
    if hidden or opacity <= 0.0:
        return
    if blend != "normal" or blur > 0.0 or filtering.alters(placed.own):
        around = (0.0, 0.0) if placed.parent is None else placed.parent.origin
        pen._in_its_colors(lambda: painting.subtree(pen, placed, around))
        return
    place = placed.place
    with pen.state(), pen.layer(opacity=opacity) if opacity < 1.0 else nullcontext():
        pen.apply(standing)
        pen.over = (0.0, 0.0, place.width, place.height)
        steps = painting.USUAL if placed.element.painters is None else placed.element.painters
        named = painting._named(steps)
        for step in steps:
            with pen.state():
                _step(pen, placed, step)
        if painting.children not in named:
            _children(pen, placed)
        pen.over = (0.0, 0.0, place.width, place.height)
        painting._over(pen, placed, named)


def _step(pen: _Pen, placed: Placed, step: painting.Step) -> None:
    printed = _STEPS.get(step)
    if printed is not None:
        printed(pen, placed)
    elif painting.children in painting._named((step,)) or getattr(step, "paints_children", False):
        raise ValueError(f"{placed.element!r} is painted by a step that paints what it holds in a way of its own, and what "
                         f"was painted so has no colours to tell its finishes by: list paint.children among its 'paint', "
                         f"or give the whole tree one finish, sheet((tree, FOIL))")
    else:
        painting.started(pen, placed)
        owners.run(owners.DRAWING, step, pen, placed)


def _children(pen: _Pen, placed: Placed) -> None:
    held = sorted(placed.children, key=lambda child: child.place.z_index)
    with pen.layer(clip=painting._cut(placed)) if held and any(painting.clips(placed)) else nullcontext():
        for child in held:
            _element(pen, child)


def _box(pen: _Pen, placed: Placed) -> None:
    """An element's shadow, its background and its border."""
    _mark(pen, painting._marks(placed))


def _mark(pen: _Pen, marks) -> None:
    """Prints marks one over another: those in a plain colour by it, and any other as it is."""
    for paints, draw in marks:
        if any(swatch(each) is not None for each in paints):
            draw(pen)
        else:
            pen._in_its_colors(lambda: draw(pen))


def _content(pen: _Pen, placed: Placed) -> None:
    kind = placed.element.kind
    painting.started(pen, placed)
    if kind is TEXT:
        _text(pen, placed)
    elif kind is CANVAS:
        x, y, width, height = placed.inner
        if width > 0 and height > 0:
            surface = _Pen(width, height, pen.paints, pen.met)
            painting.started(surface, placed)
            owners.run(owners.DRAWING, placed.element.content, surface)
            Graphics.draw(pen, surface, x, y)
    else:
        owners.run(owners.DRAWING, kind.paint, pen, placed)


def _text(pen: _Pen, placed: Placed) -> None:
    """A text, each of its spans filled by the colour it states."""
    set_text, x, y = TEXT.placed(placed)
    _mark(pen, TEXT._beneath(placed, set_text, x, y))
    source = TEXT._written(placed)
    # The lines handed to the text are spans over all of it, before its own, and state no colour.
    unsaid = (None,) * len(source.inherited.get(AROUND, ()))
    stretches = flat(source.shows)[1]
    inks = [style.get("color") for _, _, style in stretches]
    laid: dict[Swatch, object] = {}
    filled: list = []
    for each in inks:
        found = None if each is None else swatch(each)
        paint = None if each is None else pen.amount(each)
        if found in pen.paints:
            paint = pen.paints[found]
        paint = each if paint == OWN else paint
        if each is not None and paint is not None and swatch(paint) is None:
            # A span takes a colour and nothing else, so what runs over it is laid through its letters.
            laid[found], paint = paint, None
        filled.append(None if each is None else _NOTHING if paint is None else paint)
    TEXT._letters(pen, source, set_text._with_span_colors([*unsaid, *filled]) if any(inks) else set_text, x, y)
    whole = pen.over
    for found, paint in laid.items():
        through = [None if each is None else "black" if swatch(each) == found else _NOTHING for each in inks]
        with pen.state(), pen.layer():
            paints, pen.paints = pen.paints, {None: None}
            try:
                TEXT._letters(pen, source, set_text._with_span_colors([*unsaid, *through]), x, y)
            finally:
                pen.paints = paints
            with pen.state():
                pen.translate(x, y)
                pen.over = _reached(set_text, stretches, found) or whole
                pen.over_all(paint)
        pen.over = whole


def _reached(set_text, stretches, found: Swatch) -> Bounds | None:
    """The box round the letters that spans have in one colour, from the corner of the text: what runs from side to side
    runs over them, so that an initial leans as a letter and not as the part of a paragraph it is."""
    letters = Path()
    for glyph in set_text.glyphs:
        inks = [style["color"] for start, end, style in stretches if start <= glyph.character < end and "color" in style]
        if inks and swatch(inks[-1]) == found:
            letters.extend(set_text.outline(glyph).transformed((1, 0, 0, 1, glyph.x, glyph.y)))
    bounds = letters.bounds()
    return bounds if bounds[2] > 0 and bounds[3] > 0 else None


#: The steps of an element's painting that are printed here in place of the ones by the same names.
_STEPS = {painting.box: _box, painting.content: _content, painting.children: _children}
