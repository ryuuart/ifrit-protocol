"""The tide at a quay that was made up for these pages: how high the water stands at any hour, and when it turns.

Two waves are laid over one another, the moon's, which comes round in half a
lunar day, and the sun's, which comes round in twelve hours. Every time and
every height in the texts, the tables and on the clock is worked out of them.
"""

from functools import cache
from math import cos, hypot, sin, tau

from sigil import Graphics

MOON, SUN = 12.4206, 12.0                       # the hours from one high water of each to its next
MEAN, OF_THE_MOON, OF_THE_SUN = 2.6, 1.9, 0.7   # metres; the mean is the two waves together, so that the lowest tide is at 0
HIGHEST = MEAN + OF_THE_MOON + OF_THE_SUN
AT_THE_MOON, AT_THE_SUN = 5.35, 4.1             # the hour of the first high water of each


def height(hour: float) -> float:
    """How high the water stands, in metres over the lowest tide there is."""
    return MEAN + OF_THE_MOON * cos(tau * (hour - AT_THE_MOON) / MOON) + OF_THE_SUN * cos(tau * (hour - AT_THE_SUN) / SUN)


def _rising(hour: float) -> float:
    return -OF_THE_MOON / MOON * sin(tau * (hour - AT_THE_MOON) / MOON) - OF_THE_SUN / SUN * sin(tau * (hour - AT_THE_SUN) / SUN)


def turns(start: float, end: float) -> list[tuple[float, bool]]:
    """Each hour between two at which the water turns, and whether it is high then."""
    found = []
    for quarter in range(int((end - start) * 4)):
        low, high = start + quarter / 4, start + (quarter + 1) / 4
        rose = _rising(low) > 0
        if rose == (_rising(high) > 0):
            continue
        for _ in range(30):
            middle = (low + high) / 2
            low, high = (middle, high) if (_rising(middle) > 0) == rose else (low, middle)
        found.append((low, rose))
    return found


@cache
def _about(day: int) -> list[tuple[float, bool]]:
    return turns(24 * day - 12, 24 * day + 36)


def share(hour: float) -> float:
    """How far round from high water to high water the tide is: 0 where it is high, and a half where it is low."""
    known = _about(int(hour // 24))
    (before, was_high), (after, _) = next(pair for pair in zip(known, known[1:]) if pair[0][0] <= hour < pair[1][0])
    return (0 if was_high else 0.5) + 0.5 * (hour - before) / (after - before)


def clock(hour: float) -> str:
    """An hour of any day as the hour and minute of its own."""
    minutes = round(hour * 60) % 1440
    return f"{minutes // 60:02}:{minutes % 60:02}"


def later() -> int:
    """How many minutes later tomorrow's first high water comes than today's."""
    return round(60 * (turns(24, 48)[0][0] - 24 - turns(0, 24)[0][0]))


def curve(pen: Graphics) -> None:
    """The water through one day, in the color and the type the drawing stands in, each high water with its hour.

    A drawing is filled with the color it stands in and stroked in black, and a pen has no word for that color. So every line
    here is a shape that is filled.
    """
    size = pen.height / 6
    top, foot = 1.5 * size, pen.height - 1.5 * size

    def at(hour: float) -> tuple[float, float]:
        return pen.width * hour / 24, foot - (foot - top) * height(hour) / HIGHEST

    pen.no_stroke()
    thin, thick = size / 14, size / 7
    pen.rect(0, foot - thin / 2, pen.width, thin)
    for hour in range(0, 25, 3):
        x = min(max(at(hour)[0], thin / 2), pen.width - thin / 2)
        pen.rect(x - thin / 2, foot, thin, size / (3 if hour % 6 else 1.8))
    line = [at(step / 8) for step in range(193)]
    upper, lower = [], []
    for step, (x, y) in enumerate(line):
        (left, before), (right, after) = line[max(step - 1, 0)], line[min(step + 1, 192)]
        long = hypot(right - left, after - before)
        off = (after - before) / long * thick / 2, (left - right) / long * thick / 2
        upper.append((x + off[0], y + off[1]))
        lower.append((x - off[0], y - off[1]))
    pen.polygon(upper + lower[::-1])
    pen.text_style(font_size=size * 0.92, font_variant_numeric="tabular-nums")
    pen.text_align("center")
    for hour in (6, 12, 18):
        pen.text(f"{hour}", at(hour)[0], foot + 1.45 * size)
    for hour, high in turns(0, 24):
        x, y = at(hour)
        if high:
            pen.circle(x, y, size / 5)
            pen.text(clock(hour), x, y - size / 2.2)
