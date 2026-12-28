"""What parts a noise from chance: how far off two places still have to do with each other."""

from functools import cache
from math import pi, tau

import numpy as np

from sigil import Graphics, fills, io, kit, motion, scales
from sigil.elements import Element, box
from sigil.plot import label, line, rules
from sigil.signals import Readable

from .contour import contours
from .field import MILE, WAVE, Grid, number
from .pen import ASH, CELL, DOT, FAINT, INK, PAPER, RED, filled, lines, pictured, stroked, words

SEEDS = (40, 10, 14)
FINER = (1, 2, 4, 8)
OCTAVES = (1, 2, 4, 6)
LEVEL = 0.3                                     # where the land begins in the row of octaves
SHARE = 0.20                                    # and how much of the page is land in the row under it
WAYS = [(1, 0), (-1, 0), (0, 1), (0, -1)]
STEPS, SPAN = 660, 4.0                          # of the walks: how many steps, and how long each is


# The same seed, three ways.


def curve(time: Readable[float]) -> Element:
    def draw(pen: Graphics) -> None:
        low, high, now = 16.0, pen.height - 16, time()
        x = np.arange(0, pen.width + 13, 12)
        # Chance is drawn again three times a second, and noise is read a little farther on.
        dots = np.column_stack([x, motion.random(x / 12, low, high, seed=int(now * 3))])
        stroked(pen, "#b9b2a1", 1)
        pen.polygon(dots, closed=False)
        filled(pen, INK)
        pen.instances(DOT, dots, scale=2.1)
        fine = np.arange(0, pen.width + 1.5, 1.5)
        stroked(pen, PAPER, 6)
        way = np.column_stack([fine, motion.noise(fine / 90 + now * 0.15, low, high, num_octaves=4)])
        pen.polygon(way, closed=False)
        stroked(pen, RED, 2.4)
        pen.polygon(way, closed=False)
    return kit.figure(pictured(draw, 200), label="A line", code="noise(x)   random(x)",
                      caption="The red is a noise, and drifts as one thing. The dots are chance, a new one at each place three times a second, and only the grey says which comes after which.")


def map_of_both() -> Element:
    chance = io.image(motion.random((np.arange(44)[None], np.arange(40)[:, None]), 0, 1, seed=8), colors=(INK, PAPER))
    cloud = fills.turbulence(INK, PAPER, type="fractalNoise", base_frequency=0.014, num_octaves=4, seed=8)

    def draw(pen: Graphics) -> None:
        middle = pen.width / 2
        pen.image(chance, 0, 0, middle, pen.height, image_rendering="pixelated")
        pen.no_stroke()
        pen.fill(cloud)
        pen.rect(middle, 0, middle, pen.height)
        filled(pen, PAPER)
        pen.rect(middle - 1, 0, 2, pen.height)
    return kit.figure(pictured(draw, 200), label="A map", code="random((column, row))   turbulence()",
                      caption="At the left each square is a draw of its own. At the right is one fill, made on the device for every pixel, in which near places are alike.")


@cache
def walks() -> tuple[np.ndarray, np.ndarray]:
    """Two ways of as many equal steps: each step one of four by chance, and each step on by a heading that is a noise of how many there were."""
    drawn = np.cumsum([motion.random_item(step, WAYS, seed=8) for step in range(STEPS)], axis=0) * SPAN
    heading = motion.noise(np.arange(STEPS) / 26 + 0.37, -2.4 * pi, 2.4 * pi, seed=12)
    noisy = np.cumsum(np.column_stack([np.cos(heading), np.sin(heading)]), axis=0) * SPAN
    return drawn, noisy


def walk(time: Readable[float]) -> Element:
    def draw(pen: Graphics) -> None:
        count = 60 + int((time() * 60 + 330) % (STEPS - 60))
        for place, (way, name) in enumerate(zip(walks(), ("by chance", "by a noise"))):
            wide = pen.width / 2
            low, high = way.min(0), way.max(0)
            size = min(1.0, (wide - 24) / (high - low)[0], (pen.height - 24) / (high - low)[1])
            at = (way - (low + high) / 2) * size + (wide * (place + 0.5), pen.height / 2)
            stroked(pen, INK, 1.3)
            pen.polygon(at[:count], closed=False)
            stroked(pen, INK, 1.4)
            pen.fill(CELL)
            pen.circle(*at[0], 3.6)
            filled(pen, RED)
            pen.circle(*at[count - 1], 4)
            words(pen, name, 10 + wide * place, pen.height - 10, 10.5, ASH)
    return kit.figure(pictured(draw, 200), label="A walk", code="random_item(step, WAYS)   noise(step)",
                      caption="Steps of one length. By chance no step knows the last, and it turns back as often as it goes on. By a noise it turns a little at a time, and gets somewhere.")


# How often, and which.


def coast(grid: Grid, values: np.ndarray, level: float, height: float, framed: float | None = None):
    """A small sea with its land in ink, and a few level lines in the water."""
    land = contours(grid, values, level)
    under = [contours(grid, values, level - step) for step in (0.15, 0.3, 0.45)]

    def draw(pen: Graphics) -> None:
        size = pen.width / grid.width
        with pen.state():
            pen.scale(size)
            stroked(pen, "#a69f8f", 0.8 / size)
            for found in under:
                lines(pen, found, closed=True)
            filled(pen, INK, "evenodd")
            lines(pen, land, closed=True)
        if framed:
            stroked(pen, RED, 1.4)
            pen.rect(pen.width * (1 - framed) / 2, pen.height * (1 - framed) / 2, pen.width * framed, pen.height * framed)
    return pictured(draw, height)


def how_often() -> Element:
    """Down a column another seed is another sea. Along a row the frequency goes up, and the same sea is smaller."""
    grid = Grid(width=144, height=92, cell=2)
    x, y = grid.places
    cells = []
    for seed in SEEDS:
        for finer in FINER:
            values = number(x - 72 + 100 / finer, y - 46 + 62 / finer, octaves=3, seed=seed, wave=150 / finer)
            cells.append(coast(grid, values, 0.05, 92, 0.5 if finer > 1 else None))
    heads = [kit.figure(label=f"{finer} to the page" if finer == 1 else f"{finer}") for finer in FINER]
    return kit.figure(box(*heads, *cells, display="grid", grid_template_columns=f"repeat({len(FINER)}, 1fr)", gap=8),
                      label="Which, and how fine", code="noise(..., seed=, frequency=)",
                      caption="Each row is one seed, and each picture along it is read twice as finely. What the last one showed is in the red frame, half as large. The shape has stayed: a frequency makes nothing new. A seed does.")


@cache
def rough(octaves: int) -> np.ndarray:
    """A wide stretch of the library's noise at some octaves, in cells of its longest."""
    across = np.arange(0, 60, 0.125) + 0.37
    return motion.noise((across[None], across[:, None] + 0.71), seed=5, num_octaves=octaves)


def octaves() -> Element:
    grid = Grid(width=180, height=112, cell=2)
    x, y = grid.places
    first, second = [], []
    for count in OCTAVES:
        values = motion.noise((x / 46 + 0.37, y / 46 + 0.71), seed=5, num_octaves=count)
        level = float(np.quantile(rough(count), 1 - SHARE))
        share, spread = float((rough(count) > LEVEL).mean()), float(rough(count).std())
        first.append(kit.figure(coast(grid, values, LEVEL, 92), label=f"{count}", code=f"{share:.0%} is land", caption=f"spread {spread:.2f}"))
        second.append(kit.figure(coast(grid, values, level, 92), code=f"level {level:.2f}"))
    return box(kit.figure(kit.comparison(*first, gap=8), label="Octaves, at one level", code=f"noise(place, num_octaves=) > {LEVEL}",
                          caption="Only roughness was asked for, and there is less land. The octaves are added and divided by the most they could come to, which they do ever more seldom, so the whole draws in to its middle. The upright walls of the first are the noise's own, and section 4 has more of them."),
               kit.figure(kit.comparison(*second, gap=8), code="noise(...) > numpy.quantile(noise(...), 0.8)", caption="The cure: the level is said as a share of the page. A fifth is land in all four, and only the coast is rougher."), gap=14)


# How far neighbours agree.


@cache
def agreement(octaves: int) -> np.ndarray:
    """How alike a noise is with itself so many eighths of a cell off: 1 for the same, 0 for nothing to do with each other."""
    values = rough(octaves) - rough(octaves).mean()
    return np.array([1.0 if step == 0 else float((values[:, :-step] * values[:, step:]).mean() / (values ** 2).mean()) for step in range(17)])


@cache
def gone(steps: int = 1024, count: int = 500) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """How far walks have got after so many steps, by a heading that is a noise and by one that is chance, as the root of the mean square."""
    index = np.arange(steps, dtype=float)
    seen = np.unique(np.round(2 ** np.arange(0, 10.01, 0.25)).astype(int))
    found = []
    for heading in (motion.noise((np.arange(count)[:, None] * 7.37, index[None] / 40 + np.arange(count)[:, None] * 0.317), -3 * pi, 3 * pi, seed=2),
                    motion.random((np.arange(count)[:, None], index[None]), 0, tau, seed=2)):
        way = np.cumsum(np.stack([np.cos(heading), np.sin(heading)]), axis=2)
        found.append(np.sqrt((way ** 2).sum(0).mean(0))[seen - 1])
    return seen, *found


def how_far() -> Element:
    at = np.arange(17) / 8
    one, four = agreement(1), agreement(4)
    half = float(np.interp(-0.5, -one, at))
    cell = WAVE / MILE
    return kit.figure(
        kit.chart({"noise": [*zip(at, one)], "4 octaves": [*zip(at, four)], "chance": [(0, 1), (0.02, 0), (2, 0)]}, rules(y=[0.5], stroke=RED, stroke_width=0.8),
                  label(f"half at {half:.2f} of a cell, {half * cell:.0f} miles on the chart", 2, 0.5, text_align="right", offset=(0, -8), color=RED, font_weight=700),
                  x=(0, 2), y=(-0.1, 1), marked=None, y_ticks=(0, 0.5, 1), x_ticks={0: "0", 0.5: "half a cell", 1: "a cell", 1.5: "1.5", 2: "2 cells"}, names_at={"noise": 0.42, "4 octaves": 0.75, "chance": 1.5}, height=210),
        label="How fast neighbours stop agreeing", code="(a * b).mean() / (a * a).mean()",
        caption="How alike two places are, by how far apart they are. For chance it falls to nothing at once. For a noise it falls over one cell of its longest octave and is nothing beyond, and that length is all that tells the two apart.")


def how_far_gone() -> Element:
    seen, noisy, drawn = gone()
    bend = 40 * float(np.interp(-0.1, -agreement(1), np.arange(17) / 8))
    return kit.figure(
        kit.chart({"by a noise": [*zip(seen, noisy)], "by chance": [*zip(seen, drawn)]}, rules(x=[bend], stroke=RED, stroke_width=0.8),
                  line([(1, 1), (100, 100)], stroke=FAINT, stroke_width=1, stroke_dasharray=(2, 3)), label("as the steps", 9, 9, text_align="right", offset=(-9, -6), color=ASH),
                  label("as their root", 200, 200 ** 0.5, text_align="left", offset=(0, 14), color=ASH),
                  label("neighbours agree no more", bend, 1.3, text_align="left", offset=(6, 0), color=RED, font_weight=700),
                  x=scales.log((1, 1024)), y=scales.log((1, 400)), x_ticks=(1, 10, 100, 1000), y_ticks=(1, 10, 100), names_at={"by a noise": 160, "by chance": 40}, height=210),
        label="How far a float gets", code="sqrt((way ** 2).mean())",
        caption="Five hundred walks of each sort, by the number of their steps, both by tens. While a heading agrees with itself a float goes straight on, as far as it has steps. Past that it has forgotten, and gets on by the root, as chance does from the first.")


def section(time: Readable[float]) -> list[Element]:
    return [kit.comparison(curve(time), map_of_both(), walk(time)),
            kit.columns(how_often(), octaves(), spans=(6, 6)),
            kit.comparison(how_far(), how_far_gone())]
