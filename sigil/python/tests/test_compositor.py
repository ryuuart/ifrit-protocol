import pytest

import sigil
from sigil import Picture, Path, Transform
from sigil.compositor import _flatten, layer, previous, shader, solid, source, stack


def square(color, x=0.0, size=20.0):
    picture = Picture()
    picture.fill(Path.rect(x, 0, size, size), color)
    return picture


def test_a_composition_reads_as_text():
    composed = stack(
        solid("#101418"),
        source("canvas"),
        layer(source("canvas").blurred(8), blend="add", opacity=0.5),
        shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return sample(input0, uv); }", previous(), gain=2),
    )
    assert str(composed).splitlines() == [
        "stack",
        "  solid #101418ff",
        "  source canvas",
        "  layer opacity 0.5 add",
        "    blur 8",
        "      source canvas",
        "  shader of 1 lines gain=2",
        "    previous frame",
    ]
    assert composed.sources() == {"canvas"}
    assert composed.needs_device and composed.feeds_back
    plain = stack(solid("#000"), source("a"), layer(source("b"), opacity=0.5))
    assert not plain.needs_device and not plain.feeds_back
    with pytest.raises(ValueError, match="'dodge' is not a layer blend"):
        layer(source("a"), blend="dodge")


def test_a_stack_flattens_to_the_picture_it_describes():
    surfaces = {"a": square("#ff0000"), "b": square("#0000ff")}
    composed = stack(solid("#000000"), source("a"),
                     layer(source("b"), opacity=0.5, transform=Transform.translate(10, 0)))
    image = sigil.render_cpu(_flatten(composed, surfaces, 40, 20), 40, 20)
    assert image.pixel(5, 5) == (255, 0, 0, 255)
    assert image.pixel(15, 5) == (128, 0, 128, 255)
    assert image.pixel(25, 5) == (0, 0, 128, 255)
    assert image.pixel(35, 5) == (0, 0, 0, 255)
    with pytest.raises(ValueError, match="a blur is evaluated on a graphics device"):
        _flatten(source("a").blurred(2), surfaces, 40, 20)
    with pytest.raises(KeyError, match="a surface named 'missing'"):
        _flatten(source("missing"), surfaces, 40, 20)


def test_the_device_and_the_reference_agree_on_a_stack(needs_device):
    surfaces = {"a": square("#ff0000"), "b": square("#0000ff", x=10)}
    composed = stack(solid("#202020"), source("a"), layer(source("b"), opacity=0.5))
    reference = sigil.render_cpu(_flatten(composed, surfaces, 40, 20), 40, 20)
    drawn = sigil.device().render(composed._native(), surfaces, 40, 20)
    report = sigil.compare_images(reference, drawn)
    assert report["content"]["max"] <= 2 and report["clear"]["max"] <= 2


def test_lengths_in_a_composition_are_units_whatever_the_scale(needs_device):
    surfaces = {"a": square("#ffffff", size=10)}
    composed = stack(solid("#000000"), layer(source("a"), transform=Transform.translate(20, 0)))
    for scale in (1.0, 2.0):
        image = sigil.device().render(composed._native(scale), surfaces, 40, 20, scale)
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
