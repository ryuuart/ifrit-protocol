"""Where the line goes: the places a coaster's elements lead the rider's heart through, in metres, and one smooth line through them."""

from math import cos, pi
from typing import NamedTuple

import numpy as np


class Element(NamedTuple):
    """A part of the ride: its name, how its bank is settled, and the places the rider's heart goes through."""

    name: str
    bank: str       # "held" is upright, "banked" leans to the side it is pushed to, "pushed" takes the push whole
    places: list


def bend(x, z, heading, turned, radius, ease_in, ease_out, speed, before=0.0, after=0.0):
    """Places round a bend on the level, one every 3 m.

    From a line straight into a circle a rider would be thrown sideways at once, so it bends more over ``ease_in`` metres until it is
    as tight as ``radius``, and less over ``ease_out``. A slight bend already asks for much of the lean at speed, so it is the lean
    at so many metres a second that is made to grow smoothly, and the bend is what that lean is right for. ``before`` and ``after``
    are how tightly it bends at its two ends. A heading of 0 is to the right, and it turns away from the viewer.
    """
    tight, pull = 1 / radius, speed ** 2 / 9.81

    def easing(low, high, share):
        low, high = np.arctan(pull * low), np.arctan(pull * high)
        return np.tan(low + (high - low) * eased(share)) / pull

    share = np.linspace(0, 1, 2001)
    held = (turned - ease_in * easing(before, tight, share).mean() - ease_out * easing(tight, after, share).mean()) / tight
    along = np.linspace(0, ease_in + held + ease_out, 4001)
    tightness = np.where(along < ease_in + held, easing(before, tight, np.clip(along / ease_in, 0, 1)),
                         easing(tight, after, np.clip((along - ease_in - held) / ease_out, 0, 1)))
    ways = heading + np.concatenate([[0], np.cumsum((tightness[1:] + tightness[:-1]) / 2 * along[1])])
    middle = (ways[1:] + ways[:-1]) / 2
    across, back = (np.concatenate([[0], np.cumsum(way(middle) * along[1])]) for way in (np.cos, np.sin))
    picked = np.linspace(0, 4000, round(along[-1] / 3) + 1).astype(int)[1:]
    return np.stack([x + across, z - back], 1)[picked]


def fitted(end, places, low, high):
    """What ``places(radius)`` comes to at the radius that has it leave at the depth ``end``."""
    for _ in range(50):
        middle = (low + high) / 2
        low, high = (middle, high) if abs(places(middle)[-1][1] - places(middle)[0][1]) < end else (low, middle)
    return places(low)


def raised(flat, heights):
    """Places on the level with a height for each, from ``heights(share)``."""
    return [(x, heights(share), z) for (x, z), share in zip(flat, np.arange(1, len(flat) + 1) / len(flat))]


def eased(share):
    return share * share * (3 - 2 * share)


def loop(x, y, z, foot, crown, aside, count=17):
    """A loop that bends evenly more on the way up, from the radius ``foot`` to the radius ``crown``, and stands ``aside`` as it leaves."""
    half = 2 * pi / (1 / foot + 1 / crown)
    along = np.linspace(0, half, 2000)
    turned = along / foot + (1 / crown - 1 / foot) * along ** 2 / (2 * half)
    step = along[1]
    across, up = (np.concatenate([[0], np.cumsum((way(turned[1:]) + way(turned[:-1])) / 2 * step)]) for way in (np.cos, np.sin))
    across, up = np.concatenate([across, 2 * across[-1] - across[-2::-1]]), np.concatenate([up, up[-2::-1]])
    share = np.linspace(0, 1, len(up))
    picked = np.linspace(0, len(up) - 1, count).astype(int)
    return [(x + across[at], y + up[at], z + aside * share[at] ** 2 * (3 - 2 * share[at])) for at in picked]


def hill(x, z, long, low, high, count=11):
    """A hill as a cosine has it, from one foot to the other."""
    return [(x + long * share, low + (high - low) * (1 - cos(2 * pi * share)) / 2, z) for share in np.arange(1, count + 1) / count]


BACK, FRONT = -13.4, 10.4                # how deep the station and the lift stand, and the straight before the loop

TURN = fitted(FRONT - BACK, lambda radius: bend(-18, BACK, pi, pi, radius, 20, 20, 17), 5, 14)
LOOP = loop(TURN[-1][0] + 5, 2.4, FRONT, foot=17, crown=4.4, aside=2.8)
OUT, FRONTMOST = LOOP[-1][0] + 2, LOOP[-1][2]
HILL = 34                               # how long the hill is
ROUND = bend(OUT + HILL, FRONTMOST, 0, 4 * pi, 8.8, 28, 9, 18, after=1 / 12)
HOME = fitted(ROUND[-1][1] - BACK, lambda radius: bend(*ROUND[-1], 0, pi, radius, 4, 22, 15, before=1 / 12), 8, 18)

ELEMENTS = [
    Element("Station", "held", [(26, 2.8, BACK), (21, 2.8, BACK), (16, 2.8, BACK), (11, 2.8, BACK)]),
    Element("Lift", "held", [(7, 3.6, BACK), *[(7 - 20.5 * share, 3.6 + 18.2 * share, BACK) for share in (.17, .33, .5, .67, .83)],
                             (-14, 21.9, BACK), (-18, 22.4, BACK)]),
    Element("Drop", "banked", raised(TURN, lambda share: 22.4 - 20 * eased(min(1, share * 1.05)))
            + [(TURN[-1][0] + 2.5, 2.4, FRONT)]),
    Element("Loop", "pushed", LOOP),
    Element("Hill", "held", [(OUT, 2.5, FRONTMOST), *hill(OUT, FRONTMOST, HILL, 2.5, 6.7)]),
    Element("Helix", "banked", raised(ROUND, lambda share: 2.5 + 10 * share)),
    Element("Return", "banked", raised(HOME, lambda share: 12.5 - 9.7 * eased(share))),
]


def smooth(places, count):
    """``count`` places at even distances on the closed cubic through ``places``, whose bend runs on without a jump.

    ``curves.curve`` goes through its points with a heading that never jumps, but how tightly it bends does, at each of them. What
    is worked out from the bend, a bank and a push, would jump there too, so the few places are joined here, and the many handed on.
    """
    places = np.array(places, float)
    many = len(places)
    spans = np.linalg.norm(np.roll(places, -1, 0) - places, axis=1) ** .75
    system, wanted = np.zeros((many, many)), np.zeros((many, 3))
    for at in range(many):
        before, after, following = spans[at - 1], spans[at], (at + 1) % many
        system[at, at - 1] += before
        system[at, at] += 2 * (before + after)
        system[at, following] += after
        wanted[at] = 6 * ((places[following] - places[at]) / after - (places[at] - places[at - 1]) / before)
    bends = np.linalg.solve(system, wanted)
    starts = np.concatenate([[0], np.cumsum(spans)])

    def at(times):
        index = np.clip(np.searchsorted(starts, times, "right") - 1, 0, many - 1)
        following, span = (index + 1) % many, spans[index][:, None]
        left, gone = (starts[index + 1] - times)[:, None], (times - starts[index])[:, None]
        return (bends[index] * left ** 3 + bends[following] * gone ** 3) / (6 * span) \
            + (places[index] / span - bends[index] * span / 6) * left + (places[following] / span - bends[following] * span / 6) * gone

    times = np.linspace(0, starts[-1], 40 * count + 1)
    walked = at(times)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(walked, axis=0), axis=1))])
    return at(np.interp(np.linspace(0, far[-1], count, endpoint=False), far, times))
