"""Strands to weave, rules to weave them by, and where along a strand the over and under does not alternate."""

from collections import defaultdict
from collections.abc import Callable, Sequence
from itertools import pairwise
from math import cos, hypot, pi, sin, tau
from typing import NamedTuple

from sigil import Graphics, Path, kit, paths, shapes
from sigil.elements import box, text
from sigil.paths import alternate, pairs, pinned, sequence
from stroke_atlas.drawings import LEAF, LINK
from stroke_atlas.layers import CUT, INK, RED, Line, Marks, Swing, moved, wave, woven
from stroke_atlas.shown import code, fine, headed

PALE, ASH = kit.PALETTE.background, kit.PALETTE.ash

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
    """Waves a third of a repeat apart round a frame, each at its height in a corner, so that the braid is its own mirror image."""
    return [moved(braid_frame(), Swing(lambda part, strand=strand: cos(tau * (part + strand / count)), swing, BRAID_EVERY))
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
    ("One of your own", "The right mirrors the left.", lambda subject: mirrored(subject)),
]


def mirrored(subject: Sequence[Path]) -> Callable:
    """In turn at the left of the upright, and at the right of it whatever is over at the left, seen in a mirror.

    What mirrors a strand may be another strand, so which of the two at a
    crossing it is goes by its heading. A crossing on the upright mirrors
    itself, and no rule can turn it into its own opposite, so it is as it was.
    """
    crossed = paths.crossings(*subject, width=1)
    if not crossed:
        return alternate

    def heading(strand) -> float:
        return subject[strand.path].point_at_length(strand.distance)[2]

    def apart(first: float, second: float) -> float:
        return abs((first - second + pi / 2) % pi - pi / 2)

    orders = {}
    for crossing in crossed:
        x, y = crossing.point
        across = min(crossed, key=lambda each: hypot(2 * X - x - each.point[0], y - each.point[1]))
        if x > X + 0.5 and hypot(2 * X - x - across.point[0], y - across.point[1]) < 1:
            facing = pi - heading(across.over)
            orders[crossing.index] = "over" if apart(heading(crossing.first), facing) < apart(heading(crossing.second), facing) else "under"
    return pinned(orders)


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


# How they are shown.

def straps(strands, breadth_over: float, how, marks: bool = True, ringed=None, axis: bool = False, unit: float = 1):
    """Straps woven by a rule, with a red dot wherever a strand goes over or under twice running."""
    crossed = paths.crossings(*strands, width=breadth_over, rule=how)
    broken = breaks(strands, crossed)

    def draw(pen: Graphics):
        pen.translate((pen.width - unit * WIDE) / 2, (pen.height - unit * HIGH) / 2)
        pen.scale(unit)
        if axis:
            Line(0.8, ASH, dash=(5, 3, 1, 3)).lay(pen, Path.line(X, -6, X, HIGH + 6))
        pen.stroke_linejoin("miter")
        paths.weave(pen, strands, [(PALE, breadth_over - 3), (INK, breadth_over)], rule=how)
        pen.no_stroke()
        pen.fill(RED)
        for x, y in broken if marks else ():
            pen.circle(x, y, 2.7)
        if ringed is not None:
            pen.no_fill()
            pen.stroke(RED)
            pen.stroke_width(1.5)
            pen.circle(*crossed[ringed].point, breadth_over)
    return draw, len(crossed), len(broken)


def told(count: int, broken: int) -> str:
    return f"{count} crossings, {broken or 'no'} break{'s' * (broken != 1)}"


SMALLER = 0.86                              # than told, in the crossing of subjects and rules


def rules():
    cells = [text("", classes="fine")] + [box(text(name, classes="label"), fine(said), gap=2) for name, said, _ in RULES]
    for subject in SUBJECTS:
        count = len(subject.strands)
        cells.append(box(text(subject.name, classes="label"), fine(f"{count} strand{'s' * (count > 1)}, {subject.said}"), gap=2, justify_content="center"))
        for name, _, make in RULES:
            how = make(subject.strands)
            if how is None:
                cells.append(box(fine("A line has no pair with itself, so this rule cannot be said of it.", text_align="center"),
                                 classes="well", padding=30, height=SMALLER * HIGH + 8))
                continue
            draw, count, broken = straps(subject.strands, subject.breadth, how, ringed=PINNED if "but for one" in name else None,
                                         axis="own" in name, unit=SMALLER)
            cells.append(box(kit.well(draw, height=SMALLER * HIGH + 8), fine(told(count, broken)), gap=3))
    return box(*cells, display="grid", grid_template_columns="112px repeat(5, minmax(0px, 1fr))", column_gap=10, row_gap=12)


def has_to_break():
    """Three weaves at one size: one that alternates, one that cannot, and one that is made not to."""
    x, y = X, Y
    star = Path.polygon([around(80, 2 * point / 7, y + 4) for point in range(7)])
    corners_of = [around(84, share, y + 22) for share in (0, 1 / 3, 2 / 3)]
    triangle = [Path.line(ax - 0.12 * (bx - ax), ay - 0.12 * (by - ay), bx + 0.12 * (bx - ax), by + 0.12 * (by - ay))
                for (ax, ay), (bx, by) in zip(corners_of, corners_of[1:] + corners_of[:1])]
    loose = Path.line(x - 8, y + 34, x + 78, y - 22)
    panel = [shapes.xywh(x - 52, 28, 104, HIGH - 56), Path.polygon([(x, 4), (x + 78, y), (x, HIGH - 4), (x - 78, y)])]
    for strands, how, name, said, axis in (
            ([star], paths.alternate, "It need not",
             "A closed line on a flat ground always comes out, however odd the number of its crossings. "
             "So do seven chords, and three rings.", False),
            ([*triangle, loose], paths.alternate, "It must, for a loose end",
             "Three straps alternate. A fourth that ends inside the cell they close goes out through one side only, "
             "and has nothing to answer it.", False),
            (panel, mirrored(panel), "It must, for a mirror",
             "A cover whose left is to mirror its right. A strap that comes to the upright through the middle "
             "meets itself there, over and over again.", True)):
        draw, count, broken = straps(strands, 11, how, axis=axis, unit=1.36)
        yield kit.figure(headed(name, told(count, broken)), kit.well(draw, height=254), caption=said)


WOVEN = [
    ("Two lines, and the ground between", lambda: [Line(9, CUT), Line(12)]),
    ("Dashes in a case, in step", lambda: [Line(4, RED, dash=(9, 6)), Line(9, CUT), Line(12)]),
    ("Fanfare: two and one", lambda: [Line(1.3, across=6), Line(1.3, across=3), Line(1.3, across=-6)]),
    ("A chain", lambda: Marks(LINK, 11, outline=1.4)),
    ("Leaves on a stem that swings", lambda: [Marks(LEAF, 16, clear=0, paint=RED), Line(1.4, across=wave(2.6, 16))]),
]


def any_woven():
    subject = [shapes.trochoid(5, 2, 4.4, radius=88, x=X, y=Y + 4)]
    for name, call in WOVEN:
        def draw(pen: Graphics, call=call):
            pen.translate((pen.width - WIDE) / 2, 7)
            woven(pen, subject, call(), gap=1.5)
        yield kit.figure(kit.well(draw, height=196), code(call), label=name)
    for out, name in ((22, "A point well clear of the frame"), (9, "A point too near it")):
        x, y = X, Y
        point = 52 + out
        panel = [shapes.xywh(x - 52, y - 52, 104, 104),
                 Path.polygon([(x, y - point), (x + point, y), (x, y + point), (x - point, y)])]
        draw, *_ = straps(panel, 14, paths.alternate)
        yield kit.figure(kit.well(draw, height=196), fine(
            "Every crossing lies two straps from the nearest corner, and is clean." if out > 20 else
            "Its two crossings lie less than a strap from the point, and what is on top is cut short. Leave room."), label=name)
