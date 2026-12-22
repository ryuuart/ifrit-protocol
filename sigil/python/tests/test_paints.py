"""Paints that go on past their edge, images drawn in part and by the nearest pixel, and paints refused at once."""

import re

import pytest

from sigil import Gradient, Graphics, Image, Path, render_cpu
from sigil.elements import linear

RED, GREEN, BLUE, WHITE = (255, 0, 0, 255), (0, 255, 0, 255), (0, 0, 255, 255), (255, 255, 255, 255)


def strip() -> Image:
    return Image.from_rgba8(4, 1, bytes([*RED, *GREEN, *BLUE, *WHITE]))


def painted(paint, width=16, height=4) -> Image:
    pen = Graphics(width, height)
    pen.no_stroke()
    pen.fill(paint)
    pen.rect(0, 0, width, height)
    return render_cpu(pen.finish(), width, height)


def test_a_gradient_holds_its_ends_or_repeats_or_reflects():
    stops = [(0, "black"), (1, "white")]
    shown = {word: painted(Gradient.linear(0, 0, 8, 0, stops, spread_method=word)) for word in ("pad", "repeat", "reflect")}
    assert shown["pad"] == painted(Gradient.linear(0, 0, 8, 0, stops))
    assert shown["pad"].pixel(12, 1) == WHITE
    assert shown["repeat"].pixel(10, 1) == shown["repeat"].pixel(2, 1)
    assert shown["reflect"].pixel(13, 1) == shown["reflect"].pixel(2, 1)
    for make in (lambda word: Gradient.radial(8, 2, 4, stops, spread_method=word),
                 lambda word: Gradient.sweep(8, 2, 0, 1, stops, spread_method=word)):
        assert make("pad") == make("pad") != make("repeat")
        assert painted(make("repeat")) != painted(make("pad"))
        with pytest.raises(ValueError, match="'tile' is not a spread_method: use pad, repeat or reflect"):
            make("tile")


def test_a_pattern_lays_an_image_again_and_again():
    row = [RED, GREEN, BLUE, WHITE]
    shown = painted(strip().pattern(image_rendering="pixelated"))
    assert [shown.pixel(x, 2) for x in range(16)] == row * 4
    turned = painted(strip().pattern("reflect", image_rendering="pixelated"))
    assert [turned.pixel(x, 2) for x in range(16)] == (row + row[::-1]) * 2
    assert painted(strip().pattern("pad")) == painted(strip())
    assert strip().pattern() == strip().pattern("repeat", image_rendering="auto") != strip().pattern("reflect")
    with pytest.raises(ValueError, match="'crisp' is not an image_rendering: use auto or pixelated"):
        strip().pattern(image_rendering="crisp")


def test_an_image_is_drawn_smooth_or_as_squares_of_its_own_colours():
    pen = Graphics(16, 4)
    pen.image(strip(), 0, 0, 16, 4, image_rendering="pixelated")
    shown = render_cpu(pen.finish(), 16, 4)
    assert [shown.pixel(x, 2) for x in range(16)] == [colour for colour in (RED, GREEN, BLUE, WHITE) for _ in range(4)]
    pen = Graphics(16, 4)
    pen.image(strip(), 0, 0, 16, 4)
    assert render_cpu(pen.finish(), 16, 4).pixel(3, 2) not in (RED, GREEN)


def test_a_source_draws_a_part_of_an_image_with_nothing_from_beside_it():
    pen = Graphics(16, 8)
    pen.image(strip(), 2, 0, 8, 4, source=(1, 0, 2, 1))
    shown = render_cpu(pen.finish(), 16, 8)
    assert shown.pixel(1, 1) == (0, 0, 0, 0) == shown.pixel(10, 1)
    assert shown.pixel(2, 1) == GREEN and shown.pixel(9, 1) == BLUE
    # The part is what a size is worked out from where one is not given.
    for given, bounds in (({}, (0, 0, 2, 1)), ({"width": 8}, (0, 0, 8, 4)), ({"height": 8}, (0, 0, 16, 8))):
        pen = Graphics(16, 8)
        pen.image(strip(), source=(1, 0, 2, 1), **given)
        assert pen.finish().ink_bounds() == bounds
    for source, problem in (((0, 0, 0, 1), "more than 0"), ((float("nan"), 0, 1, 1), "'source'")):
        with pytest.raises(ValueError, match=problem):
            pen.image(strip(), source=source)
    with pytest.raises(TypeError, match="for an Image, not for"):
        pen.image(Graphics(4, 4), source=(0, 0, 1, 1))


def test_a_paint_that_cannot_be_used_is_refused_where_it_is_given():
    pen = Graphics(10, 10)
    for verb, give in (("fill", pen.fill), ("stroke", pen.stroke)):
        for unusable in (linear("white", "black"), 7, Path.circle(0, 0, 1), {"color": "red"}):
            with pytest.raises(TypeError, match=re.escape(f"{verb}() takes a colour, ") + ".*" + re.escape(f"not {unusable!r}")):
                give(unusable)
        with pytest.raises(ValueError, match="blurple"):
            give("blurple")
        for usable in ("#ff0000", (1, 0, 0), (1, 0, 0, 0.5), Gradient.linear(0, 0, 1, 0, [(0, "red"), (1, "blue")]),
                       strip(), strip().pattern(), Graphics(4, 4), None):
            give(usable)
