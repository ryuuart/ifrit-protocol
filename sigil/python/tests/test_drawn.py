"""What the filters, the fills, the masks and the maps are given: every drawing alike."""

import numpy
import pytest

import sigil
from sigil import Graphics, Image, fills, filters, masks, surface
from sigil.compositor import _signature, stack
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


def test_what_is_no_drawing_is_refused():
    for take in TAKES.values():
        with pytest.raises((TypeError, ValueError)):
            take(3)
