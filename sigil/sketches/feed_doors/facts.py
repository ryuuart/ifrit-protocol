"""The same facts four ways: every byte of each with what it is for, how much it comes to, and how each is read."""

from collections.abc import Callable
from math import ceil
from pathlib import Path

from sigil import Graphics, kit
from sigil.elements import Element, box, canvas, row, text
from sigil.signals import computed

from feed_doors import reading, writing
from feed_doors.drawing import ASH, FAINT, INK, PAPER, RED, filled, stroked, words
from feed_doors.writing import ENCODINGS, FACTS, Message, whole

COLUMNS, PITCH = 20, 25
SCHEMA = Path(__file__).with_name("aircraft.fbs")
FOLLOWED = "altitude"                   # the fact that is in red in each of the four
SHOWN = "From the air", "JSON", "OSC", "FlatBuffer"
SAY = {
    "From the air": "Four frames, each after the four bytes in which the receiver writes when it heard it. Numbers go by bits, so three facts have one box.",
    "JSON": "Every name goes along every time, and every number as it is read aloud.",
    "OSC": "A message for each fact: its address, its type, its value, each filled up to four bytes.",
    "FlatBuffer": "First where the table is, then a list of how far into it each field stands, then the numbers. No name is in it.",
}


def is_text(part, encoding: str) -> bool:
    """Whether the bytes of a part are letters, and not a number that happens to look like some."""
    return part.use == "name" or encoding == "JSON" or encoding == "OSC" and (part.use == "form" or len(part.written) == 6) or encoding == "FlatBuffer" and part.facts == ("flight",)


def mapped(encoding: str, messages: Callable[[], list[Message]], rows: int) -> Element:
    """A cell for every byte, twenty to a row and a new row for every message. What says a fact is boxed and has its number."""
    def draw(pen: Graphics) -> None:
        wide, high, y = pen.width / COLUMNS, 15.0, 11.0
        for message in messages():
            place = 0
            for part in message:
                letters = is_text(part, encoding)
                told = part.use == "value" and FOLLOWED in part.facts
                start = place
                for byte in part.written:
                    x, down = place % COLUMNS * wide, y + place // COLUMNS * PITCH
                    if part.use == "value":
                        filled(pen, PAPER)
                        pen.rect(x, down, wide, high)
                    elif part.use == "name":
                        filled(pen, "#c9c4b6")
                        pen.rect(x, down, wide, high)
                    elif part.use == "padding":
                        stroked(pen, FAINT, 0.8)
                        pen.line(x + 2, down + high - 2, x + wide - 2, down + 2)
                    if part.use != "padding":
                        words(pen, chr(byte) if letters else f"{byte:02X}", x + wide / 2, down + (11.2 if letters else 10.6), 10.5 if letters else 8.2,
                              RED if told else ASH if part.use == "form" else INK, align="center", face=kit.MONO)
                    place += 1
                if part.use == "value" and part.written:
                    stroked(pen, RED if told else INK, 1.5 if told else 0.9)
                    for line in range(start // COLUMNS, (place - 1) // COLUMNS + 1):
                        left, right = max(start, line * COLUMNS), min(place, (line + 1) * COLUMNS)
                        pen.rect(left % COLUMNS * wide + 0.5, y + line * PITCH, (right - left) * wide - 1, high)
                    numbers = " ".join(str(FACTS.index(fact) + 1) for fact in part.facts)
                    words(pen, numbers, start % COLUMNS * wide + 1, y + start // COLUMNS * PITCH - 1.5, 8, RED if told else INK, 700)
            y += ceil(place / COLUMNS) * PITCH
    return kit.well(canvas(draw, height=rows * PITCH + 6, width="100%"), padding=(8, 8), height=rows * PITCH + 24, place="start stretch")


def newer() -> dict[str, str]:
    """What becomes of a fact more than the reader was written for, by reading one."""
    report = writing.reported(0x3C4A91, "NOV118", 200)
    found = {}
    grown = whole(writing.as_flatbuffer(report, squawk=7700)[0])
    found["FlatBuffer"] = "passed over" if reading.from_buffer(grown).flight == report.flight else "misread"
    said = whole(writing.as_json(report)[0])[:-1] + b',"squawk":7700}'
    try:
        reading.from_json(said)
        found["JSON"] = "passed over"
    except TypeError:
        found["JSON"] = "refused, by a strict reader"
    found["From the air"] = "another kind of frame, passed over" if reading.frames.read(reading.frames.standing_frame(1)) is None else "misread"
    gathered = reading.Gathered()
    try:
        list(gathered(b"/3C4A91/squawk\0\0,f\0\0\x45\xf0\xa0\0"))
        found["OSC"] = "another address, taken in"
    except TypeError:
        found["OSC"] = "refused"
    return found


BEFOREHAND = {
    "From the air": "what every bit is", "JSON": "nothing: it says its names", "OSC": "the addresses", "FlatBuffer": "the schema, field by field"}


ROWS = {"From the air": 4, "JSON": 7, "OSC": 13, "FlatBuffer": 4}
READS = {"From the air": [reading.Frames.__call__, reading.Pairs.__call__], "JSON": [reading.from_json], "OSC": [reading.Gathered.__call__],
         "FlatBuffer": [reading.from_buffer, reading.Table.find]}


def column(name: str, messages: Callable[[], list[Message]], *more: Element) -> Element:
    """One of the four: its bytes, what is to be said of them, and all that reads them."""
    return box(kit.figure(mapped(name, messages, ROWS[name]), label=name, caption=SAY[name]),
               kit.listing("\n\n".join(kit.source(each) for each in READS[name]), font_size=9.6, line_height=1.45, marked=("frames.read", "json.loads", "osc", "Table")),
               *more, gap=14)


def section(sky, now, address: int) -> list[Element]:
    """The report of one flight as the sky has it now, written in each of the ways."""
    def said():
        now()
        found = sky.aircraft.get(address)
        return writing.reported(address, found.name, 2 * (int(sky.now) // 2)) if found and found.name else None

    report = computed(said)
    empty = writing.Report(0.0, address, "", 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    messages = {name: computed(lambda name=name: ENCODINGS[name](report() or empty)) for name in SHOWN}

    names = row(*(row(text(str(place), font_weight=700, color=RED if fact == FOLLOWED else INK), text(fact, color=RED if fact == FOLLOWED else INK), gap=5) for place, fact in enumerate(FACTS, 1)),
                row(box(width=13, height=13, background="#c9c4b6"), text("a name"), gap=5, align_items="center"),
                row(box(width=13, height=13, outline=(1, "solid", INK), background=PAPER), text("a value"), gap=5, align_items="center"),
                row(text("7B", font_family=kit.MONO, color=ASH), text("what holds it together"), gap=5), gap=20, font_size=11.5)

    def counted(name: str, count: Callable[[list[Message]], object]):
        return computed(lambda: count(messages[name]()))

    def share(sent: list[Message]) -> str:
        parts = [part for message in sent for part in message]
        return f"{sum(len(part.written) for part in parts if part.use == 'value') / sum(len(part.written) for part in parts):.0%}"

    met = newer()
    table = kit.table([
        ("Messages for one aircraft", *(counted(name, len) for name in SHOWN)),
        ("Bytes in all", *(text(counted(name, lambda sent: sum(len(whole(each)) for each in sent)), font_weight=700) for name in SHOWN)),
        ("The share of them that is a value", *(counted(name, share) for name in SHOWN)),
        ("In one packet, as a bundle", "–", "–", computed(lambda: f"{len(whole(writing.as_bundle(report() or empty)[0]))} bytes"), "–"),
        ("Holds all of it at once", "no: a name every five seconds", "yes", "only once the last has come", "yes"),
        ("What a reader has to know", *(BEFOREHAND[name] for name in SHOWN)),
        ("A tenth fact, to a reader of nine", *(met[name] for name in SHOWN))],
        heads=("One report of nine facts", *SHOWN), left=(1, 2, 3, 4), grid_template_columns="1.1fr 1fr 1fr 1fr 1fr")
    forms = {"at": "{:.0f} s", "address": "{:06X}", "flight": "{}", "lat": "{:.5f}°", "lon": "{:.5f}°", "altitude": "{:,.0f} ft", "speed": "{:.1f} kt", "heading": "{:.1f}°", "climb": "{:,.0f} ft/min"}
    said = {f"{place} {fact}": computed(lambda fact=fact: forms[fact].format(getattr(report() or empty, fact))) for place, fact in enumerate(FACTS, 1)}
    beside = {"JSON": kit.figure(kit.output(said, font_size=11), label="What each of the four comes to"),
              "FlatBuffer": kit.listing(SCHEMA.read_text(encoding="utf-8").split("\n\n", 1)[1].strip(), font_size=9.6, line_height=1.45)}
    return [names, kit.comparison(*(column(name, messages[name], *([beside[name]] if name in beside else [])) for name in SHOWN)), table]
