"""Paints that go on past their edge, images drawn in part and by the nearest pixel, and paints refused at once."""

import math
import re

import pytest

from sigil import Gradient, Graphics, Image, Path, render_cpu
from sigil.elements import linear_gradient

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
    stops = [("black", 0), ("white", 1)]
    shown = {word: painted(Gradient.linear(0, 0, 8, 0, stops, spread_method=word)) for word in ("pad", "repeat", "reflect")}
    assert shown["pad"] == painted(Gradient.linear(0, 0, 8, 0, stops))
    assert shown["pad"].pixel(12, 1) == WHITE
    assert shown["repeat"].pixel(10, 1) == shown["repeat"].pixel(2, 1)
    assert shown["reflect"].pixel(13, 1) == shown["reflect"].pixel(2, 1)
    for make in (lambda word: Gradient.radial(8, 2, 4, stops, spread_method=word),
                 lambda word: Gradient.conic(8, 2, 0, 1, stops, spread_method=word)):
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
    pen.image(strip(), 2, 0, 8, 4, source_rect=(1, 0, 2, 1))
    shown = render_cpu(pen.finish(), 16, 8)
    assert shown.pixel(1, 1) == (0, 0, 0, 0) == shown.pixel(10, 1)
    assert shown.pixel(2, 1) == GREEN and shown.pixel(9, 1) == BLUE
    # The part is what a size is worked out from where one is not given.
    for given, bounds in (({}, (0, 0, 2, 1)), ({"width": 8}, (0, 0, 8, 4)), ({"height": 8}, (0, 0, 16, 8))):
        pen = Graphics(16, 8)
        pen.image(strip(), source_rect=(1, 0, 2, 1), **given)
        assert pen.finish().ink_bounds() == bounds
    for source, problem in (((0, 0, 0, 1), "more than 0"), ((float("nan"), 0, 1, 1), "'source_rect'")):
        with pytest.raises(ValueError, match=problem):
            pen.image(strip(), source_rect=source)
    with pytest.raises(TypeError, match="for an Image, not for"):
        pen.image(Graphics(4, 4), source_rect=(0, 0, 1, 1))


def test_a_paint_that_cannot_be_used_is_refused_where_it_is_given():
    pen = Graphics(10, 10)
    for verb, give in (("fill", pen.fill), ("stroke", pen.stroke)):
        for unusable in (linear_gradient("white", "black"), 7, Path.circle(0, 0, 1), {"color": "red"}):
            with pytest.raises(TypeError, match=re.escape(f"{verb}() takes a colour, ") + ".*" + re.escape(f"not {unusable!r}")):
                give(unusable)
        with pytest.raises(ValueError, match="blurple"):
            give("blurple")
        for usable in ("#ff0000", (1, 0, 0), (1, 0, 0, 0.5), Gradient.linear(0, 0, 1, 0, [("red", 0), ("blue", 1)]),
                       strip(), strip().pattern(), Graphics(4, 4), None):
            give(usable)


def test_a_gradient_whose_place_is_not_finite_is_refused_by_the_name_of_its_argument():
    stops = [("black", 0), ("white", 1)]
    for made, name in [
        (lambda bad: Gradient.linear(bad, 0, 1, 0, stops), "x0"),
        (lambda bad: Gradient.linear(0, 0, 1, bad, stops), "y1"),
        (lambda bad: Gradient.radial(bad, 0, 1, stops), "x"),
        (lambda bad: Gradient.radial(0, 0, bad, stops), "radius"),
        (lambda bad: Gradient.conic(0, bad, 0, 1, stops), "y"),
        (lambda bad: Gradient.conic(0, 0, bad, 1, stops), "start"),
        (lambda bad: Gradient.conic(0, 0, 0, bad, stops), "end"),
        (lambda bad: Gradient.linear(0, 0, 1, 0, [("black", 0), ("white", bad)]), "stops"),
    ]:
        for bad in (float("nan"), float("inf"), float("-inf")):
            with pytest.raises(ValueError, match=f"'{name}' is a finite number"):
                made(bad)


def test_a_stop_is_its_colour_and_then_its_offset_and_the_other_way_round_is_refused():
    assert painted(Gradient.linear(0, 0, 16, 0, [("red", 0), ("red", 1)])).pixel(8, 1) == RED
    for make in (lambda stops: Gradient.linear(0, 0, 1, 0, stops), lambda stops: Gradient.radial(0, 0, 1, stops),
                 lambda stops: Gradient.conic(0, 0, 0, 1, stops)):
        for wrong in ((0, "red"), (0.0, (1, 0, 0)), (0, 1), "red", ("red",), ("red", "0%")):
            with pytest.raises(TypeError, match=re.escape("a gradient's stop is (colour, offset), its colour and then "
                                                          f"where it stands from 0 to 1, not {wrong}")):
                make([wrong, ("blue", 1)])


def test_what_lies_past_an_edge_is_said_in_the_same_words_by_a_gradient_a_pattern_and_a_tile():
    from sigil import fills

    stops = [("black", 0), ("white", 1)]
    for word in ("repeat", "reflect"):
        Gradient.linear(0, 0, 1, 0, stops, spread_method=word)
        linear_gradient("90deg", "black", "white", spread_method=word)
        strip().pattern(word)
        fills.tile(strip(), repeat=word)


def test_an_image_has_a_pixel_at_least():
    for width, height in ((0, 0), (0, 4), (4, 0)):
        with pytest.raises(ValueError, match=f"an image {width} by {height} has no pixels"):
            Image.from_rgba8(width, height, b"")


def test_a_composition_that_is_refused_is_named_by_its_kind_and_not_by_its_program():
    from sigil import fills

    pen, noise = Graphics(10, 10), fills.turbulence("red", "blue")
    for refused in (lambda: pen.image(noise, 0, 0, 4, 4, image_rendering="pixelated"),
                    lambda: pen.instances(noise, [(1, 1)])):
        with pytest.raises(TypeError, match=r"not (for )?a composition \(Shader\)$") as refusal:
            refused()
        assert "fn " not in str(refusal.value)


def test_a_sweep_begins_at_any_angle_and_goes_round_from_there():
    quarters = [("red", 0), ("red", 0.25), ("lime", 0.25), ("lime", 0.5), ("blue", 0.5), ("blue", 0.75),
                ("white", 0.75), ("white", 1)]

    def shown(start, end):
        image = painted(Gradient.conic(20, 20, start, end, quarters), 40, 40)
        return [image.pixel(*place) for place in ((35, 30), (5, 35), (5, 5), (35, 5))]

    row = [RED, GREEN, BLUE, WHITE]
    assert shown(0, math.tau) == row
    assert shown(-math.pi / 2, 1.5 * math.pi) == shown(1.5 * math.pi, 3.5 * math.pi) == row[1:] + row[:1]
    assert shown(math.pi, 3 * math.pi) == row[2:] + row[:2]
    assert shown(math.tau, 0) == row[::-1]


def test_a_radial_with_a_focus_moves_its_first_colour_and_not_its_circle():
    stops = [("red", 0), ("red", 0.5), ("lime", 0.5), ("lime", 0.99), ("blue", 0.99)]

    def shown(**focus):
        image = painted(Gradient.radial(20, 20, 16, stops, **focus), 40, 40)
        return "".join({RED: "r", GREEN: "g", BLUE: "b"}.get(image.pixel(x, 20), " ") for x in range(40))

    plain, moved = shown(), shown(focus=(28, 20))
    assert plain == shown(focus=(20, 20))
    assert (plain.index("g"), plain.rindex("g")) == (moved.index("g"), moved.rindex("g")) == (4, 35)
    # Half way from the focus to the circle, either way.
    assert (plain.index("r"), plain.rindex("r")) == (12, 27) and (moved.index("r"), moved.rindex("r")) == (16, 31)
    with pytest.raises(ValueError, match="'focus' is a finite number"):
        Gradient.radial(20, 20, 16, stops, focus=(math.nan, 0))
