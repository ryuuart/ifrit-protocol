"""An outline as the picture takes one: made from arrays of points, and followed past its corners."""

import math

import numpy
import pytest

from sigil import Path, arrange, shapes


def test_a_place_a_rounding_past_a_corner_faces_along_a_side_that_meets_there():
    bevelled = shapes.inset(168, 168, corner_radius=18, corner_shape="bevel")
    bevel = 18 * 2 ** 0.5
    assert bevelled.sample(bevel)[2] in (pytest.approx(0), pytest.approx(-math.pi / 4))
    assert arrange.along(bevelled, 315, start=bevel, end=bevel + bevelled.length())[0].angle == pytest.approx(0, abs=1e-6)
    for shape in (bevelled, shapes.regular_polygon(7, radius=100)):
        corners = shape.points()
        ways = [math.atan2(below[1] - above[1], below[0] - above[0])
                for above, below in zip(corners, corners[1:] + corners[:1])]
        reached = 0.0
        for index, (corner, after) in enumerate(zip(corners, corners[1:])):
            reached += math.dist(corner, after)
            for off in (-1e-3, -1e-12, 0, 1e-14, 1e-12, 1e-3):
                facing = shape.sample(reached + off)[2]
                meets = ways[index:index + 1] if off < -1e-6 else ways[index + 1:index + 2] if off > 1e-6 else ways[index:index + 2]
                assert any(math.cos(facing - way) > 1 - 1e-9 for way in meets), (index, off, facing, meets)
