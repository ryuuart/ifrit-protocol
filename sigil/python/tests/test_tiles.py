import numpy
import pytest

import sigil
from sigil import Graphics, fills
from sigil.compositor import _signature, shader, stack
from sigil.elements import Tree, box
from sigil.fills import frame, region, sheets, tile
from sigil.painter import Painter, sources

WIDTH, HEIGHT = 70, 40
RED, LIME, BLUE = (255, 0, 0, 255), (0, 255, 0, 255), (0, 0, 255, 255)


def leaf():
    """A drawing 16 units a side: red then lime along the top, and blue below."""
    graphics = Graphics(16, 16)
    graphics.no_stroke()
    for color, *place in (("#ff0000", 0, 0, 8, 8), ("#00ff00", 8, 0, 8, 8), ("#0000ff", 0, 8, 16, 8)):
        graphics.fill(color)
        graphics.rect(*place)
    return graphics


def drawn(shown, scale=1.0):
    painter = Painter()
    composed = painter.composition(shown)
    image = sigil.device().render(composed._native(), sources(painter.surfaces, scale), WIDTH, HEIGHT, scale).image()
    return numpy.frombuffer(image.rgba8(), dtype=numpy.uint8).reshape(image.height, image.width, 4).astype(int)


def starts(line):
    """Where along a line of pixels red begins."""
    red = (line == RED).all(axis=1)
    return [index for index in range(len(red)) if red[index] and not (index and red[index - 1])]


def test_a_tile_at_its_own_size_is_the_drawing_pixel_for_pixel(needs_device):
    pixels = drawn(tile(leaf()))
    numpy.testing.assert_array_equal(pixels[:16, :16], drawn(leaf())[:16, :16])
    across = numpy.arange(WIDTH) % 16
    numpy.testing.assert_array_equal(pixels, pixels[:16, :16][(numpy.arange(HEIGHT) % 16)[:, None], across])


def test_a_tile_repeats_as_css_repeats_a_background(needs_device):
    # Across the top and down the left of a room 70 by 40, tiles of 16: where each begins, and how many are drawn.
    cases = {
        "repeat": ([0, 16, 32, 48, 64], [0, 16, 32]),
        "repeat-x": ([0, 16, 32, 48, 64], [0]),
        "repeat-y": ([0], [0, 16, 32]),
        "no-repeat": ([0], [0]),
        "space": ([0, 18, 36, 54], [0, 24]),
        "round": ([0, 18, 35, 53], [0, 13, 27]),
        "reflect": ([0, 24, 56], [0, 24]),
        ("space", "no-repeat"): ([0, 18, 36, 54], [0]),
    }
    found = {}
    for repeat in cases:
        # Where a stretched tile's edge falls inside a pixel, the pixel is a mixture: only whole red counts as red.
        pixels = drawn(tile(leaf(), repeat=repeat))
        if repeat == "round":
            pixels = numpy.where((pixels[..., :1] > 100) & (pixels[..., 1:2] < 100) & (pixels[..., 2:3] < 156), RED, 0)
        found[repeat] = (starts(pixels[3]), starts(pixels[:, 3]))
    assert found == cases
    # Between tiles set apart there is nothing.
    gap = drawn(tile(leaf(), repeat="space"))[3, 14:20, 3]
    assert list(gap) == [255, 255, 0, 0, 255, 255]


def test_a_tile_has_a_size_and_a_position_in_units_or_in_shares_of_the_room(needs_device):
    def corner(**options):
        """The rectangle one tile covers."""
        rows, columns = numpy.nonzero(drawn(tile(leaf(), repeat="no-repeat", **options))[..., 3] == 255)
        return (columns.min(), rows.min(), columns.max() + 1 - columns.min(), rows.max() + 1 - rows.min())

    cases = [
        (dict(position=(5, 7)), (5, 7, 16, 16)),
        (dict(position="center"), (27, 12, 16, 16)),
        (dict(position="right bottom"), (54, 24, 16, 16)),
        (dict(position=("50%", 0), size=30), (20, 0, 30, 30)),
        (dict(size=(30, 10)), (0, 0, 30, 10)),
        (dict(size=(None, 10)), (0, 0, 10, 10)),
        (dict(size="50%"), (0, 0, 35, 35)),
        (dict(size=("100%", "50%")), (0, 0, 70, 20)),
        (dict(size="contain", position="center"), (15, 0, 40, 40)),
        (dict(size="cover"), (0, 0, 70, 40)),
    ]
    assert [corner(**options) for options, _ in cases] == [expected for _, expected in cases]
    # A side in proportion goes on being so when the other is rounded: four across 70 are 17.5 wide.
    down = drawn(tile(leaf(), repeat=("round", "no-repeat")))[:, 3, 3]
    assert (down[:17] == 255).all() and 120 <= down[17] <= 135 and down[18] == 0
    # A tile whose position moves scrolls, and comes round.
    numpy.testing.assert_array_equal(drawn(tile(leaf(), position=(-16, 32))), drawn(tile(leaf())))


def test_tiles_are_turned_together_about_their_position(needs_device):
    def corners(**options):
        """Where one tile is red, lime and blue: the corner and the size of each, whole pixels alone."""
        pixels, found = drawn(tile(leaf(), repeat="no-repeat", angle="90deg", **options)), []
        for color in (RED, LIME, BLUE):
            rows, columns = numpy.nonzero((abs(pixels - color) <= 1).all(axis=2))
            found.append((columns.min(), rows.min(), columns.max() + 1 - columns.min(), rows.max() + 1 - rows.min()))
        return found

    # A quarter turn clockwise takes red at the top left to the top right, about the corner it was laid from.
    assert corners(position=(40, 10)) == [(32, 10, 8, 8), (32, 18, 8, 8), (24, 10, 8, 16)]
    # Placed at the center it is turned about its middle, and at the right about its right edge.
    assert corners(position="center") == [(35, 12, 8, 8), (35, 20, 8, 8), (27, 12, 8, 16)]
    # At any other angle the tiles are what the pen draws when it is turned.
    turned, by_hand = drawn(tile(leaf(), position=(20, 8), angle="30deg")), Graphics(WIDTH, HEIGHT)
    by_hand.translate(20, 8)
    by_hand.rotate(numpy.pi / 6)
    by_hand.image(tile(leaf()), -160, -160, 320, 320)
    assert abs(turned - drawn(by_hand)).mean() < 4
    assert (turned[..., 3] == 255).all()


def test_a_drawing_shown_larger_is_drawn_larger_and_an_image_shown_smaller_is_its_mean(needs_device):
    large = drawn(tile(leaf(), size=32))
    assert tuple(large[3, 15]) == RED and tuple(large[3, 16]) == LIME
    # Lines a pixel wide, sixteen to each pixel shown, are one grey.
    lines = sigil.Image.from_rgba8(64, 64, bytes([0, 0, 0, 255, 255, 255, 255, 255] * (32 * 64)))
    assert abs(drawn(tile(lines, size=4))[..., 0] - 127.5).max() <= 2
    # A tile that ends inside a pixel leaves no line where it meets the next.
    whole = Graphics(16, 16)
    whole.no_stroke()
    whole.fill("#ffffff")
    whole.rect(0, 0, 16, 16)
    for size in (13.3, 16.6):
        assert drawn(tile(whole, size=size)).min() == 255


def test_a_tile_looks_the_same_at_any_scale_and_against_the_box_it_fills(needs_device):
    paint = tile(leaf(), repeat="space", size=12, position="center")
    fine, coarse = drawn(paint, 2.0), drawn(paint)
    halved = (fine[::2, ::2] + fine[1::2, ::2] + fine[::2, 1::2] + fine[1::2, 1::2]) / 4
    assert abs(halved - coarse).mean() < 3
    tree = Tree(WIDTH, HEIGHT)
    tree.render(box(width=40, height=40, margin=(0, 0, 0, 20),
                    background=lambda width, height: tile(leaf(), repeat="space", area=(width, height))))
    row = drawn(tree)[3]
    assert starts(row) == [20, 44] and row[60:, 3].max() == 0


def test_what_is_repeated_may_be_a_drawing_an_image_or_a_composition(needs_device):
    dot = sigil.Image.from_rgba8(2, 1, bytes([255, 0, 0, 255, 0, 255, 0, 128]))
    assert [tuple(pixel) for pixel in drawn(tile(dot))[5, :4]] == [RED, (0, 255, 0, 128)] * 2
    ramp = shader("fn shade(uv: vec2<f32>) -> vec4<f32> { return vec4<f32>(uv, 0.0, 1.0); }")
    row = drawn(tile(ramp, size=(10, 10)))[0, :, 0]
    assert (numpy.diff(row[:10]) > 0).all() and (row[:10] == row[10:20]).all()


def test_a_tile_whose_numbers_move_is_one_program_and_one_texture(needs_device):
    drawing = leaf()
    first, second = tile(drawing, position=(1, 0)), tile(drawing, position=(2, 0), repeat="reflect")
    assert first.wgsl is second.wgsl and first.inputs[0] is second.inputs[0]
    assert tile(drawing) == tile(drawing)
    lowered = [Painter().composition(tile(leaf(), position=(place, 0))) for place in (1, 2)]
    assert _signature(lowered[0]) == _signature(lowered[1])

    @sigil.sketch(size=(WIDTH, HEIGHT))
    class Scrolling:
        def draw(self):
            canvas = self.context.canvas
            canvas.fill(tile(drawing, position=(self.context.clock.time * 10, 0)))
            canvas.rect(0, 0, WIDTH, HEIGHT)
            return stack(canvas)

    session = sigil.Session(Scrolling, start=True)
    named = [sorted(session.run_to(time).surfaces) for time in (0.1, 0.2, 0.3)]
    assert named[0] == named[1] == named[2]


def test_a_region_is_the_pixels_of_a_rectangle_of_an_image():
    pixels = numpy.random.default_rng(1).integers(0, 256, (6, 9, 4), dtype=numpy.uint8)
    sheet = sigil.Image.from_rgba8(9, 6, pixels.tobytes())
    part = region(sheet, 2, 1, 4, 3)
    assert (part.width, part.height) == (4, 3) and part.rgba8() == pixels[1:4, 2:6].tobytes()
    # Asked for in every frame it is one image, which the device is given once.
    assert region(sheet, 2, 1, 4, 3) is part and region(sheet, 2, 1, 4, 2) is not part
    canvas = Graphics(40, 30)
    canvas.image(region(sheet, 0, 0, 1, 1), 0, 0, 40, 30)
    shown = sigil.render_cpu(canvas.finish(), 40, 30)
    assert shown.pixel(1, 1) == shown.pixel(39, 29)


def test_a_sheet_of_frames_is_played_by_the_number_of_the_frame_row_by_row_and_round_again():
    # Six frames of 2 by 2 pixels, each a grey of its own.
    greys = [[0, 1, 2], [3, 4, 5]]
    rows = [[grey * 40 for grey in row for _ in range(2)] for row in greys for _ in range(2)]
    pixels = bytes(level for row in rows for grey in row for level in (grey, grey, grey, 255))
    sheet = sigil.Image.from_rgba8(6, 4, pixels)

    def played(index):
        return frame(sheet, index, columns=3, rows=2).pixel(1, 1)[0] // 40

    assert [played(index) for index in (0, 1, 3, 5, 6, 2.9, -1)] == [0, 1, 3, 5, 0, 2, 5]
    assert frame(sheet, 4, columns=3, rows=2) is frame(sheet, 10.5, columns=3, rows=2)
    assert (frame(sheet, 0).width, frame(sheet, 0).height) == (6, 4)


def test_the_parts_of_images_no_longer_shown_are_let_go(monkeypatch):
    # An image held here holds its whole picture, so a stream of them is kept to so many bytes.
    monkeypatch.setattr(sheets, "KEPT", 5 * 4 * 16)
    sheets._sheets.clear()
    for _ in range(20):
        region(sigil.Image.from_rgba8(4, 4, bytes(64)), 0, 0, 2, 2)
    assert len(sheets._sheets) == 5
    # One too large to keep beside others is still cut once for as long as it is the one that is cut.
    large = sigil.Image.from_rgba8(64, 64, bytes(4 * 64 * 64))
    assert region(large, 0, 0, 2, 2) is region(large, 0, 0, 2, 2)
    assert len(sheets._sheets) == 1
    monkeypatch.setattr(sheets, "PARTS", 3)
    for x in range(9):
        region(large, x, 0, 2, 2)
    assert len(sheets._sheets[id(large)][1]) == 3


def test_a_tile_or_a_region_that_cannot_be_is_refused_by_name():
    sheet = sigil.Image.from_rgba8(2, 2, bytes(16))
    cases = [
        (lambda: tile(sheet, repeat="twice"), ValueError, "'twice' is not how a tile repeats"),
        (lambda: tile(sheet, repeat=("repeat", "repeat-x")), ValueError, "is not how a tile repeats"),
        (lambda: tile(sheet, size=0), ValueError, "'size' is more than 0"),
        (lambda: tile(sheet, size="large"), ValueError, "'size'"),
        (lambda: tile(sheet, position=4), TypeError, "'position' takes two parts"),
        (lambda: tile(sheet, position="middle"), ValueError, "'middle' is not a length for 'position'"),
        (lambda: tile(fills.stripes("red", "blue"), size=8), ValueError, "both sides of its size in units"),
        (lambda: tile(sheet, area=(0, 4)), ValueError, "the area tiles are laid in has a width and a height"),
        (lambda: tile(sheet, angle="up"), ValueError, "'up' is not an angle for 'angle'"),
        (lambda: tile("leaf"), TypeError, "a drawing, an image or a composition, not 'leaf'"),
        (lambda: region(sheet, 1, 0, 2, 2), ValueError, "not inside an image of 2 by 2 pixels"),
        (lambda: region(sheet, 0, 0, 1.5, 1), ValueError, "a rectangle of whole pixels"),
    ]
    for made, kind, words in cases:
        with pytest.raises(kind, match=words):
            made()
