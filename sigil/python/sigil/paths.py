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

:func:`crossings` finds where strokes pass one another and says which goes
over. To weave them, draw every path, then draw each crossing's upper
patch again, in the same strokes::

    for crossing in paths.crossings(knot, width=20):
        pen.path(crossing.over.patch)

A stroke laid on a wider one, such as a band on its dark edge, covers the
ends of the wider one's patch where its own is a little longer, which is
the patch at a ``width`` a little larger. The soft edge of a stroke is
drawn twice where a patch lies on it, so at one pixel a unit a short
brighter line can be seen on it at a patch's ends.

Nothing is kept from one call to the next, so what does not move is worked
out once, in a sketch's ``setup``.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal, NamedTuple, TypeAlias

from ._checked import numbers
from ._native import Path, combine_paths, offset_path, path_crossings

__all__ = ["Crossing", "FillRule", "Pass", "crossings", "exclude", "intersect", "offset", "subtract", "unite"]

#: Which parts of a path that crosses itself are inside it.
FillRule: TypeAlias = Literal["nonzero", "evenodd"]


class Pass(NamedTuple):
    """One of the two strokes at a crossing."""

    #: The path it is on, by its place among those given.
    path: int
    #: How far along that path the crossing is, as ``Path.sample`` counts it.
    distance: float
    #: The short stretch of the path to draw again to put it on top here.
    patch: Path


class Crossing(NamedTuple):
    """A place where two paths cross, or one crosses itself."""

    point: tuple[float, float]
    #: The pass that goes over, where every path goes over and under in turn.
    over: Pass
    #: The pass that goes under. Drawing its patch instead turns this one crossing round.
    under: Pass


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


def crossings(*paths: Path, width: float) -> list[Crossing]:
    """Every place ``paths`` cross each other or themselves, in the order a hand following each in turn meets them.

    The first path goes over at the first crossing, and from there each
    goes over and under in turn. Closed paths always can; where open ones
    leave no way to, two neighbouring crossings somewhere are alike.

    ``width`` is that of the widest stroke the paths are drawn with. A
    patch is long enough to cover a stroke so wide, and stops half way to
    the crossing before or after.

    Paths cross where one goes over to the other side of the other, and
    there once, at a corner as anywhere else. Two that share a stretch cross
    once, somewhere along it, if they part on the other side from the one
    they met on. Paths that touch and turn back, part on the side they met
    on or end on one another do not cross. So two closed paths cross an even
    number of times. Where three pass through one place, each pair crosses.
    """
    numbers(width=width)
    return [Crossing(point, Pass(*over), Pass(*under)) for point, over, under in path_crossings(paths, width)]


def _ruled(paths: tuple[Path, ...], fill_rule: FillRule | Sequence[FillRule]) -> list[tuple[Path, bool]]:
    """Each path, and whether it is read by the even-odd rule."""
    rules = [fill_rule] * len(paths) if isinstance(fill_rule, str) else list(fill_rule)
    if len(rules) != len(paths):
        raise ValueError(f"'fill_rule' is one rule, or one for each of the {len(paths)} paths, not {len(rules)}")
    for rule in rules:
        if rule not in ("nonzero", "evenodd"):
            raise ValueError(f"'{rule}' is not a fill rule: use nonzero or evenodd")
    return [(path, rule == "evenodd") for path, rule in zip(paths, rules)]
