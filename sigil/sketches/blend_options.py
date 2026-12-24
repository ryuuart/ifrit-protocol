"""One outline turned into another in steps, each step a path of its own.

Two outlines are read at as many places each, the second begun where it
lies nearest the first, and every step stands some of the way between the
two, in shape, place, colour and the width of its line. The first band is
a stated count of steps, the second goes by way of a third outline, and the
third thins its line as it goes. The fourth has as many steps as its
colours need to run without a seam, beside two open waves whose steps make
a ribbon. The last pair is one run along a spiral, its marks upright and
then turned with it, their heads to the way they came. Nothing moves.

EDIT THESE FIRST
  the `steps` of a band — under about twenty the ribbon comes apart into lines.
  SAMPLES — how many places an outline is read at; at 20 the steps show their corners.
  SPACING — how close the marks may stand along the spiral.
"""

from itertools import pairwise
from math import ceil, log2, sin, tau
from typing import NamedTuple

import numpy as np

from sigil import Path, arrange, color, kit, shapes, sketch
from sigil.elements import row, rule, text
from sigil.motion import lerp

SAMPLES = 128
SPACING = 30

WIDTH, HEIGHT = 856, 150
MIDDLE, LAST = HEIGHT / 2, WIDTH - 80
SPINE_WIDTH, SPINE_HEIGHT = 551, 300

# The kit's plain look in the system's face, each band's words in a column at its left.
STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family="'SF Pro Text', system-ui"),
    rule(".stage", padding="40px 40px 18px"),
    rule(".header", padding_top=1, gap=8),
    rule(".header.ruled", margin_bottom=12),
    rule(".footer.ruled", padding_top=11),
    rule(".title", letter_spacing=-0.4, font_variation_settings="'opsz' 20"),
    rule(".content", gap=22),
    rule(".section", gap=11),
    rule(".comparison", gap=18),
    rule(".label", margin_bottom=-2),
    rule(".words", width=240, gap=12),
    rule(".well", background="#16161b", overflow="visible"),
]


# From one outline to another.


class Key(NamedTuple):
    """An outline and its colour, filled, or drawn as a line of a `width`."""

    outline: Path
    color: str | tuple[float, ...]
    width: float | None = None


def sampled(outline):
    """The points of an outline at equal distances along it."""
    distances = np.linspace(0, outline.length(), SAMPLES, endpoint=not outline.is_closed())
    return np.array([outline.point_at_length(distance)[:2] for distance in distances])


def aligned(points, others):
    """The points of a closed outline, begun and run round so that each lies nearest its own of the others."""
    ways = [np.roll(way, -first, axis=0) for way in (points, points[::-1]) for first in range(SAMPLES)]
    return min(ways, key=lambda way: ((way - others) ** 2).sum())


def blend(*keys, steps, smooth=False):
    """The keys and `steps` more between each and the next, in straight lines or, when `smooth`, in curves."""
    run = []
    for start, end in pairwise(keys):
        closed = start.outline.is_closed()
        before, after = sampled(start.outline), sampled(end.outline)
        if closed:
            after = aligned(after, before)
        for amount in np.linspace(0, 1, steps + 2)[1 if run else 0:]:
            points = lerp(before, after, amount)
            run.append(Key(shapes.curve(points, closed=closed) if smooth else Path.polygon(points, closed),
                           color.mix(start.color, end.color, amount),
                           start.width and lerp(start.width, end.width, amount)))
    return run


def steps_between(start, end):
    """As many steps as leave no two neighbours further apart than one level of a channel."""
    return ceil(254 * max(abs(one - other) for one, other in zip(color.rgba(start.color), color.rgba(end.color))))


def paint(graphics, key):
    graphics.no_fill()
    graphics.no_stroke()
    if key.width is None:
        graphics.fill(key.color)
    else:
        graphics.stroke(key.color)
        graphics.stroke_width(key.width)
    graphics.path(key.outline)


def shown(*runs):
    """A drawing of some runs, every step over the one before."""
    def draw(graphics):
        for run in runs:
            for key in run:
                paint(graphics, key)
    return draw


# The runs.

STAR_TO_CIRCLE = blend(
    Key(shapes.star(5, inner_radius=30 / 70, radius=62, x=80, y=MIDDLE), "#ff6b4d"),
    Key(shapes.circle(radius=56, x=LAST, y=MIDDLE), "#4d9eff"),
    steps=8)

WAYPOINT = blend(
    Key(shapes.star(4, inner_radius=28 / 70, radius=62, x=80, y=MIDDLE), "#ffd940"),
    Key(shapes.superellipse(log2(3.6), radius=54, x=WIDTH / 2, y=MIDDLE - 28), "#59ffa6"),
    Key(shapes.star(12, inner_radius=52 / 66, radius=58, x=LAST, y=MIDDLE), "#bf66ff"),
    steps=5, smooth=True)

THINNING = blend(
    Key(shapes.star(6, inner_radius=40 / 72, radius=62, x=80, y=MIDDLE), "#33e6ff", 6),
    Key(shapes.circle(radius=56, x=LAST, y=MIDDLE), "#ff59bf", 1),
    steps=14, smooth=True)

NIGHT = Key(shapes.superellipse(log2(3.2), radius=96, x=200, y=105), "#141a59")
LAMP = Key(shapes.circle(radius=16, x=222, y=87), "#fff28c")
GLOW = blend(NIGHT, LAMP, steps=steps_between(NIGHT, LAMP), smooth=True)


def wave(x0, y0, x1, y1, swing, times):
    """An open line from one point to another that swings about the straight way there."""
    def at(share):
        return lerp(x0, x1, share), lerp(y0, y1, share) + swing * sin(tau * times * share)
    return shapes.parametric(at, end=1, samples=96)


RIBBON = blend(
    Key(wave(470, 40, WIDTH - 40, 52, 24, 3), "#26d9ffe6", 2.5),
    Key(wave(450, 150, WIDTH - 60, 158, 38, 2), "#ff4dbfe6", 2.5),
    steps=42)

SPIRAL = shapes.spiral(2.2, start=0, radius=130, x=SPINE_WIDTH / 2, y=SPINE_HEIGHT / 2)
MARKS = int(SPIRAL.length() // SPACING) + 1


def beads(offset_rotate):
    """A star of three points becoming one of seven along the spiral, from its one end to the other."""
    marks = blend(Key(shapes.star(3, inner_radius=16 / 34, radius=30), "#ffe64df2"),
                  Key(shapes.star(7, inner_radius=12 / 30, radius=26), "#6680fff2"), steps=MARKS - 2, smooth=True)
    return [mark._replace(outline=mark.outline.transformed(place.transform.coefficients))
            for mark, place in zip(marks, arrange.along(SPIRAL, MARKS, offset_rotate=offset_rotate))]


# The sheet.


def band(label, code, caption, draw, height=HEIGHT):
    return row(kit.figure(text(code, classes="code", font_size=10.5), label=label, caption=caption, classes="words"),
               kit.well(draw, width=WIDTH, height=height), gap=24, align_items="flex-start")


def spine(label, code, caption, draw):
    return kit.figure(kit.well(draw, height=SPINE_HEIGHT), label=label, code=code, caption=caption)


@sketch(size=(1200, 1390), capture_at=0.05, tags=("Geometry/Paths",))
class BlendOptions:
    def setup(self):
        return kit.stage(
            band("01  CHOOSE A COUNT", "blend(star, circle, steps=8)",
                 "Eight intermediate outlines connect the star and circle. Their contours are aligned before "
                 "interpolation.", shown(STAR_TO_CIRCLE)),
            band("02  ADD A WAYPOINT", "blend(star, squircle, burst, steps=5, smooth=True)",
                 "A third key creates two spans. The middle shape bends the run while spacing stays regular.",
                 shown(WAYPOINT)),
            band("03  INTERPOLATE THE STROKE", "Key(star, cyan, width=6) · steps=14, smooth=True",
                 "The outline, stroke colour and width interpolate together: the run thins from 6 px to 1 px.",
                 shown(THINNING)),
            band("04  LET COLOUR PICK THE DENSITY", "steps_between(night, lamp) · and two open keys at steps=42",
                 "Left: colour difference chooses the number of steps. Right: 42 steps between open paths form a "
                 "ribbon.", shown(GLOW, RIBBON), height=210),
            kit.section("05  PUT THE RUN ON A SPINE", kit.comparison(
                spine("UPRIGHT TO THE PAGE", f"arrange.along(spiral, {MARKS}, offset_rotate=0)",
                      "Even distance along the spine; every mark remains upright.", shown(beads(0))),
                spine("FOLLOW THE TANGENT", 'the same run · offset_rotate="auto -90deg"',
                      "The same spine and spacing; each mark turns with the tangent.", shown(beads("auto -90deg"))),
            ), note=f"Same spiral · {SPACING} px spacing · one orientation change"),
            title="Between two outlines",
            subtitle="Every intermediate is a path: change its spacing, its keys, its style, or where it travels.",
            footer="The blend interpolates geometry. Its steps can be filled, stroked and composed like any "
                   "other path.",
            ruled=True, stylesheet=STYLESHEET,
        )
