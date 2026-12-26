"""What a declaration has come to, asked of a thing: what rules, what holds it, transitions and the layout make of it."""

import math

import pytest

from sigil import Gradient, Image, sketch, use_frame
from sigil.elements import Shadow, Stroke, box, image, linear_gradient, row, rule, text
from sigil.testing import mount

RED, WHITE = (1.0, 0.0, 0.0, 1.0), (1.0, 1.0, 1.0, 1.0)


def style_of(made):
    """The computed style of a box that states ``made`` in a page 400 wide."""
    kept = []

    @sketch(size=(400, 300))
    def page():
        kept.append(box(**made))
        return box(kept[0], width=400)

    with mount(page):
        return kept[0].computed_style


@pytest.mark.parametrize(("name", "written", "answered"), [
    # A colour is four numbers however it was written.
    ("color", "red", RED), ("color", (1, 1, 1), WHITE), ("background", "#ff000080", (1.0, 0.0, 0.0, 128 / 255)),
    ("background", "transparent", (0.0, 0.0, 0.0, 0.0)), ("border_color", "red", RED),
    ("border_color", ["red", "white"], (RED, WHITE, RED, WHITE)), ("outline_color", "white", WHITE),
    ("background", ["red", (1, 1, 1)], (RED, WHITE)),
    # A length is a number whatever its unit, and an angle one of radians.
    ("font_size", "1.5em", 24.0), ("left", "12px", 12.0), ("margin_left", "1em", 16.0), ("letter_spacing", "0.5em", 8.0),
    ("border_radius", 6, 6.0), ("border_radius", ["1em", 5], (16.0, 5.0, 16.0, 5.0)), ("translate_x", "3px", 3.0),
    ("border_radius", "50%", "50%"),
    ("rotate", "90deg", math.pi / 2), ("gap", "1em", 16.0), ("gap", "1em 2px", (16.0, 2.0)), ("outline_width", 3, 3.0),
    # A share is text, but of what the layout came to.
    ("translate_x", "50%", "50%"), ("left", "10%", "10%"), ("margin", "10%", "10%"), ("min_width", "25%", "25%"),
    ("width", "50%", 200.0), ("padding", "10%", 40.0), ("padding_top", "1em", 16.0),
    ("offset_distance", "30%", "30%"), ("transform_origin", "left 10px", ("0%", 10.0)),
    # Sides, each by itself or all of them.
    ("padding", (1, 2), (1.0, 2.0, 1.0, 2.0)), ("margin", (1, 2, 3, 4), (1.0, 2.0, 3.0, 4.0)),
    ("overflow", "hidden", "hidden"), ("overflow_x", "hidden", "hidden"), ("grid_row", "1 / 3", "1 / 3"),
    # Numbers and words as they are.
    ("opacity", 0.5, 0.5), ("flex_grow", 2, 2.0), ("z_index", 3, 3.0), ("aspect_ratio", 1.5, 1.5), ("line_height", 1.5, 1.5),
    ("line_height", "2em", "32px"), ("line_height", "24px", "24px"), ("line_height", "1.1em", "17.6px"), ("offset_rotate", "reverse", "auto 180deg"), ("offset_rotate", "90deg", math.pi / 2),
    ("position", "relative", "relative"), ("font_weight", 700, 700.0), ("transition_duration", ["1s", "2s"], (1.0, 2.0)),
    ("background_blend_mode", "multiply", "multiply"),
])
def test_what_each_declaration_is_answered_as(name, written, answered):
    found = getattr(style_of({name: written}), name)
    nested = isinstance(answered, tuple) and isinstance(answered[0], tuple)
    assert found == (answered if nested else pytest.approx(answered)) and type(found) is type(answered)


def test_a_paint_that_is_no_colour_is_answered_as_it_is():
    fade, cast = linear_gradient("red", "blue"), Shadow(0, 2, 3, color="red")
    look = style_of(dict(background=["red", fade], box_shadow=cast, stroke="red"))
    assert look.background == (RED, fade) and look.box_shadow == (cast,)
    assert isinstance(look.stroke[0], Stroke) and look.stroke[0].paint == "red"


@pytest.mark.parametrize("fade", [linear_gradient("currentcolor", "blue"), "radial-gradient(currentcolor, blue)",
                                  "conic-gradient(currentcolor, blue)"])
def test_the_colour_of_a_thing_in_its_gradient_or_its_stroke_goes_with_what_is_answered_to_another_thing(fade):
    look = style_of(dict(color="red", background=fade, stroke="currentcolor", text_stroke="1px currentcolor"))
    assert look.background.stops == ((RED, 0.0), ("blue", 1.0))
    assert look.stroke[0].paint == look.text_stroke.paint == RED and look.text_stroke.width == 1
    taken = style_of(dict(color="white", background=look.background, stroke=look.stroke, text_stroke=look.text_stroke))
    assert (taken.background, taken.stroke, taken.text_stroke) == (look.background, look.stroke, look.text_stroke)


def test_a_gradient_that_names_a_colour_which_is_a_gradient_itself_is_answered_as_it_is():
    fade = linear_gradient("currentcolor", "blue")
    look = style_of(dict(color=Gradient.linear(0, 0, 9, 0, [("red", 0), ("blue", 1)]), background=fade))
    assert look.background == fade


@pytest.mark.parametrize(("name", "answered"), [
    ("left", "auto"), ("inset", "auto"), ("min_width", "auto"), ("flex_basis", "auto"), ("aspect_ratio", "auto"),
    ("opacity", 1.0), ("background", (0.0, 0.0, 0.0, 0.0)), ("border_color", (0.0, 0.0, 0.0, 1.0)), ("filter", "none"),
    ("margin", 0.0), ("border_width", 0.0), ("translate_x", 0.0), ("transform_origin", ("50%", "50%")),
    ("position", "static"), ("font_family", None), ("font_size", 16.0), ("width", 400.0), ("height", 0.0),
    ("offset_rotate", "auto"), ("transition_duration", 0.0),
])
def test_what_nobody_stated_is_what_it_is_at_first_and_a_size_or_a_place_is_auto(name, answered):
    assert getattr(style_of({}), name) == answered


def test_rules_and_what_holds_a_thing_are_in_it_and_the_thing_itself_says_what_was_written():
    kept = []

    @sketch(size=(400, 300))
    def page():
        kept.append(text("a", classes="hot", border_style="solid"))
        return box(kept[0], color="red", font_size=30,
                   stylesheet=[rule(".hot", background="#ffffff", padding="1em", outline="2px solid currentcolor")])

    with mount(page):
        words, = kept
        look = words.computed_style
        assert (look.background, look.color, look.font_size, look.padding_left) == (WHITE, RED, 30.0, 30.0)
        # The colour of the thing stands for the word.
        assert look.outline_color == look.border_color == look.border_top_color == RED
        assert (words.background, words.padding) == ("transparent", 0.0)


def test_a_side_stated_over_all_of_them_is_told_apart():
    look = style_of(dict(border="2px solid red", border_top_color="white", border_left_width=5, margin=3, margin_left="10%"))
    assert look.border_color == (WHITE, RED, RED, RED) and look.border_bottom_color == RED
    assert look.border_width == (2.0, 2.0, 2.0, 5.0) and look.margin == (3.0, 3.0, 3.0, "10%")


def test_a_transition_is_answered_as_far_as_it_has_come_and_another_thing_takes_its_colour_in_that_picture():
    kept = {}

    @sketch(size=(100, 100))
    def page():
        kept["card"] = card = box(width=40, height=40, background="#000000", opacity=1, transition="all 1s linear")
        kept["ring"] = ring = box(width=40, height=40, border="10px solid #00ff00")
        kept["said"] = []

        @use_frame
        def match(frame):
            if frame.time > 0:
                card.background, card.opacity, card.width = "#ffffff", 0, 80
            look = card.computed_style
            kept["said"].append((look.background[0], look.opacity, look.width))
            ring.border_color = look.background

        return box(card, ring)

    with mount(page, pixel_ratio=1, target="cpu") as shown:
        # The first frame after the opening one begins it.
        shown.advance()
        shown.advance(seconds=0.5)
        red, opacity, width = kept["said"][-1]
        assert (red, opacity, width) == pytest.approx((0.5, 0.5, 60), abs=0.02)
        assert kept["card"].background == "#ffffff"
        assert shown.image().pixel(5, 45)[:3] == pytest.approx([round(red * 255)] * 3, abs=1)


def test_it_stays_as_it_was_when_it_was_asked_for():
    kept = []

    @sketch(size=(100, 100))
    def page():
        kept.append(box(width=40, height=40, background="red"))
        return box(kept[0])

    with mount(page):
        card, = kept
        look = card.computed_style
        card.background, card.width = "white", 60
        assert (look.background, look.width) == (RED, 40.0)
        assert (card.computed_style.background, card.computed_style.width) == (WHITE, 60.0)


@pytest.mark.parametrize("kind", [box, row, text, image])
def test_every_value_is_taken_by_the_same_name_of_another_thing_which_then_answers_the_same(kind):
    stated = dict(padding="1em 2px", margin="10%", left="5%", position="relative", border="2px solid red",
                  border_radius=["1em", 5], background=["#123", linear_gradient("red", "blue")], translate_x="50%",
                  rotate="30deg", width="50%", font_size="1.5em", offset_distance="30%", border_top_color="#fff8",
                  grid_row="1 / 3", overflow="hidden", opacity=0.5, offset_rotate="reverse", line_height="2em",
                  transform_origin="left 10%", color="#ffffff", mask_size="50% 10px", box_shadow=Shadow(0, 2, 3))
    shows = {text: ("hi",), image: (Image.from_rgba8(1, 1, bytes([255] * 4)),)}.get(kind, ())
    kept = []

    # As tall as both want, so that neither is made less tall for the other.
    @sketch(size=(400, 900))
    def page():
        kept.extend((kind(*shows, **stated), kind(*shows)))
        return box(*kept)

    with mount(page) as shown:
        one, other = kept
        look = one.computed_style
        names = dir(look)
        assert len(names) > 150
        for name in names:
            value = getattr(look, name)
            if value is not None:
                setattr(other, name, value)
        shown.advance()
        after = other.computed_style
        assert [name for name in names if getattr(after, name) != getattr(look, name)] == []


def test_what_states_others_a_moment_and_a_name_there_is_not_are_refused_with_what_to_read():
    look = style_of({})
    with pytest.raises(AttributeError, match="'border' states several declarations and is none itself: read what it states, "
                                             "border_width, border_style, border_color"):
        look.border
    with pytest.raises(AttributeError, match="'starting_style' is other declarations for a moment"):
        look.starting_style
    with pytest.raises(AttributeError, match="a box has no declaration 'backgroud': did you mean 'background'?"):
        look.backgroud
    with pytest.raises(AttributeError, match="a box has no declaration 'column_count'"):
        look.column_count
    with pytest.raises(AttributeError, match="'width' of a computed style .* to be read: assign it to the thing, as in "
                                             "thing.width = 5"):
        look.width = 5
    with pytest.raises(AttributeError, match="assign None to it on the thing"):
        del look.width


def test_the_style_is_not_assigned_to_a_thing():
    @sketch(size=(100, 100))
    def page():
        card = box()
        with pytest.raises(AttributeError, match="'computed_style' is not assigned of .*: assign each by its name"):
            card.computed_style = {}
        return card

    with mount(page):
        pass
