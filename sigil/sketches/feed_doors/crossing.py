"""Any door with any encoding: one flight as each of twenty-five feeds alone gave it, the two pairs that lose it, and the word that mends each."""

from collections.abc import Callable
from functools import cache
from pathlib import Path
from typing import Any

from sigil import Frame, Graphics, kit, use_frame
from sigil.elements import Element, box, canvas, text
from sigil.feed import Feed, Message
from sigil.signals import computed, signal

from feed_doors import reading, twice, writing
from feed_doors.country import mapped
from feed_doors.doors import Looked, Pipe, Program, server_source
from feed_doors.drawing import ASH, CELL, FAINT, INK, RED, clock, filled, line, stroked
from feed_doors.flights import LAP
from feed_doors.hall import SAVED, Hall
from feed_doors.sender import EACH, FIRST, LAST, shown

ENCODINGS = {                           # what reads each, made anew for every feed, and the words of it in a call
    "From the air": (reading.Frames, "Frames()"), "JSON": (lambda: reading.from_json, "from_json"),
    "OSC": (reading.Gathered, "Gathered()"), "FlatBuffer": (lambda: reading.from_buffer, "from_buffer")}
WINDOW = (-31.0, -19.6, -26.9, -22.0)    # the miles that are seen, west, east, south and north
SEEN, HEIGHTS = 86, 24                  # how high the picture of a way is, and of the height over the time under it
FEET = 8785, 9010                       # the heights at the foot and the head of that
ON_ITS_WAY = 2                          # seconds of the sky within which a report is not missed yet: it is sent in one frame and heard in the next
NEARLY = {"lat": 1e-4, "lon": 1e-4, "altitude": 1, "speed": 0.1, "heading": 0.1, "climb": 1}     # by how much a value may be off and be the one that was sent


@cache
def wanted(encoding: str) -> dict[float, writing.Report]:
    """What a feed that loses nothing gives, by when it was so: all that is sent, read by its reader."""
    read, found = ENCODINGS[encoding][0](), []
    for report in shown():
        for message in writing.ENCODINGS[encoding](report):
            answer = read(writing.whole(message))
            found += [answer] if isinstance(answer, writing.Report) else answer
    return {round(report.at, 1): report for report in found}


class Heard:
    """One feed: its reports of this lap, and how many packets and bytes came for them."""

    def __init__(self, address: Any, encoding: str, *, undo: Callable[[bytes], bytes] = bytes, **said: Any) -> None:
        self.reports, self.packets, self.bytes, self.unread, self.more = [], 0, 0, 0, signal(0)
        self.wanted = wanted(encoding)
        read = ENCODINGS[encoding][0]()

        def decode(raw: bytes):
            # A feed counts what `read` makes of a packet, and neither packets nor bytes, so both are counted here.
            self.packets, self.bytes = self.packets + 1, self.bytes + len(raw)
            return read(undo(raw))

        def hear(message: Message) -> None:
            self.reports.append(message.data)
            self.more.set(self.more() + 1)

        self.feed = Feed(address, decode=decode, on_message=hear, **said)

    def begin(self) -> None:
        """Forgets the lap that is over."""
        self.reports.clear()
        self.packets, self.bytes, self.unread = 0, 0, self.feed.undecodable()

    def came(self) -> list:
        """The reports, for what is drawn anew as one more comes."""
        self.more()
        return self.reports

    def is_old(self, report: writing.Report) -> bool:
        """Whether a value of it is not the one that was sent then."""
        sent = self.wanted.get(round(report.at, 1))
        return sent is None or any(abs(getattr(report, fact) - getattr(sent, fact)) > off for fact, off in NEARLY.items())


def track(heard: Heard, now, reports: Callable[[], list] | None = None) -> Element:
    """The flight over the sea as one feed gave it, and its height over the time beneath.

    There is a mark for each report, red where a value of it is an old one, and a red cross where one that is sent by now is missing."""
    def draw(pen: Graphics) -> None:
        came = heard.came()
        found = reports() if reports else came
        west, east, south, north = WINDOW
        unit = min(pen.width / (east - west), SEEN / (north - south))
        left = (pen.width - unit * (east - west)) / 2

        def at(report: writing.Report) -> tuple[float, float]:
            x, y = mapped(report.lat, report.lon)
            return left + unit * (x - west), unit * (north - y)

        def high(report: writing.Report) -> tuple[float, float]:
            low, top = FEET
            return 8 + (pen.width - 16) * (report.at - FIRST) / (LAST - FIRST + 5), SEEN + 4 + HEIGHTS * (top - report.altitude) / (top - low)

        filled(pen, CELL)
        pen.rect(0, 0, pen.width, SEEN)
        pen.rect(0, SEEN + 2, pen.width, HEIGHTS + 4)
        times = {round(report.at, 1) for report in found}
        sent = [report for when, report in heard.wanted.items() if when < now() % LAP - ON_ITS_WAY]
        stroked(pen, FAINT, 1)
        if len(sent) > 1:
            line(pen, [high(report) for report in sent])
        stroked(pen, INK, 0.9)
        for one, after in zip(found, found[1:]):
            if after.at - one.at < 2 * EACH:
                pen.line(*at(one), *at(after))
        for report in found:
            old = heard.is_old(report)
            filled(pen, RED if old else INK)
            pen.circle(*at(report), 2.6 if old else 1.5)
            pen.circle(*high(report), 1.9 if old else 1.1)
        stroked(pen, RED, 1.3)
        for report in sent:
            if round(report.at, 1) not in times:
                x, y = at(report)
                pen.line(x - 3, y - 3, x + 3, y + 3)
                pen.line(x - 3, y + 3, x + 3, y - 3)

    return canvas(draw, height=SEEN + HEIGHTS + 6, width="100%")


def cell(heard: Heard, now) -> Element:
    """What one feed gave: its picture, and how much came for it. One that lost some of it says so in red."""
    def told() -> tuple[str, bool]:
        heard.more()
        came = len(heard.reports)
        due = max(came, sum(when < now() % LAP - ON_ITS_WAY for when in heard.wanted))
        old, unread = sum(map(heard.is_old, heard.reports)), heard.feed.undecodable() - heard.unread
        if came >= due and not old and not unread:
            return f"{came} reports, {heard.packets} packets, {heard.bytes / 1000:.1f} kB", False
        parts = [f"{came} of {due} reports"] + [f"{old} with an old value"] * bool(old) + [f"{unread} packets not read"] * bool(unread)
        return ", ".join(parts), True

    said = computed(told)
    tag = text("Broken", classes="index warm", position="absolute", left=0, top=0, opacity=computed(lambda: 1 if said()[1] else 0))
    return box(track(heard, now), tag, text(computed(lambda: said()[0]), classes="tiny", color=computed(lambda: RED if said()[1] else ASH)), gap=4, position="relative")


class Crossing:
    """The five doors with each of the four encodings, and the two that need a word more."""

    def __init__(self, folder: Path) -> None:
        self.folder, self.lap = folder, 0
        self.port = {name: Heard("udp://127.0.0.1:0", name) for name in ENCODINGS}
        self.region = {name: Looked(f"{folder.name}-{place}") for place, name in enumerate((*ENCODINGS, "OSC bundle"))}
        self.pipe = {name: Pipe() for name in ENCODINGS}
        for name in ENCODINGS:
            (folder / f"{name}.log").touch()
            (folder / f"{name}.hex").touch()

    def doors(self) -> dict:
        """What the other program is to send, and where to."""
        return {
            "port": {name: heard.feed.url for name, heard in self.port.items()},
            "region": {name: looked.name for name, looked in self.region.items()},
            "file": {name: str(self.folder / f"{name}.log") for name in ENCODINGS},
            "hex": {name: str(self.folder / f"{name}.hex") for name in ENCODINGS},
            "pipe": {name: pipe.address for name, pipe in self.pipe.items()},
            "server": list(ENCODINGS), "recording": str(self.folder / "recording.jsonl"), "second mast": True}

    def opened(self, program: Program) -> None:
        """Opens what needs the other program to be there."""
        self.program = program
        regions = {name: Heard(looked.source, name.removesuffix(" bundle")) for name, looked in self.region.items()}
        self.by = {
            "port": self.port, "region": {name: regions[name] for name in ENCODINGS}, "bundle": {"OSC": regions["OSC bundle"]},
            "file": {name: Heard(f"file:{self.folder / name}.log", name) for name in ENCODINGS},
            "hex": {name: Heard(f"file:{self.folder / name}.hex", name, undo=lambda raw: bytes.fromhex(raw.decode())) for name in ENCODINGS},
            "pipe": {name: Heard(pipe.source, name) for name, pipe in self.pipe.items()},
            "server": {name: Heard(server_source(program, name), name) for name in ENCODINGS}}
        self.recorded = Heard(f"file:{self.folder / 'recording.jsonl'}", "JSON")
        self.second = Feed(f"tcp://127.0.0.1:{program.ports['second mast']}", decode=reading.from_json)

    def look(self) -> None:
        """Looks into every region, once what is due has been written. As the sky begins again, so does the count of each feed."""
        if self.program.told // LAP != self.lap:
            self.lap = self.program.told // LAP
            for feeds in self.by.values():
                for heard in feeds.values():
                    heard.begin()
        for looked in self.region.values():
            looked.look()


DOORS = (                               # each with the words that open it, and when it is the one to choose
    ("port", "A UDP port", 'Feed("udp://127.0.0.1:0", decode=…)', "Each packet comes whole or not at all. For what is sent often and is soon out of date."),
    ("region", "A region of shared memory", "Feed(Region(name).source, decode=…)", "It holds the last message and none before. For a state of which only the newest counts. OSC sends seven messages to a report, so six are written over unseen."),
    ("bundle", "The same, with OSC in a bundle", "Feed(Region(name).source, decode=…)", "A bundle is one message that holds the seven. The other three encodings need no such thing."),
    ("file", "A file", 'Feed("file:sky.log", decode=…)', "It is read from the start and then as it grows. For what must still be there tomorrow. It is cut at every byte 0A, and binary messages have some: every height from 8,832 to 8,895 ft has."),
    ("hex", "The same, in hex", "decode=lambda raw: …(bytes.fromhex(raw.decode()))", "Written as digits no message has that byte. It takes twice the room."),
    ("pipe", "A function on a thread", "Feed(Pipe().source, decode=…)", "For what waits and has no address here: a pipe between two programs, a serial line, a driver."),
    ("server", "A library on an event loop", "Feed(server_source(…), decode=…)", "For a library that has to be awaited. This one reads a length and then as many bytes, so nothing need be cut."),
)
AT = {"port": "at a port the system picked", "region": "in every frame, by a look", "bundle": "in every frame, by a look", "file": "at the end, as it grows", "hex": "at the end, as it grows",
      "pipe": "until it is called", "server": "once it has called"}


def section(crossing: Crossing, hall: Hall, port: Feed, sky, now) -> list[Element]:
    grid = {"display": "grid", "grid_template_columns": "226px repeat(4, minmax(0, 1fr)) 216px", "column_gap": 20, "row_gap": 14}

    def says(kind: str) -> Element:
        feeds = [heard.feed for heard in crossing.by[kind].values()]

        def total(name: str):
            return computed(lambda: f"{sum(getattr(feed, name)() for feed in feeds):,}")
        readings = {
            "listens": AT[kind],
            "open": computed(lambda: ("yes" if len(feeds) == 1 else "all four") if all(feed.open() for feed in feeds) else "not all"),
            "received": total("received"), "undecodable": total("undecodable"), "dropped": total("dropped")}
        if kind == "region":
            readings["written, by its own count"] = computed(lambda: (now(), f"{sum(looked.written for name, looked in crossing.region.items() if name in ENCODINGS):,}")[1])
        return kit.output(readings, font_size=11)

    cells: list[Element] = [text("decode =", classes="code"), *(box(text(name, classes="label"), text(call, classes="code", color=RED), gap=3) for name, (_, call) in ENCODINGS.items()),
                            text("The feeds say, since they opened", classes="label")]
    for kind, name, call, why in DOORS:
        cells.append(box(text(name, classes="label"), text(call, classes="code", font_size=10.2), text(why, classes="caption"), gap=5))
        cells += [cell(crossing.by[kind][encoding], now) if encoding in crossing.by[kind] else text("as above", classes="tiny") for encoding in ENCODINGS]
        cells.append(says(kind))
    return [box(*cells, **grid), kit.columns(played(crossing, now), document(hall), spans=(3, 9)), twice.section(sky, port, crossing.second, now)]


def document(hall: Hall) -> Element:
    """A file that is saved again whole, of which every line is heard once more and no word of the one that is gone."""
    def shown_for(flight: str) -> Any:
        return computed(lambda: (hall.moved(), next((words for words in hall.words if words[6:13].replace(" ", "") == flight), "has no row"))[1])

    def standing(flight: str, **said) -> Element:
        return text(shown_for(flight), classes="code", white_space="pre", **said)

    return kit.figure(
        kit.table([("Another gate", '"flight": "NOV642", … "gate": 16', '"flight": "NOV642", … "gate": 21', standing("NOV642")),
                   ("Struck out", '"flight": "NOV511", … "gate": 9', "", standing("NOV511", color=RED)),
                   ("Waits for its row", '"flight": "LQA812", … "gate": 11', "the same", standing("LQA812", color=RED))],
                  heads=("schedule.jsonl", "at first", f"from {clock(SAVED)} on", "on the board"), left=(1, 2, 3), grid_template_columns="118px 1fr 1fr 1.2fr"),
        label="A file that is saved again", code='Feed("file:schedule.jsonl", decode=json.loads)',
        caption=f"The schedule of the board, saved whole once more at {clock(SAVED)}. The feed then gives every line of it again. It does not say which are gone, so the board still "
                "expects NOV511, which nobody flies, and LQA812 gets no row. To take a flight away, write a line that says it is cancelled.")


def played(crossing: Crossing, now) -> Element:
    """The recording, which is there whole from the first, let out again by the clock."""
    recorded = crossing.recorded
    seen = signal(0)

    @use_frame
    def play(frame: Frame) -> None:
        seen.set(sum(report.at <= now() % LAP for report in recorded.reports))

    return kit.figure(track(recorded, now, lambda: recorded.reports[:seen()]), label="A recording, played again", code='Feed("file:recording.jsonl", decode=from_json)',
                      caption=computed(lambda: f"All {len(recorded.came())} lines are there in the first frame. The sketch lets out each at the time that stands in it: {seen()} so far."))
