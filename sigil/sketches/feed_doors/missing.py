"""Something is missing: messages that lack a fact, by three readers, and a door that one bad message does not close."""

import json
from collections.abc import Callable
from contextlib import suppress
from math import floor
from pathlib import Path
from queue import Empty, Queue
from random import Random
from threading import Event, Thread

from sigil import Frame, Graphics, kit, use_frame
from sigil.elements import Element, box, canvas, row, text
from sigil.feed import Feed, Message
from sigil.signals import Readable, computed, each, signal

from feed_doors import reading, writing
from feed_doors.drawing import ASH, CELL, FAINT, INK, RED, filled, line, stroked, words

FACTS = "flight", "miles", "altitude", "speed"


def strict(raw: bytes) -> dict:
    said = json.loads(raw)
    numbers = {fact: float(said[fact])
               for fact in FACTS[1:]}
    return numbers | {"flight": said["flight"]}


def taken(said: dict, other) -> dict:
    """The facts of a message, with `other` for each that is not there or is a word where a number should be."""
    kinds = {fact: str if fact == "flight" else (int, float) for fact in FACTS}
    return {fact: said[fact] if isinstance(said.get(fact), kind) else other for fact, kind in kinds.items()}


def lenient(raw: bytes) -> dict:
    said = json.loads(raw)
    return taken(said, 0)


def careful(raw: bytes):
    said = json.loads(raw)
    if said.get("type", "aircraft") == "aircraft":
        yield taken(said, None)


READERS = {"Strict: all of it or nothing": strict, "Lenient: what is missing is 0": lenient, "Careful: what is missing is unknown": careful}

# One flight on its way in, a report every twenty seconds, of which the sixth is not as it should be.
SOUND = [{"flight": "LQA327", "miles": 9.4 - 0.85 * step, "altitude": round(3000 - 265 * step), "speed": 148 - step} for step in range(9)]
BAD = 5


def spoiled(change: Callable[[dict], object]) -> bytes:
    said = change(dict(SOUND[BAD]))
    return said if isinstance(said, bytes) else json.dumps(said).encode()


def without(fact: str) -> Callable[[dict], dict]:
    return lambda said: {name: value for name, value in said.items() if name != fact}


FAULTS = {
    "Nothing is wrong": lambda said: said,
    "No name": without("flight"),
    "No altitude": without("altitude"),
    "No speed": without("speed"),
    "A word for a number": lambda said: said | {"altitude": "low"},
    "A kind that nobody reads": lambda said: {"type": "weather", "wind": 14},
    "Cut short": lambda said: json.dumps(said).encode()[:44],
}
WIDE, DEEP = 10.2, 3300                 # the miles and the feet that are seen


def word(said: dict, before: dict) -> tuple[str, str]:
    """The name and the word that the board shows after a message. What is not known is as it was."""
    known = {fact: before[fact] if said[fact] is None else said[fact] for fact in FACTS}
    if known["altitude"] < 100:
        return known["flight"] or "?", "LANDED"
    minutes = 60 * known["miles"] / known["speed"] if known["speed"] else 99
    return known["flight"] or "?", f"{minutes:.0f} MIN"


def seen(read: Callable[[bytes], object], bad: bytes) -> Element:
    """What one reader makes of the nine messages, side on: the height over the miles that are left, and the word of the board."""
    found: list[tuple[int, dict]] = []

    def desk(arrive):
        for step, said in enumerate(SOUND):
            arrive((step, bad if step == BAD else json.dumps(said).encode()))
        return lambda: None

    def decode(sent: tuple[int, bytes]):
        step, raw = sent
        said = read(raw)
        for one in [said] if isinstance(said, dict) else said:
            yield step, one

    came = signal(0)

    def hear(message: Message) -> None:
        found.append(message.data)
        came.set(len(found))

    feed = Feed(desk, decode=decode, on_message=hear)

    def draw(pen: Graphics) -> None:
        came()
        steps = dict(found)
        across = lambda miles: 8 + (pen.width - 86) * (WIDE - miles) / WIDE
        up = lambda feet: pen.height - 9 - (pen.height - 18) * feet / DEEP
        stroked(pen, FAINT, 1)
        pen.line(0, up(0), pen.width - 74, up(0))
        line(pen, [(across(9.8), up(3125)), (across(0), up(70))])
        filled(pen, INK)
        pen.rect(across(0.5), up(0), across(-0.4) - across(0.5), 3)
        if not steps:
            return
        before = SOUND[BAD - 1]
        for step, said in steps.items():
            if step != BAD:
                filled(pen, INK)
                pen.circle(across(said["miles"]), up(said["altitude"]), 2.6)
        place = across(SOUND[BAD]["miles"]), up(SOUND[BAD]["altitude"])
        said = steps.get(BAD)
        shown = word(said, before) if said else word(before, before)
        wrong = said is not None and shown != word(SOUND[BAD], before)
        if said is None:                # refused or passed over: it is where it was
            stroked(pen, INK, 1.1)
            pen.circle(*place, 3.4)
        elif None in said.values():
            stroked(pen, INK, 1.1)
            pen.circle(*place, 3.4)
            filled(pen, INK)
            pen.circle(*place, 1.2)
        else:
            to = across(said["miles"]), up(said["altitude"])
            if wrong and to != place:
                stroked(pen, RED, 1, (3, 2))
                pen.line(*place, *to)
            filled(pen, RED if wrong else INK)
            pen.circle(*to, 4 if wrong else 2.6)
        filled(pen, "#1f2022")
        pen.rect(pen.width - 68, 8, 60, pen.height - 16, 2)
        for down, part in zip((25, 43), shown):
            words(pen, part, pen.width - 38, down, 11, "#ff6b7f" if wrong else "#f6efdc", 600, "center", kit.MONO)

    fate = computed(lambda: "refused" if feed.undecodable() else "read" if came() == len(SOUND) else "passed over" if came() else "")
    return box(canvas(draw, height=58, width="100%", background=CELL), text(fate, classes="tiny"), gap=2)


def readers() -> Element:
    cells: list = [text("The sixth of nine messages", classes="label")]
    for name, read in READERS.items():
        cells.append(box(text(name, classes="label"), kit.listing(kit.source(read), font_size=10, line_height=1.4, marked=("float(said[fact])", "taken(said, 0)", "taken(said, None)")), gap=8))
    for name, change in FAULTS.items():
        bad = spoiled(change)
        cells.append(box(text(name, classes="label"), text(bad.decode(), classes="code", font_size=10, line_height=1.35, overflow_wrap="anywhere"), gap=5))
        cells += [seen(read, bad) for read in READERS.values()]
    return box(*cells, display="grid", grid_template_columns="250px repeat(3, minmax(0, 1fr))", column_gap=20, row_gap=11)


# A door that goes on: departures called by a desk on a thread of its own.

PACE, FIRST = 0.4, 0.2                  # seconds from one call to the next, and to the first of them
CUT_SHORT = 5                           # which of every ten cannot be read
PLACES = ("Lisbon", "Oslo", "Naples", "Tallinn", "Porto", "Bergen", "Athens", "Riga", "Seville", "Tromsø")
ROWS, HIGH = 5, 34


def printed(number: int, chance: Random) -> bytes:
    """A call as it is sent, one of ten cut short on the way."""
    said = json.dumps({"number": number, "leaves": f"{14 + number // 12 % 10:02}:{number * 5 % 60:02}", "to": chance.choice(PLACES),
                       "flight": f"{chance.choice(('NOV', 'LQA', 'BRV', 'KTA'))}{chance.randrange(100, 1000)}", "gate": chance.randrange(1, 40)}).encode()
    return said[:30] if number % 10 == CUT_SHORT else said


def desk(asked: Queue, sent: Queue) -> Callable:
    """A source on a thread of its own. It sends what is due by each time it is asked, and says once it has."""
    def source(arrive: Callable[[bytes], None]) -> Callable[[], None]:
        ended = Event()

        def run() -> None:
            chance, number = Random(4), 0
            while not ended.is_set():
                with suppress(Empty):
                    time = asked.get(timeout=0.1)
                    while FIRST + number * PACE <= time:
                        arrive(printed(number, chance))
                        number += 1
                    sent.put(None)

        Thread(target=run, daemon=True).start()
        return ended.set

    return source


def departures(time) -> tuple[Element, Element]:
    """The last five calls, each a row that comes as it is heard and goes as five came after it, and when each of them came."""
    asked, sent = Queue(), Queue()
    board, heard, missed = signal([]), signal(0), signal(0)
    fates: list[tuple[float, bool]] = []

    def hear(message: Message) -> None:
        heard.set(heard() + 1)
        missed.set(message.data["number"] + 1 - heard())
        board.set([message, *board()][:ROWS])

    feed = Feed(desk(asked, sent), on_message=hear, decode=json.loads)
    counted = [0, 0]

    @use_frame
    def ask(frame: Frame) -> None:
        now = [heard(), feed.undecodable()]
        fates.extend([(frame.time, True)] * (now[0] - counted[0]) + [(frame.time, False)] * (now[1] - counted[1]))
        counted[:] = now
        asked.put(frame.time)
        sent.get(timeout=5)

    def departure(message: Message, place: Readable[int]) -> Element:
        said = message.data
        return row(text(str(said["number"]), classes="call"), text(said["leaves"], classes="leaves"), text(said["flight"], classes="flight"), text(said["to"]), text(f"Gate {said['gate']}", classes="gate"),
                   classes="departure", translate_y=computed(lambda: HIGH * place()))

    def draw(pen: Graphics) -> None:
        now, span = time(), 12.0
        for second in range(max(0, floor(now - span) + 1), floor(now) + 1):
            x = pen.width - (now - second) * pen.width / span
            stroked(pen, FAINT)
            pen.line(x, 0, x, pen.height)
            if x < pen.width - 20:
                words(pen, f"{second} s", x + 4, pen.height - 2, 9.5, ASH)
        for at, whole in fates:
            x = pen.width - (now - at) * pen.width / span
            if x > 7:
                filled(pen, INK if whole else RED)
                pen.rect(x - 7, 6, 5, pen.height - 24)

    lamp = computed(lambda: RED if feed.error() else INK if feed.open() else FAINT)
    said = computed(lambda: "One could not be read" if feed.error() else f"{heard()} heard, {missed()} missed")
    rows = kit.figure(
        row(box(width=10, height=10, border_radius=5, background=lamp), text(said, font_weight=700), gap=8, align_items="center"),
        box(each(board, departure), position="relative", height=ROWS * HIGH, overflow="hidden"),
        label="A bad message costs itself alone", code="Feed(desk, decode=json.loads, on_message=hear)",
        caption="Departures, called by a thread of this program. One of every ten is cut short and is left out; the next is heard as usual. Each call has a number, "
                "so a gap in the numbers tells that one was lost. Which flight it was nobody can say: a feed counts what it could not read and does not keep it.")
    return rows, kit.figure(canvas(draw, height=52, width="100%"), label="When each came", caption="In red the calls that could not be read. The lamp is red until the next one is heard.")


def guessed(raw: bytes, *more: bytes, **said) -> Feed:
    """A feed of a few messages that are there at once."""
    def source(arrive):
        for message in (raw, *more):
            arrive(message)
        return lambda: None
    return Feed(source, **said)


class Trusting(reading.Table):
    """Reads what was written as if it could not be otherwise: it does not ask whether as many letters are there as it says there are."""

    def text(self, place: int) -> str:
        start = self.follow(self.raw, self.find(place)) + 4
        return self.raw[start:start + self.long(start - 4)].decode()


def silent(folder: Path) -> Element:
    """What is wrong and says nothing."""
    (folder / "addresses.txt").write_text("4840e6\n", encoding="utf-8")
    report = writing.reported(0x4B17F2, "LQA327", 400)
    buffer = writing.whole(writing.as_flatbuffer(report)[0])
    cut = guessed(buffer[:-3], decode=lambda raw: reading.from_buffer(raw, Trusting))
    refused = guessed(buffer[:-3], decode=reading.from_buffer)
    both = guessed(b'{"cut', b"1", decode=json.loads)
    endless = guessed(b'{"altitude": NaN}', decode=json.loads)
    guess = Feed(f"file:{folder / 'addresses.txt'}")

    def bad(said) -> Element:
        return text(said, color=RED, font_weight=700)

    def latest(feed: Feed, of: Callable = lambda data: data):
        return computed(lambda: str(of(feed.latest().data)) if feed.latest() else "nothing yet")

    return kit.figure(
        kit.table([
            ("A FlatBuffer of LQA327, 3 bytes short", bad(latest(cut, lambda data: data.flight)), "It says that six letters follow. Python's slice gives the five that are there."),
            ("The same, to a reader that compares", text(computed(lambda: f"{refused.undecodable()} refused")), text("if start + size > len(raw): raise ValueError", classes="code")),
            ("4840e6, an address, in a file", bad(latest(guess, lambda data: f"{data!r}")), "Without decode= a feed takes for JSON what can be JSON, and this can be a number."),
            ('{"altitude": NaN}', bad(latest(endless, lambda data: f"{data['altitude']} ft")), "JSON has no such number. Python's json.loads reads it all the same."),
            ("One cut short, then a sound one", bad(computed(lambda: f"error: {both.error()}")), "Both came in one frame, and a sound message clears feed.error. feed.undecodable is still 1."),
        ], heads=("What was sent", "what is heard", "why"), left=(1, 2), grid_template_columns="222px 112px 1fr"),
        label="Wrong, and nothing says so", caption="A frame from the air is safe from all of these: 24 of its 112 bits are there only to show whether it came whole.")


def section(folder: Path, time) -> list[Element]:
    board, came = departures(time)
    return [readers(), kit.columns(board, box(silent(folder), came, gap=22), spans=(5, 7))]
