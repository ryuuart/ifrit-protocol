"""What an element declares of filters, masks, corner shapes, motion paths and fills, each a module's own work."""

import functools

import numpy
import pytest

import sigil
from sigil import Graphics, Path, arrange, filters
from sigil.compositor import shader, solid
from sigil.elements import Shadow, Tree, box, conic_gradient, image, linear_gradient, radial_gradient, row, rule, text
from sigil.elements.between import mixing
from sigil.painter import Painter
from sigil.session import ComposedFrame, Session

from conftest import boxed

SIZE = 80


def tree(*described, size=SIZE, **declared):
    made = Tree(size, size, **declared)
    made.render(list(described))
    return made


def framed(made, scale=1.0):
    painter = Painter(pixel_ratio=scale)
    composed = painter.composition(made)
    return ComposedFrame(made.width, made.height, 0.0, 0, painter.surfaces, composed, scale)


def pixels(made, target="cpu", scale=1.0):
    """The levels of a tree's picture, row by row."""
    image = framed(made, scale).render(target, scale)
    return numpy.frombuffer(bytes(image.rgba8()), dtype=numpy.uint8).reshape(image.height, image.width, 4).astype(int)


def badge(*held, **declared):
    return box(*held,
               **{"position": "absolute", "left": 20, "top": 20, "width": 40, "height": 40, "background": "#ff0000",
                  **declared})


def alike(one, other, within=2):
    return int(abs(one - other).max()) <= within


def test_blur_drop_shadow_and_opacity_filter_an_element_as_layers_and_need_no_device():
    filtered = tree(badge(filter="drop-shadow(4px 6px 0 #0000ff) opacity(50%)"))
    assert not framed(filtered).needs_device
    shown = pixels(filtered)
    # The shadow falls outside the element and is faded with it, since the first filter runs first.
    assert abs(shown[62, 62] - (0, 0, 255, 128)).max() <= 2 and abs(shown[40, 40] - (255, 0, 0, 128)).max() <= 2
    assert alike(pixels(tree(badge(filter="blur(3px)"))), pixels(tree(badge(blur=3))), 0)
    assert alike(pixels(tree(badge(filter="none"))), pixels(tree(badge())), 0)


def test_a_filter_is_what_the_filters_module_makes_of_the_element_and_all_it_holds(needs_device):
    held = box(width=10, height=10, background="#00ff00")
    plain = tree(badge())
    for declared, made in (
            ("hue-rotate(90deg) saturate(0.5)", lambda drawing: filters.css(drawing, "hue-rotate(90deg) saturate(0.5)")),
            (["invert(1)", functools.partial(filters.glow, radius=6, color="gold")],
             lambda drawing: filters.glow(filters.invert(drawing), radius=6, color="gold")),
            (filters.glow, filters.glow)):
        whole = tree(box(position="absolute", inset=0))
        described = box(held, position="absolute", left=20, top=20, width=40, height=40, background="#ff0000")
        plain.render(described)
        expected = Graphics(SIZE, SIZE)
        expected.image(made(plain), 0, 0, SIZE, SIZE)
        whole.render(box(held, position="absolute", left=20, top=20, width=40, height=40, background="#ff0000",
                         filter=declared))
        assert alike(pixels(whole, "device"), pixels(expected, "device")), declared


def test_a_backdrop_filter_filters_what_was_painted_beneath_within_the_outline(needs_device):
    shown = pixels(tree(badge(), box(position="absolute", left=30, top=0, width=50, height=80, border_radius=20,
                                     backdrop_filter="invert(1)", key="glass"), background="#ffffff"), "device")
    assert tuple(shown[40, 25]) == (255, 0, 0, 255) and tuple(shown[40, 45]) == (0, 255, 255, 255)
    # Past its rounded corner, and over what is painted after it, nothing is filtered.
    assert tuple(shown[1, 31]) == (255, 255, 255, 255) and tuple(shown[5, 55]) == (0, 0, 0, 255)
    # A turned element filters what is beneath where it is painted.
    turned = pixels(tree(badge(), box(position="absolute", left=30, top=0, width=20, height=80, rotate="90deg",
                                      backdrop_filter="invert(1)"), background="#ffffff"), "device")
    assert tuple(turned[40, 25]) == (0, 255, 255, 255) and tuple(turned[25, 40]) == (255, 0, 0, 255)


def test_a_mask_shows_an_element_where_it_is_opaque_or_light(needs_device):
    dots = Graphics(20, 20)
    dots.no_stroke()
    dots.fill("#ffffff")
    dots.rect(0, 0, 10, 20)
    tile = sigil.render_cpu(dots.finish(), 20, 20)
    half = linear_gradient("to right", "black", ("black", 0.5), ("transparent", 0.5), "transparent")
    light = linear_gradient("to right", "white", ("white", 0.5), ("black", 0.5), "black")
    #: Which of the four quarters across the element show.
    found = {
        "a gradient": (dict(mask_image=half), "1100"),
        "CSS's text": (dict(mask_image="linear-gradient(to right, #000 50%, #0000 50%)"), "1100"),
        "by how light it is": (dict(mask_image=light, mask_mode="luminance"), "1100"),
        "an image as large as it is, repeated": (dict(mask_image=tile), "1010"),
        "an image over the box": (dict(mask_image=tile, mask_size="cover"), "1100"),
        "a drawing": (dict(mask_image=dots), "1000"),
        "a drawing at a size": (dict(mask_image=dots, mask_size=("100%", 40)), "1100"),
        "none": (dict(mask_image="none"), "1111"),
    }
    for name, (declared, quarters) in found.items():
        shown = pixels(tree(badge(**declared), background="#0000ff"), "device")
        colours = [tuple(shown[25, 25 + 10 * index]) for index in range(4)]
        assert colours == [(255, 0, 0, 255) if each == "1" else (0, 0, 255, 255) for each in quarters], name
    # It is cut to the box, as CSS clips a mask to it, so a shadow outside goes.
    shaded = badge(box_shadow=Shadow(0, 0, 10), mask_image=linear_gradient("black", "black"))
    assert alike(pixels(tree(shaded)), pixels(tree(badge())), 1)
    assert not framed(tree(badge(mask_image=half))).needs_device


def test_a_composition_that_a_function_answers_for_a_mask_is_made_at_the_size_of_the_box_as_one_given_is(needs_device):
    fades = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(uv.x); }")
    drawing = Graphics(40, 40)
    drawing.no_stroke()
    drawing.fill("#ffffff")
    drawing.rect(0, 0, 10, 40)
    for mode in ("alpha", "luminance"):
        for mask in (fades, drawing):
            given, answered = (pixels(tree(badge(mask_image=each, mask_mode=mode), size=160), "device")
                               for each in (mask, lambda width, height: mask))
            assert alike(given, answered, 1), (mode, mask)
    assert abs(int(given[40, 25, 3]) - 255) <= 1 and given[40, 45, 3] == 0
    faded = pixels(tree(badge(mask_image=lambda width, height: fades), size=160), "device")
    assert [int(faded[40, x, 3]) for x in (20, 40, 59)] == pytest.approx([3, 131, 252], abs=2)


def test_effects_are_stated_by_a_rule_and_refused_by_name():
    stylesheet = [rule(".soft", filter="blur(3px)", mask_image=linear_gradient("black", "transparent"))]
    ruled = tree(badge(classes="soft"), stylesheet=stylesheet)
    assert alike(pixels(ruled),
                 pixels(tree(badge(filter="blur(3px)", mask_image=linear_gradient("black", "transparent")))), 0)
    for declared, message in ((dict(filter="blurry(3px)"), "blurry"), (dict(filter=3), "'filter' takes CSS's filter"),
                              (dict(mask_image=3), "'mask_image' takes"), (dict(mask_mode="alpha2"), "'mask_mode'"),
                              (dict(mask_size="wide 3px 4px"), "'mask_size'")):
        with pytest.raises((TypeError, ValueError), match=message):
            box(**declared)


def test_a_filter_that_changes_records_nothing_of_the_element_again(needs_device):
    held = [text("held"), box(width=9, height=9, background="#00ff00")]
    made = tree()
    for amount in (0.1, 0.2):
        made.render(box(*held, key="a", width=40, height=40, filter=f"invert({amount})"))
        framed(made)
    before = made.counts
    made.render(box(*held, key="a", width=40, height=40, filter="invert(0.3)"))
    framed(made)
    # The surface alone is recorded: the element's own recording is filtered another way.
    assert (made.counts - before).recorded == 1
    # The same again, written afresh, states nothing.
    before = made.counts
    glowing = [box(width=9, filter=functools.partial(filters.glow, radius=4)) for _ in range(2)]
    assert glowing[0] == glowing[1]
    made.render(box(*held, key="a", width=40, height=40, filter="invert(0.3)"))
    assert (made.counts - before).stated == 0


def described(number):
    """Effects beside, inside and over parts that rest while one box changes."""
    ink = f"rgb({40 * number % 255} 90 160)"
    card = [box(text(f"{name} steady " * 3, font_size=6), key=name, width=36, height=30, padding=4,
                background="#c08040", color="#ffffff", border_radius=6, box_shadow=Shadow(0, 1, 4)) for name in "ab"]
    return [box(width=10, height=10, background=ink), row(*card, gap=4),
            row(box(*card[:1], key="blurred", filter="blur(1.5px)"), box(*card[:1], key="grey", filter="grayscale(1)"),
                box(*card[:1], key="masked", mask_image=linear_gradient("black", "transparent")), gap=4),
            box(position="absolute", left=10, top=20, width=60, height=30, key="glass",
                backdrop_filter="blur(3px) brightness(1.2)", border_radius=8, background="#ffffff22")]


def test_a_tree_with_effects_shown_live_is_the_still_of_it(needs_device):
    @sigil.sketch(size=(140, 120))
    class Live:
        def setup(self):
            self.tree = Tree(140, 120, background="#304050", gap=4, padding=4)

        def draw(self):
            self.tree.render(described(Live.at))
            return self.tree

    for scale in (1.0, 2.0):
        live = Session(Live)
        for number in range(8):
            Live.at = number
            shown = live.frame(number / 60).draw("live", scale).image()
            fresh = Tree(140, 120, background="#304050", gap=4, padding=4)
            fresh.render(described(number))
            still = pixels(fresh, "device", scale)
            shown = numpy.frombuffer(bytes(shown.rgba8()), dtype=numpy.uint8).reshape(still.shape).astype(int)
            assert alike(shown, still, 4), (number, scale)
        # The parts beside the ones with effects are still shown from textures.
        assert live.instance.tree.counts.textured > 0


def test_a_gradient_repeats_and_reflects_past_its_first_and_last_stops():
    red, blue = (255, 0, 0, 255), (0, 0, 255, 255)

    def across(fill, *places):
        shown = pixels(tree(box(width=SIZE, height=SIZE, background=fill)))
        return [tuple(shown[y, x]) for x, y in places]

    stripes = linear_gradient("to right", ("#f00", "4px"), ("#f00", "8px"), ("#00f", "8px"), ("#00f", "12px"),
                              spread_method="repeat")
    assert across(stripes, (1, 5), (5, 5), (9, 5), (14, 5), (18, 5)) == [blue, red, blue, red, blue]
    assert stripes == box(background="repeating-linear-gradient(to right, #f00 4px 8px, #00f 8px 12px)").own["background"]
    rings = across("repeating-radial-gradient(circle at left top, #f00 4px 8px, #00f 8px 12px)",
                   (1, 1), (6, 0), (10, 0), (14, 0), (18, 0))
    assert rings == [blue, red, blue, red, blue]
    turns = "repeating-conic-gradient(from 0deg, #f00 0deg 45deg, #00f 45deg 90deg)"
    assert across(turns, (50, 5), (75, 30), (75, 50), (50, 75), (5, 30)) == [red, blue, red, blue, red]
    assert box(background="conic-gradient(red, blue)").own["background"] == conic_gradient("red", "blue")
    back = across(linear_gradient("to right", ("#f00", 0), ("#00f", 0.25), spread_method="reflect"), (0, 0),
                  (20, 0), (39, 0))
    assert [max(abs(a - b) for a, b in zip(one, other)) < 12 for one, other in zip(back, (red, blue, red))] == [True] * 3
    for wrong, message in (("linear-gradient(red)", "at least two stops"), ("radial-gradient(9 at x, red, blue)", "9")):
        with pytest.raises(ValueError, match=message):
            box(background=wrong)


# -- the size of a radial gradient ---------------------------------------


def reaching(fill, places, width=100, height=100):
    """The colours a box filled with a gradient from red to blue shows at some places."""
    shown = pixels(tree(box(width=width, height=height, background=fill), size=200))
    return [tuple(int(part) for part in shown[y, x][:3]) for x, y in places]


def near(ones, others, within=12):
    return all(abs(a - b) <= within for one, other in zip(ones, others, strict=True) for a, b in zip(one, other))


RED, HALF, BLUE = (255, 0, 0), (128, 0, 128), (0, 0, 255)


def test_a_circle_of_a_stated_length_reaches_its_last_colour_that_far_from_its_point():
    middle_out = ((50, 50), (60, 50), (50, 60), (70, 50), (50, 71), (95, 50))
    for fill in (radial_gradient("#f00", "#00f", size="20px"), radial_gradient("#f00", "#00f", size=20),
                 radial_gradient("#f00", "#00f", size="15pt", shape="circle"), "radial-gradient(circle 20px, #f00, #00f)",
                 "radial-gradient(20px, #f00, #00f)", "radial-gradient(20px circle at center, #f00, #00f)"):
        assert near(reaching(fill, middle_out), [RED, HALF, HALF, BLUE, BLUE, BLUE]), fill
        # It is as large in a box of any size.
        assert near(reaching(fill, ((75, 20), (85, 20), (95, 20)), 150, 40), [RED, HALF, BLUE]), fill
    assert box(background="radial-gradient(circle 749px at 50% 46%, red, blue)").own["background"] == radial_gradient(
        "red", "blue", size="749px", at=("50%", "46%"))


def test_an_ellipse_of_two_sizes_takes_its_shares_of_the_width_and_of_the_height():
    fill = radial_gradient("#f00", "#00f", size=("40%", "20%"))
    # In a box 100 by 50: forty units across, ten down.
    assert near(reaching(fill, ((50, 25), (70, 25), (90, 25), (50, 30), (50, 35)), 100, 50),
                [RED, HALF, BLUE, HALF, BLUE], 20)
    mixed = radial_gradient("#f00", "#00f", size=(30, "50%"), at="left top")
    assert near(reaching(mixed, ((0, 0), (15, 0), (30, 0), (0, 25), (0, 50))), [RED, HALF, BLUE, HALF, BLUE])
    for text, same in (("60% 40% at 50% 46%", dict(size=("60%", "40%"), at="50% 46%")),
                       ("ellipse 30px 50%", dict(size=("30px", "50%"))), ("30px 50% ellipse", dict(size="30px 50%")),
                       ("0 40%", dict(size=(0, "40%")))):
        assert box(background=f"radial-gradient({text}, red, blue)").own["background"] == radial_gradient(
            "red", "blue", **same), text


def test_a_gradient_of_a_stated_size_repeats_from_that_size_on_and_measures_its_stops_along_it():
    rings = reaching("repeating-radial-gradient(circle 10px at left top, #f00 0 50%, #00f 50% 100%)",
                     ((2, 0), (7, 0), (12, 0), (17, 0), (22, 0)))
    assert rings == [RED, BLUE, RED, BLUE, RED]
    assert near(reaching(radial_gradient("#f00", ("#00f", "10px"), size=("80%", "40%")), ((50, 50), (55, 50), (61, 50))),
                [RED, HALF, BLUE], 32)


def test_a_radial_gradient_with_no_extent_is_all_its_last_colour():
    assert reaching(radial_gradient("#f00", "#00f", size=0), ((50, 50), (0, 0))) == [BLUE, BLUE]
    assert reaching(radial_gradient("#f00", "#00f", size=("0%", "40%")), ((50, 50), (0, 0))) == [BLUE, BLUE]


def test_a_size_no_radial_gradient_has_is_refused_saying_what_to_write():
    for given, message in (
            (dict(size="20%"), "the size of a circle is a length and not '20%'"),
            (dict(size="20px 30px", shape="circle"), "a circle has one size and '20px 30px' is two"),
            (dict(size="20px", shape="ellipse"), "an ellipse has two sizes, across then down, and '20px' is one"),
            (dict(size=-4), "zero or more, not -4"), (dict(size=("1em", "2em")), "'1em' is not a length for 'size'"),
            (dict(size=(1, 2, 3)), "is not how far a radial fill reaches"),
            (dict(size="wide"), "'wide' is not how far a radial fill reaches: use closest-side, .*'28px', .*'60% 40%'")):
        with pytest.raises(ValueError, match=message):
            radial_gradient("red", "blue", **given)
    with pytest.raises(ValueError, match="'closest-side' does not say where it is laid"):
        box(background="radial-gradient(20px closest-side, red, blue)")


def test_an_images_pattern_fills_an_element():
    dot = Graphics(4, 4)
    dot.no_stroke()
    dot.fill("#00ff00")
    dot.rect(0, 0, 2, 4)
    shown = pixels(tree(badge(background=sigil.render_cpu(dot.finish(), 4, 4).pattern())))
    assert [tuple(shown[30, x]) for x in (21, 23, 57)] == [(0, 255, 0, 255), (0, 0, 0, 0), (0, 255, 0, 255)]


def test_everything_that_follows_an_outline_follows_the_shape_its_corners_are_cut_to():
    clear, red, black = (0, 0, 0, 0), (255, 0, 0, 255), (0, 0, 0, 255)

    def quarter(**declared):
        """What stands on the diagonal in from the top left corner, 40 units across with a radius of 16."""
        shown = pixels(tree(badge(border_radius=16, **declared)))
        return [tuple(shown[20 + each, 20 + each]) for each in range(20)]

    # How far in along the diagonal each shape begins.
    for shape, begins in (("square", 0), ("squircle", 2.5), ("round", 4.7), ("bevel", 8), ("scoop", 11.3), ("notch", 16),
                          (0, 8), (-1, 11.3)):
        seen = quarter(corner_shape=shape)
        assert seen[max(0, int(begins) - 1)] == (red if shape == "square" else clear), shape
        assert seen[int(begins) + 1] == red, shape
    # A border is as wide round the corner as along the sides, and what the element holds is cut inside it.
    edged = quarter(corner_shape="bevel", border_width=4, border_color="#000000")
    assert edged[9] == black and edged[13] == red
    held = pixels(tree(badge(box(width=40, height=40, background="#0000ff"), border_radius=16, corner_shape="bevel",
                             border_width=4, border_color="#000000", overflow="hidden")))
    assert tuple(held[29, 29]) == black and tuple(held[34, 34]) == (0, 0, 255, 255)
    # A shadow is cast by the shape, and an outline and a stroke run along it.
    shaded = quarter(corner_shape="notch", box_shadow=Shadow(0, 0, 0, 3, color="#0000ff"))
    assert shaded[11] == clear and shaded[14] == (0, 0, 255, 255)
    stroked = quarter(corner_shape="notch", stroke="#000000", stroke_width=2, stroke_align="inside")
    assert stroked[15] == clear and stroked[16] == black and stroked[19] == red
    # Two shapes are the first and third corners' and the other two's, and a square corner has none.
    two = pixels(tree(badge(border_radius=16, corner_shape="bevel square")))
    assert tuple(two[22, 22]) == clear and tuple(two[22, 57]) == red
    assert alike(pixels(tree(badge(corner_shape="scoop"))), pixels(tree(badge())), 0)
    with pytest.raises(ValueError, match="'corner_shape' takes round, squircle"):
        box(corner_shape="cut")


def test_an_element_stands_on_a_path_drawn_from_the_box_it_is_in():
    path = Path()
    path.move_to(10, 10)
    path.bezier_curve_to(30, 0, 40, 60, 60, 50)

    def middle(**declared):
        made = tree(box(box(key="on", width=20, height=10, offset_path=path, **declared),
                        position="absolute", left=5, top=8, width=70, height=70, padding=12))
        placed = made.find("on")
        # The point the element is painted at, from the corner of the box it is in, and the way its x axis faces.
        x, y = placed.transform.apply(10, 5)
        a, b, *_ = placed.transform.coefficients
        return x + 12, y + 12, numpy.arctan2(b, a), made

    for distance in (0, "50%", 20, "250%"):
        for turned in ("auto", "reverse", "30deg", "auto 45deg"):
            x, y, angle, _ = middle(offset_distance=distance, offset_rotate=turned)
            place = arrange.on_path(path, distance, offset_rotate=turned)
            assert (x, y) == pytest.approx((place.x, place.y))
            assert numpy.cos(angle - place.angle) == pytest.approx(1)
    x, y, angle, made = middle(offset_distance="50%")
    assert angle == pytest.approx(arrange.on_path(path, "50%").angle)
    assert made.hit_test(5 + x, 8 + y).key == "on" and boxed(made.find("on")) == (17, 20, 20, 10)
    assert made.bounds("on").center[:2] == pytest.approx((5 + x, 8 + y))
    # A path in CSS's words is the same declaration, and none leaves the element where it was.
    assert box(offset_path='path("M0 0 L50 0")') == box(offset_path=Path.from_svg("M0 0 L50 0"))
    assert box(offset_path="none").own["offset_path"] is None
    # Moved along, nothing is recorded again.
    made = tree()
    for number in range(4):
        before = made.counts
        made.render(box(key="on", width=9, height=9, background="#ff0000", offset_path=path, offset_distance=number))
        made.paint()
    assert (made.counts - before).recorded == 0
    for wrong in (dict(offset_path="M0 0"), dict(offset_rotate="up"), dict(offset_distance="far")):
        with pytest.raises((TypeError, ValueError), match="offset_"):
            box(**wrong)


def test_an_image_stands_where_it_is_told_in_its_room_and_shows_its_pixels_as_they_are():
    two = Graphics(2, 1)
    two.no_stroke()
    for x, colour in enumerate(("#ff0000", "#0000ff")):
        two.fill(colour)
        two.rect(x, 0, 1, 1)
    source = sigil.render_cpu(two.finish(), 2, 1)
    red, blue, clear = (255, 0, 0, 255), (0, 0, 255, 255), (0, 0, 0, 0)

    def across(down, **declared):
        shown = pixels(tree(image(source, width=80, height=80, image_rendering="pixelated", **declared)))
        return [tuple(shown[down, x]) for x in (5, 38, 42, 75)]

    split = [red, red, blue, blue]
    assert across(40) == split and across(40, object_fit="contain") == split
    assert across(5, object_fit="contain") == [clear] * 4 and across(5, object_fit="contain",
                                                                     object_position="top") == split
    assert across(75, object_fit="contain", object_position="50% 100%") == split
    assert across(45, object_fit="contain", object_position=(0, 40)) == split
    assert across(5, object_fit="cover", object_position="left") == [red] * 4
    smooth = pixels(tree(image(source, width=80, height=80)))
    assert tuple(smooth[40, 40]) not in (red, blue)
    for wrong in (dict(image_rendering="sharp"), dict(object_position="middle"), dict(object_position="1px 2px 3px")):
        with pytest.raises((TypeError, ValueError)):
            image(source, **wrong)


def test_what_lies_between_two_filters_and_two_places_on_a_path_is_worked_out():
    def between(name, start, end, amount=0.5):
        start, end = (None if value is None else box(**{name: value}).own[name] for value in (start, end))
        mixed = mixing(name, start, end)
        return None if mixed is None else mixed(amount)

    def read(name, value):
        return box(**{name: value}).own[name]

    for start, end, middle in (
            ("blur(2px) invert(0)", "blur(6px) invert(1)", "blur(4px) invert(0.5)"),
            # A filter one list has and the other does not comes from one that changes nothing.
            (None, "blur(8px)", "blur(4px)"), ("blur(4px)", "blur(4px) saturate(3)", "blur(4px) saturate(2)"),
            ("sepia()", "none", "sepia(0.5)")):
        assert between("filter", start, end) == read("filter", middle)
    assert between("filter", "blur(2px)", "invert(1)") is None
    assert between("offset_distance", None, "50%") == (0.25, True)
    assert between("offset_rotate", "auto", "auto 1rad") == (True, 0.5) and between("offset_rotate", "auto", "0rad") is None


def test_a_filter_and_a_mask_that_change_nothing_are_as_sharp_as_no_filter_at_any_scale(needs_device):
    nothing = {"a filter": dict(filter="saturate(1)"), "a mask": dict(mask_image=linear_gradient("white", "white"),
                                                                    mask_mode="luminance")}
    placed = {
        "as it stands": lambda **declared: badge(text("Sig"), **declared),
        "enlarged": lambda **declared: badge(text("Si"), width=20, height=20, left=0, top=0, scale=4,
                                             transform_origin=("0%", "0%"), **declared),
        "in an element enlarged": lambda **declared: box(badge(text("Si"), left=4, top=4, width=20, height=20,
                                                               **declared), scale=3, transform_origin=("0%", "0%"),
                                                         width=SIZE, height=SIZE),
        "in another filtered": lambda **declared: badge(badge(text("Si"), left=0, top=0, width=20, height=20, **declared),
                                                        left=0, top=0, scale=2, transform_origin=("0%", "0%"),
                                                        filter="saturate(1)"),
        "of a size between pixels": lambda **declared: badge(width=33, height=33, **declared),
    }
    for scale in (1.0, 1.25, 1.5, 2.0):
        for where, described in placed.items():
            plain = pixels(tree(described(), size=96, background="#102030"), "device", scale)
            for name, declared in nothing.items():
                shown = pixels(tree(described(**declared), size=96, background="#102030"), "device", scale)
                assert alike(shown, plain, 4), (scale, where, name)


def test_a_still_is_painted_for_the_scale_it_is_drawn_at(needs_device):
    @sigil.sketch(size=(SIZE, SIZE))
    class Still:
        effect = {}

        def draw(self):
            return tree(badge(width=33, height=33, **self.effect), background="#102030")

    def drawn(**effect):
        Still.effect = effect
        return numpy.frombuffer(bytes(sigil.render(Still, 0.0, to="device", pixel_ratio=1.5).rgba8()),
                                numpy.uint8).astype(int)

    plain = drawn()
    assert alike(drawn(filter="saturate(1)"), plain) and alike(
        drawn(mask_image=linear_gradient("white", "white"), mask_mode="luminance"), plain)


def test_a_backdrop_filter_filters_in_the_first_frame_that_shows_it(needs_device):
    made = Tree(100, 60, background="#101820")
    for opacity in (0, 0, 1):
        made.render(box(box(height=40, backdrop_filter="invert(1)"), key="a", opacity=opacity))
        shown = pixels(made, "device")[20, 50]
    assert tuple(shown) == (239, 231, 223, 255)


def test_a_filter_covers_the_same_room_in_a_trees_first_drawing_as_in_every_later_one(needs_device, instrument):
    # What casts the shadow stands at the surface's edge, past which the room ends, and the shadow's blur is
    # worked out on tiles that begin where the room does.
    def shadowed(**declared):
        cast = row(text("hello"), filter="drop-shadow(2px 2px 2px #000)")
        return tree(text("hello"), row(row(cast, **declared), font_size=11),
                    background="#101820", color="#e0e0e0", font_family=instrument)

    made = shadowed(filter="saturate(1)")
    first, *later = [pixels(made, "device") for _ in range(3)]
    assert alike(later[0], first, 0) and alike(later[1], first, 0)
    assert alike(first, pixels(shadowed()), 1)


@pytest.mark.parametrize("hidden, shown", ((dict(left=2 * SIZE), dict(left=5)), (dict(scale=0), dict(scale=1))))
@pytest.mark.parametrize("effect", (dict(filter="invert(1)"), dict(backdrop_filter="invert(1)"),
                                    dict(mask_image=linear_gradient("#fff", "#000"), mask_mode="luminance")))
def test_an_effect_that_showed_nothing_where_it_stood_shows_where_what_holds_it_is_moved(needs_device, effect, hidden,
                                                                                         shown):
    def described(placed):
        return box(box(box(width=30, height=30, background="#ff000080", **effect), width=40, height=40), key="held",
                   position="absolute", **placed)

    made = tree(described(hidden), background="#ffffff")
    for _ in range(3):
        pixels(made, "device")
    made.render(described(shown))
    new = pixels(tree(described(shown), background="#ffffff"), "device")
    assert alike(pixels(made, "device"), new, 0)
    assert not alike(new, pixels(tree(background="#ffffff"), "device"))


def test_a_blur_is_the_same_blur_however_it_is_written():
    plain = tree(badge(filter="blur(2px)"))
    for written in (functools.partial(filters.blur, std_deviation=2),
                    functools.partial(filters.blur, std_deviation=2.0),
                    functools.partial(filters.blur, 2), functools.partial(filters.blur, "2px")):
        made = tree(badge(filter=written))
        assert alike(pixels(made), pixels(plain), 0), written
        made.paint()
        before = made.counts.recorded
        made.paint()
        assert made.counts.recorded == before
    whole = functools.partial(filters.drop_shadow, x=4, y=6, color="#0000ff")
    assert alike(pixels(tree(badge(filter=whole))), pixels(tree(badge(filter="drop-shadow(4px 6px #0000ff)"))), 0)


def test_an_image_shows_its_pixels_as_the_element_it_is_in_says():
    checks = sigil.Image.from_rgba8(2, 1, bytes([255, 0, 0, 255, 0, 0, 255, 255]))

    def drawn(around=None, own=None, stylesheet=None):
        made = Tree(20, 10, stylesheet=stylesheet)
        made.render(box(image(checks, width=20, height=10, image_rendering=own),
                        image(Graphics(4, 4), width=4), image_rendering=around))
        return sigil.render_cpu(made.paint(), 20, 10)

    assert drawn("pixelated") == drawn(own="pixelated") != drawn() == drawn("pixelated", "auto")
    assert drawn(stylesheet=[rule("*", image_rendering="pixelated")]) == drawn("pixelated")


def test_an_image_element_that_shows_no_image_refuses_to_show_its_pixels():
    drawn = Graphics(4, 4)
    drawn.rect(0, 0, 4, 4)
    for source in (drawn, solid("red")):
        tree = Tree(20, 20)
        tree.render(image(source, width=10, height=10, image_rendering="pixelated"))
        with pytest.raises(TypeError, match="an image element takes an 'image_rendering' for an Image, not for"):
            tree.paint()
