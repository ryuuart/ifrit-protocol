"""The pen of the sheet: its inks, a line, a field, a word, an arrowhead, a chair, and metres of the house taken to units of the page."""

from collections.abc import Iterable, Sequence
from typing import NamedTuple

from sigil import Graphics, Path, kit
from sigil.arrange import Placement, on_path
from sigil.geometry import Transform

INK, ASH, RULE, WARM, PAPER, ROSE, SKY, CELL = (
    getattr(kit.PALETTE, name) for name in ("figure", "ash", "rule", "warm", "background", "rose", "sky", "cell"))
MID, PALE = "#837d70", "#b7b1a3"                # chairs that see less, and least
CLEAR, FLOW = "#ddd7c8", "#5f5a4e"              # the width a way is kept clear for, and what goes along it


class Map(NamedTuple):
    """Where 0, 0 of a drawing in metres stands in its box, and how many units of the page a metre is."""

    x: float
    y: float
    scale: float

    def at(self, x: float, y: float) -> tuple[float, float]:
        return self.x + x * self.scale, self.y + y * self.scale

    def place(self, place: tuple) -> Placement:
        return Placement(*self.at(*place[:2]), place[2] if len(place) > 2 else 0.0)

    @property
    def transform(self) -> Transform:
        return Transform.translate(self.x, self.y) @ Transform.scale(self.scale)

    def path(self, path: Path) -> Path:
        return path.transformed(self.transform)


def stroked(pen: Graphics, color: str = INK, width: float = 1.0, dash: Sequence[float] = (), cap: str = "butt") -> None:
    """What is drawn next is a line."""
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(width)
    pen.stroke_linecap(cap)
    pen.stroke_dasharray(list(dash))


def filled(pen: Graphics, color: str = INK) -> None:
    """What is drawn next is a field."""
    pen.no_stroke()
    pen.fill(color)


def words(pen: Graphics, said: object, x: float, y: float, size: float = 10.5, color: str = INK, weight: int = 400, align: str = "left",
          baseline: str = "alphabetic", face: str = kit.SANS) -> None:
    filled(pen, color)
    pen.text_align(align, baseline)
    pen.text_style(font_family=face, font_size=size, font_weight=weight, font_variant_numeric="tabular-nums")
    pen.text(str(said), x, y)


def width_of(pen: Graphics, said: str, size: float = 10.5, weight: int = 400) -> float:
    pen.text_style(font_family=kit.SANS, font_size=size, font_weight=weight, font_variant_numeric="tabular-nums")
    return pen.text_layout(said).width


def noted(pen: Graphics, said: object, x: float, y: float, size: float = 10.5, color: str = INK, weight: int = 600, ground: str = PAPER) -> None:
    """Words in the middle of a scrap of the ground, over whatever lines go by there."""
    wide = width_of(pen, str(said), size, weight) + 6
    filled(pen, ground)
    pen.rect(x - wide / 2, y - size * 0.62 - 1, wide, size * 1.24 + 2)
    words(pen, said, x, y, size, color, weight, "center", "middle")


def tagged(pen: Graphics, said: object, x: float, y: float, color: str = INK, size: float = 10.5) -> None:
    """A name as the kit sets an index: light on ink."""
    noted(pen, said, x, y, size, PAPER, 700, color)


def head(pen: Graphics, line: Path, size: float = 9, color: str = INK, at: float | str = "100%") -> None:
    """An arrowhead with its tip at a place on a line, facing the way that runs there."""
    filled(pen, color)
    with pen.state():
        pen.apply(on_path(line, at).transform)
        pen.triangle(-size, -size * 0.45, 0, 0, -size, size * 0.45)


def crossed(pen: Graphics, x: float, y: float, reach: float = 5, color: str = INK, width: float = 1.2) -> None:
    """A mark for a point that nothing stands on."""
    stroked(pen, color, width)
    pen.line(x - reach, y, x + reach, y)
    pen.line(x, y - reach, x, y + reach)


def arrow(pen: Graphics, line: Path, color: str = INK, width: float = 1.2, size: float = 7) -> None:
    """A line that says which way it runs. It is cut where the head begins, so that no square end stands out of the tip."""
    length = line.length()
    stroked(pen, color, width, (max(0.01, length - size * 0.8), length))
    pen.path(line)
    head(pen, line, size, color)


def chair_mark(size: float) -> Path:
    """A chair from above, round its middle and looking along x: a seat, and behind it a back."""
    seat = Path.rounded_rect(-0.25 * size, -0.43 * size, 0.66 * size, 0.86 * size, 0.12 * size)
    seat.extend(Path.rounded_rect(-0.46 * size, -0.43 * size, 0.13 * size, 0.86 * size, 0.06 * size))
    return seat


def chairs(pen: Graphics, places: Iterable[tuple], size: float, color: str = INK, outline: str = "") -> None:
    """One mark at many places, which hands the pen the points and the angles apart."""
    places = [tuple(place) for place in places]
    if not places:
        return
    filled(pen, color)
    if outline:
        stroked(pen, outline, 1)
    pen.instances(chair_mark(size), [place[:2] for place in places], rotate=[place[2] if len(place) > 2 else 0.0 for place in places])
