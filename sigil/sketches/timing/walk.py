"""What a clock can be made into, worn by a figure that walks: a strip of one second for each, with what was read of it at every tick."""

from collections.abc import Callable
from math import acos, atan2, ceil, cos, floor, hypot, pi, sin, tau

from sigil import Graphics, Path, kit
from sigil.elements import box, canvas, grid, text
from sigil.motion import hold, loop, ping_pong, step_index, tween
from sigil.signals import computed, signal

from timing.drawing import ASH, FAINT, INK, RATE, RULE, WARM, filled, stroked, through, words

STRIDE = 0.46                                   # how far a foot is put before the hip, of the length of a leg

# Each is given the seconds and answers how far through the walk it is. The code under a strip is the line here.
CLOCKS: dict[str, tuple[Callable[[float], float], str]] = {
    "As it runs": (lambda t: t, "on ones: 24 drawings"),
    "Held on twos": (lambda t: hold(t, frequency=12), "each for two frames. Which one is step_index(t, frequency=12)"),
    "Held on threes": (lambda t: hold(t, frequency=8), "8 drawings, each for three frames"),
    "Looped": (lambda t: 0.4 * loop(t, 0.4), "begun again before it is done, so that it cuts"),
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
        phase = value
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
        if name == "Held on twos":
            words(pen, step_index(time, frequency=12), x, ground + 10, 8.5, ASH if held else INK, 700, "center")
        before = phase
    foot, room = STRIP - 4, 22
    stroked(pen, RULE, 1)
    pen.line(0, foot, RATE * CELL_WIDE, foot)
    along = [CELL_WIDE * RATE * tick / TICK for tick in range(TICK)]
    if name.startswith("Rounded"):
        stroked(pen, FAINT, 1)
        pen.line(0, foot, RATE * CELL_WIDE, foot - room)
    stroked(pen, INK, 1.3)
    # Each tick's answer stands until the next one's.
    through(pen, [(at, foot - room * value) for x, value in zip(along, lane) for at in (x, x + CELL_WIDE * RATE / TICK)])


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

    return box(*(one(name) for name in CLOCKS), *slipping(time), display="grid", grid_template_columns=f"repeat(2, {RATE * CELL_WIDE:g}px)", justify_content="space-between", row_gap=16)


# Two clocks in one picture.

LEG, NEAR_LEG = 82.0, 560.0                    # of the figure as it stands here, and of the foot that is looked at from near, in units
HIGH, GROUND = 190, 156                         # how high the pictures are, and where the ground is in them
UNDER = 0.075                                   # how far before the ankle the middle of the sole is, in lengths of a leg
STANDING = 4                                    # a frame whose drawing is new, and on the next it is held over


def gone(leg: float) -> float:
    """How far the ground goes in a frame, which is how fast a foot that stands goes back."""
    return 4 * STRIDE * leg / RATE


def on_twos(frame: int) -> int:
    """The frame whose drawing is seen on this one, by a clock that is held on twos."""
    return 2 * step_index(frame / RATE, frequency=12)


def stone(pen: Graphics, x: float, y: float, size: float, color):
    filled(pen, color)
    pen.polygon([(x - size, y + 2.2 * size), (x, y + 0.4 * size), (x + size, y + 2.2 * size)])


def passing(count, twos: bool):
    """The figure in its place, and a ground that goes by under it with a stone wherever a foot is put."""
    def draw(pen: Graphics):
        frame = count()
        ground = on_twos(frame) if twos else frame
        middle, apart = pen.width / 2, 2 * STRIDE * LEG
        far = gone(LEG) * (ground - on_twos(frame))
        # A foot is put down before the hip as a step begins, over the stone that has come there.
        first = middle + (STRIDE + UNDER) * LEG - gone(LEG) * ground
        stroked(pen, INK, 1)
        pen.line(0, GROUND + 2, pen.width, GROUND + 2)
        for at in range(ceil((6 - first) / apart), floor((pen.width - 6 - first) / apart) + 1):
            stone(pen, first + apart * at, GROUND + 3, 6, WARM if far else INK)
        walker(pen, on_twos(frame) / RATE, middle, GROUND, LEG, INK, FAINT, 1.8)
    return draw


#: From the side, about the ankle, with its sole on the ground.
SHOE = Path.from_svg("M-20 -52 C-22 -34 -34 -24 -32 -8 L-32 0 H112 C118 -14 104 -24 84 -27 C58 -31 32 -40 21 -54 Z")


def looked_at(pen: Graphics, frame: int, twos: bool):
    """The foot that stands, from near, on one frame: the stone that it was put on, and how far that has gone from under it."""
    held = on_twos(frame)
    far = gone(NEAR_LEG) * ((on_twos(frame) if twos else frame) - held)
    _, knee, ankle, _ = figure(held / RATE)["near leg"]
    left = 0.3 * pen.width                      # where the ankle is
    stroked(pen, RULE, 1)
    pen.line(0, 0, 0, pen.height)
    stroked(pen, INK, 1)
    pen.line(10, GROUND + 0.5, pen.width, GROUND + 0.5)
    with pen.state():
        pen.translate(left, GROUND)
        filled(pen, INK)
        pen.path(SHOE)
        pen.translate(0, -34)
        pen.rotate(atan2(knee[0] - ankle[0], knee[1] - ankle[1]))
        pen.polygon([(-15, 6), (-20, -86), (20, -86), (15, 6)])
    under = left + UNDER * NEAR_LEG
    if far:
        stone(pen, under, GROUND + 2, 10, RULE)
        stroked(pen, WARM, 3)
        pen.line(under, GROUND + 1, under - far, GROUND + 1)
        words(pen, f"{100 * far / NEAR_LEG:.1f}% of a leg", under + 18, GROUND + 23, 10.5, WARM, 700)
    stone(pen, under - far, GROUND + 2, 10, WARM if far else INK)
    words(pen, f"Frame {frame}", 12, 12, 10.5, INK, 700)
    words(pen, "a new drawing" if held == frame else "held over", 12, 26, 10.5, ASH)


def slipping(time):
    """The walk on twos over a ground on ones, and then over one that is on twos as well, as it goes and from near."""
    def half(title: str, code: str, says: str, twos: bool):
        near = [canvas(lambda pen, frame=frame: looked_at(pen, frame, twos), height=HIGH) for frame in (STANDING, STANDING + 1)]
        return box(box(text(title, font_size=12.5, font_weight=700), text(code, font_family=kit.MONO, font_size=10, color=ASH), text(says, font_size=10.5, color=ASH, margin_left="auto"),
                       flex_direction="row", align_items="baseline", gap=10),
                   grid(canvas(passing(count, twos), height=HIGH), *near, grid_template_columns="1fr 180px 180px", column_gap=10), gap=6, **ruled)

    count = computed(lambda: step_index(time(), frequency=RATE))
    ruled = dict(border_width=(1, 0, 0, 0), border_color=INK, padding_top=8)
    return (half("Twos over ones", "walk by hold(t, frequency=12), ground by t", "The foot slides, every other frame.", False),
            half("Twos over twos", "both by hold(t, frequency=12)", "One clock for both. The foot stands.", True))
