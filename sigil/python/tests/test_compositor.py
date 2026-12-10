import pytest

import sigil
from sigil import Graphics, Transform
from sigil.compositor import _flatten, layer, previous, shader, solid, stack
from sigil.painter import Painter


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
        layer(canvas, blur=8, blend="add", opacity=0.5),
        shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return sample(input0, uv); }", previous(), gain=2),
    )
    assert str(composed).splitlines()[2] == "  graphics 40 by 20"
    painter = Painter(0.0, canvas=canvas)
    painted = painter.composition(composed)
    assert str(painted).splitlines() == [
        "stack",
        "  solid #101418ff",
        "  source canvas",
        "  layer opacity 0.5 add",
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
        layer(canvas, blend="dodge")
    with pytest.raises(TypeError, match="made of makers and nodes, not 'canvas'"):
        stack("canvas")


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
    drawn = sigil.device().render(composed._native(), painter.surfaces, 40, 20)
    report = sigil.compare_images(reference, drawn)
    assert report["content"]["max"] <= 2 and report["clear"]["max"] <= 2


def test_lengths_in_a_composition_are_units_whatever_the_scale(needs_device):
    painter = Painter()
    composed = painter.composition(stack(solid("#000000"),
                                         layer(square("#ffffff", size=10), transform=Transform.translate(20, 0))))
    for scale in (1.0, 2.0):
        image = sigil.device().render(composed._native(scale), painter.surfaces, 40, 20, scale)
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
    image = sigil.device().render(composed._native(), {}, 8, 8, 1.0, 2.0)
    assert image.pixel(4, 4) == (128, 255, 128, 255)
    with pytest.raises(ValueError, match="shade"):
        sigil.device().render(shader("fn wrong() {}", solid("#000"))._native(), {}, 8, 8)
