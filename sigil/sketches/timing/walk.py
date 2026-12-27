"""What a clock can be made into, worn by a figure that walks: a strip of one second for each, with what was read of it at every tick."""

from collections.abc import Callable
from math import acos, atan2, cos, hypot, pi, sin, tau

from sigil import Graphics, kit
from sigil.elements import box, canvas, text
from sigil.motion import hold, loop, ping_pong, step_index, tween
from sigil.signals import computed, signal

from timing.drawing import ASH, FAINT, INK, RATE, RULE, WARM, filled, stroked, through, words

DRAWINGS = 12                                   # to a walk of two steps
STRIDE = 0.46                                   # how far a foot is put before the hip, of the length of a leg

# Each is given the seconds and answers how far through the walk it is. The code under a strip is the line here.
CLOCKS: dict[str, tuple[Callable[[float], float], str]] = {
    "Running": (lambda t: t, "24 drawings"),
    "At half the speed": (lambda t: 0.5 * t, "24 drawings, and one step"),
    "Held on twos": (lambda t: hold(t, frequency=12), "12 drawings, each for two frames"),
    "Held on threes": (lambda t: hold(t, frequency=8), "8 drawings, each for three frames"),
    "Counted": (lambda t: step_index(t, frequency=12), "which drawing, a whole number"),
    "Looped": (lambda t: loop(t, 0.5), "begun again before it is done"),
    "There and back": (lambda t: ping_pong(t, 1), "right for a pendulum. A walk goes backward"),
    "Between two steps": (lambda t: (t - hold(t, frequency=6)) * 6, "a share, by which one drawing fades into the next"),
    "Rounded after its source": (lambda t: round(5 * loop(t, 1)) / 5, "a value read from another, which is grey"),
    "Until it is done": (lambda t: tween(t, 0, 1, 0.6, easing="linear"), "then at rest, on the drawing it began with"),
}
TICK = 120                                      # how many times a second the clock is stepped to be read


def figure(phase: float) -> dict[str, list[tuple[float, float]]]:
    """A walker at a share of a walk of two steps, in lengths of its leg, x the way it goes and y up from the ground.

    A foot is put down before the hip, stays where it is put for half the
    walk, and is swung on through the other half. The hip is lowest as a foot
    is put down, when the legs are farthest apart.
    """
    hip = 0.0, 0.975 - 0.03 * cos(2 * tau * phase)
    lean = 0.06
    neck = hip[0] + 0.62 * sin(lean), hip[1] + 0.62 * cos(lean)
    parts = {"back": [hip, neck], "head": [(neck[0] + 0.03, neck[1] + 0.19)]}
    for side, share in (("near", phase % 1), ("far", (phase + 0.5) % 1)):
        if share < 0.5:                         # it stands: over the ground at one speed, which is that of the walk
            x, heel = STRIDE - 4 * STRIDE * share, max(0.0, (share - 0.32) / 0.18) ** 1.6 * 0.6
            toe = -0.38 * max(0.0, 1 - share / 0.07)
        else:
            along = (share - 0.5) / 0.5
            x, heel = -STRIDE + 2 * STRIDE * (along - sin(tau * along) / tau * 0.6), 0.6 * (1 - along) ** 2 + 0.12 * sin(pi * along)
            toe = -0.38 * along ** 3
        turn = heel + toe
        lift = 0.0 if share < 0.5 else 0.10 * sin(pi * (share - 0.5) * 2)
        foot = 0.18
        # Turned up at the heel it stands on its toe, and turned up at the toe on its heel.
        ankle = x + (foot * (1 - cos(turn)) if turn > 0 else 0), 0.05 + lift + (foot * sin(turn) if turn > 0 else 0)
        tip = ankle[0] + foot * cos(turn), ankle[1] - 0.03 - foot * sin(turn)
        across, down = ankle[0] - hip[0], ankle[1] - hip[1]
        far = min(hypot(across, down), 0.999)
        bend = acos(far)                        # of two bones of one length, half a leg each
        knee = atan2(down, across) + bend
        parts[f"{side} leg"] = [hip, (hip[0] + 0.5 * cos(knee), hip[1] + 0.5 * sin(knee)), ankle, tip]
        swing = -0.52 * cos(tau * share)        # each arm goes against the leg of its side
        shoulder = neck[0] - 0.01, neck[1] - 0.05
        elbow = shoulder[0] + 0.29 * sin(swing), shoulder[1] - 0.29 * cos(swing)
        bent = swing + 0.35 + 0.25 * max(0.0, swing)
        parts[f"{side} arm"] = [shoulder, elbow, (elbow[0] + 0.27 * sin(bent), elbow[1] - 0.27 * cos(bent))]
    return parts


def walker(pen: Graphics, phase: float, x: float, ground: float, leg: float, ink=INK, far=FAINT, weight: float = 1.0):
    """The figure with its hip over a place of the ground, the leg and the arm of the farther side behind it."""
    parts = figure(phase)
    pen.stroke_linecap("round")
    pen.stroke_linejoin("round")
    for name, color, width in (("far arm", far, 1.7), ("far leg", far, 2.2), ("back", ink, 3.0), ("near leg", ink, 2.4), ("near arm", ink, 1.9)):
        stroked(pen, color, width * weight)
        through(pen, [(x + leg * across, ground - leg * up) for across, up in parts[name]])
    (across, up), = parts["head"]
    filled(pen, ink)
    pen.circle(x + leg * across, ground - leg * up, 0.118 * leg)
    pen.stroke_linecap("butt")


def advance() -> dict[str, list[float]]:
    """What each of them is at every tick of one clock that is stepped by hand. All are read from the one signal."""
    time = signal(0.0)
    read = {name: computed(lambda told=told: told(time())) for name, (told, _) in CLOCKS.items()}
    lanes: dict[str, list[float]] = {name: [] for name in read}
    for tick in range(TICK):
        time.set(tick / TICK)
        for name, value in read.items():
            lanes[name].append(value.peek())
    return lanes


CELL_WIDE, STRIP = 27.5, 94           # of a strip: how wide a cell is, and how high it is


def strip(pen: Graphics, name: str, lane: list[float]):
    """One second in 24 cells, a drawing in each, over what was read. A drawing that is held over is pale."""
    told, _ = CLOCKS[name]
    ground, leg = 52, 25
    before = None
    stroked(pen, RULE, 1)
    pen.line(0, ground, RATE * CELL_WIDE, ground)
    for frame in range(RATE):
        time = frame / RATE
        value = told(time)
        phase = value / DRAWINGS if name == "Counted" else value
        x = CELL_WIDE * (frame + 0.5)
        if name == "Between two steps":
            step = hold(time, frequency=6)
            with pen.layer(opacity=1 - value):
                walker(pen, step, x, ground, leg)
            if value > 0:
                with pen.layer(opacity=value):
                    walker(pen, step + 1 / 6, x, ground, leg)
        else:
            held = before is not None and abs(phase - before) < 1e-6
            walker(pen, phase, x, ground, leg, FAINT if held else INK, RULE if held else FAINT)
        if name == "Counted":
            words(pen, f"{value}", x, ground + 10, 8.5, ASH if before is not None and abs(phase - before) < 1e-6 else INK, 700, "center")
        before = phase
    foot, room = STRIP - 4, 22
    stroked(pen, RULE, 1)
    pen.line(0, foot, RATE * CELL_WIDE, foot)
    top = DRAWINGS if name == "Counted" else 1
    along = [CELL_WIDE * RATE * tick / TICK for tick in range(TICK)]
    if name.startswith("Rounded"):
        stroked(pen, FAINT, 1)
        pen.line(0, foot, RATE * CELL_WIDE, foot - room)
    stroked(pen, INK, 1.3)
    # Each tick's answer stands until the next one's.
    through(pen, [(at, foot - room * value / top) for x, value in zip(along, lane) for at in (x, x + CELL_WIDE * RATE / TICK)])


def strips(time):
    lanes = advance()
    frame = computed(lambda: int(loop(time(), 1) * RATE + 1e-6))

    def head(pen: Graphics):
        x = CELL_WIDE * frame()
        stroked(pen, WARM, 1.6)
        pen.rect(x + 0.5, 0, CELL_WIDE - 1, STRIP - 1)

    def one(name: str):
        told, says = CLOCKS[name]
        code = kit.source(told)
        return box(
            box(text(name, font_size=12.5, font_weight=700), text(code, font_family=kit.MONO, font_size=10, color=ASH), text(says, font_size=10.5, color=ASH, margin_left="auto"),
                flex_direction="row", align_items="baseline", gap=10),
            box(canvas(lambda pen: strip(pen, name, lanes[name]), position="absolute", inset=0), canvas(head, position="absolute", inset=0), position="relative", height=STRIP),
            gap=5)

    return box(*(one(name) for name in CLOCKS), slipping(), display="grid", grid_template_columns=f"repeat(2, {RATE * CELL_WIDE:g}px)", justify_content="space-between", row_gap=16)


# Two clocks in one picture.

LEG = 78.3                                        # of the figure as it stands here, in units
PAN = 4 * STRIDE * LEG / RATE                   # how far the ground goes in a frame, which is how fast a foot that stands goes back


def slip(frame: int, twos: bool) -> float:
    """How far the ground has gone from under a foot that is held on twos, on each frame."""
    held = hold(frame / RATE, frequency=12) * RATE
    return PAN * ((held if twos else frame) - held)


def slipped(pen: Graphics, twos: bool):
    """Five frames of a foot that stands, over a ground that goes on ones or on twos. A stone lies where the foot was put."""
    first, wide, ground = 2, 65, 162
    stroked(pen, INK, 1)
    pen.line(0, ground + 2, 5 * wide, ground + 2)
    for at in range(5):
        frame, x = first + at, wide * (at + 0.5)
        held, far = hold(frame / RATE, frequency=12), slip(frame, twos)
        walker(pen, held, x, ground, LEG, INK, FAINT, 1.4)
        put = x + LEG * (STRIDE - 4 * STRIDE * held) + 6
        filled(pen, WARM if far else INK)
        pen.polygon([(put - far - 4, ground + 12), (put - far, ground + 4), (put - far + 4, ground + 12)])
        if far:
            pen.rect(put - far, ground + 0.5, far, 3)
        words(pen, f"{far:.0f}", x, ground + 29, 13, WARM if far else INK, 700, "center")


def slipping():
    """The walk on twos over a ground on ones, and then over one that is on twos as well."""
    def half(title: str, says: str, twos: bool):
        return box(text(title, font_size=12.5, font_weight=700), text(says, font_size=10.5, color=ASH),
                   canvas(lambda pen: slipped(pen, twos), height=194), gap=4)

    return box(half("Twos over ones", f"The ground goes {PAN:.0f} units in each frame. The foot slides.", False),
               half("Twos over twos", "One clock for both. The foot stands.", True),
               display="grid", grid_template_columns="325px 325px", column_gap=10, grid_row="5 / span 2", grid_column=2)
