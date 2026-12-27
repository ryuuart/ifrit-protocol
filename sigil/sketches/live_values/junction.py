"""The junction and its frame: what each lever works, what it needs of the others, and what follows of that.

A lever stands normal, which is away from the signalman, or over, which is toward him. NEEDS says how others stand while one is
over, and nothing else is written of the locking: which levers can never be over together is worked out here from that.
"""

from collections.abc import Mapping
from itertools import product
from typing import NamedTuple

OVER, NORMAL = True, False
WAYS = {OVER: "over", NORMAL: "normal"}


class Duty(NamedTuple):
    """What one lever is for. ``works`` is "stop", "distant", "points", "bolt" or "spare", and its colour goes by that."""

    name: str
    works: str


LEVERS: dict[int, Duty] = {
    1: Duty("Down Distant", "distant"), 2: Duty("Down Main Home", "stop"), 3: Duty("Down Branch Home", "stop"),
    4: Duty("Down Starting", "stop"), 5: Duty("Bolt on Points\N{NO-BREAK SPACE}7", "bolt"), 6: Duty("Spare", "spare"),
    7: Duty("Down Junction Points", "points"), 8: Duty("Up Junction Points", "points"), 9: Duty("Up Starting", "stop"),
    10: Duty("Up Main Home", "stop"), 11: Duty("Up Branch Home", "stop"), 12: Duty("Up Distant", "distant"),
}
#: The paint on a lever, as British boxes had it.
PAINT = {"stop": "#c8102e", "distant": "#e8b417", "points": "#1d1c1a", "bolt": "#2f5f9e", "spare": "#f1eee6"}
KEYS = dict(zip("1234567890-=", LEVERS))
KEY_OF = {number: key for key, number in KEYS.items()}
ARMS = [number for number, duty in LEVERS.items() if duty.works in ("stop", "distant")]
WORKING = [number for number, duty in LEVERS.items() if duty.works != "spare"]

#: How others stand while a lever is over.
NEEDS: dict[int, dict[int, bool]] = {
    1: {2: OVER, 4: OVER}, 2: {5: OVER, 7: NORMAL}, 3: {5: OVER, 7: OVER},
    10: {7: NORMAL, 8: NORMAL}, 11: {8: OVER}, 12: {9: OVER, 10: OVER},
}
#: A lever that may stand either way and may be moved only while another is normal. It is about moving, and no need of standing.
BOLTED: dict[int, int] = {7: 5}
#: Who needs a lever.
NEEDED_BY = {number: [other for other, needs in NEEDS.items() if number in needs] for number in LEVERS}

Setting = tuple[bool, ...]          # how the working levers stand, in their order


def is_allowed(stands: Mapping[int, bool]) -> bool:
    return all(stands[other] is way for number, needs in NEEDS.items() if stands[number] for other, way in needs.items())


def _settings() -> list[Setting]:
    return [setting for setting in product((NORMAL, OVER), repeat=len(WORKING)) if is_allowed(dict(zip(WORKING, setting)))]


def _reached() -> set[Setting]:
    """What can be come to from all normal, a lever at a time."""
    allowed, found, waiting = set(ALLOWED), set(), [(NORMAL,) * len(WORKING)]
    while waiting:
        setting = waiting.pop()
        if setting in found:
            continue
        found.add(setting)
        for place, number in enumerate(WORKING):
            other = (*setting[:place], not setting[place], *setting[place + 1:])
            if other in allowed and not (number in BOLTED and setting[WORKING.index(BOLTED[number])]):
                waiting.append(other)
    return found


ALLOWED = _settings()
REACHED = _reached()
WAYS_TO_STAND = 2 ** len(WORKING)


def _following() -> dict[tuple[int, int], str]:
    """Of each two levers: "never" where they are never over together, "with" where the first is over only with the second."""
    found = {}
    for one in WORKING:
        for other in WORKING:
            if one == other:
                continue
            beside = {setting[WORKING.index(other)] for setting in ALLOWED if setting[WORKING.index(one)]}
            if beside == {NORMAL}:
                found[one, other] = "never"
            elif beside == {OVER}:
                found[one, other] = "with"
    return found


PAIRS = _following()


# The stroke of a lever, and what comes of it.

SLACK, MET = 0.25, 0.94             # the share of a stroke that only takes up the wire, and where the arm is against its stop
CLEAR = 45.0                        # the degrees of an arm at clear
