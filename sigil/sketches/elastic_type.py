"""Rubber type: animate.css's rubberBand and jello, run letter by letter and on the whole word.

Each word is a latex face over a slab of itself and a pool of shadow, on
the outline it has at rest. On the left every letter deforms on its own
beat; on the right the word deforms as one body, as a browser runs the
class. A letter warms as a table pulls it wide and cools as it pulls it
tall, in the colours the tables are plotted in below, where a ring stands
at the moment of the word on the right.

EDIT THESE FIRST
  RUBBER_BAND, JELLO — the published keyframes, crossed one to the next with CSS's ease.
  EACH — seconds from one letter's start to the next one's.
  ANSWER — when in the loop jello starts.
  BLUSH — how far a letter under full strain goes toward its colour, 0 to 1.
"""

from math import atan, radians, tan
from typing import Callable, NamedTuple

from sigil import Gradient, color, fills, glyphs, motion, sketch, text as typeset
from sigil.elements import Element, Tree, box, canvas, linear, radial, row, span, text
from sigil.plot import axis, dots, line, plot, rules

# When, then how wide, how tall and how many degrees leant both ways.
RUBBER_BAND = [(0, (1, 1, 0)), (0.3, (1.25, 0.75, 0)), (0.4, (0.75, 1.25, 0)), (0.5, (1.15, 0.85, 0)),
               (0.65, (0.95, 1.05, 0)), (0.75, (1.05, 0.95, 0)), (1, (1, 1, 0))]
JELLO = [(0, (1, 1, 0)), (0.111, (1, 1, 0)), *((0.111 * step, (1, 1, -12.5 * (-0.5) ** (step - 2)))
                                              for step in range(2, 9)), (1, (1, 1, 0))]
EACH, ANSWER, LOOP, BLUSH = 0.062, 0.3, 3.4, 0.8

WIDTH, HEIGHT, MARGIN, GAP = 1080, 620, 48, 48
COLUMN = (WIDTH - 2 * MARGIN - GAP) / 2
LANE_GAP, LANE_HEIGHT = 28, 112
LANE_WIDTH = (WIDTH - 2 * MARGIN - 2 * LANE_GAP) / 3

PAPER, LIFT, INK, LABEL, FAINT, REST = "#101014", "#191922", "#f6f2e9", "#848b99", "#2e3440", "#4a5262"
WARM, COOL = "#ff7a59", "#5ac8f5"
FACE = [(0, "#fffbf3"), (0.55, "#f3eadb"), (1, "#d9c8ae")]
SLAB = [(0, "#4a2c26"), (1, "#4a2c26")]
SPECIMEN = dict(family="Avenir Next, Futura, Helvetica Neue, sans-serif", weight=700)

GROUND = [
    radial(("#00000000", 0.5), "#00000080"),
    Gradient.radial(WIDTH / 2, 250, 560, [(0, (1, 0.86, 0.68, 0.075)), (1, (1, 0.86, 0.68, 0))]),
    linear(("#00000000", 0.15), (LIFT, 0.5), ("#00000000", 0.95)),
    fills.grain(PAPER, amount=0.0175),
]
FLOOR = radial("#000000cc", ("#0000004d", 0.55), "#00000000", size="closest-side")


def tint(wide: float, tall: float, lean: float) -> tuple[float, ...]:
    """What the letter's colour is multiplied by at a stop: white at rest, and mixed as light toward its colour."""
    strain = (wide - tall) / 0.5 + abs(lean) / 12.5
    toward = color.rgba(WARM if strain > 0 else COOL)[:3]

    def mixed(channel: float) -> float:
        light = channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
        light = 1 + (light - 1) * BLUSH * min(abs(strain), 1)
        return light * 12.92 if light <= 0.0031308 else 1.055 * light ** (1 / 2.4) - 0.055
    return tuple(map(mixed, toward))


def elastic(table: list) -> Callable:
    """The table as a function of time that answers the width, the height, the lean and the tint."""
    return motion.keyframes([(at, (*shape, *tint(*shape))) for at, shape in table], "ease")


RUBBER, SHEAR = elastic(RUBBER_BAND), elastic(JELLO)


# -- The words ---------------------------------------------------------

def bent(wide: float, tall: float, lean: float) -> glyphs.Move:
    """A glyph's move for a scale and CSS's ``skewX(lean) skewY(lean)``, whose product also widens."""
    slope = tan(radians(lean))
    more = 1 + slope * slope
    return glyphs.Move(scale=(wide * more, tall), skew=(atan(slope / more), radians(lean)))


def lettering(word: typeset.Layout, stops: list, poses: list, **declared) -> Element:
    """The word with each letter in its pose, painted down its height in ``stops`` times the pose's tint."""
    top = -word.lines[0].baseline  # A letter's paint is laid from its own place on the baseline, and deforms with it.

    def draw(graphics):
        for piece, (*shape, red, green, blue) in zip(glyphs.split(word), poses):
            paint = Gradient.linear(0, top, 0, top + word.height, [
                (at, color.blend(stop, (red, green, blue), "multiply")) for at, stop in stops])
            piece.draw(graphics, move=bent(*shape), paint=paint, transform_origin="baseline")
    return canvas(draw, width=word.width, height=word.height, **declared)


def keyline(word: typeset.Layout) -> Element:
    def draw(graphics):
        graphics.no_fill()
        graphics.stroke(REST)
        graphics.stroke_weight(1.1)
        graphics.path(word.outline())
    return canvas(draw, width=word.width, height=word.height)


def relief(word: typeset.Layout, poses: list, **moved) -> Element:
    """The word at rest as an outline, and over it the slab in its shadow and the face, ``moved`` as one."""
    over = dict(position="absolute", left=0, top=0, **moved)
    return box(
        keyline(word),
        box(lettering(word, SLAB, poses),
            box(position="absolute", left="-6%", top="70%", width="112%", height="36%", fill=FLOOR),
            translate_x=2.5, translate_y=4, **over),
        lettering(word, FACE, poses, **over),
        position="relative", width=COLUMN, align_items="start")


def effect(word: typeset.Layout, name: str, says: str, table: Callable, time: float) -> Element:
    count = len(word.text)
    wide, tall, lean, *shade = table(time)
    return box(
        text(span(name, family="SF Mono, Menlo, monospace", letter_spacing=0, ink=INK), says,
             size="0.75em", letter_spacing=2.4),
        row(relief(word, [table(time - motion.stagger(index, EACH)) for index in range(count)]),
            relief(word, [(1, 1, 0, *shade)] * count, scale_x=wide, scale_y=tall,
                   skew_x=f"{lean}deg", skew_y=f"{lean}deg"),
            gap=GAP),
        gap=6)


# -- The tables, plotted -----------------------------------------------

class Lane(NamedTuple):
    title: str
    table: list
    value: Callable[[float], float]
    color: str
    domain: tuple[float, float]
    readings: dict[float, str]
    start: float


FACTOR = dict(domain=(0.62, 1.38), readings={1.25: "1.25", 1: "1.00", 0.75: "0.75"}, start=0)
LANES = [
    Lane("rubberBand — scaleX 0.75 to 1.25", RUBBER_BAND, lambda at: RUBBER(at)[0], WARM, **FACTOR),
    Lane("rubberBand — scaleY 0.75 to 1.25", RUBBER_BAND, lambda at: RUBBER(at)[1], COOL, **FACTOR),
    Lane("jello — skewX = skewY ±12.5°, halving", JELLO, lambda at: SHEAR(at)[2], WARM, (-17, 17),
         {12.5: "+12.5°", 0: "0°", -12.5: "−12.5°"}, ANSWER),
]


def chart(lane: Lane) -> list[Element]:
    """The curve with the published stops on it, and the values it is ruled at."""
    stops = [at for at, _ in lane.table]
    low, high = lane.domain
    top, rest, bottom = lane.readings
    return [
        plot(rules(x=stops[1:-1], stroke=FAINT, stroke_dasharray=(2, 3)),
             rules(y=(top, bottom), stroke=FAINT),
             rules(y=rest, stroke=REST),
             line(lane.value, stroke=lane.color, stroke_width=1.6),
             dots([(at, lane.value(at)) for at in stops], radius=2.6, fill=lane.color),
             axis("x", at=low, ticks=stops[1:-1], tick_format=lambda at: f"{at * 100:g}%", tick_size=0,
                  tick_padding=5, line=False, ink=LABEL),
             x=(0, 1), y=lane.domain, position="absolute", inset=0, size=9, letter_spacing=0.3),
        # A number is knocked out of the hairline it names.
        *(text(reading, position="absolute", right=6, top=LANE_HEIGHT * (high - value) / (high - low),
               translate_y="-50%", padding=(0, 4), fill=PAPER, size=9.5, letter_spacing=0.4)
          for value, reading in lane.readings.items()),
    ]


CHARTS = [chart(lane) for lane in LANES]


def panel(lane: Lane, drawn: list[Element], time: float) -> Element:
    at = motion.clamp(time - lane.start)
    playhead = plot(rules(x=at, stroke=color.with_alpha(lane.color, 0.35)),
                    dots([(at, lane.value(at))], radius=4.5, fill=PAPER, stroke=lane.color),
                    x=(0, 1), y=lane.domain, position="absolute", inset=0)
    return box(box(box(drawn, position="relative", height=LANE_HEIGHT, stroke=FAINT), playhead, position="relative"),
               text(lane.title, size=11, letter_spacing=0.8, margin_top=21), width=LANE_WIDTH)


@sketch(size=(WIDTH, HEIGHT), capture_at=0.52)
class ElasticType:
    def setup(self):
        self.tree = Tree(WIDTH, HEIGHT, padding=(40, MARGIN), gap=18, fill=GROUND, ink=LABEL, size=11.5, weight=500,
                         letter_spacing=0.2, family=".SF NS, SF Pro Text, Helvetica Neue, system-ui")
        self.rubber_band, self.jello = (typeset.layout(word, size=60, letter_spacing=3, **SPECIMEN)
                                        for word in ("RUBBERBAND", "JELLO"))

    def draw(self):
        time = self.context.clock.time % LOOP
        self.tree.render([
            box(text("Elastic type", size=28, letter_spacing=0.4, ink=INK, **SPECIMEN),
                text("Animate.css · rubberBand, then jello", size=12, letter_spacing=0.3), gap=5),
            box(height=1, fill=FAINT),
            row(text(f"Per letter · each glyph on its own beat, {EACH * 1000:.0f} ms apart", width=COLUMN),
                text("One body · the class on the element, as a browser runs it", width=COLUMN),
                gap=GAP, size=13, ink=INK),
            effect(self.rubber_band, "rubberBand", " · SEVEN STOPS ON TWO SCALE AXES", RUBBER, time),
            effect(self.jello, "jello", " · ANSWERS THE FIRST SQUASH · A HALVING SHEAR ON BOTH AXES", SHEAR,
                   time - ANSWER),
            box(flex_grow=1),
            row((panel(lane, drawn, time) for lane, drawn in zip(LANES, CHARTS)), gap=LANE_GAP),
            text("The keyline is each word at rest. A letter warms as a table pulls it wide and cools as it pulls it "
                 "tall, in the colours its traces are drawn in; every segment is crossed with CSS ease.",
                 size="0.875em"),
        ])
        return self.tree
