"""Time as a number like another: seven hours side by side, all of a day in one picture, and how well the shadow keeps the hour."""

import numpy as np

from sigil import io, kit
from sigil.elements import Element, box, image, text

from shaders.dial import DAY, OVERHEAD, dial, taken
from shaders.hero import clocked

FIRST, LAST = 5, 19
SIDE = 177
ROWS = 7000


def _edges(hours: list[float]) -> list[float]:
    """Where on the ring the outer edge of the shadow lies at each of some hours, by looking down a picture of that column."""
    found = []
    for hour in hours:
        column = taken(dial(DAY, first=FIRST, last=LAST, at=hour, dark="black", pale="white"), 1, ROWS, ratio=1)
        lit = io.to_array(column)[:, 0, 0] > 127
        dark = np.flatnonzero(~lit)
        # Before noon the shadow's outer edge is its earlier one on the ring, and after noon its later one.
        edge = dark[0] if hour < 12 else dark[-1] + 1
        found.append(FIRST + (LAST - FIRST) * edge / ROWS)
    return found


def _apart(told: float, read: float) -> str:
    seconds = round((read - told) * 3600)
    return "none" if not seconds else f"{seconds:+d} s"


def section() -> list[Element]:
    plans = [kit.figure(image(taken(dial(OVERHEAD, hour=hour, across=0.74, exposure=1.0), SIDE, SIDE), width=SIDE, height=SIDE),
                        code=f"hour={hour}") for hour in (6, 8, 10, 12, 14, 16, 18)]
    whole = taken(dial(DAY, first=FIRST, last=LAST, at=-1, dark=kit.PALETTE.figure, pale=kit.PALETTE.cell), 880, 440)
    hours = [6.5, 8, 9.6, 11, 13, 14.5, 16.4, 17.75]
    marks = [((each - FIRST) / (LAST - FIRST), f"{each}") for each in range(6, 19)]
    beside = [text(f"{each}", classes="caption", position="absolute", right=0, top=440 * (each - FIRST) / (LAST - FIRST) - 7)
              for each in range(6, 19, 2)]
    return [
        kit.comparison(*plans),
        kit.columns(
            box(box(box(*beside, width=20, height=440, position="relative"), image(whole, width=880, height=440), flex_direction="row", gap=6),
                kit.timeline(marks, margin_left=26, margin_top=4), gap=0),
            box(text("The same function, with its hour taken from uv.x. Down the picture lies the ring of the hours, and black is where "
                     "the sun is hidden from it. Each column is what one of the seven above has on its ring.", font_size=13),
                text("The outer edge is a straight line from corner to corner: at every hour it lies at that hour. The hours are cut by "
                     "one line of the program, hour_at, and the shadow is found by going toward the sun from there, past solid brass that has never "
                     "heard of it. The white ovals are the sun through the holes in the style.", classes="caption"),
                kit.table([(clocked(hour), clocked(edge), _apart(hour, edge)) for hour, edge in zip(hours, _edges(hours))],
                          heads=("the program is told", "the shadow says", "apart")),
                text(f"Read from a column {ROWS:,} pixels high, one to each {(LAST - FIRST) * 3600 / ROWS:.1f} seconds.", classes="caption"),
                gap=14),
            spans=(8, 4)),
    ]
