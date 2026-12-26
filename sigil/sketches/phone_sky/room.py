"""Who is in the room and what the sky is: everything the wall knows, and nothing of how it is drawn or how it was heard.

A ``Room`` is given what each hand said, as the bytes that came, and is stepped
on by a clock. Three of its words are functions that another can stand in for:
how a hand that says where it is is followed (``taken``), what the leans of
everybody come to (``voice``), and how a number becomes a kite (``marks``).

What a hand says comes in two sorts, and is taken in two ways.

A state (where the finger is, how far the phone leans, which evening it is to be)
stands until another comes, so one may be lost. It carries a number, and one that
is older than what is had already is passed over.

An event (a gust, a wish to be shown) is over as it happens, so a phone says it
again until it is answered. It carries a number too, and is done once.
"""

import json
from bisect import insort
from collections import deque
from collections.abc import Callable, Sequence
from functools import cache
from math import exp, hypot, inf, isfinite, sin
from statistics import median
from typing import Any

from sigil.motion import Spring

from phone_sky.kites import CUT, DYES, FORMS, Mark, form_and_dye, given, ink

WIDTH, HEIGHT = 1360, 640
FOOT = 596                              # where the phones are held
AWAY, GONE = 2, 6                       # seconds of silence after which a hand is taken to be silent, and to be gone
ALLOWED, AGAIN = 3, 1                   # gusts a hand has saved, and seconds until it is given another
BASE_WIND, LEANING = 24, 60             # what always blows, and what everybody leaning one way adds
GUST_STRENGTH, GUST_FALL = 24, 1.6      # of one gust, and the seconds it takes to die away
BEHIND, GLIDE = 0.12, "250ms"
REST = 1.5                              # seconds from the last hand until the wall flies a kite of its own
EVENINGS = {                            # from the top of the sky to the horizon
    "dusk": ["#101c46", "#7d86c8", "#f0a08a"],
    "ember": ["#2a1030", "#d8603f", "#ffd27a"],
    "tide": ["#06283a", "#2f9aa0", "#d8efa6"],
}
WIPE = 1.2                              # seconds a change of evening takes to climb from the horizon
BANDS = [(26, -16, 118), (18, 22, 196), (30, -10, 268), (22, 17, 352), (34, -24, 430), (20, 12, 500)]  # height, speed, y


# How a hand is followed: any function of what it has said, the time, and the seconds since the last frame.

def as_it_comes(said: "Said", now: float, delta: float) -> tuple[float, float]:
    """Whatever came last, though it may have been said before what is had already."""
    return said.last


def newest(said: "Said", now: float, delta: float) -> tuple[float, float]:
    """What has the highest number. Older ones are passed over."""
    return said.newest


def glided(said: "Said", now: float, delta: float) -> tuple[float, float]:
    """A spring toward the newest."""
    said.springs = [spring.step(to, delta) for spring, to in zip(said.springs, said.newest)]
    return said.springs[0].value, said.springs[1].value


def behind(said: "Said", now: float, delta: float) -> tuple[float, float]:
    """Where the finger was a little while ago, between two that have come. The phone's clock is set by the quickest so far."""
    asked, before = now - said.offset - BEHIND, None
    for at, place in reversed(said.recent):
        if at <= asked:
            if before is None:
                return place
            share = (asked - at) / (before[0] - at)
            return tuple(a + share * (b - a) for a, b in zip(place, before[1]))
        before = at, place
    return before[1] if before else said.newest


# What everybody's leaning comes to: any function of (lean, how often it was said in the last second), a pair for each hand.

def every_message(hands: Sequence[tuple[float, int]]) -> float:
    """Each message counts, so who sends most is heard most."""
    return sum(lean * count for lean, count in hands) / (sum(count for _, count in hands) or 1)


def each_hand(hands: Sequence[tuple[float, int]]) -> float:
    """Each hand counts once, however much it says."""
    return sum(lean for lean, _ in hands) / (len(hands) or 1)


def middle_hand(hands: Sequence[tuple[float, int]]) -> float:
    """As many lean further one way as the other."""
    return median(lean for lean, _ in hands) if hands else 0


def square_root(hands: Sequence[tuple[float, int]]) -> float:
    """Four times the messages count twice."""
    return every_message([(lean, count ** 0.5) for lean, count in hands])


class Said:
    """What one hand said of where its finger is, in the order it came and in the order it was said."""

    def __init__(self) -> None:
        self.last = self.newest = (0.0, 0.0)
        self.number, self.offset = -1, inf
        self.recent: deque[tuple[float, tuple[float, float]]] = deque(maxlen=60)
        self.springs = [Spring(0.0, period=GLIDE), Spring(0.0, period=GLIDE)]

    def hear(self, arrived: float, number: int, at: float, place: tuple[float, float]) -> None:
        self.last, self.offset = place, min(self.offset, arrived - at)
        insort(self.recent, (at, place)) if len(self.recent) < 60 else self.recent.append((at, place))
        if number > self.number:
            self.number, self.newest = number, place


@cache
def homes(count: int) -> list[tuple[float, float]]:
    """Where each kite flies while nobody pulls it: over its phone, at whichever of a dozen heights is clearest of the kites before it."""
    placed = [(WIDTH - 60, 60)]                         # where the code to scan is
    for place in range(count):
        x = foot_of(place)[0]
        placed.append(max(((x, 92 + 27 * step) for step in range(13)), key=lambda at: min(hypot(at[0] - x1, 1.25 * (at[1] - y1)) for x1, y1 in placed)))
    return placed[1:]


def foot_of(place: int) -> tuple[float, float]:
    """Where a phone is held. Each stands clear of the ones before it, however many there are."""
    return WIDTH * (0.035 + 0.9 * ((0.5 + place * 0.6180340) % 1)), FOOT + 9 * sin(2.4 * place)


class Hand:
    def __init__(self, token: str, mark: Mark, now: float) -> None:
        self.token, self.mark, self.arrived, self.heard = token, mark, now, now
        self.address, self.state, self.down = "", "here", False
        self.back, self.place = False, (0.0, 0.0)       # whether it came again, and where its finger is taken to be
        self.pull, self.lean, self.numbers = Said(), 0.0, {}
        self.done: set[int] = set()                     # numbers of the events that were done
        self.allowance, self.refused = float(ALLOWED), []
        self.ticks: deque[float] = deque(maxlen=6000)    # when each message came
        self.recent: deque[float] = deque()             # those of the last second
        self.leans: deque[float] = deque()              # and of these the ones that said how far it leans
        self.lift, self.climb, self.tilt = Spring(0.0, period=2.2, damping_ratio=0.75), 1.0, Spring(0.0, period=0.5)
        self.x, self.y, self.wake = 0.0, 0.0, (0.0, 0.0)
        self.path: deque[tuple[float, float]] = deque(maxlen=60)
        self.found = -inf
        place = mark.number - 1
        self.foot, (x, y) = foot_of(place), homes(8 * (place // 8 + 1))[place]
        self.home = x - 24, y
        self.height = 60 + 34 * ((0.3 + place * 0.4142136) % 1)

    @property
    def slack(self) -> float:
        return 0.95 if self.state != "here" else 0.08 if self.down else 0.3


def number(written: Any, low: float, high: float) -> float:
    if isinstance(written, bool) or not isinstance(written, int | float) or not isfinite(written):
        raise ValueError(f"a number is wanted where {written!r} stands")
    return min(high, max(low, written))


class Room:
    """``hear`` what a hand says, ``step`` the clock, and ask what the ``sky`` is, or what one hand is to be told of its ``own``."""

    def __init__(self, voice: Callable = each_hand, taken: Callable = glided, marks: Callable = form_and_dye) -> None:
        self.voice, self.taken, self.marks = voice, taken, marks
        self.hands: dict[str, Hand] = {}
        self.time, self.drift, self.wind, self.leaning = 0.0, 0.0, float(BASE_WIND), 0.0
        self.push = self.wind                           # the wind as a kite has it, which is not blown aside in one frame
        self.evenings: list[tuple[float, list[str]]] = [(-inf, EVENINGS["dusk"])]
        self.gusts: list[tuple[float, int]] = []        # when, and whose
        self.unread: list[tuple[float, str]] = []       # when, and whose
        self.empty = 0.0                                # seconds that nobody has been here
        self.house, self.last_pull = Spring(0.0, period=2.4, damping_ratio=0.8), deque(maxlen=240)
        self.reads = {"Here": self._here, "Pull": self._pull, "Lean": self._lean, "Gust": self._gust,
                      "Palette": self._palette, "Find": self._find}

    # What is said.

    def hear(self, token: str, raw: bytes, arrived: float, address: str = "") -> dict | None:
        """Takes one message, and says what is to be answered. None is of what cannot be read."""
        try:
            said = json.loads(raw)
            does, count, at = self.reads[said["kind"]], int(said["n"]), number(said["at"], 0, 1e13) / 1000
            hand = self.hands.get(token)
            if hand is None:
                hand = self.hands[token] = Hand(token, given(len(self.hands) + 1, self.marks), arrived)
            does(hand, said, count, at, arrived)
        except (ValueError, KeyError, TypeError):
            self.unread.append((arrived, token))
            return None
        if hand.state != "here":
            hand.back = True
        if hand.state == "gone":
            hand.arrived = arrived
        hand.heard, hand.address = arrived, address
        hand.ticks.append(arrived)
        hand.recent.append(arrived)
        return {"heard": count}

    def _is_newer(self, hand: Hand, kind: str, count: int) -> bool:
        newer = count > hand.numbers.get(kind, -1)
        if newer:
            hand.numbers[kind] = count
        return newer

    def _is_first(self, hand: Hand, count: int) -> bool:
        first = count not in hand.done
        hand.done.add(count)
        return first

    def _here(self, hand: Hand, said: dict, count: int, at: float, arrived: float) -> None:
        hand.down = hand.down and bool(said.get("down"))        # the last of a drag may be lost, so it is said again here

    def _pull(self, hand: Hand, said: dict, count: int, at: float, arrived: float) -> None:
        place = number(said["x"], -1, 1), number(said["y"], -1, 1)
        hand.pull.hear(arrived, count, at, place)
        if self._is_newer(hand, "Pull", count):
            hand.down = bool(said.get("down"))
        self.last_pull.append((arrived, place))

    def _lean(self, hand: Hand, said: dict, count: int, at: float, arrived: float) -> None:
        lean = number(said["lean"], -1, 1)
        hand.leans.append(arrived)
        if self._is_newer(hand, "Lean", count):
            hand.lean = lean

    def _gust(self, hand: Hand, said: dict, count: int, at: float, arrived: float) -> None:
        if not self._is_first(hand, count):
            return
        if hand.allowance < 1:
            hand.refused.append(arrived)
            return
        hand.allowance -= 1
        self.gusts.append((arrived, hand.mark.number))

    def _palette(self, hand: Hand, said: dict, count: int, at: float, arrived: float) -> None:
        colors = EVENINGS[said["evening"]]
        if self._is_newer(hand, "Palette", count):
            self.evenings.append((arrived, colors))

    def _find(self, hand: Hand, said: dict, count: int, at: float, arrived: float) -> None:
        if self._is_first(hand, count):
            hand.found = arrived

    # What comes of it.

    def gust(self) -> float:
        """What of all the gusts that were let go still blows. They add up."""
        return sum(GUST_STRENGTH * (1 - (self.time - at) / GUST_FALL) ** 2 for at, _ in self.gusts[-60:] if 0 <= self.time - at < GUST_FALL)

    def step(self, time: float, delta: float) -> None:
        self.time = time
        self.push += (self.wind - self.push) * (1 - exp(-delta / 0.3))
        for hand in self.hands.values():
            silent = time - hand.heard
            hand.state = "gone" if silent > GONE else "silent" if silent > AWAY else "here"
            hand.allowance = min(ALLOWED, hand.allowance + delta / AGAIN)
            for kept in (hand.recent, hand.leans):
                while kept and kept[0] < time - 1:
                    kept.popleft()
            # One that is silent rests lower. One that is gone comes down to where its phone was.
            hand.lift = hand.lift.step({"here": 1, "silent": 0.3, "gone": 0}[hand.state], delta if hand.state == "here" else delta / 3)
            hand.tilt = hand.tilt.step(hand.lean + 0.5 * hand.pull.newest[0] * hand.down, delta)
            x, y = hand.place = self.taken(hand.pull, time, delta)
            up, sway = hand.lift.value, sin(1.3 * time + 2 * hand.mark.number)
            to = hand.home[0] + 0.9 * (self.push - 84) + 78 * x + 5 * sway, hand.home[1] + 62 * y + 4 * sin(1.7 * time + hand.mark.number)
            place = tuple(foot + up * (aim - foot) for foot, aim in zip(hand.foot, to))
            if delta and up > 0.01:
                keep = exp(-delta / 0.12)
                hand.wake = tuple(keep * was + (1 - keep) * (new - old) / delta for was, new, old in zip(hand.wake, place, (hand.x, hand.y)))
            hand.x, hand.y = place
            hand.path.append(place)
        here = [hand for hand in self.hands.values() if hand.state == "here"]
        self.leaning = self.voice([(hand.lean, len(hand.leans)) for hand in here]) if here else 0.0
        self.wind = BASE_WIND + LEANING * self.leaning + self.gust()
        self.drift += self.wind * delta
        # A hand that comes is given the sky at once. Until then the wall flies a kite of its own.
        self.empty = 0.0 if here else self.empty + delta
        self.house = self.house.step(float(self.empty > REST), delta if self.empty else 3 * delta)

    def house_place(self) -> tuple[float, float]:
        """Where the wall's own kite is: it flies the last visitor's pull again, or a slow figure if there was none."""
        if len(self.last_pull) > 2:
            first, last = self.last_pull[0][0], self.last_pull[-1][0]
            at = first + self.time % max(last - first, 0.1)
            x, y = min(self.last_pull, key=lambda pull: abs(pull[0] - at))[1]
        else:
            x, y = 0.8 * sin(0.7 * self.time), 0.6 * sin(1.4 * self.time)
        up = self.house.value
        return WIDTH / 2 + up * (110 * x - 40), FOOT + up * (210 + 60 * y - FOOT)

    def evening(self) -> str:
        return next(name for name, colors in EVENINGS.items() if colors == self.evenings[-1][1])

    def count(self, state: str) -> int:
        return sum(hand.state == state for hand in self.hands.values())

    # What is told.

    def sky(self) -> dict:
        """Told to everybody, twenty times a second."""
        since, colors = self.evenings[-1]
        return {
            "kind": "Sky", "sky": colors, "was": self.evenings[-2 if len(self.evenings) > 1 else -1][1], "since": min(self.time - since, 9),
            "wind": self.wind, "drift": self.drift, "time": self.time,
            "kites": [[hand.mark.number, hand.mark.form, hand.mark.dye, hand.mark.crest, hand.x, hand.y, hand.height, hand.tilt.value, hand.lift.value,
                       hand.state] for hand in self.hands.values() if hand.state != "gone" or hand.lift.value > 0.03],
        }

    def own(self, token: str) -> dict:
        """Told to one hand, and to nobody else."""
        hand = self.hands[token]
        form, color = FORMS[hand.mark.form], DYES[hand.mark.dye]
        return {"kind": "You", "number": hand.mark.number, "back": hand.back, "heard": len(hand.ticks), "gusts": int(hand.allowance),
                "x": hand.x, "y": hand.y, "lean": hand.tilt.value, "color": color, "ink": ink(color), "paper": form.paper.to_svg(),
                "bamboo": form.bamboo.to_svg(), "crest": CUT[hand.mark.form, hand.mark.crest].to_svg()}


def written(said: dict) -> str:
    """As it goes out: a tenth of a unit is finer than any screen, and no digit is sent that nobody sees."""
    return json.dumps(json.loads(json.dumps(said), parse_float=lambda digits: round(float(digits), 2)), separators=(",", ":"))
