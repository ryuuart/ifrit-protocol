import numpy
import pytest

import sigil
from sigil import Graphics, fills, shapes
from sigil.compositor import _signature, stack
from sigil.painter import Painter, sources

WIDTH, HEIGHT = 96, 64
STAR = shapes.star(radius=24, x=48, y=32)

#: Every fill, with more than one of its options said.
EVERY = {
    "stripes": lambda: fills.stripes("gold", ("navy", 20), size=7, angle="30deg", softness=3),
    "rings": lambda: fills.rings("gold", "navy", x=48, y=32),
    "rays": lambda: fills.rays("gold", ("navy", 2), count=9, start="10deg", x=48, y=32),
    "checker": lambda: fills.checker("gold", "transparent", angle="20deg"),
    "dots": lambda: fills.dots("gold", "white", "tomato", background="navy", radius=(2, 5), jitter=1, seed=3),
    "turbulence": lambda: fills.turbulence(base_frequency=(0.02, 0.05), num_octaves=2, seed=3),
    "turbulence in colours": lambda: fills.turbulence("navy", ("gold", 0.6), "white", type="fractalNoise", angle=1),
    "grain": lambda: fills.grain("teal", size=(9, 6), angle="30deg", amount=0.2),
    "grain over a fill": lambda: fills.grain(fills.stripes("gold", "navy"), size=6),
    "distance": lambda: fills.distance(STAR, ("navy", -4), ("gold", -4), ("gold", 0), ("transparent", 12)),
}


def drawn(fill, scale=1.0):
    """The pixels of a fill made at the size here: rows of red, green, blue and alpha, not premultiplied."""
    painter = Painter()
    composed = painter.composition(fill)
    image = sigil.device().render(composed._native(), sources(painter.surfaces, scale), WIDTH, HEIGHT,
                                  scale).image()
    pixels = numpy.frombuffer(image.rgba8(), dtype=numpy.uint8)
    return pixels.reshape(image.height, image.width, 4).astype(float)


def premultiplied(pixels):
    return numpy.concatenate([pixels[..., :3] * pixels[..., 3:] / 255.0, pixels[..., 3:]], axis=-1)


def test_a_fill_looks_the_same_at_any_scale(needs_device):
    apart = {}
    for name, made in EVERY.items():
        fine = premultiplied(drawn(made(), 2.0))
        halved = (fine[::2, ::2] + fine[1::2, ::2] + fine[::2, 1::2] + fine[1::2, 1::2]) / 4.0
        apart[name] = abs(halved - premultiplied(drawn(made()))).mean()
        assert fine.std() > 5.0, name
    assert {name: difference for name, difference in apart.items() if difference > 2.0} == {}


def test_a_fill_whose_numbers_move_is_one_program_and_the_same_composition():
    for name, made in EVERY.items():
        assert made() == made(), name
        assert made().wgsl is made().wgsl, name
    assert _signature(fills.stripes("gold", "navy",
                                    x=1)) == _signature(fills.stripes("red", "#123", size=3, softness=2))
    assert (_signature(fills.turbulence("red", "blue", evolution=0.1, num_octaves=2))
            == _signature(fills.turbulence("red", "blue", evolution=0.7, num_octaves=5, seed=2)))
    # The path a distance is measured from may be built again too, and is read by the device once.
    again = [fills.distance(shapes.star(radius=24), ("red", 0), ("blue", place)) for place in (4, 9)]
    assert again[0].inputs[0] is again[1].inputs[0]


def test_runs_of_colour_repeat_at_the_widths_they_are_given(needs_device):
    gold, navy = (255, 215, 0, 255), (0, 0, 128, 255)
    down = drawn(fills.stripes(("gold", 3), ("navy", 5)))
    assert [tuple(row) for row in down[:9, 40]] == [gold] * 3 + [navy] * 5 + [gold]
    across = drawn(fills.stripes(("gold", 3), ("navy", 5), angle="90deg", x=2))
    assert [tuple(pixel) for pixel in across[20, :9]] == [navy] * 2 + [gold] * 3 + [navy] * 4
    # An edge inside a pixel is shared between the two, and runs finer than a pixel are their mean.
    assert tuple(drawn(fills.stripes(("white", 0.25), ("black", 7.75)))[0, 0]) == (64, 64, 64, 255)
    fine = drawn(fills.stripes(("white", 0.03), ("black", 0.09)))
    assert abs(fine[..., 0] - 63.75).max() <= 6
    # Rings run out from their centre and rays round it, clockwise from straight up.
    rings = drawn(fills.rings("gold", "navy", size=8, x=48, y=32))
    assert [tuple(rings[32, x]) for x in (50, 59, 67, 36)] == [gold, navy, gold, navy]
    rays = drawn(fills.rays("gold", "navy", count=2, x=48, y=32))
    assert [tuple(rays[y, x]) for x, y in ((60, 12), (60, 52), (36, 52), (36, 12))] == [gold, navy, gold, navy]
    squares = drawn(fills.checker("gold", "navy", size=8))
    assert [tuple(squares[y, x]) for x, y in ((4, 4), (12, 4), (4, 12), (12, 12))] == [gold, navy, navy, gold]


def test_a_colour_that_is_see_through_shows_what_it_is_laid_over(needs_device):
    lines = fills.stripes(("#ffffff80", 1), ("transparent", 7))
    grid = drawn(stack(fills.stripes("#000000"), lines, fills.stripes(("#ffffff80", 1), ("transparent", 7),
                                                                      angle="90deg")))
    assert [grid[y, x, 0] for x, y in ((4, 4), (4, 0), (0, 4))] == [0, 128, 128]
    assert abs(grid[0, 0, 0] - 191) <= 1
    assert tuple(drawn(lines)[0, 0]) == (255, 255, 255, 128)
    assert drawn(fills.grain("transparent"))[..., 3].max() == 0


def test_dots_keep_to_their_lattice_or_stray_from_it_by_chance(needs_device):
    grid = drawn(fills.dots("white", background="black", spacing=16, radius=4))[..., 0]
    assert grid[8, 8] == 255 and grid[0, 0] == 0
    numpy.testing.assert_array_equal(grid[:16, :16], grid[16:32, 32:48])
    strayed = drawn(fills.dots("white", background="black", spacing=16, radius=4, jitter=1, seed=1))[..., 0]
    assert abs(strayed.mean() - grid.mean()) < 12
    assert (strayed != grid).any()
    again = drawn(fills.dots("white", background="black", spacing=16, radius=4, jitter=1, seed=2))[..., 0]
    assert (strayed != again).any()
    # A dot too large for its own square is whole in the squares beside it.
    touching = drawn(fills.dots("white", background="black", spacing=16, radius=10))[..., 0]
    assert touching[8, 16] == 255 and touching[16, 16] == 0


def test_turbulence_is_the_noise_of_its_seed_and_comes_round_with_its_evolution(needs_device):
    def grey(**options):
        return drawn(fills.turbulence("black", "white", base_frequency=0.05, num_octaves=3, **options))[..., 0]

    cloud, creases = grey(type="fractalNoise"), grey()
    assert 110 < cloud.mean() < 145 and creases.mean() < 100
    # Neighbours differ by little: it is noise, not chance.
    assert abs(numpy.diff(cloud, axis=0)).max() < 40
    assert (grey(seed=1) != creases).mean() > 0.9
    assert (grey(evolution=0.5) != creases).mean() > 0.9
    numpy.testing.assert_array_equal(grey(evolution=3), creases)
    # Laid from another point it is the same noise there.
    numpy.testing.assert_allclose(grey(x=10)[:, 10:], creases[:, :-10], atol=1)
    # Two colours at one place cut the noise in two.
    cut = drawn(fills.turbulence(("black", 0.5), ("white", 0.5), type="fractalNoise", base_frequency=0.05))[..., 0]
    assert ((cut == 0) | (cut == 255)).mean() > 0.85
    # With no colours it is four channels, each a noise of its own.
    channels = drawn(fills.turbulence(type="fractalNoise", base_frequency=0.05))
    assert 110 < channels[..., 3].mean() < 145
    assert abs(numpy.corrcoef(channels.reshape(-1, 4).T) - numpy.eye(4)).max() < 0.5


def test_noise_and_grain_are_drawn_out_along_a_line_at_an_angle(needs_device):
    def noise(**laid):
        return fills.turbulence("black", "white", base_frequency=(0.01, 0.2), type="fractalNoise", **laid)

    def grained(**laid):
        return fills.grain("gray", amount=0.4, size=(24, 1.5), **laid)

    for made in (noise, grained):
        level = drawn(made(y=HEIGHT))[..., 0]
        # It runs across, and with a quarter turn down: what lay along a row lies along a column.
        assert abs(numpy.diff(level, axis=1)).mean() * 4 < abs(numpy.diff(level, axis=0)).mean(), made
        upright = drawn(made(angle="90deg"))[..., 0]
        numpy.testing.assert_allclose(upright[:, :HEIGHT], level[::-1, :HEIGHT].T, atol=2)
    # A number for the grain's size is both of its sides.
    assert fills.grain("gray", size=3) == fills.grain("gray", size=(3, "3px"))
    for size in ((), (1, 2, 3)):
        with pytest.raises(TypeError, match="'size' takes a length"):
            fills.grain("gray", size=size)
    with pytest.raises(ValueError, match="'size' is more than 0"):
        fills.grain("gray", size=(4, 0))


def test_grain_lightens_and_darkens_its_ground_alike(needs_device):
    grained = drawn(fills.grain((0.4, 0.5, 0.6), amount=0.1, seed=2))
    away = grained[..., :3] - numpy.array([102, 127.5, 153])
    assert abs(away.mean()) < 1.5
    assert 20 < abs(away).max() <= 26.5
    # It is light: every channel moves together.
    assert abs(away - away.mean(axis=-1, keepdims=True)).max() <= 1


def test_distance_lays_colours_by_how_far_the_outline_is(needs_device):
    square = sigil.Path.rect(-20, -20, 40, 40)
    levels = drawn(fills.distance(square, ("black", -20), ("white", 20), x=48, y=32))[..., 0]
    assert levels[32, 48] < 6
    assert abs(levels[32, 68] - 129) <= 3                       # on the outline, half a pixel out
    assert abs(levels[32, 78] - 127.5 - 255 * 10.5 / 40) <= 2   # ten and a half units outside
    # A corner is as far away as it is, and not as its sides are.
    assert levels[2, 78] > levels[2, 60]
    contours = drawn(fills.distance(square, ("white", 0), ("white", 2), ("black", 2), ("black", 8), repeat=True,
                                    x=48, y=32))[..., 0]
    assert [contours[32, x] for x in (68, 71, 76, 79, 61, 63, 57)] == [255, 0, 255, 0, 255, 0, 0]
    # A hole is outside, and a path left open is a line with no inside.
    holed = sigil.Path.rect(-20, -20, 40, 40)
    holed.extend(sigil.Path.rect(-10, -10, 20, 20).reversed())
    cut = (("white", 0), ("black", 0))
    ring = drawn(fills.distance(holed, *cut, x=48, y=32))[..., 0]
    assert [ring[32, x] for x in (48, 63, 70)] == [0, 255, 0]
    corner = sigil.Path.from_svg("M -20 -20 H 20 V 20")
    assert drawn(fills.distance(corner, *cut, x=48, y=32))[..., 0].max() == 0
    # A curve is measured to where it runs.
    disc = drawn(fills.distance(shapes.circle(radius=20), ("black", -20), ("white", 0), x=48, y=32))[..., 0]
    rows, columns = numpy.mgrid[0:HEIGHT, 0:WIDTH] + 0.5
    expected = 255 * numpy.clip(numpy.hypot(columns - 48, rows - 32) / 20, 0, 1)
    inside = expected < 250
    assert abs(disc - expected)[inside & (expected > 15)].max() <= 2


def test_a_distance_is_measured_from_every_point_of_an_outline_however_many_there_are(needs_device):
    # A comb whose last tooth is past the points the widest image a device holds has room for in a row.
    comb = [(48 + 0.001 * (index % 2), 32) for index in range(20000)] + [(20, 32), (20, 12)]
    levels = drawn(fills.distance(sigil.Path.polygon(comb, closed=False), ("white", 0), ("white", 3), ("black", 3),
                                  ("black", 4)))[..., 0]
    assert [levels[y, x] for x, y in ((48, 32), (34, 33), (20, 14), (30, 14), (60, 32))] == [255, 255, 255, 0, 0]


def test_a_length_is_a_number_of_units_or_text_and_a_stops_place_a_share_or_a_percentage():
    same = [
        (fills.stripes("red", ("blue", "4px"), size="3pt", softness="2px", x="1px"),
         fills.stripes("red", ("blue", 4), size=4, softness=2, x=1)),
        (fills.rings("red", size="8px", y="6pt"), fills.rings("red", size=8, y=8)),
        (fills.checker("red", "blue", size="6px"), fills.checker("red", "blue", size=6)),
        (fills.dots("red", spacing="16px", radius=("1px", 2)), fills.dots("red", spacing=16, radius=(1, 2))),
        (fills.grain("red", size="2px"), fills.grain("red", size=2)),
        (fills.distance(STAR, ("red", "-3px"), ("blue", "3pt")), fills.distance(STAR, ("red", -3), ("blue", 4))),
        (fills.turbulence("red", ("gold", "60%"), "blue"), fills.turbulence("red", ("gold", 0.6), "blue")),
    ]
    assert [index for index, (one, other) in enumerate(same) if one != other] == []
    assert fills.dots("red", seed="stone") == fills.dots("red", seed="stone") != fills.dots("red", seed="sand")


def test_a_fill_paints_shapes_outlines_text_and_elements(needs_device, instrument):
    from sigil.elements import Tree, box

    def shape(canvas, paint):
        canvas.fill(paint)
        canvas.rect(10, 10, 60, 40)

    def outline(canvas, paint):
        canvas.no_fill()
        canvas.stroke(paint)
        canvas.stroke_width(12)
        canvas.rect(20, 14, 50, 36)

    def letters(canvas, paint):
        canvas.fill(paint)
        canvas.text("MMM", 4, 50, font_size=48, font_family=instrument)

    def shown(maker):
        return drawn(maker)[..., :3].reshape(-1, 3)

    paint = fills.stripes("#ff0000", "#0000ff", size=4, angle="90deg")
    for draw in (shape, outline, letters):
        canvas = Graphics(WIDTH, HEIGHT)
        canvas.no_stroke()
        draw(canvas, paint)
        pixels = shown(canvas)
        assert (pixels == (255, 0, 0)).all(axis=1).sum() > 100 and (pixels == (0, 0, 255)).all(axis=1).sum() > 100
    tree = Tree(WIDTH, HEIGHT)
    tree.render(box(width=40, height=40, background=paint))
    pixels = shown(tree)
    assert (pixels == (255, 0, 0)).all(axis=1).sum() == (pixels == (0, 0, 255)).all(axis=1).sum() == 800


def test_a_fill_that_cannot_be_drawn_is_refused_by_name():
    cases = [
        (lambda: fills.stripes(), "stripes takes at least one colour"),
        (lambda: fills.stripes(("red", -1), "blue"), "a run of stripes is 0 or more wide, not -1"),
        (lambda: fills.rings("red", size=0), "the runs of rings are more than 0 wide together"),
        (lambda: fills.rays("red", "blue", count=0), "'count' is at least 1, not 0"),
        (lambda: fills.checker("red", "blue", size=0), "'size' is more than 0"),
        (lambda: fills.dots(), "dots takes at least one colour"),
        (lambda: fills.dots("red", spacing=4, radius=5), "from 0 to its spacing, 4, not 5"),
        (lambda: fills.dots("red", jitter=2), "'jitter' is from 0 to 1, not 2"),
        (lambda: fills.turbulence("red"), "turbulence takes at least two colours"),
        (lambda: fills.turbulence(type="perlin"), "'perlin' is not a type of turbulence"),
        (lambda: fills.turbulence(num_octaves=0), "'num_octaves' is at least 1, not 0"),
        (lambda: fills.distance(STAR, "red", "blue"), "each colour with its place in units"),
        (lambda: fills.distance(STAR, ("red", 2), ("blue", 2), repeat=True), "its last place past its first"),
        (lambda: fills.distance(sigil.Path(), ("red", 0), ("blue", 2)), "the path is empty"),
        (lambda: fills.stripes("red", "blue", softness=-1), "'softness' takes a length, 0 or more"),
        (lambda: fills.turbulence(num_octaves=200), "'num_octaves' is at most 32"),
        (lambda: fills.turbulence("red", ("blue", "half")), "'half' is not where a stop stands"),
        (lambda: fills.frame(sigil.Image.from_rgba8(9, 9, bytes(324)), 0, columns=4), "4 columns and 1 rows do not"),
        (lambda: fills.stripes("red", "blue", angle="up"), "'up' is not an angle for 'angle'"),
    ]
    for made, words in cases:
        with pytest.raises(ValueError, match=words):
            made()


def test_a_tile_of_an_image_is_smooth_or_squares_of_its_own_colours(needs_device):
    image = sigil.Image.from_rgba8(2, 1, bytes([255, 0, 0, 255, 0, 0, 255, 255]))
    squares = drawn(fills.tile(image, size=(16, 8), image_rendering="pixelated"))
    assert [tuple(pixel) for pixel in squares[3, :24:8]] == [(255, 0, 0, 255), (0, 0, 255, 255), (255, 0, 0, 255)]
    assert len({tuple(pixel) for pixel in squares.reshape(-1, 4)}) == 2
    assert len({tuple(pixel) for pixel in drawn(fills.tile(image, size=(16, 8))).reshape(-1, 4)}) > 2
    with pytest.raises(ValueError, match="'crisp' is not an image_rendering"):
        fills.tile(image, image_rendering="crisp")
    with pytest.raises(TypeError, match="a tile takes an image_rendering for an image"):
        fills.tile(Graphics(4, 4), image_rendering="pixelated")


def test_an_image_laid_once_over_all_the_room_is_what_a_program_reads_of_it(needs_device):
    pixels = numpy.zeros((2, 4, 4), numpy.uint8)
    pixels[..., 3] = 255
    pixels[0, :, 0] = pixels[1, :, 2] = (0, 80, 160, 240)
    read = "fn shade(uv: vec2<f32>) -> vec4<f32> { return sample(input0, uv); }"
    whole = fills.tile(sigil.io.image(pixels), size=("100%", "100%"), repeat="no-repeat", image_rendering="pixelated")
    shown = drawn(sigil.compositor.shader(read, whole))
    # As wide and as high as the fill is made, whatever the image's own shape, each pixel of it a rectangle.
    assert [tuple(shown[y, x, [0, 2]]) for y in (2, 30, 34, 61) for x in (2, 93)] == [(0, 0), (240, 0)] * 2 + [(0, 0), (0, 240)] * 2


def test_a_scale_enlarges_every_length_of_a_fill():
    for scaled, meant in (
        (fills.stripes("red", ("blue", 4), size=6, softness=2, angle="30deg", scale=1.5, x=3),
         fills.stripes("red", ("blue", 6), size=9, softness=3, angle="30deg", x=3)),
        (fills.rings("red", ("blue", 4), softness=1, scale=0.5, y=3),
         fills.rings(("red", 4), ("blue", 2), softness=0.5, y=3)),
        (fills.dots("red", spacing=10, radius=(1, 3), softness=2, jitter=1, scale=2),
         fills.dots("red", spacing=20, radius=(2, 6), softness=4, jitter=1)),
    ):
        assert scaled == meant
    scaled = fills.distance(STAR, ("red", -2), ("blue", 4), scale=1.5, x=48, y=32)
    assert dict(scaled.uniforms)["place1"] == 6
    for wrong in (0, -1):
        with pytest.raises(ValueError, match=f"'scale' is more than 0, not {wrong}"):
            fills.stripes("red", "blue", scale=wrong)


def test_a_distance_enlarged_is_that_from_the_larger_path(needs_device):
    star, larger = (shapes.star(5, radius=size) for size in (16, 24))
    scaled = drawn(fills.distance(star, ("black", -8), ("white", 8), scale=1.5, x=48, y=32))
    meant = drawn(fills.distance(larger, ("black", -12), ("white", 12), x=48, y=32))
    assert abs(scaled - meant).max() <= 2
