"""What the filters, the fills, the masks and the maps are given: every drawing alike."""

import numpy
import pytest

import sigil
from sigil import Graphics, Image, fills, filters, masks, surface
from sigil.compositor import _flatten, _signature, layer, shader, solid, stack
from sigil.painter import Painter, sources

WIDTH, HEIGHT = 48, 32


def picture() -> Graphics:
    graphics = Graphics(WIDTH, HEIGHT)
    graphics.no_stroke()
    graphics.fill("#d9a441")
    graphics.rect(8, 6, 24, 18)
    graphics.fill("#20303c80")
    graphics.rect(28, 12, 12, 16)
    return graphics


def pixels(composition) -> numpy.ndarray:
    painter = Painter()
    composed = painter.composition(composition)
    image = sigil.device().render(composed._native(), sources(painter.surfaces, 1.0), WIDTH, HEIGHT, 1.0).image()
    return numpy.frombuffer(image.rgba8(), dtype=numpy.uint8).reshape(HEIGHT, WIDTH, 4).astype(float)


#: Everything that takes a drawing.
TAKES = {
    "shader": lambda drawing: shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return sample(input0, 1.0 - uv); }", drawing),
    "stack": lambda drawing: stack(solid("#203040"), drawing),
    "layer": lambda drawing: stack(layer(drawing, opacity=0.5, blur=1)),
    "blur": lambda drawing: filters.blur(drawing, 2),
    "sepia": filters.sepia,
    "css": lambda drawing: filters.css(drawing, "saturate(2) blur(1px)"),
    "drop_shadow": lambda drawing: filters.drop_shadow(drawing, x=3, y=3, std_deviation=1),
    "morphology": lambda drawing: filters.morphology(drawing, "dilate", radius=2),
    "outline": lambda drawing: filters.outline(drawing, "white", width=3),
    "bevel": filters.bevel,
    "displacement_map": lambda drawing: filters.displacement_map(drawing, drawing, scale=4),
    "glow": filters.glow,
    "grain": lambda drawing: fills.grain(drawing, amount=0.2),
    "tile": lambda drawing: fills.tile(drawing, size=(WIDTH, HEIGHT)),
    "mask": lambda drawing: masks.mask(drawing, drawing, size=(WIDTH, HEIGHT)),
    "amount": surface.amount,
    "height": surface.height,
    "normal": surface.normal,
}


def test_a_graphics_an_image_and_a_composition_are_drawings_alike(needs_device):
    image = sigil.render_cpu(picture().finish(), WIDTH, HEIGHT)
    apart = {}
    for name, take in TAKES.items():
        reference = pixels(take(picture()))
        for kind, drawing in (("image", image), ("composition", stack(picture()))):
            found = abs(pixels(take(drawing)) - reference).max(axis=-1)
            # A colour that is all but clear is rounded where it is kept.
            apart[name, kind] = numpy.quantile(found, 0.98)
    assert {case: found for case, found in apart.items() if found > 6} == {}


def test_an_image_filtered_afresh_every_frame_is_the_same_composition_and_the_same_texture():
    image = Image.from_rgba8(2, 2, bytes(16))
    first, second = filters.glow(image), filters.glow(image, radius=3)
    assert first.inputs[1] is second.inputs[1]
    assert _signature(first) == _signature(second)


def test_an_image_is_an_input_with_pixels_of_its_own_stretched_over_the_whole(needs_device):
    image = Image.from_rgba8(2, 1, bytes((255, 0, 0, 255, 0, 0, 255, 255)))
    nearest = """
    fn shade(uv: vec2<f32>) -> vec4<f32> {
        return textureLoad(input0, vec2<i32>(uv * vec2<f32>(textureDimensions(input0))), 0);
    }
    """
    read = pixels(shader(nearest, image))
    assert (read[:, : WIDTH // 2] == (255, 0, 0, 255)).all() and (read[:, WIDTH // 2:] == (0, 0, 255, 255)).all()


def test_the_pixels_of_an_image_reach_a_program_premultiplied(needs_device):
    first = "fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(textureLoad(input0, vec2<i32>(0, 0), 0).rgb, 1.0); }"
    for alpha, found in ((255, (200, 100, 50, 255)), (51, (40, 20, 10, 255))):
        assert (pixels(shader(first, Image.from_rgba8(1, 1, bytes((200, 100, 50, alpha))))) == found).all()


def test_a_stack_with_an_image_needs_no_device_and_shows_it_over_the_whole():
    image = Image.from_rgba8(1, 1, bytes((0, 0, 255, 255)))
    composed = stack(solid("#ff0000"), layer(image, opacity=0.5))
    assert not composed.needs_device
    painter = Painter()
    flat = _flatten(painter.composition(composed), painter.surfaces, WIDTH, HEIGHT)
    assert sigil.render_cpu(flat, WIDTH, HEIGHT).pixel(WIDTH - 2, HEIGHT - 2) == pytest.approx((128, 0, 128, 255), abs=1)


def test_what_is_no_drawing_is_refused():
    for take in TAKES.values():
        with pytest.raises((TypeError, ValueError)):
            take(3)
