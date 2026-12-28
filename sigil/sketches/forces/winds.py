"""What a wind is: a push that is the same everywhere, one that goes by the place, the same drifting, and air that moves."""

from collections.abc import Callable
from typing import NamedTuple

import numpy as np

from sigil import Graphics, kit, physics
from sigil.elements import Element
from sigil.physics import Force, Points

from .pen import ASH, BALL, CELL, FAINT, INK, RED, arrow, filled, stroked, through, well, words

WIDE, HIGH, LONG, GOES = 325, 226, 5.0, 45.0    # a field, the seconds it is run, and the speed that all four are meant to bring a thing to
SLOWS = 0.8
STARTS = np.array([(20 + 96 * (4 * row % 9 // 3), 28 + 21 * row) for row in range(9)], dtype=float)
SWIRL = physics.wind(50, frequency=0.011, seed=4)
HOLDS = np.tile([4.0, 1.0, 0.25], 3)            # three drops, three sheets, three stones


class Wind(NamedTuple):
    name: str
    code: str
    said: str
    forces: Callable[[Points], tuple[Force, ...]]


WINDS = [
    Wind("A steady push", "gravity(0, x=36), drag(0.8)", "wind() has no word for a way, so a wind that blows from one side is written as a gravity that pulls to the other.",
         lambda body: (physics.gravity(0, x=SLOWS * GOES), physics.drag(SLOWS))),
    Wind("A push that goes by the place", "wind(50), drag(0.8)", "The eddies stand where they are. What comes into one goes round with it or is thrown out, each its own way.",
         lambda body: (SWIRL, physics.drag(SLOWS))),
    Wind("The same, going by", "wind(50)(places - (60 * time, 0), speeds)", "Read at places that move, the eddies drift, and with a steady push it is a breeze with gusts in it.",
         lambda body: (lambda places, speeds: SWIRL(places - (60 * body.time, 0), speeds), physics.gravity(0, x=SLOWS * GOES), physics.drag(SLOWS))),
    Wind("Air that moves", "hold * (air - speeds)", "Three drops, three sheets, three stones: hold is 4, 1 and a quarter. Each is on its way to the speed of the air where it is, the smallest soonest.",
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
            stroked(pen, INK, 1.2)
            through(pen, places[::4, thing])
            stroked(pen, INK, 1)
            pen.fill(CELL)
            pen.circle(*places[0, thing], 3 if not is_air else 5.6 - 1.4 * HOLDS[thing] ** 0.5)
        filled(pen, INK)
        seconds = places[120::120].reshape(-1, 2)
        pen.instances(BALL, seconds, scale=2.4)

    def graph(pen: Graphics) -> None:
        base, tall, top = 64.0, 56.0, 120.0

        def down(speed: object) -> object:
            return base - np.minimum(speed, top) / top * tall

        stroked(pen, FAINT, 1)
        for speed in (0, top):
            pen.line(0, down(speed), WIDE - 26, down(speed))
        stroked(pen, RED, 1.4)
        pen.line(0, down(GOES), WIDE - 26, down(GOES))
        for speed in (0, GOES, top):
            words(pen, f"{speed:.0f}", WIDE, down(speed) + 4, 10.5, RED if speed == GOES else ASH, 400, "right")
        stroked(pen, INK, 1.1)
        across = np.linspace(0, WIDE - 26, len(speeds))
        for thing in range(len(STARTS)):
            through(pen, np.column_stack([across, down(speeds[:, thing])])[::6])
        words(pen, "0", 0, base + 13, 10.5, ASH)
        words(pen, "5 s", WIDE - 26, base + 13, 10.5, ASH, align="right")

    return kit.figure(well(paint, "auto", HIGH), well(graph, "auto", 80, background="transparent"), label=wind.name,
                      code=wind.code, caption=wind.said)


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
