import cmath
import math
import re

import pytest

from sigil import Graphics, Path, Transform, arrange, shapes

LINE = Path.line(0, 0, 100, 0)
SQUARE = Path.rect(0, 0, 100, 100)  # 400 round, clockwise from its top left corner


def near(places, expected):
    assert [tuple(place) for place in places] == [pytest.approx(place, abs=1e-6) for place in expected]


def points(places):
    return [(round(place.x, 6), round(place.y, 6)) for place in places]


def test_a_distance_along_a_path_is_a_length_or_a_share_held_at_open_ends_and_going_round_a_closed_path():
    cases = [
        (LINE, 25, (25, 0)), (LINE, "25%", (25, 0)), (LINE, "25px", (25, 0)),
        (LINE, -10, (0, 0)), (LINE, "130%", (100, 0)),
        (SQUARE, 150, (100, 50)), (SQUARE, "100%", (0, 0)), (SQUARE, 450, (50, 0)), (SQUARE, "-12.5%", (0, 50)),
    ]
    assert points(arrange.on_path(path, distance) for path, distance, _ in cases) == [point for *_, point in cases]


def test_a_place_turns_as_offset_rotate_says():
    # Half way down the square's right side the path runs down: a quarter turn.
    quarter = math.pi / 2
    cases = {
        "auto": quarter, "reverse": quarter + math.pi, "auto 45deg": quarter * 1.5, "45deg auto": quarter * 1.5,
        "reverse -180deg": quarter, "30deg": math.pi / 6, "0.25turn": quarter, 0: 0.0, 1.5: 1.5,
    }
    for value, angle in cases.items():
        assert arrange.on_path(SQUARE, 150, offset_rotate=value).angle == pytest.approx(angle), value
        # A ring says the same where it runs the same way: at three o'clock.
        assert arrange.on_ring(0, 0, 50, 0, offset_rotate=value).angle == pytest.approx(angle), value


def test_a_count_occupies_both_ends_of_a_path_and_stops_short_of_the_start_of_a_closed_one():
    near(arrange.along(LINE, 5), [(0, 0, 0), (25, 0, 0), (50, 0, 0), (75, 0, 0), (100, 0, 0)])
    assert points(arrange.along(SQUARE, 4)) == [(0, 0), (100, 0), (100, 100), (0, 100)]
    assert points(arrange.along(LINE, 1)) == [(0, 0)]
    assert arrange.along(LINE, 0) == []


def test_a_part_of_a_path_is_dealt_over_from_its_start_to_its_end():
    assert points(arrange.along(LINE, 3, start=20, end="60%")) == [(20, 0), (40, 0), (60, 0)]
    # Half of a closed path has two ends of its own; once round it from elsewhere has none.
    assert points(arrange.along(SQUARE, 3, end="50%")) == [(0, 0), (100, 0), (100, 100)]
    assert points(arrange.along(SQUARE, 4, start="12.5%", end="112.5%")) == [(50, 0), (100, 50), (50, 100), (0, 50)]
    # Backwards, each still faces the way the path runs.
    near(arrange.along(LINE, 3, start="100%", end=0), [(100, 0, 0), (50, 0, 0), (0, 0, 0)])


def test_a_spacing_places_one_every_so_far_and_none_twice():
    assert points(arrange.along(LINE, spacing=40)) == [(0, 0), (40, 0), (80, 0)]
    assert points(arrange.along(LINE, spacing="50%")) == [(0, 0), (50, 0), (100, 0)]
    assert points(arrange.along(LINE, spacing=40, start=100, end=0)) == [(100, 0), (60, 0), (20, 0)]
    assert points(arrange.along(SQUARE, spacing=100)) == [(0, 0), (100, 0), (100, 100), (0, 100)]
    assert len(arrange.along(SQUARE, spacing=150)) == 3
    # A step that no binary fraction holds still reaches the end.
    assert len(arrange.along(Path.line(0, 0, 1, 0), spacing=0.1)) == 11


def test_a_closed_curve_is_closed_at_every_size():
    closed = {f"circle of {radius}": shapes.circle(radius=radius) for radius in (0.5, *range(1, 301))}
    closed |= {"ellipse": shapes.ellipse(radius_x=36, radius_y=11), "blob": shapes.blob(3, radius=0.2),
               "rounded rectangle": shapes.xywh(500, 300, 40, 20, corner_radius=10)}
    for name, path in closed.items():
        length = path.length()
        dealt = arrange.along(path, 8)
        expected = [path.point_at_length(length * index / 8)[:2] for index in range(8)]
        assert [place[:2] for place in dealt] == [pytest.approx(point, abs=1e-6) for point in expected], name
        assert arrange.on_path(path, "110%") == pytest.approx(arrange.on_path(path, "10%"), abs=1e-6), name
    # An arc that all but closes is open.
    assert arrange.on_path(shapes.sector(end="359deg", inner_radius=1, radius=50), "110%")[:2] == pytest.approx(
        (50 * math.cos(math.radians(359)), 50 * math.sin(math.radians(359))), abs=1e-2)


def test_the_nearest_place_is_the_nearest_of_every_turn_corner_and_subpath():
    letters = Path()
    for column in range(12):
        letters.extend(shapes.star(6, x=column * 50, radius=20, inner_radius=0.3))
        letters.extend(shapes.circle(x=column * 50, y=-30, radius=1))
    paths = {"spiral": shapes.spiral(15, radius=100), "star": shapes.star(24, radius=100), "many": letters,
             "line": LINE, "circle": shapes.circle(radius=60)}
    for name, path in paths.items():
        left, top, width, height = path.bounds()
        length = path.length()
        places = [path.point_at_length(length * index / 12000)[:2] for index in range(12001)]
        for index in range(24):
            point = (left - 9 + (width + 18) * (index * 0.618 % 1), top - 9 + (height + 18) * index / 23)
            found = math.dist(arrange.nearest(path, *point)[:2], point)
            assert found <= min(math.dist(place, point) for place in places) + 1e-4, (name, point)


def test_a_path_that_repeats_a_point_or_has_shrunk_to_one_still_has_places():
    repeated = Path.polygon([(5, 5), (5, 5), (15, 5)], closed=False)
    near(arrange.along(repeated, 2), [(5, 5, 0), (15, 5, 0)])
    near(arrange.along(Path.line(3, 4, 3, 4), 2), [(3, 4, 0), (3, 4, 0)])
    moved = Path()
    moved.move_to(3, 4)
    near([arrange.on_path(moved, "50%"), arrange.nearest(moved, 9, 9), *arrange.along(moved, 2)], [(3, 4, 0)] * 4)
    assert arrange.along(moved, 0) == arrange.along(Path(), 0) == []


def test_a_ring_runs_clockwise_from_twelve_with_each_place_upright_to_the_centre():
    quarter = math.pi / 2
    near(arrange.ring(10, 20, 50, 4),
         [(10, -30, 0), (60, 20, quarter), (10, 70, math.pi), (-40, 20, -quarter)])
    for place in arrange.ring(10, 20, 50, 7):
        assert place.transform.apply(0, 50) == pytest.approx((10, 20))


def test_a_ring_between_two_angles_has_a_place_at_both_and_stands_where_ticks_do():
    assert points(arrange.ring(0, 0, 10, 3, start=0, end="180deg")) == [(10, 0), (0, 10), (-10, 0)]
    backwards = arrange.ring(0, 0, 10, 4, start=0, end="-1turn")
    assert points(backwards) == [(10, 0), (0, -10), (-10, 0), (0, 10)]
    assert backwards[0].angle == pytest.approx(math.pi / 2)
    # Each tick is a line out to the ring, so the ends of the lines are the places.
    for angles in ({}, {"start": 0.3}, {"start": 0.3, "end": 2}, {"start": 2, "end": "20deg"}):
        written = re.findall(r"L([-\d.e]+),([-\d.e]+)", shapes.ticks(7, radius=40, **angles).to_svg())
        assert [pytest.approx((float(x), float(y)), abs=1e-6) for x, y in written] == [
            place[:2] for place in arrange.ring(0, 0, 40, 7, **angles)], angles


def test_two_radii_make_an_ellipse_whose_places_face_along_it():
    ellipse = arrange.ring(0, 0, (80, 30), 8)
    assert points(ellipse)[::2] == [(0, -30), (80, 0), (0, 30), (-80, 0)]
    ahead = arrange.ring(0, 0, (80, 30), 8, start=-math.pi / 2 + 1e-6)
    for place, further in zip(ellipse, ahead):
        travelled = math.atan2(further.y - place.y, further.x - place.x)
        assert math.remainder(place.angle - travelled, math.tau) == pytest.approx(0, abs=1e-4)


def test_cells_fill_a_rectangle_with_the_gaps_between_them():
    grid = arrange.cells(10, 20, 100, 50, columns=3, rows=2, gap=5, row_gap=10)
    assert grid[0] == (10, 20, 30, 20) and grid[1].x == 45 and grid[3] == (10, 50, 30, 20)
    assert (grid[-1].x + grid[-1].width, grid[-1].y + grid[-1].height) == (110, 70)
    assert grid[4].center == (60, 60, 0)
    # A block of cells takes in the gaps it crosses, from whichever corners it is given.
    assert grid[0].union(grid[4]) == grid[3].union(grid[1]) == (10, 20, 65, 50)


def test_a_drawing_made_round_the_origin_is_drawn_at_a_placement():
    place = arrange.on_ring(100, 100, 50, 0)
    placed, by_hand = Graphics(200, 200), Graphics(200, 200)
    placed.apply(place.transform)
    by_hand.translate(150, 100)
    by_hand.rotate(math.pi / 2)
    assert placed.transform.coefficients == pytest.approx(by_hand.transform.coefficients)
    assert isinstance(place.transform, Transform)


def test_what_cannot_be_arranged_is_refused_where_it_is_written():
    refused = [
        (TypeError, lambda: arrange.along(LINE)),
        (TypeError, lambda: arrange.along(LINE, 3, spacing=10)),
        (ValueError, lambda: arrange.along(LINE, spacing=0)),
        (ValueError, lambda: arrange.along(LINE, -1)),
        (ValueError, lambda: arrange.along(Path(), 3)),
        (ValueError, lambda: arrange.on_path(LINE, "half")),
        (ValueError, lambda: arrange.on_path(LINE, 0, offset_rotate="sideways")),
        (ValueError, lambda: arrange.on_path(LINE, 0, offset_rotate="auto reverse")),
        (ValueError, lambda: arrange.on_path(LINE, 0, offset_rotate="")),
        (ValueError, lambda: arrange.cells(0, 0, 10, 10, columns=0)),
        (ValueError, lambda: arrange.cells(0, 0, 10, 10, columns=3, gap=6)),
    ]
    for problem, call in refused:
        with pytest.raises(problem):
            call()


def test_a_gap_said_for_columns_or_rows_alone_stands_in_for_the_one_said_for_both():
    held = arrange.cells(0, 0, 100, 100, columns=2, rows=2, gap=10, column_gap=20)
    assert held == [(0, 0, 40, 45), (60, 0, 40, 45), (0, 55, 40, 45), (60, 55, 40, 45)]
    assert arrange.cells(0, 0, 100, 100, columns=2, rows=2, row_gap=10)[3] == (50, 55, 50, 45)


def test_points_are_contained_in_a_rectangle_in_their_own_proportions():
    numpy = pytest.importorskip("numpy")
    corners = [(0, 0), (4, 0), (4, 2)]
    assert arrange.contain(corners, 0, 0, 100, 100).tolist() == [[0, 25], [100, 25], [100, 75]]
    assert arrange.contain(corners, 10, 20, 100, 100, padding=30).tolist() == [[40, 60], [80, 60], [80, 80]]
    # A cell is a rectangle, and lines keep their rows of four.
    lines = numpy.array([(0, 0, 4, 0), (4, 0, 4, 2)])
    fitted = arrange.contain(lines, *arrange.cells(0, 0, 200, 50, columns=2)[1])
    assert fitted.tolist() == [[100, 0, 200, 0], [200, 0, 200, 50]]
    # A part lands where it lies in the whole.
    assert arrange.contain([(2, 1)], 0, 0, 100, 100, of=lines).tolist() == [[50, 50]]
    # A line with no height fits by its width, and one point is centred.
    assert arrange.contain([(0, 5), (2, 5)], 0, 0, 10, 10).tolist() == [[0, 5], [10, 5]]
    assert arrange.contain([(9, 9)], 0, 0, 10, 10).tolist() == [[5, 5]]
    assert len(arrange.contain(numpy.empty((0, 2)), 0, 0, 10, 10, of=lines)) == 0
    for refused in (lambda: arrange.contain([(1, 2, 3)], 0, 0, 9, 9),
                    lambda: arrange.contain(corners, 0, 0, 9, 9, padding=5),
                    lambda: arrange.contain([(1, math.nan)], 0, 0, 9, 9)):
        with pytest.raises(ValueError):
            refused()


def walked(word, angle):
    """The lines and places of a turtle's word, read one letter at a time."""
    at, facing, remembered, lines, places = 0j, -1j, [], [], []
    for index, letter in enumerate(word):
        if letter in "Ff":
            if letter == "F":
                lines.append((at.real, at.imag, (at + facing).real, (at + facing).imag, index))
            at += facing
        elif letter in "+-|":
            facing *= cmath.rect(1, {"+": angle, "-": -angle, "|": math.pi}[letter])
        elif letter == "[":
            remembered.append((at, facing))
        elif letter == "]":
            at, facing = remembered.pop()
        else:
            places.append((at.real, at.imag, index))
    return lines, places


def test_a_turtle_steps_turns_and_returns_as_its_word_says():
    numpy = pytest.importorskip("numpy")
    # Up, then right, and back to the fork before the last step.
    walk = arrange.turtle("F[+FA]F", "90deg")
    assert walk.lines == pytest.approx(numpy.array([(0, 0, 0, -1), (0, -1, 1, -1), (0, -1, 0, -2)]), abs=1e-12)
    assert walk.line_letters.tolist() == [0, 3, 6] and walk.place_letters.tolist() == [4]
    assert walk.places == pytest.approx(numpy.array([(1, -1)])) and walk.angles == pytest.approx([0], abs=1e-12)
    tree = "F"
    for _ in range(3):
        tree = tree.translate(str.maketrans({"F": "FF+[+F-fX-F|F]-[-F+[F]Y+F]"}))
    for angle in (0.4, 1.3):
        lines, places = walked(tree, angle)
        walk = arrange.turtle(tree, angle)
        assert numpy.column_stack([walk.lines, walk.line_letters]) == pytest.approx(numpy.array(lines), abs=1e-8)
        assert numpy.column_stack([walk.places, walk.place_letters]) == pytest.approx(numpy.array(places), abs=1e-8)


def test_a_turtle_reads_any_letters_as_steps_and_refuses_a_word_it_cannot_follow():
    pytest.importorskip("numpy")
    assert arrange.turtle("G+F", "90deg", start=0, forward="FG").lines == pytest.approx(
        arrange.turtle("F+F", "90deg", start=0).lines)
    empty = arrange.turtle("", 1)
    assert empty.lines.shape == (0, 4) and empty.places.shape == (0, 2)
    assert arrange.turtle("AB", 1).places.tolist() == [[0, 0], [0, 0]]
    for word in ("F]", "[F", "][", "[]][", "F]["):
        with pytest.raises(ValueError, match="brackets of a turtle's word are not in pairs"):
            arrange.turtle(word, 1)
    with pytest.raises(ValueError, match="'forward' takes one letter or more"):
        arrange.turtle("F", 1, forward="F+")


def test_two_rectangles_intersect_where_both_cover_something():
    one, other = arrange.Rectangle(0, 0, 10, 10), arrange.Rectangle(7, 4, 10, 20)
    assert one.intersects(other) and other.intersects(one)
    assert one.intersection(other) == other.intersection(one) == arrange.Rectangle(7, 4, 3, 6)
    assert one.intersection(arrange.Rectangle(2, 3, 4, 5)) == (2, 3, 4, 5)


@pytest.mark.parametrize("other", [(10, 0, 5, 5), (0, 10, 5, 5), (10, 10, 5, 5), (30, 2, 5, 5), (2, -9, 5, 5), (5, 5, 0, 3), (5, 5, 0, 0)])
def test_two_that_share_a_side_at_most_or_one_of_no_size_have_nothing_in_common(other):
    one, other = arrange.Rectangle(0, 0, 10, 10), arrange.Rectangle(*other)
    assert not one.intersects(other) and not other.intersects(one)
    assert one.intersection(other)[2:] == other.intersection(one)[2:] == (0, 0)
