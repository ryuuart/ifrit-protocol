"""One mark, or one body, at many places given as arrays."""

import numpy as np
import pytest

import sigil
from sigil import Gradient, Graphics, Image, Path, Transform, render_cpu
from sigil import fills, world
from sigil.elements import Tree, box, canvas
from sigil.painter import Painter, sources


def scattered(count: int, across: int, reach: float) -> np.ndarray:
    return np.random.default_rng(7).uniform(0, reach, (count, across))


def pixels(graphics: Graphics) -> Image:
    return render_cpu(graphics.finish(), graphics.width, graphics.height)


def array(image: Image) -> np.ndarray:
    return np.frombuffer(image.rgba8(), np.uint8).reshape(image.height, image.width, 4).astype(int)


def on_the_device(graphics: Graphics) -> np.ndarray:
    """The pixels a frame that shows the graphics has."""
    painter = Painter()
    composed = painter.composition(graphics)
    return array(sigil.device().render(composed._native(), sources(painter.surfaces, 1.0), graphics.width,
                                       graphics.height).image())


def test_a_thousand_marks_from_one_call_are_the_marks_drawn_one_by_one():
    chance = np.random.default_rng(3)
    at, turns, sizes = scattered(1000, 2, 200), chance.uniform(0, 6, 1000), chance.uniform(0.5, 2, (1000, 2))
    colors = chance.uniform(0, 1, (1000, 4))
    sprite = Image.from_rgba8(2, 2, bytes([255, 0, 0, 255, 0, 255, 0, 255, 0, 0, 255, 255, 255, 255, 255, 128]))
    outline = Path.rect(-4, -1, 8, 2)

    def setting(graphics):
        graphics.translate(10, 5)
        graphics.scale(0.9)
        graphics.stroke("navy")
        graphics.stroke_width(0.5)

    many, single = Graphics(200, 200), Graphics(200, 200)
    setting(many)
    many.instances(outline, at, rotate=turns, scale=sizes, fill=colors)
    many.instances(sprite, at[:100], scale=2)
    assert len(many.finish()) == 2

    setting(single)
    for (x, y), turn, (across, down), color in zip(at.tolist(), turns.tolist(), sizes.tolist(), colors.tolist()):
        with single.state():
            single.fill(tuple(color))
            single.translate(x, y)
            single.rotate(turn)
            single.scale(across, down)
            single.path(outline)
    for x, y in at[:100].tolist():
        with single.state():
            single.translate(x, y)
            single.scale(2)
            single.image(sprite, -1, -1)
    assert pixels(many) == pixels(single)


def test_a_place_takes_the_pens_paint_or_a_colour_of_its_own():
    def dots(**colors):
        graphics = Graphics(30, 10)
        graphics.no_stroke()
        graphics.fill("lime")
        graphics.instances(Path.rect(-4, -4, 8, 8), [(5, 5), (15, 5), (25, 5)], **colors)
        image = pixels(graphics)
        return [image.pixel(x, 5) for x in (5, 15, 25)]

    red, green, blue = (255, 0, 0, 255), (0, 255, 0, 255), (0, 0, 255, 255)
    assert dots() == [green] * 3
    assert dots(fill=["red", (0, 1, 0), "blue"]) == [red, green, blue]
    assert dots(fill=np.eye(3)) == [red, green, blue]

    # What another graphics recorded is drawn as recorded, about its origin.
    mark = Graphics(8, 8)
    mark.no_stroke()
    mark.fill("red")
    mark.rect(-4, -4, 4, 8)
    mark.fill("blue")
    mark.rect(0, -4, 4, 8)
    graphics = Graphics(20, 10)
    graphics.instances(mark, [(5, 5), (15, 5)])
    assert [pixels(graphics).pixel(x, 5) for x in (3, 7, 13, 17)] == [red, blue, red, blue]


def test_many_lines_are_the_lines_drawn_one_by_one():
    ends = scattered(300, 4, 100)
    colors = np.random.default_rng(1).uniform(0, 1, (300, 4))
    many, single = Graphics(100, 100), Graphics(100, 100)
    for graphics in (many, single):
        graphics.scale(1, 0.8)
        graphics.stroke_width(2)
        graphics.stroke_linecap("round")
        graphics.stroke_dasharray((6, 5))
    many.lines(ends, stroke=colors)
    for row, color in zip(ends.tolist(), colors.tolist()):
        single.stroke(tuple(color))
        single.line(*row)
    assert len(many.finish()) == 1
    assert pixels(many) == pixels(single)

    # Two points a line are the same line.
    rows, pairs = Graphics(100, 100), Graphics(100, 100)
    rows.lines(ends)
    pairs.lines(ends.reshape(-1, 2, 2))
    assert rows.finish() == pairs.finish()


def test_an_image_is_faded_place_by_place():
    white = Image.from_rgba8(4, 4, bytes([255] * 64))
    graphics = Graphics(30, 10)
    graphics.instances(white, [(5, 5), (15, 5), (25, 5)], scale=2, opacity=[1, 0.5, 0])
    assert [pixels(graphics).pixel(x, 5)[3] for x in (5, 15, 25)] == [255, 128, 0]


def test_no_places_draw_nothing():
    graphics = Graphics(10, 10)
    graphics.instances(Path.circle(0, 0, 2), np.empty((0, 2)), fill=np.empty((0, 3)))
    graphics.instances(Path.circle(0, 0, 2), [])
    graphics.lines([])
    assert len(graphics.finish()) == 0


def test_arrays_of_the_wrong_shape_are_refused_by_name():
    dot, places = Path.circle(0, 0, 2), np.zeros((5, 2))
    layered, window = Graphics(10, 10), Graphics(10, 10)
    with layered.layer(opacity=0.5):
        layered.circle(0, 0, 1)
    window.image(world.World(4, 4))
    for given, error, words in (
        ((dot, np.zeros(5)), ValueError, r"'position' is an array of \(x, y\)"),
        ((dot, np.zeros((5, 3))), ValueError, r"'position' .* not one of shape \(5, 3\)"),
        ((dot, [(0, float("nan"))]), ValueError, "'position' holds a number that is not finite"),
        ((dot, places, {"rotate": np.zeros(4)}), ValueError, r"'rotate' .* 5 places, not an array of shape \(4,\)"),
        ((dot, places, {"scale": np.zeros((5, 3))}), ValueError, "'scale' is one number"),
        ((dot, places, {"fill": np.zeros((4, 3))}), ValueError, r"'fill' is a colour for each of the 5 places"),
        ((dot, places, {"stroke": "red"}), TypeError, "'stroke' is a colour for each of the 5 places"),
        ((dot, places, {"fill": np.full((5, 3), 200)}), ValueError, r"'fill' takes a colour's numbers from 0 to 1"),
        ((Image.from_rgba8(1, 1, bytes(4)), places, {"fill": np.zeros((5, 3))}), ValueError, "coloured by its tint"),
        ((dot, places, {"opacity": 0.5}), ValueError, "faded by the alpha"),
        ((Image.from_rgba8(1, 1, bytes(4)), places, {"opacity": np.ones(4)}), ValueError, "'opacity' is one number"),
        (("dot", places), TypeError, "draws a Path, an Image"),
        ((layered, places), ValueError, "holds no layer"),
        ((window, places), ValueError, "shows no composition"),
    ):
        *arguments, options = given if isinstance(given[-1], dict) else (*given, {})
        with pytest.raises(error, match=words):
            Graphics(10, 10).instances(*arguments, **options)
    with pytest.raises(ValueError, match=r"'ends' is an array of \(x0, y0, x1, y1\)"):
        Graphics(10, 10).lines(places)
    for options, words in (
        ({"position": places}, r"'position' is an array of \(x, y, z\)"),
        ({"position": np.zeros((5, 3)), "rotation": np.zeros(5)}, "'rotation' is three turns"),
        ({"position": np.zeros((5, 3)), "scale": np.zeros((5, 2))}, "'scale' is one number"),
        ({"position": np.zeros((5, 3)), "color": np.zeros((2, 3))}, "'color' is a colour for each"),
    ):
        with pytest.raises(ValueError, match=words):
            world.instances(world.sphere(1), **options)
    with pytest.raises(ValueError, match="says where each body is"):
        world.instances(world.sphere(1, position=(1, 0, 0)), np.zeros((5, 3)))


def test_a_body_at_many_places_is_the_bodies_stated_one_by_one(needs_device):
    chance = np.random.default_rng(5)
    at, turns = chance.uniform(-1, 1, (40, 3)), chance.uniform(-2, 2, (40, 3))
    sizes, colors = chance.uniform(0.5, 1.5, (40, 3)), np.eye(3)[chance.integers(0, 3, 40)]
    body = world.cuboid(0.3, 0.2, 0.1, material=world.material(roughness=0.7))
    many = world.instances(body, at, rotation=turns, scale=sizes, color=colors)
    single = [body.replace(position=place, rotation=turn, scale=size) for place, turn, size in zip(at, turns, sizes)]
    single = [world.model(one.mesh, position=one.position, rotation=one.rotation, scale=one.scale,
                          material=world.material(color, roughness=0.7))
              for one, color in zip(single, colors.tolist())]

    def seen(*things):
        # A group moves the many as it moves the few.
        shown = world.World(80, 80)
        shown.render(world.scene(world.group(*things, position=(0.2, 0, 0), rotation=(0, 0.5, 0)),
                                 world.directional_light(), world.camera((0, 0, 5)), background="black"))
        return np.frombuffer(shown.image().rgba8(), np.uint8).astype(int)

    together, apart = seen(many), seen(*single)
    assert together.max() > 60
    assert np.abs(together - apart).max() <= 2


def test_places_that_are_the_same_say_so():
    def told(at):
        return world.scene(world.instances(world.sphere(0.1), at, color=np.eye(3))).describe()

    assert told(np.eye(3)) == told(np.eye(3)) != told(np.eye(3) * 2)
    assert "at 3 places each in its colour" in told(np.eye(3))


def test_colours_of_places_need_not_be_written_alike():
    at = [(4, 4), (12, 4), (20, 4), (28, 4)]

    def drawn(colors):
        graphics = Graphics(32, 8)
        graphics.no_stroke()
        graphics.instances(Path.rect(-3, -3, 6, 6), at, fill=colors)
        return pixels(graphics)

    plain = drawn([(1, 0, 0, 1), (0, 1, 0, 0.5), (0, 0, 1, 1), (1, 0, 0, 1)])
    assert drawn([(1, 0, 0), (0, 1, 0, 0.5), "blue", "#f00"]) == plain
    assert drawn([(1, 0, 0), (0, 1, 0, 0.5), (0, 0, 1), (1, 0, 0)]) == plain
    assert drawn(np.array(["red", "red", "red", "red"])) == drawn(["red"] * 4)
    with pytest.raises((TypeError, ValueError)):
        drawn([(1, 0, 0), (0, 1), (0, 0, 1), (1, 0, 0)])


def test_marks_painted_with_a_composition_are_windows_onto_one_that_does_not_move(needs_device):
    from sigil.compositor import solid
    from sigil.fills import stripes

    ink = stripes("red", "lime", "blue", size=5, angle="70deg")
    at, turns = np.array([(12.0, 12), (40, 14), (22, 40)]), np.array([0.3, 1.2, 2.0])
    ends = np.array([(4.0, 55, 56, 50), (50, 30, 56, 44)])

    def begun():
        graphics = Graphics(60, 60)
        graphics.translate(1, 2)
        graphics.stroke_width(3)
        return graphics

    many, single = begun(), begun()
    for graphics in (many, single):
        graphics.fill(ink)
        graphics.stroke(solid("white"))
    many.instances(Path.rect(-6, -4, 12, 8), at, rotate=turns, scale=1.5)
    single.stroke_width(4.5)
    for (x, y), turn in zip(at, turns):
        placed = Transform.translate(x, y) @ Transform.rotate(turn) @ Transform.scale(1.5)
        single.path(Path.rect(-6, -4, 12, 8).transformed(placed.coefficients))
    many.stroke(ink)
    single.stroke(ink)
    single.stroke_width(3)
    many.lines(ends)
    for row in ends.tolist():
        single.line(*row)
    assert len(many.finish()) == 2 and len(many.finish().surfaces()) == 2
    shown = on_the_device(many)
    assert len({tuple(pixel) for pixel in shown.reshape(-1, 4)}) > 5
    # Where an edge crosses a pixel the two may round apart.
    assert np.abs(shown - on_the_device(single)).max() <= 3

    painted = Graphics(20, 20)
    painted.fill(ink)
    painted.circle(0, 0, 2)
    for mark in (painted, painted.finish()):
        with pytest.raises(ValueError, match="shows no composition and is painted with none"):
            Graphics(20, 20).instances(mark, [(1, 1)])


def test_a_graphics_is_drawn_into_itself_as_far_as_it_has_come():
    def begun():
        graphics = Graphics(30, 10)
        graphics.no_stroke()
        graphics.fill("red")
        graphics.rect(0, 0, 4, 4)
        return graphics

    for draw in (lambda into, mark: into.instances(mark, [(8, 2), (16, 4)]), lambda into, mark: into.draw(mark, 8, 2)):
        for own in (lambda graphics: graphics, lambda graphics: graphics.picture):
            itself, other = begun(), begun()
            draw(itself, own(itself))
            draw(other, begun())
            assert pixels(itself) == pixels(other)


def test_places_and_colours_and_opacities_that_differ_are_told_apart():
    def told(at=((4, 4), (9, 4)), **stated):
        graphics = Graphics(20, 20)
        graphics.instances(stated.pop("mark", Path.rect(-1, -1, 2, 2)), at, **stated)
        return graphics.finish().transcript()

    sprite = Image.from_rgba8(1, 1, bytes([255, 0, 0, 255]))
    said = [told(), told(((4, 4), (9, 5))), told(rotate=0.5), told(fill=["red", "blue"]), told(fill=["red", "navy"]),
            told(mark=sprite), told(mark=sprite, opacity=[1, 0.5]), told(mark=sprite, opacity=[1, 0.25])]
    assert len(set(said)) == len(said)
    assert told() == told()
    assert "each at its opacity" in said[-1]


def test_a_tint_multiplies_whatever_paints_the_mark():
    """A glow that fades from white to clear keeps its fade in the colour of its place."""
    colors = [(1, 0, 0, 1), (0.2, 0.4, 1, 0.5)]
    at = [(10, 10), (30, 10)]

    def glow(graphics, color=(1, 1, 1, 1)):
        graphics.no_stroke()
        graphics.fill(Gradient.radial(0, 0, 9, [(color, 0), ((*color[:3], 0), 1)]))

    many, single, drawn = Graphics(40, 20), Graphics(40, 20), Graphics(20, 20)
    glow(many)
    many.instances(Path.circle(0, 0, 9), at, tint=colors)
    for (x, y), color in zip(at, colors):
        with single.state():
            single.translate(x, y)
            glow(single, color)
            single.path(Path.circle(0, 0, 9))
    assert pixels(many) == pixels(single)
    assert pixels(many).pixel(10, 10)[3] > pixels(many).pixel(14, 10)[3] > pixels(many).pixel(17, 10)[3] > 0

    glow(drawn)
    drawn.path(Path.circle(0, 0, 9))
    recorded = Graphics(40, 20)
    recorded.instances(drawn, at, tint=colors)
    assert pixels(recorded) == pixels(many)

    solid, halved = Graphics(40, 20), Graphics(40, 20)
    for graphics, declared in ((solid, {"tint": [(0.5, 0.5, 0.5, 1)] * 2}), (halved, {"fill": [(0.5, 0, 0, 1)] * 2})):
        graphics.no_stroke()
        graphics.fill("red")
        graphics.instances(Path.rect(-4, -4, 8, 8), at, **declared)
    assert pixels(solid) == pixels(halved)


def test_a_tint_multiplies_the_image_at_each_place():
    sprite = Image.from_rgba8(2, 2, bytes([255, 255, 255, 255, 200, 100, 50, 255, 128, 128, 128, 255, 255, 255, 255, 128]))
    colors = [(1, 1, 1, 1), (1, 0.5, 0, 1), (0.2, 0.4, 1, 0.5)]
    at = [(2, 2), (6, 2), (10, 2)]
    tinted = Graphics(12, 4)
    tinted.instances(sprite, at, tint=colors)

    def multiplied(pixel, color):
        """The pixel an image of the product of the two shows."""
        return tuple(round(part * by) for part, by in zip(pixel, color))

    by_hand = Graphics(12, 4)
    for place, color in zip(at, colors):
        product = [multiplied(sprite.pixel(x, y), color) for y in range(2) for x in range(2)]
        by_hand.instances(Image.from_rgba8(2, 2, bytes(part for pixel in product for part in pixel)), [place])
    seen, expected = pixels(tinted), pixels(by_hand)
    for y in range(4):
        for x in range(12):
            assert seen.pixel(x, y) == pytest.approx(expected.pixel(x, y), abs=3), (x, y)

    drawn = Graphics(4, 4)
    drawn.image(sprite, -1, -1)
    through = Graphics(12, 4)
    through.instances(drawn, at, tint=colors)
    assert pixels(through) == pixels(tinted)
    after = Graphics(12, 4)
    after.instances(sprite, at, tint=["red", "red", "red"])
    after.image(sprite, 0, 0, 12, 4)
    plain = Graphics(12, 4)
    plain.image(sprite, 0, 0, 12, 4)
    assert pixels(after).pixel(0, 0) == pixels(plain).pixel(0, 0)
    with pytest.raises(ValueError, match="'tint' is a colour for each of the 3 places"):
        tinted.instances(sprite, at, tint=colors[:2])


def test_marks_that_add_brighten_one_another_as_layers_that_add_do():
    at = scattered(60, 2, 40)
    ends = scattered(20, 4, 40)

    def begun():
        graphics = Graphics(40, 40)
        graphics.clear("#101828")
        graphics.fill("#402010")
        graphics.stroke("#102040")
        return graphics

    for blend in ("plus-lighter", "screen"):
        many, single = begun(), begun()
        many.instances(Path.circle(0, 0, 4), at, blend_mode=blend)
        many.lines(ends, blend_mode=blend)
        for x, y in at.tolist():
            with single.layer(blend_mode=blend):
                single.path(Path.circle(x, y, 4))
        for row in ends.tolist():
            with single.layer(blend_mode=blend):
                single.line(*row)
        assert len(many.finish()) == 3
        assert pixels(many) == pixels(single)

    beside = Graphics(12, 4)
    beside.no_stroke()
    beside.fill("#404040")
    beside.instances(Path.rect(0, 0, 8, 4), [(0, 0), (4, 0)], blend_mode="plus-lighter")
    assert [pixels(beside).pixel(x, 2) for x in (2, 6, 10)] == [(64, 64, 64, 255), (128, 128, 128, 255), (64, 64, 64, 255)]
    with pytest.raises(ValueError, match="open a layer that blends so"):
        beside.instances(Path.circle(0, 0, 4), at, blend_mode="destination-in")
    with pytest.raises(ValueError, match="'glow' is not a blend"):
        beside.instances(Path.circle(0, 0, 4), at, blend_mode="glow")


def test_marks_that_add_are_drawn_on_the_device_as_the_reference_draws_them(needs_device):
    graphics = Graphics(60, 60)
    graphics.clear("#101828")
    graphics.no_stroke()
    graphics.fill("#30180c")
    # Some of them stand off the surface, and some across its edge.
    graphics.instances(Path.circle(0, 0, 6), scattered(200, 2, 90) - 15, blend_mode="plus-lighter")
    assert np.abs(on_the_device(graphics) - array(pixels(graphics))).max() <= 4


def test_any_number_of_marks_that_overlap_blend_over_what_needs_a_device_and_within_a_layer_and_an_element_that_makes_one(needs_device):
    def crossing(graphics, count):
        graphics.stroke("#080410")
        graphics.stroke_width(2)
        turns = np.arange(count) * 0.37
        far = 60 * np.stack([np.cos(turns), np.sin(turns)], axis=1)
        graphics.lines(np.concatenate([100 + far, 100 - far], axis=1), blend_mode="plus-lighter")

    def over(count):
        graphics = Graphics(200, 200)
        graphics.no_stroke()
        graphics.fill(fills.turbulence("#102030", "#304050"))
        graphics.rect(0, 0, 200, 200)
        crossing(graphics, count)
        return on_the_device(graphics)

    few, many = over(10), over(2500)
    assert (many[100, 100, :3] == 255).all() and (few[100, 100, :3] < 255).all()

    def held(count, **layer):
        graphics = Graphics(200, 200)
        with graphics.layer(**layer):
            crossing(graphics, count)
        return on_the_device(graphics)[100, 100]

    assert held(10, opacity=0.5)[0] < 255 and held(2500, opacity=0.5).tolist() == [255, 255, 255, 128]
    assert (held(2500, clip=Path.circle(100, 100, 40)) == 255).all()
    # Each of these draws the element as a layer.
    for style in ({"overflow": "hidden", "border_radius": 12}, {"opacity": 0.99}, {"mix_blend_mode": "screen"}, {"filter": "blur(1px)"}):
        tree = Tree(200, 200)
        tree.render(box(canvas(lambda graphics: crossing(graphics, 2500), width=200, height=200), **style))
        assert on_the_device(tree)[100, 100, 0] > 240, style
    # The device goes on drawing.
    assert (over(10) == few).all()


def test_a_stroke_is_scaled_with_its_mark_or_as_wide_on_every_one():
    at, sizes = [(12, 12), (40, 20), (18, 44)], [2.0, 6.5, 11.0]

    def begun():
        graphics = Graphics(60, 60)
        graphics.scale(1.1, 0.9)
        graphics.fill("teal")
        graphics.stroke("white")
        graphics.stroke_width(1.5)
        return graphics

    even, single = begun(), begun()
    even.instances(Path.rect(-1, -1, 2, 2), at, scale=sizes, stroke_scaling=False)
    for (x, y), size in zip(at, sizes):
        single.rect(x - size, y - size, 2 * size, 2 * size)
    assert pixels(even) == pixels(single)
    scaled = begun()
    scaled.instances(Path.rect(-1, -1, 2, 2), at, scale=sizes)
    assert pixels(scaled) != pixels(even)
