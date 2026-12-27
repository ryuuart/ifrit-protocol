"""Moves and cues placed against each other on one clock, and read at any time on it.

It keeps no clock itself. What it is told is kept too, so that it can be made
again with one thing changed, and each move knows by which words it was placed
and on what it hangs.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from sigil import motion


@dataclass(frozen=True)
class Placed:
    """A move, or a cue where it lasts no time, with where it stands and by what."""

    name: str
    begins: float
    lasts: float
    start: float | None                         # None is wherever the value rests
    end: float
    easing: str
    said: str                                   # the words it was placed by
    hangs: tuple[str, str | None]               # "time", "label", "with", "after" or "on", and which label or move that is

    @property
    def ends(self) -> float:
        return self.begins + self.lasts


class Sequence:
    """An item starts ``at`` a time or a label, plus an ``offset``; ``with_previous`` seconds after the item before it
    starts; ``after_previous`` seconds after that item ends; or ``on`` a move, when that has come to a value.

    An item that is placed on a move does not count as the one before it.
    """

    def __init__(self) -> None:
        self.told: list[tuple[str, tuple, dict]] = []
        self.labels: dict[str, float] = {}
        self.moves: list[Placed] = []
        self.lost: list[str] = []               # what was to be placed on something that is not there
        self.previous: tuple[str | None, float, float] = (None, 0.0, 0.0)
        self.length = 0.0

    def label(self, name: str, time: float) -> Sequence:
        self.told.append(("label", (name, time), {}))
        self.labels[name] = time
        return self

    def tween(self, names, start, end, lasts: float, easing: str = "quad-out", each: float = 0.0, origin: str = "first", **placed) -> Sequence:
        """Moves one value, or several that set out ``each`` after the one before. An ``end`` may be one for each of them."""
        self.told.append(("tween", (names, start, end, lasts, easing, each, origin), placed))
        names = (names,) if isinstance(names, str) else names
        ends = end if isinstance(end, tuple) else (end,) * len(names)
        found = self._start(**placed)
        if found is None:
            self.lost += names
            return self
        begins, said, hangs = found
        if len(names) > 1:
            said += f", each={each:g}, origin={origin!r}"
        for index, (name, value) in enumerate(zip(names, ends)):
            self.moves.append(Placed(name, begins + motion.stagger(index, each, count=len(names), origin=origin), lasts, start, value, easing, said, hangs))
        self.length = max(self.length, begins + each * (len(names) - 1) + lasts)
        return self if hangs[0] == "on" else self._next(names[0], begins, begins + each * (len(names) - 1) + lasts)

    def cue(self, name: str, **placed) -> Sequence:
        """Marks a moment, from which ``name`` is what :meth:`cued` answers."""
        self.told.append(("cue", (name,), placed))
        begins, said, hangs = self._start(**placed)
        self.moves.append(Placed(name, begins, 0.0, 0.0, 1.0, "linear", said, hangs))
        return self._next(name, begins, begins)

    def _next(self, name: str, begins: float, ends: float) -> Sequence:
        self.previous, self.length = (name, begins, ends), max(self.length, ends)
        return self

    def _start(self, at=0.0, offset=0.0, with_previous=None, after_previous=None, on=None):
        before, begins, ends = self.previous
        if on is not None:
            name, value = on
            when = self.when(name, value)
            return None if when is None else (when, f'on=("{name}", {value:g})', ("on", name))
        if with_previous is not None:
            return begins + with_previous, f"with_previous={with_previous:g}", ("with", before)
        if after_previous is not None:
            return ends + after_previous, f"after_previous={after_previous:g}", ("after", before)
        further = f", offset={offset:g}" if offset else ""
        if at in self.labels:
            return self.labels[at] + offset, f'at="{at}"{further}', ("label", at)
        return at + offset, f"at={at:g}{further}", ("time", None)

    def when(self, name: str, value: float) -> float | None:
        """When a value that only grows has come so far, in whichever of its moves takes it there.

        An easing answers how far a move is at a time and not when it is so
        far, so the moment is looked for by halving.
        """
        rests = 0.0
        for move in self.moves:
            if move.name != name:
                continue
            start = rests if move.start is None else move.start
            if start <= value <= move.end:
                before, after = 0.0, 1.0
                for _ in range(24):
                    middle = (before + after) / 2
                    short = start + motion.ease(move.easing)(middle) * (move.end - start) < value
                    before, after = (middle, after) if short else (before, middle)
                return move.begins + after * move.lasts
            rests = move.end
        return None

    def value(self, name: str, time: float) -> float:
        value = 0.0
        for move in self.moves:
            if move.name == name and move.lasts:
                if time < move.begins:
                    break
                value = motion.tween(time, value if move.start is None else move.start, move.end, move.lasts, move.begins, move.easing)
        return value

    @property
    def cues(self) -> list[Placed]:
        return [move for move in self.moves if not move.lasts]

    def cued(self, time: float) -> Placed | None:
        """The last cue at or before a time."""
        passed = [cue for cue in self.cues if cue.begins <= time]
        return max(passed, key=lambda cue: cue.begins) if passed else None

    def edited(self, name: str, **changed) -> Sequence:
        """The same sequence told again, but for one item, whose length, offset, label's time and so on are others."""
        def said(verb, given, placed):
            if given[0] != name:
                return given, placed
            if verb == "label":
                return (name, changed["time"]), placed
            if "lasts" in changed:
                given = (*given[:3], changed["lasts"], *given[4:])
            return given, placed | {word: value for word, value in changed.items() if word != "lasts"}
        return self._again((verb, *said(verb, given, placed)) for verb, given, placed in self.told)

    def without(self, name: str) -> Sequence:
        """The same sequence told again with one thing left out of it, and out of every group it was in."""
        def kept():
            for verb, given, placed in self.told:
                if given[0] == name:
                    continue
                if verb == "tween" and isinstance(given[0], tuple) and name in given[0]:
                    left = [(one, end) for one, end in zip(given[0], given[2]) if one != name]
                    given = (tuple(one for one, _ in left), given[1], tuple(end for _, end in left), *given[3:])
                yield verb, given, placed
        return self._again(kept())

    def _again(self, told) -> Sequence:
        made = Sequence()
        for verb, given, placed in told:
            getattr(made, verb)(*given, **placed)
        return made


# The title sequence of a film, which the head of the sheet plays, its book lists, and the section under that one edits.

OPEN, CREDITS, OUT = 0.4, 3.0, 6.9
LETTERS_SPREAD, LETTER_LASTS = 0.8, 0.6         # of the title: seconds from its first letter to its last, and how long one of them takes
ENTERS, LEAVES = 0.6, 0.35                      # of a credit: seconds to come on, and for the last of them to go
SHUTS = 0.15                                    # of a station, once the end of the line has passed it
FREEZE, HOLD = 5.0, 0.8                         # what the transport holds by itself, and for how long. The end is held as long

STATIONS = {"Morden": 0.08, "Kennington": 0.29, "Camden Town": 0.58, "High Barnet": 0.86}          # and how far along the line each is
CREDIT_LINES = {"credit 1": ("Written and directed by", "Ines Marlowe"), "credit 2": ("Director of photography", "Tomas Achterberg"),
                "credit 3": ("Music by", "Noor Halvorsen")}


@lru_cache(maxsize=1)
def titles() -> Sequence:
    sequence = (
        Sequence()
        .label("open", OPEN)
        .tween("title", 0, 1, LETTERS_SPREAD + LETTER_LASTS, "linear", at="open")
        .tween("line", 0, 1, 1.4, "cubic-in-out", with_previous=0.5)
        .tween("subtitle", 0, 1, 0.5, "quad-out", after_previous=0))
    for name, share in STATIONS.items():
        sequence.tween(name, 0, 1, 0.35, "back-out", on=("line", share))
    sequence.label("credits", CREDITS)
    for turn, name in enumerate(CREDIT_LINES):
        sequence.cue(name, at="credits", offset=round(1.3 * turn, 2))
    # The value of the line is its head up to 1 and its tail from there to 2, so that it goes off the way it came.
    sequence.tween(("title", "line", "subtitle"), None, (0, 2, 0), 0.5, "quad-in", each=0.15, origin="last", at=OUT)
    for name, share in STATIONS.items():
        sequence.tween(name, None, 0, SHUTS, "quad-in", on=("line", 1 + share))
    return sequence


def stay(sequence: Sequence, name: str) -> tuple[float, float, float]:
    """When a credit comes, when it starts to go, and when it has gone.

    The credits are printed on one blind, so what brings the next one takes
    the one before it away, and it goes for as long as the next one comes.
    The last goes with all the rest, and quicker.
    """
    cues = sorted(sequence.cues, key=lambda cue: cue.begins)
    begins = next(cue.begins for cue in cues if cue.name == name)
    out = min(move.begins for move in sequence.moves if move.start is None)
    due = next((cue.begins for cue in cues if cue.begins > begins), out)
    return (begins, due, due + ENTERS) if due < out else (begins, out, out + LEAVES)


def rolled(sequence: Sequence, name: str, time: float) -> float:
    """Where a credit is on the blind: 0 before it has come, 1 in the window, 2 when it has gone."""
    begins, goes, gone = stay(sequence, name)
    return motion.tween(time, 0, 1, ENTERS, begins, "cubic-out") + motion.tween(time, 0, 1, gone - goes, goes, "cubic-out" if gone - goes > LEAVES else "quad-in")


def on(sequence: Sequence, name: str, time: float) -> float:
    """How much of a credit is in the window, from 0 to 1."""
    return max(1 - abs(1 - rolled(sequence, name, time)), 0)


def transport(ran: float) -> tuple[float, bool]:
    """Where the sequence stands after it has run for a while, and whether it is held there: it plays to FREEZE, holds that frame, plays on, holds the end and begins again."""
    ran %= titles().length + 2 * HOLD
    if ran < FREEZE:
        return ran, False
    if ran < FREEZE + HOLD:
        return FREEZE, True
    return min(ran - HOLD, titles().length), ran - HOLD >= titles().length


def ran_to(at: float) -> float:
    """How long the transport has run when the sequence first stands at a time, so that it can be let go from there."""
    return at if at <= FREEZE else at + HOLD
