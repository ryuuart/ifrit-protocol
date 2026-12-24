"""One number reshaped, shaken and sent along a path: a value that moves, read three ways.

The first row graphs six functions of a number that runs from 0 to 1, or of
the seconds: as it is, there and back, eased past its end, in steps, three
times over, and as noise between two red rails. The second draws the line
that two noises walk as an x and a y. With one seed they are the same noise,
and the point can only slide along a diagonal; with two it wanders the plane.
The third sends five marks round a path by the same number. The page is
described once, and ``update`` writes the time.

EDIT THESE FIRST
  SEEDS: the seed of x and of y. Make them equal and the teal line falls onto the diagonal.
  AMOUNT, FREQUENCY: how far a shake reaches, in units, and how many times a second it sets out for a new place.
  PERIOD: the seconds one lap takes.
  STAGES: a name and a function of the lap for each graph, captioned by its own words.
  LAPS, TURNS: how often the fourth mark goes round, and how often the third turns over, in one lap.
  OVERRUN: the shares of the open path the last mark is sent from and to; it waits at an end for what lies past it.
"""

import numpy as np

from sigil import kit, motion, shapes, sketch
from sigil.elements import Stroke, box, rule, text
from sigil.motion import ease, ping_pong
from sigil.plot import line, plot, rules
from sigil.signals import computed, signal

SEEDS = (1, 2)
AMOUNT = 60
FREQUENCY = 3
WINDOW = 2  # seconds of the shake that are drawn
PERIOD = 6
LAPS, TURNS = 2, 2
OVERRUN = -0.3, 1.3  # from before the open path begins to past its end
STAGES = {
    "INPUT": lambda phase: phase,
    "ENVELOPE": lambda phase: ping_pong(phase, 1),
    "CURVE": lambda phase: ease("back-out")(phase),
    "STEPS": lambda phase: round(7 * phase) / 7,
    "REPEAT": lambda phase: 3 * phase % 1,
}

TRACK, MARK, CHIP = 156, 22, 26
ARROW = shapes.arrow(width=0.36, head_width=1, head_length=0.46)
ARC = shapes.sector(start="140deg", end="400deg", inner_radius=1)  # open at the foot, clockwise from its left end

PALETTE = kit.PALETTE
RAIL, AMBER, TEAL, BLUE = "rgb(217 77 92 / 75%)", "#ffb847", "#5cd1b8", "#52759e"
TRACE = dict(stroke=PALETTE.figure, stroke_width=1.4, samples=600)
STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family="SF Pro Text, system-ui"),
    rule(".header.ruled", gap=8, margin=(1, 0, 12)),
    rule(".footer", line_height=1.1),
    rule(".title", letter_spacing=-0.4),
    rule(".content", gap=24),
    rule(".section", gap=24),
    rule(".figure", gap=7),
    rule(".hairline", display="none"),
    rule(".well", position="relative", border_width=0, outline=(1, "solid", "#333d52"), outline_offset=-1),
    rule(".beside", margin_top=21, gap=9),
    rule(".readings", gap=1, background=PALETTE.rule),
    rule(".reading", height=23, background=PALETTE.background),
    rule(".output", font_family="SF Pro Text, system-ui", letter_spacing=0.4),
    rule(".course", width=TRACK, height=TRACK, align_self="center", margin=(14, 0), position="relative",
         stroke=Stroke(BLUE, 1.4)),
    rule(".mark", position="absolute", width=MARK, height=MARK, background=AMBER),
    rule(".chip", position="absolute", top=96, width=CHIP, height=CHIP, border_radius=5),
]


def shake(time, seed, octaves=1):
    return motion.noise(time, -AMOUNT, AMOUNT, frequency=FREQUENCY, seed=seed, num_octaves=octaves)


def graph(*layers, **declared):
    return kit.well(plot(*layers, flex_grow=1, **declared), height=128, align_items="stretch")


def stage(name, shape):
    """One function of the lap from 0 to 1, with room over and under for one that goes past its ends."""
    shown = graph(rules(y=(0, 1), stroke=PALETTE.rule), line(shape, **TRACE),
                  x=(0, 1), y=(-0.15, 1.15), padding=6)
    return kit.figure(shown, label=name, code=kit.source(shape))


def noise():
    shown = graph(rules(y=(-AMOUNT, AMOUNT), stroke=RAIL), rules(y=0, stroke=PALETTE.rule),
                  line(lambda time: shake(time, SEEDS[0], octaves=3), **TRACE),
                  x=(0, WINDOW), y=(-AMOUNT, AMOUNT), padding=6)
    return kit.figure(shown, label="NOISE", code=f"3 octaves · rails ±{AMOUNT}")


def locus(name, seeds, color):
    """The line a point walks when each of its coordinates is a shake of its own seed."""
    times = np.linspace(0, WINDOW, 901)
    walked = np.column_stack([shake(times, seed) for seed in seeds])
    room = (-1.15 * AMOUNT, 1.15 * AMOUNT)
    rails = (-AMOUNT, AMOUNT)
    shown = plot(rules(x=rails, y=rails, stroke=RAIL), line(walked, stroke=color, stroke_width=1.3),
                 x=room, y=room, flex_grow=1)
    return kit.figure(kit.well(shown, height=220), label=name, code="x: seed {} / y: seed {}".format(*seeds))


def chip(time, seeds, color, left):
    x, y = (computed(lambda seed=seed: shake(time(), seed)) for seed in seeds)
    return box(classes="chip", left=left, background=color, translate_x=x, translate_y=y)


def track(name, distance, *, rotate="auto", code=None, curve=shapes.circle(), mark=ARROW, **declared):
    """A mark on a curve, the curve drawn as the outline of the box the mark stands in, captioned by how it turns."""
    outline = shapes.inscribed(curve)
    return kit.figure(
        box(box(classes="mark", border_shape=mark, offset_path=outline(TRACK, TRACK), offset_distance=distance,
                offset_rotate=rotate, **declared),
            classes="course", border_shape=outline),
        label=name, code=code or f"offset_rotate={rotate!r}")


@sketch(size=(1280, 1030), capture_at=6)
class BoundLane:
    def setup(self):
        self.time = time = signal(0.0)
        phase = computed(lambda: time() / PERIOD % 1)

        def along(start, end):
            return computed(lambda: f"{motion.lerp(start, end, phase()):.4%}")

        shared = SEEDS[:1] * 2
        return kit.stage(
            kit.section("01 / RESHAPE A NORMALIZED INPUT", kit.comparison(
                (stage(name, shape) for name, shape in STAGES.items()), noise(), gap=12)),
            kit.section("02 / BUILD A TWO-AXIS SHAKE", kit.comparison(
                locus("SHARED SEED", shared, AMBER),
                locus("INDEPENDENT SEEDS", SEEDS, TEAL),
                kit.figure(kit.well(chip(time, shared, AMBER, 81), chip(time, SEEDS, TEAL, 167), height=220),
                           label="THE SAME LANES, LIVE", code="amber: shared / teal: split"),
                kit.figure(
                    box(text("Equal seeds make x = y, so the point can only slide along a diagonal. Independent seeds "
                             "let it explore the plane.", classes="caption"),
                        kit.output({"Amplitude": f"±{AMOUNT} px", "Frequency": f"{FREQUENCY} Hz",
                                    "Plotted window": f"{WINDOW} seconds"}),
                        text("The red rails bound the displacement. Noise is added in the property's own units; "
                             "clamp it last.", classes="caption"),
                        classes="beside"),
                    label="WHY TWO SEEDS?"),
                gap=24)),
            kit.section("03 / FOLLOW A PATH · ONE PHASE, FIVE READINGS", kit.comparison(
                track("POSITION ONLY", along(0, 1), rotate=0, mark=shapes.circle(), width=18, height=18),
                track("FOLLOW THE TANGENT", along(0, 1)),
                track("ADD A SPIN", along(0, 1), code=f"'auto {TURNS}turn' ADDS to it",
                      rotate=computed(lambda: f"auto {TURNS * phase():.4f}turn")),
                track("TWO LAPS", along(0, LAPS), code=f"0% to {LAPS:.0%} wraps"),
                track("OPEN PATH", along(*OVERRUN), code="{:.0%} to {:.0%} clamps".format(*OVERRUN), curve=ARC),
                gap=15)),
            title="One lane, from signal to movement",
            subtitle="Read a value, reshape it, then give it a place to go · the same binding vocabulary in three "
                     "settings",
            footer="Each stage is a function, so one can feed the next: normalise → envelope → curve → steps → "
                   "range → repeat → noise → clamp. A path controls position while a mark is on it.",
            ruled=True, stylesheet=STYLESHEET,
        )

    def update(self):
        self.time.set(self.context.clock.time)
