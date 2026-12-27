"""What lies between two outlines: as sizes are graded, from one to another in steps, each step an outline of its own.

The library has no word for it, so it is done here two ways. An outline that has a rule is asked again for each size between. One that
has none is read at as many places as another, and each place goes straight to its own.
"""

from itertools import pairwise
from math import ceil, pi, sin, tau
from typing import NamedTuple

import numpy as np

from outlines.drawn import CARD, CELL, INK, RED, drawing, filled, lined, placed, wrong
from outlines.printed import CREAM, NAVY, PRINT, SERIF, STRAW
from outlines.things import Balloon, Stamp, Tag, Ticket
from sigil import Path, arrange, color, kit, paths, shapes
from sigil.elements import Element
from sigil.motion import lerp
from sigil.plot import label, path

PLACES = 128                                    # that an outline is read at

INCH = 25.4
FIRST, LAST = (2.75 * INCH, 1.375 * INCH), (6.25 * INCH, 3.125 * INCH)      # a shipping tag No. 1 and No. 8
BETWEEN = 6


class Key(NamedTuple):
    """An outline and its colour, filled, or drawn as a line of a `width`."""

    outline: Path
    color: str | tuple[float, ...]
    width: float | None = None


def sampled(outline: Path) -> np.ndarray:
    """The points of an outline at equal distances along it."""
    distances = np.linspace(0, outline.length(), PLACES, endpoint=not outline.is_closed())
    return np.array([outline.point_at_length(distance)[:2] for distance in distances])


def aligned(points: np.ndarray, others: np.ndarray) -> np.ndarray:
    """The points of a closed outline, begun and run round so that each lies nearest its own of the others."""
    ways = [np.roll(way, -first, axis=0) for way in (points, points[::-1]) for first in range(PLACES)]
    return min(ways, key=lambda way: ((way - others) ** 2).sum())


def blend(*keys: Key, steps: int) -> list[Key]:
    """The keys and `steps` more between each and the next, each place straight to its own. The keys stay as they were given."""
    run = [keys[0]]
    for start, end in pairwise(keys):
        closed = start.outline.is_closed()
        before, after = sampled(start.outline), sampled(end.outline)
        if closed:
            after = aligned(after, before)
        for amount in np.linspace(0, 1, steps + 2)[1:-1]:
            points = lerp(before, after, amount)
            run.append(Key(Path.polygon(points, closed), color.mix(start.color, end.color, amount),
                           start.width and lerp(start.width, end.width, amount)))
        run.append(end)
    return run


def steps_between(start: Key, end: Key) -> int:
    """As many steps as leave no two neighbours further apart than one level of a channel. A mixture goes from colour to colour by a bow
    in some of its channels, so it is looked at where it goes fastest."""
    places = np.linspace(0, 1, 1025)
    levels = 255 * np.array([color.rgba(color.mix(start.color, end.color, amount)) for amount in places])
    return ceil(np.abs(np.diff(levels, axis=0)).max() * (len(places) - 1))


def run(keys: list[Key]) -> list:
    """Every step over the one before."""
    return [path(key.outline, fill=key.color) if key.width is None else path(key.outline, stroke=key.color, stroke_width=key.width) for key in keys]


# By its rule, or by its places.


def tags() -> Element:
    """Eight sizes of tag, laid with their eyelets on one another."""
    tag = Tag()

    def laid(outline: Path, height: float) -> Path:
        return placed(outline, -tag.stands, -height / 2)
    sizes = [lerp(np.array(FIRST), np.array(LAST), at / (BETWEEN + 1)) for at in range(BETWEEN + 2)]
    ruled = [laid(tag(*size), size[1]) for size in sizes]
    # An outline that is read as one line of places can have no hole, so the card and its eyelet are read apart.
    card = [Path.subpaths(outline)[0] for outline in (ruled[0], ruled[-1])]
    read = [step.outline for step in blend(*(Key(each, INK, 1) for each in card), steps=BETWEEN)]
    off = [paths.exclude(step, Path.subpaths(true)[0]) for step, true in zip(read, ruled)][1:-1]
    seen = (-17, -47, 172, 94)
    numbers = [label(str(at + 1), size[0] - tag.stands - 2.6, 0, font_size=10, color=INK) for at, size in enumerate(sizes)]
    worst = max(outline.area() for outline in off)

    def drawn(outlines: list[Path], color=INK) -> list:
        return [line for at, outline in enumerate(outlines) for line in lined(outline, color, 2 if at in (0, len(outlines) - 1) else 1)]
    return kit.columns(
        kit.figure(drawing(*(line for outline in reversed(ruled) for line in filled(outline, CARD)), *drawn(ruled), *numbers, of=seen, height=236),
                   label="By its rule", code="Tag()(*lerp(No. 1, No. 8, amount))",
                   caption="Each number is half an inch longer and a quarter wider than the last. The six between are asked for at their sizes: eight tags, one eyelet."),
        kit.figure(drawing(*filled(read[-1], CARD), *(line for outline in off for line in filled(outline, RED)), *drawn(read), of=seen, height=236),
                   label=wrong(f"By {PLACES} places"), code=f"blend(tag, tag, steps={BETWEEN})",
                   caption=f"Places at equal distances miss the corners, and red is what is wrong: up to {worst:.0f} mm² a tag. A hole is a second line, and is left out."),
        spans=(6, 6))


# What a label is printed with.


def _label(width: float, height: float, corner: float, x: float, y: float) -> Path:
    return placed(shapes.inset(width, height, corner_radius=corner, corner_shape="bevel"), x, y)


def bordered() -> Element:
    """Lines nested from the edge of a label to its middle: a count that somebody chose, and a line that grows thinner."""
    outer = Key(_label(388, 178, 38, 26, 16), STRAW, 3.4)
    inner = Key(Path.ellipse(220, 105, 112, 40), CREAM, 0.6)
    nested = blend(outer, inner, steps=9)
    return kit.figure(drawing(*filled(_label(404, 194, 42, 18, 8), NAVY), *run(nested), *filled(Path.ellipse(220, 105, 106, 34), CREAM),
                              label("MERIDIAN", 220, 105, font_size=26, font_weight=700, font_family=SERIF, color=NAVY), of=(0, 0, 440, 210), height=210),
                      label="A count that somebody chose", code="blend(Key(edge, straw, 3.4), Key(oval, cream, 0.6), steps=9)",
                      caption="Eight corners become none, and a line of 3.4 units one of 0.6. Each begins where the two lie nearest, or the lines would turn as they go.")


def _balloons() -> tuple[Key, Key, Key]:
    """The same railwayman, by how loud he is."""
    return (Key(placed(Balloon(to=(4, 62), root=12, corner=14)(84, 38), 12, 122), "#8fa3a9"),
            Key(placed(Balloon(to=(6, 84), root=16, corner=16)(122, 56), 134, 74), "#2f5c67"),
            Key(placed(Balloon(to=(8, 106), root=22, corner=20)(146, 76), 284, 16), INK))


def _talk(keys: list[Key], given: tuple[int, ...], *words) -> list:
    """The steps as lines, and the outlines they were made from as areas."""
    return [*(line for key in keys for line in lined(key.outline, key.color, 1.25)), *run([keys[at] for at in given]),
            *(label(name, x, y, font_size=size, font_weight=700, color="#ffffff") for name, x, y, size in words)]


def by_a_third() -> Element:
    """Two runs that share an outline, whose parts answer one another."""
    told = blend(*_balloons(), steps=3)
    return kit.figure(drawing(*_talk(told, (0, 4, 8), ("psst", 54, 141, 13), ("Mind the gap", 195, 102, 14), ("STAND CLEAR", 357, 54, 16)), of=(0, 0, 440, 210), height=210),
                      label="By way of a third", code="blend(whisper, said, shout, steps=3)",
                      caption="The second is met exactly. A tail goes to a tail and a corner to a corner, so whatever lies between is a balloon too.")


def unanswered() -> Element:
    """A balloon and a burst, which have no parts that answer one another."""
    _, said, _ = _balloons()
    said = said._replace(outline=placed(said.outline, -116, -22))
    burst = placed(shapes.star(14, inner_radius=0.7).transformed((86, 0, 0, 72, 0, 0)), 344, 100)
    told = [key._replace(color=RED) if 0 < at < 6 else key for at, key in enumerate(blend(said, Key(burst, INK), steps=5))]
    return kit.figure(drawing(*_talk(told, (0, 6), ("Mind the gap", 79, 80, 14), ("STAND CLEAR", 344, 100, 16)), of=(0, 0, 440, 210), height=210),
                      label=wrong("Nothing that answers"), code="blend(said, burst, steps=5)",
                      caption="Fourteen points have nothing to come from. Each place still goes straight to its own, and what lies between is neither of them.")


def sunset() -> Element:
    """The evening on a hotel's label, from its edge to the sun: as many steps as its two colours need, and nine."""
    wide, high, line = 300, 168, 118
    edge = _label(wide, high, 38, 0, 0)
    night, sun = Key(edge, "#1b2a4a"), Key(Path.circle(196, 104, 20), "#ffd98a")
    many = steps_between(night, sun)
    water = paths.intersect(edge, Path.rect(0, line, wide, high))
    glints = Path.lines([(196 - reach, line + 5 + 6.5 * at, 196 + reach, line + 5 + 6.5 * at) for at, reach in enumerate((22, 13, 24, 9, 17, 11))])

    def one(steps: int, x: float) -> list:
        layers = [*blend(night, sun, steps=steps), Key(water, "#14213a"), Key(glints, "#ffd98a", 2), Key(_label(wide - 14, high - 14, 34, 7, 7), STRAW, 1.75)]
        return [*run([key._replace(outline=placed(key.outline, x, 12)) for key in layers]),
                label("HOTEL MERIDIAN", x + wide / 2, 12 + 33, font_size=21, font_weight=700, font_family=SERIF, color=CREAM),
                label(f"{steps}", x + 34, 12 + 106, font_size=13, font_weight=700, color=CREAM)]
    return kit.figure(drawing(*one(many, 18), *one(9, 342), of=(0, 0, 660, 192), height=192), label="As many as its colours need", code=f"steps_between(night, sun) == {many}",
                      caption=f"With {many} no two neighbours differ by more than one level of any channel. With nine each has an edge.")


def _wave(x0, y0, x1, y1, swing, times) -> Path:
    """An open line from one point to another that swings about the straight way there."""
    return shapes.parametric(lambda share: (lerp(x0, x1, share), lerp(y0, y1, share) + swing * sin(tau * times * share)), end=1, samples=96)


def underprint() -> Element:
    """The ground under the words of a ticket: two open lines, and what lies between them."""
    wide, high, thick, unit = 300, 164, 2, 4.6
    ticket = Ticket()
    card = ticket(wide / unit, high / unit).transformed((unit, 0, 0, unit, 0, 0))
    tear = Path.lines(ticket.cuts(wide / unit, high / unit)).transformed((unit, 0, 0, unit, 0, 0))
    first, last = _wave(-4, -16, wide + 4, -8, 13, 3), _wave(-4, high + 24, wide + 4, high + 20, 17, 2)
    apart = max(low[1] - high_[1] for high_, low in zip(sampled(first), sampled(last)))
    many, few = 120, 20
    field = Path.rect(-11, -60, wide + 22, high + 120)

    def one(steps: int, x: float) -> list:
        lines_ = blend(Key(first, "#d9e2cf", thick), Key(last, "#7fa08a", thick), steps=steps)
        return [*filled(placed(card, x, 14), CARD), *run([key._replace(outline=placed(key.outline, x, 14)) for key in lines_]),
                *filled(placed(paths.subtract(field, card), x, 14), CELL), *lined(placed(card, x, 14), PRINT, 1.25), *lined(placed(tear, x, 14), PRINT, 1.5),
                label("Orme Quay", x + 104, 14 + 76, font_size=30, font_weight=700, font_family=SERIF, color=PRINT),
                label(f"{steps}", x + wide - 38, 14 + 76, font_size=20, font_weight=700, color=PRINT)]
    return kit.figure(drawing(*one(many, 18), *one(few, 342), of=(0, 0, 660, 192), height=192), label="Two open lines, and the ground of a ticket", code=f"blend(wave, wave, steps={many})",
                      caption=f"A line is {thick} units wide. With {many} between, two are {apart / (many + 1):.1f} apart at the most and close up to a tone. With {few} they are {apart / (few + 1):.0f} apart, and each is seen.")


def strung() -> Element:
    """The eight tags on their string, upright as they hang and turned with it."""
    cord = shapes.curve([(2, 60), (60, 122), (130, 136), (200, 98), (270, 62), (350, 66), (438, 104)])
    tag, scale = Tag(), 0.6
    sizes = [lerp(np.array(FIRST), np.array(LAST), at / (BETWEEN + 1)) for at in range(BETWEEN + 2)]
    hung = [placed(tag(*size), size[1] / 2 * scale, -tag.stands * scale, pi / 2, scale) for size in sizes]       # by its eyelet, which is at 0, 0

    def one(name: str, turned) -> Element:
        places = arrange.along(cord, len(sizes) + 2, offset_rotate=turned)[1:-1]
        lines_ = []
        for at, (outline, size, place) in reversed([*enumerate(zip(hung, sizes, places))]):
            worn = outline.transformed(place.transform)
            lines_ += [*filled(worn, CARD), *lined(worn, INK, 1.5),
                       label(f"{at + 1}", *place.transform.apply(0, (size[0] - tag.stands - 13) * scale), font_size=11, font_weight=700, color=INK)]
        return kit.figure(drawing(*lines_, *lined(cord, "#6b5230", 2.5), of=(0, -16, 440, 300), height=300), label=name,
                          code=f"arrange.along(cord, {len(sizes) + 2}, offset_rotate={turned!r})",
                          caption="No. 1 to No. 8, as far apart along the string as each other. " + ("They hang, as they do in a shop." if turned == 0 else "They stand square to it wherever it goes."))
    return kit.comparison(one("Upright on the page", 0), one("Turned with the string", "auto"), whole())


def whole() -> Element:
    """A stamp and a wider one, and what lies between their places."""
    stamp = Stamp(14)
    few, many = placed(stamp(20, 24), -10, -12), placed(stamp(26, 30), -13, -15)
    torn = blend(Key(few, INK, 1.5), Key(many, INK, 1.5), steps=3)
    return kit.figure(drawing(*filled(many, CARD), *(line for key in torn[1:-1] for line in lined(key.outline, RED, 1)),
                           *lined(few, INK, 1.75), *lined(many, INK, 1.75), of=(-18.5, -17, 37, 34), height=300),
                   label=wrong("A count has nothing between"), code="blend(stamp, stamp, steps=3)",
                   caption=f"{stamp.teeth(20, 24)[0]} teeth and {stamp.teeth(26, 30)[0]}. Half way there are {(stamp.teeth(20, 24)[0] + stamp.teeth(26, 30)[0]) / 2:g}, and no place of either outline knows of them.")
