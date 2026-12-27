"""What a path refuses, what it says of itself, where a distance along it comes to, and what is made of several."""

import math

import numpy
import pytest

from sigil import Graphics, Path, Transform, paths, render_cpu, shapes
from sigil.text import layout


def test_an_ellipse_is_closed_as_a_circle_is():
    circle, ellipse = Path.circle(4, 5, 10), Path.ellipse(4, 5, 10, 6)
    assert circle.is_closed() and ellipse.is_closed()
    assert ellipse.to_svg().endswith("Z")
    assert ellipse.length() == pytest.approx(51.05, abs=0.05)


def test_a_place_heads_as_the_nearest_part_of_the_path_that_goes_somewhere():
    down = math.pi / 2
    for data, distance, expected in (("M 5 5 L 5 5 L 5 15", 0, (5, 5, down)),
                                     ("M 0 0 L 0 10 L 0 10", 10, (0, 10, down)),
                                     ("M 0 0 C 0 0, 0 10, 10 10", 0, (0, 0, down)),
                                     ("M 0 0 C 10 0, 10 10, 10 10", 99, (10, 10, down)),
                                     ("M 3 4", 0, (3, 4, 0))):
        assert Path.from_svg(data).point_at_length(distance) == pytest.approx(expected, abs=1e-6), data
    with pytest.raises(ValueError, match="an empty path has no points"):
        Path().point_at_length(0)


def test_a_path_gives_its_segments_as_svg_writes_them():
    path = Path.from_svg("M 0 0 h 10 Q 15 5 10 10 C 8 12, 2 12, 0 10 Z")
    assert path.segments() == [("M", (0, 0)), ("L", (10, 0)), ("Q", (15, 5, 10, 10)), ("C", (8, 12, 2, 12, 0, 10)),
                               ("Z", ())]


def test_a_path_comes_apart_into_subpaths_each_open_or_closed():
    path = Path.from_svg("M 0 0 L 10 0 L 10 10 Z L -5 -5 M 20 20 L 30 20")
    assert [part.to_svg() for part in path.subpaths()] == ["M0,0 L10,0 L10,10 Z", "M0,0 L-5,-5", "M20,20 L30,20"]
    assert [part.is_closed() for part in path.subpaths()] == [True, False, False]
    assert not path.is_closed() and not Path().is_closed() and Path().subpaths() == []


def test_the_points_of_a_path_are_as_fine_as_they_are_asked_to_be_and_make_a_polygon_again():
    corners = [(0, 0), (10, 0), (10, 10), (0, 10)]
    for closed in (True, False):
        drawn = Path.polygon(corners, closed)
        assert drawn.points() == corners
        assert Path.polygon(drawn.points(), drawn.is_closed()) == drawn
    circle = Path.circle(0, 0, 50)
    assert len(circle.points(1)) < len(circle.points()) < len(circle.points(0.001))
    assert all(math.hypot(x, y) == pytest.approx(50, abs=0.05) for x, y in circle.points())
    for tolerance in (0, -1, math.nan):
        with pytest.raises(ValueError, match="'tolerance'"):
            circle.points(tolerance)


def test_a_number_that_is_not_finite_is_refused_by_the_name_of_its_argument():
    drawn = Path.line(0, 0, 1, 1)
    makers = {
        Path.rect: ("x", "y", "width", "height"),
        Path.circle: ("x", "y", "radius"),
        Path.ellipse: ("x", "y", "radius_x", "radius_y"),
        Path.line: ("x0", "y0", "x1", "y1"),
        Path().move_to: ("x", "y"),
        drawn.line_to: ("x", "y"),
        drawn.quadratic_curve_to: ("cx", "cy", "x", "y"),
        drawn.bezier_curve_to: ("c1x", "c1y", "c2x", "c2y", "x", "y"),
    }
    for make, names in makers.items():
        for name in names:
            for number in (math.nan, math.inf, -math.inf):
                with pytest.raises(ValueError, match=f"'{name}' is a finite number, not {number}"):
                    make(**{**dict.fromkeys(names, 1.0), name: number})
    assert drawn == Path.line(0, 0, 1, 1)
    for make, problem in ((lambda: Path.polygon([(0, 0), (1, math.nan)]), "'points'"),
                          (lambda: Path.rounded_rect(0, math.nan, 1, 1, 2), "'y'"),
                          (lambda: drawn.transformed([1, 0, 0, 1, math.inf, 0]), "'transform'"),
                          (lambda: Path.from_svg("M 0 0 L 1e999 0"), "not SVG path data: a number in it is not finite")):
        with pytest.raises(ValueError, match=problem):
            make()


def test_a_closed_shape_says_the_point_it_began_at_once():
    for x, y in ((0, 0), (3.3, 7.7), (-812.4, 95.1)):
        for path in (Path.circle(x, y, 41.7), Path.ellipse(x, y, 30, 11.3), Path.rounded_rect(x, y, 90, 40, 13)):
            points = path.points(0.1)
            assert all(math.dist(one, other) > 1e-6 for one, other in zip(points, points[1:] + points[:1]))


def test_a_curve_is_no_finer_than_rounding_tells_its_lines_from_it():
    assert len(Path.circle(0, 0, 100).points(1e-300)) < 100_000


def test_a_path_is_moved_by_a_transform_as_by_its_six_numbers():
    ring = Path.circle(0, 0, 50)
    ring.extend(Path.rect(-20, -20, 40, 40).reversed())
    for transform in (Transform.translate(3, 4), Transform.rotate(0.3) @ Transform.scale(2, 0.5)):
        assert ring.transformed(transform) == ring.transformed(transform.coefficients)
        assert ring.transformed(numpy.array(transform.coefficients)) == ring.transformed(transform)
    assert Path().transformed(Transform.translate(3, 4)) == Path()


def test_a_path_is_moved_by_a_function_of_all_its_places_which_is_asked_once():
    asked = []

    def bent(x, y):
        asked.append((type(x), x.dtype, x.shape, y.shape))
        return (100 + y) * numpy.cos(x / 100), (100 + y) * numpy.sin(x / 100)

    bar = Path.rect(0, 0, 100, 20)
    arc = bar.transformed(bent)
    [(kind, numbers, across, down)] = asked
    assert kind is numpy.ndarray and numbers == numpy.float64 and across == down and across[0] > 100
    assert arc.is_closed() and abs(arc.area()) == pytest.approx((120 ** 2 - 100 ** 2) / 2, rel=1e-3)
    reaches = {round(math.hypot(x, y)) for x, y, _ in map(arc.point_at_length, range(10, 100, 10))}
    assert reaches == {100}
    # A step as long as the sides leaves them straight.
    assert len(bar.transformed(bent, step=100).points()) == 4


def test_a_bloated_star_keeps_its_corners_and_its_hole():
    star = shapes.star(7, inner_radius=0.55, radius=74)
    star.extend(Path.circle(0, 0, 20).reversed())

    def bloated(x, y):
        times = (numpy.hypot(x, y) / 74) ** -0.4
        return x * times, y * times

    moved = star.transformed(bloated)
    outer, hole = moved.subpaths()
    assert moved.is_closed() and len(paths.corners(outer)) == 14 and paths.corners(hole) == []
    assert {letter for letter, _ in hole.segments()} == {"M", "C", "Z"}
    assert hole.area() == pytest.approx(-math.pi * (20 * (20 / 74) ** -0.4) ** 2, rel=1e-3)


def test_a_rule_answers_an_array_a_list_or_one_number_for_all_and_may_work_in_place():
    line = Path.line(0, 0, 10, 0)

    def pushed(x, y):
        y += 3
        return x, y

    for rule in (lambda x, y: (x, 3), lambda x, y: (list(x), y + 3), lambda x, y: numpy.array([x, y + 3]), pushed,
                 lambda x, y: (x.astype("float32"), numpy.full(len(y), 3, dtype=int))):
        assert line.transformed(rule, step=20) == Path.line(0, 3, 10, 3)
    assert Path().transformed(lambda x, y: 1 / 0) == Path()


@pytest.mark.parametrize("rule, options, error, words", [
    ("matrix", {}, TypeError, "'transform' is a sigil.Transform, six numbers, or a function"),
    ((1, 0, 0, 1), {}, TypeError, "'transform' is a sigil.Transform, six numbers, or a function"),
    (Transform(), {"step": 2}, ValueError, "'step' is how long the pieces are"),
    (lambda x, y: (x, y), {"step": 0}, ValueError, "'step' is a distance above 0"),
    (lambda x, y: (x, y), {"step": math.nan}, ValueError, "'step' is a distance above 0"),
    (lambda x, y: x, {}, ValueError, "the function answers two arrays"),
    (lambda x, y: (x[1:], y), {}, ValueError, "the function answers two arrays"),
    (lambda x, y: ("left", y), {}, ValueError, "the function answers two arrays"),
    (lambda x, y: None, {}, ValueError, "the function answers two arrays"),
    (lambda x, y: (x, y * math.inf), {}, ValueError, "not a finite number"),
    (lambda x, y: {}["gone"], {}, KeyError, "gone"),
])
def test_what_cannot_move_a_path_is_refused_and_what_a_rule_raises_is_raised(rule, options, error, words):
    with pytest.raises(error, match=words):
        Path.rect(1, 1, 10, 10).transformed(rule, **options)


# sigil.paths: what is made of other paths, and where they cross.

ONE, OTHER = Path.rect(0, 0, 10, 10), Path.rect(5, 5, 10, 10)
#: A star drawn in one line, whose middle is outside it by the even-odd rule.
STAR = Path.polygon([(50, 0), (79, 91), (2, 35), (98, 35), (21, 91)])


@pytest.mark.parametrize("operation, area", [
    (paths.union, 175), (paths.intersect, 25), (paths.subtract, 75), (paths.exclude, 150),
])
def test_an_operation_answers_the_path_round_what_it_keeps(operation, area):
    result = operation(ONE, OTHER)
    assert isinstance(result, Path) and result.is_closed()
    assert result.area() == pytest.approx(area)
    # What it was made of is as it was.
    assert ONE == Path.rect(0, 0, 10, 10)


def test_any_number_of_paths_are_taken_at_once():
    row = [Path.rect(index, 0, 1, 1) for index in range(5)]
    assert len(paths.union(*row).segments()) == 5
    assert paths.subtract(Path.rect(0, 0, 5, 1), *row[1:3]).area() == pytest.approx(3)
    assert paths.union() == paths.intersect() == paths.exclude() == Path()
    assert paths.subtract(ONE).area() == pytest.approx(100)
    assert paths.intersect(ONE, Path()) == Path()


def test_a_curve_stays_a_curve():
    lens = paths.intersect(shapes.circle(radius=50), shapes.circle(radius=50, x=50))
    assert {letter for letter, _ in lens.segments()} == {"M", "C", "Z"}
    assert lens.area() == pytest.approx(2500 * (2 * math.pi / 3 - math.sqrt(3) / 2), rel=1e-3)


def test_each_path_is_read_by_its_own_fill_rule():
    whole, arms = paths.union(STAR), paths.union(STAR, fill_rule="evenodd")
    assert len(whole.subpaths()) == 1 and len(arms.subpaths()) == 5
    page = Path.rect(0, 0, 100, 100)
    ruled = paths.intersect(page, STAR, fill_rule=["nonzero", "evenodd"])
    assert ruled.area() == pytest.approx(arms.area())
    assert paths.offset(STAR, -1, fill_rule="evenodd").area() < arms.area()


def test_a_result_fills_the_same_by_either_rule():
    ring = paths.subtract(shapes.circle(radius=40, x=50, y=50), shapes.circle(radius=20, x=50, y=50))

    def filled(rule):
        pen = Graphics(100, 100)
        pen.fill("black")
        pen.fill_rule(rule)
        pen.path(ring)
        return render_cpu(pen.picture, 100, 100)

    assert filled("nonzero") == filled("evenodd")


def test_an_offset_moves_the_edge_out_and_in():
    assert paths.offset(ONE, 2).bounds() == pytest.approx((-2, -2, 14, 14))
    assert paths.offset(ONE, -2).bounds() == pytest.approx((2, 2, 6, 6))
    assert paths.offset(ONE, 2, linejoin="round").area() == pytest.approx(180 + 4 * math.pi, rel=1e-3)
    assert paths.offset(ONE, 2, miterlimit=1).area() == pytest.approx(paths.offset(ONE, 2, linejoin="bevel").area())
    assert paths.offset(ONE, -6) == Path()


@pytest.mark.parametrize("letter", "8&")
@pytest.mark.parametrize("weight", [400, 700])
def test_a_letter_with_two_counters_keeps_both_as_its_edge_moves(letter, weight):
    outline = paths.union(layout(letter, font_family="sans-serif", font_size=200, font_weight=weight).outline())
    counters = [each for each in outline.subpaths() if each.area() < 0]
    assert counters
    for distance in (1, 3, -1, -3):
        moved = paths.offset(outline, distance)
        assert sum(each.area() < 0 for each in moved.subpaths()) == len(counters)
        assert moved.area() == pytest.approx(outline.area() + distance * outline.length(), rel=0.02)


@pytest.mark.parametrize("letters, family, distances", [
    ("vwM", "Impact", (-1, -3)), ("ae", "Impact", (8.5, 9.75, 10, -10)), ("Y&", "sans-serif", (2, -2)), ("Y", "Zapfino", (2, -2)),
])
def test_a_letter_of_sharp_corners_is_moved_by_every_join(letters, family, distances):
    # Where a family is not installed another takes its place, and the same is asked of it.
    for letter in letters:
        outline = layout(letter, font_family=family, font_size=200, font_weight=700).outline()
        for distance in distances:
            rounded = paths.offset(outline, distance, linejoin="round").area()
            allowed = 0.05 * abs(rounded) + 8 * distance**2
            for linejoin in ("miter", "bevel"):
                assert paths.offset(outline, distance, linejoin=linejoin).area() == pytest.approx(rounded, abs=allowed), letter


def test_an_outline_that_crosses_itself_is_moved_just_as_far_as_it_is_told():
    figure = shapes.lissajous(5, 4, radius=100)
    x, y, width, height = figure.bounds()
    for distance in (10, 30, 60):
        grown = paths.offset(figure, distance, linejoin="round").bounds()
        assert grown == pytest.approx((x - distance, y - distance, width + 2 * distance, height + 2 * distance), abs=0.05)


def test_a_line_is_moved_sideways_by_a_distance_a_run_or_a_function_of_the_way_along():
    line = Path.line(0, 0, 100, 0)
    assert paths.displace(line, 5) == Path.line(0, -5, 100, -5)
    assert paths.displace(line, [0, 10, 0]).points() == [(0, 0), (50, -10), (100, 0)]
    assert paths.displace(line, numpy.array([0, 10])) == Path.line(0, 0, 100, -10)
    assert paths.displace(line, lambda distance: -distance / 10) == Path.line(0, 0, 100, 10)
    asked = []
    paths.displace(line, lambda distance: asked.append(distance) or 0.0, step=30)
    assert asked == [0, 25, 50, 75, 100]
    wavy = paths.displace(shapes.circle(radius=50), lambda distance: 4 * math.sin(distance / 50 * 12))
    assert wavy.is_closed() and paths.crossings(wavy, width=1) == []
    reaches = [math.hypot(x, y) for x, y in wavy.points()]
    assert (min(reaches), max(reaches)) == (pytest.approx(46, abs=0.05), pytest.approx(54, abs=0.05))
    assert paths.displace(Path(), 3) == paths.displace(Path(), lambda distance: 3) == Path()


def test_a_waved_outline_is_moved_again_and_a_ring_keeps_both_its_edges():
    waved = paths.displace(shapes.circle(radius=80), lambda along: 6 * math.sin(along / 80 * 12))
    for across in (2, -2, lambda along: 2 * math.sin(along / 7)):
        again = paths.displace(waved, across)
        assert again.is_closed() and len(again.subpaths()) == 1
        assert again.area() == pytest.approx(waved.area() + (0 if callable(across) else across * waved.length()), rel=0.01)
    ring = shapes.circle(radius=50)
    ring.extend(shapes.circle(radius=30).reversed())
    moved = paths.displace(ring, lambda along: 3 * math.sin(along / 5))
    assert moved.is_closed()
    assert [each.area() for each in moved.subpaths()] == pytest.approx([each.area() for each in ring.subpaths()], rel=0.02)


def test_every_contour_of_a_letter_with_a_wave_along_it_is_kept():
    for letter, family in (("B", "serif"), ("b", "serif"), ("8", "Georgia"), ("B", "Times New Roman")):
        outline = layout(letter, font_family=family, font_size=200).outline()
        waved = paths.displace(outline, lambda along: 2 * math.sin(along * math.tau * 10 / outline.length()))
        for given, moved in zip(outline.subpaths(), waved.subpaths(), strict=True):
            assert moved.length() > 0.8 * given.length(), (letter, family)


def test_a_path_moved_to_one_place_has_no_length_and_goes_nowhere_sideways():
    for place in ((0, 0), (5, 5)):
        still = shapes.circle(radius=100).transformed(lambda x, y: place)
        assert still.length() == 0
        assert paths.displace(still, [1, -1, 2]) == Path()
    assert paths.displace(Path.circle(5, 5, 0), 3) == Path()


def test_a_curve_that_goes_back_along_itself_is_as_long_when_a_rule_leaves_it():
    back = Path.from_svg("M0 0 Q100 0 0 0")
    left = back.transformed(lambda x, y: (x, y))
    assert left.length() == pytest.approx(100, abs=0.01) and back.length() == pytest.approx(100, abs=0.01)
    assert left.transformed(lambda x, y: (x, y), step=1).length() == pytest.approx(100, abs=0.01)


def test_a_path_moved_sideways_is_cut_off_inside_a_corner_and_goes_round_it_outside():
    inner, outer = paths.displace(Path.rect(0, 0, 10, 10), -2), paths.displace(Path.rect(0, 0, 10, 10), 2)
    assert inner.is_closed() and inner.bounds() == pytest.approx((2, 2, 6, 6)) and len(inner.points()) == 4
    assert outer.area() == pytest.approx(180 + 4 * math.pi, rel=1e-3)


def test_a_knot_goes_over_and_under_itself_in_turn():
    turns = [step * math.tau / 200 for step in range(200)]
    knot = Path.polygon([(100 * (math.sin(turn) + 2 * math.sin(2 * turn)),
                          100 * (math.cos(turn) - 2 * math.cos(2 * turn))) for turn in turns])
    found = paths.crossings(knot, width=20)
    assert len(found) == 3
    passes = sorted((each.distance, over) for crossing in found
                    for each, over in ((crossing.over, True), (crossing.under, False)))
    assert [over for _, over in passes] in ([True, False] * 3, [False, True] * 3)
    for crossing in found:
        for each in (crossing.over, crossing.under):
            assert each.path == 0
            assert knot.point_at_length(each.distance)[:2] == pytest.approx(crossing.point, abs=0.05)
            assert each.share == pytest.approx(each.distance / knot.length())
            assert 40 < each.patch.length() < 90


def test_two_paths_say_which_is_over_and_where():
    across, down = Path.line(0, 0, 100, 0), Path.line(40, -30, 40, 30)
    [crossing] = paths.crossings(across, down, width=10)
    assert crossing.point == pytest.approx((40, 0))
    assert (crossing.over.path, crossing.over.distance) == (0, pytest.approx(40))
    assert (crossing.under.path, crossing.under.distance) == (1, pytest.approx(30))
    assert (crossing.first, crossing.second) == (crossing.over, crossing.under)
    assert (crossing.over.share, crossing.under.share) == (pytest.approx(0.4), pytest.approx(0.5))
    # The stretch runs past the area it is drawn inside, which is a little wider than the line.
    left, _, long, _ = crossing.over.patch.bounds()
    begins, _, wide, _ = crossing.under.area.bounds()
    assert left < begins < 35 and left + long > begins + wide > 45


def test_a_rule_says_what_the_lower_strand_does_at_each_crossing():
    rings = [shapes.circle(radius=50, x=x, y=y) for x, y in ((0, 0), (50, 0), (25, 40))]

    def orders(rule):
        return [crossing.order for crossing in paths.crossings(*rings, width=5, rule=rule)]

    found = paths.crossings(*rings, width=5)
    assert [crossing.index for crossing in found] == [0, 1, 2, 3, 4, 5]
    places = [(crossing.first.path, crossing.first.distance) for crossing in found]
    assert places == sorted(places) and all(crossing.first.path < crossing.second.path for crossing in found)
    turns = [crossing.order for crossing in found]
    assert orders(paths.alternate) == turns and turns[0] == "over"
    assert orders(paths.sequence("over", "under", "under")) == ["over", "under", "under"] * 2
    around = paths.pairs((0, 1), (1, 2), (2, 0))
    for crossing in paths.crossings(*rings, width=5, rule=around):
        assert crossing.under.path == (crossing.over.path + 1) % 3
    # Strands no pair names go over and under in turn, and a pinned crossing is as it is said.
    named = [crossing.order if {crossing.first.path, crossing.second.path} != {0, 1} else "under" for crossing in found]
    assert orders(paths.pairs((1, 0))) == named
    assert orders(paths.pinned({0: "under", 4: "over", 99: "over"}, around)) == ["under", *orders(around)[1:4], "over", orders(around)[5]]
    assert orders(paths.pinned({1: "over"})) == [turns[0], "over", *turns[2:]]
    # Any function of a crossing is one.
    assert orders(lambda crossing: "over" if crossing.point[1] < 0 else "under") == [
        "over" if crossing.point[1] < 0 else "under" for crossing in found]


def woven(strands, strokes, **options):
    pen = Graphics(100, 100)
    paths.weave(pen, strands, strokes, **options)
    return render_cpu(pen.finish(), 100, 100)


def test_a_weave_draws_the_strand_that_passes_over_whole_across_the_other():
    across, down = Path.line(0, 50, 100, 50), Path.line(50, 0, 50, 100)
    for rule, upper in (("over", "red"), ("under", "blue")):
        image = woven([across, down], [[("red", 10), ("black", 20)], [("blue", 10), ("black", 20)]],
                      rule=paths.sequence(rule))
        alone = Graphics(100, 100)
        alone.no_fill()
        for strand, color in sorted(((across, "red"), (down, "blue")), key=lambda each: each[1] == upper):
            alone.stroke([(color, 10), ("black", 20)])
            alone.path(strand)
        assert image == render_cpu(alone.finish(), 100, 100)


def test_a_weave_of_narrow_and_wide_strands_leaves_none_of_what_lies_beneath_showing():
    # Two wide bands with a narrow one through where they meet, each over the next.
    strands = [Path.line(0, 50, 100, 50), Path.line(50, 0, 50, 100), Path.line(0, 0, 100, 100)]
    image = woven(strands, [[("red", 24)], [("blue", 24)], [("lime", 4)]], rule=paths.pairs((1, 0), (0, 2), (2, 1)))
    shown = [image.pixel(x, y)[:3] for x in range(39, 61) for y in range(39, 61) if abs(x - y) > 4]
    assert set(shown) == {(0, 0, 255)}


def test_a_weave_that_is_refused_has_drawn_nothing():
    strands, strokes = [Path.line(0, 50, 100, 50), Path.line(50, 0, 50, 100)], [("gold", 10)]
    for given in (dict(stroke=[strokes, [("nocolor", 10)]]), dict(stroke=strokes, rule=lambda crossing: "up"),
                  dict(stroke=strokes, rule=lambda crossing: 1 / 0), dict(stroke=strokes, rule="over")):
        pen = Graphics(100, 100)
        with pytest.raises((ValueError, TypeError, ZeroDivisionError)):
            paths.weave(pen, strands, **given)
        assert not any(render_cpu(pen.finish(), 100, 100).rgba8()), given


def test_a_weave_of_strands_that_never_part_leaves_no_line_between_two_crossings():
    waves = [Path.polygon([(x, 50 + side * 3 * math.sin(x / 10)) for x in range(101)], False) for side in (-1, 1)]
    image = woven(waves, [("white", 14), ("black", 20)])
    # Down the middle of both only the band of one or the other is seen, but for the line where they change over.
    assert all(image.pixel(x, 50)[:3] == (255, 255, 255) for x in range(5, 95))


def test_a_weave_leaves_the_pen_as_it_was_and_takes_its_placement():
    pen = Graphics(100, 100)
    pen.stroke("red")
    pen.stroke_dasharray([3, 2])
    pen.translate(50, 0)
    paths.weave(pen, [Path.line(0, 50, 40, 50), Path.line(20, 0, 20, 100)], [("white", 10)])
    paths.weave(pen, [], [("white", 10)])
    image = render_cpu(pen.finish(), 100, 100)
    assert image.pixel(75, 50)[3] == 255 and image.pixel(25, 50)[3] == 0
    assert pen._state.stroke == "red" and pen._state.dash == (3, 2)


def test_paths_that_share_a_side_cross_only_where_one_goes_over_to_the_other_side():
    beside, through = Path.rect(10, 0, 10, 10), Path.polygon([(2, -5), (4, 0), (6, 0), (8, 5), (15, -5)])
    assert paths.crossings(ONE, beside, width=1) == []
    found = paths.crossings(ONE, through, width=1)
    assert len(found) == 2
    assert 4 <= found[0].point[0] <= 6 and found[0].point[1] == pytest.approx(0, abs=1e-9)
    assert found[1].point[0] == pytest.approx(10)
    assert [crossing.over.path for crossing in found] == [0, 1]


def test_what_is_cut_apart_goes_back_together_as_one():
    circle, cutter = Path.circle(23.15, 18.67, 14.16), Path.circle(52.9, 1.8, 34.2)
    for one, other in ((circle, cutter), (cutter, circle), (circle, STAR)):
        cut, shared = paths.subtract(one, other), paths.intersect(one, other)
        whole = paths.union(cut, shared)
        assert len(whole.subpaths()) == 1 and whole.area() == pytest.approx(abs(one.area()), rel=1e-4)
        assert paths.intersect(cut, other) == Path()


@pytest.mark.parametrize("call, words", [
    (lambda: paths.union(ONE, fill_rule="odd"), "not a fill rule"),
    (lambda: paths.union(ONE, OTHER, fill_rule=["nonzero"]), "one for each of the 2 paths"),
    (lambda: paths.offset(ONE, math.nan), "distance"),
    (lambda: paths.offset(ONE, 1, linejoin="square"), "not a join"),
    (lambda: paths.offset(ONE, 1, miterlimit=0), "miterlimit"),
    (lambda: paths.union(ONE, fill_rule=None), "None is not a fill rule"),
    (lambda: paths.crossings(ONE, width=0), "width"),
    (lambda: paths.crossings(ONE, OTHER, width=[1, 0]), "width"),
    (lambda: paths.crossings(ONE, OTHER, width=[1, 2, 3]), "one for each of the 2 paths"),
    (lambda: paths.crossings(ONE, OTHER, width=1, rule=lambda crossing: True), "'rule' says 'over' or 'under'"),
    (lambda: paths.displace(ONE, math.nan), "'across' takes a finite number"),
    (lambda: paths.displace(ONE, []), "'across' is one finite number or more"),
    (lambda: paths.displace(ONE, lambda distance: math.inf), "'across' takes a finite number"),
    (lambda: paths.displace(ONE, lambda distance: 1, step=0), "'step' is a distance above 0"),
    (lambda: paths.displace(ONE, 1, step=2), "'step' is how often a function"),
    (lambda: paths.sequence(), "'pattern' is one order or more"),
    (lambda: paths.sequence("over", "beneath"), "'pattern' says 'over' or 'under'"),
    (lambda: paths.pairs(0, 1), "'over' takes pairs"),
    (lambda: paths.pairs((0, -1)), "'over' takes pairs"),
    (lambda: paths.pairs((1, 1)), "does not pass over itself"),
    (lambda: paths.pairs((0, 1), (1, 0)), "each pass over the other"),
    (lambda: paths.pinned({0: "up"}), "'orders' says 'over' or 'under'"),
    (lambda: paths.weave(Graphics(9, 9), [ONE], []), "'stroke' is a list"),
    (lambda: paths.weave(Graphics(9, 9), [ONE], "red"), "'stroke' is a list"),
    (lambda: paths.weave(Graphics(9, 9), [ONE], [("red",)]), "'stroke' is a list"),
    (lambda: paths.weave(Graphics(9, 9), [ONE], [[("red", 1)], [("red", 1)]]), "1 of them, not 2"),
    (lambda: paths.weave(Graphics(9, 9), [ONE], [("red", 0)]), "the width a number above 0"),
])
def test_what_cannot_serve_is_refused_by_name(call, words):
    with pytest.raises(ValueError, match=words):
        call()


def test_what_a_rule_raises_is_raised_and_what_is_no_rule_is_refused():
    def rule(crossing):
        raise KeyError("mine")

    with pytest.raises(KeyError, match="mine"):
        paths.crossings(ONE, OTHER, width=1, rule=rule)
    for call in (lambda: paths.crossings(ONE, width=1, rule="over"), lambda: paths.pinned({}, "over")):
        with pytest.raises(TypeError, match="'rule' is a function of a crossing"):
            call()


def test_what_is_not_several_paths_is_refused_by_name():
    strokes = [("red", 1)]
    for name, call in (("strands", lambda: paths.weave(Graphics(9, 9), ONE, strokes)),
                       ("strands", lambda: paths.weave(Graphics(9, 9), [ONE, 3], strokes)),
                       ("paths", lambda: paths.union([ONE, OTHER])), ("orders", lambda: paths.pinned(["over"]))):
        with pytest.raises(TypeError, match=f"'{name}'"):
            call()


def test_an_array_of_ends_is_a_path_of_separate_lines():
    rows = [(0, 1, 2, 3), (4, 5, 6, 7.5)]
    meant = Path.from_svg("M0 1L2 3M4 5L6 7.5")
    pairs = [((0, 1), (2, 3)), ((4, 5), (6, 7.5))]
    array = numpy.array(rows)
    assert Path.lines(rows) == Path.lines(pairs) == Path.lines(array) == Path.lines(numpy.array(pairs)) == meant
    assert Path.lines(array.astype(numpy.float32)) == meant
    # One laid out down its columns, and one of whole numbers.
    assert Path.lines(numpy.asfortranarray(array)) == meant == Path.lines((array * 2).astype(int)).transformed((0.5, 0, 0, 0.5, 0, 0))
    assert len(meant.subpaths()) == 2 and not meant.is_closed()
    for empty in ([], numpy.empty((0, 4)), numpy.empty((0, 2, 2))):
        assert Path.lines(empty) == Path()
    for wrong, error in ((numpy.zeros((4, 3)), ValueError), (numpy.zeros(4), ValueError), ([(1, 2)], TypeError), ("ends", TypeError)):
        with pytest.raises(error, match=r"'ends' is an array of \(x0, y0, x1, y1\)"):
            Path.lines(wrong)
    with pytest.raises(ValueError, match="'ends' is a finite number"):
        Path.lines([(0, 0, 1, float("nan"))])


def test_a_path_says_what_is_inside_it_and_where_on_it_is_nearest():
    ring = Path.from_svg("M0 0H20V20H0Z M5 5H15V15H5Z")
    assert ring.contains(10, 10) and not ring.contains(10, 10, "evenodd")
    assert ring.contains(2, 2, fill_rule="evenodd") and ring.contains(20, 10) and not ring.contains(21, 10)
    assert shapes.star(5, radius=10).contains(0, 0)
    assert ring.nearest(23, 6) == (20, 6, 26, 3)
    x, y, distance, gap = Path.circle(0, 0, 10).nearest(0, 14)
    assert (x, y, gap) == pytest.approx((0, 10, 4), abs=0.01)
    assert Path.circle(0, 0, 10).point_at_length(distance)[:2] == pytest.approx((x, y), abs=0.01)
    with pytest.raises(ValueError, match="'inside' is not a fill rule: use nonzero or evenodd"):
        ring.contains(1, 1, "inside")
    with pytest.raises(ValueError, match="an empty path has no place nearest"):
        Path().nearest(0, 0)
    for ask in (ring.contains, ring.nearest):
        with pytest.raises(ValueError, match="'y' is a finite number"):
            ask(0, math.inf)


def test_an_area_moved_past_its_middle_is_gone_and_one_moved_far_out_has_no_hole():
    circle = Path.circle(0, 0, 1)
    assert paths.offset(circle, -1.5) == paths.offset(circle, -3) == Path()
    for distance in (3, 10):
        grown = paths.offset(circle, distance)
        assert len(grown.subpaths()) == 1 and grown.area() == pytest.approx(math.pi * (1 + distance) ** 2, rel=1e-4)


def test_a_point_beside_a_cubic_that_loops_is_inside_where_it_is_filled():
    for data in ("M10 10C10 0 80 20 60 70Z", "M0 40C0 0 60 10 50 70Z", "M70 10C20 60 0 80 50 70Z"):
        path = Path.from_svg(data)
        graphics = Graphics(90, 90)
        graphics.no_stroke()
        graphics.fill("white")
        graphics.path(path)
        drawn = render_cpu(graphics.finish(), 90, 90)
        for x in range(90):
            for y in range(90):
                alpha = drawn.pixel(x, y)[3]
                if alpha in (0, 255):
                    assert path.contains(x + 0.5, y + 0.5) == (alpha == 255), (data, x, y)


def test_a_corner_is_where_a_path_turns_by_more_than_an_angle_or_one_curve_joins_two_lines():
    found = paths.corners(Path.rect(0, 0, 40, 20))
    assert [(corner.point, corner.distance, corner.length) for corner in found] == [
        ((0, 0), 0, 0), ((40, 0), 40, 0), ((40, 20), 60, 0), ((0, 20), 100, 0)]
    assert all(corner.turn == pytest.approx(math.pi / 2) for corner in found)
    assert (found[1].before, found[1].after) == pytest.approx((0, math.pi / 2))

    # A rounded one is the whole of its curve, spoken of by the middle of that.
    rounded = paths.corners(Path.rounded_rect(0, 0, 100, 100, 10))
    assert len(rounded) == 4 and all(corner.length == pytest.approx(math.pi * 5, rel=1e-3) for corner in rounded)
    assert all(corner.turn == pytest.approx(math.pi / 2) for corner in rounded)
    assert paths.corners(Path.circle(0, 0, 10)) == []

    # The ends of an open path are none, and one that turns to the left turns by less than 0.
    open_path = Path.polygon([(0, 0), (10, 0), (10, -10)], closed=False)
    assert [corner.turn for corner in paths.corners(open_path)] == [pytest.approx(-math.pi / 2)]


def test_how_far_a_path_must_turn_for_a_corner_is_the_callers_to_say():
    twelve = shapes.regular_polygon(12, radius=50)
    assert paths.corners(twelve, threshold_angle="31deg") == [] and len(paths.corners(twelve, threshold_angle="29deg")) == 12
    assert paths.around_corners(twelve, 2, threshold_angle="31deg") == []


def test_the_stretches_near_a_corner_are_in_order_and_apart_and_two_round_the_start_of_a_closed_path():
    square = Path.rect(0, 0, 40, 40)
    assert paths.around_corners(square, 5) == [(0, 5), (35, 45), (75, 85), (115, 125), (155, 160)]
    assert paths.around_corners(square, 20) == [(0, 160)]
    assert paths.around_corners(Path.circle(0, 0, 10), 5) == []
    # What follows the first of several subpaths is as far along as the whole path counts it.
    both = Path.rect(0, 0, 40, 40)
    both.extend(Path.polygon([(0, 0), (30, 0), (30, 30)], closed=False))
    assert paths.around_corners(both, 5)[-1] == (185, 195) and paths.corners(both)[-1].point == (30, 0)
    with pytest.raises(ValueError, match="'reach'"):
        paths.around_corners(square, -1)


def test_a_turn_that_is_nothing_is_no_corner_and_an_angle_no_turn_can_be_is_refused():
    assert paths.corners(Path.circle(0, 0, 9), threshold_angle=0) == []
    assert len(paths.corners(Path.rounded_rect(0, 0, 50, 50, 9), threshold_angle=0)) == 4
    for refused in ("-10deg", 30):
        with pytest.raises(ValueError, match="from 0 to half a turn"):
            paths.corners(Path.circle(0, 0, 9), threshold_angle=refused)
