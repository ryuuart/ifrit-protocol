"""A path painted by a tip put down many times along it."""

import math
from dataclasses import replace

import numpy as np
import pytest

from sigil import Graphics, Image, Path, brush, render_cpu
from sigil.brush import Brush, Drive

STOCK = ["pencil", "ink", "nib", "marker", "charcoal", "pastel", "crayon", "dry_brush", "watercolor", "spray"]

LINE = Path.line(40, 50, 160, 50)


def painted(path=LINE, tool=brush.charcoal, **said) -> np.ndarray:
    """What a stroke covers of a clear surface, by row and column."""
    graphics = Graphics(200, 100)
    brush.paint(graphics, path, tool, **said)
    return covered(graphics)


def covered(graphics: Graphics) -> np.ndarray:
    drawn = render_cpu(graphics.finish(), graphics.width, graphics.height)
    return np.frombuffer(drawn.rgba8(), np.uint8).reshape(drawn.height, drawn.width, 4)


@pytest.mark.parametrize("name", STOCK)
def test_a_stock_brush_draws_along_its_path_and_no_further_than_it_reaches(name):
    tool = getattr(brush, name)
    alpha = painted(tool=tool)[..., 3]
    rows, columns = np.nonzero(alpha)
    laid = brush.dabs(LINE, tool)
    # A dab turned to its corner reaches past half its side.
    reach = np.hypot(*laid.scale.max(axis=0)) / 2 + 1
    (left, top), (right, bottom) = laid.position.min(axis=0) - reach, laid.position.max(axis=0) + reach
    assert left <= columns.min() and columns.max() <= right and top <= rows.min() and rows.max() <= bottom
    # The brush reaches both ends of the line and stands about it.
    assert columns.min() < 50 and columns.max() > 150
    assert abs(rows.mean() - 49.5) < 1.5
    assert alpha.any(axis=0)[45:155].mean() > 0.9


def test_the_same_seed_gives_the_same_pixels_and_another_gives_others():
    assert (painted(seed=3) == painted(seed=3)).all()
    assert (painted(seed="leaf") == painted(seed="leaf")).all()
    assert (painted(seed=3) != painted(seed=4)).any()
    assert (painted(seed="leaf") != painted(seed="stone")).any()


def test_a_stroke_is_one_operation_however_many_dabs_it_has():
    graphics = Graphics(2000, 100)
    path = Path.line(0, 50, 2000, 50)
    brush.paint(graphics, path, brush.charcoal)
    assert len(brush.dabs(path, brush.charcoal).position) > 5000
    assert len(graphics.finish()) == 1


def test_a_part_of_a_stroke_is_what_the_whole_has_there():
    whole = brush.dabs(LINE, brush.charcoal)
    first, rest = brush.dabs(LINE, brush.charcoal, end=0.3), brush.dabs(LINE, brush.charcoal, start=0.3)
    for all_of_it, one, other in zip(whole, first, rest):
        assert (np.concatenate([one, other]) == all_of_it).all()
    assert not painted(end=-1).any()


def test_a_stroke_takes_the_pens_colour_and_placement_and_leaves_the_pen_as_it_was():
    solid = Brush(size=10)
    graphics = Graphics(200, 100)
    graphics.stroke("red")
    graphics.fill("lime")
    graphics.translate(0, 20)
    brush.paint(graphics, LINE, solid)
    graphics.rect(0, 0, 10, 10)
    drawn = covered(graphics)
    assert drawn[70, 100].tolist() == [255, 0, 0, 255] and not drawn[50, 100].any()
    assert drawn[25, 5].tolist() == [0, 255, 0, 255]

    assert painted(tool=solid, color="blue")[50, 100].tolist() == [0, 0, 255, 255]
    graphics.no_stroke()
    with pytest.raises(ValueError, match="give paint\\(\\) a color"):
        brush.paint(graphics, LINE, solid)


def test_a_strokes_opacity_is_the_same_however_its_dabs_overlap():
    faded = Brush(size=20, opacity=0.5)
    assert painted(tool=faded)[50, 60:140, 3].tolist() == [128] * 80
    assert painted(tool=Brush(size=20), color=(0, 0, 0, 0.5))[50, 60:140, 3].tolist() == [128] * 80
    # What a dab covers does build up.
    assert painted(tool=Brush(size=20, flow=0.2))[50, 100, 3] > 200


def test_a_tip_is_a_disc_a_path_an_image_or_a_graphics_as_large_as_the_dab():
    def once(**settings):
        alpha = painted(Path.from_svg("M100 50L100 50"), Brush(size=40, **settings), color="red")
        rows, columns = np.nonzero(alpha[..., 3])
        return alpha, (columns.min(), rows.min(), columns.max() + 1, rows.max() + 1)

    assert once()[1] == (80, 30, 120, 70)
    assert once(tip=Path.rect(500, 500, 2, 1))[1] == (80, 40, 120, 60)
    white = Image.from_rgba8(2, 1, bytes([255] * 8))
    pixels, bounds = once(tip=white)
    assert bounds == (80, 40, 120, 60) and pixels[50, 100].tolist() == [255, 0, 0, 255]

    mark = Graphics(10, 20)
    mark.no_stroke()
    mark.fill("white")
    mark.rect(0, 0, 10, 10)
    pixels, bounds = once(tip=mark)
    assert bounds == (90, 30, 110, 50) and pixels[40, 100].tolist() == [255, 0, 0, 255]

    # A soft disc fades from where its hardness ends.
    soft, _ = once(hardness=0.5)
    across = soft[50, 100:120, 3].astype(int)
    assert across[8] == 255 and (np.diff(across) <= 0).all() and 100 < across[14] < 155 and across[19] < 10


def test_a_brush_answers_what_the_hand_did():
    tool = Brush(size=20, spacing=0.05, size_by=Drive("pressure"))

    def widths(**said):
        alpha = painted(tool=tool, **said)[..., 3]
        return [int((alpha[:, x] > 127).sum()) for x in (50, 100, 150)]

    assert widths() == [20, 20, 20]
    assert widths(pressure=0.5) == [10, 10, 10]
    thin, wide, last = widths(pressure=np.array([0, 1, 0]))
    assert wide >= 19 and thin == last < 8
    assert widths(pressure=[0.2, 0.2, 1, 1], at=[0, 70, 80, 120]) == [4, 4, 20]


def test_a_speed_is_worked_out_from_the_time_of_each_place():
    tool = Brush(size=20, spacing="1px", size_by=Drive("speed", over=(0, 100)))
    widths = brush.dabs(LINE, tool, time=[0, 1, 5], at=[0, 60, 120]).scale[:, 0]
    # Sixty units in the first second and fifteen in each of the last four.
    assert np.allclose([widths[59], widths[-1]], [12, 3], atol=0.05)
    with pytest.raises(ValueError, match="'speed' or the 'time'"):
        painted(speed=2, time=[0, 1])
    with pytest.raises(ValueError, match="'time'"):
        painted(time=2)


def test_a_spacing_is_a_share_of_the_dab_or_text_in_units_and_a_drive_of_the_dab_moves_neither():
    def steps(tool):
        return np.diff(brush.dabs(LINE, tool, pressure=0.5).position[:, 0]).tolist()

    share = Brush(size=20, spacing=0.5, size_by=Drive("pressure"))
    assert steps(share) == [5] * 24
    assert steps(replace(share, spacing="10px")) == steps(replace(share, spacing="7.5pt")) == [10] * 12
    assert steps(replace(share, spacing="10px", spacing_by=Drive("pressure", (0, 4)))) == [20] * 6
    alone = Brush(size=20, spacing=0.5, dab_by=Drive("pressure"))
    assert steps(alone) == [10] * 12 and brush.dabs(LINE, alone, pressure=0.5).scale[0].tolist() == [10, 10]
    # The size a stroke is given moves a share and leaves the units.
    graphics = Graphics(200, 100)
    brush.paint(graphics, LINE, Brush(size=3, spacing="20px"), size=12)
    alpha = covered(graphics)[50, 34:166, 3]
    assert alpha[6] == 255 and alpha[16] == 0 and alpha[26] == 255


def test_several_dabs_at_a_place_scatter_over_the_area_of_a_round_and_stand_aside_as_told():
    can = Brush(size=25, spacing="3px", count=10, scatter=1, scatter_over="area", dab_by=Drive("speed", (0.2, 0.1)))
    laid = brush.dabs(LINE, can, speed=1)
    assert len(laid.position) == 41 * 10 and np.allclose(laid.scale, 2.5)
    reach = np.hypot(*(laid.position - np.column_stack([np.repeat(np.arange(40, 161, 3), 10), np.full(410, 50)])).T)
    assert reach.max() <= 25 and abs(np.mean(reach < 25 / 2 ** 0.5) - 0.5) < 0.07

    leaning = Brush(size=20, spacing="10px", offset=0.65, offset_by=Drive("tilt"))
    laid = brush.dabs(LINE, leaning, tilt=0.5, azimuth=math.pi / 2)
    assert np.allclose(laid.position[:, 1], 56.5) and np.allclose(laid.position[:, 0], np.arange(40, 161, 10))

    uneven = brush.dabs(LINE, Brush(spacing="10px", jitter=0.12)).position
    aside = uneven[:, 0] - np.arange(40, 161, 10)
    assert (uneven[:, 1] == 50).all() and 0.2 < np.abs(aside).max() <= 1.2


def test_a_paper_stands_still_under_the_stroke():
    # Opaque on its left half, clear on its right.
    tile = Image.from_rgba8(2, 1, bytes([0, 0, 0, 255, 0, 0, 0, 0]))
    drawn = painted(tool=Brush(size=20, paper=tile.pattern(image_rendering="pixelated")), color="red")
    assert drawn[50, 60:140:2, 3].tolist() == [255] * 40 and not drawn[50, 61:140:2].any()
    assert drawn[50, 60].tolist() == [255, 0, 0, 255]


def test_a_setting_that_cannot_serve_is_refused_by_name():
    for settings in [{"size": 0}, {"spacing": -1}, {"density": 2}, {"bristles": 0}, {"hardness": 3}, {"opacity": -1},
                     {"scatter": math.nan}, {"rotate": "45"}, {"bristles": 10**9}, {"flow": 1.5}, {"size_by": Drive("pressure", ())},
                     {"spacing": "0.2"}, {"spacing": "20%"}, {"spacing": "2em"}, {"spacing": "0px"}, {"spacing": "wide"},
                     {"count": 0}, {"jitter": -1}, {"offset": math.inf}, {"scatter_over": "disc"},
                     {"dab_by": Drive("pressure", ())}, {"spacing_by": Drive("pressure", ())}]:
        with pytest.raises(ValueError, match=f"'{next(iter(settings))}'"):
            Brush(**settings)
    for settings in [{"tip": "star"}, {"size_by": 3}, {"flow_by": [0.5]}, {"size": "wide"}, {"bristles": 2.5},
                     {"follow": "yes"}, {"count": 1.5}, {"spacing": None}, {"scatter_over": 1}, {"offset_by": 2}]:
        with pytest.raises(TypeError, match=f"'{next(iter(settings))}'"):
            Brush(**settings)
    with pytest.raises(ValueError, match="'force' is not an input"):
        Brush(size_by=Drive("force"))
    with pytest.raises(TypeError, match="'pressure'"):
        painted(pressure="hard")
    with pytest.raises(ValueError, match="'spacing'"):
        painted(tool=Brush(spacing=1e-9))


def test_a_brush_is_a_value():
    assert Brush(size=3) == Brush(size=3) != Brush(size=4)
    assert replace(brush.pencil, size=5).density == brush.pencil.density
    assert Brush(rotate="0.25turn").rotate == math.pi / 2
    assert brush.dabs(Path(), brush.ink).position.shape == (0, 2)
    assert not painted(Path()).any()


REGION = Path.from_svg("M40 20H160V80H40Z")


def test_a_hatching_is_lines_a_brush_paints_inside_a_region():
    upright = brush.hatch(Path.from_svg("M35 20H165V80H35Z"), 10, angle="90deg")
    assert [round(line.bounds()[0], 6) for line in upright.subpaths()] == [*range(160, 39, -10)]
    alpha = painted(brush.hatch(REGION, 20, angle=0), Brush(size=4))[..., 3]
    # Lines at the multiples of twenty that are inside, of which the last lies on the edge.
    assert alpha[40, 60] == alpha[60, 60] == 255 and not alpha[50].any()
    holed = Path.from_svg("M40 20H160V80H40Z M80 30H120V70H80Z")
    assert painted(brush.hatch(holed, 20, angle=0), Brush(size=4))[40, 100, 3] == 255
    assert painted(brush.hatch(holed, 20, angle=0, fill_rule="evenodd"), Brush(size=4))[40, 100, 3] == 0
    assert brush.hatch(REGION, jitter=0.2, seed="a") == brush.hatch(REGION, jitter=0.2, seed="a")
    assert brush.hatch(REGION, jitter=0.2, seed="a") != brush.hatch(REGION, jitter=0.2, seed="b")
    widening = [line.bounds()[1] for line in brush.hatch(REGION, (5, 15), angle=0).subpaths()]
    assert widening[0] == 22.5 and (np.diff(widening, 2) > 0).all() and 5 < widening[1] - widening[0] < 7

    for said in [{"spacing": 0}, {"spacing": ()}, {"angle": "45"}, {"jitter": -1}, {"spacing": 1e-6}]:
        with pytest.raises(ValueError, match=f"'{next(iter(said))}'"):
            brush.hatch(REGION, **said)
    with pytest.raises(ValueError, match="nonzero or evenodd"):
        brush.hatch(REGION, fill_rule="odd")


def test_a_ribbon_is_a_path_as_wide_as_the_hand_says():
    assert brush.ribbon(LINE, 20).bounds() == (40, 40, 160, 60)
    assert brush.ribbon(LINE, 20, width_by=Drive("pressure"), pressure=0.5).bounds() == (40, 45, 160, 55)
    leaf = brush.ribbon(LINE, (0, 20, 0))
    assert leaf.contains(100, 41) and not leaf.contains(45, 45) and leaf.contains(41, 50)
    assert brush.ribbon(LINE, (0, 20, 0), at=(0, 5, 120)).contains(45, 41)
    assert brush.ribbon(LINE, 20, end=0.5).bounds() == (40, 40, 100, 60)
    with pytest.raises(ValueError, match="'width_by' reads neither"):
        brush.ribbon(LINE, 20, width_by=Drive("random"))
    with pytest.raises(TypeError, match="'width_by' is a Drive"):
        brush.ribbon(LINE, 20, width_by=0.5)
    with pytest.raises(ValueError, match="'width'"):
        brush.ribbon(LINE, -2)


@pytest.mark.parametrize("name", STOCK)
def test_a_fill_covers_its_region_and_nothing_outside_it(name):
    graphics = Graphics(200, 100)
    brush.fill(graphics, REGION, getattr(brush, name), color="black")
    alpha = covered(graphics)[..., 3]
    inside = alpha[20:80, 40:160]
    assert alpha.astype(int).sum() == inside.astype(int).sum()
    # Every part of the region is reached.
    assert (inside.reshape(6, 10, 12, 10).max(axis=(1, 3)) > 0).all()


def test_a_fill_leaves_nothing_out_however_narrow_the_region_and_however_the_tip_is_held():
    def left_out(region, tool, inside, **said):
        graphics = Graphics(200, 100)
        brush.fill(graphics, region, tool, color="black", **said)
        return int((covered(graphics)[..., 3][inside] < 5).sum())

    flat = Brush(size=20, roundness=0.2, spacing=0.02)
    for seed in range(12):
        for height in (2, 4, 9, 12, 13, 40):
            assert left_out(Path.rect(10, 20, 180, height), brush.marker, np.s_[20:20 + height, 10:190], angle=0, seed=seed) == 0, (height, seed)
        for tool in (flat, replace(flat, follow=False), replace(flat, follow=False, rotate="90deg"),
                     brush.nib):
            for angle in ("0deg", "50deg", "-40deg"):
                assert left_out(REGION, tool, np.s_[30:70, 50:150], angle=angle, seed=seed) == 0, (tool, angle, seed)


def test_a_fill_reads_its_region_by_the_rule_it_is_given():
    holed = Path.from_svg("M40 20H160V80H40Z M80 35H120V65H80Z")
    for fill_rule, alpha in (("nonzero", 255), ("evenodd", 0)):
        graphics = Graphics(200, 100)
        brush.fill(graphics, holed, Brush(size=10), color="black", edge=0.5, fill_rule=fill_rule)
        assert covered(graphics)[50, 100, 3] == alpha and covered(graphics)[30, 60, 3] == 255


def test_a_fill_gathers_at_its_edge_and_its_strokes_move_with_it():
    def filled(region=REGION, **said):
        graphics = Graphics(200, 100)
        graphics.stroke("black")
        brush.fill(graphics, region, Brush(size=20, opacity=0.4), **said)
        return covered(graphics)[..., 3].astype(int)

    plain, gathered = filled(), filled(edge=0.5)
    assert plain[50, 100] == gathered[50, 100] == 102
    assert plain[50, 42] == 102 and gathered[50, 42] == pytest.approx(255 * (1 - 0.6 * 0.8), abs=1)
    assert filled(Path.from_svg("M50 50H51V51H50Z")).any()
    for refused in (-0.1, 1.5):
        with pytest.raises(ValueError, match="'edge'"):
            filled(edge=refused)
    with pytest.raises(TypeError, match="'brush' takes a Brush"):
        brush.fill(Graphics(9, 9), REGION, None)
    graphics = Graphics(9, 9)
    graphics.no_stroke()
    with pytest.raises(ValueError, match="give fill\\(\\) a color"):
        brush.fill(graphics, REGION, brush.ink)

    def drawn(aside):
        graphics = Graphics(200, 100)
        brush.fill(graphics, REGION.transformed((1, 0, 0, 1, aside, 0)), brush.charcoal, color="black")
        return covered(graphics)[..., 3]

    assert (drawn(0)[:, 40:160] == drawn(16)[:, 56:176]).mean() > 0.99


def test_what_is_no_brush_or_no_paper_is_refused_with_nothing_drawn():
    graphics = Graphics(200, 100)
    for refused in (None, "ink", brush):
        with pytest.raises(TypeError, match="'brush' takes a Brush, such as brush.ink"):
            brush.paint(graphics, LINE, refused)
    with pytest.raises(TypeError):
        brush.paint(graphics, LINE, Brush(paper=object()))
    assert not covered(graphics).any()


def test_a_seed_and_its_negative_draw_two_strokes():
    assert (brush.dabs(LINE, brush.charcoal, seed=5).position
            != brush.dabs(LINE, brush.charcoal, seed=-5).position[:1]).any()
    assert not np.array_equal(painted(seed=5), painted(seed=-5))


def test_a_stroke_that_has_not_begun_has_no_dab_and_a_point_that_is_closed_has_one():
    assert not painted(end=0).any() and not painted(start=0.5, end=0.5).any()
    dabs = brush.dabs(Path.from_svg("M5 6Z"), Brush())
    assert dabs.position.tolist() == [[5, 6]]
    # What is answered is the sketch's to change.
    dabs.position[0, 0] = 9
    assert dabs.position.tolist() == [[9, 6]]
