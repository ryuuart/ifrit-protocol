"""A board of departures fed by messages from another thread, each a row that comes as it is heard and goes as five came after it.

The desk that sends them is a source of the sketch's own: a function that a
feed starts, on a thread of its own, with what to call with each message. A
message is the bytes of a line of JSON, as one of a network is. One in a
hundred is cut short, and costs itself alone: the board says it missed one,
and the next is shown.

The picture is the same at every run. The desk has no clock: each frame tells
it the time by a queue and waits until it has sent what is due by then, all of
it made of one seed. The next frame hears it, before anything else is done.

EDIT THESE FIRST
  PACE — the seconds from one message to the next.
  CUT_SHORT — which of every hundred cannot be read.
  PLACES — where they go.
"""

import json
from collections.abc import Callable
from contextlib import suppress
from queue import Empty, Queue
from random import Random
from threading import Event, Thread

from sigil import Frame, sketch, use_frame
from sigil.elements import Element, box, row, rule, text, var
from sigil.feed import Feed, Message
from sigil.signals import Readable, computed, each, signal

PACE = 0.4
CUT_SHORT = 3
PLACES = ["Lisbon", "Oslo", "Naples", "Tallinn", "Porto", "Bergen", "Athens", "Riga", "Seville", "Turin"]

HEIGHT, ROWS = 48, 5

STYLESHEET = [
    rule(":root", background="#0f151c", color="#e6edf3", padding=36, gap=20, font_size=18, variables=dict(faint="#7d8894")),
    rule(".head", align_items="center", gap=10),
    rule(".title", font_size=26, font_weight=600, margin_right="auto"),
    rule(".lamp", width=10, height=10, border_radius=5),
    rule(".said", color=var("faint")),
    rule(".departure", position="absolute", left=0, right=0, height=HEIGHT - 8, padding_left=16, padding_right=16,
         align_items="center", background="#1a232d", border_radius=8, transition="translate 200ms ease-out, opacity 250ms",
         starting_style=dict(opacity=0), ending_style=dict(opacity=0, translate_x=40)),
    rule(".leaves", width=80, color=var("faint")),
    rule(".flight", width=110),
    rule(".gate", margin_left="auto", color=var("faint")),
]


def printed(number: int, chance: Random) -> bytes:
    """The message of a number, as it is sent."""
    said = json.dumps({
        "number": number, "leaves": f"{6 + number // 12:02}:{number * 5 % 60:02}", "to": chance.choice(PLACES),
        "flight": f"{chance.choice('KLNQ')}{chance.choice('ARTY')} {chance.randrange(100, 1000)}", "gate": chance.randrange(1, 40),
    }).encode()
    return said[:30] if number % 100 == CUT_SHORT else said


def desk(asked: Queue[float], sent: Queue[None]) -> Callable[[Callable[[bytes], None]], Callable[[], None]]:
    """A source that sends what is due by each time it is asked, and says once it has."""
    def source(arrive: Callable[[bytes], None]) -> Callable[[], None]:
        ended = Event()

        def run() -> None:
            chance, number = Random(4), 0
            while not ended.is_set():
                with suppress(Empty):
                    time = asked.get(timeout=0.1)
                    while number * PACE <= time:
                        arrive(printed(number, chance))
                        number += 1
                    sent.put(None)

        Thread(target=run, daemon=True).start()
        return ended.set

    return source


@sketch(size=(640, 380), duration=6, capture_at=2.35)
def departures_function() -> Element:
    asked, sent = Queue(), Queue()
    board, heard, missed = signal([]), signal(0), signal(0)

    def hear(message: Message):
        heard.set(heard() + 1)
        missed.set(message.data["number"] + 1 - heard())
        board.set([message, *board()][:ROWS])

    feed = Feed(desk(asked, sent), on_message=hear, decode=json.loads)

    @use_frame
    def ask(frame: Frame):
        asked.put(frame.time)
        sent.get(timeout=5)

    def departure(message: Message, place: Readable[int]) -> Element:
        said = message.data
        return row(
            text(said["leaves"], classes="leaves"), text(said["flight"], classes="flight"), text(said["to"]),
            text(f"Gate {said['gate']}", classes="gate"),
            classes="departure", translate_y=computed(lambda: HEIGHT * place()),
        )

    return box(
        row(
            text("Departures", classes="title"),
            box(classes="lamp", background=computed(lambda: "#ff9d7a" if feed.error() else "#7ee0c5" if feed.open() else "#7d8894")),
            text(computed(lambda: "One could not be read" if feed.error() else f"{heard()} heard, {missed()} missed"), classes="said"),
            classes="head",
        ),
        box(each(board, departure), position="relative", flex_grow=1),
        stylesheet=STYLESHEET,
    )
