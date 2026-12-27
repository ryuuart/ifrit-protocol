"""The pen of the sheet and its clock: the inks, a line, a word, a set text, and a loop of film frames."""

from collections.abc import Iterable, Sequence
from functools import cache

from sigil import Graphics, glyphs, kit, text
from sigil.signals import Readable, computed
from sigil.text import TextLayout

INK, ASH, RULE, RED, PAPER, CELL = (
    getattr(kit.PALETTE, name) for name in ("figure", "ash", "rule", "warm", "background", "cell"))
FAINT = "#b4ae9f"
PAINT = kit.PALETTE.sky                         # the second tone, for a letter that a move has painted: red is kept for what is now
RATE = 24                                       # frames a second, all over the sheet
STILL = 106                                     # the frame of the film that the still is taken on
FACE = dict(font_family=kit.SANS, font_weight=700)


def looped(film: Readable[int], length: int, still: int) -> Readable[int]:
    """A part of the sheet that begins again every ``length`` frames, and in the still is at its frame ``still``."""
    return computed(lambda: (film() - STILL + still) % length)


@cache
def lettering(words: str, size: float, **style) -> TextLayout:
    return text.layout(words, font_size=size, **FACE | style)


def letters(words: str, size: float, **style) -> tuple[glyphs.Piece, ...]:
    return glyphs.split(lettering(words, size, **style))


def stroked(pen: Graphics, color=INK, width: float = 1.0, dash: Sequence[float] = ()):
    """What is drawn next is a line."""
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(width)
    pen.stroke_dasharray(list(dash))


def filled(pen: Graphics, color=INK):
    """What is drawn next is a field."""
    pen.no_stroke()
    pen.fill(color)


def said(pen: Graphics, words: object, x: float, y: float, size: float = 10.5, color=INK, weight: int = 400, align: str = "left", face: str = kit.SANS):
    filled(pen, color)
    pen.text_align(align, "alphabetic")
    pen.text_style(font_family=face, font_size=size, font_weight=weight, font_variant_numeric="tabular-nums")
    pen.text(str(words), x, y)


def through(pen: Graphics, places: Iterable[tuple[float, float]]):
    """One line through some places."""
    pen.polygon(list(places), closed=False)


def bar(pen: Graphics, x: float, y: float, width: float, height: float, share: float, runs: bool | None = None):
    """A turn: an outline before it, red in it for as much of it as is over, and ink after. ``runs`` says that it is not over yet, on its last frame."""
    if share >= 1 and not runs:
        filled(pen, INK)
        pen.rect(x, y, width, height)
        return
    stroked(pen, FAINT, 0.7)
    pen.rect(x + 0.35, y + 0.35, width - 0.7, height - 0.7)
    if share > 0:
        filled(pen, RED)
        pen.rect(x, y, width * share, height)
