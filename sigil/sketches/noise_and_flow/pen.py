"""The pen of the sheet: its inks, a line, a field, a word, and a drawing laid in a well."""

from collections.abc import Callable, Sequence

import numpy as np

from sigil import Graphics, Path, kit
from sigil.elements import Element, box, canvas, row, text

INK, ASH, RULE, RED, PAPER, CELL, ROSE, SKY = (
    getattr(kit.PALETTE, name) for name in ("figure", "ash", "rule", "warm", "background", "cell", "rose", "sky"))
FAINT = "#aba597"
ENGRAVED = "Baskerville, 'Hoefler Text', 'Libre Baskerville', Georgia, 'Times New Roman', serif"

DART = Path.polygon([(1.0, 0), (-0.75, 0.55), (-0.45, 0), (-0.75, -0.55)])
DOT = Path.circle(0, 0, 1)


def stroked(pen: Graphics, color: object = INK, width: float = 1.0, dash: Sequence[float] = (), cap: str = "round") -> None:
    """What is drawn next is a line."""
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(width)
    pen.stroke_dasharray(list(dash))
    pen.stroke_linecap(cap)
    pen.stroke_linejoin("round")


def filled(pen: Graphics, color: object = INK, rule: str = "nonzero") -> None:
    """What is drawn next is a field."""
    pen.no_stroke()
    pen.fill(color)
    pen.fill_rule(rule)


def words(pen: Graphics, said: object, x: float, y: float, size: float = 10.5, color: object = INK, weight: int = 400, align: str = "left",
          face: str = kit.SANS, **style: object) -> float:
    """Words on the page by the foot of their line, and how wide they came."""
    filled(pen, color)
    pen.text_align("left", "alphabetic")
    pen.text_style(font_family=face, font_size=size, font_weight=weight, **{"font_variant_numeric": "tabular-nums", "font_style": "normal", "letter_spacing": 0, **style})
    layout = pen.text_layout(str(said))
    pen.text(layout, x - {"left": 0, "center": 0.5, "right": 1}[align] * layout.width, y)
    return layout.width


def lines(pen: Graphics, found: Sequence[np.ndarray], closed: bool = False) -> None:
    """Many lines, of whatever lengths, in one call."""
    found = [np.asarray(line, dtype=float) for line in found if len(line) > 1]
    if found:
        pen.path(Path.polygons(found, closed=closed))


def pictured(draw: Callable[[Graphics], None], height: float, *over: object, **well: object) -> Element:
    """A well with a drawing over all of it, and what else stands over that."""
    if not over:
        return kit.well(draw, height=height, **{"padding": 0, **well})
    return kit.well(box(canvas(draw, position="absolute", inset=0), *over, position="absolute", inset=0), height=height,
                    **{"padding": 0, "position": "relative", **well})


def broken(*content: object, **said: object) -> Element:
    """A figure of a rule that is broken: the tag is red."""
    return box(row(text("Broken", classes="index warm"), text(said.pop("label"), classes="label"), gap=8, align_items="center"),
               kit.figure(*content, **said), gap=7)
