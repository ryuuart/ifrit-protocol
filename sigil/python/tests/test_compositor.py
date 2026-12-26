import subprocess
import sys

import numpy
import pytest

import sigil
from sigil import Graphics, Transform
from sigil.compositor import Composed, _flatten, layer, previous, shader, solid, stack
from sigil.painter import Painter
from sigil.session import ComposedFrame
from sigil.signals import signal


def square(color, x=0.0, size=20.0, width=40.0, height=20.0):
    graphics = Graphics(width, height)
    graphics.no_stroke()
    graphics.fill(color)
    graphics.rect(x, 0, size, size)
    return graphics


def test_a_composition_takes_makers_and_reads_as_text_once_painted():
    canvas = square("#ffffff")
    composed = stack(
        solid("#101418"),
        canvas,
        layer(canvas, blur=8, blend_mode="plus-lighter", opacity=0.5),
        shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return sample(input0, uv); }", previous(), gain=2),
    )
    assert str(composed).splitlines()[2] == "  graphics 40 by 20"
    painter = Painter(0.0, canvas=canvas)
    painted = painter.composition(composed)
    assert str(painted).splitlines() == [
        "stack",
        "  solid #101418ff",
        "  source canvas",
        "  layer opacity 0.5 plus-lighter",
        "    blur 8",
        "      source canvas",
        "  shader of 1 lines gain=2",
        "    previous frame",
    ]
    # A maker shown twice is painted once.
    assert list(painter.surfaces) == ["canvas"]
    assert painted.sources() == {"canvas"}
    assert painted.needs_device and painted.feeds_back
    plain = Painter().composition(stack(solid("#000"), square("#f00"), layer(square("#00f"), opacity=0.5)))
    assert sorted(plain.sources()) == ["graphics", "graphics 2"]
    assert not plain.needs_device and not plain.feeds_back
    with pytest.raises(ValueError, match="'dodge' is not a layer blend"):
        layer(canvas, blend_mode="dodge")
    for written in ("canvas", object(), 3, b"ab", [square("#f00"), object()]):
        with pytest.raises(TypeError, match="a stack takes makers, nodes, images, layers and lists of them, not "):
            stack(written)
    assert len(stack([square("#f00"), (square("#0f0"), None)], square("#00f")).layers) == 3


def test_a_stack_of_makers_flattens_to_the_picture_it_describes():
    red, blue = square("#ff0000"), square("#0000ff")
    painter = Painter()
    composed = painter.composition(stack(solid("#000000"), red,
                                         layer(blue, opacity=0.5, transform=Transform.translate(10, 0))))
    image = sigil.render_cpu(_flatten(composed, painter.surfaces, 40, 20), 40, 20)
    assert image.pixel(5, 5) == (255, 0, 0, 255)
    assert image.pixel(15, 5) == (128, 0, 128, 255)
    assert image.pixel(25, 5) == (0, 0, 128, 255)
    assert image.pixel(35, 5) == (0, 0, 0, 255)
    blurred = painter.composition(layer(red, blur=2).node)
    with pytest.raises(ValueError, match="a blur is evaluated on a graphics device"):
        _flatten(blurred, painter.surfaces, 40, 20)


def test_the_device_and_the_reference_agree_on_a_stack(needs_device):
    painter = Painter()
    composed = painter.composition(stack(solid("#202020"), square("#ff0000"),
                                         layer(square("#0000ff", x=10), opacity=0.5)))
    reference = sigil.render_cpu(_flatten(composed, painter.surfaces, 40, 20), 40, 20)
    drawn = sigil.device().render(composed._native(), painter.surfaces, 40, 20).image()
    report = sigil.compare_images(reference, drawn)
    assert report["content"]["max"] <= 2 and report["clear"]["max"] <= 2


def test_every_blend_draws_alike_on_the_device_and_the_reference(needs_device):
    from sigil.compositor import BLEND_MODES

    # Beneath: opaque on the left, half transparent in the middle, empty
    # on the right. Above: opaque along the top, half transparent below.
    beneath = Graphics(60, 20)
    beneath.no_stroke()
    beneath.fill((0.19, 0.38, 0.75, 1.0))
    beneath.rect(0, 0, 20, 20)
    beneath.fill((0.19, 0.38, 0.75, 0.5))
    beneath.rect(20, 0, 20, 20)
    above = Graphics(60, 20)
    above.no_stroke()
    above.fill((0.8, 0.2, 0.6, 1.0))
    above.rect(0, 0, 60, 10)
    above.fill((0.8, 0.2, 0.6, 0.5))
    above.rect(0, 10, 60, 10)

    def premultiplied(pixel):
        # A texture holds premultiplied colour, and an image read back is
        # divided by its alpha, which magnifies a level where it is faint.
        return tuple(round(part * pixel[3] / 255) for part in pixel[:3]) + (pixel[3],)

    def drawn(composition):
        painter = Painter()
        composed = painter.composition(composition)
        reference = sigil.render_cpu(_flatten(composed, painter.surfaces, 60, 20), 60, 20)
        on_device = sigil.device().render(composed._native(), painter.surfaces, 60, 20).image()
        return [(premultiplied(reference.pixel(x, y)), premultiplied(on_device.pixel(x, y)))
                for x in (10, 30, 50) for y in (5, 15)]

    # A stack within a stack is composed apart and then laid over what is
    # beneath it: its one layer blends with nothing, and is itself, or
    # nothing where it shows only as far as something is beneath it.
    vanishing = {"source-in", "source-atop", "destination-in", "destination-out"}
    bare = [still for still, _ in drawn(beneath)]
    alone = [still for still, _ in drawn(stack(beneath, above))]
    differing = []
    for blend in BLEND_MODES:
        for name, composition in [("flat", stack(beneath, layer(above, blend_mode=blend))),
                                  ("faint", stack(beneath, layer(above, blend_mode=blend, opacity=0.5))),
                                  ("moved", stack(beneath, layer(above, blend_mode=blend,
                                                                 transform=Transform.translate(20, 0)))),
                                  ("nested", stack(beneath, stack(layer(above, blend_mode=blend)))),
                                  ("nested beneath", stack(stack(beneath, layer(above, blend_mode=blend))))]:
            for index, (still, pixel) in enumerate(drawn(composition)):
                if any(abs(a - b) > 1 for a, b in zip(still, pixel)):
                    differing.append((blend, name, index, still, pixel))
                expected = bare[index] if blend in vanishing else alone[index]
                if name == "nested" and any(abs(a - b) > 1 for a, b in zip(still, expected)):
                    differing.append((blend, name, index, still, "alone", expected))
    assert differing == []


def test_a_layer_erases_and_masks_what_the_stack_holds_beneath_it(needs_device):
    ground, red, hole = solid("#0000ff"), square("#ff0000", size=30), square("#ffffff", x=20)
    erased = stack(ground, stack(red, layer(hole, blend_mode="destination-out")))
    masked = stack(ground, stack(red, layer(hole, blend_mode="destination-in")))
    behind = stack(red, layer(hole, blend_mode="destination-over"))
    for composition, expected in [(erased, "rbb"), (masked, "brb"), (behind, "rrw")]:
        for target in ("cpu", "device"):
            image = framed(composition).render(target)
            colors = {"r": (255, 0, 0, 255), "b": (0, 0, 255, 255), "w": (255, 255, 255, 255)}
            assert [image.pixel(x, 10) for x in (10, 25, 35)] == [colors[name] for name in expected]


def test_lengths_in_a_composition_are_units_whatever_the_scale(needs_device):
    painter = Painter()
    composed = painter.composition(stack(solid("#000000"),
                                         layer(square("#ffffff", size=10), transform=Transform.translate(20, 0))))
    for scale in (1.0, 2.0):
        image = sigil.device().render(composed._native(), painter.surfaces, 40, 20, scale).image()
        assert (image.width, image.height) == (40 * scale, 20 * scale)
        # The square sits from 20 to 30 units across at either scale.
        assert image.pixel(int(25 * scale), int(5 * scale))[0] == 255
        assert image.pixel(int(15 * scale), int(5 * scale))[0] == 0
        assert image.pixel(int(35 * scale), int(5 * scale))[0] == 0


def test_a_shader_reads_its_inputs_uniforms_and_clock(needs_device):
    tint = """
    fn shade(uv: vec2<f32>) -> vec4<f32> {
        return sample(input0, uv) * params.gain + params.tint * frame.time;
    }
    """
    composed = shader(tint, solid("#404040"), gain=2.0, tint=(0.0, 0.25, 0.0, 0.0))
    image = sigil.device().render(composed._native(), {}, 8, 8, 1.0, 2.0).image()
    assert image.pixel(4, 4) == (128, 255, 128, 255)
    with pytest.raises(ValueError, match="shade"):
        sigil.device().render(shader("fn wrong() {}", solid("#000"))._native(), {}, 8, 8)


# Each of four pixels is the row of its own place, and green beyond the last.
ROWS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let index = u32(uv.x * 4.0);
    if index >= params.rows_count { return vec4<f32>(0.0, 1.0, 0.0, 1.0); }
    return vec4<f32>(params.rows[index].rgb, 1.0);
}
"""


def test_a_uniform_that_is_a_list_is_read_by_index_with_how_many_there_are(needs_device):
    green = (0, 255, 0, 255)

    def read(rows):
        image = sigil.device().render(shader(ROWS, rows=rows)._native(), {}, 4, 1).image()
        return [image.pixel(x, 0) for x in range(4)]

    assert read([(1, 0, 0), (0, 0, 1), (1, 1, 1)]) == [(255, 0, 0, 255), (0, 0, 255, 255), (255, 255, 255, 255), green]
    assert read(["red", "#0000ff"]) == [(255, 0, 0, 255), (0, 0, 255, 255), green, green]
    assert read(["#ff000080"])[0][0] == 128, "a colour of a list is premultiplied, as one alone is"
    assert read(numpy.array([[0.0], [1.0]], dtype=numpy.float32)) == [(0, 0, 0, 255), (255, 0, 0, 255), green, green]
    assert read([]) == [green] * 4


def test_a_list_of_two_to_four_numbers_is_one_value_and_a_list_reads_as_text():
    marked = shader(ROWS, rows=[(1, 2.5), (3, 4)], size=[8, 4, 2])
    assert dict(marked.uniforms) == {"rows": ((1.0, 2.5), (3.0, 4.0)), "size": (8.0, 4.0, 2.0)}
    assert str(marked).endswith("rows=[(1, 2.5), (3, 4)] size=(8, 4, 2)")


@pytest.mark.parametrize(("value", "words"), [
    ([1, 2, 3, 4, 5], r"write each as a row, rows=\[\(first,\), \(second,\), ...\], and read params.rows\[index\].x"),
    ([(1, 2), (1, 2, 3)], "the uniform 'rows': the rows of a list are alike, and row 1 holds 3 numbers where the first holds 2: give the shorter each number"),
    (["red", (0, 0, 1)], "row 1 holds 3 numbers where the first holds 4: .* a 1 for the alpha of a colour"),
    ([(1, 2, 3, 4, 5)], "the uniform 'rows': a row of a list is one to four numbers, and row 0 holds 5: give a longer one as two lists"),
    ([(1, 2), 3], "row 1 of the uniform 'rows' is one to four numbers"),
    (None, "the uniform 'rows' is a number, two to four numbers, a colour"),
])
def test_a_uniform_no_program_can_read_is_refused_with_what_to_write(value, words):
    with pytest.raises((TypeError, ValueError), match=words):
        shader(ROWS, rows=value)


def test_a_signal_given_to_a_uniform_is_refused_with_the_computed_that_follows_it():
    level = signal(1.0)
    words = r"the uniform 'rows' is given a value, not Signal\(1.0\): .*computed\(lambda: shader\(PROGRAM, rows=level\(\)\)\)"
    for value in (level, [level], [level, level], [(level,)], [(1, 2), level]):
        with pytest.raises(TypeError, match=words):
            shader(ROWS, rows=value)


def test_a_program_that_counts_the_rows_of_plain_numbers_is_told_how_a_list_of_them_is_written(needs_device):
    words = r"reads params.rows_count, and 'rows' was given as one value, vec3<f32>, and not as a list: give a list as rows"
    with pytest.raises(ValueError, match=words):
        sigil.device().render(shader(ROWS, rows=[0.2, 0.5, 1.0])._native(), {}, 4, 1)


def test_a_program_calls_chance_noise_and_cloud_without_writing_them(needs_device):
    program = """
    fn shade(uv: vec2<f32>) -> vec4<f32> {
        let cell = floor(uv * 32.0);
        return vec4<f32>(chance(cell), noise(cell / 8.0), cloud(cell / 8.0, 3), 1.0);
    }
    """
    image = sigil.device().render(shader(program)._native(), {}, 32, 32).image()
    pixels = numpy.frombuffer(image.rgba8(), numpy.uint8).reshape(32, 32, 4)[..., :3] / 255.0
    steps = numpy.abs(numpy.diff(pixels, axis=1)).mean(axis=(0, 1))
    assert steps[0] > 0.25, "chance is unlike from one square to the next"
    assert steps[1] < steps[2] < 0.15, "noise goes smoothly, and a cloud has finer parts"
    assert (pixels.max(axis=(0, 1)) - pixels.min(axis=(0, 1)) > 0.4).all()


# The left half of whatever it fills is red and the right half blue, and
# the green channel is how many pixels wide it was made.
HALVES = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let side = select(vec3<f32>(0.0, 0.0, 1.0), vec3<f32>(1.0, 0.0, 0.0), uv.x < 0.5);
    return vec4<f32>(side.r, frame.resolution.x / 255.0, side.b, 1.0);
}
"""


def framed(maker, width=40.0, height=20.0, scale=1.0):
    painter = Painter(pixel_ratio=scale)
    composed = painter.composition(maker)
    return ComposedFrame(width, height, 0.0, 0, painter.surfaces, composed, scale)


def test_a_composition_shown_in_a_drawing_is_made_at_the_size_it_is_shown_at(needs_device):
    canvas = Graphics(40, 20)
    canvas.clear("#ffffff")
    canvas.image(shader(HALVES), 10, 5, 20, 10)
    with pytest.raises(ValueError, match="give image\\(\\) the width and height"):
        canvas.image(shader(HALVES), 10, 5)

    frame = framed(canvas)
    assert frame.transcript() == (
        "frame 40 by 20 at 0s\n"
        "source graphics\n"
        "surface composition\n"
        "  composition 20 by 10\n"
        "    shader of 5 lines\n"
        "surface graphics\n"
        "  fill rect (0, 0, 40, 20) #ffffff\n"
        "  surface composition 20 by 10 at (10, 5)\n"
    )
    assert frame.needs_device
    with pytest.raises(ValueError, match="a composition shown in a drawing"):
        frame.render("cpu")
    for scale in (1.0, 2.0):
        image = frame.render("auto", scale)
        # Made as many pixels wide as it is shown, so no pixel of it is stretched.
        made = int(20 * scale)
        assert image.pixel(int(12 * scale), int(8 * scale)) == (255, made, 0, 255)
        assert image.pixel(int(28 * scale), int(8 * scale)) == (0, made, 255, 255)
        assert image.pixel(int(5 * scale), int(8 * scale)) == (255, 255, 255, 255)
        assert image.pixel(int(12 * scale), int(17 * scale)) == (255, 255, 255, 255)


def test_a_composition_paints_a_shape_an_outline_and_text(needs_device):
    canvas = Graphics(40, 20)
    canvas.clear("#ffffff")
    halves = shader(HALVES)
    canvas.no_stroke()
    canvas.fill(halves)
    canvas.rect(10, 5, 20, 10)
    canvas.no_fill()
    canvas.stroke(halves)
    canvas.stroke_width(4)
    canvas.line(0, 18, 40, 18)

    frame = framed(canvas)
    assert frame.transcript() == (
        "frame 40 by 20 at 0s\n"
        "source graphics\n"
        "surface composition\n"
        "  composition 40 by 20\n"
        "    shader of 5 lines\n"
        "surface graphics\n"
        "  fill rect (0, 0, 40, 20) #ffffff\n"
        "  fill rect (10, 5, 30, 15) surface composition 40 by 20\n"
        "  stroke path of 2 in (0, 18, 40, 18) surface composition 40 by 20 width 4\n"
    )
    assert frame.needs_device
    with pytest.raises(ValueError, match="a composition shown in a drawing"):
        frame.render("cpu")
    for scale in (1.0, 2.0):
        image = frame.render("device", scale)
        # It is made once, at the size of the graphics, and a shape or an
        # outline is a window onto it: its halves meet in the middle.
        made = int(40 * scale)
        at = lambda x, y: image.pixel(int(x * scale), int(y * scale))
        assert at(12, 10) == (255, made, 0, 255)
        assert at(28, 10) == (0, made, 255, 255)
        assert at(5, 10) == (255, 255, 255, 255)
        assert at(5, 18) == (255, made, 0, 255)
        assert at(35, 18) == (0, made, 255, 255)

    # Text is painted from its own top left, as it is by a gradient, and a
    # maker paints as the composition that shows it.
    lettered = Graphics(40, 20)
    lettered.no_stroke()
    lettered.fill(halves)
    lettered.text_style("Inter", 12)
    lettered.text("M", 2, 14)
    lettered.fill(square("#ff0000"))
    lettered.rect(0, 0, 40, 20)
    frame = framed(lettered)
    # The maker it is painted with is painted first, and so named first.
    assert frame.surfaces["graphics 2"].transcript().splitlines() == [
        "glyphs 1 size 12 from (0, 11.63) surface composition 40 by 20 at (2, 2.38)",
        "fill rect (0, 0, 40, 20) surface composition 2 40 by 20",
    ]
    image = frame.render("device")
    assert image.pixel(10, 10) == (255, 0, 0, 255)
    assert image.pixel(30, 10)[3] == 0


def test_a_drawing_names_what_it_shows_as_its_frame_does_and_keeps_the_names():
    halves = shader(HALVES)
    kept = Graphics(40, 20)
    kept.image(halves, 0, 0, 10, 10)
    kept.image(halves, 20, 0, 10, 10)
    kept.image(halves, 0, 10, 40, 10)
    # A second graphics drawn every frame, painted before the first.
    fresh = Graphics(40, 20)
    fresh.image(shader(HALVES, gain=1.0), 0, 0, 40, 20)

    first = framed(kept)
    assert first.composed() == {"composition": Composed(halves, 10.0, 10.0),
                                "composition 2": Composed(halves, 40.0, 10.0)}
    assert first.surfaces["graphics"].surfaces() == ["composition", "composition 2"]
    before = first.surfaces["graphics"].transcript()

    # The same drawing in a frame that names another composition first.
    second = framed(stack(fresh, kept))
    assert second.surfaces["graphics 2"].surfaces() == ["composition 2", "composition 3"]
    # The frame painted before still holds the picture under the names it gave.
    assert first.surfaces["graphics"].transcript() == before
    # Painted the same way again, the picture is the same value.
    assert framed(stack(fresh, kept)).surfaces["graphics 2"] == second.surfaces["graphics 2"]


def test_a_drawing_drawn_into_another_brings_what_it_shows(needs_device):
    inset = Graphics(20, 10)
    inset.image(shader(HALVES), 0, 0, 20, 10)
    canvas = Graphics(40, 20)
    canvas.clear("#ffffff")
    canvas.draw(inset, 10, 5)
    assert framed(canvas).render("auto").pixel(12, 8) == (255, 20, 0, 255)

    # A graphics painted for one frame, then drawn into a drawing of another.
    framed(inset)
    again = Graphics(40, 20)
    again.image(shader(HALVES, gain=2.0), 0, 0, 5, 5)
    again.draw(inset, 10, 5)
    frame = framed(again)
    assert sorted(frame.composed()) == ["composition", "composition 2"]
    assert frame.render("auto").pixel(28, 8) == (0, 20, 255, 255)

    # Its picture alone does not say what the composition is, and nothing makes it.
    alone = Graphics(40, 20)
    alone.draw(Graphics(20, 10).picture)
    lost = Graphics(20, 10)
    lost.image(shader(HALVES), 0, 0, 20, 10)
    alone.draw(lost.picture)
    with pytest.raises(ValueError, match="'unpainted composition"):
        framed(alone).render("device")


def test_a_maker_in_a_shown_composition_is_painted_once_and_cannot_be_what_shows_it(needs_device):
    dot = square("#ff0000", size=10, width=20, height=10)
    invert = "fn shade(uv: vec2<f32>) -> vec4<f32> { let ink = sample(input0, uv); return vec4<f32>(ink.a - ink.rgb, ink.a); }"
    canvas = Graphics(40, 20)
    canvas.image(shader(invert, dot), 0, 0, 20, 10)
    canvas.image(stack(dot), 20, 10, 20, 10)
    frame = framed(canvas)
    assert sorted(frame.surfaces) == ["composition", "composition 2", "graphics", "graphics 2"]
    image = frame.render("auto")
    # The graphics is drawn over each composition in the composition's units.
    assert image.pixel(5, 5) == (0, 255, 255, 255)
    assert image.pixel(25, 15) == (255, 0, 0, 255)
    assert image.pixel(15, 5) == (0, 0, 0, 0)

    canvas.image(shader(invert, canvas), 0, 0, 40, 20)
    with pytest.raises(ValueError, match="a graphics is shown inside itself"):
        framed(canvas)


# What it was the frame before, with `gain` added to the red of it.
GROWS = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    return vec4<f32>(min(sample(input0, uv).r + params.gain, 1.0), 0.0, 0.0, 1.0);
}
"""


def test_a_composition_is_the_one_it_was_whatever_is_shown_beside_it(needs_device):
    @sigil.sketch(size=(60, 20))
    class Trails:
        def setup(self):
            self.first, self.gain = True, 0.25

        def draw(self):
            canvas = self.context.canvas
            reddens = stack(solid("#ff0000"), layer(previous(), opacity=1.0))
            waits = stack(layer(previous(), opacity=1.0))
            grows = shader(GROWS, previous(), gain=self.gain)
            if self.first:
                canvas.image(reddens, 0, 0, 20, 20)
            canvas.image(waits, 20, 0, 20, 20)
            # Two alike, each under a key, so each has a history of its own.
            canvas.image(grows.keyed("slow"), 40, 0, 10, 20)
            canvas.image(grows.keyed("fast"), 50, 0, 10, 20)

    session = sigil.Session(Trails, start=True)
    session.frame(0.0).render("device")
    frame = session.frame(1 / 60)
    assert sorted(frame.surfaces) == ["canvas", "composition", "composition 2", "composition fast", "composition slow"]
    frame.render("device")

    # The first is no longer shown. The second keeps its name, and with
    # it a history in which nothing was ever drawn.
    session.instance.first = False
    # A number given to an effect moves, and the effect is still itself.
    session.instance.gain = 0.5
    frame = session.frame(2 / 60)
    assert sorted(frame.surfaces) == ["canvas", "composition 2", "composition fast", "composition slow"]
    image = frame.render("device")
    assert image.pixel(30, 10) == (0, 0, 0, 0)
    assert image.pixel(45, 10)[0] == 255 and image.pixel(55, 10)[0] == 255

    # A maker keeps its name while it lives, whatever is shown before it.
    one, other = Graphics(8, 8), Graphics(8, 8)
    names = sigil.painter.Names()
    assert Painter(names=names).composition(stack(one, other)).sources() == {"graphics", "graphics 2"}
    assert Painter(names=names).composition(stack(other)).sources() == {"graphics 2"}
    del one
    assert Painter(names=names).composition(stack(Graphics(8, 8), other)).sources() == {"graphics", "graphics 2"}


def test_an_image_a_frame_shows_is_kept_on_the_device_only_while_it_is_held(needs_device):
    from sigil import _native

    device = _native.Device()
    held = _native.Image.from_rgba8(2, 2, bytes([0, 0, 255, 255]) * 4)
    both = _native.Node.stack([(_native.Node.source(name), 1.0, "normal", None) for name in ("held", "fresh")])
    for index in range(200):
        fresh = _native.Image.from_rgba8(2, 2, bytes([index, 0, 0, 255]) * 4)
        pictured = _native.Picture()
        pictured.image(fresh, None, 1.0)
        pictured.image(held, None, 1.0)
        device.render(both, {"held": held, "fresh": fresh}, 2, 2)
        device.render(_native.Node.source("picture"), {"picture": pictured}, 2, 2)
        del fresh, pictured
    # Each kind holds the image still held and the last fresh one, which
    # is let go at the frame after its own.
    assert device._kept()["images"] == 2 and device._kept()["images in pictures"] == 2
    pictured = _native.Picture()
    pictured.image(held, None, 1.0)
    device.render(_native.Node.source("held"), {"held": held}, 2, 2)
    device.render(_native.Node.source("picture"), {"picture": pictured}, 2, 2)
    assert device._kept()["images"] == 1 and device._kept()["images in pictures"] == 1


def test_a_picture_with_a_size_of_its_own_is_drawn_as_fine_as_whatever_reads_it(needs_device):
    from sigil import _native

    device = _native.Device()
    part = _native.Picture()
    part.fill(_native.Path.circle(5.5, 4.0, 3.7), "#f5d66e")
    part.fill(_native.Path.rect(1.25, 6.5, 8.0, 1.5), "#3366cc")
    shown, drawn = _native.Picture(), _native.Picture()
    for picture in (shown, drawn):
        picture.fill(_native.Path.rect(0, 0, 40, 20), "#203040")
    # Placed on whole pixels at each scale below, a texture of it lands
    # pixel on pixel where the picture itself would be drawn.
    shown.surface("part", 10.0, 8.0, [1.0, 0.0, 0.0, 1.0, 6.0, 4.0])
    drawn.append(part, [1.0, 0.0, 0.0, 1.0, 6.0, 4.0])
    for scale in (1.0, 1.5, 2.0):
        textured = device.render(_native.Node.source("shown"), {"shown": shown, "part": (part, 10.0, 8.0)},
                                 40, 20, scale).image()
        fresh = device.render(_native.Node.source("drawn"), {"drawn": drawn}, 40, 20, scale).image()
        assert max(abs(one - other) for one, other in zip(textured.rgba8(), fresh.rgba8())) <= 2, scale
    with pytest.raises(ValueError, match="'part' is a picture of 0 by 8 units, which has no pixels"):
        device.render(_native.Node.source("shown"), {"shown": shown, "part": (part, 0.0, 8.0)}, 40, 20)


def test_frames_of_two_sizes_in_turn_each_find_a_texture_kept_for_them(needs_device):
    from sigil import _native

    device = _native.Device()
    solid = _native.Node.solid("#ff0000")
    for _ in range(3):
        for size in ((8, 8), (16, 4)):
            assert device.render(solid, {}, *size).image().pixel(1, 1) == (255, 0, 0, 255)
    assert device._kept()["frames"] == 2
    # A size no frame has used for a while is let go.
    for _ in range(10):
        device.render(solid, {}, 8, 8)
    assert device._kept()["frames"] == 1


def test_a_world_is_one_source_of_a_frame_whatever_it_is_named(needs_device):
    from sigil import _native, world
    from sigil.painter import Painter

    shown = world.World(8, 8)
    shown.render(world.scene(world.cuboid(1, 1, 1)))
    renderer = shown._paint(Painter()).staged()
    twice = _native.Node.stack([(_native.Node.source(name), 1.0, "normal", None) for name in ("a", "b")])
    with pytest.raises(ValueError, match="the sources 'a' and 'b' are one World"):
        sigil.device().render(twice, {"a": renderer, "b": renderer}, 8, 8)
    assert sigil.device().render(_native.Node.source("a"), {"a": renderer}, 8, 8).width == 8


def test_a_stream_forgotten_lets_go_of_its_pictures_and_of_no_other(needs_device):
    from sigil import _native

    device = _native.Device()

    def filled(color):
        picture = _native.Picture()
        picture.fill(_native.Path.rect(0, 0, 8, 8), color)
        return picture

    def drawn(picture, stream):
        # The picture is read through a composition, which is kept too.
        sources = {"picture": picture, "through": (_native.Node.source("picture"), 8, 8)}
        return device.render(_native.Node.source("through"), sources, 8, 8, stream=stream)

    red, blue = filled("#ff0000"), filled("#0000ff")
    unheld = sys.getrefcount(red)
    assert sys.getrefcount(blue) == unheld
    finished, running = drawn(red, 1), drawn(blue, 2)
    assert (sys.getrefcount(red), sys.getrefcount(blue)) == (unheld + 1, unheld + 1)
    kept = device._kept()["surfaces"]
    device.forget(1)
    assert (sys.getrefcount(red), sys.getrefcount(blue)) == (unheld, unheld + 1)
    assert device._kept()["surfaces"] == kept // 2
    # The other stream goes on from what it kept, and the frames held are
    # still what they were.
    assert drawn(blue, 2).image().pixel(4, 4) == (0, 0, 255, 255)
    assert device._kept()["surfaces"] == kept // 2
    assert finished.image().pixel(4, 4) == (255, 0, 0, 255)
    assert running.image().pixel(4, 4) == (0, 0, 255, 255)
    # A stream drawn again after it was forgotten starts as a new one does.
    assert drawn(filled("#00ff00"), 1).image().pixel(4, 4) == (0, 255, 0, 255)


# Every kind of source is numbered from one in a process of its own, so a
# few of each, every one switched for every one of another kind, have two
# that go by the same number among them.
SWITCHED = """
import sigil
from sigil import _native, world
from sigil.painter import Painter

device = sigil.device()
through = _native.Node.source("through")


def filled(color):
    picture = _native.Picture()
    picture.fill(_native.Path.rect(0, 0, 8, 8), color)
    return picture


def shown(source, stream):
    sources = {"source": source, "through": (_native.Node.source("source"), 8, 8)}
    return device.render(through, sources, 8, 8, stream=stream).image().pixel(4, 4)


def switched(before, after):
    streams = iter(range(1, len(before) * len(after) + 1))
    return {(shown(one, stream), shown(other, stream))
            for one in before for other in after for stream in [next(streams)]}


images = [_native.Image.from_rgba8(8, 8, bytes([255, 0, 0, 255]) * 64) for _ in range(4)]
textures = [device.render(_native.Node.solid("#0000ff"), {}, 8, 8) for _ in range(8)]
print(switched(images, textures))
for stream in range(1, 33):
    device.forget(stream)

empty = world.World(8, 8)
empty.render(world.scene(background="#0000ff"))
staged = empty._paint(Painter()).staged()
alone = shown(staged, 100)
assert alone[2] > alone[1], alone
print(switched([filled("#00ff00") for _ in range(8)], [staged]) == {((0, 255, 0, 255), alone)})
"""


def test_a_source_of_another_kind_under_the_same_name_is_read_afresh(needs_device):
    ran = subprocess.run([sys.executable, "-c", SWITCHED], capture_output=True, text=True, timeout=120)
    assert ran.returncode == 0, ran.stderr
    assert ran.stdout.splitlines() == ["{((255, 0, 0, 255), (0, 0, 255, 255))}", "True"]


def test_a_layers_opacity_is_held_between_its_ends_and_a_blur_that_cannot_be_is_refused():
    from sigil.elements import paint

    def grouped(**stated):
        with Graphics(4, 4).layer(**stated) as graphics:
            graphics.rect(0, 0, 4, 4)
        return graphics.finish().transcript()

    assert grouped(opacity=1.5) == grouped(opacity=1) and grouped(opacity=-1) == grouped(opacity=0)
    assert layer(solid("red"), opacity=1.5).opacity == 1 and layer(solid("red"), opacity=-1).opacity == 0
    for make in (grouped, paint.layer, lambda **stated: layer(solid("red"), **stated)):
        with pytest.raises(ValueError, match="'opacity'"):
            make(opacity=float("nan"))
        for blur in (-3, float("nan"), float("inf")):
            with pytest.raises(ValueError, match="blur"):
                make(blur=blur)
