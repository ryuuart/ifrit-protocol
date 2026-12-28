"""How the chart comes about: one window of it six times, each with one of its layers alone and what that layer is worked out of."""

from collections.abc import Callable

import numpy as np

from sigil import Graphics, io, kit
from sigil.elements import Element

from . import chart, survey, symbols
from .contour import contours
from .field import FLOW, ISLANDS, RANGE, RELIEF, Grid, number
from .lettering import lettered_in
from .pen import DOT, ENGRAVED, INK, RED, filled, lines, pictured, stroked, words
from .plan import plan
from .sea import sea
from .survey import FRAME, lettered
from .symbols import LAND, PAPER, SHORE, WATER_INK

ACROSS, TALL, LARGER = 172.0, 160.0, 1.27       # units of the chart that the window takes in, and how much larger it is shown


def window() -> tuple[float, float]:
    x, y = survey.straits()[0].ends.mean(0)
    return float(x) - 0.42 * ACROSS, float(y) - 0.52 * TALL


def through(draw: Callable[[Graphics], None]) -> Element:
    """A well that shows the window of whatever is drawn in the units of the chart."""
    left, top = window()

    def drawn(pen: Graphics) -> None:
        pen.scale(pen.width / ACROSS)
        pen.translate(-left, -top)
        draw(pen)
    return pictured(drawn, TALL * LARGER, background=PAPER, overflow="hidden")


def shores(pen: Graphics, ground: object = LAND) -> None:
    filled(pen, ground, "evenodd")
    lines(pen, survey.high_water(), closed=True)
    stroked(pen, SHORE, 1.2)
    lines(pen, survey.high_water(), closed=True)


def the_number(pen: Graphics) -> None:
    here, (left, top) = sea(), window()
    fine = Grid(left, top, ACROSS, TALL + 8, 1.0)
    picture = io.image(np.clip((number(*fine.places) - ISLANDS) * RELIEF / 110 + 0.62, 0, 1), colors=("#5d6a6a", "#f6f1e3"))
    pen.image(picture, left, top, ACROSS, TALL + 8)
    stroked(pen, INK, 0.45)
    for level in range(-100, 60, 10):
        lines(pen, contours(here.grid, here.height, level, least=20), closed=True)
    stroked(pen, RED, 1.8)
    lines(pen, survey.high_water(), closed=True)


def datum(pen: Graphics) -> None:
    chart.tinted(pen)
    chart.depths(pen)
    shores(pen)
    stroked(pen, SHORE, 0.8, (symbols.ON, 1.9))
    lines(pen, survey.low_water(), closed=True)


def kept_and_refused(pen: Graphics) -> None:
    shores(pen, "#e5e0d0")
    chance = np.random.default_rng(1)
    tried = chance.uniform((FRAME + 6, FRAME + 6), (1360 - FRAME - 6, 860 - FRAME - 6), (15000, 2))
    left, top = window()
    near = (tried[:, 0] > left) & (tried[:, 0] < left + ACROSS) & (tried[:, 1] > top) & (tried[:, 1] < top + TALL)
    filled(pen, RED)
    pen.instances(DOT, tried[near & (sea().depth(tried) > 0)], scale=0.65)
    made = plan()
    filled(pen, PAPER)
    for each in (*made.soundings, *made.drying):
        pen.ellipse(*each.at, 7.6, 6.2)
    for each in (*made.soundings, *made.drying):
        symbols.sounding(pen, each)


def streaming(pen: Graphics) -> None:
    chart.streamed(pen, 1.15)
    shores(pen, "#e5e0d0")
    here, gap = sea(), survey.straits()[0]
    stroked(pen, RED, 1.3)
    pen.line(*gap.ends[0], *gap.ends[1])
    for island, end, down in zip(gap.islands, gap.ends, (-1, 1)):
        filled(pen, PAPER)
        pen.rect(end[0] - 24, end[1] + 27 * down - 8, 48, 14, 3)
        words(pen, f"{lettered(island)} has {here.numbers[0][island] * FLOW:.0f}".replace("-", "\u2212"), *(end + (0, 27 * down + 2.5)), 9.5, RED, 700, "center", ENGRAVED)


def dangers(pen: Graphics) -> None:
    left, top = window()
    fine = Grid(left, top, ACROSS, TALL + 8, 1.0)
    x, y = fine.places
    over = (number(x, y, octaves=8) - number(x, y)) * RELIEF
    pen.image(io.image(np.clip(over / 4, 0, 1), colors=(PAPER, "#9fb6b8")), left, top, ACROSS, TALL + 8)
    shores(pen)
    made = plan()
    for each in made.overfalls:
        symbols.overfalls(pen, each)
    symbols.danger(pen, survey.danger_lines())
    for each in survey.rocks():
        symbols.rock(pen, each)


def lettering(pen: Graphics) -> None:
    """What the letters and the figures take from the lines, in red, and the lines as they are left."""
    made = plan()
    with pen.state(), pen.layer(opacity=0.17):
        pen.draw(chart.kept_clear())
    shores(pen, "#e5e0d0")
    lettered_in(pen, made.names, SHORE, WATER_INK)
    for each in (*made.soundings, *made.drying):
        symbols.sounding(pen, each)


def section() -> Element:
    tried = 15000
    wells = ((the_number, "One number", "number(x, y)", "Light is high. Level lines at every ten metres of it, and in red the one that is a coast."),
             (datum, "The datum and the lines", "contours(height, level)", f"Tints and level lines. The land begins {RANGE} metres up, where the highest tide comes to."),
             (kept_and_refused, "Soundings, tried and kept", "depth(places)", f"Red is where one was tried, of {tried:,}. The shoalest went first, and each keeps others off."),
             (streaming, "The stream", "curl(held(number, coasts))", "Each coast is held at one number. What is between two of them goes through."),
             (dangers, "What was smoothed away", "number(octaves=8) - number()", "Dark is where the finer number stands higher. A top of it that comes near the surface is a rock."),
             (lettering, "Letters, and what gives way", "room.is_free(boxes)", "Grey is what every line is broken for. Each kind of mark took its room in turn."))
    return kit.comparison(*(kit.figure(through(draw), index=index, label=name, code=code, caption=said) for index, (draw, name, code, said) in enumerate(wells, 1)), gap=14)
