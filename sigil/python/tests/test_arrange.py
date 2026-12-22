import math

import pytest

from sigil import Graphics, Path, Transform, arrange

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


def test_a_path_that_repeats_a_point_or_has_shrunk_to_one_still_has_places():
    repeated = Path.polygon([(5, 5), (5, 5), (15, 5)], closed=False)
    near(arrange.along(repeated, 2), [(5, 5, 0), (15, 5, 0)])
    near(arrange.along(Path.line(3, 4, 3, 4), 2), [(3, 4, 0), (3, 4, 0)])


def test_a_ring_runs_clockwise_from_twelve_with_each_place_upright_to_the_centre():
    quarter = math.pi / 2
    near(arrange.ring(10, 20, 50, 4),
         [(10, -30, 0), (60, 20, quarter), (10, 70, math.pi), (-40, 20, -quarter)])
    for place in arrange.ring(10, 20, 50, 7):
        assert place.transform.apply(0, 50) == pytest.approx((10, 20))


def test_a_sweep_short_of_a_turn_is_an_arc_with_a_place_at_both_ends():
    assert points(arrange.ring(0, 0, 10, 3, start=0, sweep="180deg")) == [(10, 0), (0, 10), (-10, 0)]
    backwards = arrange.ring(0, 0, 10, 4, sweep=-math.tau)
    assert points(backwards) == [(0, -10), (-10, 0), (0, 10), (10, 0)]
    assert backwards[0].angle == pytest.approx(0)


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
