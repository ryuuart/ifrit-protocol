"""The way that light takes through glass, followed from surface to surface.

A body is a list of cells. A cell is what lies within a few surfaces, each a plane, a ball, a tube or a cone, and is full of one
stuff: glass, water, air. Where two cells lie over each other the later holds, so a tumbler is a cone of glass with a cone of air
in it, water is a cone in that, and a bubble is a small ball of air in a large one of glass.

Light goes straight on until what it is in changes. There it is bent, by the ratio of the two indices, or where it meets the
surface at too low a slant to leave it is mirrored whole. A part of it is lost at each surface, and of each colour as much as the
way was long.
"""

from math import inf
from typing import NamedTuple

import numpy as np

NEAR = 1e-5                                     # of a scene's units: less than this is no way at all


class Stuff(NamedTuple):
    """What a cell is full of. ``kept`` is what is left of red, green and blue after one unit of it."""

    index: float
    kept: tuple[float, float, float] = (1, 1, 1)
    abbe: float = inf                           # how little it parts the colours: 64 for crown, 25 for heavy flint
    paint: tuple[float, float, float] | None = None     # how bright a thing is that lets nothing in, so that light ends there


AIR, WATER, CROWN = Stuff(1), Stuff(1.33), Stuff(1.5)


class Side(NamedTuple):
    """A surface: the points at which ``p @ square @ p + p @ line + level`` is 0, and under 0 is inside it."""

    square: np.ndarray
    line: np.ndarray
    level: float
    axis: np.ndarray = np.zeros(3)              # the way a cone opens: of its two halves, that one


class Cell(NamedTuple):
    sides: list[Side]
    stuff: Stuff


def flat(facing, reach: float) -> Side:
    """What lies under a plane that faces a way, so far from the origin."""
    facing = np.asarray(facing, float)
    return Side(np.zeros((3, 3)), facing / np.linalg.norm(facing), -reach)


def ball(middle, radius) -> Side:
    """A ball, or with three radii one that is squeezed."""
    middle, square = np.asarray(middle, float), np.diag(1 / np.broadcast_to(np.asarray(radius, float), 3) ** 2)
    return Side(square, -2 * square @ middle, middle @ square @ middle - 1)


def round_y(low: tuple[float, float], high: tuple[float, float], stuff: Stuff, *within: Side) -> Cell:
    """A cone cut off below and above, given by a radius and a height at each end. One radius twice is a tube."""
    (radius, foot), (last, top) = low, high
    slope = (last - radius) / (top - foot)
    at_origin = radius - slope * foot
    wall = Side(np.diag([1, -slope ** 2, 1]), np.array([0, -2 * slope * at_origin, 0]), -at_origin ** 2, np.array([0, slope, 0]))
    return Cell([wall, flat((0, -1, 0), -foot), flat((0, 1, 0), top), *within], stuff)


def rod(start, end, radius: float, stuff: Stuff) -> Cell:
    """A round bar from one point to another."""
    start, end = np.asarray(start, float), np.asarray(end, float)
    along = (end - start) / np.linalg.norm(end - start)
    square = np.eye(3) - np.outer(along, along)
    return Cell([Side(square, -2 * square @ start, start @ square @ start - radius ** 2),
                 flat(-along, -along @ start), flat(along, along @ end)], stuff)


def moved(cells: list[Cell], by) -> list[Cell]:
    by = np.asarray(by, float)
    return [Cell([Side(side.square, side.line - 2 * side.square @ by, side.level - side.line @ by + by @ side.square @ by, side.axis)
                  for side in cell.sides], cell.stuff) for cell in cells]


def turned(cells: list[Cell], by: np.ndarray) -> list[Cell]:
    """Cells turned about the origin by a matrix."""
    return [Cell([Side(by @ side.square @ by.T, by @ side.line, side.level, by @ side.axis) for side in cell.sides], cell.stuff)
            for cell in cells]


class Standing(NamedTuple):
    """Cells that stand somewhere, and a ball that holds all of them, by which light that passes them is told at once."""

    cells: list[Cell]
    middle: np.ndarray
    radius: float

    @classmethod
    def within(cls, cells: list[Cell], low, high) -> "Standing":
        low, high = np.asarray(low, float), np.asarray(high, float)
        return cls(cells, (low + high) / 2, float(np.linalg.norm(high - low) / 2) + 0.01)


class Followed(NamedTuple):
    """What came of each ray. ``at`` and ``way`` are where it left for good and how it went on."""

    met: np.ndarray                             # whether it met the body at all
    first: np.ndarray                           # where, and which way the surface faces there
    facing: np.ndarray
    at: np.ndarray
    way: np.ndarray
    kept: np.ndarray                            # what is left of it: red, green, blue
    long: np.ndarray                            # how far it went in the glass, which is the first stuff that bends it
    mirrored: np.ndarray                        # how often it was mirrored whole
    ended: np.ndarray                           # on something that lets nothing in
    struck: np.ndarray                          # which way that faces there, and how bright it is
    painted: np.ndarray
    corners: list[np.ndarray]                   # every point at which it was bent, and before the first where it started


def follow(origins, ways, cells: list[Cell], bluer: float = 0, most: int = 10) -> Followed:
    """Rays followed through a body until they leave it.

    ``bluer`` is which colour the light is of: 0 is yellow, by which an index is stated, 0.5 blue and -0.5 red.
    """
    at, way = np.array(origins, float), np.array(ways, float)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    count = len(at)
    stuffs = [AIR] + [cell.stuff for cell in cells]
    index = np.array([stuff.index + bluer * (stuff.index - 1) / stuff.abbe for stuff in stuffs])
    lost = -np.log(np.clip([stuff.kept for stuff in stuffs], 1e-6, 1))
    solid = np.array([stuff.paint is not None for stuff in stuffs])
    paints = np.array([stuff.paint or (0, 0, 0) for stuff in stuffs], float)
    struck, painted = np.zeros((count, 3)), np.zeros((count, 3))
    kind = np.array([stuffs.index(each) for each in stuffs])    # cells of one stuff are one body
    glass = stuffs.index(glass_of(cells).stuff)
    first, facing, kept, long = at.copy(), np.zeros((count, 3)), np.ones((count, 3)), np.zeros(count)
    met, ended, mirrored = np.zeros(count, bool), np.zeros(count, bool), np.zeros(count, int)
    inside = within(at + NEAR * way, cells)
    corners, going = [at.copy()], np.arange(count)
    for _ in range(most):
        far, after, faces = _next(at[going], way[going], inside[going], cells, kind)
        on = np.isfinite(far)
        going, far, after, faces = going[on], far[on], after[on], faces[on]
        if not len(going):
            break
        now, d = inside[going], way[going]
        at[going] += far[:, None] * d
        kept[going] *= np.exp(-lost[now] * far[:, None])
        long[going] += np.where(kind[now] == glass, far, 0)
        new = ~met[going]
        first[going[new]], facing[going[new]], met[going[new]] = at[going[new]], faces[new], True
        stops = solid[after]
        ended[going[stops]], struck[going[stops]], painted[going[stops]] = True, faces[stops], paints[after[stops]]
        ratio, head_on = index[now] / index[after], -(d * faces).sum(1)
        under = 1 - ratio ** 2 * (1 - head_on ** 2)
        whole = (under <= 0) & ~stops
        through = np.sqrt(np.maximum(under, 0))
        across = (index[now] * head_on - index[after] * through) / (index[now] * head_on + index[after] * through)
        along = (index[after] * head_on - index[now] * through) / (index[after] * head_on + index[now] * through)
        kept[going] *= np.where(whole | stops, 1, 1 - (across ** 2 + along ** 2) / 2)[:, None]
        way[going] = np.where(whole[:, None], d + 2 * head_on[:, None] * faces,
                              np.where(stops[:, None], d, ratio[:, None] * d + (ratio * head_on - through)[:, None] * faces))
        inside[going] = np.where(whole, now, after)
        mirrored[going] += whole
        corners.append(at.copy())
        going = going[~stops]
    return Followed(met, first, facing, at, way, kept, long, mirrored, ended, struck, painted, corners)


def onward(found: Followed, others: list[Standing], bluer: float = 0) -> Followed:
    """Light that has left one body, followed through all others that it comes to, the nearest first."""
    if not others:
        return found
    at, way, kept, ended, struck, painted = (each.copy() for each in (found.at, found.way, found.kept, found.ended, found.struck, found.painted))
    left = np.ones((len(at), len(others)), bool)
    for _ in others:
        ahead = np.full(left.shape, inf)
        for number, other in enumerate(others):
            toward = other.middle - at
            along = (toward * way).sum(1)
            near = (toward ** 2).sum(1) - along ** 2 < other.radius ** 2
            ahead[:, number] = np.where(near & (along > -other.radius) & left[:, number] & ~ended, along, inf)
        nearest = ahead.argmin(1)
        comes = np.isfinite(ahead.min(1))
        if not comes.any():
            break
        for number, other in enumerate(others):
            here = np.flatnonzero(comes & (nearest == number))
            if not len(here):
                continue
            left[here, number] = False
            next_ = follow(at[here], way[here], other.cells, bluer)
            at[here], way[here], ended[here], struck[here], painted[here] = next_.at, next_.way, next_.ended, next_.struck, next_.painted
            kept[here] *= next_.kept
    return found._replace(at=at, way=way, kept=kept, ended=ended, struck=struck, painted=painted)


def glass_of(cells: list[Cell]) -> Cell:
    """The first cell that is of more than air and lets light in."""
    return next((cell for cell in cells if cell.stuff.paint is None and cell.stuff.index != 1), cells[0])


def within(at, cells: list[Cell]) -> np.ndarray:
    """Which cell each point is in, counted from 1: the last of those that hold it, and 0 for the air round them."""
    found = np.zeros(len(at), int)
    for number, cell in enumerate(cells, 1):
        held = np.ones(len(at), bool)
        for side in cell.sides:
            held &= ((at @ side.square) * at).sum(1) + at @ side.line + side.level < 0
        found[held] = number
    return found


def _span(at, way, side: Side):
    """How far along each ray it goes into what a surface holds, and out of it again."""
    bends = way @ side.square
    a, b = (bends * way).sum(1), 2 * (bends * at).sum(1) + way @ side.line
    c = ((at @ side.square) * at).sum(1) + at @ side.line + side.level
    into, out = np.full(len(at), -inf), np.full(len(at), inf)
    with np.errstate(divide="ignore", invalid="ignore"):
        under = b * b - 4 * a * c
        root = np.sqrt(np.maximum(under, 0))
        one, two = (-b - root) / (2 * a), (-b + root) / (2 * a)
        # Where a ray goes up a cone more steeply than the wall it is in one half of it from some point on, or up to one.
        steep, opens = a < 0, way @ side.axis > 0
        into = np.where(steep, np.where(opens, np.maximum(one, two), -inf), one)
        out = np.where(steep, np.where(opens, inf, np.minimum(one, two)), two)
        missed = under <= 0
        into, out = np.where(missed, np.where(steep, -inf, inf), into), np.where(missed, np.where(steep, inf, -inf), out)
        beside = np.abs(a) < 1e-12              # along the axis of a tube, in it or out of it for good
        into, out = np.where(beside, np.where(c < 0, -inf, inf), into), np.where(beside, np.where(c < 0, inf, -inf), out)
    return into, out


def _spans(at, way, sides: list[Side]):
    """The same for each side of a cell. The flat ones are worked out in one go."""
    even = np.array([not side.square.any() for side in sides])
    found: list = [None] * len(sides)
    if even.any():
        lines = np.stack([side.line for side in sides if not side.square.any()], 1)
        b, c = way @ lines, at @ lines + np.array([side.level for side in sides if not side.square.any()])
        with np.errstate(divide="ignore", invalid="ignore"):
            reach = -c / b
        into, out = np.where(b < 0, reach, -inf), np.where(b > 0, reach, np.where((b == 0) & (c >= 0), -inf, inf))
        for column, number in enumerate(np.flatnonzero(even)):
            found[number] = into[:, column], out[:, column]
    return [span or _span(at, way, side) for span, side in zip(found, sides)]


def _next(at, way, inside, cells: list[Cell], kind):
    """How far each ray goes on until what it is in changes, what it is in then, and which way the surface faces it there."""
    into, out, spans = [], [], []
    for cell in cells:
        each = _spans(at, way, cell.sides)
        spans.append(each)
        into.append(np.max([start for start, _ in each], axis=0))
        out.append(np.min([end for _, end in each], axis=0))
    into, out = np.stack(into, 1), np.stack(out, 1)
    empty = into >= out
    into, out = np.where(empty, inf, into), np.where(empty, -inf, out)
    times = np.concatenate([into, out], 1)
    times = np.where(times > NEAR, times, inf)
    order = np.argsort(times, axis=1)
    rows = np.arange(len(at))
    far, after, which = np.full(len(at), inf), inside.copy(), np.zeros(len(at), int)
    open_ = np.ones(len(at), bool)
    for column in range(order.shape[1]):
        event = order[:, column]
        when = times[rows, event]
        open_ &= np.isfinite(when)
        if not open_.any():
            break
        then = np.where(np.isfinite(when), when, 0)[:, None] + NEAR
        held = (into < then) & (then < out)
        last = np.where(held.any(1), len(cells) - np.argmax(held[:, ::-1], 1), 0)
        changes = open_ & (kind[last] != kind[inside])
        # The surface is that of the cell it comes into, or of the one it leaves, and of no other that lies in the same place.
        comes = last > inside
        event = np.where(comes, last - 1, np.maximum(inside - 1, 0) + len(cells))
        far[changes], after[changes], which[changes] = when[changes], last[changes], event[changes]
        open_ &= ~changes
    faces = np.zeros((len(at), 3))
    place = at + np.where(np.isfinite(far), far, 0)[:, None] * way
    for number, (cell, each) in enumerate(zip(cells, spans)):
        for ending in (False, True):
            here = np.isfinite(far) & (which == number + len(cells) * ending)
            if not here.any():
                continue
            nearest = np.argmin([np.abs(span[ending][here] - far[here]) for span in each], axis=0)
            points = place[here]
            faces[here] = np.stack([2 * points @ side.square + side.line for side in cell.sides])[nearest, np.arange(len(points))]
    faces /= np.maximum(np.linalg.norm(faces, axis=1, keepdims=True), 1e-12)
    return far, after, np.where((faces * way).sum(1, keepdims=True) > 0, -faces, faces)
