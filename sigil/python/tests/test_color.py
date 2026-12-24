"""Colours as numbers: what they may be, and what is said of one that is not."""

import math

import pytest

from sigil import Graphics, color, compositor, render_cpu, world
from sigil.elements import Shadow, box, linear_gradient, span, text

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
        (lambda: box(background=CLAY), "'background'"),
        (lambda: box(border_color=CLAY), "'border_color'"),
        (lambda: text("a", color=CLAY), "'color'"),
        (lambda: span("a", color=CLAY), "a span's 'color'"),
        (lambda: linear_gradient(CLAY, "red"), "a stop"),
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
    for space in ("oklab", "srgb-linear", "srgb"):
        for amount in (-0.4, 1.4):
            mixed = color.mix("rgb(255 0 0 / 50%)", "blue", amount, space)
            assert color.rgba(mixed) == mixed


def test_colours_mix_in_the_spaces_css_names():
    # Half the light of white is a lighter grey than half its encoded level.
    assert color.mix("black", "white", 0.5, "srgb-linear") == pytest.approx((0.7354, 0.7354, 0.7354, 1), abs=1e-4)
    assert color.mix("black", "white", 0.5, "srgb") == pytest.approx((0.5, 0.5, 0.5, 1))
    assert color.mix("red", "lime", 0.5, "srgb-linear") == pytest.approx((0.7354, 0.7354, 0, 1), abs=1e-4)
    for space in ("oklab", "srgb-linear", "srgb"):
        for amount, end in ((0, "#336699"), (1, "#ffcc0080")):
            assert color.mix("#336699", "#ffcc0080", amount, space) == pytest.approx(color.rgba(end), abs=1e-4)
        # A colour with nothing of it seen takes no part in the mix.
        assert color.mix("red", "transparent", 0.5, space) == pytest.approx((1, 0, 0, 0.5), abs=1e-4)
        assert color.mix("transparent", "#0080ff80", 0.25, space) == pytest.approx((0, 128 / 255, 1, 32 / 255), abs=1e-4)
        assert color.mix("transparent", "transparent", 0.5, space)[3] == 0
    with pytest.raises(ValueError, match="'linear' is not a space colours mix in: use oklab, srgb-linear or srgb"):
        color.mix("red", "blue", 0.5, "linear")


def test_a_colour_dodge_multiplies_the_channels_of_a_colour_by_more_than_one():
    # A channel is divided by what is left of one, so 1 - 1 / 1.45 makes it 1.45 times as much, and no more than full.
    flared = color.blend("#806040", (0, 1 - 1 / 1.07, 1 - 1 / 1.45), "color-dodge")
    assert flared == pytest.approx((0x80 / 255, 0x60 / 255 * 1.07, 0x40 / 255 * 1.45, 1))
    assert color.blend("#8060f0", (0, 0, 0.5), "color-dodge")[2] == 1


# How one colour blends with another: the names CSS gives, and the sum.
MODES = ("normal", "multiply", "screen", "overlay", "darken", "lighten", "color-dodge", "color-burn", "hard-light",
         "soft-light", "difference", "exclusion", "hue", "saturation", "color", "luminosity", "plus-lighter")


def test_a_colour_blended_with_another_is_what_a_layer_of_the_one_over_the_other_shows():
    def painted(under, over, mode):
        pen = Graphics(4, 4)
        pen.no_stroke()
        pen.fill(under)
        pen.rect(0, 0, 4, 4)
        with pen.layer(blend_mode=mode):
            pen.fill(over)
            pen.rect(0, 0, 4, 4)
        return render_cpu(pen.finish(), 4, 4).pixel(2, 2)

    pairs = [("#5ce08a", "#ffd27a"), ("#336699", "#cc3366"), ("#e0e4ea", "#2030c0"), ("#181c20", "#f0d020"),
             ("#808080", "#c04010"), ("#5ce08a", "#ffd27a80"), ("#336699c0", "#cc3366c0")]
    for under, over in pairs:
        for mode in MODES:
            blended = [part * 255 for part in color.blend(under, over, mode)]
            assert blended == pytest.approx(painted(under, over, mode), abs=1.5), (under, over, mode)


def test_a_colour_blends_by_the_names_css_has_and_in_a_part_by_its_alpha():
    ink, flash = "#336699", "#ffcc00"
    assert color.blend(ink, flash, "multiply") == pytest.approx((0.2, 0.32, 0, 1))
    assert color.blend(ink, flash, "screen") == pytest.approx((1, 0.88, 0.6, 1))
    assert color.blend(ink, flash) == color.rgba(flash)
    half = color.blend(ink, color.with_alpha(flash, 0.5), "screen")
    assert half == pytest.approx(color.mix(ink, color.blend(ink, flash, "screen"), 0.5, "srgb"))
    # The ends, where a channel would be divided by nothing.
    for mode in MODES:
        for pair in (("black", "white"), ("white", "black"), ("black", "black"), ("white", "white")):
            assert all(0 <= part <= 1 for part in color.blend(*pair, mode))
        assert color.blend("transparent", "transparent", mode) == (0, 0, 0, 0)
        assert color.blend("transparent", flash, mode) == pytest.approx(color.rgba(flash))
        assert color.blend(ink, "transparent", mode) == pytest.approx(color.rgba(ink))
    with pytest.raises(ValueError, match="'dodge' is not how one colour blends with another: use one of normal, mult"):
        color.blend(ink, flash, "dodge")
