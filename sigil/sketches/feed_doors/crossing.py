"""Any door with any encoding: one flight as each of twenty feeds alone gave it, the pairs that lose it, and the word that mends each."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

from sigil import Frame, Graphics, kit, use_frame
from sigil.elements import Element, box, canvas, text
from sigil.feed import Feed, Message
from sigil.signals import computed, signal

from feed_doors import reading, writing
from feed_doors.country import mapped
from feed_doors.doors import Looked, Pipe, Program, server_source
from feed_doors.drawing import ASH, CELL, INK, RED, clock, filled, stroked
from feed_doors.flights import LAP
from feed_doors.hall import SAVED, Hall
from feed_doors.sender import EACH, FIRST, LAST, shown

ENCODINGS = {                           # what reads each, made anew for every feed, and the words of it in a call
    "From the air": (reading.Frames, "Frames()"), "JSON": (lambda: reading.from_json, "from_json"),
    "OSC": (reading.Gathered, "Gathered()"), "FlatBuffer": (lambda: reading.from_buffer, "from_buffer")}
WINDOW = (-31.0, -20.0, -27.8, -20.2)    # the miles that are seen, west, east, south and north
SEEN = 92                               # how high a cell is


class Heard:
    """One feed: its reports, and how many packets and bytes came for them."""

    def __init__(self, address: Any, encoding: str, *, undo: Callable[[bytes], bytes] = bytes, **said: Any) -> None:
        self.reports, self.packets, self.bytes, self.last, self.more = [], 0, 0, 0.0, signal(0)
        read = ENCODINGS[encoding][0]()

        def decode(raw: bytes):
            # A feed counts what `read` makes of a packet, and neither packets nor bytes, so both are counted here.
            self.packets, self.bytes = self.packets + 1, self.bytes + len(raw)
            found = read(undo(raw))
            for report in [found] if isinstance(found, writing.Report) else found:
                if report.at < self.last - 60:      # the sky began again
                    self.packets, self.bytes = 1, len(raw)
                self.last = report.at
                yield report

        def hear(message: Message) -> None:
            if self.reports and message.data.at < self.reports[-1].at - 60:
                self.reports.clear()
            self.reports.append(message.data)
            self.more.set(self.more() + 1)

        self.feed = Feed(address, decode=decode, on_message=hear, **said)

    def came(self) -> list:
        """The reports, for what is drawn anew as one more comes."""
        self.more()
        return self.reports


def track(heard: Heard, now, reports: Callable[[], list] | None = None) -> Element:
    """The flight over the sea as one feed gave it: a mark for each report, and a red cross where one that is sent by now is missing."""
    sent = {round(report.at): mapped(report.lat, report.lon) for report in shown()}

    def draw(pen: Graphics) -> None:
        came = heard.came()
        found = reports() if reports else came
        west, east, south, north = WINDOW
        unit = min(pen.width / (east - west), pen.height / (north - south))
        left = (pen.width - unit * (east - west)) / 2

        def at(x: float, y: float) -> tuple[float, float]:
            return left + unit * (x - west), unit * (north - y)

        came = [(report.at, *at(*mapped(report.lat, report.lon))) for report in found]
        stroked(pen, INK, 0.9)
        for (when, x, y), (later, further, down) in zip(came, came[1:]):
            if later - when < 2 * EACH:
                pen.line(x, y, further, down)
        filled(pen, INK)
        for _, x, y in came:
            pen.circle(x, y, 1.5)
        # A frame says when it was heard, which may be a second after it was due.
        times = [when for when, _, _ in came]
        stroked(pen, RED, 1.2)
        for when, place in sent.items():
            if when < now() % LAP - EACH and not any(when - 0.5 <= time < when + EACH - 0.5 for time in times):
                x, y = at(*place)
                pen.line(x - 2.5, y - 2.5, x + 2.5, y + 2.5)
                pen.line(x - 2.5, y + 2.5, x + 2.5, y - 2.5)

    return canvas(draw, height=SEEN, width="100%", background=CELL)


WHOLE = len(shown())                    # how many reports are sent


def cell(heard: Heard, now, *, cured: str | None = None) -> Element:
    """What one feed gave: its picture, and how much came for it. One that lost some of it says so in red."""
    lost = computed(lambda: heard.feed.undecodable() > 0)

    def told() -> str:
        heard.more()
        unread = heard.feed.undecodable()
        return f"{len(heard.reports)} reports of {heard.packets} packets, " + (f"{unread} unread" if unread else f"{heard.bytes / 1000:.1f} kB")

    said = computed(told)
    tag = text("Broken", classes="index warm", position="absolute", left=0, top=0, opacity=computed(lambda: 1 if lost() else 0))
    return box(track(heard, now), tag, text(said, classes="tiny", color=computed(lambda: RED if lost() else ASH)),
               *([text(cured, classes="code", font_size=10.5, color=RED)] if cured else []), gap=4, position="relative")


class Crossing:
    """The five doors with each of the four encodings, and the four pairs that need a word more."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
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
            "hex": {name: str(self.folder / f"{name}.hex") for name in ENCODINGS if name != "JSON"},
            "pipe": {name: pipe.address for name, pipe in self.pipe.items()},
            "server": list(ENCODINGS), "recording": str(self.folder / "recording.jsonl")}

    def opened(self, program: Program) -> None:
        """Opens what needs the other program to be there."""
        self.regions = {name: Heard(looked.source, name.removesuffix(" bundle")) for name, looked in self.region.items()}
        self.files = {name: Heard(f"file:{self.folder / name}.log", name) for name in ENCODINGS}
        self.hexed = {name: Heard(f"file:{self.folder / name}.hex", name, undo=lambda raw: bytes.fromhex(raw.decode())) for name in ENCODINGS if name != "JSON"}
        self.pipes = {name: Heard(pipe.source, name) for name, pipe in self.pipe.items()}
        self.servers = {name: Heard(server_source(program, name), name) for name in ENCODINGS}
        self.recorded = Heard(f"file:{self.folder / 'recording.jsonl'}", "JSON")

    def look(self) -> None:
        """Looks into every region, once what is due has been written."""
        for looked in self.region.values():
            looked.look()


DOORS = (                               # each with the words that open it, and when it is the one to choose
    ("port", "A UDP port", 'Feed("udp://127.0.0.1:0", decode=…)', "Each packet comes whole or not at all. For what is sent often and is soon out of date."),
    ("region", "A region of shared memory", "Feed(Region(name).source, decode=…)", "It has what was written last and nothing before. For a state of which only the newest counts."),
    ("file", "A file", 'Feed("file:sky.log", decode=…)', "It is read from the start and then as it grows. For what must still be there tomorrow, and be sent again."),
    ("pipe", "A function on a thread", "Feed(Pipe().source, decode=…)", "For what waits and has no address here: a pipe between two programs, a serial line, a driver."),
    ("server", "A library on an event loop", "Feed(server_source(…), decode=…)", "For a library that has to be awaited. This one reads a length and then as many bytes, so nothing need be cut."),
)


AT = {"port": "at a port the system picked", "region": "in every frame, by a look", "file": "at the end, as it grows", "pipe": "until it is called", "server": "once it has called"}


def section(crossing: Crossing, hall: Hall, sky_now) -> list[Element]:
    by = {"port": crossing.port, "region": crossing.regions, "file": crossing.files, "pipe": crossing.pipes, "server": crossing.servers}
    grid = {"display": "grid", "grid_template_columns": "218px repeat(4, minmax(0, 1fr)) 232px", "column_gap": 20, "row_gap": 14}

    def says(kind: str) -> Element:
        feeds = [heard.feed for heard in by[kind].values()]

        def total(name: str):
            return computed(lambda: f"{sum(getattr(feed, name)() for feed in feeds):,}")
        readings = {
            "listens": AT[kind],
            "open": computed(lambda: "all four" if all(feed.open() for feed in feeds) else "not all"),
            "reports that came": total("received"),
            "could not be read": total("undecodable"),
            "let go of unheard": total("dropped")}
        if kind == "region":
            readings["written there, by its head"] = computed(lambda: (sky_now(), f"{sum(looked.written for name, looked in crossing.region.items() if name in ENCODINGS):,}")[1])
        return box(kit.output(readings, font_size=11), gap=4)

    cells: list[Element] = [text("decode =", classes="code"), *(box(text(name, classes="label"), text(call, classes="code", color=RED), gap=3) for name, (_, call) in ENCODINGS.items()), text("What the door says of itself", classes="label")]
    for kind, name, call, why in DOORS:
        cells.append(box(text(name, classes="label"), text(call, classes="code", font_size=10.2), text(why, classes="caption"), gap=6))
        for encoding, heard in by[kind].items():
            if encoding not in ENCODINGS:
                continue
            cells.append(cell(heard, sky_now))
        cells.append(says(kind))
    cures = [box(text("The same two, each with a word more", classes="label"),
                 text("A region keeps one message, so OSC has to come as one bundle. A file is cut at each byte of 0A, and heights from 8,832 to 8,895 feet have one: "
                      "OSC then goes on with the height before. Hex has none.", classes="caption"), gap=6),
             cell(crossing.hexed["From the air"], sky_now, cured="file, a line of hex"),
             played(crossing, sky_now),
             cell(crossing.regions["OSC bundle"], sky_now, cured="region, a bundle"),
             cell(crossing.hexed["FlatBuffer"], sky_now, cured="file, a line of hex"),
             kit.output({"OSC in the file, as hex": computed(lambda: f"{len(crossing.hexed['OSC'].came())} of {WHOLE}"),
                         "sent through every door": f"{WHOLE} reports", "from": clock(FIRST), "to": clock(LAST)}, font_size=11)]
    return [box(*cells, *cures, **grid), document(hall)]


def document(hall: Hall) -> Element:
    """A file that is saved again whole, read by the lines of it that were not there before."""
    def shown_for(flight: str) -> Any:
        return computed(lambda: (hall.moved(), next((words for words in hall.words if words[6:13].replace(" ", "") == flight), "nothing"))[1])

    return kit.columns(
        box(text("A file that is saved again", classes="label"), text(f"The schedule of the board is a file of lines, saved whole once more at {clock(SAVED)}. A line that is "
            "another is heard. One that is gone is not, since a feed says what came and not what stands there, so the board goes on expecting a flight that nobody does.", classes="caption"), gap=6),
        kit.table([("another gate", '"flight": "NOV642", … "gate": 16', '"flight": "NOV642", … "gate": 21', text(shown_for("NOV642"), classes="code", white_space="pre")),
                   ("struck out", '"flight": "BRV230", … "gate": 17', "", text(shown_for("BRV230"), classes="code", white_space="pre", color=RED))],
                  heads=("schedule.jsonl", "at first", f"from {clock(SAVED)} on", "on the board"), left=(1, 2, 3), grid_template_columns="110px 1fr 1fr 1.25fr"),
        spans=(4, 8))


def played(crossing: Crossing, now) -> Element:
    """The recording, which is there whole from the first, let out again by the clock."""
    recorded = crossing.recorded
    seen = signal(0)

    @use_frame
    def play(frame: Frame) -> None:
        seen.set(sum(report.at <= now() % LAP for report in recorded.reports))

    return box(track(recorded, now, lambda: recorded.reports[:seen()]),
               text(computed(lambda: f"{seen()} of {len(recorded.came())} lines, all there at the first frame"), classes="tiny"),
               text("a recording, by the clock", classes="code", font_size=10.5, color=RED), gap=4)
