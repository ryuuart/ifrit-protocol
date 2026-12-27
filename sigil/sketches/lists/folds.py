"""Lists that are folded shut while the race goes on, and one that is empty most of the time. All three are live."""

from collections.abc import Callable
from textwrap import dedent

from sigil import Frame, Graphics, kit, on_cleanup, use_frame
from sigil.elements import Element, box, canvas, column, row, rule, text
from sigil.signals import Readable, computed, each, signal, when

from lists.board import Board
from lists.drawing import ASH, INK, RULE, WARM, bar, dot, filled, stroked, words
from lists.race import ENTRIES

ROW = 22
SHUT, AGAIN = (1.0, 6.0), 16.0                  # from when until when the two are folded shut, and the seconds after which they are again
SECONDS, LANE = 40.0, 13.0                      # of the sheet on a chart, and how high the line of a car is

STYLESHEET = [
    rule(".heading_row", gap=8, align_items="center", font_size=13, font_weight=700, height=24),
    rule(".heading_row:hover", color=WARM),
    rule(".arrow", width=8, height=8, border_width=(0, 1.8, 1.8, 0), border_color="currentcolor", rotate="-45deg", transition="rotate 300ms ease-out", margin_left=2, margin_right=4),
    rule(".arrow.open", rotate="45deg"),
    rule(".fold", position="relative", overflow="hidden", transition="height 350ms ease-in-out", starting_style=dict(height=0), ending_style=dict(height=0)),
    rule(".folded", position="absolute", left=0, right=0, height=ROW, align_items="center", gap=8, font_size=12, border_width=(1, 0, 0, 0), border_color=RULE,
         font_variant_numeric="tabular-nums", transition="translate 300ms ease-in-out, opacity 300ms", starting_style=dict(opacity=0), ending_style=dict(opacity=0)),
    rule(".nobody", position="absolute", left=0, top=4, color=ASH, font_size=12, transition="opacity 300ms", starting_style=dict(opacity=0), ending_style=dict(opacity=0)),
]


class Life:
    """One row of a fold: when it was made, when it ended, and what it counts itself."""

    def __init__(self, name: str, made: float):
        self.name, self.made, self.ended = name, made, None
        self.seconds = signal(0.0)


def made_outside(is_open, names, car, nobody, fold):
    cars = each(names, car, fallback=nobody)
    return when(is_open, lambda: fold(cars))


def made_as_it_opens(is_open, names, car, nobody, fold):
    return when(is_open, lambda: fold(
        each(names, car, fallback=nobody)))


def fold(title: str, names: Readable[list[str]], time: Readable[float], lanes: list[str], *, way: Callable[..., Element] = made_outside, folds: bool = True, nobody: str = "Nobody") -> list[Element]:
    """A heading over a list, and a chart of the rows it has had."""
    lives: list[Life] = []
    shut: list[list[float | None]] = []                 # from when until when it was
    told = signal(None)                                 # what a click said last
    by_itself = computed(lambda: not (folds and SHUT[0] <= time() % AGAIN < SHUT[1]))
    is_open = computed(lambda: by_itself() if told() is None else told())

    @use_frame
    def mark(frame: Frame) -> None:
        if not is_open() and (not shut or shut[-1][1] is not None):
            shut.append([frame.time, None])
        elif is_open() and shut and shut[-1][1] is None:
            shut[-1][1] = frame.time

    def live(name: str) -> Life:
        life = Life(name, time.peek())

        @use_frame
        def runs(frame: Frame) -> None:
            if life not in lives:               # the one that a row goes on with after a save is there already
                lives.append(life)
            life.ended = None                   # what the one before it said at a save
            life.seconds.set(life.seconds() + frame.delta)

        on_cleanup(lambda: setattr(life, "ended", time.peek()))
        return life

    def car(number: str, place: Readable[int]) -> Element:
        life = live(number)
        return row(text(computed(lambda: str(place() + 1)), width=14, color=ASH), text(number, width=20, font_weight=700), text(ENTRIES[number].name),
                   text(computed(lambda: f"{life.seconds():.0f} s"), margin_left="auto"), classes="folded", translate_y=computed(lambda: ROW * place()))

    def empty() -> Element:
        live("")
        return text(nobody, classes="nobody")

    def chart(pen: Graphics) -> None:
        """A line for each row, from when it was made, in the lane of its car. Grey is where the fold was shut."""
        now, left = time(), 26
        wide = pen.width - left - 24
        across = lambda second: left + max(0.0, second - now + SECONDS) * wide / SECONDS
        for since, until in shut:
            if until is None or until > now - SECONDS:
                filled(pen, "#e2ded2")
                pen.rect(across(since), 0, across(now if until is None else until) - across(since), LANE * len(lanes) + 2)
        for lane, name in enumerate(lanes):
            words(pen, name or "\N{EM DASH}", 0, LANE * lane + 11, 10, INK if name else ASH, 600)
        for life in lives:
            if life.name not in lanes or (life.ended is not None and life.ended < now - SECONDS):
                continue
            y = LANE * lanes.index(life.name) + 7.5
            ends = now if life.ended is None else life.ended
            inked = INK if life.name else ASH
            stroked(pen, inked, 1.6)
            pen.line(across(life.made), y, across(ends), y)
            if life.made > now - SECONDS:
                dot(pen, across(life.made), y, inked, 2.6)
            if life.ended is None:
                words(pen, f"{life.seconds.peek():.0f} s", pen.width, y + 3.5, 10, INK, 600, "right")
            else:
                bar(pen, across(ends), y, inked, 4)

    height = computed(lambda: ROW * max(len(names()), 1) + 2)
    count = text(computed(lambda: str(len(names()))), margin_left="auto", font_weight=400)
    return [column(row(box(classes=["arrow", {"open": is_open}]), title, count, classes="heading_row", on_click=lambda: told.set(not is_open())),
                   box(way(is_open, names, car, empty, lambda cars: box(cars, classes="fold", height=height)), height=5 * ROW + 4)),
            canvas(chart, height=LANE * len(lanes) + 4)]


def folds(board: Board, time: Readable[float]) -> list[Element]:
    of_class = computed(lambda: [number for number in board.order() if ENTRIES[number].group == "GT"])
    lanes = [number for number, entry in ENTRIES.items() if entry.group == "GT"]

    def written(way: Callable[..., Element]) -> Element:
        return kit.listing(*dedent(kit.source(way).split("\n", 1)[1]).splitlines(), marked="each", font_size=10, line_height=1.45, height=30)

    return [kit.comparison(
        kit.figure(written(made_outside), *fold("GT", of_class, time, lanes), label="The list is made outside the fold",
                   caption="While it is shut the rows are not seen, and go on counting. As it opens the order is up to date. Sato stopped for longer than a row takes to leave here, so he came back to a new row."),
        kit.figure(written(made_as_it_opens), *fold("GT", of_class, time, lanes, way=made_as_it_opens), label="The list is made as the fold opens",
                   caption="While it is shut there is no list. Every time it opens every row is new and counts from 0. The two differ by where one line stands."),
        kit.figure(kit.listing("each(names, car, fallback=nobody)", marked="fallback", font_size=10, line_height=1.45, height=30), *fold("Garage", board.garage, time, ["8", ""], folds=False, nobody="Nobody in the garage"), label="A list with nobody in it",
                   caption="The empty message is a row too, made each time the list empties. It was gone while car 8 was in the garage."),
    )]
