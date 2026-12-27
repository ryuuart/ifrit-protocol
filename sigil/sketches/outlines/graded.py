"""What lies between two outlines: as sizes are graded, from one to another in steps, each step an outline of its own.

The library has no word for it, so it is done here two ways. An outline that has a rule is asked again for each size between. One that
has none is read at as many places as another, and each place goes straight to its own.
"""

from itertools import pairwise
from math import ceil, log2, sin, tau
from typing import NamedTuple

import numpy as np

from outlines.drawn import CARD, INK, RED, ROSE, drawing, filled, lined, placed, wrong
from outlines.things import Balloon, Stamp, Tag
from sigil import Path, arrange, color, kit, paths, shapes
from sigil.elements import Element
from sigil.motion import lerp
from sigil.plot import label, path

PLACES = 128                                    # that an outline is read at
SPACING = 30                                    # between two marks along the cord, in units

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


def blend(*keys: Key, steps: int, smooth: bool = False) -> list[Key]:
    """The keys and `steps` more between each and the next, in straight lines or, when `smooth`, in curves. The keys stay as they were given."""
    run = [keys[0]]
    for start, end in pairwise(keys):
        closed = start.outline.is_closed()
        before, after = sampled(start.outline), sampled(end.outline)
        if closed:
            after = aligned(after, before)
        for amount in np.linspace(0, 1, steps + 2)[1:-1]:
            points = lerp(before, after, amount)
            run.append(Key(shapes.curve(points, closed=closed) if smooth else Path.polygon(points, closed), color.mix(start.color, end.color, amount),
                           start.width and lerp(start.width, end.width, amount)))
        run.append(end)
    return run


def steps_between(start: Key, end: Key) -> int:
    """As many steps as leave no two neighbours further apart than one level of a channel."""
    return ceil(254 * max(abs(one - other) for one, other in zip(color.rgba(start.color), color.rgba(end.color))))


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


def _wave(x0, y0, x1, y1, swing, times) -> Path:
    """An open line from one point to another that swings about the straight way there."""
    return shapes.parametric(lambda share: (lerp(x0, x1, share), lerp(y0, y1, share) + swing * sin(tau * times * share)), end=1, samples=96)


def counted() -> Element:
    """How many steps, and what decides it."""
    wide, high = 660, 150
    seal = shapes.star(5, inner_radius=30 / 70, radius=62, x=76, y=high / 2)
    to_round = blend(Key(seal, RED), Key(shapes.circle(radius=56, x=wide - 74, y=high / 2), INK), steps=8)

    whisper = placed(Balloon(to=(18, 92), root=16, corner=30)(150, 66), 14, 32)
    said = placed(Balloon(to=(18, 96), root=20, corner=16)(150, 66), 254, 14)
    burst = shapes.star(14, inner_radius=0.7, radius=1)
    shout = placed(burst.transformed((84, 0, 0, 62, 0, 0)), wide - 100, high / 2)
    told = blend(Key(whisper, "#8fa3a9"), Key(said, "#2f5c67"), Key(shout, RED), steps=5)
    words = [label(name, x, y, font_size=13, font_weight=700, color="#ffffff") for name, x, y in (("psst", 89, 65), ("Mind the gap", 329, 47), ("STAND CLEAR", wide - 100, high / 2))]
    return kit.comparison(
        kit.figure(drawing(*run(to_round), of=(0, 0, wide, high), height=high), label="A count that somebody chose", code="blend(star, circle, steps=8)",
                   caption="Each begins at the place where the two lie nearest, or the star would turn as it goes."),
        kit.figure(drawing(*(line for key in told for line in lined(key.outline, key.color, 1.25)), *run([told[0], told[6], told[-1]]), *words, of=(0, 0, wide, high), height=high), label="By way of a third", code="blend(whisper, said, shout, steps=5)",
                   caption="Two runs that share an outline. It is met exactly: the ends and the third are as they were given."))


def lines() -> Element:
    """Steps that change the width of a line, that a colour decides, and that make one band of two lines."""
    middle = 105
    seal = blend(Key(shapes.star(12, inner_radius=0.84, radius=98), INK, 3.2), Key(shapes.circle(radius=14), RED, 0.5), steps=14, smooth=True)
    night = Key(shapes.superellipse(log2(3.2), radius=92, x=108, y=middle), "#1b2a4a")
    sun = Key(shapes.circle(radius=14, x=124, y=92), "#ffd98a")
    many = steps_between(night, sun)
    glow = blend(night, sun, steps=many, smooth=True)
    few = [key._replace(outline=placed(key.outline, 212)) for key in blend(night, sun, steps=9, smooth=True)]
    ribbon = blend(Key(_wave(16, 46, 424, 62, 26, 3), INK, 2), Key(_wave(16, 158, 424, 166, 34, 2), RED, 2), steps=42)
    return kit.comparison(
        kit.figure(drawing(*run(seal), of=(-220, -105, 440, 210), height=210), label="The width of a line", code="Key(seal, ink, width=3.2), Key(hub, red, width=0.5)",
                   caption="Fourteen between. The line goes from 3.2 units to 0.5 as the outline goes from twelve points to none."),
        kit.figure(drawing(*run(glow), *run(few), of=(-6, 0, 440, 210), height=210), label="As many as its colours need", code=f"steps_between(night, sun) == {many}",
                   caption=f"Left, {many}: no two neighbours differ by more than one level. Right, nine, and each has an edge."),
        kit.figure(drawing(*run(ribbon), of=(0, 0, 440, 210), height=210), label="Two open lines, and a ribbon", code="blend(wave, wave, steps=42)",
                   caption="Each is read from its beginning. Under about twenty steps the band comes apart into lines."))


def whole() -> Element:
    """A stamp and a wider one, and what lies between their places."""
    stamp = Stamp(14)
    few, many = placed(stamp(20, 24), -10, -12), placed(stamp(26, 30), -13, -15)
    torn = blend(Key(few, INK, 1.5), Key(many, INK, 1.5), steps=3)
    return kit.figure(drawing(*filled(many, CARD), *(line for key in torn[1:-1] for line in lined(key.outline, RED, 1)),
                           *lined(few, INK, 1.75), *lined(many, INK, 1.75), of=(-18.5, -17, 37, 34), height=300),
                   label=wrong("A count has nothing between"), code="blend(stamp, stamp, steps=3)",
                   caption=f"{stamp.teeth(20, 24)[0]} teeth and {stamp.teeth(26, 30)[0]}. Half way there are {(stamp.teeth(20, 24)[0] + stamp.teeth(26, 30)[0]) / 2:g}, and no place of either outline knows of them.")


def strung() -> Element:
    """A run laid along a cord."""
    cord = shapes.spiral(2.2, start=0, radius=130)
    count = int(cord.length() // SPACING) + 1
    marks = blend(Key(shapes.star(3, inner_radius=16 / 34, radius=27), RED), Key(shapes.star(7, inner_radius=12 / 30, radius=23), INK), steps=count - 2)

    def one(name: str, turned) -> Element:
        threaded = [mark._replace(outline=mark.outline.transformed(place.transform)) for mark, place in zip(marks, arrange.along(cord, count, offset_rotate=turned))]
        edged = [line for mark in threaded for line in (path(mark.outline, fill=mark.color, stroke=CARD, stroke_width=1),)]
        return kit.figure(drawing(*lined(cord, ROSE, 1), *edged, of=(-165, -150, 330, 300), height=300), label=name,
                          code=f"arrange.along(cord, {count}, offset_rotate={turned!r})",
                          caption="Three points become seven, as far apart along the cord as each other. " + ("Every one stands upright." if turned == 0 else "Every one is turned as the cord is."))
    return kit.comparison(one("Upright on the page", 0), one("Turned with the cord", "auto -90deg"), whole())
