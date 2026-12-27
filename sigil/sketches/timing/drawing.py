"""The pen of the sheet: its inks, a line, a word, a curve, and the timing chart that an animator draws beside a key."""

from collections.abc import Callable, Iterable, Sequence

import numpy as np

from sigil import Graphics, kit

INK, ASH, RULE, WARM, PAPER, CELL, ROSE = (
    getattr(kit.PALETTE, name) for name in ("figure", "ash", "rule", "warm", "background", "cell", "rose"))
FAINT = "#b4ae9f"
RATE = 24                                       # exposures a second, all over the sheet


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


def words(pen: Graphics, said: object, x: float, y: float, size: float = 10.5, color=INK, weight: int = 400, align: str = "left", face: str = kit.SANS):
    filled(pen, color)
    pen.text_align(align, "alphabetic")
    pen.text_style(font_family=face, font_size=size, font_weight=weight, font_variant_numeric="tabular-nums")
    pen.text(str(said).replace("-", "−") if isinstance(said, (int, float)) else said, x, y)


def through(pen: Graphics, places: Iterable[tuple[float, float]]):
    """One line through some places."""
    pen.polygon(list(places), closed=False)


def ticks(pen: Graphics, shares: Iterable[float], x: float, y: float, along: float, long: float = 7, color=INK):
    """A level rule from 0 to 1 with a stroke at each share: where the thing stands on each frame, and nothing of when."""
    stroked(pen, color, 0.8)
    pen.line(x, y, x + along, y)
    pen.lines([(x + share * along, y, x + share * along, y + long) for share in shares])


def timing_chart(pen: Graphics, x: float, y: float, height: float, shares: Sequence[float], first: int, last: int | str, says: str = ""):
    """The chart of a move as it stands in the corner of a key: an upright, its keys ringed, a stroke for each drawing between them."""
    stroked(pen, INK, 1.1)
    pen.line(x, y, x, y + height)
    for share in shares:
        pen.line(x - 6, y + share * height, x + 6, y + share * height)
    for at, number in ((0, first), (1, last)):
        stroked(pen, INK, 1.6)
        pen.line(x - 11, y + at * height, x + 11, y + at * height)
        if isinstance(number, int):
            stroked(pen, INK, 1)
            pen.circle(x + 22, y + at * height, 9)
            words(pen, number, x + 22, y + at * height + 3.6, 9.5, INK, 700, "center")
        else:
            words(pen, number, x + 15, y + at * height + 3.6, 10.5, INK)
    if says:
        for row, line in enumerate(says.split("\n")):
            words(pen, line, x - 14, y + height * 0.5 + 13 * row, 10.5, ASH, align="right")


def fastest(move: Callable[[float], float]) -> float | None:
    """The greatest speed of a move over its way from 0 to 1, in times its average, or ``None`` where it is somewhere at once.

    No word of the library answers how fast a move is going, so it is found by
    differences. One that jumps is told by a step that does not shrink with
    the time it is given.
    """
    def steepest(count: int) -> tuple[float, float]:
        at = np.linspace(0, 1, count + 1)
        steps = np.abs(np.diff([move(float(share)) for share in at]))
        return float(steps.max()), float(steps.max()) * count

    coarse, fine = steepest(1800), steepest(7200)
    return None if fine[0] > 0.6 * coarse[0] and fine[1] > 2.2 * coarse[1] else fine[1]
