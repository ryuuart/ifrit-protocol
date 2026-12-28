"""The pen of the sheet: its inks, a line, a field, a word, and the rules for what the kit has no class for."""

from collections.abc import Sequence

import numpy as np

from sigil import Graphics, kit
from sigil.elements import rule

INK, ASH, RED, PAPER = (getattr(kit.PALETTE, name) for name in ("figure", "ash", "warm", "background"))
FAINT, CREAM = "#b1ab9d", "#f4eee1"


def stroked(pen: Graphics, color=INK, width: float = 1.0, dash: Sequence[float] = ()) -> None:
    """What is drawn next is a line."""
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(width)
    pen.stroke_dasharray(list(dash))
    pen.stroke_linejoin("round")


def filled(pen: Graphics, color=INK) -> None:
    """What is drawn next is a field."""
    pen.no_stroke()
    pen.fill(color)


def words(pen: Graphics, said: object, x: float, y: float, size: float = 10.5, color=INK, weight: int = 400, align: str = "left", face: str = kit.SANS) -> float:
    """Words on the page, and how wide they came."""
    filled(pen, color)
    pen.text_align("left", "alphabetic")
    pen.text_style(font_family=face, font_size=size, font_weight=weight, font_variant_numeric="tabular-nums")
    layout = pen.text_layout(str(said))
    pen.text(layout, x - {"left": 0, "center": 0.5, "right": 1}[align] * layout.width, y)
    return layout.width


def line(pen: Graphics, points) -> None:
    """One line through some places."""
    pen.polygon(np.asarray(points, dtype=float), closed=False)


STYLESHEET = [
    kit.STYLESHEET,
    rule(".title", font_size=72),
    rule(".on_stone", position="absolute", color=CREAM, font_size=12, line_height=1.35, gap=0),
    rule(".file", font_size=15, font_weight=700),
    rule(".faint", color="#cfc6b4"),
    rule(".in_picture", position="absolute", color=CREAM, font_size=11, line_height=1.3),
    rule(".picture", position="relative", overflow="hidden", flex_shrink=0),
    rule(".track.parts", height=20),
    rule(".is_left", color=RED, font_weight=500),
    rule(".is_none", color=FAINT),
    rule(".tiny", font_size=10.5, color=ASH, line_height=1.35),
    rule(".mono", font_family=kit.MONO, font_size=11),
]
