import itertools
import math
import random
import re

import pytest

from sigil import Path, arrange, route, shapes
from sigil.elements import Tree, box

LEFT, RIGHT = (0, 0, 80, 40), (200, 120, 80, 40)
SIDES = {"top": (0, -1), "right": (1, 0), "bottom": (0, 1), "left": (-1, 0)}


def corners(path: Path) -> list[tuple[float, float]]:
    """The points a path of straight lines goes through."""
    numbers = [float(number) for number in re.findall(r"-?[\d.]+(?:e-?\d+)?", path.to_svg())]
    return list(zip(numbers[::2], numbers[1::2]))


def flat(points) -> list[float]:
    return [number for point in points for number in point]


def ends(path: Path) -> tuple[arrange.Placement, arrange.Placement]:
    return arrange.on_path(path, 0), arrange.on_path(path, "100%")


# Curves through points.


def test_a_curve_passes_through_every_point_and_closes_when_asked():
    points = [(0, 0), (40, 60), (90, 10), (95, 12), (200, 80)]
    for closed in (False, True):
        curve = shapes.curve(points, closed=closed)
        assert curve.to_svg().endswith("Z") == closed
        assert max(math.dist(arrange.nearest(curve, x, y)[:2], (x, y)) for x, y in points) < 1e-3
    first, last = ends(shapes.curve(points))
    assert (*first[:2], *last[:2]) == pytest.approx((0, 0, 200, 80), abs=1e-3)


def test_a_curve_through_even_points_runs_parallel_to_the_line_between_a_points_neighbours():
    # The handles of a Catmull-Rom curve are a sixth of the way between the neighbours.
    square = [(0, 0), (60, 0), (60, 60), (0, 60)]
    assert flat(corners(shapes.curve(square, closed=True))[1:4]) == pytest.approx([10, -10, 50, -10, 60, 0])


def test_tension_pulls_a_curve_to_the_straight_lines_between_its_points():
    points = [(0, 0), (40, 60), (90, 10), (200, 80)]
    lengths = [shapes.curve(points, tension=tension).length() for tension in (-0.5, 0, 0.5, 1)]
    assert lengths == sorted(lengths, reverse=True)
    assert shapes.curve(points, tension=1) == Path.polygon(points, closed=False)


def test_a_curve_makes_no_loop_between_points_however_unevenly_they_lie():
    # Two points close together between far ones, where a curve of even pace would turn back on itself.
    curve = shapes.curve([(0, 0), (100, 0), (101, 4), (200, 4)])
    trail = [curve.point_at_length(curve.length() * step / 500)[:2] for step in range(501)]

    def side(start, end, point):
        return (end[0] - start[0]) * (point[1] - start[1]) - (end[1] - start[1]) * (point[0] - start[0])

    runs = list(zip(trail, trail[1:]))
    assert [(one, other) for index, one in enumerate(runs) for other in runs[index + 2:]
            if side(*one, other[0]) * side(*one, other[1]) < 0 and side(*other, one[0]) * side(*other, one[1]) < 0] == []


def test_a_curve_through_few_or_repeated_points_is_drawn_for_what_is_there():
    assert shapes.curve([]) == Path()
    assert shapes.curve([(1, 2)]).length() == 0
    assert shapes.curve([(0, 0), (3, 4)]) == Path.line(0, 0, 3, 4)
    points = [(0, 0), (40, 60), (90, 10)]
    assert shapes.curve([points[0], *points, points[-1]]) == shapes.curve(points)
    assert shapes.curve([*points, points[0]], closed=True) == shapes.curve(points, closed=True)


def test_the_nearest_place_on_a_path_is_found_and_faces_along_it():
    assert arrange.nearest(Path.line(0, 0, 100, 0), 30, 50) == pytest.approx((30, 0, 0), abs=1e-3)
    assert arrange.nearest(Path.line(0, 0, 100, 0), 150, 50)[:2] == (100, 0)
    assert arrange.nearest(Path.circle(0, 0, 50), 0, 80) == pytest.approx((0, 50, math.pi), abs=1e-2)
    assert arrange.nearest(Path.line(0, 0, 100, 0), 30, 50, offset_rotate=2).angle == 2


# Wires.


def test_a_wire_joins_the_sides_that_face_each_other():
    facing = {(200, 10, 80, 40): ((80, 20), (200, 30)), (-200, 10, 80, 40): ((0, 20), (-120, 30)),
              (10, 200, 80, 40): ((40, 40), (50, 200)), (10, -200, 80, 40): ((40, 0), (50, -160))}
    for target, (start, end) in facing.items():
        for kind in ("elbow", "curve"):
            first, last = ends(route.wire(LEFT, target, kind=kind))
            assert (first[:2], last[:2]) == (start, end), (target, kind)


def test_an_elbow_turns_midway_or_once_by_the_sides_it_is_told():
    assert corners(route.wire(LEFT, RIGHT)) == [(80, 20), (140, 20), (140, 140), (200, 140)]
    assert corners(route.wire(LEFT, RIGHT, target_side="top")) == [(80, 20), (240, 20), (240, 120)]
    assert corners(route.wire(LEFT, RIGHT, source_side="bottom", target_side="left")) == [
        (40, 40), (40, 140), (200, 140)]
    assert corners(route.wire(LEFT, (200, 0, 80, 40))) == [(80, 20), (200, 20)]


def test_an_elbow_goes_round_both_rectangles_whichever_sides_it_is_told():
    chance = random.Random(4)
    failures = []
    for _ in range(150):
        one, other = ((chance.uniform(0, 400), chance.uniform(0, 400), chance.uniform(10, 120), chance.uniform(10, 120))
                      for _ in range(2))
        apart = max(other[0] - one[0] - one[2], one[0] - other[0] - other[2], other[1] - one[1] - one[3],
                    one[1] - other[1] - other[3])
        if apart < 1:
            continue
        for leaves, enters in itertools.product(SIDES, SIDES):
            run = corners(route.wire(one, other, source_side=leaves, target_side=enters))
            level = all(x0 == x1 or y0 == y1 for (x0, y0), (x1, y1) in zip(run, run[1:]))
            inside = any(min(x0, x1) < x + width - 1e-3 and max(x0, x1) > x + 1e-3
                         and min(y0, y1) < y + height - 1e-3 and max(y0, y1) > y + 1e-3
                         for (x0, y0), (x1, y1) in zip(run, run[1:]) for x, y, width, height in (one, other))
            out = (run[1][0] - run[0][0]) * SIDES[leaves][0] + (run[1][1] - run[0][1]) * SIDES[leaves][1]
            back = (run[-2][0] - run[-1][0]) * SIDES[enters][0] + (run[-2][1] - run[-1][1]) * SIDES[enters][1]
            if not level or inside or out <= 0 or back <= 0:
                failures.append((one, other, leaves, enters))
    assert failures == []


def test_a_corner_radius_rounds_every_turn_no_further_than_its_runs_allow():
    sharp = route.wire(LEFT, RIGHT)
    # Each turn of a quarter of a circle saves this much of its radius.
    saved = 2 - math.pi / 2
    assert route.wire(LEFT, RIGHT, corner_radius=10).length() == pytest.approx(sharp.length() - 2 * saved * 10, abs=0.05)
    assert route.wire(LEFT, RIGHT, corner_radius=1e6).length() == pytest.approx(sharp.length() - 2 * saved * 60, abs=0.2)
    # A turn that takes the whole of the last run still faces into the box.
    assert ends(route.wire(LEFT, RIGHT, corner_radius=1e6))[1].angle == pytest.approx(0, abs=0.02)


def test_a_curve_leaves_and_enters_square_to_its_sides():
    for leaves, enters in itertools.product(SIDES, SIDES):
        first, last = ends(route.wire(LEFT, RIGHT, kind="curve", source_side=leaves, target_side=enters))
        assert (math.cos(first.angle), math.sin(first.angle)) == pytest.approx(SIDES[leaves], abs=0.02)
        assert (-math.cos(last.angle), -math.sin(last.angle)) == pytest.approx(SIDES[enters], abs=0.02)


def test_a_straight_wire_and_an_arc_run_from_middle_to_middle_and_show_between_the_boxes():
    line = corners(route.wire((0, 0, 40, 40), (100, 100, 40, 40), kind="straight"))
    assert flat(line) == pytest.approx([40, 40, 100, 100])
    level = (0, 0, 40, 40), (200, 0, 40, 40)
    up, down = (route.wire(*level, kind="arc", bend=bend).bounds() for bend in (0.2, -0.2))
    # Bowed clockwise from left to right is bowed upwards, by its share of the length.
    assert up[1] == pytest.approx(20 - 0.2 * 200,
                                  abs=0.01) and sum(down[1::2]) == pytest.approx(20 + 0.2 * 200, abs=0.01)
    for end, (x, y, width, height) in zip(ends(route.wire(*level, kind="arc")), level):
        assert max(abs(end.x - x - width / 2) / width, abs(end.y - y - height / 2) / height) == pytest.approx(0.5)
    assert route.wire(*level, kind="arc", bend=0).length() == route.wire(*level, kind="straight").length() == 160


def test_a_gap_keeps_a_wire_clear_of_both_boxes():
    for kind, bare in (("elbow", 120), ("curve", 120), ("straight", 120)):
        assert route.wire(LEFT, (200, 0, 80, 40), kind=kind, gap=6).length() == pytest.approx(bare - 12)


def test_boxes_that_overlap_are_joined_by_something_that_has_a_place_on_it():
    for kind in ("elbow", "curve", "straight", "arc"):
        for target in (LEFT, (20, 10, 80, 40), (10, 10, 20, 20)):
            first, last = ends(route.wire(LEFT, target, kind=kind))
            assert all(map(math.isfinite, (*first, *last))), (kind, target)


def test_a_rectangle_is_four_numbers_or_a_rectangle_and_a_placed_element_is_refused_with_what_to_ask():
    tree = Tree(400, 200, padding=20)
    tree.render([box(key="one", width=80, height=40),
                 box(box(key="other", width=80, height=40, margin_left=200), padding=10)])
    wanted = route.wire((20, 20, 80, 40), (230, 70, 80, 40))
    assert route.wire(tree.bounds("one"), arrange.Rectangle(230, 70, 80, 40)) == wanted
    assert route.wire([20, 20, 80, 40], tree.bounds("other")) == wanted
    with pytest.raises(TypeError, match=r"^'source' is a rectangle, .* such as tree\.bounds\(key\), not <placed"):
        route.wire(tree.find("one"), tree.bounds("other"))


def test_a_wrong_word_or_a_missing_box_is_named():
    with pytest.raises(TypeError, match="'target' is a rectangle"):
        route.wire(LEFT, None)
    with pytest.raises(ValueError, match="'zigzag' is not a kind"):
        route.wire(LEFT, RIGHT, kind="zigzag")
    with pytest.raises(ValueError, match="'middle' is not a side"):
        route.wire(LEFT, RIGHT, kind="straight", source_side="middle")


def test_every_kind_of_wire_has_a_length_however_its_boxes_lie():
    boxes = {"the same": (0, 0, 80, 40), "touching": (80, 0, 80, 40), "overlapping": (30, 10, 80, 40),
             "inside": (20, 10, 10, 10), "a point": (40, 20, 0, 0)}
    for name, other in boxes.items():
        for kind in ("elbow", "curve", "straight", "arc"):
            assert math.isfinite(route.wire(LEFT, other, kind=kind).length()), (name, kind)


def test_a_clearance_is_how_far_a_wire_that_goes_round_stays_from_the_boxes():
    for clearance in (10, 35):
        turns = corners(route.wire(LEFT, RIGHT, source_side="left", clearance=clearance))
        assert min(x for x, _ in turns) == LEFT[0] - clearance


# Through a run of stops.

STOPS = [(0, 0), (100, 30), (100, 130), (20, 130)]


def test_a_run_goes_through_its_stops_straight_or_by_runs_across_down_and_at_45_degrees():
    assert corners(route.through(STOPS)) == STOPS
    run = corners(route.through(STOPS, kind="octilinear"))
    assert [stop for stop in STOPS if stop not in run] == [] and run[1] == (30, 30)
    for (x0, y0), (x1, y1) in zip(run, run[1:]):
        assert x0 == x1 or y0 == y1 or abs(x1 - x0) == abs(y1 - y0)
    # A stop is a point, or a box at its middle.
    assert route.through([(5, 5), arrange.Rectangle(0, 80, 20, 20)]) == Path.line(5, 5, 10, 90)
    assert route.through([]) == Path() and route.through([(1, 2)]).length() == 0


def test_a_corner_radius_rounds_a_turn_of_any_angle_by_that_circle():
    rounded = route.through([(0, 0), (100, 0), (50, 80)], corner_radius=12)
    turn = math.pi - math.atan2(80, 50)
    # The circle that touches both runs has its centre on the line that halves the corner.
    center = 100 - 12 * math.tan(turn / 2), 12
    length = rounded.length()
    places = [rounded.point_at_length(length * index / 400)[:2] for index in range(401)]
    assert min(math.dist(center, place) for place in places) == pytest.approx(12, abs=2e-2)
    assert max(x for x, _ in places) < 100


def test_two_stops_equally_far_from_a_centre_are_joined_round_it_the_short_way():
    around = route.through([(60, 50), (50, 60), (50, 90), (50, 10)], around=(50, 50))
    length = 10 * math.pi / 2 + 30 + 40 * math.pi
    assert around.length() == pytest.approx(length, abs=5e-2)
    quarter = around.point_at_length(10 * math.pi / 4)[:2]
    assert quarter == pytest.approx((50 + 10 * math.sqrt(0.5), 50 + 10 * math.sqrt(0.5)), abs=1e-2)
    # Half way round either way is as short, and goes clockwise.
    assert around.point_at_length(length - 20 * math.pi)[:2] == pytest.approx((10, 50), abs=5e-2)
