"""One ticker stepped by hand, and what it moves: four ways a value advances, then one flight sent somewhere new.

Every trace is what was read after a tick, not a drawing of what should be.
The ticker is one signal that holds the time. The upper plots follow it: a
phase that repeats, steps counted at a rate of their own with the fraction
between them, a value worked out from another, and a ramp that arrives and
rests.

The lower plots are the width of a box in a tree, read as its transition
runs. Part way there the box is described anew with another width. A single
length turns from where it has come to, and so does a list of as many
tracks. A list with a track more has nothing between it and the one before,
and arrives at once.

EDIT THESE FIRST
  SPAN, TICK_RATE: the seconds plotted, and how many ticks to each.
  STEP_RATE: how many times a second the fixed steps are taken.
  LEVELS: how many levels the phase is rounded to.
  ARRIVES, FIRST, SECOND: when the new target comes, and the two targets.
"""

from sigil import kit, motion, sketch
from sigil.elements import Tree, box, grid, rule
from sigil.plot import line, plot, rules
from sigil.signals import computed, signal

SPAN, TICK_RATE = 3, 120
STEP_RATE = 5
LEVELS = 6
RAMP = 1.4
ARRIVES, FIRST, SECOND = 0.55, 0.92, 0.24
FLIGHT = 0.9  # seconds a flight takes to either target

# Every tick inside the span: the one at its end would show the phase already back at 0.
TICKS = [tick / TICK_RATE for tick in range(1, SPAN * TICK_RATE)]

GOLD, BLUE, GREY = kit.PALETTE.figure, "#75b8eb", kit.PALETTE.ash
ARRIVAL = "#30333d"
STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family="SF Pro Text, system-ui"),
    rule(".title", letter_spacing=-0.4, line_height=1.2),
    rule(".header", gap=8),
    rule(".footer.ruled", padding_top=12, line_height="13px"),
    rule(".heading, .code", font_family="Menlo, monospace"),
    rule(".hairline", display="none"),  # The one a heading is followed by; the stage's own two stay.
    rule(".content", gap=30),
    rule(".comparison", gap=24),
    rule(".well", height=150, padding=10),
    rule(".plot", flex_grow=1),
]


def advance():
    """What each value holds at every tick of the one clock they all read."""
    time = signal(0.0)
    phase = computed(lambda: motion.loop(time(), 1))
    values = {
        "phase": phase,
        "steps": computed(lambda: motion.step_index(time(), frequency=STEP_RATE) / (SPAN * STEP_RATE)),
        # The step a time is in allows for rounding where a step begins, and loop
        # does not: there it could answer nearly 1 beside a count already taken.
        "between": computed(lambda: (time() - motion.hold(time(), frequency=STEP_RATE)) * STEP_RATE),
        "rounded": computed(lambda: round(phase() * (LEVELS - 1)) / (LEVELS - 1)),
        "ramp": computed(lambda: motion.tween(time(), 0, 1, RAMP, easing="linear")),
    }
    lanes = {name: [] for name in values}
    for now in TICKS:
        time.set(now)
        for name, value in values.items():
            lanes[name].append(value())
    return lanes


def fly(name, first, second):
    """How wide a box is at every tick, in thousandths, where ``name`` goes from one value to another on the way.

    ``name`` is ``width`` or ``grid_template_columns``, both declared on a
    grid. The box is all the grid holds and fills its first column, so its
    width is the one that is changing, whichever was declared.
    """
    def described(value):
        return grid(box(key="flown"), **{name: value}, transition=f"{FLIGHT}s quad-out", starting_style={name: "0px"})

    tree = Tree(1000, 10)
    tree.render(described(first))
    tree.update(0)
    lane = []
    for now in TICKS:
        if now >= ARRIVES:
            tree.render(described(second))
        tree.update(now)
        lane.append(tree.bounds("flown")[2] / 1000)
    return lane


def graph(*lanes, arrival=()):
    """Lanes and their colours in a well, the samples of each spread over the whole of the seconds plotted."""
    across = [SPAN * index / (len(TICKS) - 1) for index in range(len(TICKS))]
    return kit.well(plot(
        rules(x=arrival, stroke=ARRIVAL), rules(y=0, stroke=kit.PALETTE.rule),
        *(line(zip(across, lane), stroke=color, stroke_width=1.6) for lane, color in lanes),
        x=(0, SPAN), y=(0, 1),
    ))


@sketch(size=(1100, 990), capture_at=0.05, tags=("Motion/Clocks", "Motion/Transitions"))
class MotionEngine:
    def setup(self):
        lanes = advance()
        last = TICKS[-1]
        # What repeats was still changing at the last tick; what has arrived was not.
        running = lanes["phase"][-1] != lanes["phase"][-2]
        first, second = f"{1000 * FIRST:g}px", f"{1000 * SECOND:g}px"
        alone = fly("width", first, first)
        slot = fly("width", first, second)
        same = fly("grid_template_columns", first, second)
        changed = fly("grid_template_columns", first, f"{second} {second}")
        difference = max(abs(one - other) for one, other in zip(slot, same))

        def turned(lane, color=GOLD):
            return graph((alone, GREY), (lane, color), arrival=[ARRIVES])

        self.sheet = kit.stage(
            kit.section(
                "FOUR WAYS TO ADVANCE A VALUE",
                kit.comparison(
                    kit.figure(graph((lanes["phase"], GOLD)), label="01 / EVERY FRAME",
                               code="motion.loop · a repeating one-second phase",
                               caption=f"{len(TICKS)} ticks · running {str(running).lower()}"),
                    kit.figure(graph((lanes["steps"], GOLD), (lanes["between"], BLUE)),
                               label="02 / FIXED INTERVALS",
                               code=f"motion.step_index at {STEP_RATE} Hz · count and the fraction between steps",
                               caption=f"{motion.step_index(last, frequency=STEP_RATE)} steps in {last:.3f} s · "
                                       "blue: the fraction between steps"),
                ),
                kit.comparison(
                    kit.figure(graph((lanes["phase"], GREY), (lanes["rounded"], GOLD)), label="03 / AFTER THE SOURCE",
                               code=f"computed · round the phase to {LEVELS} levels",
                               caption="grey: the source phase"),
                    kit.figure(graph((lanes["ramp"], GOLD)), label="04 / UNTIL COMPLETION",
                               code="motion.tween · ramp 0 → 1, then hold",
                               caption=f"linear over {RAMP} s, then at rest"),
                    margin_top=12,
                ),
                note="a phase, a step count at its own rate, a computed and a tween on one clock",
            ),
            kit.section(
                "ONE FLIGHT, A NEW TARGET MID-FLIGHT",
                kit.comparison(
                    kit.figure(turned(slot), label="FIXED SLOT", code="width · one length",
                               caption="Keeps the current value and bends toward the new endpoint."),
                    kit.figure(turned(same), label="SAME FAMILY", code="grid_template_columns · 1 → 1",
                               caption="Equal shape bends as a fixed slot does · largest difference "
                                       f"{difference:.6f}"),
                    kit.figure(turned(changed, BLUE), label="CHANGED FAMILY", code="grid_template_columns · 1 → 2",
                               caption="Changing shape drops the running motion; the new value arrives at once."),
                    gap=18,
                ),
                note=f"0 → {FIRST}, then {SECOND} at {ARRIVES} s, {1000 * FLIGHT:g} ms each · "
                     "grey: the flight left alone",
            ),
            title="One ticker, stepped by hand",
            subtitle=f"Every trace is the ticker's own answer · {last:.3f} seconds at a {TICK_RATE} Hz delta",
            footer="A computed value is worked out after the one it reads. A finished tween rests; the phase here "
                   "deliberately keeps running.",
            ruled=True, stylesheet=STYLESHEET,
        )

    def draw(self):
        return self.sheet
