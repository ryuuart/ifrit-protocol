"""What each word of the room does, tried on its own: one finger over any wire, one gust over any wire, one crowd counted any way.

Nothing here is drawn. Each function answers numbers that were counted from
messages, by the same functions that the wall uses.
"""

from collections.abc import Callable, Sequence
from math import exp, pi, sin
from random import Random
from typing import NamedTuple

from phone_sky.audience import SAID_EVERY, Wire
from phone_sky.room import GLIDE, Said, glided, newest

FRAME, STROKE, AFTER = 1 / 60, 3.0, 1.0         # seconds: a frame, one drag, and how long it is looked at after
WIRES = {
    "Alone in the room": lambda: Wire(0.012, 0.004, seed=3),
    "A full room": lambda: Wire(0.110, 0.090, seed=5),
    "Changing access point": lambda: Wire(0.060, 0.030, gap=(0.65, 1.65), seed=8),
    "A stalled line, 0.6 s": lambda: Wire(0.030, 0.015, stall=(1.0, 1.6), seed=4),
    "Asleep, 1.4 s": lambda: Wire(0.030, 0.015, asleep=(0.5, 1.9), seed=4),
}


def finger(time: float) -> float:
    """One drag: a slow curve across, a stop, and a dash back."""
    if time < 1.7:
        return -0.75 + 0.75 * (1 - exp(-(time / 0.9) ** 2)) * 2 * 0.86
    if time < 2.2:
        return finger(1.699)
    share = min(1, (time - 2.2) / 0.45)
    return finger(1.699) + (-0.55 - finger(1.699)) * (0.5 - 0.5 * _cosine(share))


def _cosine(share: float) -> float:
    return sin(pi / 2 + pi * share)


class Followed(NamedTuple):
    """One stroke over one wire, taken one way."""

    sent: list[tuple[float, float | None]]      # when each was said, and when it came, or None
    drawn: list[tuple[float, float]]            # where the kite was in each frame
    late: float                                 # seconds by which the drawn curve lies behind the finger's
    jump: float                                 # the farthest it went in one frame, as a share of the pad
    back: int                                   # frames in which it went the way the finger did not
    asleep: tuple[float, float]                 # from when to when the page was put away, and no finger was on it


def follow(wire: Wire, taken: Callable, glide: str = GLIDE) -> Followed:
    said, sent = Said(glide), []
    for count in range(round(STROKE / SAID_EVERY) + 1):
        at = count * SAID_EVERY
        if not wire.asleep[0] <= at < wire.asleep[1]:
            sent.append((at, wire.carry(at)))
    came = sorted((there, count, at) for count, (at, there) in enumerate(sent) if there is not None)
    said.last = said.newest = finger(0), 0.0
    said.springs[0] = type(said.springs[0])(finger(0), period=glide)
    drawn = []
    for frame in range(round((STROKE + AFTER) / FRAME)):
        now = frame * FRAME
        while came and came[0][0] <= now:
            there, count, at = came.pop(0)
            said.hear(there, count, at + 40, (finger(at), 0.0))         # by a clock of its own
        drawn.append((now, taken(said, now, FRAME)[0]))

    def apart(late: float) -> float:
        seen = [(place - finger(max(0, min(STROKE, now - late)))) ** 2 for now, place in drawn if not wire.asleep[0] <= now - late < wire.asleep[1]]
        return sum(seen) / len(seen)

    late = min((step * 0.004 for step in range(150)), key=apart)
    steps = [(now, b - a) for (_, a), (now, b) in zip(drawn, drawn[1:])]
    back = sum(step * (finger(min(STROKE, now - late + 0.05)) - finger(max(0, now - late - 0.05))) < -1e-5 and abs(step) > 0.006 for now, step in steps)
    return Followed(sent, drawn, late, max(abs(step) for _, step in steps) / 2, back, wire.asleep)


# From a finger to the wall.

def lateness(wire: Callable[[int], Wire], taken: Callable, glide: str = GLIDE, times: int = 8) -> float:
    """Milliseconds by which a kite is behind its finger, on average over so many strokes, each by another chance."""
    return 1000 * sum(follow(wire(seed), taken, glide).late for seed in range(times)) / times


def ways(wire: Callable[[int], Wire]) -> list[tuple[str, float]]:
    """What the lateness is made of: each part is how much later the kite is for it."""
    beats = [SAID_EVERY * (each + 0.5) / 8 for each in range(8)]            # a page and a wall do not keep one beat, so each is tried
    said = 1000 * sum(follow(Wire(beat, 0), newest).late - beat for beat in beats) / len(beats)
    came, eased = lateness(wire, newest), lateness(wire, glided)
    return [("said 30 times a second, seen at the next frame", said), ("in the air", came - said), ("the spring", eased - came)]


# One gust, said any way.

def once(wire: Wire, at: float) -> list[float]:
    """Said once, and never asked after."""
    came = wire.carry(at)
    return [] if came is None else [came]


def until_answered(wire: Wire, at: float) -> list[float]:
    """Said again every 0.4 s, eight times at most, until an answer comes, which may be lost as well."""
    return wire.until_answered(at)


def with_a_number(wire: Wire, at: float) -> list[float]:
    """The same, and the wall does what has one number once."""
    return wire.until_answered(at)[:1]


def gusts(wire: Wire, way: Callable, count: int = 20) -> list[int]:
    """How many times each of twenty gusts blew."""
    return [len(way(wire, 0.1 + 0.12 * place)) for place in range(count)]


# One crowd, counted any way.

class Lean(NamedTuple):
    lean: float
    messages: int           # in the last second


def _crowd(seed: int, loud: float, quiet: Callable[[Random, int], float]) -> list[Lean]:
    chance = Random(seed)
    return [Lean(loud, 60), *(Lean(max(-1, min(1, quiet(chance, place))), 1) for place in range(23))]


CROWDS = {
    "All a little to the right": _crowd(2, 0.35, lambda chance, place: chance.gauss(0.3, 0.14)),
    "One shouts left": _crowd(2, -0.95, lambda chance, place: chance.gauss(0.4, 0.16)),
    "Two halves": _crowd(6, -0.7, lambda chance, place: chance.gauss(0.62 if place < 12 else -0.6, 0.1)),
}


def shares(crowd: Sequence[Lean], voice: Callable) -> float:
    """How much of what is heard is the loud hand's: how far the answer moves as it alone goes from one end to the other, of all it can."""
    loud, *quiet = crowd
    one, other = (voice([loud._replace(lean=lean), *quiet]) for lean in (-1, 1))
    return (other - one) / 2


def one_changes(crowd: Sequence[Lean], voice: Callable) -> float:
    """What it comes to once the quiet hand nearest the middle has gone over to the other side."""
    place = min(range(1, len(crowd)), key=lambda each: abs(crowd[each].lean) if crowd[each].lean > 0 else 9)
    return voice([hand._replace(lean=-hand.lean) if each == place else hand for each, hand in enumerate(crowd)])

