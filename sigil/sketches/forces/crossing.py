"""One force more in every column, and any body in every row: the same call throughout."""

from collections.abc import Callable
from math import inf

import numpy as np

from sigil import Graphics, kit, physics
from sigil.elements import Element, box, text
from sigil.physics import Force, Points

from . import pen as pens
from .ball import turned_back
from .pen import BALL, CELL, FAINT, INK, RED, filled, stroked, through, well

WIDE, HIGH, FLOOR, PLACE = 192, 166, 104.0, (92.0, 80.0)
FLOCK = physics.flock(separation=1.5, alignment=1, cohesion=0.9, radius=40, separation_radius=14, max_speed=70, max_force=200)

ADDED: list[tuple[str, str, Callable[[], Force] | None]] = [
    ("nothing", "goes on as it was", None),
    ("gravity(130)", "faster by as much each second", lambda: physics.gravity(130)),
    ("drag(0.6)", "loses the same share each second", lambda: physics.drag(0.6)),
    ("wind(50)", "another push at each place", lambda: physics.wind(50, frequency=0.009, seed=44)),
    ("attract(92, 80, -520)", "pushed from one place", lambda: physics.attract(*PLACE, -520, radius=54)),
    ("turned_back(...)", "a floor and two walls", None),
]


def ball() -> Points:
    return Points([(16, 94)], (62, -116))


def rope() -> Points:
    return physics.rope(20, 22, 184, 22, 18, iterations=16)


def cloth() -> Points:
    """A cloth held at two corners that are nearer to each other than it is wide."""
    body = physics.cloth(40, 18, 128, 120, columns=17, rows=16, pins=(0, 16), iterations=16)
    body.lengths[:, 0] = 0                      # a thread pulls and does not push
    body.positions[:, 0] = 52 + (body.positions[:, 0] - 40) * 0.78
    return body


def flock() -> Points:
    body = Points(time_step=1 / 60)
    body.emit(physics.Emitter(position=((14, 66), (46, 102)), speed=50, angle=(-0.5, 0.3), lifetime=inf), 34)
    return body


def draw_ball(pen: Graphics, states: list[tuple]) -> None:
    places = np.concatenate([places for places, _ in states])
    stroked(pen, INK, 1.1)
    pen.fill(CELL)
    pen.instances(BALL, places[:1], scale=5, stroke_scaling=False)
    filled(pen, INK)
    pen.instances(BALL, places[1:], scale=3.4)


def draw_rope(pen: Graphics, states: list[tuple]) -> None:
    for (places, _), color, width in zip(states, (FAINT, "#97917f", INK), (1.4, 1.4, 2.6)):
        stroked(pen, color, width, cap="round")
        through(pen, places)
    filled(pen, INK)
    pen.circle(*states[-1][0][0], 3.6)


def draw_cloth(pen: Graphics, states: list[tuple]) -> None:
    for places, _ in states[:-1]:
        stroked(pen, "#a9a392", 0.9)
        pen.polygon(pens.edge(places.reshape(16, 17, 2)))
    last = states[-1][0].reshape(16, 17, 2)
    pens.cloth(pen, last, 8)
    filled(pen, INK)
    pen.circle(*last[0, 0], 3)
    pen.circle(*last[0, -1], 3)


def draw_flock(pen: Graphics, states: list[tuple]) -> None:
    for (places, speeds), color in zip(states, ("#bdb7a7", "#97917f", INK)):
        pens.birds(pen, places, speeds, color, 1.05)


#: A body, how it is drawn, the seconds at which it is, and what of its own it is always pushed by.
BODIES = [
    ("a ball", "one point, seen ten times a second", ball, draw_ball, [each / 10 for each in range(40)], ()),
    ("a rope", "18 points, 17 rods, held at one end", rope, draw_rope, [0.4, 0.8, 1.5], ()),
    ("a cloth", "272 points, 511 threads, two corners held", cloth, draw_cloth, [0.15, 0.35, 1.35], ()),
    ("a flock", "34 points and what they do to each other", flock, draw_flock, [0.4, 0.9, 1.4], (FLOCK,)),
]


def run(body: Points, seconds: list[float], forces: tuple[Force, ...], is_boxed: bool) -> list[tuple]:
    """The body at each of some times, moved on by the forces. A side that turns it back is asked after every step."""
    states = []
    for second in seconds:
        while body.time < second - 1e-9:
            body.step(body.time_step, *forces)
            if is_boxed:
                turned_back(body, WIDE - 6, FLOOR, 0.7, left=6)
        states.append((body.positions.copy(), body.velocities.copy()))
    return states


def crossing() -> Element:
    cells = [box()]
    for place, (word, said, _) in enumerate(ADDED):
        cells.append(box(text(word if not place else f"+ {word}", font_family=kit.MONO, font_size=11, font_weight=700, color=RED if place else INK),
                         text(said, classes="caption"), gap=3, justify_content="flex-end"))
    for name, said, made, draw, seconds, own in BODIES:
        cells.append(box(text(name, font_size=13, font_weight=700), text(said, classes="caption"), gap=4, padding=(2, 10, 0, 0)))
        for column in range(len(ADDED)):
            forces = tuple(make() for _, _, make in ADDED[1:column + 1] if make is not None)
            is_boxed = column == len(ADDED) - 1
            states = run(made(), seconds, (*own, *forces), is_boxed)

            def paint(pen: Graphics, states=states, draw=draw, is_boxed=is_boxed, column=column) -> None:
                if column >= 4:
                    stroked(pen, RED if column == 4 else "#c98a94", 1, (3, 3))
                    pen.circle(*PLACE, 54)
                if is_boxed:
                    filled(pen, "#cdc7b7")
                    pen.rect(0, FLOOR + 3, pen.width, HIGH)
                    pen.rect(WIDE - 3, 0, pen.width, HIGH)
                    pen.rect(0, 0, 3, HIGH)
                    stroked(pen, RED, 1.8)
                    through(pen, [(3, 0), (3, FLOOR + 3), (WIDE - 3, FLOOR + 3), (WIDE - 3, 0)])
                draw(pen, states)

            cells.append(well(paint, "auto", HIGH))
    return box(*cells, display="grid", grid_template_columns=f"128px repeat({len(ADDED)}, minmax(0px, 1fr))", gap=10)
