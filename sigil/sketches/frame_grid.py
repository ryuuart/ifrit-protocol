"""Where a coordinate lands: angles read in polar frames, and places on an arc, in cells and on a lattice.

A frame is a centre, the radius that counts as 1, where zero points and
which way the angles increase. The first two panels read 0° and 126° in
two of them, and the third reads 126° in frames made from the first by
another radius, zero or centre. Under those, seven places are dealt over
an arc with one at each end and again with the last a step short; a block
takes in the gaps between its cells; and one curve is mapped from its own
units to pixels, smoothly and to the nearest step of a lattice. Nothing
moves.

EDIT THESE FIRST
  READINGS — the two angles read in the first two frames.
  RADIUS — the radius that counts as 1, in pixels, which the first three panels are drawn by.
  UNIT, SNAP — how many pixels a unit of the curve is, and the step of the lattice.
"""

from dataclasses import dataclass, replace
from math import radians, sin, tau

from sigil import kit, sketch
from sigil.arrange import Placement, cells, on_ring, ring
from sigil.elements import Tree, rule
from sigil.geometry import Transform

WIDTH, HEIGHT = 328, 232  # each well's size
MIDDLE = WIDTH / 2, HEIGHT / 2
RADIUS = 86
UNIT, SNAP = 7, 7

FAINT, LIGHT, WARM, COOL = "#474a57", "#e0d1a8", "#f59e4d", "#70b8f5"
READINGS = [(0, LIGHT), (126, WARM)]

NORTH, EAST = -90, 0
CLOCKWISE, COUNTERCLOCKWISE = 1, -1

STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family="system-ui", font_variation_settings="'opsz' 17"),
    rule(".header", gap=8),
    rule(".title", font_variation_settings="'opsz' 20"),
    rule(".content", gap=21),
    rule(".section", gap=11),
    rule(".comparison", gap=18),
    rule(".figure", gap=7),
    rule(".well", height=HEIGHT),
]


# Coordinate frames.


@dataclass(frozen=True)
class Frame:
    """Polar coordinates with their own zero and their own sense, the radius 1 being ``radius`` pixels."""

    x: float
    y: float
    radius: float
    zero: float = NORTH
    sense: int = CLOCKWISE

    def at(self, degrees: float, share: float) -> Placement:
        """The place at an angle and a share of the radius, facing outwards."""
        return on_ring(self.x, self.y, share * self.radius, f"{self.zero + self.sense * degrees}deg",
                       offset_rotate="auto -90deg")


FRAME = Frame(*MIDDLE, RADIUS)


def outline(pen, color, weight):
    """What is drawn next is a line of one colour and width, with nothing filled."""
    pen.no_fill()
    pen.stroke(color)
    pen.stroke_width(weight)
    pen.stroke_linecap("round")


def disc(pen, color, place, diameter):
    pen.no_stroke()
    pen.fill(color)
    pen.circle(place.x, place.y, diameter)


def dial(pen, frame):
    """The circle of radius 1 and a hub, which a reading is read against."""
    disc(pen, FAINT, frame, 4)
    outline(pen, FAINT, 1)
    pen.circle(frame.x, frame.y, 2 * frame.radius)


def reading(pen, frame, degrees, color):
    """A spoke to a disc at an angle, and past it a dash pointing outwards."""
    place, rim = frame.at(degrees, 0.78), frame.at(degrees, 0.9)
    outline(pen, color, 1.3)
    pen.line(frame.x, frame.y, place.x, place.y)
    pen.line(rim.x, rim.y, *rim.transform.apply(20, 0))
    disc(pen, color, place, 8)


def readings(frame):
    def draw(pen):
        dial(pen, frame)
        for degrees in range(0, 360, 30):
            inner, outer = frame.at(degrees, 0.9), frame.at(degrees, 1)
            pen.line(inner.x, inner.y, outer.x, outer.y)
        for degrees, color in READINGS:
            reading(pen, frame, degrees, color)
    return draw


def nested(pen):
    inner = replace(FRAME, radius=0.62 * RADIUS)
    center = FRAME.at(30, 0.66)
    satellite = replace(FRAME, x=center.x, y=center.y, radius=0.3 * RADIUS)
    for frame in (FRAME, inner, satellite):
        dial(pen, frame)
    reading(pen, inner, 126, LIGHT)
    reading(pen, replace(FRAME, zero=NORTH + 15), 126, WARM)
    reading(pen, satellite, 126, COOL)


# Arrangements.


def runs(pen):
    arc = {"start": "-135deg", "stop": "135deg"}
    for radius, places, color in (
        (94, ring(*MIDDLE, 94, 7, **arc), WARM),
        (56, ring(*MIDDLE, 56, 8, **arc)[:-1], COOL),
    ):
        outline(pen, FAINT, 1)
        pen.arc(*MIDDLE, 2 * radius, 2 * radius, radians(-135), radians(135))
        for place in places:
            disc(pen, color, place, 10)


def spans(pen):
    grid = cells(20, 20, WIDTH - 40, HEIGHT - 40, columns=4, rows=3, gap=10)
    outline(pen, FAINT, 1)
    for each in grid:
        pen.rect(*each)
    outline(pen, WARM, 1.8)
    pen.rect(*grid[5].union(grid[10]))


def curves(pen):
    to_pixels = Transform.translate(30, 26) @ Transform.scale(UNIT)
    smooth = [to_pixels.apply(34 * step / 40, 9 - 6 * sin(tau * step / 40)) for step in range(41)]
    snapped = [(SNAP * round(x / SNAP), SNAP * round(y / SNAP) + 88) for x, y in smooth]
    for points, color in ((smooth, COOL), (snapped, WARM)):
        outline(pen, color, 1.8)
        pen.begin_shape()
        for point in points:
            pen.vertex(*point)
        pen.end_shape()


def cell(label, code, caption, draw):
    return kit.figure(kit.well(draw), label=label, code=code, caption=caption)


def sheet():
    return kit.stage(
        kit.section("01  CHOOSE A COORDINATE FRAME", kit.comparison(
            cell("NORTH / CLOCKWISE", "zero = North · sense = clockwise",
                 "Zero points north; angles increase clockwise. Both readings use 0° and 126°.",
                 readings(FRAME)),
            cell("EAST / COUNTERCLOCKWISE", "zero = East · sense = counterclockwise",
                 "The same readings with zero pointing east and angles increasing counterclockwise.",
                 readings(replace(FRAME, zero=EAST, sense=COUNTERCLOCKWISE))),
            cell("FRAMES WITHIN FRAMES", "replace(frame, radius=, zero=, x=, y=)",
                 "Scale, rotate and relocate a frame while retaining its angle convention.",
                 nested),
        ), note="Light: 0° · amber: 126°"),
        kit.section("02  PLACE IN THAT SPACE", kit.comparison(
            cell("OPEN OR CLOSED RUN", "ring · 7 stations over 270°",
                 f"Seven items over 270°. Open steps {270 / 6:.1f}° and lands on both ends; "
                 f"closed steps {270 / 7:.1f}° and stops short.",
                 runs),
            cell("MODULES AND SPANS", "cells / union",
                 "A two-by-two span includes the internal gutters of the four-by-three grid.",
                 spans),
            cell("CONTINUOUS OR SNAPPED", f"scale = {UNIT} · snap = 0 / {SNAP}",
                 f"Cool preserves the curve. Warm rounds positions to a {SNAP} px lattice.",
                 curves),
        ), note="Arrangement answers positions; it does not draw"),
        title="Where a coordinate lands",
        subtitle="Orientation belongs to the frame. Scale, gaps and snapping belong to the map from units to pixels.",
        footer="The same numeric input becomes a different position only when its coordinate convention changes.",
        ruled=True,
    )


@sketch(size=(1100, 940))
class FrameGrid:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)
        self.tree.render(sheet())

    def draw(self):
        return self.tree
