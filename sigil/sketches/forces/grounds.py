"""A ground that is not cleared: things carried over one by a noise, and the same birds over five of them."""

from math import inf, log

import numpy as np

from sigil import Frame, Gradient, Graphics, Path, kit, physics, use_frame
from sigil.compositor import previous, shader, solid, stack
from sigil.elements import Element, box, canvas, image, text
from sigil.motion import noise
from sigil.physics import Points
from sigil.signals import computed, signal

from .pen import CELL, INK, birds

# Carried, not pushed.

COUNT, DRIFT = 24, 0.35
FIELD, DARK = (900, 380), kit.DARK.background
PULL, SLOWS = 16.0, 3.2                         # how hard a ring is drawn to the place of its ball, and the drag on it
SHADE = Gradient.radial(-5, -6, 24, [((1.0, 0.97, 0.9), 0), ((0.72, 0.69, 0.62), 0.5), ((0.25, 0.24, 0.22), 1)])
TYPE = {"font_family": "Helvetica Neue, Helvetica, sans-serif", "font_size": 26, "font_weight": 500, "letter_spacing": 0.4}


def placed(time: float) -> np.ndarray:
    """Where every ball is at a moment, whatever came before it: each reads a noise of its own at that time."""
    index = np.arange(COUNT)
    across = noise((index * 7.37, np.full(COUNT, time * DRIFT)), -0.3, 1.3, num_octaves=3, seed="across")
    down = noise((index * 5.53 + 90, np.full(COUNT, time * DRIFT)), -0.25, 1.35, num_octaves=3, seed="down")
    return np.column_stack([across, down]) * FIELD


def drift() -> Element:
    pen, counted, behind = Graphics(*FIELD), signal(0), signal(0.0)
    body = Points(placed(0.0))
    frames = [0]

    @use_frame
    def go(frame: Frame) -> None:
        goal = placed(frame.time)
        body.step(frame.delta, lambda places, speeds: PULL * (goal - places), physics.drag(SLOWS))
        frames[0] += 1
        counted.set(frames[0])
        pen.clear()
        pen.no_fill()
        pen.stroke(kit.DARK.warm)
        pen.stroke_width(1.6)
        pen.lines(np.stack([goal, body.positions], axis=1))
        pen.no_stroke()
        pen.fill(SHADE)
        pen.instances(Path.circle(0, 0, 19), goal)
        pen.no_fill()
        pen.stroke(kit.DARK.warm)
        pen.stroke_width(2)
        pen.instances(Path.circle(0, 0, 7), body.positions)
        going = np.hypot(*((goal - placed(frame.time - 0.05)) / 0.05).T)
        behind.set(float(np.mean(np.hypot(*(goal - body.positions).T)) / max(np.mean(going), 1e-6)))

    def line(over: Graphics) -> None:
        # Nothing is said of the type here: a pen begins in what the element it draws in is set in.
        over.fill("white")
        over.no_stroke()
        over.text_align("left", "alphabetic")
        over.text("Set by the tree, drawn by a pen", 24, 46)

    # A frame is washed by the length of time it stands for, so the trails are as long at any frame rate.
    ground = computed(lambda: stack(solid(DARK), previous().faded(washed(0.11), DARK), pen) if counted() else solid(DARK))
    field = box(image(ground, width=FIELD[0], height=FIELD[1]), canvas(line, position="absolute", inset=0),
                box(text("a card that the tree keeps", font_size=14, letter_spacing=0), text(computed(lambda: f"frame {counted()}"), font_size=12, letter_spacing=0, color=kit.DARK.ash),
                    position="absolute", right=20, bottom=18, padding=(10, 14), gap=3, background="rgb(40 39 35 / 0.94)"),
                position="relative", width=FIELD[0], height=FIELD[1], overflow="hidden", color=kit.DARK.foreground, **TYPE)
    return kit.columns(
        kit.figure(field, caption="A ball is put where a noise says that it is at this moment. The ring is a point that is drawn to that place by a force, and has a speed to get rid of first. The line between them is how late it is."),
        box(kit.numeral(computed(lambda: f"{behind():.2f}"), color=kit.PALETTE.foreground, font_size=96, caption="of a second is how late the rings are now: the mean of the lines over the mean speed of the balls."),
            kit.table([("where it is, from", "a noise and the time", "forces and a step"), ("a speed", "none", "its own"), ("a weight", "none", "as the forces have it"), ("a moment asked for", "at once", "by going there"),
                       ("a hand that pushes", "is not felt", "is")], heads=("", "carried", "pushed"), left=(1, 2)), gap=22),
        spans=(8, 4))


# The same birds over five grounds.

#: What was drawn is read from a little up the wind and from five places round that one, so it drifts, spreads and thins.
SMOKE = """
fn shade(uv: vec2<f32>) -> vec4<f32> {
    let from_there = uv - vec2<f32>(params.across, params.down);
    let wide = params.wide;
    let last = 0.4 * sample(input0, from_there) + 0.15 * (
        sample(input0, from_there + vec2<f32>(wide, 0.0)) + sample(input0, from_there - vec2<f32>(wide, 0.0))
        + sample(input0, from_there + vec2<f32>(0.0, wide)) + sample(input0, from_there - vec2<f32>(0.0, wide)));
    return mix(last, params.ground, params.wash);
}
"""
TICK = [1 / 60]


def washed(share: float) -> float:
    """What of the ground is laid over this frame, for a share that is meant for a sixtieth of a second."""
    return 1 - (1 - share) ** (60 * TICK[0])


def lasts(share: float) -> float:
    """The seconds until no more than a tenth of a mark is left."""
    return log(0.1) / log(1 - share) / 60


GROUNDS = [
    ("solid(ground)", "Cleared", lambda: None, "Where they are."),
    ("previous().faded(0.03, ground)", "Washed a little", lambda: previous().faded(washed(0.03), CELL), "Where they were. {:.2f} s until a tenth of a mark is left."),
    ("previous().faded(0.15, ground)", "Washed more", lambda: previous().faded(washed(0.15), CELL), "{:.2f} s until a tenth is left."),
    ("shader(SMOKE, previous(), across=..., wash=0.03)", "Washed by a program", lambda: shader(SMOKE, previous(), ground=CELL, across=0.35 * TICK[0], down=-0.06 * TICK[0], wide=0.006, wash=washed(0.03)),
     "faded() says how much is left and no more. A program that reads the ground a little up the wind, and from five places, has the trails drift off as smoke."),
    ("faded(0.03), as it is", "Washed by the frame", lambda: previous().faded(0.03, CELL), "The same share and nothing said of the length of a frame: twice as long at 30 frames a second as at 60."),
]


def grounds() -> Element:
    wide, high = 256, 210
    pen, drawn = Graphics(wide, high), signal(0)
    six = Points(time_step=1 / 60)
    six.emit(physics.Emitter(position=((90, 170), (60, 150)), speed=80, lifetime=inf, seed=5), 6)
    steering = physics.flock(separation=1.4, alignment=0.5, cohesion=0.7, radius=70, separation_radius=26, max_speed=92, max_force=190)

    def stay(places: np.ndarray, speeds: np.ndarray) -> np.ndarray:
        back = (wide / 2, high / 2) - places
        far = np.hypot(back[:, 0] / 1.3, back[:, 1])[:, None]
        return 5 * np.maximum(far - 48, 0) * back / np.maximum(far, 1)

    @use_frame
    def go(frame: Frame) -> None:
        TICK[0] = frame.delta or 1 / 60
        six.step(frame.delta, steering, stay)
        pen.clear()
        birds(pen, six.positions, six.velocities, INK, 1.5)
        drawn.set(drawn.peek() + 1)

    def over(wash):
        def made():
            drawn()
            kept = wash()
            return stack(solid(CELL), pen) if kept is None else stack(solid(CELL), kept, pen)
        return computed(made)

    return kit.comparison(*(
        kit.figure(image(over(wash), width=wide, height=high), label=name, code=code, caption=said.format(lasts(0.03 if "0.03" in code else 0.15)))
        for code, name, wash, said in GROUNDS))
