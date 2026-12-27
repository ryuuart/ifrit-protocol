"""What rows say of themselves, written down as it happens: when each was made, where it stood in every picture, when it was let go of and called back.

Nothing in it is told by the race. A row makes a :class:`Line` in its own
body, says at every frame that it is running, and says that it has ended as
its cleanups are called. A row that is still seen and no longer runs is on
its way out, since what is out of its list rests. So what is drawn from this is
what the list did, right or wrong.

A line comes into the record in the first frame its row runs, and not in the
body. A save may have the body run again, and the row then goes on with the
line it had, which is in the record already. Neither the record nor a line
holds the elements: what holds one is of the body that made it, and begins
anew with that.
"""

from sigil.elements import Element
from sigil.signals import signal

NAMED = 3                                       # the laps after which the score says again whose line is whose


class Line:
    """One row, from when it was made until it was gone."""

    def __init__(self, name: str, kept: int):
        self.name, self.kept = name, kept                       # the car, and the laps that were kept for it as the row was made
        self.number = signal(0)                                 # which row it is of all there have been
        self.places: list[tuple[float, float, float, float]] = []       # a second, how far down the middle of its first line was seen, its top and its height, where one of these changed
        self.rests: list[list[float | None]] = []               # from when until when it was on its way out
        self.beats = self.seen = 0
        self.seconds = self.made = 0.0
        self.ended: float | None = None
        self.laps = signal(0)                                   # the laps it counted itself

    @property
    def is_leaving(self) -> bool:
        return bool(self.rests) and self.rests[-1][1] is None and self.ended is None


class Record:
    def __init__(self):
        self.lines: list[Line] = []
        self.count = signal(dict(made=0, again=0, back=0))
        self.saves = signal([])                                 # when each run of the body of the sheet was mounted
        self.quiet: list[float] = []                            # seconds at which every row had stood still for a while
        self._told = 0                                          # the lap of the last of these
        self._names: set[str] = set()
        self.now = 0.0

    def _more(self, what: str) -> None:
        self.count.set({**self.count.peek(), what: self.count.peek()[what] + 1})

    def beat(self, line: Line, delta: float) -> None:
        """Called by a row in every frame it runs in."""
        if not line.beats:
            self.lines.append(line)
            self._more("made")
            line.number.set(self.count.peek()["made"])
            line.made = self.now
            if line.name in self._names:
                self._more("again")
            self._names.add(line.name)
        line.ended = None                       # after a save the row before it has said that it ended, and this one goes on
        line.beats += 1
        line.seconds += delta

    def end(self, line: Line) -> None:
        """Called as a row is gone."""
        line.ended = self.now

    def laps_counted(self) -> int:
        """The laps that the rows there are now have seen go by, a value that may be followed."""
        self.count()                            # it is another as rows come and end
        return sum(line.laps() for line in self.lines if line.ended is None)

    def note(self, now: float, cards: dict[Line, tuple[Element, Element]], top: float, window: float, lap: int) -> None:
        """Looks where the card of every row and the first line in it are seen, once a frame, and lets go of what is older than the window."""
        self.now = now
        for line in self.lines:
            card, head = cards.get(line, (None, None))
            if line.ended is not None or card is None or head is None or card.parent is None:
                continue
            at, said = card.bounds, head.bounds
            seen = said.y + said.height / 2 - top, at.y - top, at.height
            if line.beats == line.seen:
                if not line.is_leaving:
                    line.rests.append([now, None])
            elif line.is_leaving:
                line.rests[-1][1] = now
                self._more("back")
            line.seen = line.beats
            places = line.places
            if not places or any(abs(was - then) > 0.02 for was, then in zip(places[-1][1:], seen)):
                if places and now - places[-1][0] > 0.05:
                    places.append((now - 1e-3, *places[-1][1:]))      # it stood until now
                places.append((now if places else line.made, *seen))
            while len(places) > 2 and places[1][0] < now - window:
                places.pop(0)
        running = [line for line in self.lines if line.ended is None and line.places]
        if lap < self._told:                                    # another race
            self._told = 0
        if lap >= self._told + NAMED and running and all(line.places[-1][0] < now - 0.8 for line in running):
            self.quiet.append(now)
            self._told = lap
        self.quiet = [second for second in self.quiet if second > now - window]
        if self.lines and self.lines[0].ended is not None and self.lines[0].ended < now - window:
            self.lines.pop(0)
