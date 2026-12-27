"""The pen of the sheet: its inks, a line, a field, a word, and what is said to a pen of a colour that is let through."""

from collections.abc import Iterable, Sequence

from sigil import Graphics, kit

INK, ASH, RULE, WARM, PAPER, ROSE, SKY = (
    getattr(kit.PALETTE, name) for name in ("figure", "ash", "rule", "warm", "background", "rose", "sky"))
FAINT = "#b4ae9f"


def stroked(pen: Graphics, color: str = INK, width: float = 1.0, dash: Sequence[float] = ()) -> None:
    """What is drawn next is a line."""
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(width)
    pen.stroke_dasharray(list(dash))


def filled(pen: Graphics, color: str = INK) -> None:
    """What is drawn next is a field."""
    pen.no_stroke()
    pen.fill(color)


def words(pen: Graphics, said: object, x: float, y: float, size: float = 10.5, color: str = INK, weight: int = 400,
          align: str = "left", face: str = kit.SANS) -> None:
    filled(pen, color)
    pen.text_align(align, "alphabetic")
    pen.text_style(font_family=face, font_size=size, font_weight=weight, font_variant_numeric="tabular-nums")
    pen.text(str(said), x, y)


def width_of(pen: Graphics, said: str, size: float = 10.5, weight: int = 600) -> float:
    pen.text_style(font_family=kit.SANS, font_size=size, font_weight=weight, font_variant_numeric="tabular-nums")
    return pen.text_layout(said).width


def noted(pen: Graphics, said: str, x: float, y: float, color: str = INK, align: str = "left", ground: str = PAPER, size: float = 10.5) -> None:
    """Words on a scrap of the ground, over whatever lines go by there."""
    wide = width_of(pen, said, size) + 6
    filled(pen, ground)
    pen.rect(x - 3 if align == "left" else x - wide + 3, y - size + 0.5, wide, size + 2.5)
    words(pen, said, x, y, size, color, 600, align)


def noted_beside(pen: Graphics, said: str, x: float, y: float, color: str = INK, left_y: float | None = None, off: float = 7) -> None:
    """Words at the right of a mark, and at the left of it, ``left_y`` down, while they would run off the edge there."""
    if x + off + width_of(pen, said) <= pen.width:
        noted(pen, said, x + off, y, color)
    else:
        noted(pen, said, x - off, y if left_y is None else left_y, color, "right")


def through(pen: Graphics, places: Iterable[tuple[float, float]]) -> None:
    """One line through some places, where there are two or more."""
    places = list(places)
    if len(places) > 1:
        pen.polygon(places, closed=False)


def dot(pen: Graphics, x: float, y: float, color: str = INK, radius: float = 3) -> None:
    """A row was made here."""
    filled(pen, color)
    pen.circle(x, y, radius)


def ring(pen: Graphics, x: float, y: float, color: str = INK, radius: float = 3.5) -> None:
    """A row was called back here before it had gone."""
    pen.fill(PAPER)
    pen.stroke(color)
    pen.stroke_width(1.5)
    pen.stroke_dasharray([])
    pen.circle(x, y, radius)


def bar(pen: Graphics, x: float, y: float, color: str = INK, half: float = 5, width: float = 2) -> None:
    """A row was let go of here."""
    stroked(pen, color, width)
    pen.line(x, y - half, x, y + half)
