"""Lettering: how the letters of a text element are painted once they are set.

They are filled with the element's ``color`` and outlined with the
``text_stroke``, one over the other as the ``paint_order`` says, and cast each
``text_shadow`` beneath them, a line in the shadow's colour under a line
and a letter under a letter.

A text that is given a ``move`` is painted piece by piece: a function is
handed each :class:`sigil.glyphs.Piece` of it, a letter unless ``by`` says
otherwise, and answers how that one is drawn. The text is set and measured
as it stands still, whatever its pieces do.
"""

from __future__ import annotations

import inspect
from collections.abc import Mapping
from contextlib import nullcontext
from typing import Callable

from sigil import color as colors
from sigil import glyphs
from sigil.draw import Graphics
from sigil.geometry import Transform
from . import border, ink
from .shadow import Shadow
from .stroke import Stroke, dashes, said

__all__ = ["READ", "ANSWERS", "draw"]

#: What the function that moves a text's pieces may answer for one: what a piece's ``draw`` takes, but where it stands.
ANSWERS = frozenset(inspect.signature(glyphs.Piece.draw).parameters) - {"self", "graphics", "x", "y"}

# The parts of a Stroke that say which stretch of an outline it is drawn along, and that lie to one side of it.
_ALONG = ("start", "end", "corners", "align")


# -- reading ----------------------------------------------------------------


def _is_width(part) -> bool:
    return hasattr(part, "__float__") or isinstance(part, str) and (
        part in border.WIDTHS or part[:1] in border.DIGITS and len(colors.parts(part)) == 1)


def _text_stroke(name: str, value) -> tuple[Stroke, ...]:
    """The line round each letter: a width and a colour in either order, a :class:`Stroke`, or ``"none"``.

    Answered as a tuple of one stroke with every part of it said, or of none.
    """
    if isinstance(value, str) and value.strip() == "none":
        return ()
    if isinstance(value, Stroke):
        for part in _ALONG:
            if getattr(value, part) is not None:
                raise ValueError(f"'{name}' runs all the way round each letter with the outline along its middle, so "
                                 f"its Stroke takes no {part!r}")
        ink.read(name, value.paint)
        return (said(value, {}),)
    listed = colors.parts(value) if isinstance(value, str) else value if isinstance(value, (tuple, list)) else (value,)
    widths = [part for part in listed if _is_width(part)]
    paints = [part for part in listed if not _is_width(part)]
    if len(widths) != 1 or len(paints) > 1:
        raise ValueError(f"'{name}' takes a width and a colour, such as '2px #000000' or (2, '#000000'), a Stroke, or "
                         f"'none', not {value!r}")
    paint = ink.read(name, paints[0]) if paints else ink.CURRENT
    return (said(Stroke(paint, border.width(name, widths[0])), {}),)


def _paint_order(name: str, value) -> str:
    """Whether letters are outlined over their fill, ``"normal"``, or under it, ``"stroke"``: what is named first is painted first."""
    parts = value.split() if isinstance(value, str) else ()
    if parts != ["normal"] and (not parts or len(set(parts)) != len(parts) or not {"fill", "stroke"}.issuperset(parts)):
        raise ValueError(f"'{name}' takes 'normal', 'fill' or 'stroke', whichever is painted first, not {value!r}")
    return "stroke" if parts[0] == "stroke" else "normal"


#: How each declaration of how letters are painted is read, by name.
READ = {"text_stroke": _text_stroke, "paint_order": _paint_order}


# -- painting ---------------------------------------------------------------


def draw(graphics: Graphics, placed, set_text, x: float, y: float) -> None:
    """Paints the letters of a text element, set as ``set_text``, with their top left corner at ``(x, y)``.

    What is behind the words of its spans is painted before, by whoever
    paints the element, and what the letters cast is on it.
    """
    inherited, options = placed.inherited, placed.element.options
    [stroke] = inherited.get("text_stroke", ()) or (None,)
    if stroke is not None and stroke.width <= 0.0:
        stroke = None
    under = inherited.get("paint_order") == "stroke"
    move = options["move"]
    if move is None:
        letters = _Still(set_text, stroke, under)
    else:
        letters = _Moved(set_text, move, options["by"], stroke, under)
    # Beneath the text, and beneath the shadows listed before it. A span's own colour casts the shadow's colour like
    # the rest.
    for shadow in reversed(inherited.get("text_shadow", ())):
        graphics._in_its_colors(lambda: _cast(graphics, letters, shadow, x, y))
    letters.draw(graphics, x, y, placed.color, False)


def _cast(graphics: Graphics, letters: _Still | _Moved, shadow: Shadow, x: float, y: float) -> None:
    """Paints one shadow of letters whose own top left corner is at ``(x, y)``."""
    with graphics.layer(blur=shadow.std_deviation) if shadow.blur > 0.0 else nullcontext():
        letters.draw(graphics, x + shadow.x, y + shadow.y, shadow.color, True)


class _Still:
    """A text painted as it was set."""

    __slots__ = ("set_text", "stroke", "under")

    def __init__(self, set_text, stroke: Stroke | None, under: bool):
        self.set_text, self.stroke, self.under = set_text, stroke, under

    def draw(self, graphics: Graphics, x: float, y: float, paint, cast: bool) -> None:
        """Paints it in ``paint``, which a span's own colour stands over unless what is painted is ``cast`` by the text."""
        where, outlined = graphics.transform @ Transform.translate(x, y), self.stroke is not None
        if outlined and self.under:
            self._outline(graphics, where, paint, cast)
        self.set_text._draw(graphics.picture, where, graphics._paint_of(paint), over_spans=cast)
        if outlined and not self.under:
            self._outline(graphics, where, paint, cast)

    def _outline(self, graphics: Graphics, where: Transform, paint, cast: bool) -> None:
        stroke = self.stroke
        line = paint if cast or stroke.paint == ink.CURRENT else stroke.paint
        graphics.picture.stroke(self.set_text.outline(), graphics._paint_of(line), stroke.width, where.coefficients,
                                stroke.linecap, stroke.linejoin, stroke.miterlimit, dashes(stroke), stroke.dashoffset)


class _Moved:
    """A text painted piece by piece, each as a function of it answers, which is asked once for each."""

    __slots__ = ("set_text", "stroke", "poses")

    def __init__(self, set_text, move: Callable, by: str, stroke: Stroke | None, under: bool):
        self.set_text, self.stroke = set_text, stroke
        unasked = {} if stroke is None else {"stroke": (stroke.paint, stroke.width)}
        if under:
            unasked["paint_order"] = "stroke"
        self.poses = [(piece, {**unasked, **_answered(move(piece))}) for piece in glyphs.split(set_text, by)]

    def draw(self, graphics: Graphics, x: float, y: float, paint, cast: bool) -> None:
        with graphics.state():
            # The paints of the pieces are laid from the corner of the text, as that of a text standing still is.
            graphics.translate(x, y)
            graphics.fill(paint)
            stroke = self.stroke
            if stroke is not None:
                graphics.stroke_linecap(stroke.linecap)
                graphics.stroke_linejoin(stroke.linejoin, stroke.miterlimit)
                graphics.stroke_dasharray(dashes(stroke), stroke.dashoffset)
            # Every letter's outline is beneath every letter's fill, or over it.
            under, filled, over = [], [], []
            for piece, given in self.poses:
                given = _in_paint(given, paint, cast)
                if "stroke" not in given or given.get("move", _REST).opacity < 1.0:
                    # A piece that is faded is faded with its outline, as one.
                    filled.append((piece, given))
                    continue
                outlined = {name: value for name, value in given.items() if name != "paint_order"}
                beneath = given.get("paint_order", "normal") == "stroke"
                (under if beneath else over).append((piece, {**outlined, "fill": "transparent"}))
                filled.append((piece, {name: value for name, value in outlined.items() if name != "stroke"}))
            for piece, given in under:
                piece.draw(graphics, **given)
            self._fill(graphics, filled)
            for piece, given in over:
                piece.draw(graphics, **given)

    def _fill(self, graphics: Graphics, filled: list) -> None:
        """Draws pieces in order, those that are glyphs put somewhere and nothing more in as few calls as they come to."""
        together: list = []
        for piece, given in filled:
            move = given.get("move", _REST)
            if move.opacity >= 1.0 and _PUT.issuperset(given):
                together += piece.placed(move, fill=given.get("fill"),
                                         transform_origin=given.get("transform_origin", "center"),
                                         font_variation_settings=given.get("font_variation_settings"))
                continue
            if together:
                graphics.glyphs(self.set_text, together)
                together = []
            piece.draw(graphics, **given)
        if together:
            graphics.glyphs(self.set_text, together)


# Where a piece is drawn that is not moved, and what is said of one that is glyphs put somewhere and nothing more.
_REST = glyphs.Move()
_PUT = frozenset({"move", "fill", "transform_origin", "font_variation_settings"})


def _answered(given) -> dict:
    """What the function that moves a text's pieces answered for one, as what the piece's ``draw`` is given."""
    if given is None:
        return {}
    if isinstance(given, glyphs.Move):
        return {"move": given}
    if not isinstance(given, Mapping):
        raise TypeError(f"a text's 'move' answers a sigil.glyphs.Move, a dictionary of what a piece's draw takes, or "
                        f"None, not {given!r}")
    unknown = given.keys() - ANSWERS
    if unknown:
        raise TypeError(f"a text's 'move' answers what a piece's draw takes, {', '.join(sorted(ANSWERS))}, and "
                        f"{sorted(map(str, unknown))[0]!r} is not one")
    drawn = {name: value for name, value in given.items() if value is not None}
    if not isinstance(drawn.get("move", _REST), glyphs.Move):
        raise TypeError(f"what a text's 'move' answers has a sigil.glyphs.Move under 'move', not {drawn['move']!r}")
    if "paint_order" in drawn:
        drawn["paint_order"] = _paint_order("paint_order", drawn["paint_order"])
    return drawn


def _in_paint(given: dict, paint, cast: bool) -> dict:
    """What a piece is drawn with where the text is painted in ``paint``, all of it where that is ``cast`` by the text."""
    if cast:
        given = {name: value for name, value in given.items() if name != "tint"}
        given["fill"] = paint
    elif isinstance(given.get("fill"), str) and given["fill"].strip().lower() == ink.CURRENT:
        # Every letter is in its colour already, that of a span of its own among them.
        given = {name: value for name, value in given.items() if name != "fill"}
    lines = [(paint if cast or line == ink.CURRENT else line, width) for line, width in glyphs._strokes(given.get("stroke"))]
    if lines:
        return {**given, "stroke": lines}
    return {name: value for name, value in given.items() if name not in ("stroke", "paint_order")}
