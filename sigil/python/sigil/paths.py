"""Paths made of other paths: united, cut, offset, and woven over and under where they cross.

:func:`unite`, :func:`intersect`, :func:`subtract` and :func:`exclude`
take the areas paths fill and answer the :class:`sigil.Path` round what is
kept of them, and :func:`offset` moves the edge of one outward or inward::

    ring = paths.subtract(shapes.circle(radius=50), shapes.circle(radius=40))
    halo = paths.offset(shapes.star(5), 0.1, join="round")

``fill_rule`` says which parts of a path that crosses itself are inside
it, in CSS's words: one for every path, or a list of one for each. A
subpath left open is closed by a straight line, as a fill closes it. A
result fills the same by either rule, and where nothing is kept it is a
path with nothing in it.

:func:`crossings` finds where strands cross. To weave them, draw every
strand, and then at each crossing the strand that goes over again, inside
the line of the other::

    for crossing in sorted(paths.crossings(knot, width=20), key=lambda crossing: crossing.turn):
        with pen.layer(clip=crossing.under.area):
            pen.path(crossing.over.patch)

A rule says which strand passes over at each :class:`Crossing`. It is a
function of the crossing that answers what the first of the two strands
does there, ``"over"`` or ``"under"``. :func:`alternate`, which has every
strand go over and under in turn, is the one used until another is given.
:func:`sequence` repeats a pattern, :func:`pairs` says of two strands which
passes over the other, and :func:`pinned` turns single crossings of any
other rule. One of your own is as short::

    paths.crossings(*strands, width=20, rule=lambda crossing: "over" if crossing.point[0] < 100 else "under")

Nothing is kept from one call to the next, so what does not move is worked
out once, in a sketch's ``setup``.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Literal, NamedTuple, TypeAlias

from ._checked import count, numbers
from ._native import Path, combine_paths, offset_path, path_crossings

__all__ = [
    "Crossing", "FillRule", "Order", "Pass", "Rule", "alternate", "crossings", "exclude", "intersect", "offset",
    "pairs", "pinned", "sequence", "subtract", "unite",
]

#: Which parts of a path that crosses itself are inside it.
FillRule: TypeAlias = Literal["nonzero", "evenodd"]

#: What the first strand of a crossing does there.
Order: TypeAlias = Literal["over", "under"]


class Pass(NamedTuple):
    """One of the two strands at a crossing."""

    #: The path it is on, by its place among those given.
    path: int
    #: How far along that path the crossing is, as ``Path.sample`` counts it.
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


def unite(*paths: Path, fill_rule: FillRule | Sequence[FillRule] = "nonzero") -> Path:
    """What any of ``paths`` covers, as one path. Of a single path, its own outline with no line inside it."""
    return combine_paths("unite", _ruled(paths, fill_rule))


def intersect(*paths: Path, fill_rule: FillRule | Sequence[FillRule] = "nonzero") -> Path:
    """What every one of ``paths`` covers."""
    return combine_paths("intersect", _ruled(paths, fill_rule))


def subtract(path: Path, *others: Path, fill_rule: FillRule | Sequence[FillRule] = "nonzero") -> Path:
    """What ``path`` covers and none of ``others`` does."""
    return combine_paths("subtract", _ruled((path, *others), fill_rule))


def exclude(*paths: Path, fill_rule: FillRule | Sequence[FillRule] = "nonzero") -> Path:
    """What an odd number of ``paths`` covers: of two, what one of them covers alone."""
    return combine_paths("exclude", _ruled(paths, fill_rule))


def offset(path: Path, distance: float, *, join: Literal["miter", "round", "bevel"] = "miter",
           miter_limit: float = 4.0, fill_rule: FillRule = "nonzero") -> Path:
    """The area ``path`` covers with its edge moved ``distance`` outward, or inward for a distance below nought.

    ``join`` and ``miter_limit`` say how the edge goes round a corner it
    opens, as they do for a stroke. An area no wider than twice the
    distance is gone when it is moved inward. The time it takes grows with
    the corners: an outline of several thousand takes longer than a frame.
    """
    numbers(distance=distance, miter_limit=miter_limit)
    [(path, even_odd)] = _ruled((path,), fill_rule)
    return offset_path(path, distance, even_odd, join, miter_limit)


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
    pins = {count("orders", index): _order("orders", order) for index, order in orders.items()}
    _callable(rule)
    return lambda crossing: pins[crossing.index] if crossing.index in pins else rule(crossing)


def crossings(*paths: Path, width: float, rule: Rule = alternate) -> list[Crossing]:
    """Every place ``paths`` cross each other or themselves, and which strand goes over at each.

    They come by the first of the two paths and then along it, as a hand
    following each path in turn meets them. ``rule`` is asked of each in
    that order what the first of its strands does.

    ``width`` is that of the widest stroke the paths are drawn with, which
    is how wide the two of a crossing are where they meet.

    Paths cross where one goes over to the other side of the other, and
    there once, at a corner as anywhere else. Two that share a stretch cross
    once, somewhere along it, if they part on the other side from the one
    they met on. Paths that touch and turn back, part on the side they met
    on or end on one another do not cross. So two closed paths cross an even
    number of times. Where three pass through one place, each pair crosses.

    To weave them, draw every path, and then
    at each crossing, by its ``turn``, the ``patch`` of the pass that goes
    over in the same strokes, in a layer whose clip is the ``area`` of the
    one that goes under.
    """
    numbers(width=width)
    _callable(rule)

    def first_goes_over(found: tuple) -> bool:
        return _order("rule", rule(_crossing(found))) == "over"

    return [_crossing(found) for found in path_crossings(paths, width, None if rule is alternate else first_goes_over)]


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


def _ruled(paths: tuple[Path, ...], fill_rule: FillRule | Sequence[FillRule]) -> list[tuple[Path, bool]]:
    """Each path, and whether it is read by the even-odd rule."""
    rules = [fill_rule] * len(paths) if isinstance(fill_rule, str) else list(fill_rule)
    if len(rules) != len(paths):
        raise ValueError(f"'fill_rule' is one rule, or one for each of the {len(paths)} paths, not {len(rules)}")
    for rule in rules:
        if rule not in ("nonzero", "evenodd"):
            raise ValueError(f"'{rule}' is not a fill rule: use nonzero or evenodd")
    return [(path, rule == "evenodd") for path, rule in zip(paths, rules)]
