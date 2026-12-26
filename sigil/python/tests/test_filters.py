import math
import re
from pathlib import Path

import numpy
import pytest

import sigil
from sigil import Graphics, fills, filters
from sigil.compositor import _signature, solid
from sigil.painter import Painter, sources

WIDTH, HEIGHT = 96, 64


def badge():
    """A gold disc with a bar cut across it, in the middle of the size here."""
    graphics = Graphics(WIDTH, HEIGHT)
    graphics.no_stroke()
    graphics.fill("#d9a441")
    graphics.circle(48, 32, 15)
    graphics.fill("#20303c")
    graphics.rect(38, 29, 20, 6)
    return graphics


def block(color="#808080", x=40, y=24, width=16, height=16):
    """One rectangle, in the middle of the size here unless it is said where."""
    graphics = Graphics(WIDTH, HEIGHT)
    graphics.no_stroke()
    graphics.fill(color)
    graphics.rect(x, y, width, height)
    return graphics


#: Every filter, with more than one of its options said.
EVERY = {
    "blur": lambda drawing: filters.blur(drawing, 3),
    "blur across": lambda drawing: filters.blur(drawing, (6, 1)),
    "blur along": lambda drawing: filters.blur(drawing, (6, 0), angle="30deg"),
    "colour": lambda drawing: filters.contrast(filters.hue_rotate(filters.sepia(drawing), "90deg"), 1.5),
    "drop_shadow": lambda drawing: filters.drop_shadow(drawing, x=4, y=6, std_deviation=2, color="#30406080"),
    "dilate": lambda drawing: filters.morphology(drawing, "dilate", radius=(3, 1.5)),
    "erode": lambda drawing: filters.morphology(drawing, "erode", radius=2),
    "outline": lambda drawing: filters.outline(drawing, "tomato", width=2.5),
    "wide outline": lambda drawing: filters.outline(drawing, "tomato", width=12),
    "bevel": lambda drawing: filters.bevel(drawing, size=6, azimuth="200deg"),
    "displacement_map": lambda drawing: filters.displacement_map(
        drawing, fills.turbulence(type="fractalNoise", base_frequency=0.05), scale=16),
    "glow": lambda drawing: filters.glow(drawing, radius=10, strength=1.5),
    "glow in a colour": lambda drawing: filters.glow(drawing, radius=10, color="teal"),
    "bright_pass": lambda drawing: filters.bright_pass(drawing, threshold=0.5, knee=0.4),
    "bloom": lambda drawing: filters.bloom(drawing, radius=10, strength=1.5, threshold=0.5, knee=0.1),
}


def drawn(composition, scale=1.0):
    """The pixels of a composition made at the size here: red, green, blue and alpha, not premultiplied."""
    painter = Painter()
    composed = painter.composition(composition)
    image = sigil.device().render(composed._native(), sources(painter.surfaces, scale), WIDTH, HEIGHT,
                                  scale).image()
    pixels = numpy.frombuffer(image.rgba8(), dtype=numpy.uint8)
    return pixels.reshape(image.height, image.width, 4).astype(float)


def premultiplied(pixels):
    return numpy.concatenate([pixels[..., :3] * pixels[..., 3:] / 255.0, pixels[..., 3:]], axis=-1)


def test_a_filter_looks_the_same_at_any_scale(needs_device):
    apart, unchanged = {}, []
    plain = premultiplied(drawn(filters.css(badge(), "none")))
    for name, made in EVERY.items():
        fine = premultiplied(drawn(made(badge()), 2.0))
        halved = (fine[::2, ::2] + fine[1::2, ::2] + fine[::2, 1::2] + fine[1::2, 1::2]) / 4.0
        coarse = premultiplied(drawn(made(badge())))
        apart[name] = abs(halved - coarse).mean()
        if abs(coarse - plain).mean() < 1.0:
            unchanged.append(name)
    assert unchanged == []
    assert {name: difference for name, difference in apart.items() if difference > 1.0} == {}


def test_a_filter_whose_numbers_move_is_one_program_and_the_same_composition():
    under = solid("#d9a441")
    for name, made in EVERY.items():
        assert made(under) == made(under), name
    pairs = [
        (lambda amount: filters.brightness(filters.saturate(under, amount), amount)),
        (lambda amount: filters.bevel(under, size=amount, azimuth=amount)),
        (lambda amount: filters.glow(under, radius=amount, strength=amount, color="gold")),
        (lambda amount: filters.outline(under, "gold", width=amount)),
        (lambda amount: filters.drop_shadow(under, x=amount, std_deviation=amount)),
        (lambda amount: filters.blur(under, (amount, 2), angle=amount)),
    ]
    for made in pairs:
        assert made(0.5) != made(1.5)
        assert _signature(made(0.5)) == _signature(made(1.5))


def test_colours_are_what_css_makes_of_them_and_a_chain_is_one_pass(needs_device):
    red, green, blue = (channel / 255.0 for channel in (200, 100, 50))
    grey = 0.2126 * red + 0.7152 * green + 0.0722 * blue
    vivid = [0.213 * red + 0.715 * green + 0.072 * blue]
    expected = {
        "brightness(1.2)": (red * 1.2, green * 1.2, blue * 1.2, 1),
        "brightness(50%)": (red / 2, green / 2, blue / 2, 1),
        "contrast(2)": (2 * red - 0.5, 2 * green - 0.5, 0, 1),
        "grayscale()": (grey, grey, grey, 1),
        "grayscale(7)": (grey, grey, grey, 1),
        "invert(1)": (1 - red, 1 - green, 1 - blue, 1),
        "invert(50%)": (0.5, 0.5, 0.5, 1),
        "opacity(25%)": (red, green, blue, 0.25),
        "saturate(0)": (*vivid * 3, 1),
        "sepia()": (0.393 * red + 0.769 * green + 0.189 * blue, 0.349 * red + 0.686 * green + 0.168 * blue,
                    0.272 * red + 0.534 * green + 0.131 * blue, 1),
        "hue-rotate(0.5turn)": (2 * vivid[0] - red, 2 * vivid[0] - green, 2 * vivid[0] - blue, 1),
        # Each function is given what the one before it answered, held to what a colour can be.
        "brightness(3) brightness(0.5)": (0.5, 0.5, blue * 1.5, 1),
        "invert() opacity(0.5) invert()": (red, green, blue, 0.5),
    }
    wrong = {}
    for text, color in expected.items():
        made = filters.css(solid((red, green, blue)), text)
        assert made.inputs == (solid((red, green, blue)),), text
        pixel = drawn(made)[32, 48]
        # What is half see-through holds its colour in half the steps.
        if abs(pixel - numpy.array([min(max(part, 0.0), 1.0) for part in color]) * 255).max() > 1.5 / color[3]:
            wrong[text] = tuple(pixel)
    assert wrong == {}


def test_css_text_is_read_as_the_functions_it_names():
    under = solid("gold")
    said = {
        "none": under,
        " BLUR( 3pt )  sepia(50%)": filters.sepia(filters.blur(under, 4), 0.5),
        "blur() hue-rotate(0)": filters.hue_rotate(filters.blur(under, 0)),
        "hue-rotate(-90deg)": filters.hue_rotate(under, -math.pi / 2),
        "drop-shadow(1px -2px)": filters.drop_shadow(under, x=1, y=-2),
        "drop-shadow(0 4px 3px rgb(0 0 0 / 50%))": filters.drop_shadow(under, y=4, std_deviation=3,
                                                                       color=(0, 0, 0, 0.5)),
        "drop-shadow(red 0 4px)": filters.drop_shadow(under, y=4, color="red"),
    }
    assert {text for text, made in said.items() if filters.css(under, text) != made} == set()
    for text in ("", "blur", "blur(4px", "blur(4em)", "blur(-1px)", "fade(1)", "saturate(-1)", "sepia(a)", "none none",
                 "drop-shadow(4px)", "drop-shadow(1px red 2px)", "drop-shadow(1px 2px -3px)", "blur(1px), sepia()"):
        with pytest.raises(ValueError):
            filters.css(under, text)


def test_a_blur_spreads_as_far_as_its_deviation_along_its_own_axes(needs_device):
    def spread(composition):
        """The deviations of what is drawn across, down and along the diagonal that falls to the right."""
        weights = drawn(composition)[..., 3]
        down, across = numpy.mgrid[:HEIGHT, :WIDTH]
        across, down = across - 47.5, down - 31.5
        total = weights.sum()
        return [math.sqrt((weights * away ** 2).sum() / total)
                for away in (across, down, (across + down) / math.sqrt(2))]

    dot = block("white", 46, 30, 4, 4)
    own = spread(dot)[0]
    grown = lambda deviation: math.sqrt(own ** 2 + deviation ** 2)
    between = math.sqrt((grown(8) ** 2 + grown(2) ** 2) / 2)
    for composition, expected in (
        (filters.blur(dot, 5), (grown(5), grown(5), grown(5))),
        (filters.blur(dot, (8, 2)), (grown(8), grown(2), between)),
        (filters.blur(dot, (8, 2), angle="90deg"), (grown(2), grown(8), between)),
        (filters.blur(dot, (8, 0), angle="45deg"), (grown(8 / math.sqrt(2)), grown(8 / math.sqrt(2)), grown(8))),
    ):
        assert spread(composition) == pytest.approx(expected, rel=0.08)


def test_a_shape_grows_and_thins_by_the_radius_and_is_outlined_by_the_width(needs_device):
    def covered(composition):
        """How far across the middle row and down the middle column what is drawn reaches."""
        alpha = drawn(composition)[..., 3] / 255.0
        return alpha[32].sum(), alpha[:, 48].sum()

    square = block()
    assert covered(filters.morphology(square, "dilate", radius=3)) == pytest.approx((22, 22), abs=0.1)
    assert covered(filters.morphology(square, "erode", radius=(3, 1))) == pytest.approx((10, 14), abs=0.1)
    assert covered(filters.morphology(square, "dilate", radius=(0, 2.5))) == pytest.approx((16, 21), abs=0.1)
    lined = drawn(filters.outline(square, "red", width=4))
    assert covered(filters.outline(square, "red", width=4)) == pytest.approx((24, 24), abs=0.1)
    assert covered(filters.outline(square, "red", width=0.5)) == pytest.approx((17, 17), abs=0.1)
    assert tuple(lined[32, 48]) == (128, 128, 128, 255) and tuple(lined[32, 38]) == (255, 0, 0, 255)
    # The outline is round a corner, where a dilated square has a corner still.
    assert lined[20, 36, 3] == 0
    assert drawn(filters.morphology(square, "dilate", radius=4))[20, 36, 3] == 255


def test_an_outline_is_whole_round_what_is_thin_and_what_is_small_however_wide_it_is(needs_device):
    rows, columns = numpy.mgrid[0:HEIGHT * 2, 0:WIDTH * 2] / 2 + 0.25
    apart = {}
    for width in (4, 9, 17, 26):
        for scale in (1, 2):
            hair = drawn(filters.outline(block("white", x=20, y=32, width=56, height=1), "red", width=width), scale)
            dot = drawn(filters.outline(block("white", x=48, y=32, width=1, height=1), "red", width=width), scale)
            across, down = (axis[::3 - scale, ::3 - scale] + (0.25 if scale == 1 else 0) for axis in (columns, rows))
            for name, pixels, left, right in (("hair", hair, 20, 76), ("dot", dot, 48, 49)):
                far = numpy.hypot(across - across.clip(left, right), down - down.clip(32, 33))
                wrong = abs(pixels[..., 3] / 255 - numpy.clip((width - far) * scale + 0.5, 0, 1))
                # A pixel that the edge runs through is covered in part.
                apart[name, width, scale] = wrong[abs(far - width) > 1 / scale].max(), wrong.max()
    assert {case: found for case, found in apart.items() if found[0] > 0.01 or found[1] > 0.75} == {}


def test_an_outline_of_what_is_faint_is_as_faint(needs_device):
    lined = drawn(filters.outline(block("#ffffff80"), "red", width=6))
    assert lined[32, 36, 3] == pytest.approx(128, abs=1) and lined[32, 32, 3] == 0


def test_a_shadow_falls_beneath_where_it_is_cast_and_not_in_from_past_the_edge(needs_device):
    shadowed = drawn(filters.drop_shadow(block(), x=10, y=6, color="#0000ff80"))
    assert tuple(shadowed[32, 48]) == (128, 128, 128, 255)
    assert tuple(shadowed[44, 60]) == (0, 0, 255, 128)
    assert shadowed[26, 60, 3] == 0
    # A drawing that fills its size casts nothing into it: what is past the edge is not drawn.
    whole = drawn(filters.drop_shadow(filters.opacity(solid("white"), 0.5), x=20, color="black"))
    assert whole[32, 5, 3] == pytest.approx(128, abs=1) and whole[32, 50, 3] == pytest.approx(192, abs=1)


def test_a_bevel_lights_the_edge_that_faces_the_light_and_leaves_the_middle(needs_device):
    raised = drawn(filters.bevel(block(x=28, y=12, width=40, height=40), size=4, azimuth="180deg"))
    left, middle, right, top = raised[32, 28], raised[32, 48], raised[32, 67], raised[12, 48]
    assert left[0] > 150 and right[0] < 100 and abs(top[0] - 128) < abs(left[0] - 128) / 2
    assert tuple(middle) == (128, 128, 128, 255)
    # A face that shines is brightest inside its edge, where it leans halfway to the light, and more narrowly so.
    square = block(x=28, y=12, width=40, height=40)
    bands = [drawn(filters.bevel(square, size=8, depth=12, azimuth="180deg", specular_exponent=exponent),
                   4.0)[128, 112:144, 0] for exponent in (1, 60)]
    assert all(2 < numpy.argmax(band) < 30 and band[0] < band.max() - 40 for band in bands)
    assert (bands[1] > 160).sum() < (bands[0] > 160).sum()
    # Turned round, the light falls on the other side; the drawing keeps its shape.
    turned = drawn(filters.bevel(block(x=28, y=12, width=40, height=40), size=4, azimuth="0deg"))
    assert abs(turned[32, 67] - left).max() <= 2 and abs(turned[32, 28] - right).max() <= 2
    assert abs(raised[..., 3] - drawn(filters.css(block(x=28, y=12, width=40, height=40), "none"))[..., 3]).max() == 0


def test_a_displacement_reads_half_the_scale_on_where_its_channel_is_full(needs_device):
    def left_and_top(composition):
        alpha = drawn(composition)[..., 3]
        return int(numpy.argmax(alpha.max(axis=0) > 127)), int(numpy.argmax(alpha.max(axis=1) > 127))

    for color, options, expected in (
        ("#ff0000", {}, (32, 32)),
        ("#00ff00", {}, (48, 16)),
        ("#00ff00", {"x_channel_selector": "G", "y_channel_selector": "R"}, (32, 32)),
        ("#000000", {"x_channel_selector": "A", "y_channel_selector": "A"}, (32, 16)),
    ):
        assert left_and_top(filters.displacement_map(block(), solid(color), scale=16, **options)) == expected


def test_a_glow_lies_behind_the_drawing_and_reaches_about_its_radius(needs_device):
    square = block("#ff000080")
    lit = premultiplied(drawn(filters.glow(square, radius=8)))
    plain = premultiplied(drawn(filters.css(square, "none")))
    assert (lit >= plain - 1).all()
    assert tuple(drawn(filters.glow(block(), radius=8, color="gold", strength=3))[32, 48]) == (128, 128, 128, 255)
    assert lit[32, 36, 0] > 10 and lit[32, 36, 1] == 0 and lit[32, 26, 3] <= 1
    colored = drawn(filters.glow(square, radius=8, color="#0000ff"))
    assert colored[32, 36, 2] == 255 and colored[32, 36, 0] == 0
    twice = premultiplied(drawn(filters.glow(square, radius=8, strength=2)))
    assert twice[32, 36, 3] == pytest.approx(2 * lit[32, 36, 3], abs=2)
    assert abs(premultiplied(drawn(filters.glow(square, strength=0))) - plain).max() <= 1


def test_what_is_bright_is_kept_by_its_strongest_channel_from_the_threshold_to_the_knee_above_it(needs_device):
    def kept(color, **options):
        """How much of a colour is kept, and whether it is the same colour still."""
        shown = drawn(filters.bright_pass(block(color), **options))[32, 48]
        return round(shown[3] / 255, 2)

    given = dict(threshold=0.4, knee=0.4)
    # Half way along the knee is a half of the curve, and past it all is kept.
    assert [kept(color, **given) for color in ("#404040", "#666666", "#999999", "#cccccc", "#ffffff")] == [0, 0, 0.5, 1, 1]
    # The strongest channel says it, not how light the colour looks.
    assert kept("#0000ff", **given) == kept("#00ff00", **given) == 1
    blue = drawn(filters.bright_pass(block("#2040ff"), **given))[32, 48]
    assert tuple(blue) == (0x20, 0x40, 0xFF, 255)
    # A faint light is as bright as the light, and as faint as it was.
    assert kept("#ffffff40", **given) == round(0x40 / 255, 2)
    # No knee is a hard edge, and white is kept however high the threshold and however wide the knee.
    assert [kept(color, threshold=0.5, knee=0) for color in ("#7e7e7e", "#828282")] == [0, 1]
    assert kept("#ffffff", threshold=0.9, knee=1) == kept("#ffffff", threshold=1, knee=0) == 1


def test_a_bloom_lights_what_is_round_the_bright_part_and_the_dark_gives_none(needs_device):
    lamps = Graphics(WIDTH, HEIGHT)
    lamps.no_stroke()
    lamps.fill("#101010")
    lamps.rect(0, 0, WIDTH, HEIGHT)
    lamps.fill("#ffb040")
    lamps.rect(20, 24, 12, 16)
    lamps.fill("#504030")
    lamps.rect(64, 24, 12, 16)
    plain = drawn(filters.css(lamps, "none"))
    lit = drawn(filters.bloom(lamps, radius=12, threshold=0.6, knee=0.2))
    assert (lit >= plain - 1).all()
    assert lit[32, 35, 0] > plain[32, 35, 0] + 40, "beside the lamp"
    assert abs(lit[20:44, 60:80] - plain[20:44, 60:80]).max() <= 1, "round what is dark"
    assert lit[32, 26, 2] > plain[32, 26, 2], "over the lamp as well"
    assert abs(drawn(filters.bloom(lamps, strength=0)) - plain).max() <= 1
    # Screened by hand from the same bright part, it is the same.
    from sigil.compositor import layer, stack

    light = filters.bright_pass(lamps, threshold=0.6, knee=0.2)
    layered = drawn(stack(lamps, layer(light, blur=6, blend_mode="screen")))
    assert abs(layered - lit).max() <= 2


def test_black_gives_no_light_and_casts_no_dark_at_any_threshold(needs_device):
    for knee in (0, 0.2):
        assert drawn(filters.bright_pass(block("#000000"), threshold=0, knee=knee)).max() == 0, knee
        assert drawn(filters.bloom(block("#000000"), radius=20, threshold=0, knee=knee))[32, 36, 3] == 0, knee
    # Anything lighter is kept whole at a threshold of 0 with no knee.
    assert tuple(drawn(filters.bright_pass(block("#204060"), threshold=0, knee=0))[32, 48]) == (0x20, 0x40, 0x60, 255)


def test_a_bloom_of_a_drawing_with_nothing_round_it_lies_on_what_is_beneath(needs_device):
    lit = drawn(filters.bloom(block("#ffffff"), radius=12))
    assert 0 < lit[32, 36, 3] < 255 and tuple(lit[32, 36, :3]) == (255, 255, 255)
    assert lit[32, 10, 3] == 0
    assert filters.spread(filters.bloom(block(), radius=12)) == 18


def test_what_a_filter_cannot_be_given_is_refused_by_name():
    under = solid("gold")
    for made, said in (
        (lambda: filters.color_matrix(under, [1, 0, 0]), "twenty numbers"),
        (lambda: filters.morphology(under, "grow", radius=1), "dilate or erode"),
        (lambda: filters.displacement_map(under, under, scale=1, x_channel_selector="X"), "x_channel_selector"),
        (lambda: filters.blur(under, -1), "std_deviation"),
        (lambda: filters.outline(under, "red", width="1em"), "width"),
        (lambda: filters.glow(under, strength=-1), "strength"),
        (lambda: filters.bright_pass(under, threshold=1.5), "'threshold' takes a number from 0 to 1"),
        (lambda: filters.bloom(under, knee=-0.1), "'knee' takes a number from 0 to 1"),
        (lambda: filters.bloom(under, radius=-1), "radius"),
    ):
        with pytest.raises(ValueError, match=said):
            made()
    with pytest.raises(TypeError):
        filters.blur("gold", 4)


def test_a_bevel_is_lit_from_its_elevation_in_the_colour_of_its_highlight(needs_device):
    def edges(**options):
        raised = drawn(filters.bevel(block(x=28, y=12, width=40, height=40), size=4, azimuth="180deg", **options))
        return raised[32, 28], raised[32, 67]

    # Under a light straight above no side is nearer it than another; under a low one, one is.
    near, far = edges(elevation="90deg")
    assert abs(near - far).max() <= 1 and near[0] <= 128
    near, far = edges(elevation="30deg")
    assert near[0] > 160 and far[0] < 110
    red, green, blue, _ = edges(highlight="#ff0000")[0]
    assert red > 128 > green == blue


def test_the_specimen_of_filters_shows_every_one_of_them():
    written = (Path(__file__).parents[2] / "sketches" / "filters.py").read_text(encoding="utf-8")
    shown = set(re.findall(r"\b([a-z_]+)\(", written[written.index("\nFILTERS = ["):written.index("\n]\n")]))
    assert set(filters.__all__) - shown == set()
