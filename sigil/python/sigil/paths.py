"""Paths made of other paths: united, cut, offset, and woven over and under where they cross.

:func:`union`, :func:`intersect`, :func:`subtract` and :func:`exclude`
take the areas paths fill and answer the :class:`sigil.Path` round what is
kept of them, and :func:`offset` moves the edge of one outward or inward::

    ring = paths.subtract(shapes.circle(radius=50), shapes.circle(radius=40))
    halo = paths.offset(shapes.star(5), 0.1, linejoin="round")

``fill_rule`` says which parts of a path that crosses itself are inside
it, in CSS's words: one for every path, or a list of one for each. A
subpath left open is closed by a straight line, as a fill closes it. A
result fills the same by either rule, and where nothing is kept it is a
path with nothing in it.

:func:`displace` moves the line of a path sideways, by a distance that may
change along the way, which lays a wave along an outline::

    wavy = paths.displace(outline, lambda distance: 6 * math.sin(math.tau * distance / 40))

:func:`weave` draws strands so that they pass over and under one another,
each with the strokes it is given, the first on top::

    paths.weave(graphics, [knot], [("#efb87e", 16), ("#101820", 22)])

A rule says which strand passes over at each :class:`Crossing`. It is a
function of the crossing that answers what the first of the two strands
does there, ``"over"`` or ``"under"``. :func:`alternate`, which has every
strand go over and under in turn, is the one used until another is given.
:func:`sequence` repeats a pattern, :func:`pairs` says of two strands which
passes over the other, and :func:`pinned` turns single crossings of any
other rule. One of your own is as short::

    paths.weave(graphics, strands, stroke, rule=lambda crossing: "over" if crossing.point[0] < 100 else "under")

:func:`crossings` finds where strands cross and draws nothing, for what is
to be done at a crossing beside weaving it.

:func:`corners` finds where a path turns, each :class:`Corner` with how far
along it is and how sharp, and :func:`around_corners` the stretches of the
path near one, which are what an element's ``stroke_corners`` draws.

Nothing is kept from one call to the next, so what does not move is worked
out once, in a sketch's ``setup``.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import TYPE_CHECKING, Literal, NamedTuple, TypeAlias

from ._checked import MOST, count, number, numbers
from ._corners import Corner, around_corners, corners
from ._native import Path, combine_paths, displace_path, offset_path, path_crossings

if TYPE_CHECKING:
    from .draw import Graphics

__all__ = [
    "Corner", "Crossing", "FillRule", "Order", "Pass", "Rule", "Strokes", "alternate", "around_corners", "corners", "crossings",
    "displace", "exclude", "intersect", "offset", "pairs", "pinned", "sequence", "subtract", "union", "weave",
]

#: Which parts of a path that crosses itself are inside it.
FillRule: TypeAlias = Literal["nonzero", "evenodd"]

#: What the first strand of a crossing does there.
Order: TypeAlias = Literal["over", "under"]

#: What a strand is drawn with, the first on top: each a paint and a width, as ``Graphics.stroke`` takes them.
Strokes: TypeAlias = Sequence[tuple[object, float]]


class Pass(NamedTuple):
    """One of the two strands at a crossing."""

    #: The path it is on, by its place among those given.
    path: int
    #: How far along that path the crossing is, as ``Path.point_at_length`` counts it.
    distance: float
    #: The same as a share of the path's length, from 0 to 1.
    share: float
    #: The stretch of the path to draw again to put it on top here. It runs past both ends of the other pass's ``area``.
    patch: Path
    #: What the strand's own line covers where the two meet, a little wider than it. The other pass's ``patch`` goes
    #: over this strand here, and does nothing elsewhere, where it is drawn with this as its clip.
    area: Path


class Crossing(NamedTuple):
    """A place where two paths cross, or one crosses itself."""

    #: Its place among the crossings, counted from 0.
    index: int
    point: tuple[float, float]
    #: The pass of the path given first. Of a path that crosses itself, the one it comes to first.
    first: Pass
    #: The other pass.
    second: Pass
    #: What ``first`` does here. A rule is shown what it does where every path goes over and under in turn.
    order: Order
    #: Its place in the order to draw the crossings again in, so that where three strands meet what lies on top is
    #: drawn last. A rule, which is asked before that is known, is shown the ``index``.
    turn: int

    @property
    def over(self) -> Pass:
        """The pass that goes over."""
        return self.first if self.order == "over" else self.second

    @property
    def under(self) -> Pass:
        """The pass that goes under."""
        return self.second if self.order == "over" else self.first


#: Says what the first strand of a crossing does there.
Rule: TypeAlias = Callable[[Crossing], Order]


def union(*paths: Path, fill_rule: FillRule | Sequence[FillRule] = "nonzero") -> Path:
    """What any of ``paths`` covers, as one path. Of a single path, its own outline with no line inside it."""
    return combine_paths("union", _ruled(paths, fill_rule))


def intersect(*paths: Path, fill_rule: FillRule | Sequence[FillRule] = "nonzero") -> Path:
    """What every one of ``paths`` covers."""
    return combine_paths("intersect", _ruled(paths, fill_rule))


def subtract(path: Path, *others: Path, fill_rule: FillRule | Sequence[FillRule] = "nonzero") -> Path:
    """What ``path`` covers and none of ``others`` does."""
    return combine_paths("subtract", _ruled((path, *others), fill_rule))


def exclude(*paths: Path, fill_rule: FillRule | Sequence[FillRule] = "nonzero") -> Path:
    """What an odd number of ``paths`` covers: of two, what one of them covers alone."""
    return combine_paths("exclude", _ruled(paths, fill_rule))


def offset(path: Path, distance: float, *, linejoin: Literal["miter", "round", "bevel"] = "miter",
           miterlimit: float = 4.0, fill_rule: FillRule = "nonzero") -> Path:
    """The area ``path`` covers with its edge moved ``distance`` outward, or inward for a distance below nought.

    ``linejoin`` and ``miterlimit`` say how the edge goes round a corner it
    opens, as they do for a stroke. An area no wider than twice the
    distance is gone when it is moved inward. The time it takes grows with
    the corners: an outline of several thousand takes longer than a frame.
    """
    numbers(distance=distance, miterlimit=miterlimit)
    [(path, even_odd)] = _ruled((path,), fill_rule)
    return offset_path(path, distance, even_odd, linejoin, miterlimit)


def displace(path: Path, across: float | Sequence[float] | Callable[[float], float], *, step: float | None = None) -> Path:
    """``path`` with its line moved sideways by ``across``, to the left of the way it goes, or to the right below nought.

    The left is outside a shape drawn clockwise, as those of
    :mod:`sigil.shapes` are. ``across`` is one distance for all of it; a run
    of them, spread evenly from its start to its end; or a function of the
    distance along it, as ``Path.point_at_length`` counts one, asked every
    ``step``, which is a 1024th of the path until given. Between two of them
    it changes evenly.

    At a corner the outer side goes round in an arc, and the inner ones are
    cut off where they meet or, where the distance changes too fast for
    them to, at the point of the mitre. Where the path bends more tightly than it is
    moved inward, it crosses itself. A closed path stays closed, and joins
    smoothly where a wave along it comes out even. The result is made of
    straight lines. :func:`offset` moves the edge of an area, and leaves
    nothing crossing itself.
    """
    if step is not None and not callable(across):
        raise ValueError("'step' is how often a function of the distance is asked, and 'across' is none")
    if callable(across):
        length, times = path.length(), 1024
        if step is not None:
            if number("step", step) <= 0.0 or length / step > MOST:
                raise ValueError(f"'step' is a distance above 0, and a millionth of the path or more, not {step}")
            times = max(1, math.ceil(length / step))
        across = [across(length * index / times) for index in range(times + 1)]
    elif not isinstance(across, Iterable):
        across = [across]
    return displace_path(path, [number("across", each) for each in across])


def alternate(crossing: Crossing) -> Order:
    """The rule by which every strand goes over and under in turn, the first over at the first crossing.

    Closed paths always can. Where open ones leave no way to, two
    neighbouring crossings somewhere are alike.
    """
    return crossing.order


def sequence(*pattern: Order) -> Rule:
    """The rule that gives the crossings ``pattern``'s orders one after another by their index, and then again."""
    if not pattern:
        raise ValueError("'pattern' is one order or more, each 'over' or 'under'")
    pattern = tuple(_order("pattern", each) for each in pattern)
    return lambda crossing: pattern[crossing.index % len(pattern)]


def pairs(*over: tuple[int, int]) -> Rule:
    """The rule that has one strand pass over another wherever they cross.

    Each of ``over`` is two strands by their place among those given, the
    first passing over the second, so ``pairs((0, 1), (1, 2), (2, 0))``
    lays each of three over the next. Two strands that are not named go
    over and under in turn, as :func:`alternate` has them.
    """
    decided = {}
    for pair in over:
        try:
            upper, lower = (count("over", strand) for strand in pair)
        except (TypeError, ValueError):
            raise ValueError(f"'over' takes pairs of two strands, each by its place from 0, not {pair!r}") from None
        if upper == lower:
            raise ValueError(f"'over' takes pairs of two strands, and {pair!r} is one: a strand does not pass over itself all along")
        if decided.setdefault((min(pair), max(pair)), upper) != upper:
            raise ValueError(f"'over' has strands {lower} and {upper} each pass over the other")

    def rule(crossing: Crossing) -> Order:
        first, second = crossing.first.path, crossing.second.path
        upper = decided.get((first, second))
        return crossing.order if upper is None else "over" if upper == first else "under"

    return rule


def pinned(orders: Mapping[int, Order], rule: Rule = alternate) -> Rule:
    """Another rule but for some crossings: ``orders`` says what the first strand does at each of them, by its index.

    An index past the last crossing pins none.
    """
    if not isinstance(orders, Mapping):
        raise TypeError(f"'orders' is a dictionary of an order for each index, such as {{2: 'over'}}, not {orders!r}")
    pins = {count("orders", index): _order("orders", order) for index, order in orders.items()}
    _callable(rule)
    return lambda crossing: pins[crossing.index] if crossing.index in pins else rule(crossing)


def crossings(*paths: Path, width: float | Sequence[float], rule: Rule = alternate) -> list[Crossing]:
    """Every place ``paths`` cross each other or themselves, and which strand goes over at each.

    They come by the first of the two paths and then along it, as a hand
    following each path in turn meets them. ``rule`` is asked of each in
    that order what the first of its strands does.

    ``width`` is that of the widest stroke the paths are drawn with, or a
    list of one for each path, which is how wide the two of a crossing are
    where they meet.

    Paths cross where one goes over to the other side of the other, and
    there once, at a corner as anywhere else. Two that share a stretch cross
    once, somewhere along it, if they part on the other side from the one
    they met on. Paths that touch and turn back, part on the side they met
    on or end on one another do not cross. So two closed paths cross an even
    number of times. Where three pass through one place, each pair crosses.

    :func:`weave` draws paths woven so. By hand, draw every path, and then
    at each crossing, by its ``turn``, the ``patch`` of the pass that goes
    over in the same strokes, in a layer whose clip is the ``area`` of the
    one that goes under.
    """
    widths = [number("width", each) for each in (width if isinstance(width, Iterable) else [width])]
    _callable(rule)

    def first_goes_over(found: tuple) -> bool:
        return _order("rule", rule(_crossing(found))) == "over"

    return [_crossing(found) for found in path_crossings(paths, widths, None if rule is alternate else first_goes_over)]


def weave(graphics: Graphics, strands: Sequence[Path], stroke: Strokes | Sequence[Strokes], *,
          rule: Rule = alternate) -> None:
    """Draws ``strands`` woven, each passing over or under where it crosses another or itself.

    ``stroke`` is a list of ``(paint, width)`` with the first on top, so
    the widest comes last, such as a band on its dark edge:
    ``[("gold", 10), ("black", 15)]``; or a list of such lists, one for
    each strand. ``rule`` says which strand passes over at each crossing,
    as for :func:`crossings`.

    The strands are drawn in the order they are given, with the pen's cap,
    join and placement, unfilled and undashed. Then, wherever one passes
    over, it is drawn again inside the line of the one beneath, so a paint
    that is not solid shows that one through it. A group of them is faded
    as a whole by a layer round the call.
    """
    strands = _paths("strands", strands)
    each = _strokes_of(stroke, len(strands))
    if not strands:
        return
    with graphics.state():
        # What a stroke or the rule refuses is refused before anything is drawn.
        for laid in each:
            graphics.stroke(laid)
        crossed = crossings(*strands, width=[max(width for _, width in laid) for laid in each], rule=rule)
        graphics.no_fill()
        graphics.stroke_dasharray(None)
        for strand, laid in zip(strands, each):
            graphics.stroke(laid)
            graphics.path(strand)
        for crossing in sorted(crossed, key=lambda crossing: crossing.turn):
            graphics.stroke(each[crossing.over.path])
            with graphics.layer(clip=crossing.under.area):
                graphics.path(crossing.over.patch)


def _crossing(found: tuple) -> Crossing:
    index, point, first, second, over, turn = found
    return Crossing(index, point, Pass(*first), Pass(*second), "over" if over else "under", turn)


def _order(name: str, value: object) -> Order:
    if value not in ("over", "under"):
        raise ValueError(f"'{name}' says 'over' or 'under' of a crossing, not {value!r}")
    return value


def _callable(rule: object) -> None:
    if not callable(rule):
        raise TypeError(f"'rule' is a function of a crossing that answers 'over' or 'under', such as paths.alternate, not {rule!r}")


def _strokes_of(strokes: Strokes | Sequence[Strokes], strands: int) -> list[list[tuple[object, float]]]:
    """The strokes of each strand, from those of all or a list of them for each."""
    expected = "'stroke' is a list of (paint, width), or such a list for each strand"
    if isinstance(strokes, str) or not isinstance(strokes, Sequence) or not strokes:
        raise ValueError(f"{expected}, not {strokes!r}")

    def is_stroke(value: object) -> bool:
        return isinstance(value, (list, tuple)) and len(value) == 2 and hasattr(value[1], "__float__")

    if all(is_stroke(each) for each in strokes):
        return [list(strokes)] * strands
    if not all(isinstance(each, (list, tuple)) and each and all(is_stroke(one) for one in each) for each in strokes):
        raise ValueError(f"{expected}, not {strokes!r}")
    if len(strokes) != strands:
        raise ValueError(f"{expected}: {strands} of them, not {len(strokes)}")
    return [list(each) for each in strokes]


def _paths(name: str, given: object) -> list[Path]:
    """What was given as several paths, as a list of them."""
    paths = list(given) if isinstance(given, Iterable) and not isinstance(given, Path) else [None]
    if not all(isinstance(path, Path) for path in paths):
        raise TypeError(f"'{name}' takes several paths, not {given!r}")
    return paths


def _ruled(paths: tuple[Path, ...], fill_rule: FillRule | Sequence[FillRule]) -> list[tuple[Path, bool]]:
    """Each path, and whether it is read by the even-odd rule."""
    _paths("paths", paths)
    rules = list(fill_rule) if isinstance(fill_rule, (list, tuple)) else [fill_rule] * len(paths)
    if len(rules) != len(paths):
        raise ValueError(f"'fill_rule' is one rule, or one for each of the {len(paths)} paths, not {len(rules)}")
    for rule in rules:
        if rule not in ("nonzero", "evenodd"):
            raise ValueError(f"'{rule}' is not a fill rule: use nonzero or evenodd")
    return [(path, rule == "evenodd") for path, rule in zip(paths, rules)]
