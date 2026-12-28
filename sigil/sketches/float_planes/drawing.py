"""The pen of the sheet: its inks, a line, a word, a picture out of an array, and the rules for what the kit has no class for."""

from collections.abc import Sequence

import numpy as np

from sigil import Graphics, Image, kit
from sigil.elements import Element, box, image as shown_image, rule, text
from sigil.io import image

INK, ASH, RED, HAIR, PAPER = (getattr(kit.PALETTE, name) for name in ("figure", "ash", "warm", "rule", "background"))
CREAM = "#f6efe2"


def stroked(pen: Graphics, color=INK, width: float = 1.0, dash: Sequence[float] = ()) -> None:
    """What is drawn next is a line."""
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(width)
    pen.stroke_dasharray(list(dash))


def filled(pen: Graphics, color=INK) -> None:
    """What is drawn next is a field."""
    pen.no_stroke()
    pen.fill(color)


def words(pen: Graphics, said: object, x: float, y: float, color=ASH, size: float = 11, weight: int = 400, align: str = "left") -> float:
    """Words on the page, and how wide they came."""
    filled(pen, color)
    pen.text_align("left", "alphabetic")
    pen.text_style(kit.SANS, size, font_weight=weight, font_variant_numeric="tabular-nums")
    layout = pen.text_layout(str(said))
    pen.text(layout, x - {"left": 0, "center": 0.5, "right": 1}[align] * layout.width, y)
    return layout.width


def line(pen: Graphics, points) -> None:
    pen.polygon(np.asarray(points, dtype=float), closed=False)


def picture(levels: np.ndarray, height: float, pixelated: bool = False, **said) -> Element:
    """Levels from 0 to 1 as a picture as wide as its column, cut to one height."""
    return box(shown_image(levels if isinstance(levels, Image) else image(levels), width="100%", height="100%", object_fit="cover",
                           image_rendering="pixelated" if pixelated else "auto"), height=height, overflow="hidden", flex_shrink=0, **said)


def pair(label: str, code: str, wrong: np.ndarray, right: np.ndarray, said: str, pixelated: bool = False, height: float = 116, names: tuple[str, str] = ("as it comes", "as it is meant")) -> Element:
    """Two ways to take the same numbers, side by side: the one that goes wrong and then the one that does not."""
    sides = [box(picture(levels, height, pixelated), text(name, classes="caption"), classes="tight", min_width=0) for name, levels in zip(names, (wrong, right))]
    return kit.figure(box(*sides, display="grid", grid_template_columns="minmax(0, 1fr) minmax(0, 1fr)", gap=6), label=label, code=code, caption=said)


def checkered(levels: np.ndarray, empty: np.ndarray, cell: int = 5) -> np.ndarray:
    """A picture with a checker where there is nothing, which is what a program for pictures shows there."""
    row, column = np.indices(empty.shape) // cell
    return np.where(empty[..., None], np.where((row + column) % 2, 0.93, 0.72)[..., None], levels)


def signed(number: float, digits: int = 0) -> str:
    """A number with its sign, as a photographer says stops."""
    return f"{number:+.{digits}f}".replace("-", "\N{MINUS SIGN}") if round(number, digits) else "0"


STYLESHEET = [
    kit.STYLESHEET,
    rule(".title", font_size=72),
    rule(".content", gap=36),
    rule(".comparison", gap=16),
    rule(".in_picture", position="absolute", color=CREAM, font_size=12, line_height=1.35, white_space="nowrap"),
    rule(".plate", background="#0c0a0ad0", padding="6px 9px"),
    rule(".at_side", font_size=13, font_weight=600, line_height=1.25),
    rule(".at_side.small", font_size=11, font_weight=400, color=ASH),
    rule(".tight", gap=6),
    rule(".told", font_size=13, line_height=1.45),
    rule(".found", font_size=13, line_height=1.4, color=ASH),
]
