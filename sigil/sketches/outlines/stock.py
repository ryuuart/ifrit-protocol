"""Every outline that the library has ready, at two sizes over the call that made it, and every line."""

from collections.abc import Callable
from functools import partial
from math import inf, log2, sin, tau
from re import sub

from outlines.drawn import INK
from outlines.things import HEART
from sigil import Path, kit
from sigil.elements import Element, box, row, text
from sigil.shapes import (
    arrow, blob, circle, contain, curve, ellipse, harmonograph, inscribed, inset, lissajous, parallelogram, parametric, polygon, regular_polygon, rose, rounded, sector,
    spiral, star, superellipse, ticks, trochoid,
)

LARGE, SMALL = 60, 24

CLOSED: list[Callable[[], Path | Callable]] = [
    lambda: regular_polygon(3),
    lambda: regular_polygon(6, start="-75deg"),
    lambda: regular_polygon(8, corner_radius=0.3, corner_shape="scoop"),
    lambda: polygon([(0, 0), (3, 1), (3, 3), (1, 2)], corner_radius=0.4),
    lambda: star(5, inner_radius=0.42),
    lambda: star(9, inner_radius=0.62, waist=0.14),
    lambda: star(9, inner_radius=0.62, waist=-0.2),
    lambda: rounded(star(5, inner_radius=0.42), 0.12),
    lambda: circle(),
    lambda: ellipse(radius_y=0.6),
    lambda: superellipse(0.6),
    lambda: superellipse(2),
    lambda: superellipse(log2(12)),
    lambda: partial(inset, corner_radius=inf, corner_shape=2),
    lambda: partial(inset, corner_radius=inf, corner_shape=3.58),
    lambda: partial(inset, distance=10, corner_radius=inf),
    lambda: sector(inner_radius=0.55),
    lambda: sector(start="200deg", end="450deg", inner_radius=0.45),
    lambda: sector(start="-60deg", end="60deg"),
    lambda: blob(7, amplitude=0.22, lobes=9),
    lambda: blob(3, amplitude=0.4, lobes=5),
    lambda: parallelogram("18deg"),
    lambda: arrow(head_width=1, width=0.34, head_length=0.42),
    lambda: contain(HEART),
]

LINES: list[Callable[[], Path]] = [
    lambda: sector(start="200deg", end="450deg", inner_radius=1),
    lambda: ticks(24, inner_radius=0.72),
    lambda: spiral(4),
    lambda: spiral(3, growth=2.2, inner_radius=0.06),
    lambda: curve([(0, 2), (1, 0), (2, 2), (3, 0), (4, 2)]),
    lambda: parametric(lambda turn: (turn, 4 * sin(turn)), end=2 * tau),
    lambda: rose(5),
    lambda: rose(7 / 3),
    lambda: trochoid(5, 3, inside=True),
    lambda: trochoid(8, 5, 7, inside=True),
    lambda: lissajous(3, 4, phase="30deg"),
    lambda: harmonograph(2, 3.01),
]


def boxed(shape: Path | Callable) -> Callable[[float, float], Path]:
    """A shape as a function of its box: one drawn round the origin has its circle touch the sides, and another is held to its proportions."""
    if not isinstance(shape, Path):
        return shape
    left, top, wide, high = shape.bounds()
    return inscribed(shape) if left < 0 and max(-left, -top, left + wide, top + high) <= 1.02 else contain(shape)


def shelf() -> Element:
    """The areas filled, and the lines as lines, of which some close and some do not."""
    def one(call: Callable) -> Element:
        shape = boxed(call())
        is_line = call in LINES
        said = sub(r'(=|\((?=[a-z"]))', "\\1\u200b", kit.source(call))        # a line may end where a value or an argument begins
        shown = [box(width=side, height=side, border_shape=shape, background=None if is_line else INK, stroke=INK if is_line else None, stroke_width=1.25, flex_shrink=0) for side in (LARGE, SMALL)]
        return box(kit.well(row(*shown, align_items="flex-end", gap=6, justify_content="center"), height=88, padding=0), text(said, classes="code", font_size=9, line_height=1.3, margin_top=6), min_width=0)
    return kit.comparison(*(one(call) for call in (*CLOSED, *LINES)), columns=12, row_gap=16, column_gap=12)
