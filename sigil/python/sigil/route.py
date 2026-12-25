"""Wires, each a :class:`sigil.Path`: from one rectangle to another, or through a run of stops.

:func:`wire` and :func:`through` answer the line alone: the pen strokes it, dashes it or
draws part of it, and ``sigil.arrange`` sets marks along it, so an
arrowhead stands at ``arrange.on_path(line, "100%")``.

A rectangle is ``(x, y, width, height)``, anything with those four
attributes, or an element as ``Tree.find`` answers it, which is read
where it stands on the surface. One of no size is a point, so a port or a
bend in the open is ``(x, y, 0, 0)``.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from typing import Any, Literal, Protocol, TypeAlias

from ._checked import endless, numbers
from ._native import Path
from .shapes import _handle, _turn
from .signals import Readable

__all__ = ["End", "Kind", "Side", "through", "wire"]

Point: TypeAlias = tuple[float, float]
#: The left, top, right and bottom edges of a rectangle.
Edges: TypeAlias = tuple[float, float, float, float]

#: How a wire runs.
Kind: TypeAlias = Literal["elbow", "curve", "straight", "arc"]
#: A side of a rectangle.
Side: TypeAlias = Literal["top", "right", "bottom", "left"]


class _Sized(Protocol):
    """Anything with a corner and a size."""

    @property
    def x(self) -> float: ...
    @property
    def y(self) -> float: ...
    @property
    def width(self) -> float: ...
    @property
    def height(self) -> float: ...


class _Bounded(Protocol):
    """A thing that says where it stands."""

    @property
    def bounds(self) -> tuple[float, float, float, float]: ...


#: What a wire joins: ``(x, y, width, height)``, anything with those attributes, or a thing by its ``bounds``.
End: TypeAlias = Sequence[float] | _Sized | _Bounded

#: The way out of each side.
OUT: dict[str, Point] = {"top": (0.0, -1.0), "right": (1.0, 0.0), "bottom": (0.0, 1.0), "left": (-1.0, 0.0)}

#: How far two stops may differ in how far they are from a centre, as a
#: share of it, and still be joined by going round it.
ROUND = 0.05


def wire(source: End, target: End, *, kind: Kind = "elbow", source_side: Side | None = None,
         target_side: Side | None = None, gap: float = 0.0, corner_radius: float = 0.0, clearance: float = 20.0,
         bend: float = 0.25) -> Path:
    """The path from ``source`` to ``target``, by the sides that face each other unless they are said.

    ``kind`` is how it runs. An ``"elbow"`` runs across and down, turning
    midway or, where it must go round, ``clearance`` away from the boxes;
    its turns are rounded by ``corner_radius``. A ``"curve"`` leaves and
    enters square to the sides. A ``"straight"`` runs from middle to
    middle and shows only between the two, and an ``"arc"`` is a straight
    one bowed clockwise by ``bend`` of its length, or the other way when
    negative. A side that is said is left or entered at its middle.
    ``gap`` keeps both ends that far from the boxes.
    """
    numbers(gap=gap, clearance=clearance, bend=bend)
    here, there = _edges("source", source, gap), _edges("target", target, gap)
    if kind == "straight" or kind == "arc":
        return _direct(here, there, source_side, target_side, bend if kind == "arc" else 0.0)
    leaves, enters = _facing(here, there)
    leaves, enters = source_side or leaves, target_side or enters
    start, end = _middle(here, leaves), _middle(there, enters)
    if kind == "curve":
        return _curve(start, _out(leaves), end, _out(enters), clearance)
    if kind == "elbow":
        return _rounded(_elbow(here, start, _out(leaves), there, end, _out(enters), clearance),
                        endless("corner_radius", corner_radius))
    raise ValueError(f"'{kind}' is not a kind of wire: use elbow, curve, straight or arc")


def through(stops: Iterable[Point | End], *, kind: Literal["straight", "octilinear"] = "straight",
            corner_radius: float = 0.0, around: Point | None = None) -> Path:
    """The path through a run of stops, in order.

    A stop is a point, or what a :func:`wire` joins, at its middle.
    ``kind`` is how it runs from each to the next: ``"straight"`` at
    whatever angle that is, or ``"octilinear"`` as a transit map's lines
    do, at 45 degrees until it is level with the next or above it and
    straight on from there. Two stops equally far from a point ``around``
    are joined by the circle about it, the short way round. Every turn
    between two straight runs is rounded by ``corner_radius``.
    """
    if kind not in ("straight", "octilinear"):
        raise ValueError(f"'{kind}' is not a kind of run through stops: use straight or octilinear")
    corner_radius = endless("corner_radius", corner_radius)
    places = [_stop(stop) for stop in stops]
    made = Path()
    if not places:
        return made
    made.move_to(*places[0])
    run = places[:1]
    for start, end in zip(places, places[1:]):
        if around is not None and _level(around, start, end):
            _joined(made, run, corner_radius)
            _round(made, around, start, end)
            run = [end]
            continue
        if kind == "octilinear":
            across, down = end[0] - start[0], end[1] - start[1]
            slant = min(abs(across), abs(down))
            run.append((start[0] + math.copysign(slant, across), start[1] + math.copysign(slant, down)))
        run.append(end)
    _joined(made, run, corner_radius)
    return made


def _joined(made: Path, run: list[Point], corner_radius: float) -> None:
    """Goes on from the first of ``run``, where the path is, through the rest of it."""
    if len(run) > 1:
        _rounded(_plain(run), corner_radius, made)


def _stop(stop: Any) -> Point:
    """Where a stop is: a point as it is, anything else at its middle."""
    if isinstance(stop, Sequence) and len(stop) == 2:
        numbers(stops=stop[0])
        numbers(stops=stop[1])
        return stop[0], stop[1]
    left, top, right, bottom = _edges("stops", stop, 0.0)
    return (left + right) / 2, (top + bottom) / 2


def _level(center: Point, start: Point, end: Point) -> bool:
    """Whether two points are equally far from a third, and not at it."""
    near, far = math.dist(center, start), math.dist(center, end)
    return min(near, far) > 0.0 and abs(near - far) <= ROUND * (near + far) / 2


def _round(made: Path, center: Point, start: Point, end: Point) -> None:
    """Goes on from ``start`` to ``end`` round a centre, the short way, and clockwise where the two ways are as long."""
    near, far = math.dist(center, start), math.dist(center, end)
    angle = math.atan2(start[1] - center[1], start[0] - center[0])
    sweep = math.atan2(end[1] - center[1], end[0] - center[0]) - angle
    sweep -= math.tau * math.ceil(sweep / math.tau - 0.5)
    if sweep == 0.0:
        made.line_to(*end)
        return
    pieces = math.ceil(abs(sweep) / (math.pi / 2) - 1e-9)
    step, widening = sweep / pieces, (far - near) / sweep
    handle = 4 / 3 * math.tan(step / 4)

    def at(share: float) -> tuple[Point, Point]:
        """A point of the way round, and how far its handle is from it."""
        radius, turned = near + (far - near) * share, angle + sweep * share
        cosine, sine = math.cos(turned), math.sin(turned)
        return ((center[0] + radius * cosine, center[1] + radius * sine),
                ((widening * cosine - radius * sine) * handle, (widening * sine + radius * cosine) * handle))

    here, leaves = at(0.0)
    for index in range(1, pieces + 1):
        there, enters = at(index / pieces)
        if index == pieces:
            there = end
        made.bezier_curve_to(here[0] + leaves[0], here[1] + leaves[1], there[0] - enters[0],
                             there[1] - enters[1], *there)
        here, leaves = there, enters


def _edges(name: str, rectangle: Any, gap: float) -> Edges:
    """The edges of what a wire joins, ``gap`` out from it all round."""
    if isinstance(rectangle, Readable):
        raise TypeError(f"'{name}' is a rectangle, and {rectangle!r} is a live value that holds one: call it, as in "
                        "route.wire(at(), to()) for what use_bounds(thing) answered as at")
    bounds = getattr(rectangle, "bounds", rectangle)
    try:
        if hasattr(bounds, "width"):
            x, y, width, height = bounds.x, bounds.y, bounds.width, bounds.height
        else:
            x, y, width, height = bounds
    except (TypeError, ValueError, AttributeError):
        raise TypeError(f"'{name}' is a rectangle, (x, y, width, height), such as tree.bounds(key), not {rectangle!r}") from None
    for value in (x, y, width, height):
        numbers(**{name: value})
    return x - gap, y - gap, x + width + gap, y + height + gap


def _out(side: str) -> Point:
    if side not in OUT:
        raise ValueError(f"'{side}' is not a side: use {', '.join(OUT)}")
    return OUT[side]


def _middle(edges: Edges, side: str) -> Point:
    """The middle of a side."""
    left, top, right, bottom = edges
    across, down = _out(side)
    return (right if across > 0.0 else left if across < 0.0 else (left + right) / 2,
            bottom if down > 0.0 else top if down < 0.0 else (top + bottom) / 2)


def _facing(here: Edges, there: Edges) -> tuple[Side, Side]:
    """The sides of two rectangles that face each other, over the wider of the gaps across and down."""
    across = max(there[0] - here[2], here[0] - there[2])
    down = max(there[1] - here[3], here[1] - there[3])
    if across >= down:
        return ("right", "left") if here[0] + here[2] <= there[0] + there[2] else ("left", "right")
    return ("bottom", "top") if here[1] + here[3] <= there[1] + there[3] else ("top", "bottom")


# From middle to middle.


def _direct(here: Edges, there: Edges, source_side: Side | None, target_side: Side | None, bend: float) -> Path:
    """The line between the middles of two rectangles, bowed by ``bend`` and cut where it leaves and enters them."""
    start = _middle(here, source_side) if source_side else ((here[0] + here[2]) / 2, (here[1] + here[3]) / 2)
    end = _middle(there, target_side) if target_side else ((there[0] + there[2]) / 2, (there[1] + there[3]) / 2)
    # A quadratic curve passes half way between its chord and its handle.
    handle = ((start[0] + end[0]) / 2 + 2 * bend * (end[1] - start[1]),
              (start[1] + end[1]) / 2 - 2 * bend * (end[0] - start[0]))
    first = 0.0 if source_side else _leaving(here, start, handle, end)
    last = 1.0 if target_side else 1.0 - _leaving(there, end, handle, start)
    if first > last:
        # Two that overlap leave nothing between them but a point.
        first = last = (first + last) / 2
    opens, closes = _blend(start, handle, end, first, first), _blend(start, handle, end, last, last)
    made = Path()
    made.move_to(*opens)
    # workaround: a curve that goes nowhere has no number for a length, and a line that goes nowhere has none of it.
    if bend == 0.0 or opens == closes:
        made.line_to(*closes)
    else:
        made.quadratic_curve_to(*_blend(start, handle, end, first, last), *closes)
    return made


def _leaving(edges: Edges, start: Point, handle: Point, end: Point) -> float:
    """How far along a quadratic curve from the middle of a rectangle it first comes out, from 0 to 1."""
    found = 1.0
    for axis in (0, 1):
        reach = (edges[axis + 2] - edges[axis]) / 2
        square = start[axis] - 2 * handle[axis] + end[axis]
        slope = 2 * (handle[axis] - start[axis])
        for edge in (reach, -reach):
            under = slope * slope + 4 * square * edge
            if under >= 0.0:
                for root in (math.sqrt(under), -math.sqrt(under)):
                    if slope + root != 0.0 and 0.0 <= 2 * edge / (slope + root) < found:
                        found = 2 * edge / (slope + root)
    return found


def _blend(start: Point, handle: Point, end: Point, first: float, last: float) -> Point:
    """The handle of the part of a quadratic curve from ``first`` to ``last``, its own point where they are one."""
    before, between, after = (1 - first) * (1 - last), first + last - 2 * first * last, first * last
    return (before * start[0] + between * handle[0] + after * end[0],
            before * start[1] + between * handle[1] + after * end[1])


# Square to the sides.


def _curve(start: Point, leaves: Point, end: Point, enters: Point, clearance: float) -> Path:
    """One curve between two points, setting out from each the way its side faces."""
    across, down = end[0] - start[0], end[1] - start[1]
    least = min(clearance, math.hypot(across, down) / 2)

    def reach(ahead: float) -> float:
        # Half way to what lies ahead, and as far out again to come round to what lies behind.
        return max(least, ahead / 2) if ahead > 0.0 else least - ahead / 2

    out = reach(across * leaves[0] + down * leaves[1])
    back = reach(-across * enters[0] - down * enters[1])
    made = Path()
    made.move_to(*start)
    made.bezier_curve_to(start[0] + leaves[0] * out, start[1] + leaves[1] * out, end[0] + enters[0] * back,
                         end[1] + enters[1] * back, *end)
    return made


def _elbow(here: Edges, start: Point, leaves: Point, there: Edges, end: Point, enters: Point,
           clearance: float) -> list[Point]:
    """The corners of the wire across and down from ``start`` to ``end``, both among them."""
    (x0, y0), (x1, y1) = start, end
    ahead = (x1 - x0) * leaves[0] + (y1 - y0) * leaves[1]
    level = leaves[0] != 0.0
    if ahead > 0.0:
        if leaves == (-enters[0], -enters[1]):
            # The two sides face each other: one run between them, midway.
            middle = (x0 + x1) / 2, (y0 + y1) / 2
            return _plain([start, (middle[0], y0), (middle[0], y1), end] if level else
                          [start, (x0, middle[1]), (x1, middle[1]), end])
        if leaves[0] * enters[0] + leaves[1] * enters[1] == 0.0 and (x0 - x1) * enters[0] + (y0 - y1) * enters[1] > 0.0:
            # Each lies ahead of the other: one turn.
            return [start, (x1, y0) if level else (x0, y1), end]
    out = _clear(start, leaves, there, clearance)
    back = _clear(end, enters, here, clearance)
    # The runs a wire may go round by: between the two rectangles, or outside both.
    lanes = [[min(here[axis], there[axis]) - clearance, max(here[axis + 2], there[axis + 2]) + clearance]
             for axis in (0, 1)]
    for axis in (0, 1):
        for low, high in ((here[axis + 2], there[axis]), (there[axis + 2], here[axis])):
            if low < high:
                lanes[axis].append((low + high) / 2)
    ways = [[(out[0], back[1])], [(back[0], out[1])],
            *([(x, out[1]), (x, back[1])] for x in lanes[0]), *([(out[0], y), (back[0], y)] for y in lanes[1])]
    # The way through neither rectangle, then the shortest, a turn counting as a clearance of length.
    return min((_plain([start, out, *way, back, end]) for way in ways),
               key=lambda run: (_crossings(run, here, there),
                                sum(map(math.dist, run, run[1:])) + clearance * len(run)))


def _clear(point: Point, out: Point, other: Edges, clearance: float) -> Point:
    """A step out of a side: ``clearance`` long, or half way to a rectangle nearer than two of them."""
    axis = 0 if out[0] else 1
    way = out[axis]
    ahead = (other[axis] - point[axis]) if way > 0 else (point[axis] - other[axis + 2])
    step = min(clearance, ahead / 2) if ahead > 0.0 else clearance
    return point[0] + out[0] * step, point[1] + out[1] * step


def _plain(run: list[Point]) -> list[Point]:
    """A run of corners without those that turn nothing."""
    kept = run[:1]
    for point in run[1:]:
        if point == kept[-1]:
            continue
        if len(kept) > 1 and _onward(kept[-2], kept[-1], point):
            kept[-1] = point
        else:
            kept.append(point)
    return kept if len(kept) > 1 else [run[0], run[-1]]


def _onward(before: Point, corner: Point, after: Point) -> bool:
    """Whether a run across or down goes straight on at a corner."""
    came = corner[0] - before[0], corner[1] - before[1]
    goes = after[0] - corner[0], after[1] - corner[1]
    return came[0] * goes[1] == came[1] * goes[0] and came[0] * goes[0] + came[1] * goes[1] > 0.0


def _crossings(run: list[Point], *rectangles: Edges) -> int:
    """How many runs pass through a rectangle, and how many double back on the one before."""
    found = 0
    for (x0, y0), (x1, y1) in zip(run, run[1:]):
        for left, top, right, bottom in rectangles:
            found += min(x0, x1) < right and max(x0, x1) > left and min(y0, y1) < bottom and max(y0, y1) > top
    for (x0, y0), (x1, y1), (x2, y2) in zip(run, run[1:], run[2:]):
        found += (x1 - x0) * (x2 - x1) + (y1 - y0) * (y2 - y1) < 0.0
    return found


def _rounded(run: list[Point], radius: float, made: Path | None = None) -> Path:
    """The open line through ``run``, each turn an arc of a circle no larger than the runs beside it allow.

    It goes on from where ``made`` is, or is a path of its own.
    """
    if made is None:
        made = Path()
        made.move_to(*run[0])
    last = run[0]
    for index in range(1, len(run) - 1):
        before, corner, after = run[index - 1], run[index], run[index + 1]
        turn = _turn(before, corner, after)
        if radius <= 0.0 or not 1e-6 < turn < math.pi - 1e-6:
            made.line_to(*corner)
            last = corner
            continue
        came, goes = math.dist(before, corner), math.dist(corner, after)
        # A circle of the radius touches both runs this far from the corner.
        # A run between two turns is shared by them; one at an end is its turn's alone.
        cut = min(radius * math.tan(turn / 2), came if index == 1 else came / 2,
                  goes if index == len(run) - 2 else goes / 2)
        enters, leaves = _toward(corner, before, cut / came), _toward(corner, after, cut / goes)
        if math.dist(last, enters) > came * 1e-9:
            made.line_to(*enters)
        handle = _handle(turn)
        made.bezier_curve_to(*_toward(enters, corner, handle), *_toward(leaves, corner, handle), *leaves)
        last = leaves
    # A line of no length at the end of another would leave the wire facing nowhere there.
    if len(run) == 2 or len(run) > 2 and math.dist(last, run[-1]) > math.dist(run[-2], run[-1]) * 1e-9:
        made.line_to(*run[-1])
    return made


def _toward(start: Point, end: Point, share: float) -> Point:
    return start[0] + (end[0] - start[0]) * share, start[1] + (end[1] - start[1]) * share
