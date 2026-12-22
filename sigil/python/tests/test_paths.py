"""What a path refuses, what it says of itself, and where a distance along it comes to."""

import math

import pytest

from sigil import Path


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
        assert Path.from_svg(data).sample(distance) == pytest.approx(expected, abs=1e-6), data
    with pytest.raises(ValueError, match="an empty path has no points"):
        Path().sample(0)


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
        drawn.quad_to: ("cx", "cy", "x", "y"),
        drawn.curve_to: ("c1x", "c1y", "c2x", "c2y", "x", "y"),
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
