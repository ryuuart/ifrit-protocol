"""The rules of the sheet for what the kit has no class for, and the pen its drawings share."""

from collections.abc import Sequence

from sigil import Graphics, kit
from sigil.elements import rule

INKED, ASH, RED = kit.PALETTE.figure, kit.PALETTE.ash, kit.PALETTE.warm
BRASS, CREAM = "#c89a3c", "#f4eee1"


def stroked(pen: Graphics, color=INKED, width: float = 1.0, dash: Sequence[float] = ()) -> None:
    """What is drawn next is a line."""
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(width)
    pen.stroke_dasharray(list(dash))
    pen.stroke_linejoin("round")


def filled(pen: Graphics, color=INKED) -> None:
    """What is drawn next is a field."""
    pen.no_stroke()
    pen.fill(color)


def words(pen: Graphics, said: object, x: float, y: float, size: float = 10.5, color=INKED, weight: int = 400, align: str = "left") -> None:
    filled(pen, color)
    pen.text_align("left", "alphabetic")
    pen.text_style(font_family=kit.SANS, font_size=size, font_weight=weight, font_variant_numeric="tabular-nums")
    layout = pen.text_layout(str(said))
    pen.text(layout, x - {"left": 0, "center": 0.5, "right": 1}[align] * layout.width, y)


STYLESHEET = [
    kit.STYLESHEET,
    rule(".title", font_size=72),
    rule(".picture", position="relative", overflow="hidden", flex_shrink=0),
    rule(".on_picture", position="absolute", color=CREAM, font_size=11.5, line_height=1.35),
    rule(".tiny", font_size=10.5, color=ASH, line_height=1.3),
    rule(".small", font_size=12.5, font_weight=500),
    rule(".finishes", display="grid", grid_template_columns="150px repeat(10, 121px)", font_size=11.5, font_variant_numeric="tabular-nums"),
    rule(".property", height=28, border_top=(1, "solid", kit.PALETTE.rule), justify_content="center"),
    rule(".amount", padding_left=33, white_space="nowrap"),
    rule(".bare", color=kit.PALETTE.rule),
    rule(".named", font_weight=700, font_size=12),
]
