"""The pen of the sheet: its inks, a line, a field, a word, the tag of what is broken, and the clock of the sky."""

from collections.abc import Callable, Sequence

import numpy as np

from sigil import Graphics, kit
from sigil.elements import Element, box, row, rule, text


INK, ASH, RULE, RED, PAPER, CELL, ROSE = (
    getattr(kit.PALETTE, name) for name in ("figure", "ash", "rule", "warm", "background", "cell", "rose"))
FAINT = "#b1ab9d"


def clock(time: float) -> str:
    """A time of the sky as a clock has it."""
    return f"{14 + int(time) // 3600:02}:{int(time) // 60 % 60:02}:{int(time) % 60:02}"


def stroked(pen: Graphics, color=INK, width: float = 1.0, dash: Sequence[float] = ()) -> None:
    """What is drawn next is a line."""
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(width)
    pen.stroke_dasharray(list(dash))
    pen.stroke_linecap("butt")
    pen.stroke_linejoin("round")


def filled(pen: Graphics, color=INK) -> None:
    """What is drawn next is a field."""
    pen.no_stroke()
    pen.fill(color)


def words(pen: Graphics, said: object, x: float, y: float, size: float = 10.5, color=INK, weight: int = 400, align: str = "left",
          face: str = kit.SANS) -> float:
    """Words on the page, and how wide they came."""
    filled(pen, color)
    pen.text_align("left", "alphabetic")
    pen.text_style(font_family=face, font_size=size, font_weight=weight, font_variant_numeric="tabular-nums")
    layout = pen.text_layout(str(said))
    # A text that is laid out already is drawn from its left edge, whatever the pen's alignment.
    pen.text(layout, x - {"left": 0, "center": 0.5, "right": 1}[align] * layout.width, y)
    return layout.width


def line(pen: Graphics, points) -> None:
    """One line through some places."""
    pen.polygon(np.asarray(points, dtype=float), closed=False)


def pictured(draw: Callable[[Graphics], None], height: float, **well) -> Element:
    """A well with a drawing over all of it."""
    return kit.well(draw, height=height, **{"padding": 0, **well})


def broken(*content, label: str, **said) -> Element:
    """A figure of what does not work, with the tag that says so."""
    return box(row(text("Broken", classes="index warm"), text(label, classes="label"), gap=8, align_items="center"),
               kit.figure(*content, **said), gap=7)


STYLESHEET = [
    kit.STYLESHEET,
    rule(".index.warm", background=RED),
    rule(".tiny", font_size=10, color=ASH, line_height=1.3),
    rule(".on_air", position="absolute", left=0, top=0, padding=(3, 7), font_size=11, line_height=1.3, color="#f6efdc", background="#14181bcc", border_radius=2),
    rule(".on_air.red", background="#c80026"),
    rule(".reading.old", text_decoration="line-through", opacity=0.75),
    rule(".departure, .listener", position="absolute", left=0, right=0, gap=12, align_items="center", font_size=13, border_bottom=(1, "solid", RULE),
         starting_style=dict(opacity=0)),
    rule(".departure", height=34, transition="translate 200ms ease-out, opacity 250ms", ending_style=dict(opacity=0, translate_x=40)),
    rule(".call", width=26, color=ASH, font_family=kit.MONO, font_size=11),
    rule(".leaves", width=50, color=ASH),
    rule(".flight", width=70, font_weight=700),
    rule(".gate, .count", margin_left="auto", color=ASH),
    rule(".listener", height=52, transition="translate 350ms ease-out, opacity 600ms", ending_style=dict(opacity=0, translate_x=80)),
    rule(".listener.slow", transition="translate 350ms ease-out, opacity 800ms"),
    rule(".listener.quick", transition="translate 350ms ease-out, opacity 100ms", ending_style=dict(opacity=0)),
    rule(".who", width=88, flex_shrink=0, font_weight=700, white_space="nowrap"),
    rule(".feet", margin_left="auto", width=66, text_align="end", white_space="nowrap"),
    rule(".count", margin_left=0, width=82, flex_shrink=0, text_align="end", white_space="nowrap"),
]
