"""Six ways to keep what arrived, crossed with six ways it arrives, and where each parts from what it would show had
nothing gone wrong on the way.

A keeping is a function: it is given what has arrived by now, in the order it came, and answers what the wall shows.

    def newest_made(heard, now):
        return max(heard, key=lambda one: one.made).value

An arrival is one too: it is given the messages in the order they were made, and says when each of them comes. All
six are given the same four seconds of one signal, with one spike in it that lasts a two hundredth of a second.

EDIT THESE FIRST
  KEEPINGS: a line more is a row more, with what it is right for.
  ARRIVALS: a line more is a column more.
  truth: the signal itself.
"""

from collections.abc import Callable
from itertools import groupby
from math import exp, sin, tau
from random import Random
from typing import NamedTuple

from sigil import Graphics, kit
from sigil.elements import Element, canvas

LASTS, SPIKE = 4.0, 1.905
FRAME, WAY = 1 / 60, 2 / 60             # what is heard is shown a frame at a time, and all of it is this long on its way
OFTEN, BURST = 0.1, (1.6, 2.2, 0.005)   # seconds from one message to the next, and in a burst: from, to and how close
STALE = 2.5 * OFTEN                     # with nothing heard for so long, what is shown says that it is as of then
BEHIND = 0.35                           # how far behind the one plays that joins the dots
WRONG = 0.08                            # how far apart the two may be, as a share of the height, before it is drawn as wrong


class One(NamedTuple):
    made: float
    value: float
    comes: float = 0


def truth(at: float) -> float:
    return 0.36 + 0.17 * sin(tau * at / 2.9 + 0.4) + 0.06 * sin(tau * at / 0.9) + 0.42 * exp(-((at - SPIKE) / 0.002) ** 2)


def every(seconds: float, begins: float = 0, ends: float = LASTS) -> list[float]:
    return [begins + step * seconds for step in range(round((ends - begins) / seconds))]


# How they arrive.

def steady(made: float, chance: Random) -> list[float]:
    return [made + WAY]


def some_lost(made: float, chance: Random) -> list[float]:
    return [] if chance.random() < 0.3 else [made + WAY]


def out_of_order(made: float, chance: Random) -> list[float]:
    return [made + WAY + (0.25 if chance.random() < 0.4 else 0)]


def twice(made: float, chance: Random) -> list[float]:
    return [made + WAY, made + WAY + 0.35] if chance.random() < 0.4 else [made + WAY]


def silence(made: float, chance: Random) -> list[float]:
    return [made + WAY] if made < 2.45 else []


ARRIVALS = {"steady": steady, "a burst": steady, "some lost": some_lost, "out of order": out_of_order, "twice": twice, "silence": silence}


def arrive(name: str) -> tuple[list[One], list[One]]:
    """What was made, and what of it came, in the order it did."""
    chance = Random(4)
    times = sorted({*every(OFTEN), *(every(BURST[2], *BURST[:2]) if name == "a burst" else ()), round(SPIKE, 3)})
    made = [One(at, truth(at)) for at in times]
    return made, sorted((one._replace(comes=comes) for one in made for comes in ARRIVALS[name](one.made, chance)), key=lambda one: one.comes)


# How they are kept.

def newest_come(heard, now):
    return heard[-1].value


def newest_made(heard, now):
    return max(heard, key=lambda one: one.made).value


def highest(heard, now):
    return max(one.value for one in heard)


def every_one(heard, now):
    return {one.made: one.value for one in heard}


def how_many(heard, now):
    return len({one.made for one in heard})


def a_little_behind(heard, now):
    at, known = now - BEHIND, sorted(heard)
    for one, other in zip(known, known[1:]):
        if one.made <= at < other.made:
            return one.value + (other.value - one.value) * (at - one.made) / (other.made - one.made)
    return known[-1].value if at > known[-1].made else known[0].value


KEEPINGS = {newest_come: "a gauge on one path", newest_made: "a gauge", highest: "a peak", every_one: "an alarm", how_many: "a repeat",
            a_little_behind: "a gauge that is drawn"}


# How wrong that is.

def as_it_was(keep: Callable, made: list[One], at: float):
    """What the same keeping would have shown, had everything arrived in order and at once."""
    return keep([one for one in made if one.made <= at - WAY + 1e-9] or made[:1], at)


def passed_over(keep: Callable, came: list[One], shown: list[tuple]) -> list[tuple]:
    """What arrived between two frames, stood out, and was never on the wall."""
    lag = BEHIND if keep is a_little_behind else WAY
    return [(at, now, one.value, False) for at, now, *_ in shown for one in came
            if at - lag - FRAME < one.made <= at - lag + 1e-9 and one.comes <= at and one.value > now + 0.2]


class Reckoned(NamedTuple):
    """What a keeping comes to under one arrival, over all four seconds."""

    made: list                      # all that was made
    shown: list                     # (at, what is shown, what it would be had nothing gone wrong, whether it says "as of then")
    missed: list                    # what stood out between two frames and was never shown
    wrong: float                    # seconds in which the two part while the wall says nothing
    stale: float                    # seconds in which it says "as of then"
    words: str
    is_wrong: bool


def reckon(keep: Callable, arrival: str) -> Reckoned:
    made, came = arrive(arrival)
    shown = []
    for frame in range(3, round(LASTS / FRAME)):
        at = frame * FRAME
        if heard := [one for one in came if one.comes <= at + 1e-9]:
            shown.append((at, keep(heard, at), as_it_was(keep, made, at), at - max(one.comes for one in heard) > STALE))
    stale = FRAME * sum(is_stale for *_, is_stale in shown)
    if keep is every_one:
        gone = len(made) - len(keep(came, LASTS))
        return Reckoned(made, shown, [], 0, stale, f"{gone} of {len(made)} never came" if gone else f"all {len(made)}", gone > 0)
    if keep is how_many:
        short = max(was - now for _, now, was, _ in shown)
        wrong = FRAME * sum(now != was and not is_stale for _, now, was, is_stale in shown)
        ends = shown[-1][2] - shown[-1][1]
        words = f"{ends} short" if ends else f"{short} short, for a time" if short else f"{shown[-1][1]} counted"
        return Reckoned(made, shown, [], wrong, stale, words, short > 0)
    missed = passed_over(keep, came, shown)
    wrong = FRAME * sum(abs(now - was) > WRONG and not is_stale for _, now, was, is_stale in shown)
    words = f"wrong for {wrong:.1f} s" if wrong else "hides the spike" if missed else "" if stale else "right"
    if keep is a_little_behind and words == "right":
        words += f", {BEHIND} s behind"
    return Reckoned(made, shown, missed, wrong, stale, words, bool(wrong or missed))


def cell(keep: Callable, arrival: str) -> Element:
    """The signal in grey and what the wall shows in ink, in dashes while that says "as of then". Red is where it parts from
    what the same keeping shows when nothing goes wrong on the way, and pale where it does so and says it may."""
    made, shown, missed, _, stale, words, is_wrong = reckon(keep, arrival)
    counts, points = keep is how_many, keep is every_one
    came = {one.made for one in arrive(arrival)[1]}
    top = 1.3 * len(made) if counts else 1

    def draw(pen: Graphics):
        wide, high = pen.width, pen.height - 15
        across, up = lambda at: wide * at / LASTS, lambda value: high - (high - 3) * value / top
        pen.no_stroke()
        pen.fill(kit.PALETTE.rule)
        pen.rect(0, high, wide, 0.5)
        for at, now, was, is_stale in [] if points else [each for each in shown if abs(each[1] - each[2]) > (0 if counts else WRONG)] + missed:
            pen.fill(kit.PALETTE.rose if is_stale else kit.PALETTE.warm)
            pen.rect(across(at) - 0.6, up(max(now, was)), across(FRAME) + 0.4, max(1, up(min(now, was)) - up(max(now, was))))
        if not counts:
            pen.no_fill()
            pen.stroke(kit.PALETTE.sky)
            pen.stroke_width(0.8)
            pen.polygon([(across(step / 400), up(truth(step / 400))) for step in range(round(400 * LASTS))], closed=False)
        pen.no_stroke()
        if points:
            for one in made:
                pen.fill(kit.PALETTE.figure if one.made in came else kit.PALETTE.warm)
                if one.made in came:
                    pen.circle(across(one.made), up(one.value), 1.2)
                else:
                    pen.rect(across(one.made) - 0.75, high - 6, 1.5, 6)
        else:
            pen.no_fill()
            pen.stroke(kit.PALETTE.figure)
            pen.stroke_width(1.3)
            for is_stale, part in groupby(shown, key=lambda each: each[3]):
                stretch = [(across(at), up(now)) for at, now, *_ in part]
                pen.stroke_dasharray((3, 3) if is_stale else None)
                if len(stretch) > 1:
                    pen.polygon(stretch, closed=False)
            pen.no_stroke()
        said = words
        if stale and not points:
            told = f"as of then for {stale:.1f} s"
            pen.text_style(kit.SANS, 10.5, font_weight=400)
            pen.fill(kit.PALETTE.foreground)
            pen.text_align("right" if said else "left")
            pen.text(told, wide if said else 0, pen.height - 1)
            pen.text_align("left")
        pen.text_style(kit.SANS, 10.5, font_weight=700 if is_wrong else 400)
        pen.fill(kit.PALETTE.warm if is_wrong else kit.PALETTE.ash)
        pen.text(said, 0, pen.height - 1)

    return canvas(draw, height=74)
