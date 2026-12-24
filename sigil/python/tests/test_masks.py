import numpy
import pytest

import sigil
from sigil import Graphics
from sigil.compositor import shader, solid, stack
from sigil.elements import Tree, box, image, linear_gradient
from sigil.masks import mask
from sigil.painter import Painter
from sigil.session import ComposedFrame

SIZE = 40


def field(*rects, width=SIZE, height=SIZE):
    """A graphics of rectangles, each a colour and where it is."""
    graphics = Graphics(width, height)
    graphics.no_stroke()
    for color, *place in rects:
        graphics.fill(color)
        graphics.rect(*place)
    return graphics


def frame_of(shown):
    painter = Painter()
    composition = painter.composition(shown)
    return ComposedFrame(SIZE, SIZE, 0.0, 0, painter.surfaces, composition)


def drawn(shown, target="auto"):
    pixels = numpy.frombuffer(frame_of(shown).render(target).rgba8(), dtype=numpy.uint8)
    return pixels.reshape(SIZE, SIZE, 4).astype(int)


RED = field(("#ff0000", 0, 0, SIZE, SIZE))
#: Clear, then half opaque, then opaque; and black, then grey, then white.
COVER = field(("#0000ff80", 10, 0, 10, SIZE), ("#0000ff", 20, 0, 20, SIZE))
LIGHT = field(("#000000", 0, 0, 10, SIZE), ("#808080", 10, 0, 10, SIZE), ("#ffffff", 20, 0, 20, SIZE))


def test_a_mask_by_alpha_needs_no_device_and_keeps_the_drawing_where_the_mask_is_opaque():
    for invert, alphas in ((False, [0, 128, 255]), (True, [255, 127, 0])):
        masked = mask(RED, COVER, invert=invert)
        assert not frame_of(masked).needs_device
        pixels = drawn(masked, "cpu")[5, [5, 15, 30]]
        assert abs(pixels[:, 3] - alphas).max() <= 1
        # What shows is the drawing's own colour, never the mask's.
        assert all(tuple(pixel[:3]) == (255, 0, 0) for pixel in pixels if pixel[3])
    # It cuts the drawing alone, and not what the drawing is laid over.
    over = stack(solid("#00ff00"), mask(RED, COVER))
    assert [tuple(pixel) for pixel in drawn(over, "cpu")[5, [5, 30]]] == [(0, 255, 0, 255), (255, 0, 0, 255)]


def test_a_mask_by_luminance_keeps_the_drawing_as_far_as_the_mask_is_light(needs_device):
    for invert, alphas in ((False, [0, 128, 255]), (True, [255, 127, 0])):
        pixels = drawn(mask(RED, LIGHT, mode="luminance", invert=invert))[5, [5, 15, 30]]
        assert abs(pixels[:, 3] - alphas).max() <= 1
    # Each colour is as light as CSS says it is, and one that is see-through as much less.
    primaries = field(("#ff0000", 0, 0, 10, SIZE), ("#00ff00", 10, 0, 10, SIZE), ("#0000ff", 20, 0, 10, SIZE),
                      ("#ffffff80", 30, 0, 10, SIZE))
    lit = drawn(mask(RED, primaries, mode="luminance"))[5, [5, 15, 25, 35], 3]
    assert abs(lit - [54, 182, 18, 128]).max() <= 1


def test_the_device_and_the_reference_mask_alike(needs_device):
    masked = mask(RED, COVER)
    assert abs(drawn(masked, "device") - drawn(masked, "cpu")).max() <= 2


def test_a_gradient_is_a_mask_laid_over_the_whole_of_the_drawing():
    alphas = drawn(mask(RED, linear_gradient("to right", "black", "transparent")), "cpu")[5, :, 3]
    assert (numpy.diff(alphas) < 0).all() and alphas[0] > 245 and alphas[-1] < 10
    # Two stops at one place are an edge that wipes across it.
    wiped = drawn(mask(RED, linear_gradient("to right", ("black", 0.25), ("transparent", 0.25))), "cpu")[5, :, 3]
    assert (wiped[:9] == 255).all() and (wiped[11:] == 0).all()


def test_an_image_is_stretched_over_the_size_and_a_mask_has_the_size_of_its_drawing():
    dot = sigil.Image.from_rgba8(2, 1, bytes([0, 255, 0, 255, 0, 0, 255, 255]))
    small = mask(dot, COVER)
    assert (small.width, small.height) == (2, 1)
    pixels = drawn(mask(dot, COVER, size=(SIZE, SIZE)), "cpu")
    assert tuple(pixels[5, 38]) == (0, 0, 255, 255) and pixels[5, 5, 3] == 0
    # Nothing shows past the size, whichever way the mask is read.
    assert drawn(mask(RED, field(), invert=True, size=(20, 20)), "cpu")[..., 3].sum() == 20 * 20 * 255
    turning = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(uv, 0.0, 1.0); }")
    assert (mask(turning, RED).width, mask(RED, turning).height) == (SIZE, SIZE)


def test_a_masked_drawing_goes_wherever_a_drawing_goes(needs_device):
    def in_a_drawing(masked):
        canvas = Graphics(SIZE, SIZE)
        canvas.image(masked, 0, 0)
        return canvas

    def as_a_paint(masked):
        canvas = Graphics(SIZE, SIZE)
        canvas.no_stroke()
        canvas.fill(masked)
        canvas.rect(0, 0, SIZE, SIZE)
        return canvas

    def in_an_element(masked):
        tree = Tree(SIZE, SIZE)
        tree.render(box(image(masked)))
        return tree

    for mode, by in (("alpha", COVER), ("luminance", LIGHT)):
        for place in (in_a_drawing, as_a_paint, in_an_element, lambda masked: mask(masked, RED), stack):
            alphas = drawn(place(mask(RED, by, mode=mode)))[5, [5, 15, 30], 3]
            assert abs(alphas - [0, 128, 255]).max() <= 2, (mode, place)


def test_a_mask_made_afresh_every_frame_is_the_same_surface(needs_device):
    @sigil.sketch(size=(SIZE, SIZE))
    class Wiping:
        def draw(self):
            place = 0.2 + self.context.clock.time
            return stack(mask(RED, LIGHT, mode="luminance"),
                         mask(RED, linear_gradient("to right", ("black", place), ("transparent", place))))

    session = sigil.Session(Wiping, start=True)
    named = [sorted(session.run_to(time).surfaces) for time in (0.1, 0.2, 0.3)]
    assert named[0] == named[1] == named[2]


def test_what_cannot_be_masked_is_refused_by_name():
    fill = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(1.0); }")
    cases = [
        (lambda: mask(RED, COVER, mode="luma"), ValueError, "'luma' is not what a mask is read by"),
        (lambda: mask(fill, fill), ValueError, "neither the drawing nor its mask has a size"),
        (lambda: mask(RED, COVER, size=(0, 4)), ValueError, "has a size, and 0 by 4 is none"),
        (lambda: mask(RED, "word"), TypeError, "or a gradient, not 'word'"),
        (lambda: mask(linear_gradient("red", "blue"), RED), TypeError,
         "a mask is made of drawings, images and compositions, not"),
    ]
    for made, kind, words in cases:
        with pytest.raises(kind, match=words):
            made()
