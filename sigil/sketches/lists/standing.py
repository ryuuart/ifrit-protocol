"""Where a row stands: three ways to have rows of unequal height in a column, by five things that move them.

A drawing is five rows in thirty-two pictures, one after another from left
to right, each row a band as high as it was seen. A row that travels is a
slope, one that jumps is a step, and a place that is held open is ground.

Three things are asked of each: how far a row went from one picture to the
next, whether the others kept off the place of one that was leaving, and for how
long two rows that do not pass one another lay over each other.
"""

from collections.abc import Callable
from functools import cache
from typing import NamedTuple

from sigil import Graphics, use_bounds
from sigil.elements import Element, box, canvas, column, grid, row, rule, text
from sigil.signals import Readable, computed, each, signal

from lists.drawing import ASH, INK, ROSE, RULE, WARM, filled, stroked, through
from lists.trials import Rows, Seen, run

LOW, FIRST, OPEN = 14, 20, 26                   # how high a row is, the first one, and what an open one has more
PICTURES, RATE, AT = 32, 15, 3                  # how many there are, how many a second, and in which the change comes
SPAN, HOLD = "0.35s", "0.6s"

STYLESHEET = [
    rule(".flow", transition=f"translate {SPAN} linear, height {SPAN} linear", ending_style=dict(height=0, transition=f"height {SPAN} linear {HOLD}")),
    rule(".placed", position="absolute", left=0, top=0, transition=f"translate {SPAN} linear, height {SPAN} linear", ending_style=dict(opacity=0, transition=f"opacity 100ms linear {HOLD}")),
    rule(".slotted", ending_style=dict(height=0, transition=f"height 1ms linear {HOLD}")),
    rule(".slow", transition=f"height {SPAN} linear", ending_style=dict(height=0, transition=f"height {SPAN} linear {HOLD}")),
]

Tall = Callable[[str], int]


def in_the_flow(rows: Rows, order: Readable[list[str]], tall: Tall) -> Element:
    """The rows are the column. Nothing else is said."""
    return column(each(order, lambda name: rows.made(name, lambda row: box(classes="flow", height=computed(lambda: tall(name))))))


def by_its_place(rows: Rows, order: Readable[list[str]], tall: Tall) -> Element:
    """Every row lies over the others and is moved down by the heights of those that are listed before it."""
    def one(name: str, place: Readable[int]) -> Element:
        above = computed(lambda: sum(tall(other) for other in order()[:place()]))
        return rows.made(name, lambda row: box(classes="placed", width=80, height=computed(lambda: tall(name)), translate_y=above))

    return box(each(order, one), position="relative", height=160)


def slot_and_card(rows: Rows, order: Readable[list[str]], tall: Tall, slot_classes: str = "slotted") -> Element:
    """A slot in the flow has the height, and a card follows it."""
    def one(name: str) -> list[Element]:
        slot = box(classes=slot_classes, height=computed(lambda: tall(name)))
        at = use_bounds(slot)
        return [slot, rows.made(name, lambda row: box(classes="placed", width=80, height=computed(lambda: tall(name)), translate_y=computed(lambda: at().y)))]

    return box(each(order, one), position="relative", height=160)


def slow_slot(rows: Rows, order: Readable[list[str]], tall: Tall) -> Element:
    return slot_and_card(rows, order, tall, "slow")


class Way(NamedTuple):
    said: str
    why: str
    component: Callable[[Rows, Readable[list[str]], Tall], Element]


WAYS = [
    Way("In the flow", "The layout knows every height and holds the gap. A row that changes places jumps there, since no transition sees what the layout moves.", in_the_flow),
    Way("By its place", "A row travels to the sum of the heights above it. One that has left the list is in no sum, so nothing holds its place.", by_its_place),
    Way("Slot and card", "An empty slot in the layout has the height and holds the gap. What is seen is a card, which travels to its slot. The tower above is made so.", slot_and_card),
    Way("The same, the slot slow", "The slot opens and shuts in 0.35 s, as its card does. The cards below follow a slot that is itself moving, begin their way again in every picture and come late.", slow_slot),
]


class Move(NamedTuple):
    said: str
    spoken: str                                 # the row that is spoken of
    first: Callable[["Stage"], None]
    then: Callable[["Stage"], None] | None = None


class Stage:
    """The list of a trial and which of its rows is open."""

    def __init__(self):
        self.order, self.opened = signal([*"abcde"]), signal("")

    def tall(self, name: str) -> int:
        return (FIRST if self.order()[:1] == [name] else LOW) + (OPEN if self.opened() == name else 0)


MOVES = [
    Move("Two pass", "d", lambda stage: stage.order.set([*"adbce"])),
    Move("One goes", "b", lambda stage: stage.order.set([*"acde"])),
    Move("One opens", "b", lambda stage: stage.opened.set("b")),
    Move("One goes, one passes", "b", lambda stage: stage.order.set([*"adce"])),
    Move("One goes, and is called back", "b", lambda stage: stage.order.set([*"acde"]), lambda stage: stage.order.set([*"abcde"])),
]
BACK = AT + 6


@cache
def filmed(way: int, move: int) -> list[list[Seen]]:
    stage, asked = Stage(), MOVES[move]
    changes = {AT: lambda page: asked.first(stage)}
    if asked.then:
        changes[BACK] = lambda page: asked.then(stage)
    return run(lambda rows: box(WAYS[way].component(rows, stage.order, stage.tall), stylesheet=STYLESHEET), changes, PICTURES, rate=RATE)


def jump(film: list[list[Seen]]) -> float:
    """How far a row went from one picture to the next, at the most."""
    tops = [{row.number: row.top for row in picture} for picture in film]
    return max(abs(now[number] - before[number]) for before, now in zip(tops, tops[1:]) for number in now if number in before)


class Verdict(NamedTuple):
    step: float
    is_held: bool | None                        # None where no row leaves
    lies_over: float                            # seconds

    @property
    def faults(self) -> tuple[bool, bool, bool]:
        return self.step > 12, self.is_held is False, self.lies_over > 0.1


def verdict(film: list[list[Seen]]) -> Verdict:
    """What is asked of every way: read off the pictures and nothing else."""
    first, last = ({row.number: place for place, row in enumerate(row for row in picture if not row.is_leaving)} for picture in (film[0], film[-1]))
    covered, over, leaves = False, 0, False
    for picture in film:
        lie = False
        for place, one in enumerate(picture):
            for other in picture[place + 1:]:
                shared = min(one.top + one.height, other.top + other.height) - max(one.top, other.top)
                if one.is_leaving or other.is_leaving:
                    covered |= shared > 1.5
                elif {one.number, other.number} <= first.keys() & last.keys():
                    is_kept = (first[one.number] < first[other.number]) == (last[one.number] < last[other.number])
                    lie |= is_kept and shared > 1.5
        leaves |= any(row.is_leaving for row in picture)
        over += lie
    return Verdict(jump(film), None if not leaves else not covered, over / RATE)


def bands(film: list[list[Seen]], spoken: str, changes: list[int]) -> Element:
    names = {row.number: row.item for picture in film for row in picture}

    def draw(pen: Graphics) -> None:
        wide = pen.width / len(film)
        for at in changes:
            stroked(pen, RULE, 1)
            pen.line(wide * at, 0, wide * at, pen.height)
        for number, name in sorted(names.items(), key=lambda pair: pair[1] == spoken):
            shown = [(picture, row) for picture, rows in enumerate(film) for row in rows if row.number == number]
            top = [(wide * (picture + side), row.top + 0.5) for picture, row in shown for side in (0, 1)]
            foot = [(wide * (picture + side), row.top + row.height - 1.5) for picture, row in shown for side in (0, 1)]
            filled(pen, ROSE if name == spoken else "#dedacf")
            pen.polygon([*top, *reversed(foot)])
            stroked(pen, WARM if name == spoken else INK, 1.6 if name == spoken else 0.9)
            through(pen, top)

    return canvas(draw, height=98)


def crossing() -> Element:
    cells: list[Element] = [box()]
    cells += [text(move.said, font_size=13, font_weight=700, height=17) for move in MOVES]
    for way, how in enumerate(WAYS):
        cells.append(box(text(how.said, font_size=13, font_weight=700), text(how.why, font_size=11, color=ASH), gap=3))
        for move, asked in enumerate(MOVES):
            film = filmed(way, move)
            found = verdict(film)
            said = (f"step {found.step:.0f}", "" if found.is_held is None else "place held" if found.is_held else "place taken", f"over {found.lies_over:.1f} s")
            cells.append(box(bands(film, asked.spoken, [AT, *([BACK] if asked.then else [])]),
                             row(*(text(word, width=width, font_size=10.5, color=WARM if fault else ASH, font_weight=700 if fault else 400) for word, fault, width in zip(said, found.faults, (52, 74, 56))), gap=0), gap=3))
    return grid(*cells, grid_template_columns="150px repeat(5, minmax(0px, 1fr))", column_gap=22, row_gap=14)
