"""What a row is known by: one tower listed in four ways, and the same thing done to all of them.

``each`` knows a row by its item. So what is put in the list decides which row
is which after a change: the car, a place, all that is shown, or the whole
list as one. In a drawing of a change the rows stand at the left as they were
and at the right as they are, and a line joins what is one row.
"""

from collections.abc import Callable, Sequence
from functools import cache
from typing import NamedTuple

from sigil import Graphics, kit
from sigil.elements import Element, box, canvas, column, grid, text
from sigil.signals import computed, each, signal

from lists.drawing import ASH, FAINT, INK, WARM, bar, dot, stroked, words
from lists.race import ENTRIES
from lists.trials import Rows, Seen, run

#: How the list is written, each a call. ``order`` holds numbers of cars and ``gaps`` what each is behind the first.
KNOWN_BY = {
    "the car": lambda order, gaps, card, tower: each(order, card),
    "the place": lambda order, gaps, card, tower: each(computed(lambda: range(len(order()))), card),
    "all it shows": lambda order, gaps, card, tower: each(computed(lambda: [(number, gaps()[number]) for number in order()]), card),
    "nothing": lambda order, gaps, card, tower: each(computed(lambda: [tuple(order())]), tower),
}
COMES_OF_IT = {
    "the car": "Whoever moves, takes the row along.",
    "the place": "Rows stay where they are, and cars pass through them.",
    "all it shows": "One number is another, and so is the row.",
    "nothing": "The list is one thing. If it is another, all is.",
}


class Change(NamedTuple):
    said: str
    why: str
    order: list[str]
    gaps: dict[str, str] = {}


START = ["12", "7", "31", "5", "50"]
GAPS = {"12": "", "7": "1.9", "31": "2.2", "5": "8.0", "50": "9.4", "8": "0.7"}
OPENED = "31"                                   # the row that somebody opened before anything changed
CHANGES = [
    Change("A gap ticks", "5 is 0.2 nearer. Nobody moves.", START, {"5": "7.8"}),
    Change("A pass", "31 goes by 7 on the straight.", ["12", "31", "7", "5", "50"]),
    Change("A car out", "7 stops, and stays there.", ["12", "31", "5", "50"]),
    Change("A car back", "8 comes out of the garage, second.", ["12", "8", "7", "31", "5", "50"]),
]


class Outcome(NamedTuple):
    before: list[Seen]
    after: list[Seen]
    was: Sequence[str]                          # the car that stood at each place, before and after
    now: Sequence[str]
    opened: int                                 # the number of the row that was opened

    @property
    def made(self) -> int:
        return len({row.number for row in self.after} - {row.number for row in self.before})

    @property
    def ended(self) -> int:
        return len({row.number for row in self.before} - {row.number for row in self.after})

    @property
    def travelled(self) -> int:
        places = {row.number: place for place, row in enumerate(self.before)}
        return sum(places.get(row.number, place) != place for place, row in enumerate(self.after))

    def stands_for(self, number: int) -> tuple[str, str | None]:
        """The car a row had, and the one it has now, or ``None`` where it is gone."""
        was = next(car for row, car in zip(self.before, self.was) if row.number == number)
        return was, next((car for row, car in zip(self.after, self.now) if row.number == number), None)


@cache
def outcome(known_by: str, place: int) -> Outcome:
    """A change done to a tower that is listed in one of the ways."""
    change = CHANGES[place]
    order, gaps = signal(START), signal(GAPS)

    def component(rows: Rows) -> Element:
        def card(item) -> Element:
            return rows.made(str(item), lambda row: box(height=20))

        def tower(cars: tuple[str, ...]) -> Element:
            return column(*(card(number) for number in cars))

        return column(KNOWN_BY[known_by](order, gaps, card, tower))

    def apply(page) -> None:
        order.set(change.order)
        gaps.set({**GAPS, **change.gaps})

    before, after = (film for film in run(component, {1: apply}, 2))
    return Outcome(before, after, START, change.order, before[START.index(OPENED)].number)


STEP, EDGE = 17, 30


def joined(found: Outcome, labels: Callable[[str], str] = str, edge: float = EDGE, marks_opened: bool = True) -> Element:
    """Before at the left and after at the right, with a line for every row that is in both."""
    def draw(pen: Graphics) -> None:
        left, right = edge, pen.width - edge
        at = {row.number: place for place, row in enumerate(found.after)}
        down = lambda place: STEP * place + 9.5
        for place, (row, was) in enumerate(zip(found.before, found.was)):
            y = down(place)
            opened = marks_opened and row.number == found.opened
            words(pen, labels(was), left - 7, y + 4, 11, INK, 700 if opened else 400, "right")
            if row.number not in at:
                stroked(pen, INK, 2.2 if opened else 1.2)
                pen.line(left, y, left + 20, y)
                bar(pen, left + 20, y, INK, 4)
                continue
            became = found.now[at[row.number]]
            wrong = became != was
            stroked(pen, WARM if wrong else INK, 2.6 if opened else 1.4 if wrong else 1.1)
            there = down(at[row.number])
            middle = (left + right) / 2
            pen.bezier(left, y, middle, y, middle, there, right, there)
        for place, (row, now) in enumerate(zip(found.after, found.now)):
            y = down(place)
            known = next((other for other in found.before if other.number == row.number), None)
            wrong = known is not None and found.stands_for(row.number)[0] != now
            opened = marks_opened and row.number == found.opened
            if known is None:
                stroked(pen, FAINT, 1.2)
                pen.line(right - 20, y, right, y)
                dot(pen, right - 20, y, INK, 2.6)
            words(pen, labels(now), right + 7, y + 4, 11, WARM if wrong else INK, 700 if opened or wrong else 400)

    return canvas(draw, height=STEP * max(len(found.before), len(found.after)) + 2)


def says(found: Outcome) -> str:
    was, now = found.stands_for(found.opened)
    held = "31 is still open" if now == was else "What was open is gone" if now is None else f"What was open shows {now}"
    return f"{held}\n{found.made} made, {found.ended} ended, {found.travelled} travelled"


def crossing() -> Element:
    """Four ways to write a list, by four things that become of it."""
    cells: list[Element] = [box()]
    for name, written in KNOWN_BY.items():
        cells.append(box(text(f"By {name}" if name != "nothing" else "By nothing", font_size=13, font_weight=700),
                         text(COMES_OF_IT[name], font_size=11, color=ASH), text(kit.source(written), font_family=kit.MONO, font_size=9.5, line_height="12.5px", color=INK), gap=3))
    for place, change in enumerate(CHANGES):
        cells.append(box(text(change.said, font_size=13, font_weight=700), text(change.why, font_size=11, color=ASH), gap=3))
        for name in KNOWN_BY:
            found = outcome(name, place)
            is_right = found.stands_for(found.opened)[1] == OPENED
            cells.append(box(joined(found), text(says(found), font_size=10.5, line_height="13px", color=ASH if is_right else WARM), gap=3))
    totals = [sum(outcome(name, place).made for place in range(len(CHANGES))) for name in KNOWN_BY]
    cells.append(text("Bodies run for the four", font_size=13, font_weight=700))
    cells += [text(str(total), font_size=22, font_weight=700, line_height=1) for total in totals]
    return grid(*cells, grid_template_columns="150px repeat(4, minmax(0px, 1fr))", column_gap=26, row_gap=14)


# One name twice.

BROTHERS = ["64", "46", "33", "77"]
PAIRED = [
    Change("Keane passes one of them", "The first Reyes is first of the two still.", ["46", "64", "33", "77"]),
    Change("The first Reyes is out", "Nothing else is another, and the list has only lost one.", ["46", "33", "77"]),
    Change("He is out as Sato passes the other", "Both in one picture. The first name goes to the first row.", ["46", "77", "33"]),
]


@cache
def paired(place: int, by_name: bool) -> Outcome:
    cars = signal(BROTHERS)
    listed = {number: ENTRIES[number].name if by_name else number for number in BROTHERS}

    def component(rows: Rows) -> Element:
        return column(each(computed(lambda: [listed[number] for number in cars()]), lambda name: rows.made(name, lambda row: box(height=20))))

    before, after = run(component, {1: lambda page: cars.set(PAIRED[place].order)}, 2)
    return Outcome(before, after, BROTHERS, PAIRED[place].order, 0)


def brothers() -> Element:
    """Three changes to a list in which two drivers have one surname, listed by that and by number."""
    def label(number: str) -> str:
        return f"{ENTRIES[number].name} {number}"

    cells: list[Element] = [box(), text("each(surnames, card)", font_family=kit.MONO, font_size=10.5), text("each(numbers, card)", font_family=kit.MONO, font_size=10.5)]
    for place, change in enumerate(PAIRED):
        cells.append(box(text(change.said, font_size=12, font_weight=700, line_height="14px"), text(change.why, font_size=10.5, line_height="13px", color=ASH), gap=3))
        for by_name in (True, False):
            found = paired(place, by_name)
            wrong = [found.stands_for(row.number) for row in found.before]
            mistaken = [(was, now) for was, now in wrong if now is not None and now != was]
            cells.append(box(joined(found, label, 58, marks_opened=False),
                             text(f"{mistaken[0][1]} has the row of {mistaken[0][0]}, with its laps" if mistaken else "Each has its own", font_size=10.5, color=WARM if mistaken else ASH), gap=3))
    cells += [text("The rule", font_size=12, font_weight=700), text("What both lists begin with and end with keeps its rows. A list that has only lost some has the rest in their order. In any other, the first of two equal goes to the first.",
                                                                font_size=11, line_height="14px", color=ASH),
              text("Nothing says that it was a guess. List what is one of a kind, and have the row look up the name.", font_size=11, line_height="14px", color=ASH)]
    return grid(*cells, grid_template_columns="130px repeat(2, minmax(0px, 1fr))", column_gap=16, row_gap=12)
