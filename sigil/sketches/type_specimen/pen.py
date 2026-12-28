"""The pen of the sheet: its inks, a word, a letter as an outline on its line, and a length that is measured."""

from functools import cache

from sigil import Graphics, Path, kit
from sigil.text import layout

INK, ASH, RULE, RED, ROSE, PAPER, CELL = (getattr(kit.PALETTE, name) for name in ("figure", "ash", "rule", "warm", "rose", "background", "cell"))


def filled(pen: Graphics, color: str) -> None:
    pen.no_stroke()
    pen.fill(color)


def stroked(pen: Graphics, color: str, width: float = 1.0, dash: tuple[float, ...] = ()) -> None:
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(width)
    pen.stroke_dasharray(dash or None)


def words(pen: Graphics, said: object, x: float, y: float, size: float = 11, color: str = INK, weight: int = 400, align: str = "left") -> None:
    """What is said beside a drawing, in the face of the look."""
    filled(pen, color)
    pen.text_align(align, "alphabetic")
    pen.text(str(said), x, y, font_family=kit.SANS, font_size=size, font_weight=weight, font_variant_numeric="tabular-nums",
             font_variation_settings="normal", letter_spacing=0)
    pen.text_align("left", "alphabetic")


@cache
def outline(said: str, spans: tuple = (), **style: object) -> Path:
    """The letters of a text as one outline, its left end at 0 and its line at 0, y down."""
    line = layout(said, spans=[(start, end, dict(own)) for start, end, own in spans], **style)
    return line.outline().transformed((1, 0, 0, 1, 0, -line.lines[0].baseline))


@cache
def width(said: str, **style: object) -> float:
    return layout(said, **style).width


def drawn(pen: Graphics, path: Path, x: float, y: float, scale: float = 1) -> None:
    """An outline with its line at a place, in the pen's own fill and stroke."""
    pen.path(path.transformed((scale, 0, 0, scale, x, y)))


def measured(pen: Graphics, x0: float, x1: float, y: float, color: str = RED, tick: float = 4, width: float = 1.2) -> None:
    """A level length from one place to another, with a tick across either end."""
    stroked(pen, color, width)
    pen.line(x0, y, x1, y)
    pen.line(x0, y - tick, x0, y + tick)
    pen.line(x1, y - tick, x1, y + tick)
