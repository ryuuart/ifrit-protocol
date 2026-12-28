"""What the step does: the frames may come as they like, and how long a step is changes everything that is held together."""

from math import atan2, inf

import numpy as np

from sigil import Graphics, kit, physics
from sigil.elements import Element
from sigil.physics import Points

from .ball import tops, turned_back
from .cloths import stretch, threads
from .pen import ASH, INK, RED, SKY, edge, stroked, through, well, words
from .winds import SWIRL

RATES = (24, 60, 144)                           # frames a second
SECONDS = 4.0
FALL, FLOOR = 980.0, 300.0                      # a gravity, and how far under the hand a floor is


def gust(body: Points):
    """Eddies that go by with the body's own time. Told of the time of the frame, they would be other eddies at another rate."""
    return lambda places, speeds: 1.6 * SWIRL(places - (120 * body.time, 0), speeds) + (150, 0)


def at_three_rates() -> Element:
    ends = {}
    for rate in RATES:
        body = threads(17, 15, (0, 8, 16), 0.8)
        for _ in range(round(SECONDS * rate)):
            body.step(1 / rate, physics.gravity(500), physics.drag(1.2), gust(body))
        ends[rate] = body.positions.reshape(-1, 17, 2)
    apart = max(float(np.abs(ends[rate] - ends[60]).max()) for rate in RATES)

    def paint(pen: Graphics) -> None:
        pen.translate(66, 18)
        pen.scale(1.3, 1.3)
        for rate, color, width, dash in ((24, SKY, 9, ()), (60, RED, 4.5, ()), (144, INK, 1.3, ())):
            stroked(pen, color, width, dash)
            pen.polygon(edge(ends[rate]))
        for place, (rate, color, width) in enumerate(((24, SKY, 9), (60, RED, 4.5), (144, INK, 1.3))):
            stroked(pen, color, width)
            pen.line(158, 62 + 17 * place, 176, 62 + 17 * place)
            words(pen, f"{rate} frames a second", 183, 65.5 + 17 * place, 8.6, INK)

    return kit.figure(well(paint, "auto", 190), label="The frames do not count", code="cloth.step(1 / rate, ...)",
                      caption=f"One cloth in one wind for {SECONDS:g} seconds, moved on once a frame. The three hems lie on each other: the farthest that a point of one is from the same point of another is {apart:.1f} units.")


def bounced(rate: int, is_inside: bool) -> list[tuple[float, float]]:
    """The height of a ball over three seconds, turned back after every step or only after every frame."""
    ball, found = Points([(0, 0)]), []
    for frame in range(round(3 * rate) + 1):
        found.append((frame / rate, FLOOR - float(ball.positions[0, 1])))
        for _ in range(120 // rate if is_inside else 1):
            ball.step(1 / 120 if is_inside else 1 / rate, physics.gravity(FALL))
            turned_back(ball, inf, FLOOR, 0.8)
    return found


def written_after() -> Element:
    found = {rate: bounced(rate, False) for rate in RATES}
    true = bounced(60, True)

    def paint(pen: Graphics) -> None:
        wide, high = pen.width - 96, pen.height - 30
        place = lambda pairs: [(time / 3 * wide, high - height / FLOOR * (high - 10)) for time, height in pairs]
        stroked(pen, INK, 1.4)
        pen.line(0, high, wide, high)
        ends = []
        for rate, color, width in ((24, SKY, 1.8), (60, RED, 1.8), (144, INK, 1.8)):
            stroked(pen, color, width)
            line = place(found[rate])
            through(pen, line)
            ends.append((line[-1][1], rate, color, found[rate][-1][1]))
        foot = -99.0
        for y, rate, color, height in sorted(ends):
            foot = max(y + 4, foot + 14)
            words(pen, f"{rate}: {height:.0f} up", wide + 8, foot, 11, color, 600)
        words(pen, "0", 0, high + 15, 10.5, ASH)
        words(pen, "3 s", wide, high + 15, 10.5, ASH, align="right")

    return kit.figure(well(paint, "auto", 190, background="transparent"), label="What is written after it does", code="ball.step(1 / rate, ...); turned_back(ball, ...)",
                      caption=f"A turn at the floor that is asked for once a frame comes late, by more where frames are longer. After three seconds the ball is in three places. Asked for once a step it is {true[-1][1]:.0f} up at any rate: use_frame(time_step=1 / 120).")


def longer_steps() -> Element:
    made, larger = [], 1.12
    for step in (1 / 240, 1 / 120, 1 / 60, 1 / 30, 1 / 15):
        body = threads(17, 15, (0, 8, 16), 0.8, iterations=8)
        body = remade(body, step)
        body.step(3.0, physics.gravity(500), physics.drag(1.2), gust(body))
        grid, over = body.positions.reshape(-1, 17, 2), float(stretch(body).max()) - 1

        def paint(pen: Graphics, grid=grid, over=over, body=body) -> None:
            words(pen, f"{over:.0%} over", pen.width - 8, 17, 13, RED if over > 0.1 else INK, 700, "right")
            pen.translate((pen.width - larger * np.ptp(grid[..., 0])) / 2 - larger * grid[..., 0].min(), 26)
            pen.scale(larger, larger)
            stroked(pen, INK, 0.8)
            pen.lines(body.positions[body.links])
            stroked(pen, RED, 1.6)
            pen.lines(body.positions[body.links[stretch(body) > 1.1]])

        made.append(kit.figure(well(paint, "auto", 210), code=f"time_step=1 / {1 / step:.0f}"))
    return kit.figure(kit.comparison(*made), label="The length of a step does", caption="The same cloth, wind and seconds; a 120th is what a body has until it is told. Red is every thread that is more than a tenth too long. A longer step is a softer cloth, though nobody said a word about the cloth.")


def remade(body: Points, time_step: float) -> Points:
    """The same points and threads on another step, which a body is given when it is made and keeps."""
    other = Points(body.positions, time_step=time_step, iterations=body.iterations)
    other.pinned[:] = body.pinned
    other.connect(*body.links.T, tuple(body.lengths.T))
    return other


def swings(step: float, seconds: float = 12.0) -> list[tuple[float, float]]:
    """How far out a weight on a string comes at the end of each swing, over how far out it was let go, with no drag at all."""
    string = physics.rope(0, 0, 87, 50, 2, time_step=step)
    found, before = [(0.0, 1.0)], 0.0
    while string.time < seconds:
        string.step(step, physics.gravity(FALL))
        x, y = string.positions[1]
        speed = string.velocities[1, 0]
        if before * speed < 0:
            found.append((string.time, abs(atan2(x, y)) / atan2(87, 50)))
        before = speed or before
    return found


def dies_away() -> Element:
    curves = {f"1/{1 / step:.0f} s": swings(step) for step in (1 / 480, 1 / 120, 1 / 30)}
    return kit.figure(kit.chart(curves, marked="1/30 s", x=(0, 12), y=(0, 1), x_ticks={0: "0", 4: "4", 8: "8", 12: "12 s"}, y_ticks={0: "0", 0.5: "half", 1: "all"}, height=190, names_at={"1/480 s": 7.5, "1/120 s": 7.5, "1/30 s": 5}),
                      label="And it slows what is tied", code="rope(0, 0, 87, 50, 2, time_step=...)",
                      caption="How far a weight on a string still swings, with no drag given. Every step takes some of it, a long one most: the speed is worked out from where the string left the weight. Nothing says so.")


def wrong_tops() -> Element:
    steps = (1 / 480, 1 / 120, 1 / 30, 1 / 15)
    found = [tops(step, 4) for step in steps]
    return kit.figure(kit.table([(f"1/{1 / step:.0f} s", *(f"{top:.2f}" for top in each)) for step, each in zip(steps, found)] + [("to be", *(f"{0.64 ** (place + 1):.2f}" for place in range(4)))],
                                heads=("a step of", "top 1", "2", "3", "4"), marked=3),
                      label="And where a ball turns", caption="The tops of a ball that keeps four fifths of its speed, as shares of its first drop.")


def steps() -> list[Element]:
    return [kit.comparison(at_three_rates(), written_after(), dies_away()), kit.columns(longer_steps(), wrong_tops(), spans=(8, 4))]
