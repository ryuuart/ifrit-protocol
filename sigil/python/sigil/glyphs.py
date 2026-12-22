"""The parts of a set text, each drawn moved about its own centre, and the moves type is known for.

:func:`split` parts a layout into its glyphs, words or lines, and a
:class:`Piece` is drawn where the layout has it, moved as a :class:`Move`
says. A move is a value: two at once are added, and a part of one is it
times a number, so any function of time from :mod:`sigil.motion` drives
one. ``enter``, ``wave`` and ``jitter`` answer the move a piece makes at a
time, from its index alone::

    for piece in glyphs.split(line):
        piece.draw(canvas, x, y, glyphs.enter(piece.index, time))

:func:`scramble` answers text instead of a move, for whatever sets text.
Nothing here keeps a clock: the same index and time answer the same.
"""

from __future__ import annotations

import math
import string
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from typing import TYPE_CHECKING, Literal, Sequence

from . import motion
from .arrange import Rectangle
from .elements.transform import angle as read_angle
from .geometry import Transform
from .motion.values import finite
from .text import Glyph, Layout, Placed

if TYPE_CHECKING:
    from .draw import Graphics

__all__ = ["Move", "Piece", "enter", "jitter", "scramble", "split", "wave"]


@dataclass(frozen=True, slots=True)
class Move:
    """How far from rest a piece is: carried, turned, scaled and skewed about its own centre, and faded.

    ``translate``, ``rotate``, ``scale`` and ``opacity`` are CSS's
    properties of those names. ``skew`` leans the piece along x and along
    y, inside the other three. An angle is a number of radians, or CSS's
    text for one such as ``"-8deg"``, which the move keeps as radians.
    """

    translate: tuple[float, float] = (0.0, 0.0)
    rotate: float | str = 0.0
    scale: float | tuple[float, float] = 1.0
    skew: tuple[float | str, float | str] = (0.0, 0.0)
    opacity: float = 1.0

    def __post_init__(self) -> None:
        if isinstance(self.rotate, str):
            object.__setattr__(self, "rotate", read_angle("rotate", self.rotate))
        across, down = self.skew
        if isinstance(across, str) or isinstance(down, str):
            object.__setattr__(self, "skew", (read_angle("skew", across), read_angle("skew", down)))

    def __add__(self, other: Move) -> Move:
        """Both moves at once: distances and angles add, scales and opacities multiply."""
        (across, down), (lean_x, lean_y) = self.translate, self.skew
        (wide, high), (other_wide, other_high) = _pair(self.scale), _pair(other.scale)
        return Move((across + other.translate[0], down + other.translate[1]), self.rotate + other.rotate,
                    (wide * other_wide, high * other_high),
                    (lean_x + other.skew[0], lean_y + other.skew[1]), self.opacity * other.opacity)

    def __mul__(self, amount: float) -> Move:
        """This much of the move: none of it at 0, all of it at 1, the opposite way at -1, and never more than opaque."""
        wide, high = _pair(self.scale)
        return Move((self.translate[0] * amount, self.translate[1] * amount), self.rotate * amount,
                    (1.0 + (wide - 1.0) * amount, 1.0 + (high - 1.0) * amount),
                    (self.skew[0] * amount, self.skew[1] * amount), motion.clamp(1.0 + (self.opacity - 1.0) * amount))


def _pair(scale: float | tuple[float, float]) -> tuple[float, float]:
    return (scale, scale) if isinstance(scale, (int, float)) else scale


@dataclass(frozen=True, slots=True)
class Piece:
    """Glyphs of a layout that move as one: the ``index``-th of the ``count`` it was split into.

    ``box`` is the room the piece takes in the layout, as tall as its line.
    """

    layout: Layout
    glyphs: tuple[Glyph, ...]
    box: Rectangle
    index: int
    count: int

    def draw(self, graphics: Graphics, x: float = 0.0, y: float = 0.0, move: Move = Move(), *,
             paint: object = None) -> None:
        """Draws the piece, moved, of a layout whose top left corner is at ``(x, y)``, in ``paint`` or the fill."""
        opacity = motion.clamp(move.opacity)
        if opacity == 0.0:
            return
        placed = self.placed(move, paint=paint)
        if opacity == 1.0:
            graphics.glyphs(self.layout, placed, x, y)
        else:
            with graphics.layer(opacity=opacity):
                graphics.glyphs(self.layout, placed, x, y)

    def placed(self, move: Move = Move(), *, paint: object = None) -> list[Placed]:
        """Where the move puts each glyph, for ``graphics.glyphs`` to draw. A placed glyph is not faded."""
        cosine, sine = math.cos(move.rotate), math.sin(move.rotate)
        wide, high = _pair(move.scale)
        lean_x, lean_y = math.tan(move.skew[0]), math.tan(move.skew[1])
        # The turn, times the scale, times the lean.
        a, b = cosine * wide - sine * high * lean_y, sine * wide + cosine * high * lean_y
        c, d = cosine * wide * lean_x - sine * high, sine * wide * lean_x + cosine * high
        middle = self.box.center
        left, top = middle.x + move.translate[0], middle.y + move.translate[1]
        placed = []
        for glyph in self.glyphs:
            across, down = glyph.x - middle.x, glyph.y - middle.y
            where = Transform((a, b, c, d, left + a * across + c * down, top + b * across + d * down))
            placed.append(Placed(glyph.run, glyph.index, where, paint))
        return placed


# What says which glyphs go together, in the order the text has them. All
# of them begin with the line, so a word broken over two lines is two pieces.
_TOGETHER = {
    "glyphs": lambda glyph: (glyph.line, glyph.cluster),
    "words": lambda glyph: (glyph.line, glyph.word),
    "lines": lambda glyph: (glyph.line,),
}


@lru_cache(maxsize=256)
def split(layout: Layout, by: Literal["glyphs", "words", "lines"] = "glyphs") -> tuple[Piece, ...]:
    """The pieces of a layout in the order of its text, the same ones each time it is asked.

    A letter and its marks are one piece, and so is a ligature. White
    space is in no piece and takes no index.
    """
    if by not in _TOGETHER:
        raise ValueError(f"'{by}' is not what a text splits by: use glyphs, words or lines")
    together: dict[tuple[int, ...], list[Glyph]] = {}
    for glyph in layout.glyphs:
        if not layout.text[glyph.character:glyph.character + 1].isspace():
            together.setdefault(_TOGETHER[by](glyph), []).append(glyph)
    return tuple(Piece(layout, tuple(together[key]), _box(layout, together[key]), index, len(together))
                 for index, key in enumerate(sorted(together)))


def _box(layout: Layout, glyphs: Sequence[Glyph]) -> Rectangle:
    line = layout.lines[glyphs[0].line]
    if layout.vertical:
        top = min(glyph.y for glyph in glyphs)
        return Rectangle(line.left, top, line.width, max(glyph.y + glyph.advance for glyph in glyphs) - top)
    left = min(glyph.x for glyph in glyphs)
    return Rectangle(left, line.top, max(glyph.x + glyph.advance for glyph in glyphs) - left, line.bottom - line.top)


def enter(index: float, time: float, start: Move = Move((0.0, 24.0)), *, each: float | str = "30ms",
          duration: float | str = "450ms", easing: str | motion.Easing = "expo-out", fade: float = 0.35) -> Move:
    """The move of piece ``index`` arriving from ``start``, each piece setting out ``each`` after the one before.

    A piece is not there until it sets out, and fades in over the first
    ``fade`` of its ``duration``, 0 to have it there from the first. With
    a ``duration`` of 0 the pieces appear one by one, as typed. ``time``
    is counted from when the first sets out; run it backwards for an exit.
    """
    finite(index=index, time=time)
    since, lasts = time - motion.stagger(index, each), motion.seconds(duration)
    progress = motion.clamp(since / lasts) if lasts > 0.0 else float(since >= 0.0)
    if progress == 1.0:
        return Move()
    faded = Move(opacity=progress / fade if progress < fade else 1.0)
    return start * (1.0 - motion.ease(easing)(progress)) + faded


def wave(index: float, time: float, reach: Move = Move((0.0, 6.0)), *, each: float | str = "80ms",
         frequency: float | None = None, period: float | str | None = None) -> Move:
    """The move of piece ``index`` swinging between ``reach`` and its opposite, ``each`` behind the one before.

    It swings once a second, or at the ``frequency`` or ``period`` given.
    """
    finite(index=index, time=time)
    return reach * motion.sine(time - motion.stagger(index, each), frequency=frequency, period=period)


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
                1.0 + (reach.opacity - 1.0) * drawn("opacity", 0.0) if reach.opacity != 1.0 else 1.0)


def scramble(content: str, time: float, *, each: float | str = "30ms", duration: float | str = "450ms",
             characters: str = string.ascii_uppercase + string.digits, frequency: float = 20.0,
             seed: int | str = 0) -> str:
    """``content`` with every letter that has not settled yet replaced by chance from ``characters``.

    The first letter settles at ``duration`` and each after it ``each``
    later, in step with :func:`enter`; until then it changes ``frequency``
    times a second. White space stays, and the length is the same. Set it
    in a fixed-width family, or the letters after one that changes move.
    """
    if not characters:
        raise ValueError("'characters' is what an unsettled letter is drawn from, and holds none")
    finite(time=time, frequency=frequency)
    lasts, step = motion.seconds(duration), motion.seconds(each)
    turn = math.floor(time * frequency) * len(content)
    settled, index = [], 0
    for character in content:
        if character.isspace() or unicodedata.combining(character):
            settled.append(character)
            continue
        arrived = time >= lasts + index * step
        settled.append(character if arrived else motion.random_item(turn + index, characters, seed=seed))
        index += 1
    return "".join(settled)
