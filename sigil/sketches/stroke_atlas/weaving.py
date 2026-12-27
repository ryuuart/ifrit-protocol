"""Strands to weave, rules to weave them by, and where along a strand the over and under does not alternate."""

from collections import defaultdict
from collections.abc import Callable, Sequence
from itertools import pairwise
from math import cos, sin, tau
from typing import NamedTuple

from sigil import Path, paths, shapes
from sigil.paths import alternate, pairs, pinned, sequence
from stroke_atlas.layers import Swing, moved

WIDE, HIGH = 190, 176                       # the cell a subject is made for
X, Y = WIDE / 2, HIGH / 2


class Subject(NamedTuple):
    name: str
    strands: Sequence[Path]
    breadth: float                          # of a strap over all, its ink edges with it
    said: str


def around(radius: float, share: float, y: float = Y) -> tuple[float, float]:
    return X + radius * sin(share * tau), y - radius * cos(share * tau)


def chords() -> list[Path]:
    """A star of seven points as seven strands, each from one point to the next but one."""
    return [Path.line(*around(80, point / 7, Y + 4), *around(80, (point + 2) / 7, Y + 4)) for point in range(7)]


def rings() -> list[Path]:
    return [Path.circle(*around(29, ring / 3, Y + 6), 46) for ring in range(3)]


def cover() -> list[Path]:
    """A frame and two lozenges, whose points stand far enough out of it to leave each crossing room."""
    lozenge = [(X, 6), (X + 58, 55), (X, 104), (X - 58, 55)]
    return [shapes.xywh(X - 40, 20, 80, HIGH - 40), Path.polygon(lozenge),
            Path.polygon([(x, HIGH - y) for x, y in lozenge])]


BRAID_EVERY = 44


def braid_frame() -> Path:
    return shapes.xywh(20, 20, WIDE - 40, HIGH - 40, corner_radius=48)


def braid(count: int = 3, swing: float = 9) -> list[Path]:
    """Waves a third of a repeat apart round a frame, and on each of its sides a whole number of them."""
    return [moved(braid_frame(), Swing(lambda part, strand=strand: sin(tau * (part + strand / count)), swing, BRAID_EVERY))
            for strand in range(count)]


def knot() -> list[Path]:
    return [shapes.trochoid(5, 2, 4.4, radius=80, x=X, y=Y + 4)]


SUBJECTS = [
    Subject("Seven chords", chords(), 11, "open lines"),
    Subject("Three rings", rings(), 13, "closed"),
    Subject("A frame and two lozenges", cover(), 9, "closed"),
    Subject("A braid of three", braid(), 7, "closed"),
    Subject("One knot", knot(), 9, "one closed line"),
]


def other(order: str) -> str:
    return "under" if order == "over" else "over"


def in_pairs(subject: Sequence[Path]) -> Callable | None:
    """Each strand over the next, and the last over the first. One strand has no other to be over."""
    count = len(subject)
    return pairs(*((strand, (strand + 1) % count) for strand in range(count))) if count > 1 else None


PINNED = 2                                  # which crossing of a subject is turned over
RULES: list[tuple[str, str, Callable]] = [
    ("In turn", "Every strand goes over, then under.", lambda subject: alternate),
    ("A pattern, by number", "Over, over, under, and again.", lambda subject: sequence("over", "over", "under")),
    ("By pairs", "Each strand over the next.", in_pairs),
    ("In turn, but for one", "The ringed crossing is turned over.",
     lambda subject: pinned({PINNED: other(paths.crossings(*subject, width=1)[PINNED].order)})),
    ("One of your own", "Mirrored about the upright.",
     lambda subject: lambda crossing: crossing.order if crossing.point[0] < X - 0.5 else other(crossing.order)),
]


def breaks(strands: Sequence[Path], crossed) -> list[tuple[float, float]]:
    """Where a strand goes over twice running, or under twice: a place half way between the two."""
    passes = defaultdict(list)
    for crossing in crossed:
        for each in (crossing.first, crossing.second):
            passes[each.path].append((each.distance, each == crossing.over))
    found = []
    for strand, met in passes.items():
        met.sort()
        line = strands[strand]
        whole = line.length()
        if line.is_closed():
            met.append((met[0][0] + whole, met[0][1]))
        found += [line.point_at_length((start + end) / 2 % whole)[:2] for (start, over), (end, again) in pairwise(met) if over == again]
    return found
