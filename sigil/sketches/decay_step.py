"""Three seconds of a clock read five ways, each plotted as a function of time.

The upper row remaps time: held between steps, counted as whole steps,
and folded into a phase that wraps. The lower row compares two ways to
settle: a decay, which is given an age and never quite reaches nothing,
and a spring at three damping ratios, which carries its velocity past the
target or creeps up to it.

EDIT THESE FIRST
  TAU — the decay's time constant, seconds.
  RATE — how many times a second the held clock moves on.
  PERIOD — the phase's loop and the spring's period, seconds.
"""

from math import exp, floor, pi

from sigil import kit, motion, sketch
from sigil.elements import Tree
from sigil.plot import axis, line, plot, rules

SPAN = 3.0
TAU = 0.6
RATE = 4
PERIOD = 0.8

COLORS = kit.PALETTE
GRID, BLUE, CORAL = "#2b2e36", "#75b8eb", "#db755c"


def curve(shape, stroke=COLORS.figure):
    """One curve, sampled closely enough that a staircase reads as a staircase and not as a ramp with corners."""
    return line(shape, stroke=stroke, samples=420)


def settling(ratio):
    """A spring let go at rest toward 0.9, by its damping ratio: under 1 it rings, over 1 it never crosses."""
    pace = 2 * pi / PERIOD
    return lambda time: motion.spring(time, 0, 0.9, stiffness=pace ** 2, damping=2 * ratio * pace)


def reading(label, code, caption, *curves, divisions=1, ceiling=1, height=150):
    """Curves over the three seconds in a well, between its words, the field ruled into equal divisions."""
    return kit.figure(
        kit.well(plot(
            axis("x", ticks=(), stroke=COLORS.rule),
            rules(x=[SPAN * index / divisions for index in range(1, divisions)], stroke=GRID),
            *curves,
            x=(0, SPAN), y=(0, ceiling), flex_grow=1, min_height=0,
        ), height=height, padding=10),
        label=label, code=code, caption=caption,
    )


@sketch(size=(1100, 770), capture_at=0.05, tags=("Motion/Clocks",))
class DecayStep:
    def setup(self):
        self.tree = Tree(*self.context.size, sheet=kit.PLAIN_SHEET)
        self.sheet = kit.stage(
            kit.comparison(
                reading("HOLD THE TIME", "quantizeTime(t, 4 Hz) / 3",
                        "Seconds held between steps. Grey is the continuous clock.",
                        curve(lambda time: time / SPAN, COLORS.ash),
                        curve(lambda time: floor(time * RATE) / RATE / SPAN), divisions=12),
                reading("COUNT THE STEPS", "stepIndex(t, 4 Hz) / 12",
                        "The same boundaries, returned as an integer for a frame or cursor.",
                        curve(lambda time: floor(time * RATE) / (SPAN * RATE), BLUE), divisions=12),
                reading("REPEAT A PHASE", "phase(t, 0.8 s)",
                        "Wrap to zero every 0.8 seconds. The value remains in [0, 1).",
                        curve(lambda time: motion.loop(time, PERIOD))),
                gap=18,
            ),
            kit.comparison(
                reading("FORGET AN EVENT", "decay(age, τ = 0.6 s)",
                        "Each grid interval is one time constant: 36.8% remains after τ. No fixed end.",
                        curve(lambda age: exp(-age / TAU)), divisions=5, height=200),
                reading("CARRY THE VELOCITY", "spring · period 0.8 s · three damping ratios",
                        "Coral 0.25: ringing · gold 0.6: smaller overshoot · blue 1.2: no crossing",
                        curve(settling(0.25), CORAL), curve(settling(0.6)), curve(settling(1.2), BLUE),
                        ceiling=1.4, height=200),
                gap=24,
            ),
            title="Reading a clock, remembering a motion",
            subtitle="Three seconds across every plot · the top row remaps time; the lower row compares ways to settle",
            footer="Clock functions are sampled directly. Each spring is stepped at 240 Hz and keeps its velocity; "
                   "the displayed target is 0.9.",
        )

    def draw(self):
        self.tree.render(self.sheet)
        return self.tree
