"""What every module does to what reaches it, and what every jack carries once they are patched: arrays of volts over one round.

A cord is a pair of jacks, the one it comes from and the one it goes to,
and a jack is its module and its name. `carried(cords)` answers the volts
at every jack. One that takes and has no cord in it is at 0 volts.
"""

from collections.abc import Callable
from functools import lru_cache
from typing import TypeAlias

import numpy as np

RATE = 12_000           # samples a second
ROUND = 4.5             # the seconds from one press of the hand to the next
FALL = 4.0              # the seconds the falling voltage takes
OCTAVES = 5             # and the volts it falls by, at one volt an octave
SLOWEST = 1.25          # strikes a second at 0 volts
RINGS_AT = 330          # hertz, the filter at 0 volts
RINGS_FOR = 0.045       # the seconds in which its ringing falls to a third
CHANCE = 1 / 120        # the share of a chance voltage that is let through: 5 volts of it are half a semitone

Volts: TypeAlias = np.ndarray
Jack: TypeAlias = tuple[str, str]
Cord: TypeAlias = tuple[Jack | None, Jack]
Read: TypeAlias = Callable[[str], Volts]

TIME = np.arange(int(RATE * ROUND)) / RATE
NOTHING = np.zeros_like(TIME)
WHITE = np.random.default_rng(3).uniform(-5, 5, len(TIME))


def slow_noise() -> Volts:
    """A voltage that wanders between 0 and 5, from one chance place to the next eight times a second."""
    places = np.random.default_rng(14).uniform(0, OCTAVES, int(8 * ROUND) + 2)
    return np.interp(TIME * 8, np.arange(len(places)), places)


def rises(volts: Volts) -> np.ndarray:
    """The samples at which a gate opens."""
    up = volts > 2
    return np.flatnonzero(up & ~np.concatenate(([False], up[:-1])))


def fall(trigger: Volts, curve: str) -> Volts:
    """From 5 volts to 0 after each trigger, by the curve its knob says."""
    volts = NOTHING.copy()
    for start in rises(trigger):
        left = np.clip(1 - (TIME[start:] - TIME[start]) / FALL, 2.0 ** -OCTAVES, 1)
        volts[start:] = {"logarithmic": 1 + np.log2(left) / OCTAVES,
                         "linear": (left - 2.0 ** -OCTAVES) / (1 - 2.0 ** -OCTAVES),
                         "exponential": (np.exp(4 * left) - np.exp(4 * 2.0 ** -OCTAVES)) / (np.exp(4) - np.exp(4 * 2.0 ** -OCTAVES))}[curve]
    return OCTAVES * volts


def clock(pitch: Volts, reset: Volts) -> Volts:
    """A pulse of 5 milliseconds at every whole turn, twice as many for every volt."""
    turns = np.cumsum(SLOWEST * 2.0 ** pitch) / RATE
    for start in rises(reset):
        turns[start:] -= turns[start]
    first = np.diff(np.floor(turns), prepend=-1) != 0
    return 5.0 * (np.convolve(first, np.ones(RATE // 200))[:len(turns)] > 0.5)


def strike(trigger: Volts) -> Volts:
    """8 volts at each trigger, gone in a few hundredths of a second."""
    volts = NOTHING.copy()
    for start in rises(trigger):
        volts[start:] = 8 * np.exp(-(TIME[start:] - TIME[start]) / 0.012)
    return volts


def held(volts: Volts, trigger: Volts) -> Volts:
    """What stood at the input at the last trigger, until the next."""
    starts = rises(trigger)
    if not len(starts):
        return NOTHING
    place = np.searchsorted(starts, np.arange(len(volts)), side="right") - 1
    return np.where(place >= 0, volts[starts[np.maximum(place, 0)]], 0)


def rung(volts: Volts, pitch: Volts) -> Volts:
    """A filter near the point of singing: each sample turns and shrinks what is there and adds what comes.

    The turn so far is one running sum and the shrinking is a power, so a
    block is two sums and no loop over its samples. The blocks are short
    since that power grows without end.
    """
    turn = np.exp(2j * np.pi * np.cumsum(RINGS_AT * 2.0 ** np.clip(pitch, -4, 4)) / RATE)
    size, ringing, now = 1024, np.zeros(len(volts), complex), 0
    for start in range(0, len(volts), size):
        here = slice(start, start + size)
        way = turn[here] * np.exp(-np.arange(1, len(volts[here]) + 1) / (RINGS_FOR * RATE))
        before = turn[start - 1] if start else 1
        ringing[here] = way * (np.cumsum(volts[here] / way) + now / before)
        now = ringing[here][-1]
    return ringing.imag * 0.09


def room(volts: Volts, seed: int) -> Volts:
    """What comes back from the walls: a thousand chance echoes that die away."""
    length = int(0.35 * RATE)
    walls = np.random.default_rng(seed).normal(0, 1, length) * np.exp(-np.arange(length) / (0.07 * RATE)) * 0.05
    size = 2 * len(volts)
    return 0.8 * volts + np.fft.irfft(np.fft.rfft(volts, size) * np.fft.rfft(walls, size), size)[:len(volts)]


#: What each output is, by the inputs of its own module. Two halves of one module are two entries, so one may feed the other.
OUTPUTS: dict[Jack, Callable[[Read, str], Volts]] = {
    **{("Hand", name): lambda read, curve: np.where(TIME < 0.12, 5.0, 0) for name in ("gate", "gate 2")},
    ("Fall", "out"): lambda read, curve: fall(read("trigger"), curve),
    **{("Copy", name): lambda read, curve: read("in") for name in "1234"},
    ("Turn over", "A out"): lambda read, curve: OCTAVES - read("A"),
    ("Turn over", "B out"): lambda read, curve: -read("B") * CHANCE,
    ("Clock", "pulse"): lambda read, curve: clock(read("1V/oct"), read("reset")),
    ("Clock", "pulse 2"): lambda read, curve: clock(read("1V/oct"), read("reset")),
    ("Noise", "white"): lambda read, curve: WHITE,
    ("Noise", "white 2"): lambda read, curve: WHITE,
    ("Noise", "slow"): lambda read, curve: slow_noise(),
    ("Walk", "out"): lambda read, curve: held(read("in"), read("trigger")),
    ("Walk", "out 2"): lambda read, curve: held(read("in"), read("trigger")),
    **{("Strike", name): lambda read, curve: strike(read("trigger")) for name in ("out", "out 2")},
    **{("Level", name): lambda read, curve: read("A") * read("A level") / 5 for name in ("A out", "A out 2")},
    ("Level", "B out"): lambda read, curve: read("B") * read("B level") / 5 * 0.1,
    ("Filter", "band"): lambda read, curve: rung(read("in"), read("1V/oct")),
    ("Filter", "band 2"): lambda read, curve: rung(read("in"), read("1V/oct")),
    ("Mix", "out"): lambda read, curve: read("1") + read("2") + read("3"),
    ("Room", "left"): lambda read, curve: room(read("in"), 1),
    ("Room", "right"): lambda read, curve: room(read("in"), 2),
}


#: What goes into the two that give nothing, a place to look and a place to listen.
ENDS: list[Jack] = [("Scope", "1"), ("Scope", "2"), ("Out", "left"), ("Out", "right")]


@lru_cache(maxsize=64)
def carried(cords: tuple[Cord, ...], curve: str = "logarithmic") -> dict[Jack, Volts]:
    """The volts at every jack. A cord by which a module is fed from itself is at 0 volts here."""
    into = {to: source for source, to in cords if source}
    found: dict[Jack, Volts] = {}
    begun = set()

    def at(jack: Jack) -> Volts:
        if jack in begun and jack not in found:
            return NOTHING
        if jack not in found:
            begun.add(jack)
            if jack in OUTPUTS:
                found[jack] = OUTPUTS[jack](lambda name: at((jack[0], name)), curve)
            else:
                found[jack] = at(into[jack]) if jack in into else NOTHING
        return found[jack]

    for jack in (*OUTPUTS, *ENDS):
        at(jack)
    return found


def strikes(volts: dict[Jack, Volts]) -> tuple[np.ndarray, np.ndarray]:
    """The seconds of every strike that is heard, and how loud each is, as a share of the loudest.

    A strike is heard where what is mixed rises with it: it is louder in the hundredth of a second from the strike on
    than what is left of the one before. With nothing going to either side of the way out, none is.
    """
    mixed, starts = np.abs(volts["Mix", "out"]), rises(volts["Strike", "trigger"])
    is_out = max(float(np.abs(volts["Out", side]).max()) for side in ("left", "right")) > 0.01
    if not is_out or not len(starts):
        return np.zeros(0), np.zeros(0)
    after = np.array([mixed[start:start + RATE // 100].max() for start in starts])
    before = np.array([mixed[max(0, start - RATE // 300):start].max(initial=0) for start in starts])
    loud = after / max(float(after.max()), 0.01)
    heard = (loud > 0.02) & (after > 1.02 * before)
    return TIME[starts][heard], loud[heard]
