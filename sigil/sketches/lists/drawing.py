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


def noted(pen: Graphics, said: str, x: float, y: float, color: str = INK, align: str = "left") -> None:
    """Words on a scrap of the ground, over whatever lines go by there."""
    pen.text_style(font_family=kit.SANS, font_size=10.5, font_weight=600)
    wide = pen.text_layout(said).width + 6
    filled(pen, PAPER)
    pen.rect(x - 3 if align == "left" else x - wide + 3, y - 10, wide, 13)
    words(pen, said, x, y, 10.5, color, 600, align)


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
