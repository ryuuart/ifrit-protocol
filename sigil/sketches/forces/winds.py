"""What a wind is: a push that is the same everywhere, one that goes by the place, the same drifting, and air that moves."""

from collections.abc import Callable
from typing import NamedTuple

import numpy as np

from sigil import Graphics, kit, physics
from sigil.elements import Element
from sigil.physics import Force, Points

from .pen import ASH, BALL, CELL, FAINT, INK, RED, arrow, filled, stroked, through, well, words

WIDE, HIGH, LONG, GOES = 325, 226, 5.0, 45.0    # a field, the seconds it is run, and the speed that the first wind and the last bring a thing to
SLOWS = 0.8
STARTS = np.array([(20 + 96 * (4 * row % 9 // 3), 28 + 21 * row) for row in range(9)], dtype=float)
SWIRL = physics.wind(50, frequency=0.011, seed=4)
KINDS = [("drops", 4.0, 1.0, INK), ("sheets", 1.0, 2.2, "#8f897b"), ("stones", 0.25, 3.6, INK)]        # a name, how fast the air holds it, and its line
HOLDS = np.tile([hold for _, hold, _, _ in KINDS], 3)


class Wind(NamedTuple):
    name: str
    call: tuple[str, str]
    said: str
    forces: Callable[[Points], tuple[Force, ...]]


WINDS = [
    Wind("A steady push", ("gravity(0, x=36),", "drag(0.8)"), "wind() has no word for a way, so a wind that blows from one side is written as a gravity that pulls to the other.",
         lambda body: (physics.gravity(0, x=SLOWS * GOES), physics.drag(SLOWS))),
    Wind("A push that goes by the place", ("wind(50),", "drag(0.8)"), "The eddies stand where they are. What comes into one goes round with it or is thrown out, so there is no one speed that things come to.",
         lambda body: (SWIRL, physics.drag(SLOWS))),
    Wind("The same, going by", ("lambda at, v: wind(50)(at - (60 * time, 0), v),", "gravity(0, x=36), drag(0.8)"), "Read at places that move, the eddies drift. With the steady push it is a breeze with gusts in it, but it is still a push: a gust that stays with a thing drives it on past the breeze.",
         lambda body: (lambda places, speeds: SWIRL(places - (60 * body.time, 0), speeds), physics.gravity(0, x=SLOWS * GOES), physics.drag(SLOWS))),
    Wind("Air that moves", ("lambda at, v: hold * (air(at) - v)", ""), "The air is a breeze of 45 with eddies in it. Each thing is on its way to the speed of the air where it is: the drops within half a second, the sheets in two or three, the stones not yet.",
         lambda body: (lambda places, speeds: HOLDS[:, None] * (np.array([GOES, 0]) + 0.3 * SWIRL(places - (60 * body.time, 0), speeds) - speeds),)),
]


def field(wind: Wind) -> Element:
    body, ways = Points(STARTS), []
    forces = wind.forces(body)
    for _ in range(round(LONG / body.time_step)):
        ways.append((body.positions.copy(), np.hypot(*body.velocities.T)))
        body.step(body.time_step, *forces)
    places, speeds = np.array([place for place, _ in ways]), np.array([speed for _, speed in ways])
    grid = np.stack(np.meshgrid(np.arange(16, WIDE, 27.0), np.arange(16, HIGH, 27.0)), axis=-1).reshape(-1, 2)
    is_air = wind is WINDS[3]
    # What the push would be on something that stands there, three seconds on.
    pushes = (np.array([GOES, 0]) + 0.3 * SWIRL(grid - (180, 0), grid)) if is_air else sum(
        np.broadcast_to(force(grid, np.zeros_like(grid)), grid.shape) for force in forces if not isinstance(force, type(physics.drag())))

    def paint(pen: Graphics) -> None:
        for place, way in zip(grid, pushes):
            arrow(pen, place - way * 0.13, way * 0.26, "#bdb6a4", 1, 4)
        for thing in range(len(STARTS)):
            _, _, width, color = KINDS[thing % 3] if is_air else ("", 0, 1.2, INK)
            stroked(pen, color, width)
            through(pen, places[::4, thing])
            stroked(pen, INK, 1)
            pen.fill(CELL)
            pen.circle(*places[0, thing], 3 if not is_air else 5.6 - 1.4 * HOLDS[thing] ** 0.5)
        filled(pen, INK)
        seconds = places[120::120].reshape(-1, 2)
        pen.instances(BALL, seconds, scale=2.4)

    def graph(pen: Graphics) -> None:
        base, tall, top = 92.0, 84.0, 120.0

        def down(speed: object) -> object:
            return base - np.minimum(speed, top) / top * tall

        stroked(pen, FAINT, 1)
        for speed in (0, top):
            pen.line(0, down(speed), WIDE - 26, down(speed))
        for speed in (0, top):
            words(pen, f"{speed:.0f}", WIDE, down(speed) + 4, 10.5, ASH, 400, "right")
        across = np.linspace(0, WIDE - 26, len(speeds))
        for thing in np.argsort(-HOLDS)[::-1] if is_air else range(len(STARTS)):
            _, _, width, color = KINDS[thing % 3] if is_air else ("", 0, 1.1, INK)
            stroked(pen, color, width)
            through(pen, np.column_stack([across, down(speeds[:, thing])])[::6])
        if is_air or wind is WINDS[0]:
            stroked(pen, RED, 1.4)
            pen.line(0, down(GOES), WIDE - 26, down(GOES))
            words(pen, f"{GOES:.0f}", WIDE, down(GOES) + 4, 10.5, RED, 400, "right")
            words(pen, "the breeze" if is_air else "36 / 0.8", (0.72 if is_air else 0.6) * WIDE, down(GOES) - (18 if is_air else 6), 10.5, RED, 500)
        if is_air:
            for kind, (name, hold, _, _) in enumerate(KINDS):
                at = (0.35, 1.4, 2.6)[kind]
                mean, x = float(speeds[round(at / body.time_step), HOLDS == hold].mean()), across[-1] * at / LONG
                stroked(pen, ASH, 0.8)
                pen.line(x, 27, x, down(mean))
                words(pen, f"{name}, {hold:g}", x - 4, 23, 10.5, INK, 600)
        words(pen, "0", 0, base + 13, 10.5, ASH)
        words(pen, "5 s", WIDE - 26, base + 13, 10.5, ASH, align="right")

    return kit.figure(kit.listing(*wind.call, font_size=11, height=34), well(paint, "auto", HIGH), well(graph, "auto", 108, background="transparent"), label=wind.name, caption=wind.said)


def seeds() -> Element:
    """The one wind that blows the same way everywhere: which way, and how hard, is left to its seed."""
    found = [physics.wind(100, frequency=0, seed=seed)(np.zeros((1, 2)), np.zeros((1, 2)))[0] for seed in range(12)]

    def paint(pen: Graphics) -> None:
        for seed, way in enumerate(found):
            x = (seed + 0.5) * pen.width / len(found)
            stroked(pen, FAINT, 1)
            pen.circle(x, 52, 26)
            filled(pen, INK)
            pen.circle(x, 52, 2)
            arrow(pen, (x, 52), way * 0.26, INK, 2, 8)
            words(pen, f"seed={seed}", x, 111, 11, INK, 500, "center", face=kit.MONO)
            words(pen, f"{np.hypot(*way):.0f}", x, 126, 11, ASH, 400, "center")

    return kit.figure(well(paint, "auto", 134), code="wind(100, frequency=0, seed=...)",
                      caption="The ring is the 100 that was asked for. At a frequency of 0 the wind is one push everywhere, and its way and its strength are what chance makes of the seed.")


def winds() -> list[Element]:
    return [kit.comparison(*(field(wind) for wind in WINDS)), seeds()]
