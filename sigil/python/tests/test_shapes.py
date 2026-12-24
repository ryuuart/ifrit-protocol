import cmath
import math
from functools import partial

import pytest

import sigil
from sigil import Graphics, Path, arrange, render_cpu, shapes
from sigil.elements import Tree, box

#: One of every shape that is a closed outline, at the size it has when nothing is said.
CLOSED = {
    "circle": shapes.circle(),
    "ellipse": shapes.ellipse(radius_x=2),
    "xywh": shapes.xywh(1, 2, 30, 40),
    "rect": shapes.rect(top=1, right=5, bottom=6, left=2, corner_radius=1, corner_shape="squircle"),
    "inset": shapes.inset(30, 40, 5, corner_radius=4),
    "polygon": shapes.polygon([(0, 0), (4, 0), (4, 3)], corner_radius=0.5),
    "regular_polygon": shapes.regular_polygon(),
    "star": shapes.star(),
    "star with a waist": shapes.star(waist=0.1),
    "superellipse": shapes.superellipse(),
    "disc": shapes.sector(),
    "slice": shapes.sector(end=1),
    "ring": shapes.sector(inner_radius=0.6),
    "part of a ring": shapes.sector(end=1, inner_radius=0.6),
    "whole circle": shapes.sector(inner_radius=1),
    "blob": shapes.blob(),
    "arrow": shapes.arrow(),
    "lissajous": shapes.lissajous(),
    "rose": shapes.rose(),
    "trochoid": shapes.trochoid(),
}

OPEN = {"arc": shapes.sector(end=2, inner_radius=1), "spiral": shapes.spiral(), "ticks": shapes.ticks(),
        "harmonograph": shapes.harmonograph()}


def test_a_closed_shape_is_closed_and_a_line_is_open():
    def subpaths(path):
        return [part.strip() for part in path.to_svg().split("M")[1:]]

    assert [name for name, path in CLOSED.items() if not all(part.endswith("Z") for part in subpaths(path))] == []
    assert [name for name, path in OPEN.items() if any(part.endswith("Z") for part in subpaths(path))] == []
    assert len(subpaths(CLOSED["ring"])) == 2 and len(subpaths(OPEN["ticks"])) == 12


def test_the_basic_shapes_lie_where_css_puts_them():
    assert shapes.circle(radius=5, x=10, y=20).bounds() == pytest.approx((5, 15, 15, 25))
    assert shapes.ellipse(radius_x=5, radius_y=2, x=10, y=20).bounds() == pytest.approx((5, 18, 15, 22))
    assert shapes.xywh(10, 20, 30, 40).bounds() == (10, 20, 40, 60)
    assert shapes.rect(top=20, right=40, bottom=60, left=10) == shapes.xywh(10, 20, 30, 40)
    assert shapes.inset(100, 80, 10).bounds() == (10, 10, 90, 70)
    assert shapes.inset(100, 80, (10, 20)).bounds() == (20, 10, 80, 70)
    assert shapes.inset(100, 80, (1, 2, 3)).bounds() == (2, 1, 98, 77)
    assert shapes.inset(100, 80, (1, 2, 3, 4)).bounds() == (4, 1, 98, 77)
    # Distances that pass each other meet where their shares say.
    assert shapes.inset(100, 80, (0, 150, 0, 50)).bounds() == pytest.approx((25, 0, 25, 80))
    assert Path.from_svg("M 0 0 L 4 0 L 4 3 Z") == shapes.polygon([(0, 0), (4, 0), (4, 3)])


def test_a_corner_takes_away_what_its_shape_says():
    # What each shape leaves of the square of the radius at one corner.
    left = {"notch": 0.0, "scoop": 1 - math.pi / 4, "bevel": 0.5, "round": math.pi / 4, "squircle": 0.92704,
            "square": 1.0, 0: 0.5, 1: math.pi / 4, 40: 1.0, -40: 0.0}
    found = {shape: (shapes.inset(100, 80, corner_radius=20, corner_shape=shape).area() - (8000 - 4 * 400)) / 1600
             for shape in left}
    assert found == pytest.approx(left, abs=1e-3)
    # The squircle passes where the curve of the fourth power crosses its diagonal.
    corner = 20 * (1 - 2 ** -0.25)
    squircle = shapes.inset(40, 40, corner_radius=20, corner_shape="squircle")
    nearest = min(math.dist(squircle.point_at_length(squircle.length() * step / 4000)[:2], (corner, corner))
                  for step in range(4000))
    assert nearest < 0.03


def test_a_number_between_two_corner_shapes_lies_between_them():
    areas = [shapes.inset(100, 100, corner_radius=50, corner_shape=number).area()
             for number in (-math.inf, -5, -2, -1, -0.5, -1e-9, 0, 1e-9, 0.5, 1, 1.5, 2, 5, 11.9, math.inf)]
    assert areas == pytest.approx(sorted(areas), abs=1e-6)
    assert areas[-1] == pytest.approx(10000) and areas[0] == pytest.approx(0, abs=1e-6)


def test_corners_are_said_clockwise_from_the_top_left_and_fit_the_rectangle():
    cut = partial(shapes.xywh, 0, 0, 100, 60, corner_shape="bevel")
    assert cut(corner_radius=(10, 0)) == cut(corner_radius=(10, 0, 10, 0))
    assert cut(corner_radius=(10, 0)).area() == pytest.approx(6000 - 2 * 50)
    assert cut(corner_radius=[(20, 10), 0, 0, 0]).to_svg() == "M0,10 L20,0 L100,0 L100,60 L0,60 Z"
    # One corner cut and the others round.
    mixed = shapes.inset(100, 60, corner_radius=10, corner_shape=("bevel", "round", "round", "round"))
    assert mixed.area() == pytest.approx(6000 - 50 - 3 * (100 - 25 * math.pi), abs=0.1)
    # A radius past the short side's half ends at it, however large.
    pill = shapes.inset(100, 60, corner_radius=30)
    for radius in (31, 9999, math.inf):
        assert shapes.inset(100, 60, corner_radius=radius).bounds() == pytest.approx(pill.bounds())
        assert shapes.inset(100, 60, corner_radius=radius).area() == pytest.approx(pill.area())
    # Two hollow corners across from each other touch and never cross.
    assert shapes.inset(120, 120, corner_radius=(100, 0), corner_shape="notch").area() == pytest.approx(120 ** 2 / 2)
    # However large their radii are, hollow corners are cut as far as there is room.
    for hollow, left in (("scoop", 100 ** 2 * (1 - math.pi / 4)), ("notch", 0)):
        for radius in (50, 9999, math.inf):
            cut = shapes.inset(100, 100, corner_radius=radius, corner_shape=hollow)
            assert cut.area() == pytest.approx(left, abs=5), (hollow, radius)
    # A box with no room answers a path with no area rather than failing.
    assert shapes.inset(0, 60, corner_radius=8).area() == pytest.approx(0)


def test_a_corners_radius_may_be_a_share_of_its_side_and_the_least_of_several():
    cut = partial(shapes.inset, corner_shape="notch")
    assert cut(100, 60, corner_radius="10%") == cut(100, 60, corner_radius=((10, 6), (10, 6)))
    bite = "min(26px, 45%)", "min(10px, 45%)"
    plate = partial(cut, corner_radius=(bite, bite))
    assert plate(96, 96) == cut(96, 96, corner_radius=((26, 10), (26, 10)))
    # In a small box a tab of a tenth of the side is left between the two bites.
    assert plate(44, 44).area() == pytest.approx(44 * 44 - 4 * 0.45 * 44 * 10)
    for refused in ("26 px", "min(26px)%", "1em"):
        with pytest.raises(ValueError, match="'corner_radius'"):
            cut(10, 10, corner_radius=refused)


def test_a_polygons_corner_is_a_circle_of_its_radius():
    square = [(0, 0), (100, 0), (100, 100), (0, 100)]
    assert shapes.polygon(square, corner_radius=20).area() == pytest.approx(
        shapes.xywh(0, 0, 100, 100, corner_radius=20).area())
    # Every point of a triangle rounded as far as it goes is on its inscribed circle.
    triangle = shapes.regular_polygon(3, radius=100, corner_radius=1000)
    reaches = [math.hypot(*triangle.point_at_length(triangle.length() * step / 60)[:2]) for step in range(60)]
    assert reaches == pytest.approx([50] * 60, rel=0.01)
    # The first point said again at the end is the same polygon.
    assert shapes.polygon(square + square[:1], corner_radius=20).area() == pytest.approx(
        shapes.polygon(square, corner_radius=20).area())


def test_stars_and_polygons_lie_on_their_circle_and_mirror():
    assert shapes.regular_polygon(4, radius=10, x=5, y=5).bounds() == pytest.approx((-5, -5, 15, 15))
    assert shapes.regular_polygon(4, start=math.pi / 4).bounds() == pytest.approx([side * 0.5 ** 0.5
                                                                                  for side in (-1, -1, 1, 1)])
    for path in (shapes.star(), shapes.star(waist=0.2), shapes.star(corner_radius=0.05), shapes.regular_polygon(5)):
        left, top, right, _ = path.bounds()
        assert left == pytest.approx(-right) and top >= -1 - 1e-9
    assert shapes.star().bounds()[1] == pytest.approx(-1)
    plain = shapes.star(8).area()
    assert shapes.star(8, waist=0.1).area() < plain < shapes.star(8, waist=-0.1).area()
    # A waist is how far the middle of a side is drawn in.
    bowed = shapes.star(2, inner_radius=1, waist=0.1)
    x, y, _ = bowed.point_at_length(bowed.length() / 8)
    assert math.hypot(x, y) == pytest.approx(0.5 ** 0.5 - 0.1, abs=1e-3)


def test_one_sector_is_a_disc_a_ring_a_slice_and_an_arc():
    quarter = math.pi / 2
    areas = {
        "disc": shapes.sector(radius=10).area(),
        "ring": shapes.sector(inner_radius=0.6, radius=10).area(),
        "slice": shapes.sector(end=quarter, radius=10).area(),
        "part of a ring": shapes.sector(end=quarter, inner_radius=0.6, radius=10).area(),
    }
    assert areas == pytest.approx({"disc": 100 * math.pi, "ring": 64 * math.pi, "slice": 25 * math.pi,
                                   "part of a ring": 16 * math.pi}, rel=1e-3)
    assert shapes.sector(end=quarter, radius=10, x=1, y=2).bounds() == pytest.approx((1, 2, 11, 12))
    # An arc begins at its start and is as long as its angle is wide.
    arc = shapes.sector(start=quarter, end=0, inner_radius=1, radius=10)
    assert arc.point_at_length(0)[:2] == pytest.approx((0, 10), abs=1e-9)
    assert arc.point_at_length(arc.length())[:2] == pytest.approx((10, 0), abs=1e-9)
    assert arc.length() == pytest.approx(10 * quarter, rel=1e-3)
    assert shapes.sector(end=100, radius=10).area() == pytest.approx(areas["disc"])


def test_a_blob_is_its_seeds_and_stays_in_its_circle():
    assert shapes.blob(3) == shapes.blob(3) != shapes.blob(4)
    round_one = shapes.blob(3, amplitude=0, lobes=12, radius=10, x=4)
    assert round_one.bounds() == pytest.approx((-6, -10, 14, 10), abs=0.05)
    for seed in range(20):
        path = shapes.blob(seed, amplitude=0.4)
        reaches = [math.hypot(*path.point_at_length(path.length() * step / 80)[:2]) for step in range(80)]
        assert 0.5 < min(reaches) and max(reaches) < 1.05


def test_an_arrow_runs_from_one_point_to_the_other():
    assert shapes.arrow(0, 0, 100, 0, width=10).bounds() == pytest.approx((0, -15, 100, 15))
    assert shapes.arrow(0, 0, 100, 0, width=10, head_width=20, head_length=30).area() == pytest.approx(
        70 * 10 + 20 * 30 / 2)
    left, top, right, bottom = shapes.arrow(5, 5, 5, 105, width=10).bounds()
    assert (left, top, right, bottom) == pytest.approx((-10, 5, 20, 105))
    # A short one is all head, and one of no length is nothing.
    assert shapes.arrow(0, 0, 4, 0, width=10).bounds() == pytest.approx((0, -15, 4, 15))
    assert shapes.arrow(3, 3, 3, 3) == Path()


def test_a_spiral_opens_evenly_or_by_its_growth():
    def crossings(path, turns):
        """How far the path is from the centre each time it comes back to its first angle."""
        steps = [path.point_at_length(path.length() * step / 20000)[:2] for step in range(20001)]
        found = [0.0] if math.hypot(*steps[0]) < 1e-9 else [math.hypot(*steps[0])]
        for (_, _), (x, y), (next_x, _) in zip(steps, steps[1:], steps[2:]):
            if y < 0 and x < 0 <= next_x:
                found.append(math.hypot(x, y))
        return found[:turns] + [math.hypot(*steps[-1])]

    assert crossings(shapes.spiral(4), 4) == pytest.approx([0, 0.25, 0.5, 0.75, 1], abs=2e-3)
    assert crossings(shapes.spiral(4, inner_radius=0.2), 4) == pytest.approx([0.2, 0.4, 0.6, 0.8, 1], abs=2e-3)
    # Begun at one over its growth for each turn, every turn is that many times the last.
    assert crossings(shapes.spiral(3, growth=2, inner_radius=1 / 8),
                     3) == pytest.approx([1 / 8, 1 / 4, 1 / 2, 1], abs=2e-3)
    clockwise, other = shapes.spiral(2.25), shapes.spiral(-2.25)
    assert clockwise.point_at_length(clockwise.length())[0] == pytest.approx(1)
    assert other.point_at_length(other.length())[0] == pytest.approx(-1)


def test_a_parametric_line_goes_through_what_its_function_answers():
    line = shapes.parametric(lambda across: (across, across * across), start=-1, end=1, samples=4)
    assert line.points() == [(-1, 1), (-0.5, 0.25), (0, 0), (0.5, 0.25), (1, 1)] and not line.is_closed()
    # One that comes back to its start is closed there, and says the point once.
    ring = shapes.parametric(lambda angle: (5 + math.cos(angle), math.sin(angle)), samples=100)
    assert ring.is_closed() and len(ring.points()) == 100
    assert ring.area() == pytest.approx(math.pi, rel=1e-2)
    with pytest.raises(ValueError, match="'points' takes finite numbers"):
        shapes.parametric(lambda across: (across, math.inf))


def beside(path, at, end):
    """How far a path strays from the points a formula answers from 0 to ``end``."""
    points = [at(end * step / 5000) for step in range(5001)]
    drawn = [path.point_at_length(path.length() * step / 100)[:2] for step in range(101)]
    return max(min(math.dist(point, other) for other in points) for point in drawn)


def test_the_named_curves_lie_on_their_formulas():
    turn = math.tau
    cases = [
        (shapes.lissajous(5, 4, phase="45deg"),
         lambda t: (math.sin(5 * t + math.pi / 4), math.sin(4 * t)), turn),
        (shapes.harmonograph(3, 2, phase=0.3, damping=0.06, precession=0.5, turns=2),
         lambda t: (lambda swing: (swing.real, swing.imag))(
             cmath.rect(math.exp(-0.06 * t), 0.5 * t) * complex(math.sin(3 * t + 0.3), math.sin(2 * t))), 2 * turn),
        (shapes.rose(5, start=0), lambda t: (math.cos(5 * t) * math.cos(t), math.cos(5 * t) * math.sin(t)), turn),
        (shapes.trochoid(5, 3, 5, start=0),
         lambda t: ((8 * math.cos(t) - 5 * math.cos(8 / 3 * t)) / 13, (8 * math.sin(t) - 5 * math.sin(8 / 3 * t)) / 13),
         3 * turn),
        (shapes.trochoid(5, 3, 5, inside=True, start=0),
         lambda t: ((2 * math.cos(t) + 5 * math.cos(2 / 3 * t)) / 7, (2 * math.sin(t) - 5 * math.sin(2 / 3 * t)) / 7),
         3 * turn),
    ]
    assert [beside(*case) for case in cases] == pytest.approx([0] * len(cases), abs=0.01)


def test_a_named_curve_is_drawn_once_over_until_it_closes():
    # A rose's petals: as many as an odd number says, and twice an even one.
    assert shapes.rose(4).length() == pytest.approx(2 * shapes.rose(4, radius=0.5).length())
    odd, even = shapes.rose(5), shapes.rose(4)
    assert (odd.length() / 5, even.length() / 8) == pytest.approx((2.1, 2.14), abs=0.05)
    assert odd.bounds()[1] == pytest.approx(-1, abs=1e-6)
    # The same proportions are the same figure, however they are written.
    assert shapes.lissajous(6, 4) == shapes.lissajous(3, 2)
    assert shapes.trochoid(10, 6).length() == pytest.approx(shapes.trochoid(5, 3).length())
    # On its rim the pen draws an astroid, six times its radius long, with four sharp cusps.
    astroid = shapes.trochoid(4, 1, inside=True)
    assert astroid.length() == pytest.approx(6, rel=1e-2)
    assert astroid.bounds() == pytest.approx((-1, -1, 1, 1), abs=1e-9)
    placed = shapes.trochoid(4, 1, inside=True, radius=10, x=5, y=6)
    assert placed.bounds() == pytest.approx((-5, -4, 15, 16), abs=1e-6)
    for call in (lambda: shapes.rose(math.pi), lambda: shapes.trochoid(math.pi, 1),
                 lambda: shapes.trochoid(3, 5, inside=True), lambda: shapes.harmonograph(turns=-1)):
        with pytest.raises(ValueError):
            call()


def test_ticks_go_once_round_or_stand_on_both_ends():
    def ends(path):
        return [tuple(float(number) for number in part.split("L")[1].split(","))
                for part in path.to_svg().split("M")[1:]]

    ring = ends(shapes.ticks(4, radius=10))
    assert [pytest.approx(end, abs=1e-9) for end in ring] == [(0, -10), (10, 0), (0, 10), (-10, 0)]
    scale = ends(shapes.ticks(3, start=0, end=math.pi, radius=10))
    assert [pytest.approx(end, abs=1e-9) for end in scale] == [(10, 0), (0, 10), (-10, 0)]
    assert shapes.ticks(60, inner_radius=0.9, radius=10).length() == pytest.approx(60)
    assert shapes.ticks(0) == Path() and len(ends(shapes.ticks(1, end=1))) == 1


def test_what_no_shape_can_be_is_refused_by_name():
    refused = {
        "'corner_shape' takes round, squircle, .* or a number, not 'pointy'": lambda: shapes.inset(9, 9, corner_radius=2,
                                                                                    corner_shape="pointy"),
        "'corner_radius' is one value or two to four": lambda: shapes.inset(9, 9, corner_radius=(1, 2, 3, 4, 5)),
        "'sides' is at least 3": lambda: shapes.regular_polygon(2),
        "'inner_radius' is a share of the radius": lambda: shapes.sector(inner_radius=20),
        "a corner_radius or a waist": lambda: shapes.star(waist=0.1, corner_radius=1),
        "'growth' is a number above 0": lambda: shapes.spiral(growth=0),
    }
    for message, call in refused.items():
        with pytest.raises(ValueError, match=message):
            call()


def test_an_element_takes_a_shape_and_a_layer_is_cut_to_one():
    def outline(shape):
        tree = Tree(200, 100)
        tree.render(box(key="it", width=200, height=100, background="white", border_shape=shape))
        return tree.find("it").outline

    # A path is stretched over the box, an inset is written for it, and a
    # contained path keeps its proportions.
    assert outline(shapes.star()).bounds() == pytest.approx((0, 0, 200, 100))
    assert outline(partial(shapes.inset, distance=10, corner_radius=8)).bounds() == pytest.approx((10, 10, 190, 90))
    assert outline(shapes.contain(shapes.circle(radius=7))).bounds() == pytest.approx((50, 0, 150, 100))
    quarter = shapes.sector(end=math.pi / 2)
    assert outline(shapes.contain(quarter)).bounds() == pytest.approx((50, 0, 150, 100))
    assert outline(shapes.contain(quarter, view_box=(-1, -1, 2, 2))).bounds() == pytest.approx((100, 50, 150, 100))
    # The same path contained again is the same shape.
    assert shapes.contain(shapes.star()) == shapes.contain(shapes.star()) != shapes.contain(shapes.blob())

    graphics = sigil.Graphics(40, 40)
    with graphics.layer(clip=shapes.sector(inner_radius=0.5, radius=20, x=20, y=20)):
        graphics.fill("white")
        graphics.no_stroke()
        graphics.rect(0, 0, 40, 40)
    alpha = sigil.render_cpu(graphics.picture, 40, 40).rgba8()[3::4]
    assert (alpha[20 * 40 + 20], alpha[20 * 40 + 5], alpha[0]) == (0, 255, 0)


def test_an_inscribed_shape_is_laid_by_the_circle_it_is_written_about():
    star = shapes.star(5)
    left, top, right, bottom = star.bounds()
    laid = shapes.inscribed(star)
    assert laid(200, 100).bounds() == pytest.approx((100 + left * 50, 0, 100 + right * 50, 50 + bottom * 50))
    assert shapes.inscribed(star, object_fit="fill")(200, 100).bounds() == pytest.approx(
        (100 + left * 100, 0, 100 + right * 100, 50 + bottom * 50))
    assert shapes.inscribed(star, object_fit="cover")(200, 100).bounds() == pytest.approx(
        (100 + left * 100, -50, 100 + right * 100, 50 + bottom * 100))
    # Stood in by units, whatever the size of the box.
    circle = shapes.inscribed(shapes.circle(), distance=10)
    assert circle(96, 96).bounds() == pytest.approx((10, 10, 86, 86))
    assert circle(44, 44).bounds() == pytest.approx((10, 10, 34, 34))
    assert circle == shapes.inscribed(shapes.circle(), distance=10) != shapes.inscribed(shapes.circle())
    with pytest.raises(ValueError, match="'object_fit' takes contain, cover or fill"):
        shapes.inscribed(star, object_fit="none")


def test_a_parallelogram_leans_by_one_angle_inside_any_box():
    def corners(path):
        return [(round(x, 6), round(y, 6)) for x, y in path.points()]

    shape = shapes.parallelogram("45deg")
    assert corners(shape(100, 30)) == [(30, 0), (100, 0), (70, 30), (0, 30)]
    assert corners(shape(60, 50)) == [(50, 0), (60, 0), (10, 50), (0, 50)]
    assert corners(shapes.parallelogram("-45deg")(100, 30)) == [(0, 0), (70, 0), (100, 30), (30, 30)]
    # A box too narrow for the lean holds what fits in it.
    assert shape(20, 50).bounds() == pytest.approx((0, 0, 20, 50))
    assert shape == shapes.parallelogram(math.radians(45)) != shapes.parallelogram()
    with pytest.raises(ValueError, match="'lean' is less than a quarter turn"):
        shapes.parallelogram("90deg")


def test_a_superellipse_is_the_curve_of_its_exponent():
    for exponent in (1.5, 2, 4, 12):
        path = shapes.superellipse(math.log2(exponent), radius=10, x=3, y=4)
        assert path.bounds() == pytest.approx((-7, -6, 13, 14))
        off = [((abs(x - 3) / 10) ** exponent + (abs(y - 4) / 10) ** exponent) ** (1 / exponent)
               for x, y, _ in (path.point_at_length(path.length() * step / 97) for step in range(97))]
        assert off == pytest.approx([1] * 97, abs=2e-3), exponent
    assert shapes.superellipse(0).area() == pytest.approx(2) and shapes.superellipse(math.inf).area() == pytest.approx(4)
    assert shapes.superellipse(-1).area() == pytest.approx(4 - math.pi, abs=1e-2)
    # Stretched over a box it is the curve whose two radii are the box's halves.
    wide = shapes.inscribed(shapes.superellipse(), object_fit="fill")(200, 100)
    assert wide.bounds() == pytest.approx((0, 0, 200, 100))
    assert wide.area() == pytest.approx(shapes.superellipse().area() * 100 * 50)


def test_rounded_cuts_the_same_length_from_both_sides_of_every_corner():
    square = Path.rect(0, 0, 100, 60)
    # A quadratic curve about a right angle leaves a sixth of the square of its reach.
    assert shapes.rounded(square, 12).area() == pytest.approx(6000 - 4 * 12 * 12 / 6)
    # Never more than half a side, however far is asked.
    assert shapes.rounded(square, 500).area() == pytest.approx(6000 - 4 * 50 * 30 / 6)
    assert shapes.rounded(square, 0) == square
    # A sharp tip is cut as far along its sides as a blunt corner is along its own.
    star = shapes.star(5, inner_radius=0.42, radius=48)
    sharp = shapes.rounded(star, 8)
    tip, side = star.points()[0], star.points()[1]
    x, y = (at + (to - at) * 8 / math.dist(tip, side) for at, to in zip(tip, side))
    assert arrange.nearest(sharp, x, y)[:2] == pytest.approx((x, y), abs=1e-6)
    # A function of a box answers one whose distance is the same in every box.
    plate = shapes.rounded(shapes.inscribed(shapes.regular_polygon(4, start="45deg")), 6)
    assert plate == shapes.rounded(shapes.inscribed(shapes.regular_polygon(4, start="45deg")), 6)
    for side in (40, 100):
        assert plate(side, side).area() == pytest.approx(side * side / 2 - 4 * 6)
    with pytest.raises(TypeError, match="'shape' takes a path or a function"):
        shapes.rounded("star", 3)


def test_rounded_bends_corners_between_curves_and_leaves_smooth_joins_and_ends():
    for smooth in (shapes.circle(radius=30), shapes.blob(3, radius=30)):
        assert shapes.rounded(smooth, 5).area() == pytest.approx(smooth.area(), rel=1e-9)
        assert len(shapes.rounded(smooth, 5).segments()) == len(smooth.segments())
    # A star with a waist has curved sides, and gives up a little at its points.
    waisted = shapes.star(8, inner_radius=0.6, waist=0.08, radius=50)
    rounded = shapes.rounded(waisted, 6)
    assert len(rounded.segments()) == 2 * 16 + 2 and 0.95 * waisted.area() < rounded.area() < waisted.area() + 1
    assert rounded.bounds()[1] > waisted.bounds()[1] + 1
    line = shapes.rounded(Path.polygon([(0, 0), (40, 0), (40, 40)], closed=False), 10)
    assert not line.is_closed() and arrange.nearest(line, 40, 0)[:2] == pytest.approx((37.5, 2.5), abs=1e-3)
    assert line.point_at_length(0)[:2] == (0, 0) and line.point_at_length(line.length())[:2] == (40, 40)
    # Two half circles that meet at points are bent there, even where they are cut to nothing.
    lens = Path.from_svg("M0,0 C10,-20 30,-20 40,0 C30,20 10,20 0,0 Z")
    for distance in (5, 500):
        left, top, right, bottom = shapes.rounded(lens, distance).bounds()
        assert (left + right, top + bottom) == pytest.approx((40, 0), abs=1e-6) and left > 0.5
    # Every subpath is rounded, a hole as its rim is.
    frame = Path.rect(0, 0, 60, 60)
    frame.extend(Path.rect(20, 20, 20, 20).reversed())
    assert shapes.rounded(frame, 6).area() == pytest.approx(3600 - 400)


def test_corner_shapes_are_read_alike_by_a_shape_and_by_an_element():
    for shape in ("bevel", 0.5, "bevel square", ("bevel", "square"), "round bevel notch", ["scoop", 0, "round", "square"]):
        drawn = shapes.xywh(0, 0, 40, 30, corner_radius=8, corner_shape=shape)
        assert drawn.to_svg() == shapes.xywh(0, 0, 40, 30, corner_radius=8, corner_shape=shapes._four(
            "corner_shape", shapes.corner_shapes("corner_shape", shape))).to_svg()
        tree = Tree(40, 30)
        tree.render(box(width=40, height=30, border_radius=8, corner_shape=shape, background="black"))
        painted = tree.paint()
        by_hand = Graphics(40, 30)
        by_hand.no_stroke()
        by_hand.fill("black")
        by_hand.path(drawn)
        assert render_cpu(painted, 40, 30) == render_cpu(by_hand.finish(), 40, 30)
    for refused in ("round-ish", "bevel bevel bevel bevel bevel", ("bevel", "dome")):
        with pytest.raises(ValueError, match="'corner_shape' takes"):
            shapes.xywh(0, 0, 40, 30, corner_radius=8, corner_shape=refused)
        with pytest.raises(ValueError, match="'corner_shape' takes"):
            box(corner_shape=refused)


def test_a_corner_is_cut_by_no_less_than_nothing():
    corners = [(0, 0), (9, 0), (9, 9)]
    for call in (lambda: shapes.xywh(0, 0, 96, 44, corner_radius=-1),
                 lambda: shapes.inset(96, 44, corner_radius="-10%"),
                 lambda: shapes.inset(0, 44, corner_radius="-10%"),
                 lambda: shapes.inset(96, 44, corner_radius=(4, "-1px")),
                 lambda: shapes.rect(top=0, right=9, bottom=9, left=0, corner_radius=((1, -1), 0)),
                 lambda: shapes.inset(96, 44, corner_radius="min(26px, -1px)"),
                 lambda: shapes.inset(96, 44, corner_radius=-math.inf),
                 lambda: shapes.polygon(corners, corner_radius=-1),
                 lambda: shapes.regular_polygon(corner_radius=-1), lambda: shapes.star(corner_radius=-1),
                 lambda: shapes.star(corner_radius=-1, waist=0.1)):
        with pytest.raises(ValueError, match="'corner_radius' is 0 or more, not"):
            call()
    for shape in (shapes.star(), shapes.inscribed(shapes.star())):
        with pytest.raises(ValueError, match="'distance' takes a length of 0 or more, and -1 is below 0"):
            shapes.rounded(shape, -1)


def test_the_least_of_several_radii_may_itself_be_one_of_several():
    cut = partial(shapes.inset, 96, 44)
    assert cut(corner_radius="min(26px, min(10px, 45%))") == cut(corner_radius=10)
    assert cut(corner_radius="min(min(26px, 45%), 30px)") == cut(corner_radius="min(26px, 45%)")
    for refused in ("min(26px, min(10px, 45%)", "min(26px))", "min()", "min(4px), min(5px)"):
        with pytest.raises(ValueError, match="'corner_radius'"):
            cut(corner_radius=refused)
