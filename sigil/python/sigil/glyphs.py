"""The parts of a set text, each drawn moved about a point of its own, and the moves type is known for.

:func:`split` parts a layout into its glyphs, words or lines, and a
:class:`Piece` is drawn where the layout has it, moved as a :class:`Move`
says about its centre, or about another ``transform_origin``. A move is a
value: two at once are added, and a part of one is it times a number, so
any function of time from :mod:`sigil.motion` drives one. ``enter``,
``wave`` and ``jitter`` answer the move a piece makes at a time, from its
index alone::

    for piece in glyphs.split(line):
        piece.draw(canvas, x, y, glyphs.enter(piece.index, time))

:func:`scramble` answers text instead of a move, for whatever sets text.
Nothing here keeps a clock: the same index and time answer the same.
"""

from __future__ import annotations

import math
import string
import unicodedata
from array import array
from bisect import bisect_right
from dataclasses import dataclass, replace
from functools import lru_cache
from itertools import groupby
from typing import Literal, Sequence

from . import _position as positions
from . import motion
from ._angle import read as read_angle
from ._checked import number
from ._native import Path
from .arrange import Rectangle
from .color import Color, in_range, rgba
from .draw import Graphics
from .geometry import Transform
from .motion.timeline import Origin
from .motion.values import finite, lasting
from .text import Glyph, PlacedGlyph, TextLayout

__all__ = ["Move", "Piece", "enter", "jitter", "scramble", "split", "wave"]


@dataclass(frozen=True, slots=True)
class Move:
    """How far from rest a piece is: carried, turned, scaled and skewed about a point of its own, and faded.

    ``translate``, ``rotate``, ``scale`` and ``opacity`` are CSS's
    properties of those names. The leans are inside the other three:
    ``skew`` is CSS's ``skew()``, along x and along y both at once, and
    ``skew_x`` and ``skew_y`` are its ``skewX()`` and ``skewY()`` one after
    the other, as an element takes them, which with both also widens the
    piece. An angle is a number of radians, or CSS's text for one such as
    ``"-8deg"``, which the move keeps as radians.
    """

    translate: tuple[float, float] = (0.0, 0.0)
    rotate: float | str = 0.0
    scale: float | tuple[float, float] = 1.0
    skew: tuple[float | str, float | str] = (0.0, 0.0)
    opacity: float = 1.0
    skew_x: float | str = 0.0
    skew_y: float | str = 0.0

    def __post_init__(self) -> None:
        for name in ("rotate", "skew_x", "skew_y"):
            object.__setattr__(self, name, read_angle(name, getattr(self, name)))
        across, down = self.skew
        object.__setattr__(self, "skew", (read_angle("skew", across), read_angle("skew", down)))

    def __add__(self, other: Move) -> Move:
        """Both moves at once: distances and angles add, scales and opacities multiply."""
        (across, down), (lean_x, lean_y) = self.translate, self.skew
        (wide, high), (other_wide, other_high) = _pair(self.scale), _pair(other.scale)
        return Move((across + other.translate[0], down + other.translate[1]), self.rotate + other.rotate,
                    (wide * other_wide, high * other_high),
                    (lean_x + other.skew[0], lean_y + other.skew[1]), self.opacity * other.opacity,
                    self.skew_x + other.skew_x, self.skew_y + other.skew_y)

    def __mul__(self, amount: float) -> Move:
        """This much of the move: none of it at 0, all of it at 1, the opposite way at -1, and never more than opaque."""
        wide, high = _pair(self.scale)
        return Move((self.translate[0] * amount, self.translate[1] * amount), self.rotate * amount,
                    (1.0 + (wide - 1.0) * amount, 1.0 + (high - 1.0) * amount),
                    (self.skew[0] * amount, self.skew[1] * amount), motion.clamp(1.0 + (self.opacity - 1.0) * amount),
                    self.skew_x * amount, self.skew_y * amount)


def _turned(move: Move) -> tuple[float, float, float, float]:
    """The turn of a move, times its scale, times its leans, as the first four coefficients of a transform."""
    cosine, sine = math.cos(move.rotate), math.sin(move.rotate)
    wide, high = _pair(move.scale)
    lean_x, lean_y = math.tan(move.skew[0]), math.tan(move.skew[1])
    across_x, across_y, down_x, down_y = 1.0, lean_y, lean_x, 1.0
    if move.skew_x or move.skew_y:
        then_x, then_y = math.tan(move.skew_x), math.tan(move.skew_y)
        down_x, down_y = down_x + across_x * then_x, down_y + across_y * then_x
        across_x, across_y = across_x + down_x * then_y, across_y + down_y * then_y
    return (cosine * wide * across_x - sine * high * across_y, sine * wide * across_x + cosine * high * across_y,
            cosine * wide * down_x - sine * high * down_y, sine * wide * down_x + cosine * high * down_y)


def _pair(scale: float | tuple[float, float]) -> tuple[float, float]:
    return (scale, scale) if isinstance(scale, (int, float)) else scale


@dataclass(frozen=True, slots=True)
class Piece:
    """Glyphs of a layout that move as one: the ``index``-th of the ``count`` it was split into.

    ``bounds`` is the room the piece takes in the layout, as tall as its line.
    ``word`` is which word of the text its first glyph is of, and
    ``index_in_word`` its place among the pieces of that word, both counted
    from 0, so that letters take turns inside a word that has a turn of its
    own: ``enter(piece.index_in_word, time - cues[piece.word])``.
    """

    layout: TextLayout
    glyphs: tuple[Glyph, ...]
    bounds: Rectangle
    index: int
    count: int
    word: int
    index_in_word: int

    def draw(self, graphics: Graphics, x: float = 0.0, y: float = 0.0, move: Move = Move(), *,
             fill: object = None, tint: Color | None = None,
             stroke: tuple[object, float] | Sequence[tuple[object, float]] | None = None,
             paint_order: Literal["normal", "fill", "stroke"] = "normal",
             transform_origin: str | tuple[float | str, float | str] = "center",
             font_variation_settings: str | None = None) -> None:
        """Draws the piece, moved, of a layout whose top left corner is at ``(x, y)``, in ``fill`` or the pen's.

        ``tint`` is a colour that multiplies all the piece is painted
        with, so a gradient keeps its shades and what is white in it
        becomes the colour.

        ``stroke`` outlines the piece, as CSS's ``-webkit-text-stroke``
        does: ``(paint, width)``, or a list of them with the first on top,
        with the join and the cap of the pen. The width is centred on the
        outline and moves with the letter, scale and all. By
        ``paint_order``, CSS's too, the stroke is over the fill, or with
        ``"stroke"`` under it. A ``fill`` of ``"transparent"`` leaves the
        stroke alone: draw every letter's that way first, and none lies
        over its neighbour's fill.

        ``transform_origin`` is the point of the piece's ``bounds`` that the
        turn, the scale and the skew hold still, as CSS writes it:
        ``"left bottom"``, ``"25% 100%"``, ``(0, 12)``, or one side with
        the other in the middle. ``"baseline"`` is the line the letters
        stand on, where a squashed letter keeps its foot.

        ``font_variation_settings`` moves the piece along the axes of a
        variable face, its stroke with it, as ``'"wght" 700'``. The room it
        and its neighbours take is what the text was set with.
        """
        if paint_order not in ("normal", "fill", "stroke"):
            raise ValueError(f"{paint_order!r} is not what a piece paints first: use normal, fill or stroke")
        strokes = _strokes(stroke)
        opacity = motion.clamp(move.opacity)
        if opacity == 0.0:
            return
        if opacity < 1.0:
            with graphics.layer(opacity=opacity):
                self.draw(graphics, x, y, replace(move, opacity=1.0), fill=fill, tint=tint, stroke=stroke,
                          paint_order=paint_order, transform_origin=transform_origin,
                          font_variation_settings=font_variation_settings)
            return
        pen = graphics if tint is None else _apart(graphics)
        if strokes and paint_order == "stroke":
            self._outline(pen, x, y, move, strokes, transform_origin, font_variation_settings)
        placed = self.placed(move, fill=fill, transform_origin=transform_origin,
                             font_variation_settings=font_variation_settings)
        pen.glyphs(self.layout, placed, x, y)
        if strokes and paint_order != "stroke":
            self._outline(pen, x, y, move, strokes, transform_origin, font_variation_settings)
        if tint is not None:
            graphics._in_its_colors(lambda: _tinted(graphics, pen, tint))

    def _outline(self, pen: Graphics, x: float, y: float, move: Move, strokes: list[tuple[object, float]],
                 origin: str | tuple[float | str, float | str], axes: str | None) -> None:
        """Strokes the outline of the piece, its paints laid from the pen's origin as those of its fill are."""
        outline = Path()
        for glyph in self.glyphs:
            try:
                drawn = self.layout.outline(glyph, font_variation_settings=axes)
                outline.extend(drawn.transformed((1.0, 0.0, 0.0, 1.0, glyph.x, glyph.y)))
            except ValueError:
                # A glyph that is a picture has no outline.
                continue
        first = len(pen.picture)
        with pen.state():
            pen.translate(x, y)
            pen.apply(self._carried(move, origin))
            pen.no_fill()
            pen.stroke(strokes)
            pen.path(outline)
        pen.picture.lay_paints(first, pen.transform.coefficients)

    def placed(self, move: Move = Move(), *, fill: object = None,
               transform_origin: str | tuple[float | str, float | str] = "center",
               font_variation_settings: str | None = None) -> list[PlacedGlyph]:
        """Where the move puts each glyph, for ``graphics.glyphs`` to draw. A placed glyph is not faded.

        ``transform_origin`` and ``font_variation_settings`` are read as :meth:`draw` reads them.
        """
        a, b, c, d, right, down = self._carried(move, transform_origin)
        return [PlacedGlyph(glyph.run, glyph.index, Transform((a, b, c, d, right + a * glyph.x + c * glyph.y,
                                                               down + b * glyph.x + d * glyph.y)), fill,
                            font_variation_settings)
                for glyph in self.glyphs]

    def _carried(self, move: Move, origin: str | tuple[float | str, float | str]) -> tuple[float, ...]:
        """The coefficients of the transform a move makes of the layout the piece is in."""
        a, b, c, d = _turned(move)
        held_x, held_y = self._held(origin)
        return (a, b, c, d, held_x + move.translate[0] - a * held_x - c * held_y,
                held_y + move.translate[1] - b * held_x - d * held_y)

    def _held(self, origin: str | tuple[float | str, float | str]) -> tuple[float, float]:
        """The point of the layout an origin names."""
        if origin == "center":
            middle = self.bounds.center
            return middle.x, middle.y
        across, down = _origin(origin, self.layout.vertical)
        baseline = self.layout.lines[self.glyphs[0].line].baseline
        return (baseline if across is None else self.bounds.x + positions._along(across, self.bounds.width),
                baseline if down is None else self.bounds.y + positions._along(down, self.bounds.height))


def _strokes(given: object) -> list[tuple[object, float]]:
    """What a piece is outlined with, the first on top: one paint and width, or a list of them, or nothing."""
    if given is None:
        return []
    listed = [given] if isinstance(given, tuple) and len(given) == 2 and hasattr(given[1], "__float__") else given
    if not isinstance(listed, (list, tuple)) or not all(
            isinstance(each, (list, tuple)) and len(each) == 2 and each[0] is not None
            and hasattr(each[1], "__float__") and 0.0 < float(each[1]) < math.inf for each in listed):
        raise ValueError(f"'stroke' is a paint and a width above 0, such as ('black', 5), or a list of them, not {given!r}")
    return list(listed)


def _apart(graphics: Graphics) -> Graphics:
    """A graphics of its own that draws as ``graphics`` does and is placed nowhere."""
    apart = Graphics(graphics.width, graphics.height)
    apart._state = graphics._state.alone(graphics._state.fill, None, 0.0)
    return apart


def _tinted(graphics: Graphics, drawn: Graphics, tint: Color) -> None:
    """Draws into ``graphics`` what ``drawn`` holds, every colour of it multiplied by ``tint``."""
    if drawn.picture.surfaces():
        raise ValueError("'tint' multiplies a colour, a gradient or an image, and not a composition a piece is painted "
                         "with")
    if isinstance(tint, (tuple, list)) and all(isinstance(part, (int, float)) for part in tint):
        in_range("'tint'", tint)
    try:
        channels = rgba(tint)
    except (TypeError, ValueError) as problem:
        raise type(problem)(f"'tint' is a colour, not {tint!r}: {problem}") from None
    graphics.picture.instances(drawn.picture, array("d", (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)),
                               graphics.transform.coefficients, tints=array("f", channels))


@lru_cache(maxsize=256)
def _origin(written: str | tuple[float | str, float | str], vertical: bool) -> tuple:
    """An origin as two places in a box, across then down, ``None`` for the one that is the baseline."""
    across, down = {"left", "right"}, {"top", "bottom"}
    (across if vertical else down).add("baseline")
    parts = tuple(written.split()) if isinstance(written, str) else written
    if len(parts) == 1:
        parts = ("center", *parts) if parts[0] in down else (*parts, "center")
    # Two names come in either order; beside a distance a name has to stand in its own place.
    if len(parts) == 2 and parts[0] in down | {"center"} and parts[1] in across | {"center"}:
        parts = parts[::-1]
    if len(parts) != 2 or parts[0] in down or parts[1] in across:
        raise ValueError(f"'transform_origin' is a place across and then one down, such as 'left bottom', "
                         f"not {written!r}")
    read = positions.origin("transform_origin", tuple(0.0 if part == "baseline" else part for part in parts),
                            relative=False)
    return tuple(None if part == "baseline" else place for part, place in zip(parts, read))


# What says which glyphs go together, in the order the text has them. All
# of them begin with the line, so a word broken over two lines is two pieces.
_TOGETHER = {
    "characters": lambda glyph: (glyph.line, glyph.cluster),
    "words": lambda glyph: (glyph.line, glyph.word),
    "lines": lambda glyph: (glyph.line,),
}


@lru_cache(maxsize=256)
def split(layout: TextLayout, by: Literal["characters", "words", "lines"] = "characters") -> tuple[Piece, ...]:
    """The pieces of a layout in the order of its text, the same ones each time it is asked.

    A letter and its marks are one piece, and so is a ligature. White
    space is in no piece and takes no index.
    """
    if by not in _TOGETHER:
        raise ValueError(f"{by!r} is not what a text splits by: use characters, words or lines")
    together: dict[tuple[int, ...], list[Glyph]] = {}
    for glyph in layout.glyphs:
        if not layout.text[glyph.character:glyph.character + 1].isspace():
            together.setdefault(_TOGETHER[by](glyph), []).append(glyph)
    rooms = _rooms(layout)
    pieces, place, word = [], 0, None
    for index, key in enumerate(sorted(together)):
        held = together[key]
        place, word = place + 1 if held[0].word == word else 0, held[0].word
        pieces.append(Piece(layout, tuple(held), _box(layout, held, rooms), index, len(together), word, place))
    return tuple(pieces)


def _rects(layout: TextLayout, start: int, end: int) -> list[Rectangle]:
    """The room in a layout of the characters from ``start`` up to ``end``: one box for each line they are on, as tall as that.

    Where letters of the other direction part them on a line there is one
    for each part. Letters drawn as one shape, as a ligature is, have an
    equal share of it each, and what is no letter by itself, such as an
    accent, has the letter it is on. White space a line was broken at takes
    no room.
    """
    if start == end:
        return []
    lines, on = layout.lines, {}
    for glyph in layout.glyphs:
        on.setdefault(glyph.line, []).append(glyph)
    rooms = _rooms(layout)
    begins = sorted({glyph.character for glyph in layout.glyphs})
    found = []
    for number, held in sorted(on.items()):
        line, stop = lines[number], len(layout.text)
        if line.start >= end or line.end <= start:
            continue
        if number + 1 < len(lines):
            stop = line.start + len(layout.text[line.start:line.end].rstrip())
        # Each cluster by where it begins and ends along the line, a letter with its marks.
        clusters: dict[int, tuple[float, float, int]] = {}
        for glyph in held:
            if glyph.character < stop:
                near, far = rooms[glyph.run, glyph.index] if rooms else (glyph.x, glyph.x + glyph.advance)
                least, most, _ = clusters.get(glyph.cluster, (near, far, 0))
                clusters[glyph.cluster] = min(near, least), max(far, most), glyph.character
        shares = []
        # In the order they stand in on the line.
        for _, (near, far, character) in sorted(clusters.items(), key=lambda each: (each[1][0], each[0])):
            after = bisect_right(begins, character)
            shares += _shares(layout.text, character, begins[after] if after < len(begins) else len(layout.text), near, far)
        for inside, part in groupby(shares, lambda share: start < share[1] and share[0] < end):
            if inside:
                _, _, nears, fars = zip(*part)
                near, along = min(nears), max(fars) - min(nears)
                found.append(Rectangle(line.left, near, line.width, along) if rooms else
                             Rectangle(near, line.top, along, line.bottom - line.top))
    return found


def _shares(text: str, start: int, stop: int, near: float, far: float) -> list[tuple[int, int, float, float]]:
    """The letters of a cluster in the order they stand in: the characters each is, from one up to another, and where it begins and ends.

    The cluster is what stands from ``near`` to ``far``, and none other begins before ``stop``.
    """
    letters, at = [start], start + 1
    # White space that was taken together, and the place of a box in the line, are no part of it.
    while at < stop and not (text[at].isspace() or text[at] == "\ufffc"):
        if not _goes_on(text, letters[-1], at):
            letters.append(at)
        at += 1
    if len(letters) == 1:
        return [(start, at, near, far)]
    share = (far - near) / len(letters)
    ends = [*letters[1:], at]
    if unicodedata.bidirectional(text[start]) in ("R", "AL"):
        letters.reverse()
        ends.reverse()
    return [(letter, letter_end, near + share * index, far if index == len(letters) - 1 else near + share * (index + 1))
            for index, (letter, letter_end) in enumerate(zip(letters, ends))]


def _goes_on(text: str, letter: int, at: int) -> bool:
    """Whether a character is part of the letter that began before it: a mark on it, or what is joined to it, as in an emoji."""
    character, before = text[at], text[at - 1]
    return (unicodedata.category(character) in ("Mn", "Mc", "Me", "Cf") or before == "\u200d" or unicodedata.combining(before) == 9
            or "\U0001f3fb" <= character <= "\U0001f3ff" or "\u1160" <= character <= "\u11ff"
            or letter == at - 1 and all("\U0001f1e6" <= each <= "\U0001f1ff" for each in (before, character)))


def _rooms(layout: TextLayout) -> dict[tuple[int, int], tuple[float, float]]:
    """How far down a column each glyph's room begins and ends, by its run and its place there. Of lines it is empty.

    A character that stands upright in a column has its origin on its own
    baseline, inside its room, so the layout says where each room is.
    """
    if not layout.vertical:
        return {}
    return {(run, index): room for (run, index, *_), room in zip(layout._native.glyphs(), layout._native.rooms())}


def _box(layout: TextLayout, glyphs: Sequence[Glyph], rooms: dict[tuple[int, int], tuple[float, float]]) -> Rectangle:
    line = layout.lines[glyphs[0].line]
    if layout.vertical:
        down = [rooms[glyph.run, glyph.index] for glyph in glyphs]
        top = min(start for start, _ in down)
        return Rectangle(line.left, top, line.width, max(end for _, end in down) - top)
    left = min(glyph.x for glyph in glyphs)
    return Rectangle(left, line.top, max(glyph.x + glyph.advance for glyph in glyphs) - left, line.bottom - line.top)


def enter(index: float, time: float, start: Move = Move((0.0, 24.0)), *,
          each: float | str | Sequence[float | str] | None = None, duration: float | str = "450ms",
          easing: str | motion.Easing = "expo-out", fade: float = 0.35, count: int | None = None,
          origin: Origin | float = "first", total: float | str | None = None) -> Move:
    """The move of piece ``index`` arriving from ``start``, each piece setting out ``each`` after the one before.

    ``each`` is 30ms where nothing is said, or a list of when the pieces
    set out, one time for each. ``total`` stands in its place: the time
    from the first piece setting out to the last, which with the ``count``
    of the pieces has any number of them set out in it.

    ``origin`` is the piece the others follow, as :func:`sigil.motion.stagger`
    has it, and all but the first and an index need the ``count`` of the
    pieces: ``enter(piece.index, time, count=piece.count, origin="center")``.

    A piece is not there until it sets out, and fades in over the first
    ``fade`` of its ``duration``, 0 to have it there from the first. With
    a ``duration`` of 0 the pieces appear one by one, as typed. ``time``
    is counted from when the first sets out; run it backwards for an exit.
    """
    finite(time=time)
    fade = number("fade", fade, "a share from 0 to 1", least=0.0, most=1.0)
    lasts = lasting("duration", duration)
    since = time - _opens(index, "30ms", each, total, count, origin)
    progress = motion.clamp(since / lasts) if lasts > 0.0 else float(since >= 0.0)
    if progress == 1.0:
        return Move()
    faded = Move(opacity=progress / fade if progress < fade else 1.0)
    return start * (1.0 - motion.ease(easing)(progress)) + faded


def wave(index: float, time: float, reach: Move = Move((0.0, 6.0)), *,
         each: float | str | Sequence[float | str] | None = None, frequency: float | None = None,
         period: float | str | None = None, count: int | None = None, origin: Origin | float = "first",
         total: float | str | None = None) -> Move:
    """The move of piece ``index`` swinging between ``reach`` and its opposite, ``each`` behind the one before.

    It swings once a second, or at the ``frequency`` or ``period`` given.
    ``each`` is 80ms where nothing is said. ``total`` stands in its place,
    how far the last piece is behind the first, and ``origin`` is where the
    wave sets out from, with the ``count`` of the pieces, as :func:`enter`
    takes them.
    """
    finite(time=time)
    behind = _opens(index, "80ms", each, total, count, origin)
    return reach * motion.sine(time - behind, frequency=frequency, period=period)


def _opens(index: float, usual: str, each: float | str | Sequence[float | str] | None, total: float | str | None,
          count: int | None, origin: Origin | float) -> float:
    """When a piece sets out: a stagger that runs forwards, ``usual`` between two pieces where nothing is said."""
    if each is None and total is None:
        each = usual
    elif isinstance(each, (int, float, str)):
        each = lasting("each", each)
    return motion.stagger(index, each, count=count, origin=origin, total=total)


def jitter(index: int, time: float, reach: Move = Move((2.0, 2.0), rotate=0.06), *, frequency: float = 12.0,
           seed: int | str = 0) -> Move:
    """The move of piece ``index`` trembling anywhere within ``reach``, apart from every other piece.

    It makes for a new place ``frequency`` times a second. At one ``time``
    it is a scatter that holds still, which is a ``start`` to enter from.
    """
    # Pieces read stretches of the same wander too far apart to be seen to follow each other.
    place = time * frequency + index * 4096.0

    def drawn(use: str, low: float = -1.0) -> float:
        return motion.noise(place, low, seed=f"{seed} {use}")

    (across, down), (lean_x, lean_y), scale = reach.translate, reach.skew, reach.scale
    if not isinstance(scale, (int, float)):
        scale = 1.0 + (scale[0] - 1.0) * drawn("wide"), 1.0 + (scale[1] - 1.0) * drawn("high")
    elif scale != 1.0:
        scale = 1.0 + (scale - 1.0) * drawn("scale")
    return Move((across and across * drawn("across"), down and down * drawn("down")),
                reach.rotate and reach.rotate * drawn("rotate"), scale,
                (lean_x and lean_x * drawn("lean x"), lean_y and lean_y * drawn("lean y")),
                1.0 + (reach.opacity - 1.0) * drawn("opacity", 0.0) if reach.opacity != 1.0 else 1.0,
                reach.skew_x and reach.skew_x * drawn("skew x"), reach.skew_y and reach.skew_y * drawn("skew y"))


def scramble(text: str, time: float, *, each: float | str | Sequence[float | str] | None = None,
             total: float | str | None = None, duration: float | str = "450ms",
             characters: str = string.ascii_uppercase + string.digits, frequency: float = 20.0,
             seed: int | str = 0, waiting: str | None = None, settle: float | tuple[float, float] = 1.0,
             origin: Origin | float = "first") -> str:
    """``text`` with every letter that has not settled yet replaced by chance from ``characters``.

    The first letter settles at ``duration`` and each after it ``each``
    later, 30ms where nothing is said, or the last of them a ``total``
    after the first, in step with :func:`enter`; until then it changes
    ``frequency`` times a second. ``origin`` is the letter the others
    follow, as :func:`sigil.motion.stagger` has it.

    A letter's turn begins at its place in the stagger and lasts for
    ``duration``. ``waiting`` is the character shown for it until then:
    ``" "`` leaves it blank, and without one every letter changes from the
    start. ``settle`` is how much of its
    ``duration`` a letter goes on changing for, and of two such shares
    chance gives each letter its own between them.

    White space and combining marks stay, and the length is the same. Set
    it in a fixed-width family, or the letters after one that changes move.
    """
    if not characters:
        raise ValueError("'characters' is what an unsettled letter is drawn from, and holds none")
    if waiting is not None and len(waiting) != 1:
        raise ValueError(f"'waiting' is the one character a letter is until its turn, not {waiting!r}")
    shares = tuple(settle) if isinstance(settle, (tuple, list)) else (settle, settle)
    if len(shares) != 2:
        raise ValueError(f"'settle' is a share of the duration or two of them, not {settle!r}")
    soonest, latest = (number("settle", share, "a share from 0 to 1", least=0.0, most=1.0) for share in shares)
    finite(time=time, frequency=frequency)
    lasts = lasting("duration", duration)
    changes = [not (character.isspace() or unicodedata.combining(character)) for character in text]
    count = sum(changes)
    turn = math.floor(time * frequency) * len(text)
    shown, index = [], 0
    for character, changing in zip(text, changes):
        if changing:
            opens = _opens(index, "30ms", each, total, count, origin)
            share = soonest if soonest == latest else motion.random(index, soonest, latest, seed=f"{seed} settle")
            if waiting is not None and time < opens:
                character = waiting
            elif time < lasts * share + opens:
                character = motion.random_item(turn + index, characters, seed=seed)
            index += 1
        shown.append(character)
    return "".join(shown)
