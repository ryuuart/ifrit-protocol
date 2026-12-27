"""How a liquid held by its own skin stands on an outline: smooth all over, and round across every stroke.

By the nearest edge alone a surface is a roof, with a crease wherever two
edges are as near as one another. A skin takes note of the whole of its edge
at once. It is worked out on a grid: a sheet fixed along the outline and
blown up from beneath, and the root of how high that stands, which across a
straight stroke is half a circle.
"""

from functools import lru_cache

import numpy as np

from sigil import Path, io
from sigil.io import Image

from finish_on_outline.edges import deepest, rows

CELLS = 11                                      # squares of the grid from an edge to the middle of the thickest stroke
FINEST = 0.2                                    # the smallest a square is, in units
LEVELS = 4095                                   # a number is told in twelve bits


def swelling(outline: Path) -> tuple[Image, tuple[float, float, float]]:
    """A table of which way the skin leans and how steeply, and where in the outline's box it begins and how large a square is.

    A lean is the sine of the slope: 0 where the skin lies flat and 1 at
    its edge, where it stands upright.
    """
    return _swelling(outline.to_svg())


@lru_cache(maxsize=256)
def _swelling(drawn: str) -> tuple[Image, tuple[float, float, float]]:
    outline = Path.from_svg(drawn)
    lines = np.array(rows(outline)[0])
    square = max(deepest(outline) / CELLS, FINEST)
    left, top, wide, high = outline.bounds()
    origin = np.array([left, top]) - 2.37 * square      # off the round numbers that edges stand on
    columns, downs = int(wide / square) + 6, int(high / square) + 6
    at = (lines.reshape(-1, 2) - origin) / square
    lines = at.reshape(-1, 4)
    inside, before, after = _crossed(lines, columns, downs)
    _, above, below = _crossed(lines[:, [1, 0, 3, 2]], downs, columns)
    above, below = above.T, below.T
    leans = _leans(inside, before, after, above, below)
    told = np.rint((leans.clip(-1, 1) * 0.5 + 0.5) * LEVELS).astype(int)
    across, down = told[0], told[1]
    table = np.stack([across >> 4, (across & 15) << 4 | down >> 8, down & 255, np.full_like(across, 255)], 2).astype(np.uint8)
    return io.image(table), (*origin.tolist(), square)


def _crossed(lines: np.ndarray, columns: int, downs: int):
    """Which knots of a grid are inside, and how far the edge is from each to its left and to its right, at most 1 square."""
    begins, ends = lines[:, 1], lines[:, 3]
    counts = np.zeros((downs, columns), int)
    before, after = np.ones((downs, columns)), np.ones((downs, columns))
    for x, y, to_x, to_y in lines[np.floor(begins) != np.floor(ends)]:
        level = np.arange(np.floor(min(y, to_y)) + 1, np.floor(max(y, to_y)) + 1)
        meets = x + (to_x - x) * (level - y) / (to_y - y)
        level, knot = level.astype(int), np.floor(meets).astype(int)
        counts[level, knot + 1] += 1
        after[level, knot] = np.minimum(after[level, knot], meets - knot)
        before[level, knot + 1] = np.minimum(before[level, knot + 1], knot + 1 - meets)
    return counts.cumsum(1) % 2 == 1, before.clip(0.02), after.clip(0.02)


def _leans(inside, left, right, up, down) -> np.ndarray:
    """The skin's lean at every knot, across and down, carried on past the edge so that it can be read up to it."""
    # Between a knot and an edge nearer than the next knot the sheet comes down to nothing there.
    sides = [(0, 1, right, left), (0, -1, left, right), (1, 1, down, up), (1, -1, up, down)]
    weights = [2 / (near * (near + far)) for _, _, near, far in sides]
    middle = sum(weights)
    joined = [weight * (near == 1) / middle for weight, (_, _, near, _) in zip(weights, sides)]
    stands = np.zeros(inside.shape)
    knots = np.indices(inside.shape).sum(0) % 2
    turns = [inside & (knots == color) for color in (0, 1)]
    for _ in range(14 * CELLS):
        for turn in turns:                      # each half of the grid from the other, a little further than it asks for
            pulled = 2 / middle + sum(share * _beside(stands, axis, way) for share, (axis, way, _, _) in zip(joined, sides))
            stands = np.where(turn, stands + 1.75 * (pulled - stands), stands)
    leans = []
    for axis, near, far in ((0, right, left), (1, down, up)):
        ahead = np.where(near == 1, _beside(stands, axis, 1), 0)
        behind = np.where(far == 1, _beside(stands, axis, -1), 0)
        leans.append(-((ahead - stands) * far / near + (stands - behind) * near / far) / (near + far) / 2)
    leans = np.stack(leans)
    leans /= np.sqrt(np.maximum(stands, 0) + (leans ** 2).sum(0) + 1e-9)
    leans *= inside
    known = inside
    for _ in range(3):
        total, count = np.zeros_like(leans), np.zeros(inside.shape)
        for axis, way, _, _ in sides:
            one, two = _beside(known, axis, way), _beside(_beside(known, axis, way), axis, way)
            first = np.stack([_beside(part, axis, way) for part in leans])
            second = np.stack([_beside(_beside(part, axis, way), axis, way) for part in leans])
            total += np.where(one & two, 2 * first - second, first) * one
            count += one
        new = ~known & (count > 0)
        leans = np.where(new, total / np.maximum(count, 1), leans)
        known = known | new
    return leans


def _beside(field: np.ndarray, axis: int, way: int) -> np.ndarray:
    """What stands at the knot one further: across for an axis of 0, down for 1. The edge of the grid is never inside."""
    return np.roll(field, -way, 1 - axis)
