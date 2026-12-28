"""A cloth is threads: how far they give, what they are held by, what a cut does, and what a cloth is that is made of rods."""

from math import log10

import numpy as np

from sigil import Graphics, kit, physics
from sigil.elements import Element, box, text
from sigil.physics import Array, Points

from . import pen as pens
from .pen import ASH, BALL, CELL, FAINT, INK, RED, ROSE, filled, stroked, through, well, words

PULL = 700.0                                    # the gravity of this part, in units a second a second


def stretch(body: Points) -> Array:
    """How long every thread is, over the length it was made with."""
    return np.hypot(*(body.positions[body.links[:, 1]] - body.positions[body.links[:, 0]]).T) / body.lengths[:, 1]


# How far it gives.

COLUMNS, ITERATIONS = (9, 17, 33), (2, 8, 32)
SIDE = 104.0


def hung(columns: int, iterations: int, time_step: float = 1 / 120) -> tuple[Points, float]:
    """A square cloth of one size held along the top, once it has come to rest, and by how much its longest thread is too long."""
    body = physics.cloth(0, 0, SIDE, SIDE, columns=columns, rows=columns, iterations=iterations, time_step=time_step)
    body.step(0.8, physics.gravity(PULL), physics.drag(9))
    return body, float(stretch(body).max()) - 1


def gives() -> list[Element]:
    cells, found = [box()], []
    for columns in COLUMNS:
        cells.append(text(f"columns={columns}", font_family=kit.MONO, font_size=10.5, font_weight=700, color=RED))
    for iterations in ITERATIONS:
        cells.append(text(f"iterations={iterations}", font_family=kit.MONO, font_size=10.5, font_weight=700, color=RED, letter_spacing=-0.35, padding_top=2))
        for columns in COLUMNS:
            body, over = hung(columns, iterations)
            found.append((columns, iterations, 1 / 120, over))

            def paint(pen: Graphics, body=body, over=over) -> None:
                pen.translate((pen.width - SIDE) / 2 - 24, 12)
                lowest = float(body.positions[:, 1].max())
                filled(pen, ROSE)
                pen.rect(0, SIDE, SIDE, max(lowest - SIDE, 0))
                longest = int(np.argmax(stretch(body)))
                stroked(pen, INK, 1.1 if len(body) < 400 else 0.6)
                pen.lines(body.positions[body.links])
                stroked(pen, RED, 3, cap="round")
                pen.lines(body.positions[body.links[[longest]]])
                filled(pen, INK)
                pen.rect(-6, -4, SIDE + 12, 4)
                stroked(pen, INK, 1)
                pen.line(-10, SIDE, SIDE + 60, SIDE)
                words(pen, f"{over:.1%}", SIDE + 60, SIDE - 6, 17, RED if over > 0.04 else INK, 700, "right")

            cells.append(well(paint, "auto", 144))
    for columns, iterations, time_step in ((17, 8, 1 / 60), (17, 8, 1 / 240), (17, 32, 1 / 60), (17, 2, 1 / 240), (9, 8, 1 / 60), (9, 2, 1 / 60)):
        found.append((columns, iterations, time_step, hung(columns, iterations, time_step)[1]))
    crossed = box(*cells, display="grid", grid_template_columns="88px repeat(3, minmax(0px, 1fr))", gap=8)
    alike = [f"1/{1 / step:.0f} s, {rounds} rounds: {over:.2%}" for columns, rounds, step, over in found if (columns, rounds, round(1 / step)) in ((17, 8, 120), (17, 32, 60), (17, 2, 240))]
    return [
        kit.figure(crossed, caption="One cloth of one size and one weight, held along the top, at rest. The line is as far as it was woven, and what is under it is stretched. The longest thread is red, and the figure is how much too long it is."),
        kit.figure(well(lambda pen: on_a_line(pen, found), "auto", 372, background="transparent"), label="Four numbers, one property",
                   caption="How far a thread gives goes with the columns times the step, squared, over the iterations. So a finer weave is rubber, and these three are nearly one cloth: " + "; ".join(sorted(alike)) + ". There is no word that says how far a thread gives."),
    ]


def on_a_line(pen: Graphics, found: list[tuple]) -> None:
    """Every cloth by the one number the four make, both ways by tens."""
    wide, high = pen.width - 44, pen.height - 62
    x = lambda value: (log10(value) + 4.4) / 3.4 * wide
    y = lambda value: high - (log10(value) + 3.5) / 3.5 * high
    for share, said in ((0.001, "0.1%"), (0.01, "1%"), (0.1, "10%"), (1, "100%")):
        stroked(pen, FAINT, 1)
        pen.line(0, y(share), wide, y(share))
        words(pen, said, pen.width, max(y(share) + 4, 9), 10.5, ASH, align="right")
    stroked(pen, INK, 1.2)
    pen.line(0, high, wide, high)
    for tens in (-4, -3, -2, -1):
        stroked(pen, INK, 1.2)
        pen.line(x(10.0 ** tens), high, x(10.0 ** tens), high + 5)
        words(pen, f"{10.0 ** tens:g}" if tens > -4 else "0.0001", x(10.0 ** tens), high + 18, 10.5, ASH, align="right" if tens == -1 else "center")
    words(pen, "(columns * time_step) ** 2 / iterations", 0, high + 38, 10.5, ASH, face=kit.MONO)
    points = np.array([((columns * step) ** 2 / rounds, over) for columns, rounds, step, over in found])
    level = float(np.median(points[:, 1] / points[:, 0]))
    ends = np.array([10 ** -4.2, 10 ** -1.05])
    stroked(pen, RED, 1.6)
    through(pen, [(x(end), y(end * level)) for end in ends])
    for (columns, _, step, _), (at, over) in zip(found, points):
        pen.fill(INK if round(1 / step) == 120 else CELL)
        pen.stroke(INK)
        pen.stroke_width(1.4)
        pen.stroke_dasharray([])
        pen.circle(x(at), y(over), {9: 3.4, 17: 5, 33: 7}[columns])
    words(pen, "the size is the columns; hollow: another step", 0, high + 54, 10.5, ASH)


# What it is held by.

CELLS = 7.0


def threads(columns: int, rows: int, pins: tuple[int, ...], narrow: float, iterations: int = 16) -> Points:
    """A cloth that pulls and never pushes, its pins drawn nearer to each other than they are in the weave."""
    body = physics.cloth(0, 0, (columns - 1) * CELLS, (rows - 1) * CELLS, columns=columns, rows=rows, pins=pins, iterations=iterations)
    body.lengths[:, 0] = 0
    body.positions[:, 0] *= narrow
    return body


def hangs(body: Points, columns: int, across: float = 0.0, seconds: float = 3.0) -> Array:
    """Where it has come to hang, in a wind across it if there is one, rows x columns."""
    body.step(seconds, physics.gravity(PULL), physics.drag(2.4), lambda places, speeds: (across, 0))
    return body.positions.reshape(-1, columns, 2)


def shown(grid: Array, pins: Array | list, columns: int, height: float = 236, whole: Array | None = None, color: str = INK, down: float = 22.0, left: float | None = None) -> Element:
    def paint(pen: Graphics) -> None:
        middle = (grid[..., 0].min() + grid[..., 0].max()) / 2
        pen.translate(pen.width / 2 - middle if left is None else left, down)
        pens.cloth(pen, grid, CELLS, whole=whole)
        filled(pen, color)
        pen.instances(BALL, grid.reshape(-1, 2)[pins], scale=3.6)
    return well(paint, "auto", height)


def stiffen(body: Points, columns: int, rows: int) -> None:
    """Links across the corners of every cell, so weak that they only keep it from closing."""
    index = np.arange(columns * rows).reshape(rows, columns)
    body.connect(np.r_[index[:-1, :-1].ravel(), index[:-1, 1:].ravel()], np.r_[index[1:, 1:].ravel(), index[1:, :-1].ravel()], 2 ** 0.5 * CELLS, stiffness=0.002)


def pinned() -> Element:
    columns, rows = 28, 20
    made = []
    for said, pins, narrow, caption in (
            ("pins=(13,)", (13,), 1.0, "Held by one point it closes to a line, since a net of threads has nothing that keeps a fold open."),
            ("pins=(13,), and the diagonals", (13,), 1.0, "A second set of links across every cell, at a stiffness of 0.002, and the same cloth stands open in its folds."),
            ("pins=(0, 27)", (0, 27), 0.7, "Between two that are nearer than the cloth is wide it hangs in a swag."),
            ("pins=(0, 9, 18, 27)", (0, 9, 18, 27), 0.78, "Three swags, and a fold from every pin down to the hem."),
            ("pins=range(28)", tuple(range(28)), 1.0, "All along the edge at its full width: there is nothing to fold.")):
        body = threads(columns, rows, pins, narrow)
        if "diagonals" in said:
            stiffen(body, columns, rows)
        made.append(kit.figure(shown(hangs(body, columns, across=14.0), list(pins), columns, height=262), code=said, caption=caption))
    return kit.comparison(*made)


# What a cut does.

def whole_cells(body: Points, columns: int, rows: int) -> Array:
    """Which cells still have their four threads."""
    side = np.zeros((rows, columns, 2), dtype=bool)
    first, second = np.sort(body.links, axis=1).T
    side[first // columns, first % columns, (second - first != 1).astype(int)] = True
    return (side[:-1, :-1, 0] & side[1:, :-1, 0] & side[:-1, :-1, 1] & side[:-1, 1:, 1]).ravel()


def slit(body: Points, columns: int, at: int, below: int) -> None:
    """Cuts the threads that go across from one column to the next, from a row on down."""
    first, second = np.sort(body.links, axis=1).T
    body.disconnect((second - first == 1) & (first % columns == at) & (first // columns >= below))


RIPS, DRAWN, SNIP = 1.12, 50.0, 6                # how far a thread across can be drawn out, how fast each hand goes, and how many rows a snip is
MOMENTS, SEVEN = (0.0, 0.6, 0.9, 1.2), (0, 4, 8, 11, 15, 19, 23)


def ripped(columns: int, rows: int, at: int) -> list[tuple]:
    """A sheet snipped at the hem and drawn apart by two hands: how it lies, its whole cells, the hands and what is gone, at some moments."""
    body = threads(columns, rows, SEVEN, 0.9, iterations=30)
    body.step(1.5, physics.gravity(PULL), physics.drag(2.4))
    slit(body, columns, at, rows - SNIP)
    foot = np.arange(columns * rows).reshape(rows, columns)[-2:]
    left, right = foot[:, at - 2:at + 1].ravel(), foot[:, at + 1:at + 4].ravel()
    hands, ways = np.r_[left, right], np.r_[np.full(len(left), -DRAWN), np.full(len(right), DRAWN)]
    body.pinned[hands] = True                   # a hand is points that stay where they are put, and are put farther on at every step
    start, held, woven, found = body.time, body.positions[hands, 0].copy(), len(body.links), []
    for moment in MOMENTS:
        while body.time < start + moment - 1e-9:
            body.positions[hands, 0] = held + ways * (body.time - start)
            body.step(body.time_step, physics.gravity(PULL), physics.drag(2.4))
            is_across = np.abs(body.links[:, 1] - body.links[:, 0]) == 1
            body.disconnect(is_across & (stretch(body) > RIPS))
        found.append((body.positions.reshape(-1, columns, 2).copy(), whole_cells(body, columns, rows), hands, woven - len(body.links)))
    return found


def cut() -> Element:
    columns, rows, pins = 24, 24, (0, 11, 23)
    made = []
    for said, is_cut, caption in (("whole", False, "A wind from the left, and three pins."), ("disconnect(...)", True, "Eighteen threads are gone. Their load goes round the end of the slit, which opens by itself.")):
        body = threads(columns, rows, pins, 0.8)
        if is_cut:
            slit(body, columns, 11, 6)
        grid = hangs(body, columns, across=150.0)
        made.append(kit.figure(shown(grid, list(pins), columns, whole=whole_cells(body, columns, rows), left=24), code=said, caption=caption))
    said = ("A snip at the hem, and a hand on either side of it that draws away.", "A thread across that is an eighth too long goes, and its load is the next one's.",
            "So the rip runs up along one thread, faster as it goes.", "At the top it takes a pin out of the cloth.")
    for moment, (grid, whole, hands, gone), caption in zip(MOMENTS, ripped(columns, rows, 11), said):
        def paint(pen: Graphics, grid=grid, whole=whole, hands=hands) -> None:
            pen.translate((pen.width - 145) / 2, 22)
            pens.cloth(pen, grid, CELLS, whole=whole)
            filled(pen, INK)
            pen.instances(BALL, grid[0, list(SEVEN)], scale=3.2)
            filled(pen, RED)
            pen.instances(BALL, grid.reshape(-1, 2)[hands], scale=2.6)
        made.append(kit.figure(well(paint, "auto", 236), code=f"{moment:g} s, {gone} gone", caption=caption))
    return kit.comparison(*made)


# Rods and threads.

SWIRL = physics.wind(160, frequency=0.008, seed=2)


def rods() -> Element:
    made, larger = [], 1.25
    for code, is_rods, caption in (("cloth(...)", True, "As it comes: every link holds both ways, so what is drawn together can only shear, and at the hem it jams."), ("cloth.lengths[:, 0] = 0", False, "The shortest that a link may be is nothing, so it is a thread, and the cloth falls.")):
        body = threads(24, 17, (0, 11, 23), 0.66)
        if is_rods:
            body.lengths[:, 0] = CELLS
        body.step(3.0, physics.gravity(PULL), physics.drag(2.4), lambda places, speeds: SWIRL(places, speeds) + (60, 0))

        def paint(pen: Graphics, body=body) -> None:
            pen.translate((pen.width - larger * np.ptp(body.positions[:, 0])) / 2 - larger * body.positions[:, 0].min(), 14)
            pen.scale(larger, larger)
            stroked(pen, INK, 0.8)
            pen.lines(body.positions[body.links])
            filled(pen, INK)
            pen.instances(BALL, body.positions[body.pinned], scale=3.4)
        made.append(kit.figure(well(paint, "auto", 196), code=code, caption=caption))
    return box(*made, gap=16)


def cloths() -> list[Element]:
    crossed, line = gives()
    return [kit.columns(crossed, line, rods(), spans=(6, 3, 3)), pinned(), cut()]
