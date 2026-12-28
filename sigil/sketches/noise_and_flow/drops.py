"""What becomes of a float: two let go together, one that is carried and one that is only pushed, and how large a step may be."""

from functools import cache
from math import tau

import numpy as np

from sigil import Frame, Graphics, kit, physics, scales, use_frame
from sigil.elements import Element
from sigil.plot import label, rules
from sigil.signals import signal

from .survey import eye, high_water
from .symbols import ON
from .field import HEIGHT, HOURS, MILE, WIDTH
from .headings import HIGH, MARGIN, WAYS, WIDE
from .pen import ASH, CELL, DOT, FAINT, INK, PAPER, RED, broken, filled, lines, pictured, stroked, words
from .sea import sea
from .streams import followed

METRES = 1852 / MILE                            # to a unit of the chart
HAND = 0.2                                      # metres between the two of a pair
TIDES = 12                                      # how long a pair is followed
OFTEN = 24                                      # steps an hour

APART = 5.2                                     # units between the floats that are carried and pushed
ANSWERS = 0.7                                   # how fast a float takes up the speed of the water: the share of the difference, a second
LAP = 15.0                                      # seconds until they are let go anew
METHODS = ("euler", "midpoint", "fourth order")


# Two at once.


@cache
def pairs() -> tuple[dict[str, tuple[np.ndarray, np.ndarray]], float]:
    """The tracks of three pairs a hand's breadth apart, with the distance of each pair in metres, and how far apart two are that begin as one."""
    starts = {"in the eddy": np.add(eye(), (34.0, 0.0)), "in the stream": np.array([415.0, 452.0]), "by the dead point": np.array([665.0, 279.0])}
    along = np.array([HAND / METRES, 0])
    places = np.concatenate([[start, start + along] for start in starts.values()])
    hours = TIDES * HOURS
    steps = round(hours * OFTEN)
    went = followed(sea().velocity, places, 0.0, hours, steps, every=OFTEN // 4)
    again = followed(sea().velocity, places[2:3], 0.0, hours, steps, every=OFTEN // 4)
    kept = {name: (went[:, 2 * index:2 * index + 2], np.hypot(*(went[:, 2 * index] - went[:, 2 * index + 1]).T) * METRES) for index, name in enumerate(starts)}
    return kept, float(np.abs(again[:, 0] - went[:, 2]).max())


COLORS = {"in the eddy": INK, "in the stream": "#8d877a", "by the dead point": RED}


def within(track: np.ndarray) -> np.ndarray:
    """A track up to where it leaves the chart, past which there is no stream to go by."""
    off = (track < 4).any(axis=-1) | (track > (WIDTH - 4, HEIGHT - 4)).any(axis=-1)
    return track[: int(off.argmax()) if off.any() else len(track)]


def two_at_once() -> Element:
    kept, _ = pairs()

    def draw(pen: Graphics) -> None:
        pen.scale(pen.width / WIDTH)
        filled(pen, "#cdc7b8", "evenodd")
        lines(pen, high_water(), closed=True)
        stroked(pen, INK, 1.6)
        lines(pen, high_water(), closed=True)
        stroked(pen, INK, 2.0, (ON, 5))
        lines(pen, sea().islands, closed=True)
        for name, (went, _) in kept.items():
            for one in (0, 1):
                track = within(went[:, one])
                stroked(pen, COLORS[name], 3)
                pen.polygon(track, closed=False)
                filled(pen, COLORS[name])
                pen.circle(*track[-1], 9)
            stroked(pen, INK, 2.4)
            pen.fill(PAPER)
            pen.circle(*went[0, 0], 8)
    return kit.figure(pictured(draw, 560 * HEIGHT / WIDTH), label="Two at once, a hand's breadth apart", code="followed(sea.velocity, places, 0, hours)",
                      caption="Three pairs on the chart, each let go at a ring and followed for twelve tides. At this size each pair is one line. How far the two of it are apart is told beside it. The land has a dotted line where it ends at low water.")


def how_far_apart() -> Element:
    kept, same = pairs()
    series = {}
    for name, (went, apart) in kept.items():
        count = min(len(within(went[:, one])) for one in (0, 1))
        series[name] = [(index / 4 / HOURS, max(float(value), 0.01)) for index, value in enumerate(apart[:count])][::3]
    red = series["by the dead point"]
    said = f"{red[-1][1] / 1852:.1f} miles" if red[-1][1] > 1852 else f"{red[-1][1]:.0f} metres"
    most, least = (max(value for _, value in series[name]) for name in ("in the eddy", "in the stream"))
    names_at = {name: rows[int(len(rows) * share)][0] for (name, rows), share in zip(series.items(), (0.75, 0.6, 0.5))}
    return kit.figure(kit.chart(series, rules(y=[HAND], stroke=FAINT, stroke_width=0.8), label("a hand's breadth", TIDES, HAND, text_align="right", offset=(0, -6), color=ASH),
                                x=(0, TIDES), y=scales.log((0.05, 2000)), y_ticks={0.1: "10 cm", 1: "1 m", 10: "10 m", 100: "100 m", 1000: "1 km"},
                                x_ticks={0: "0", 3: "3", 6: "6", 9: "9", 12: "12 tides"}, marked="by the dead point", names_at=names_at, height=560 * HEIGHT / WIDTH - 24),
                      label="How far apart they are", code="hypot(*(one - other).T)",
                      caption=f"In the eddy they stay within {most:.1f} metres of each other through all twelve tides, and in the stream within {least:.1f}. The third pair goes by the dead point, where four streams meet and part, and its distance is multiplied each tide by {(red[-1][1] / HAND) ** (1 / red[-1][0]):.1f}, and is {said} at the last. "
                              f"Two let go at the same place and the same moment are {same:g} metres apart for ever: nothing here is chance.")


# Carried, or pushed.


CELLS = (20, 14)


def uneven(places: np.ndarray) -> float:
    """How unevenly some places lie over a picture: the spread of the count in a cell over its mean, 0 for a grid and 1 for chance."""
    counts, _, _ = np.histogram2d(*places.T, bins=CELLS, range=((0, WIDE), (0, HIGH)))
    return float(counts.var() / max(counts.mean(), 1e-9))


def carried_or_pushed() -> tuple[Element, Element]:
    """The same floats in the same water, whose velocity is once theirs and is once only what pulls on them."""
    start = np.stack(np.meshgrid(np.arange(-MARGIN + 3, WIDE + MARGIN, APART), np.arange(-MARGIN + 3, HIGH + MARGIN, APART)), axis=-1).reshape(-1, 2)
    start = start + np.random.default_rng(4).uniform(-2.4, 2.4, start.shape)
    way = WAYS[1]
    water = lambda places, _: 0.7 * way.velocity(places, 0.0)
    state = {"carried": start, "pushed": physics.Points(start), "time": 0.0}
    shown = signal(0)

    @use_frame(time_step=1 / 30)
    def go(frame: Frame) -> None:
        state["time"] += 1 / 30
        if state["time"] > LAP:
            state.update(carried=start, pushed=physics.Points(start), time=0.0)
        state["carried"] = followed(water, state["carried"], 0.0, 1 / 30, 1)[-1]
        # The same water as a force: what it pulls with is how much faster it goes than the float.
        state["pushed"].step(1 / 30, lambda places, _: ANSWERS * water(places, None), physics.drag(ANSWERS))
        shown.set(shown.peek() + 1)

    def places(which: str) -> np.ndarray:
        shown()
        return state["carried"] if which == "carried" else state["pushed"].positions

    def drawing(which: str, color: str):
        def draw(pen: Graphics) -> None:
            here = places(which)
            here = here[((here > -3) & (here < (WIDE + 3, HIGH + 3))).all(axis=1)]
            filled(pen, color)
            pen.instances(DOT, here, scale=1.25)
            filled(pen, CELL)
            pen.rect(4, HIGH - 24, 92, 20)
            words(pen, f"uneven by {uneven(here):.1f}", 10, HIGH - 10, 10.5, INK, 700)
        return draw
    return (kit.figure(pictured(drawing("carried", INK), HIGH), label="Carried", code="places += step * water(places)",
                       caption="The speed of the water is the float's own. After a quarter of a minute they still lie more evenly than chance would lay them, which is uneven by 1."),
            broken(pictured(drawing("pushed", INK), HIGH), label="Only pushed", code="Points.step(delta, 0.7 * water, drag(0.7))",
                   caption="The same water given as a force. A float that is heavy is late in every bend and is thrown out of it, so the eddies empty and they crowd between."))


# How large a step.


@cache
def round_about(method: str, step: float, turns: float = 10.0) -> np.ndarray:
    """A float in water that turns like a wheel, by one way of taking a step, in turns of the wheel."""
    way = lambda place: np.array([-place[1], place[0]])
    place, kept = np.array([1.0, 0.0]), [np.array([1.0, 0.0])]
    for _ in range(round(turns * tau / step)):
        first = way(place)
        if method == "euler":
            place = place + step * first
        elif method == "midpoint":
            place = place + step * way(place + step / 2 * first)
        else:
            second = way(place + step / 2 * first)
            third = way(place + step / 2 * second)
            place = place + step / 6 * (first + 2 * second + 2 * third + way(place + step * third))
        kept.append(place)
    return np.array(kept)


def the_step() -> tuple[Element, Element]:
    large = 0.5

    def draw(pen: Graphics) -> None:
        pen.translate(pen.width / 2, HIGH / 2)
        reach = 38.0
        stroked(pen, FAINT, 1)
        pen.circle(0, 0, reach)
        for method, color, width in (("euler", RED, 1.6), ("midpoint", "#8d877a", 1.0), ("fourth order", INK, 1.6)):
            track = round_about(method, large) * reach
            track = track[: int(np.argmax(np.hypot(*track.T) > 300)) or len(track)]
            stroked(pen, color, width)
            pen.polygon(track, closed=False)
            filled(pen, color)
            pen.instances(DOT, track, scale=1.7)
    steps = (0.5, 0.2, 0.1, 0.05)

    def far(method: str, step: float) -> str:
        reached = float(np.hypot(*round_about(method, step)[-1]))
        return f"{reached:,.0f}" if reached > 100 else f"{reached:.3f}"
    rows = [(f"{step:g}", *(far(method, step) for method in METHODS)) for step in steps]
    return (kit.figure(pictured(draw, HIGH), label="How large a step", code="step = 0.5", caption="Round and round in water that turns like a wheel, twelve steps to a turn. In red by the speed at the start of each step, in grey by the speed at its middle, in ink by four of them."),
            kit.figure(kit.table(rows, heads=("step", *METHODS), marked=0, font_size=12), label="Where ten turns end", code="1.000 is where they began",
                       caption="The first ends outside the circle at every step there is. The sheet goes by the second, whose fault is an eighth as large when the step is half as long."))


def section() -> list[Element]:
    return [kit.columns(two_at_once(), how_far_apart(), spans=(5, 7)), kit.comparison(*carried_or_pushed(), *the_step())]
