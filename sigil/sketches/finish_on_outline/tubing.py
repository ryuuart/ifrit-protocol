"""Where a tube of one width runs in an outline: along within its edge, and where that is too narrow for two runs, down the middle.

It is chosen place by place. From every point of the edge one goes straight
in, until another edge is as near: that is the middle, and how far it was is
half the stroke there. A tube is never let into a corner, where the middle
runs out to a point between two edges that turn toward each other.
"""

from functools import lru_cache

import numpy as np

from sigil import Path

from finish_on_outline.edges import rings, rows

STEP = 0.8                                      # how far apart the points of a run are, in units
ACROSS = np.cos(np.radians(118))                # two edges are the sides of a stroke if they face away from one another by so much


def tubing(outline: Path, radius: float) -> list[tuple[float, float, float, float]]:
    """The runs of a tube as lines, each by its two ends."""
    return _tubing(outline.to_svg(), radius)


@lru_cache(maxsize=64)
def _tubing(drawn: str, radius: float) -> list[tuple[float, float, float, float]]:
    outline = Path.from_svg(drawn)
    lines = np.array(rows(outline)[0])
    stands_in = 1.9 * radius                    # of a run along the edge
    alone = stands_in + 0.6 * radius            # half a stroke in which two of them would run into one another
    runs = []
    for ring in rings(outline):
        points, inward = _spread(*ring)
        deep, faces = _middle(points, inward, lines, alone)
        narrow = deep < alone - 1e-3
        stroke = (faces * inward).sum(1) < ACROSS
        kept = ~narrow | (stroke & (deep > 0.5 * radius))
        line = (points + inward * np.where(narrow, deep, stands_in)[:, None])[kept]
        if len(line) > 2:
            runs += np.hstack([line, np.roll(line, -1, 0)]).tolist()
    return runs


def _spread(points, before, after) -> tuple[np.ndarray, np.ndarray]:
    """A ring's points no further apart than a step, and which way is in at each. A corner has one for either side of it."""
    ends, turned = np.roll(points, -1, 0), np.roll(before, -1, 0)
    found, ways = [], []
    for start, end, first, last in zip(points, ends, after, turned):
        count = max(1, int(np.ceil(np.linalg.norm(end - start) / STEP)))
        share = np.linspace(0, 1, count + 1)[:, None]
        found.append(start + share * (end - start))
        ways.append(first + share * (last - first))
    ways = np.concatenate(ways)
    return np.concatenate(found), -ways / np.linalg.norm(ways, axis=1)[:, None]


def _middle(points, inward, lines, furthest: float) -> tuple[np.ndarray, np.ndarray]:
    """How far straight in from each point the middle is, up to a distance, and which way is in from the edge met there."""
    low, high = np.zeros(len(points)), np.full(len(points), furthest)
    away, _ = _nearest(points + inward * high[:, None], lines)
    low = np.where(away >= furthest - 0.02, furthest, low)
    for _ in range(9):
        middle = (low + high) / 2
        away, _ = _nearest(points + inward * middle[:, None], lines)
        reached = away >= middle - 0.02
        low, high = np.where(reached, middle, low), np.where(reached, high, middle)
    past = low + 0.15                           # a little past the middle the other edge is the nearer
    at = points + inward * past[:, None]
    away, gap = _nearest(at, lines)
    return low, gap / np.maximum(away, 1e-6)[:, None]


def _nearest(places, lines) -> tuple[np.ndarray, np.ndarray]:
    """How far each place is from the nearest line, and the way to it from there."""
    start, along = lines[:, :2], lines[:, 2:] - lines[:, :2]
    from_start = places[:, None] - start
    share = np.clip((from_start * along).sum(2) / (along ** 2).sum(1), 0, 1)
    gap = from_start - share[..., None] * along
    away = np.linalg.norm(gap, axis=2)
    first = away.argmin(1)
    each = np.arange(len(places))
    return away[each, first], gap[each, first]
