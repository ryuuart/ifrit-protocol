"""Time as a number like another: seven hours side by side, all of a day in one picture, and how well the shadow keeps the hour."""

import numpy as np

from sigil import io, kit
from sigil.elements import Element, box, image, text

from shaders.dial import DAY, OVERHEAD, dial, taken
from shaders.hero import clocked

FIRST, LAST = 5, 19
SIDE = 177
LABELS, DAY_WIDE, DAY_HIGH = 26, 874, 440      # the hours beside the picture of the day, and the picture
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
    shown = 6, 8, 10, 12, 14, 16, 18
    plans = [kit.figure(image(taken(dial(OVERHEAD, hour=hour, across=0.74, exposure=1.0), SIDE, SIDE), width=SIDE, height=SIDE),
                        code=f"hour={hour}") for hour in shown]
    whole = taken(dial(DAY, first=FIRST, last=LAST, at=-1, dark=kit.PALETTE.figure, pale=kit.PALETTE.cell), DAY_WIDE, DAY_HIGH)
    hours = [6.5, 8, 9.6, 11, 13, 14.5, 16.4, 17.75]
    marks = [((each - FIRST) / (LAST - FIRST), f"{each}") for each in range(6, 19)]
    beside = [text(f"{each}", classes="caption", position="absolute", left=0, top=DAY_HIGH * (each - FIRST) / (LAST - FIRST) - 7)
              for each in range(6, 19, 2)]
    # The picture and the hours under it stand in one box, so they begin and end together.
    chart = box(*beside, box(image(whole, width=DAY_WIDE, height=DAY_HIGH), kit.timeline(marks, width=DAY_WIDE, margin_top=4)),
                position="relative", padding_left=LABELS)
    return [
        kit.comparison(*plans),
        kit.columns(
            chart,
            box(text("One picture of a whole day. The program takes the hour from uv.x, so time runs from left to right. Down the side is "
                     "the ring of the hours, and black is where the shadow lies on it. The seven dials above are the columns at "
                     f"{', '.join(map(str, shown[:-1]))} and {shown[-1]} o’clock.", font_size=13),
                text("The outer edge of the shadow runs straight from corner to corner: at every hour it lies on the line of that hour. "
                     "Nothing in the program makes them agree but the geometry. One formula cuts the lines, hour_at, and the shadow is "
                     "found another way, by going from the brass toward the sun until something is in the way. The white ovals are "
                     "sunlight through the holes in the style.", classes="caption"),
                kit.table([(clocked(hour), clocked(edge), _apart(hour, edge)) for hour, edge in zip(hours, _edges(hours))],
                          heads=("hour given to the program", "hour read off the shadow", "apart")),
                text(f"Read from a column {ROWS:,} pixels high, in which one "
                     f"pixel is {(LAST - FIRST) * 3600 / ROWS:.1f} seconds.", classes="caption"),
                gap=14),
            spans=(8, 4)),
    ]
