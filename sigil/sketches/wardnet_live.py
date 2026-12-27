"""A console that nothing inside it drives: any kind of message, through any door, and an answer to whoever sent it.

WARDNET is the console of a network that is watched. Every row of its log, its
alert, its cards and its load come from small JSON messages that arrive while
it runs, and before the first of them it stands empty and says so:

    {"kind": "row", "tag": "WARN", "body": "relay/05 jitter above threshold"}
    {"kind": "alert", "text": "BREACH · CHANNEL 9", "level": "breach"}
    {"kind": "meter", "load": 0.7}
    {"kind": "card", "title": "RELAY JITTER", "value": "41 ms", "note": "relay/05", "level": "warn"}

A kind is a function: it is given what stood before and the fields of the
message, and answers what stands now. A door is a function too: it brings what
was said and a way to answer it. Neither knows of the other, so under the
console every kind has a row, every door a column, and where they cross is how
often that kind came through that door. A kind nobody reads is counted, and its
sender is told that nothing was understood.

Three doors stand open. A datagram may come from a terminal or a patch, and is
answered from a port of its own, so its sender has to hear any address and not
27030 alone. A browser is handed a page of buttons, once `websockets` is there
(pip install websockets). The third plays a recording by the sketch's clock,
which is what a still shows. Without its line the console waits for a sender.

    python3 wardnet_live/sender.py              the show, over and over, through the first door
    python3 wardnet_live/sender.py --door ws    the same through the second
    http://localhost:27031/                     the page of buttons

EDIT THESE FIRST
  DOORS — a line more is a door more: "Tape": lambda heard: at_address(heard, "file:tape.jsonl"),
      or "tcp://host:port", or "ws://host/path" for a server that is called.
  KINDS — a line more is a kind more, heard at every door: "weather": (lambda before, /, cloud=0: cloud, 0).
  UDP_PORT, WEBSOCKET_PORT, WEBSOCKET_PATH, PAGES, RECORDING — where the doors are.
  answered — what a sender is told.
  ROWS_SHOWN, CARDS_SHOWN — how many rows and how many cards are kept.
  METER_SECONDS, FULL — how long the load takes to a new value, and from where on it is red.
  MARQUEE_SPEED — units a second the alert runs to the left; below zero, to the right.
  TAG_INK, LEVEL_INK, LEVEL_BREATH — the tags and the levels: a colour each, and how a level breathes.
  TYPING, ROW_ARRIVES — how a row comes in.
  VOID to EMBER, MONO, BLOOM, SCANLINES — the console's colours, its face and its glass.
  wardnet_live/sender.py — the show, and with --record the recording of it.
"""

import asyncio
import json
import mimetypes
import socket
from collections import Counter, deque
from collections.abc import Callable
from contextlib import suppress
from functools import partial
from inspect import getdoc, signature
from os import strerror
from pathlib import Path
from threading import Event, Thread
from typing import Any, NamedTuple
from urllib.parse import urlsplit

from sigil import Frame, color, filters, kit, on_cleanup, sketch, use_frame, use_time
from sigil.elements import box, row, rule, text, var
from sigil.feed import Feed, Message
from sigil.motion import clamp, ping_pong
from sigil.signals import Readable, computed, each, signal, untrack, when

FILES = Path(__file__).resolve().with_suffix("")

UDP_PORT = 27030
WEBSOCKET_PORT = 27031
WEBSOCKET_PATH = "/wardnet"  # where the page's socket connects
PAGES = FILES / "pages"  # what the same port hands to a browser
RECORDING = FILES / "show.jsonl"

ROWS_SHOWN = 18
CARDS_SHOWN = 3
METER_SECONDS = 0.8
FULL = 0.85
MARQUEE_SPEED = 70
WIRE_SHOWN = 9  # how many of the newest messages stand beside their answers

VOID, PANEL, LINE = "#04060b", "#0c121c", "#22344a"
ACCENT, BONE, CHROME, DIM = "#59cbe3", "#e8eff6", "#8296ae", "#566a82"
ALERT, EMBER = "#ff4d5a", "#f2a33c"
MONO = "Menlo, 'SF Mono', monospace"

TAG_INK = {"TRACE": CHROME, "INFO": ACCENT, "WARN": EMBER, "BREACH": ALERT}
LEVEL_INK = {"clear": ACCENT, "warn": EMBER, "breach": ALERT}
LEVEL_BREATH = {"clear": ("#123540", 1.4), "warn": ("#4a3312", 0.7), "breach": ("#5a1a22", 0.35)}  # at rest, seconds out

TYPING = 0.015  # seconds from one letter of a row to the next
ROW_ARRIVES = "opacity 350ms, translate 300ms cubic-bezier(0.2, 0.7, 0.2, 1)"
BLOOM = partial(filters.bloom, radius=7, threshold=0.55, strength=0.5)
SCANLINES = "repeating-linear-gradient(to bottom, rgb(0 0 0 / 0.18) 0 2px, transparent 2px 4px)"
SIDE, STEP = 300, 20  # how wide the column beside the log is, and from one row of the log to the next
RED, INK, GREY = kit.PALETTE.warm, kit.PALETTE.foreground, kit.PALETTE.ash


# The kinds. Each is given what stood before and the fields of a message, any of which may be missing or be anything.


class Row(NamedTuple):
    number: int
    tag: str
    body: str


class Said(NamedTuple):
    text: str
    level: str


class Card(NamedTuple):
    value: str
    note: str
    level: str


def words(value) -> str:
    return "" if value is None else str(value)


def level_of(value) -> str:
    return value if value in [*LEVEL_INK] else "clear"


def add_row(before, /, tag="INFO", body=""):
    """A row at the foot of the log"""
    number = before[-1].number + 1 if before else 1
    return (*before, Row(number, words(tag).upper(), words(body)))[-ROWS_SHOWN:]


def say(before, /, text="ALERT", level="clear"):
    """The chip, and the line that runs"""
    return Said(words(text), level_of(level))


def load_to(before, /, load=0):
    """The meter, from 0 to 1"""
    return clamp(load) if isinstance(load, int | float) else before


def put_card(before, /, title="UNTITLED", value="", note="", level="clear"):
    """A card, known by its title"""
    others = {name: card for name, card in before.items() if name != words(title)}
    kept = {**others, words(title): Card(words(value), words(note), level_of(level))}
    return dict([*kept.items()][-CARDS_SHOWN:])


#: What each kind does, and what stands before the first of it.
KINDS = {
    "row": (add_row, ()),
    "alert": (say, Said("AWAITING TRAFFIC", "clear")),
    "meter": (load_to, 0),
    "card": (put_card, {}),
}


def answered(understood, rows, replies):
    """What a sender is told: the kind that was understood, or none, the rows so far and the answers so far."""
    return {"kind": "reply", "understood": understood, "rows": rows, "replies": replies}


# The doors. Each is given what to call with whatever was said, who said it and, where they can be told, how.

Tell = Callable[[str], Any]


class Door(NamedTuple):
    """A door that was opened: its feed, what a sender is to call, how it stands, and what is wrong with it."""

    feed: Feed
    address: str
    stands: Readable[str]
    error: Readable[str | None]


def at_address(heard, url: str, **settings) -> Door:
    """Whatever a feed can listen to. The sender of a datagram is answered by one, which leaves by a port of its own."""
    line = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    line.setblocking(False)
    on_cleanup(line.close)

    def hear(message: Message):
        sender = urlsplit(message.origin)
        tell = lambda answer: line.sendto(answer.encode(), (sender.hostname, sender.port))
        heard(message.data, message.origin, tell if sender.scheme == "udp" else None)

    feed = Feed(url, on_message=hear, **settings)
    return Door(feed, url, computed(lambda: "open" if feed.open() else "closed"), feed.error)


def to_browsers(heard, port: int, path: str, pages: Path) -> Door:
    """A WebSocket server, and on the same port the pages that call it."""
    error = signal("opening")

    def listen(arrive):
        ended = Event()

        async def talk(connection):
            sender = "ws://{}:{}".format(*connection.remote_address)
            tell = partial(asyncio.get_running_loop().call_soon_threadsafe, server.broadcast, [connection])
            with suppress(ConnectionClosed):
                async for said in connection:
                    with suppress(ValueError):  # what is no JSON is heard as the text it is
                        said = json.loads(said)
                    arrive((said, sender, tell))

        def hand_out(connection, request):
            asked = urlsplit(request.path).path
            if asked == path:
                return None
            page = (pages / (asked.lstrip("/") or "index.html")).resolve()
            if not page.is_relative_to(pages) or not page.is_file():
                return connection.respond(404, "There is no such page.\n")
            kind = mimetypes.guess_type(page)[0] or "application/octet-stream"
            body = page.read_bytes()
            return Response(200, "OK", Headers({"Content-Type": kind, "Content-Length": str(len(body))}), body)

        async def run():
            while not ended.is_set():
                try:
                    async with server.serve(talk, None, port, process_request=hand_out):
                        arrive(None)
                        while not ended.is_set():
                            await asyncio.sleep(0.05)
                except OSError as problem:  # another program has the port: it is asked for again
                    arrive(strerror(problem.errno) if problem.errno else str(problem))
                    await asyncio.sleep(0.5)

        try:
            from websockets import ConnectionClosed, Headers
            from websockets.asyncio import server
            from websockets.http11 import Response
        except ImportError:
            arrive("pip install websockets")
        else:
            Thread(target=lambda: asyncio.run(run()), daemon=True).start()
        return ended.set

    feed = Feed(listen, on_message=lambda message: heard(*message.data) if isinstance(message.data, tuple)
                else error.set(message.data))
    return Door(feed, f"http://localhost:{port}/", computed(lambda: "open"), error)


def from_recording(heard, path: Path) -> Door:
    """A recording, a time and a message on each line, played once by the sketch's clock. Nobody is there to be told."""
    lines = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    due, arriving = deque(lines), []

    def listen(arrive):
        arriving.append(arrive)
        return arriving.clear

    feed = Feed(listen, on_message=lambda message: heard(message.data, path.name, None))

    @use_frame
    def play(frame: Frame):
        while arriving and due and due[0]["time"] <= frame.time:
            arriving[0](due.popleft()["message"])

    played = computed(lambda: f"{feed.received()} of {len(lines)} played")
    return Door(feed, path.name, played, feed.error)


DOORS = {
    "UDP": lambda heard: at_address(heard, f"udp://:{UDP_PORT}"),
    "WebSocket": lambda heard: to_browsers(heard, WEBSOCKET_PORT, WEBSOCKET_PATH, PAGES),
    "Recording": lambda heard: from_recording(heard, RECORDING),
}


# The console. Each part follows the one kind it shows.

CONSOLE = [
    rule(":root", background=VOID, color=BONE, font_family=MONO, font_size=12, letter_spacing=1.5, line_height=1,
         padding=28, gap=16, position="relative", flex_shrink=0, align_items="stretch", justify_content="flex-start",
         variables={"kit-ash": CHROME, "kit-rule": LINE}),
    rule(".name", font_size=22, letter_spacing=6, filter=partial(filters.glow, radius=8, color=ACCENT)),
    rule(".small", font_size=11, color=CHROME),
    rule(".across", height=1, flex_shrink=0, background=LINE),
    rule(".pane", background=PANEL, border=(1, "solid", LINE), border_radius=4),
    rule(".log", padding=18, gap=14, flex_grow=1, flex_basis=0, min_width=0, overflow="hidden", filter=BLOOM),
    # A hairline for each row there is room for.
    rule(".rows", height=ROWS_SHOWN * STEP, background=f"repeating-linear-gradient(to bottom, transparent 0 {STEP - 1}px, "
                                                       f"rgb(34 52 74 / 0.45) {STEP - 1}px {STEP}px)"),
    rule(".row", height=STEP - 1, margin_bottom=1, padding=(0, 6), gap=12, align_items="center", white_space="nowrap",
         transition=ROW_ARRIVES, starting_style={"opacity": 0, "translate_x": -16}),
    rule(".BREACH", background="#2a0d12", border_radius=2),
    rule(".fixed", flex_shrink=0),
    rule(".tag", min_width=80),
    rule(".cursor", width=8, height=14, flex_shrink=0, background=ACCENT),
    rule(".side", width=SIDE, flex_shrink=0, gap=14),
    rule(".card", padding=14, gap=8, transition="opacity 300ms", starting_style={"opacity": 0}),
    rule(".value", font_size=30, letter_spacing=0),
    rule(".meter", gap=8, font_family=MONO, font_size=11),
    rule(".track", height=6, border_radius=3),
    rule(".bar", transition=f"translate {METER_SECONDS}s cubic-bezier(0.65, 0, 0.35, 1)"),
    rule(".output", font_weight=400, color=var("load-ink")),
    rule(".chip", padding=(8, 12), border_radius=3),
    rule(".glass", position="absolute", inset=0, background=SCANLINES),
]


def scrollback(rows, time):
    def line(shown: Row):
        born = untrack(time)
        typed = computed(lambda: shown.body[:int((time() - born) / TYPING)])
        cursor = when(computed(lambda: rows()[-1].number == shown.number),
                      lambda: box(classes="cursor", opacity=computed(lambda: 1 - ping_pong(time(), 0.9))))
        return row(text(f"{shown.number:03d}", classes="fixed", color=DIM),
                   text(f"[{shown.tag}]", classes="fixed tag", color=TAG_INK.get(shown.tag, CHROME)),
                   text(typed, color=CHROME if shown.tag == "TRACE" else BONE, min_width=0, max_lines=1,
                        text_overflow="ellipsis"),
                   cursor, text(f"{born:06.2f}", classes="fixed", color=DIM, margin_left="auto"),
                   classes=["row", {"BREACH": shown.tag == "BREACH"}])

    return box(row(text("SCROLLBACK"), text(computed(lambda: f"{len(rows())} / {ROWS_SHOWN}")), classes="small",
                   justify_content="space-between"),
               box(each(rows, line, fallback=lambda: text("nothing has arrived at any door", color=DIM, padding=(4, 6))),
                   classes="rows"),
               classes="pane log")


def card_column(cards):
    def one(title: str):
        shown = lambda part: computed(lambda: part(cards()[title]))
        return box(text(title, classes="small", max_lines=1, text_overflow="ellipsis"),
                   text(shown(lambda card: card.value), classes="value", max_lines=1, text_overflow="ellipsis",
                        color=shown(lambda card: LEVEL_INK[card.level])),
                   text(shown(lambda card: card.note), classes="small", max_lines=1, text_overflow="ellipsis"),
                   classes="pane card")

    return box(each(cards, one, fallback=lambda: text("cards stand here once one arrives", classes="small", color=DIM)),
               gap=12, flex_grow=1)


def load_meter(load):
    ink = computed(lambda: ALERT if load() >= FULL else ACCENT)
    return kit.meter(load, "LOAD", computed(lambda: f"{load():.0%}"), bar=ink, variables={"load-ink": ink})


def chip(alert, time):
    """The alert on a field that breathes between a colour at rest and its level's, the faster the worse it is."""
    def breath():
        rest, seconds = LEVEL_BREATH[alert().level]
        return color.mix(rest, LEVEL_INK[alert().level], 0.5 * ping_pong(time(), 2 * seconds))

    return box(text(computed(lambda: alert().text), max_lines=1, text_overflow="ellipsis"), classes="chip",
               background=computed(breath),
               filter=computed(lambda: partial(filters.glow, radius=10, color=LEVEL_INK[alert().level])))


def console(state, time):
    alert = state["alert"]
    return kit.well(
        row(text("WARDNET", classes="name"), text("NODE / 07 · DRIVEN FROM OUTSIDE", classes="small"),
            justify_content="space-between", align_items="flex-end"),
        box(classes="across"),
        kit.ticker(text(computed(lambda: alert().text), color=computed(lambda: LEVEL_INK[alert().level])),
                   text("···", color=DIM),
                   scrolled=computed(lambda: MARQUEE_SPEED * time()), gap=40, height=18, font_size=13),
        row(scrollback(state["row"], time),
            box(card_column(state["card"]), load_meter(state["meter"]), chip(alert, time), classes="side"),
            gap=18, align_items="stretch"),
        box(classes="glass"),
        stylesheet=CONSOLE,
    )


# The sheet under it: the crossing, and what passed.

SHEET = [
    kit.STYLESHEET,
    rule(".wire", grid_template_columns="30px 46px 84px minmax(0px, 1fr) 466px"),
    rule(".said", font_size=10.5, line_height="16px", padding_top=1),  # on the line of the words beside it
    rule(".newest", color=RED, font_weight=700),
    rule(".listing", font_size=10.5, line_height=1.5),
]


KINDS_WRITTEN, DOOR_WRITTEN = "\n\n".join(kit.source(take) for take, _ in KINDS.values()), kit.source(from_recording)
LOG_HIGH = max(ROWS_SHOWN * STEP, 110 * CARDS_SHOWN + 6)  # as high as its rows, or as the cards beside it
CODE_LINES = max(code.count("\n") for code in (KINDS_WRITTEN, DOOR_WRITTEN))
HEIGHT = round(720 + LOG_HIGH + 28 * (len(KINDS) + len(DOORS) + WIRE_SHOWN) + 15.75 * CODE_LINES)


class Passed(NamedTuple):
    """One message and its answer, each as it went over the wire."""

    number: int
    time: float
    door: str
    kind: str | None
    said: str
    answer: str
    was_told: bool


def written(message) -> str:
    return json.dumps(message, ensure_ascii=False, default=str)


def fields(take) -> dict:
    """The fields a kind reads, each with what stands in its place where a message has none."""
    _, *named = signature(take).parameters.values()
    return {field.name: field.default for field in named}


def code(content, **declared):
    return text(content, classes="code said", max_lines=1, text_overflow="ellipsis", **declared)


@sketch(size=(1440, HEIGHT), pixel_ratio=2, capture_at=4.2)
def wardnet_live():
    time = use_time()
    state = {kind: signal(start) for kind, (_, start) in KINDS.items()}
    passed = signal(())  # the newest first
    came, told = signal(Counter()), signal(Counter())
    newest = signal({})  # of each kind, as it was written
    senders = signal(dict.fromkeys(DOORS, "nobody yet"))  # who spoke last through each door

    def heard(door: str, said, sender: str, tell: Tell | None):
        """What is done with a message: the kind it names is told of it, and its sender what was understood."""
        named = said.get("kind") if isinstance(said, dict) else None
        kind = named if named in [*KINDS] else None
        if kind:
            take, _ = KINDS[kind]
            given = {field: said[field] for field in fields(take) if field in said}
            state[kind].set(take(state[kind](), **given))
        rows = state["row"]()
        answer = written(answered(kind, rows[-1].number if rows else 0, told().total() + 1))
        was_told = False
        if tell:
            with suppress(OSError):  # whoever asked is gone
                tell(answer)
                was_told = True
        came.set(came() + Counter([(kind, door)]))
        told.set(told() + Counter([door] * was_told))
        newest.set({**newest(), kind: written(said)})
        senders.set({**senders(), door: sender})
        passed.set((Passed(came().total(), untrack(time), door, kind, written(said), answer, was_told),
                    *passed())[:WIRE_SHOWN])

    doors = {name: opened(partial(heard, name)) for name, opened in DOORS.items()}

    def crossing(kind: str | None):
        """A row of the table: a kind, what it does, how one is written, and how many came through each door."""
        take = KINDS[kind][0] if kind else None
        blank = written({"kind": kind, **fields(take)}) if take else '{"kind": …}'

        def count(door):
            is_last = computed(lambda: bool(passed()) and (passed()[0].kind, passed()[0].door) == (kind, door))
            return text(computed(lambda: came()[kind, door]), classes={"newest": is_last},
                        color=computed(lambda: None if is_last() else INK if came()[kind, door] else GREY))

        return (text(kind or "any other", font_weight=700),
                (getdoc(take) or "") if take else "Nothing: its sender is told so",
                code(computed(lambda: newest().get(kind, blank)), color=computed(lambda: INK if kind in newest() else GREY)),
                *map(count, DOORS))

    def of_door(name: str, door: Door):
        """A row of the table under it: a door, the line that opens it, and what it says of itself."""
        return (text(name, font_weight=700), code(door.address), code(kit.source(DOORS[name])),
                text(computed(lambda: door.error() or door.stands()), max_lines=1, text_overflow="ellipsis",
                     color=computed(lambda: RED if door.error() else INK)),
                code(computed(lambda: senders()[name])),
                computed(lambda: told()[name]), door.feed.dropped, door.feed.undecodable)

    def exchange(one: Passed):
        is_last = {"newest": computed(lambda: passed()[0].number == one.number)}
        return [box(cell, classes="cell") for cell in (
            text(one.number, classes=is_last), f"{one.time:.2f}", text(one.door, classes=is_last),
            code(one.said, color=INK, margin_right=8), code(one.answer, color=INK if one.was_told else GREY))]

    return kit.stage(
        console(state, time),
        kit.section(
            "Any kind, through any door",
            kit.table(map(crossing, [*KINDS, None]),
                      heads=("Kind", "What it writes", "The newest of it, as it was sent", *DOORS), left=(1, 2),
                      grid_template_columns=f"90px 190px minmax(0px, 1fr) repeat({len(DOORS)}, 90px)"),
            kit.table([of_door(name, door) for name, door in doors.items()],
                      heads=("Door", "What is called", "How it is opened", "How it stands", "Who spoke last", "answered",
                             "let go", "not read"), left=(1, 2, 3, 4), margin_top=8,
                      grid_template_columns="90px 175px minmax(0px, 1fr) 260px 180px repeat(3, 66px)"),
            note="How often each kind came through each door, the newest in red. Neither is told of the other.",
            code="KINDS × DOORS"),
        kit.section(
            "The wire",
            box((box(text(head), classes="cell heads") for head in ("", "at", "door", "what was said", "what was answered")),
                each(passed, exchange, fallback=lambda: text("nothing has arrived at any door", classes="cell", color=GREY,
                                                             grid_column="1 / -1")),
                classes="table wire", height=22 + 28 * WIRE_SHOWN),
            note="The newest messages, each beside its answer. One in grey had nobody to go to: a recording names no sender.",
            code="answered()"),
        kit.columns(
            kit.section("The kinds, as they are written", kit.listing(KINDS_WRITTEN, marked="before"),
                        note="In red is what stood before."),
            kit.section("A door, as it is written", kit.listing(DOOR_WRITTEN, marked="heard"),
                        note="In red is what it calls with whatever was said.")),
        title="Any message, any door",
        subtitle="A console with nothing scripted inside it. A terminal, a browser and a patch drive it while it runs, "
                 "and each is told what was understood.",
        footer=f"python3 wardnet_live/sender.py plays the show · http://localhost:{WEBSOCKET_PORT}/ is a page of buttons "
               "· {\"kind\": …} as one datagram from anywhere else",
        stylesheet=SHEET,
    )
