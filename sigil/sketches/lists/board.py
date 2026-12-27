"""The race as it is told to the sheet: who runs and in which order, and for each car what is kept for it whether it has a row or not.

``Board.play`` is called in every frame. It goes through what came about
since the frame before and writes it into signals, so that whatever is shown
follows from these. The list of who runs holds numbers and nothing else; the
laps, the gap and the word of a car are signals of its own, looked up by the
number. That is why a row that is made anew has all its laps.
"""

from collections.abc import Iterable

from sigil.signals import signal

from lists.race import ENTRIES, FAULTS, LINES, Happened, Passed, race

PACE = 2.0                                      # seconds of the sheet for a lap of the race
LAP = 104.0                                     # the seconds of that lap
FORMING, EACH = 0.6, 0.15                       # when the first car comes to the grid, and how long after it the next
GREEN = 3.0                                     # when the race begins
SHOWN_FOR = 8                                   # the laps for which the row of a car that came back stays open
AFTER, EMPTY = 5.0, 3.0                         # how long the result stands, and how long nothing does

STORY = race()
ENDS = GREEN + max(one.at for one in STORY) * PACE / LAP + AFTER
ROUND = ENDS + EMPTY                            # seconds until a new grid forms


class Kept:
    """What is kept for one car, by its number, for as long as the race lasts."""

    def __init__(self, number: str):
        self.entry = ENTRIES[number]
        self.laps = signal(())                  # each lap as (seconds, whether it ended in a stop)
        self.gap = signal("")
        self.word = signal("")                  # "BOX", "STOP" or "OUT", and "" while it runs

    def clear(self) -> None:
        self.laps.set(())
        self.gap.set("")
        self.word.set("")


class Board:
    def __init__(self):
        self.cars = {number: Kept(number) for number in ENTRIES}
        self.order = signal([])                 # who runs, the first first
        self.garage = signal([])                # who is being mended there
        self.fight = signal(frozenset())        # the two that are closest to one another
        self.spoken = signal("")                # the car that something became of last
        self.returned = signal("")              # the car that came back to a new row, for its first laps in that
        self.passes = signal(0)                 # how often one car has gone ahead of another since the start
        self.lead = signal(0)                   # the laps that the first one has behind it
        self.log = signal([])
        self.laps_at: list[tuple[int, float]] = []          # when the leader began a lap, in seconds of the sheet
        self.pits: list[tuple[float, str]] = []             # when who went in for fuel and tyres, in the same
        self.now = 0.0
        self._begin()

    def _begin(self) -> None:
        self._next = 0
        self._stands: dict[str, tuple[int, float]] = {}     # lines behind it, and how long ago the last, the longer the better
        self._over: dict[tuple[int, str], float] = {}
        self._order: list[str] = []         # who runs, after the last thing that came about
        self._gone: list[str] = []
        self._stopped: set[str] = set()
        self._first: dict[int, str] = {}
        self._picked = -2
        self._since = 0                         # the laps of the car that came back, since it did

    def play(self, seconds: float) -> None:
        """Brings everything up to a moment of the sheet."""
        time = seconds % ROUND
        if time < self.now:
            self._clear()
        self.now = time
        # workaround: a car that went out of the race had its word in the picture before: a row that has been taken out of its
        # list hears nothing more, so what it is to say as it leaves is said first.
        if self._gone:
            self.order.set([number for number in self.order() if number not in self._gone])
            self._gone = []
        if time < GREEN:
            self._form(time)
        elif time >= ENDS:
            if self.order():
                self.order.set([])
                self.fight.set(frozenset())
        else:
            self._order = self._order or self.order.peek()
            while self._next < len(STORY) and STORY[self._next].at * PACE / LAP <= time - GREEN:
                self._tell(STORY[self._next], seconds)
                self._rank()                    # after each line, so that no pass is missed where two fall in one frame
                self._next += 1
            if self._stands:
                self.order.set(self._ranked(self._gone))
                self._pick(self._order)

    def _clear(self) -> None:
        for kept in self.cars.values():
            kept.clear()
        for value, empty in ((self.order, []), (self.garage, []), (self.fight, frozenset()), (self.spoken, ""), (self.returned, ""), (self.passes, 0), (self.lead, 0)):
            value.set(empty)
        self._begin()

    def _form(self, time: float) -> None:
        come = [number for place, number in enumerate(ENTRIES) if time >= FORMING + EACH * place]
        if come != self.order():
            self.order.set(come)
            self.log.set([*self.log(), f"grid  {come[-1]:>2} {ENTRIES[come[-1]].name}"])

    def _tell(self, one: Passed | Happened, seconds: float) -> None:
        kept, name = self.cars[one.number], ENTRIES[one.number].name
        if isinstance(one, Passed):
            if one.lap is not None:
                kept.laps.set((*kept.laps(), (one.lap, self._in_lane(one))))
            self._stands[one.number] = one.lines, -one.at
            self._over[one.lines, one.number] = one.at
            if one.number == self.returned.peek() and one.lap is not None:
                self._since += 1
                if self._since > SHOWN_FOR:
                    self.returned.set("")
            if one.lines not in self._first:
                self._first[one.lines] = one.number
                if one.lines % LINES == 0:
                    self.lead.set(one.lines // LINES)
                    self.laps_at.append((one.lines // LINES, seconds))
            behind = one.at - self._over[one.lines, self._first[one.lines]]
            whole = (max(lines for lines, _ in self._stands.values()) - one.lines) // LINES
            kept.gap.set("" if one.lines < LINES else f"{whole} lap{'s' * (whole > 1)}" if whole else f"{behind:.1f}" if behind else "leads")
            return
        said = ""
        if one.what == "stops":
            fault = FAULTS[one.number]
            kept.word.set("OUT" if fault.minutes is None else "BOX" if fault.in_garage else "STOP")
            self._stopped.add(one.number)
            self._gone.append(one.number)
            if fault.in_garage:
                self.garage.set([*self.garage(), one.number])
            said = f"{one.said}, {'out' if fault.minutes is None else 'to the garage' if fault.in_garage else 'stands'}"
        elif one.what == "goes":
            self._stopped.discard(one.number)
            self.garage.set([number for number in self.garage() if number != one.number])
            kept.word.set("")
            if FAULTS[one.number].in_garage:
                self.returned.set(one.number)
                self._since = 0
            said = f"goes again, {len(kept.laps())} laps"
        elif one.what == "pits":
            self.pits = [*self.pits[-40:], (seconds, one.number)]
            said = "fuel and tyres"
        elif one.what == "flag":
            said = "the flag"
        if one.what in ("stops", "goes"):
            self.spoken.set(one.number)
        self._note(f"{one.number:>2} {name} {said}")

    def _in_lane(self, one: Passed) -> bool:
        following = STORY[self._next + 1] if self._next + 1 < len(STORY) else None
        return isinstance(following, Happened) and following.what == "pits" and following.number == one.number

    def _ranked(self, also: Iterable[str] = ()) -> list[str]:
        """Who runs, by the lines each has behind it, and who has just gone where they are asked for too. One that has gone over no line yet stands as it did."""
        still = [number for number in self._order if number not in self._stands]
        ranked = [number for number in self._stands if number not in self._stopped or number in also]
        return sorted(ranked, key=self._stands.__getitem__, reverse=True) + still

    def _rank(self) -> None:
        """Works the order out anew, and counts and tells every pass. A car that comes back, or leaves, has passed nobody by that."""
        before, self._order = self._order, self._ranked()
        for number in self._order:
            for passed in before[:before.index(number)] if number in before else ():
                if passed in self._order and self._order.index(number) < self._order.index(passed):
                    self.passes.set(self.passes() + 1)
                    self._note(f"{number:>2} {ENTRIES[number].name} passes {ENTRIES[passed].name}, {self._order.index(number) + 1}")

    def _pick(self, order: list[str]) -> None:
        """Every three laps, the two of one lap that were closest at the last line both of them went over."""
        order = [number for number in order if number in self._stands]
        if self.lead() < self._picked + 3 or self.lead() < 2:
            return

        def apart(pair: tuple[str, str]) -> float:
            line = min(self._stands[number][0] for number in pair)
            return abs(self._over[line, pair[0]] - self._over[line, pair[1]]) + 60 * abs(self._stands[pair[0]][0] - self._stands[pair[1]][0])

        self._picked = self.lead()
        self.fight.set(frozenset(min(zip(order, order[1:]), key=apart)))

    def _note(self, said: str) -> None:
        self.log.set([*self.log(), f"{self.lead():>4}  {said}"][-40:])

    def laps_kept(self) -> int:
        return sum(len(kept.laps()) for kept in self.cars.values())


def last_of(laps: Iterable[tuple[float, bool]]) -> str:
    """The last lap in minutes and seconds, as a tower says it."""
    laps = tuple(laps)
    return f"{int(laps[-1][0] // 60)}:{laps[-1][0] % 60:04.1f}" if laps else ""


def stint(laps: tuple[tuple[float, bool], ...]) -> int:
    """The laps since the last stop."""
    return next((count for count, (_, stopped) in enumerate(reversed(laps)) if stopped), len(laps))
