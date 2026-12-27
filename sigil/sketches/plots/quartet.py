"""Francis Anscombe's four sets (1973): one summary, four shapes. A fifth goes from each to the next and keeps the summary on the way."""

from typing import NamedTuple

import numpy as np

from sigil import kit
from sigil.elements import Element
from sigil.motion import clamp, ease
from sigil.plot import axis, bars, dots, line, plot
from sigil.signals import computed

from plots.worlds import FAINT, INK, RULE

ALONG = [10, 8, 13, 9, 11, 14, 6, 4, 12, 7, 5]
SETS = [
    (ALONG, [8.04, 6.95, 7.58, 8.81, 8.33, 9.96, 7.24, 4.26, 10.84, 4.82, 5.68]),
    (ALONG, [9.14, 8.14, 8.74, 8.77, 9.26, 8.10, 6.13, 3.10, 9.13, 7.26, 4.74]),
    (ALONG, [7.46, 6.77, 12.74, 7.11, 7.81, 8.84, 6.08, 5.39, 8.15, 6.42, 5.73]),
    ([8, 8, 8, 8, 8, 8, 8, 19, 8, 8, 8], [6.58, 5.76, 7.71, 8.84, 8.47, 7.04, 5.25, 12.50, 5.56, 7.91, 6.89]),
]
SETS = [np.array(sorted(zip(*each)), dtype=float).T for each in SETS]
SAYS = "A line, and what is scattered about it.", "A curve. The line is no answer to it.", "A line, and one that is not of it.", "One far point has made the line."
STAYS, GOES = 1.6, 2.4                          # seconds at each set, and on the way to the next
EASED = ease("cubic-in-out")


class Summary(NamedTuple):
    mean_x: float
    mean_y: float
    spread_x: float
    spread_y: float
    together: float
    slope: float

    @property
    def foot(self) -> float:
        return self.mean_y - self.slope * self.mean_x


def summed(x: np.ndarray, y: np.ndarray) -> Summary:
    spread = np.cov(x, y)
    return Summary(x.mean(), y.mean(), spread[0, 0], spread[1, 1], spread[0, 1] / np.sqrt(spread[0, 0] * spread[1, 1]), spread[0, 1] / spread[0, 0])


KEPT = summed(*SETS[0])


def between(before: np.ndarray, after: np.ndarray, share: float) -> np.ndarray:
    """The points on the way from one set to another, moved so that the summary stays what it is.

    What is left of y once the line is taken away is made to have nothing to do with x, and as large as it was.
    """
    x, y = before + (after - before) * share
    x = KEPT.mean_x + (x - x.mean()) * np.sqrt(KEPT.spread_x / np.var(x, ddof=1))
    now = summed(x, y)
    left = y - now.foot - now.slope * x
    left *= np.sqrt(KEPT.spread_y * (1 - KEPT.together ** 2) / np.var(left, ddof=1))
    return np.array([x, KEPT.foot + KEPT.slope * x + left])


def leg(time: float) -> tuple[int, float]:
    """Which set it set out from, and how far it has come to the next."""
    number, gone = divmod(time, STAYS + GOES)
    return int(number) % len(SETS), EASED(clamp((gone - STAYS) / GOES))


def walked(start: int, share: float) -> np.ndarray:
    return between(SETS[start], SETS[(start + 1) % len(SETS)], share)


# The way each of the eleven goes, from each set to the next.
WAYS = [np.array([walked(start, share / 40) for share in range(41)]).transpose(2, 0, 1).tolist() for start in range(len(SETS))]


def cloud(points: np.ndarray) -> list:
    """The line fitted to the points, a stem from it to each, and the points."""
    made = summed(*points)
    on = lambda x: made.foot + made.slope * x
    pairs = [tuple(map(float, pair)) for pair in points.T]
    return [bars(pairs, base=lambda pair: on(pair[0]), width=1, fill=FAINT), line([(3, on(3)), (20, on(20))], stroke=INK, stroke_width=1), dots(pairs, radius=3.4, fill=INK)]


def picture(*layers) -> Element:
    return plot(axis("x", ticks=(5, 10, 15, 20), stroke=RULE), axis("y", ticks=(4, 8, 12), stroke=RULE, line=False, grid=True), *layers, x=(3, 20), y=(2.4, 13.4), height=210, font_size=10)


def figures(points) -> list:
    """Six figures, to as many places as all four sets share."""
    at = (lambda pick: computed(lambda: pick(summed(*points())))) if callable(points) else (lambda pick: pick(summed(*points)))
    return [("mean of x, of y", at(lambda one: f"{one.mean_x:.2f}, {one.mean_y:.2f}")), ("variance of x, of y", at(lambda one: f"{one.spread_x:.1f}, {one.spread_y:.1f}")),
            ("correlation", at(lambda one: f"{one.together:.2f}")), ("line", at(lambda one: f"{one.foot:.1f} + {one.slope:.2f} x"))]


def stage(time) -> list[Element]:
    walking = computed(lambda: walked(*leg(time())))
    set_out = computed(lambda: leg(time())[0])
    ways = computed(lambda: [line(way, stroke=RULE, stroke_width=1) for way in WAYS[set_out()]])
    moving = computed(lambda: cloud(walking()))
    return [kit.section("Four sets, one summary", kit.comparison(
        *(kit.figure(picture(cloud(points)), kit.table(figures(points)), label=f"Set {number}", caption=says) for number, (points, says) in enumerate(zip(SETS, SAYS), 1)),
        kit.figure(picture(ways, moving), kit.table(figures(walking)), label="From one to the next", caption="The points travel and the figures stand still. They are worked out anew in every frame.")),
        note="Eleven pairs each, by Francis Anscombe, 1973. No figure under them tells one from another.")]
