"""The season everything grows by, and the pen of the sheet: its inks, a line, a field, a word, and an outline laid in a well."""

from collections.abc import Callable, Sequence
from dataclasses import replace
from math import pi, sqrt

import numpy as np

from sigil import Graphics, kit
from sigil.elements import Element, box, row, rule, text
from sigil.world import lumens, spot_light

INK, ASH, RULE, RED, PAPER, CELL, ROSE = (
    getattr(kit.PALETTE, name) for name in ("figure", "ash", "rule", "warm", "background", "cell", "rose"))
FAINT = "#b1ab9d"

SEASON = 20.0                                   # seconds from one seed to the next
GROWS = 16.0                                    # and how many of them things grow for. After that they stand

PHI = (1 + 5 ** 0.5) / 2
GOLDEN = 360 / PHI ** 2                         # degrees: a turn less its golden part


def grown(time: float) -> float:
    """How much of this season's growth is done, from 0 to 1."""
    return min(1.0, time % SEASON / GROWS)


def stroked(pen: Graphics, color=INK, width: float = 1.0, dash: Sequence[float] = ()) -> None:
    """What is drawn next is a line."""
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(width)
    pen.stroke_dasharray(list(dash))
    pen.stroke_linecap("round")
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


def broken(*content, **said) -> Element:
    """A figure of a rule that is broken: the tag and the changed words are red."""
    return box(row(text("Broken", classes="index warm"), text(said.pop("label"), classes="label"), gap=8, align_items="center"),
               kit.figure(*content, **said), gap=7)


def studio(*things, wide: float, reach: float, **stated) -> Element:
    """The kit's studio with its key, the light that throws the shadows, in a lamp whose cone goes ``wide`` degrees to each side.

    A panel shines all round, so what it knows of who stands in its way is spread over a quarter of all there is about it, and a petal
    is a step or two of that. A cone keeps the whole of it for what stands in the light. The key has its own size, place and strength,
    and is mirrored as it was.
    """
    key = kit.LIGHT_PANELS["Key"]
    away = key.distance * reach
    lamp = spot_light(tuple(away * step for step in key.direction), (0, 0, 0), color=key.color, intensity=lumens(key.illuminance, away),
                      radius=sqrt(key.width * key.height / pi) * reach, outer_cone_angle=f"{wide}deg", inner_cone_angle=f"{wide - 1}deg", range=4 * away, shadows=True)
    others = {name: replace(panel, shadows=False) for name, panel in kit.LIGHT_PANELS.items() if name != "Key"}
    return kit.studio(*things, reach=reach, lamps=[lamp, *kit.studio_lamps(others, reach=reach)], **stated)


STYLESHEET = [
    kit.STYLESHEET,
    rule(".content", gap=30),
    rule(".index.warm", background=RED),
    rule(".tiny", font_size=10, color=ASH, line_height=1.3),
]
