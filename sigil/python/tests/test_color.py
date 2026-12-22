"""Colours as numbers: what they may be, and what is said of one that is not."""

import math

import pytest

from sigil import Graphics, color, compositor, world
from sigil.elements import Shadow, box, linear, span, text

CLAY = (230, 212, 173)


def test_a_colour_written_from_0_to_255_is_refused_by_name_wherever_a_colour_is_read():
    table = [
        (lambda: color.rgba(CLAY), "a colour"),
        (lambda: color.rgba((*CLAY, 255)), "a colour"),
        (lambda: color.with_alpha("red", 128), "'alpha'"),
        (lambda: color.mix("red", CLAY, 0.5), "a colour"),
        (lambda: color.css(CLAY), "a colour"),
        (lambda: Graphics(4, 4).fill(CLAY), r"fill\(\)"),
        (lambda: Graphics(4, 4).stroke(CLAY), r"stroke\(\)"),
        (lambda: Graphics(4, 4).clear(CLAY), r"clear\(\)"),
        (lambda: box(fill=CLAY), "'fill'"),
        (lambda: box(border_color=CLAY), "'border_color'"),
        (lambda: text("a", ink=CLAY), "'ink'"),
        (lambda: span("a", ink=CLAY), "a span's 'ink'"),
        (lambda: linear(CLAY, "red"), "a stop"),
        (lambda: Shadow(0, 1, 2, color=CLAY), "a shadow's color"),
        (lambda: compositor.solid(CLAY), "a colour"),
        (lambda: world.material(CLAY), "a colour"),
    ]
    for given, named in table:
        with pytest.raises((TypeError, ValueError), match=f"{named} .*from 0 to 1"):
            given()
    with pytest.raises(ValueError, match=r"a colour from 0 to 255 is CSS text, such as 'rgb\(230 212 173\)'"):
        color.rgba(CLAY)
    # A number that no such colour has is only said to be out of the range.
    for numbers in ((0.5, -0.2, 0), (0, 0, math.nan), (0, 0, 0, 300)):
        with pytest.raises(ValueError, match="numbers from 0 to 1, not (-0.2|nan|300.0)$"):
            color.rgba(numbers)


def test_what_arithmetic_leaves_past_an_end_is_that_end():
    assert color.rgba((1 + 1e-9, -1e-9, 0.5)) == (1.0, 0.0, 0.5, 1.0)
    # A colour mixed past either end, as a spring overshoots, is one that paints.
    for space in ("oklab", "srgb"):
        for amount in (-0.4, 1.4):
            mixed = color.mix("rgb(255 0 0 / 50%)", "blue", amount, space)
            assert color.rgba(mixed) == mixed
