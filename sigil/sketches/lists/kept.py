"""What a row has, and what each thing that may happen to it leaves of that.

Every mark is read off a row. A small tower is run in which car 7 comes second,
passes the first and is opened by a click. Then the thing happens, and what the
row of 7 shows after it is held against what it showed before. The columns of
the saves and of the restart are read in the same way from the tower of part 8.
A plain value that is as it was in a row that counts from 0 was worked out
again there, and not kept.
"""

from collections.abc import Callable
from functools import cache
from typing import NamedTuple

from sigil import Graphics, use_frame
from sigil.elements import Element, box, canvas, column, grid, rule, text, row as line
from sigil.signals import Readable, computed, each, signal
from sigil.testing import Mounted, mount

from lists import folds, saved
from lists.drawing import ASH, INK, RULE, WARM, dot, stroked

SPOKEN = "7"
HAS = {
    "Its body": "it was run for this row, and is not run again",
    "What it counts": "count = signal(0)",
    "What was opened": "a signal that a click writes",
    "A plain value, read later": "came = place.peek(), in a computed or a handler",
    "A plain value, read in the body": "came = place.peek(), then text(came)",
    "The laps of its car": "a signal kept outside the row, by the number",
}


class Had(NamedTuple):
    """What a row shows of what it has, in the order of ``HAS``."""

    body: int
    count: int
    opened: str
    later: str
    straight: str
    laps: int

    def goes_on(self, after: "Had") -> tuple[bool, ...]:
        counts_on = after.count > self.count
        return after.body == self.body and counts_on, counts_on, after.opened == self.opened, counts_on and after.later == self.later, counts_on and after.straight == self.straight, after.laps >= self.laps


class Lists(NamedTuple):
    order: signal
    watched: signal                             # a second list
    is_open: signal                             # whether the fold round the list is
    lane: signal                                # in which column car 7 stands, where that is a value


Component = Callable[[Lists, Callable[..., Element]], Element]
Event = Callable[[Lists, Mounted], object]
STYLESHEET = [rule(".trial", height=20, width=90, transition="height 0.2s, opacity 0.2s", ending_style=dict(height=0, opacity=0, transition="height 0.3s 0.3s, opacity 0.3s 0.3s"))]


def folded(way: Callable[..., Element]) -> Component:
    return lambda lists, car: box(way(lists.is_open, lists.order, car, None, box))


def open_and_shut(lists: Lists, page: Mounted) -> None:
    lists.is_open.set(False)
    page.advance(12)
    lists.is_open.set(True)


def away_for(pictures: int) -> Event:
    def goes(lists: Lists, page: Mounted) -> None:
        lists.order.set(["12", "5"])
        page.advance(pictures)
        lists.order.set(["7", "12", "5"])
    return goes


def to_the_other(lists: Lists, page: Mounted) -> None:
    lists.order.set(["12", "5"])
    lists.watched.set(["7", "50"])


def one_list(lists: Lists, car: Callable[..., Element]) -> Element:
    return column(each(lists.order, car))


def two_lists(lists: Lists, car: Callable[..., Element]) -> Element:
    return column(each(lists.order, car), each(lists.watched, car))


@cache
def happens(component: Component, event: Event) -> tuple[bool, ...]:
    """What goes on of each thing that the row of 7 has."""
    lists = Lists(signal(["12", "7", "5"]), signal(["50"]), signal(True), signal(0))
    laps = {number: signal(4) for number in ("12", "7", "5", "50")}
    made: list[tuple[str, Element, list[Element]]] = []        # the number, the row, and its texts

    def car(number: str, place: Readable[int]) -> Element:
        count, opened = signal(0), signal(False)
        came = place.peek() + 1
        use_frame(lambda frame: count.set(count() + 1))
        shown = [text(count), text(computed(lambda: str(opened()))), text(computed(lambda: str(came))), text(f"{came}"), text(laps[number])]
        thing = line(*shown, classes="trial", margin_left=computed(lambda: 90 * lists.lane() if number == SPOKEN else 0), on_click=lambda: opened.set(not opened()))
        made.append((number, thing, shown))
        return thing

    def had() -> Had:
        body, shown = next((body, shown) for body, (number, thing, shown) in reversed([*enumerate(made)]) if number == SPOKEN and thing.parent is not None)
        count, is_open, later, straight, driven = map(page.words, shown)
        return Had(body, int(count), is_open, later, straight, int(driven))

    with mount(lambda: box(component(lists, car), stylesheet=STYLESHEET), size=(200, 120), fps=15, target="cpu") as page:
        page.advance(10)
        lists.order.set(["7", "12", "5"])
        page.advance(4)
        page.click(next(thing for number, thing, _ in made if number == SPOKEN))
        page.advance(4)
        before = had()
        assert before.opened == "True" and before.later == before.straight == "2"
        event(lists, page)
        page.advance(3)
        return before.goes_on(had())


def of_saves(part: int) -> tuple[bool, ...]:
    """The same from the tower that is saved, where the part of that number begins."""
    parts = saved.run()
    return Had(*parts[part - 1].moments[-1].rows[SPOKEN][1:]).goes_on(Had(*parts[part].moments[0].rows[SPOKEN][1:]))


def events() -> list[tuple[str, str, tuple[bool, ...]]]:
    """Each event, the part it is shown in, and for each thing a row has whether it goes on."""
    return [
        ("It is passed", "1", happens(one_list, lambda lists, page: lists.order.set(["12", "7", "5"]))),
        ("Called back in time", "3", happens(one_list, away_for(5))),
        ("Called back too late", "3", happens(one_list, away_for(14))),
        ("Folded shut, the list made outside", "6", happens(folded(folds.made_outside), open_and_shut)),
        ("Folded shut, the list made as it opens", "6", happens(folded(folds.made_as_it_opens), open_and_shut)),
        ("Its name goes to another list", "7", happens(two_lists, to_the_other)),
        ("Its column is a value, and changes", "7", happens(one_list, lambda lists, page: lists.lane.set(1))),
        ("A save of what runs later", "8, S2", of_saves(2)),
        ("A save of what the body read", "8, S1", of_saves(1)),
        ("A restart", "8", of_saves(len(saved.EDITS) + 1)),
    ]


def mark(goes_on: bool) -> Element:
    def draw(pen: Graphics) -> None:
        if goes_on:
            dot(pen, 7, 7, INK, 5)
        else:
            stroked(pen, WARM, 1.8)
            pen.circle(7, 7, 4.5)

    return canvas(draw, width=14, height=14)


def table() -> Element:
    columns = events()
    cells: list[Element] = [box(text("\N{BLACK CIRCLE}  goes on", font_size=11), text("\N{WHITE CIRCLE}  begins anew", font_size=11, color=WARM), gap=2, justify_content="flex-end", padding_bottom=6)]
    cells += [box(text(said, font_size=11.5, font_weight=600, line_height="14px"), text(f"part {part}", font_size=10.5, color=ASH), gap=3, justify_content="space-between", padding=(0, 10, 6, 0)) for said, part, _ in columns]
    for place, (name, how) in enumerate(HAS.items()):
        edge = dict(border_width=(1, 0, 0, 0), border_color=RULE, padding=(7, 0))
        cells.append(box(text(name, font_size=12.5, font_weight=700), text(how, font_size=10.5, color=ASH), gap=1, **edge))
        cells += [box(mark(goes[place]), justify_content="center", align_items="flex-start", **edge) for _, _, goes in columns]
    return grid(*cells, grid_template_columns=f"270px repeat({len(columns)}, minmax(0px, 1fr))", column_gap=0, row_gap=0)
