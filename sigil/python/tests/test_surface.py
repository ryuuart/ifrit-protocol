from dataclasses import replace

import numpy
import pytest

import sigil
from sigil import Graphics, fills, masks, surface
from sigil.compositor import _signature, stack
from sigil.painter import Painter, sources
from sigil.world import World, camera, directional_light, lumens, material, plane, point_light, scene, texture

SIZE = 64


def square(color="#c04020", ground=None):
    """A square in the middle of a graphics, 32 of its 64 units across."""
    drawing = Graphics(SIZE, SIZE)
    if ground is not None:
        drawing.clear(ground)
    drawing.no_stroke()
    drawing.fill(color)
    drawing.rect(16, 16, 32, 32)
    return drawing


def drawn(node, scale=1.0):
    """The pixels of a map made at the size here."""
    painter = Painter()
    composed = painter.composition(node)
    image = sigil.device().render(composed._native(), sources(painter.surfaces, scale), SIZE, SIZE, scale).image()
    return numpy.frombuffer(image.rgba8(), dtype=numpy.uint8).reshape(image.height, image.width, 4).astype(float)


def lit(thing, direction):
    """How light a plane two units across is, by row and column, under one sun."""
    world = World(SIZE, SIZE)
    world.render(scene(thing, directional_light(direction, intensity=1500), camera(orthographic=2.0),
                       ambient_intensity=0.0, background="#000000", tonemap="none"))
    return numpy.frombuffer(world.image().rgba8(), dtype=numpy.uint8).reshape(SIZE, SIZE, 4)[..., 0].astype(float)


def test_a_mask_is_the_amounts_a_drawing_stands_for(needs_device):
    def amounts(drawing, **options):
        pixels = drawn(surface.amount(drawing, **options))
        assert (pixels[..., 3] == 255).all() and (pixels[..., 0] == pixels[..., 2]).all()
        return pixels[32, 32, 0], pixels[4, 4, 0]

    assert amounts(square("#000000")) == (255, 0)
    assert amounts(square("#ff000080")) == (128, 0)
    assert amounts(square(), outside=0.8, inside=0.2) == (51, 204)
    assert amounts(square("#ffffff"), mode="luminance") == (255, 0)
    assert amounts(square("#00ff00", ground="#0000ff"), mode="luminance") == (182, 18)
    with pytest.raises(ValueError, match="use alpha or luminance"):
        surface.amount(square(), mode="red")


def test_an_edge_becomes_a_slope_whose_deviations_either_side_are_its_shoulder(needs_device):
    def slope(shoulder):
        """How far it is from a sixth of the way up the edge to a sixth from the top: two deviations of a Gaussian."""
        across = drawn(surface.height(square(), shoulder=shoulder), 4.0)[128, :128, 0] / 255
        return ((across > 0.159) & (across < 0.841)).sum() / 4

    assert slope(0) == 0
    assert [slope(shoulder) for shoulder in (3, 6, 10)] == pytest.approx([3, 6, 10], abs=0.6)


def test_a_normal_map_leans_away_from_what_is_raised_and_is_the_same_at_any_scale(needs_device):
    heights = surface.height(square(), shoulder=8)
    faces = drawn(surface.normal(heights, depth=4))
    assert abs(faces[32, 32] - (128, 128, 255, 255)).max() <= 1
    left, right, above, below = faces[32, 16], faces[32, 47], faces[16, 32], faces[47, 32]
    assert left[0] < 90 and right[0] > 165                      # red to the right of the drawing
    assert above[1] > 165 and below[1] < 90                     # green toward its top
    assert (drawn(surface.normal(heights, depth=-4))[32, 16, 0] > 165)
    fine = drawn(surface.normal(heights, depth=4), 2.0)
    halved = (fine[::2, ::2] + fine[1::2, ::2] + fine[::2, 1::2] + fine[1::2, 1::2]) / 4.0
    assert abs(halved - faces).mean() < 1.0


def test_a_relief_wears_its_drawing_and_stands_out_under_light_or_sinks(needs_device):
    raised = plane(2, 2, material=replace(surface.relief(square("#ffffff"), depth=6, shoulder=8), roughness=1.0))
    from_left, from_above = lit(raised, (1, 0, -1)), lit(raised, (0, -1, -1))
    assert from_left[32, 16] > from_left[32, 47] + 40
    assert from_above[16, 32] > from_above[47, 32] + 40
    sunk = plane(2, 2, material=replace(surface.relief(square("#ffffff"), depth=-6, shoulder=8), roughness=1.0))
    assert lit(sunk, (1, 0, -1))[32, 47] > lit(sunk, (1, 0, -1))[32, 16] + 40
    # The drawing keeps its colours, over a ground of its own.
    shown = World(SIZE, SIZE)
    unlit = replace(surface.relief(square("#ff0000"), background="#0000ff"), unlit=True)
    shown.render(scene(plane(2, 2, material=unlit), camera(orthographic=2.0), tonemap="none"))
    image = shown.image()
    assert image.pixel(32, 32) == (255, 0, 0, 255) and image.pixel(4, 4) == (0, 0, 255, 255)


def test_a_relief_is_the_materials_own_and_a_variant_may_say_any_part_of_it(needs_device):
    def seen(made):
        return lit(plane(2, 2, material=made), (1, 0, -1))

    def relief(**options):
        return surface.relief(square("#ffffff"), **options)

    same = {
        "relief_depth": (seen(replace(relief(), relief_depth=8)), seen(relief(depth=8))),
        "relief_shoulder": (seen(replace(relief(), relief_shoulder=9)), seen(relief(shoulder=9))),
    }
    for name, (varied, said) in same.items():
        numpy.testing.assert_array_equal(varied, said, name)
    assert abs(same["relief_depth"][0] - seen(relief())).max() > 5
    # It is the relief that a normal map made of the same heights states.
    heights = surface.normal(surface.height(square("#ffffff"), shoulder=9), depth=4)
    by_hand = seen(material(color_texture=relief().color_texture, normal_texture=heights))
    assert abs(by_hand - same["relief_shoulder"][1]).max() <= 2


def test_a_drawing_is_painted_once_for_every_map_made_from_it():
    title = square()
    worn = plane(2, 2, material=replace(
        surface.relief(texture(title, density=2)), metallic=1, metallic_texture=surface.amount(title),
        roughness=1, roughness_texture=surface.amount(title, outside=0.9, inside=0.3)))
    painter = Painter()
    scene(worn)._staged(painter)
    painted = [name for name, made in painter.surfaces.items() if isinstance(made, sigil.Picture)]
    assert painted == ["graphics"]
    assert (worn.material.relief.width, worn.material.relief.density) == (64.0, 2.0)


def test_a_map_takes_its_size_from_its_makers_and_a_fill_is_given_one():
    small, large = Graphics(20, 90), Graphics(64, 32)
    worn = texture(stack(small, surface.amount(large)))
    assert (worn.width, worn.height, worn.describe()) == (64.0, 90.0, "composition 64 by 90")
    noise = surface.normal(fills.turbulence("black", "white"), depth=3)
    with pytest.raises(TypeError, match="has no size of its own"):
        texture(noise)
    assert material(normal_texture=texture(noise, 40, 30)).describe().endswith("facing as composition 40 by 30 says")
    with pytest.raises(ValueError, match="give one of the two"):
        material(relief=small, normal_texture=surface.normal(small))


def test_a_number_beside_a_map_is_what_its_white_stands_for():
    metal = surface.amount(square())
    plated = material(metallic_texture=metal, roughness_texture=metal, roughness=0.4)
    assert (plated.metallic, plated.roughness) == (1.0, 0.4)
    raised = surface.relief(square())
    assert raised.metallic == 0.0 and replace(raised, metallic_texture=metal).metallic == 1.0
    assert replace(raised, metallic=0.5, metallic_texture=metal).metallic == 0.5


def test_a_map_whose_numbers_move_is_the_same_composition():
    title = square()
    first, second = (surface.normal(surface.height(title, shoulder=number), depth=number) for number in (2, 9))
    assert _signature(Painter().composition(first)) == _signature(Painter().composition(second))


def test_what_is_a_mask_and_what_is_a_map_have_names_of_their_own():
    assert set(masks.__all__) & set(surface.__all__) == set()


def test_a_brushed_map_runs_along_what_is_drawn_and_only_there(needs_device):
    def ways(draw, **options):
        drawing = Graphics(SIZE, SIZE)
        drawing.no_fill()
        drawing.stroke("#000000")
        drawing.stroke_width(8)
        draw(drawing)
        pixels = drawn(surface.brushed(drawing, **options))
        turned = numpy.degrees(numpy.arctan2(pixels[..., 1] - 127.5, pixels[..., 0] - 127.5)) % 180
        return turned, pixels[..., 2]

    def is_turned(got, wanted):
        """Whether a way runs as another does: one and its opposite are the same."""
        return abs((got - wanted + 90) % 180 - 90) < 6

    # A line that climbs to the right, along its middle and beside it.
    turned, strength = ways(lambda pen: pen.line(8, 56, 56, 8), shoulder=6)
    for x, y in ((32, 32), (30, 30), (34, 34), (24, 40)):
        assert is_turned(turned[y, x], 45) and strength[y, x] > 230
    assert strength[8, 8] == strength[56, 56] == 0
    # A ring is followed round.
    turned, strength = ways(lambda pen: pen.circle(32, 32, 20), shoulder=6)
    for degrees in range(0, 360, 30):
        x, y = 32 + 20 * numpy.cos(numpy.radians(degrees)), 32 - 20 * numpy.sin(numpy.radians(degrees))
        assert is_turned(turned[int(y), int(x)], degrees + 90) and strength[int(y), int(x)] > 230
    # Where no outline is near, the way runs across the drawing.
    turned, strength = ways(lambda pen: pen.circle(32, 32, 20), shoulder=2)
    assert is_turned(turned[32, 32], 0) and strength[32, 32] == 0


def test_a_disc_is_brushed_round_to_its_middle_by_a_shoulder_as_wide_as_it_is(needs_device):
    disc = Graphics(SIZE, SIZE)
    disc.no_stroke()
    disc.circle(32, 32, 30)
    pixels = drawn(surface.brushed(disc, shoulder=30))
    down, across = numpy.mgrid[:SIZE, :SIZE] + 0.5 - 32
    out, around = numpy.hypot(across, down), numpy.degrees(numpy.arctan2(-down, across))
    turned = numpy.degrees(numpy.arctan2(pixels[..., 1] - 127.5, pixels[..., 0] - 127.5))
    apart = abs((turned - around) % 180 - 90)
    assert apart[(out > 3) & (out < 28)].max() < 10


def test_a_disc_brushed_round_has_no_specks_in_its_middle_and_no_line_down_it_however_coarsely_it_is_drawn(needs_device):
    wide, half = 960, 480
    for size in (64, 160):
        disc = Graphics(size, size)
        disc.no_stroke()
        disc.circle(size / 2, size / 2, size * 0.48)
        metal = material("#cccccc", metallic=1, roughness=0.3, anisotropy=0.9,
                         anisotropy_texture=surface.brushed(disc, shoulder=size * 0.48))
        shown = World(wide, wide)
        shown.render(scene(plane(2, 2, material=metal), point_light((0.25, 0.9, 2), radius=0.05, intensity=lumens(3000, 2.2)),
                           camera((0, 0, 4), fov=0.56)))
        seen = numpy.frombuffer(shown.image().rgba8(), numpy.uint8).reshape(wide, wide, 4)[..., 0].astype(int)
        middle = seen[half - 16:half + 16, half - 16:half + 16]
        assert max(abs(numpy.diff(middle, axis=axis)).max() for axis in (0, 1)) < 12, size
        # From near the top of the disc to near its bottom, what is on the line down it against what is on either side.
        for down in [*range(100, half - 60), *range(half + 60, wide - 100)]:
            beside = max(seen[down, half - 24], seen[down, half + 24])
            assert seen[down, half - 3:half + 3].max() < beside + 6, (size, down)


def test_metal_brushed_round_a_ring_shines_across_it_and_not_along(needs_device):
    ring = Graphics(256, 256)
    ring.no_fill()
    ring.stroke("#ffffff")
    ring.stroke_width(50)
    ring.circle(128, 128, 70)

    def round_it(**look):
        """How light the ring is at the right of its middle and above it, under a light before its middle."""
        seen = lit(plane(2, 2, material=material("#888888", metallic=1, roughness=0.3, **look)), (0, 0, -1))
        return seen[32, 48], seen[16, 32], seen

    _, _, plain = round_it()
    right, above, brushed = round_it(anisotropy=0.8, anisotropy_texture=surface.brushed(ring, shoulder=25))
    assert right == pytest.approx(above, abs=6)
    assert abs(brushed - plain).max() > 10
