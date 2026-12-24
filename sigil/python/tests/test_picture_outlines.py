"""An outline as the picture takes one: made from arrays of points, and followed past its corners."""

import math

import numpy
import pytest

from sigil import Graphics, Path, arrange, shapes


def test_a_place_a_rounding_past_a_corner_faces_along_a_side_that_meets_there():
    bevelled = shapes.inset(168, 168, corner_radius=18, corner_shape="bevel")
    bevel = 18 * 2 ** 0.5
    assert bevelled.point_at_length(bevel)[2] in (pytest.approx(0), pytest.approx(-math.pi / 4))
    assert arrange.along(bevelled, 315, start=bevel, end=bevel + bevelled.length())[0].angle == pytest.approx(0, abs=1e-6)
    for shape in (bevelled, shapes.regular_polygon(7, radius=100)):
        corners = shape.points()
        ways = [math.atan2(below[1] - above[1], below[0] - above[0])
                for above, below in zip(corners, corners[1:] + corners[:1])]
        reached = 0.0
        for index, (corner, after) in enumerate(zip(corners, corners[1:])):
            reached += math.dist(corner, after)
            for off in (-1e-3, -1e-12, 0, 1e-14, 1e-12, 1e-3):
                facing = shape.point_at_length(reached + off)[2]
                meets = ways[index:index + 1] if off < -1e-6 else ways[index + 1:index + 2] if off > 1e-6 else ways[index:index + 2]
                assert any(math.cos(facing - way) > 1 - 1e-9 for way in meets), (index, off, facing, meets)


def test_points_are_any_run_of_pairs_or_an_array_of_them():
    pairs = [(0, 0), (10, 0), (10, 5.5)]
    meant = Path.from_svg("M0 0L10 0L10 5.5Z")
    array = numpy.array(pairs)
    for given in (pairs, tuple(pairs), [list(pair) for pair in pairs], list(array), iter(pairs), array,
                  array.astype(numpy.float32), numpy.asfortranarray(array)):
        assert Path.polygon(given) == meant
    assert Path.polygon((array * 2).astype(int)) == meant.transformed((2, 0, 0, 2, 0, 0))
    assert Path.polygon(array, closed=False).to_svg() == "M0,0 L10,0 L10,5.5"
    for empty in ([], numpy.empty((0, 2))):
        assert Path.polygon(empty) == Path()
    pen = Graphics(20, 20)
    pen.polygon(array)
    pen.polygon(pairs)
    assert [op.split(" ", 1)[1] for op in pen.finish().transcript().splitlines()[:2]] == [
        op.split(" ", 1)[1] for op in pen.finish().transcript().splitlines()[2:]]
    assert Path.lines([array[:2]]) == Path.lines([numpy.array([0, 0, 10, 0])]) == Path.lines([(0, 0, 10, 0)])
    for wrong, error in ((numpy.zeros((3, 3)), ValueError), (numpy.zeros(4), ValueError), ([(1, 2, 3)], TypeError),
                         ([1, 2], TypeError), ("ab", TypeError), (4, TypeError)):
        with pytest.raises(error, match=r"'points' is a run of points \(x, y\), or an array of shape \(n, 2\)"):
            Path.polygon(wrong)
    with pytest.raises(ValueError, match="'points' is a finite number, not nan"):
        Path.polygon([[0, 0], [1, math.nan]])


def test_an_array_of_polygons_is_one_path_of_them():
    squares = numpy.array([[(0, 0), (4, 0), (4, 4), (0, 4)], [(9, 9), (12, 9), (12, 12), (9, 12)]])
    apart = Path()
    for square in squares:
        apart.extend(Path.polygon(square))
    assert Path.polygons(squares) == Path.polygons(squares.astype(float)) == Path.polygons(squares.tolist()) == apart
    assert not any(part.is_closed() for part in Path.polygons(squares, closed=False).subpaths())
    # A run of them may differ in how many corners they have.
    assert Path.polygons([squares[0], [(1, 1), (2, 1), (2, 2)]]).to_svg().endswith("M1,1 L2,1 L2,2 Z")
    for empty in ([], numpy.empty((0, 4, 2)), numpy.empty((3, 0, 2))):
        assert Path.polygons(empty) == Path()
    for wrong, error in ((squares[0], ValueError), (numpy.zeros((2, 4, 3)), ValueError), ([(1, 2)], TypeError), (3, TypeError)):
        with pytest.raises(error, match=r"'polygons' is an array of shape \(n, corners, 2\)"):
            Path.polygons(wrong)
    with pytest.raises(ValueError, match="'polygons' is a finite number, not inf"):
        Path.polygons([[(0, 0), (math.inf, 1)]])
