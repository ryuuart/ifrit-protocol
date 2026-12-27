"""A wall that nothing inside it drives, and what arrival does to a message: late, twice, out of order, by the thousand, or never.

WARDNET is the wall of a network that is watched: twelve wards on a perimeter,
five relays, a camera, a gatehouse. All that it shows came from outside while it
ran, as small JSON messages:

    {"kind": "alarm", "from": "ward/07", "seq": 1, "made": 7.0, "name": "INTRUSION", "priority": 1}
    {"kind": "beat", "from": "ward/07", "seq": 8, "made": 7.51, "every": 1}
    {"kind": "ack", "of": "ward/07 INTRUSION", "by": "console 3"}
    {"kind": "row", "body": "from a terminal, with no number and no time, which does as well"}

A kind is a function, and a door is a function, and neither knows of the other.
Under them is one value, the `Wall`, and one function that makes the next of it
from a message or from time alone. So the console draws a value, any moment can
be stood in again, and the same night can be seen as a wall that is less careful
would have shown it.

The network is another program, `wardnet_live/network.py`. The sketch starts it,
tells it the time in every frame and waits until it has sent what is due, and
what it sends comes through true doors of this machine. What is lost, held back
or sent twice is so on purpose, and by that program.

    pressing a row of the alarms           acknowledges it, by a message like any other
    the wheel over the log                 holds it while more come in
    pressing the tape under the wall       stands in that moment; LIVE goes back

After SHOW seconds two doors more are open for others on this machine:

    echo '{"kind": "alarm", "name": "RAIN IN THE HALL"}' | nc -u -w0 127.0.0.1 27030
    http://localhost:27031/                a page to raise, acknowledge and shelve by

EDIT THESE FIRST
  SHOW, UDP_PORT, BROWSER_PORT: when the doors for others open, and where.
  PLAYED: False starts no network, and opens those doors at once.
  KEPT: how many seconds can be gone back.
  answered: what a sender is told.
  wall.py: the kinds, the alarm's states, when a ward counts as silent, who is told next.
  network.py: the night. doors.py: the doors. console.py: how it looks. keeping.py: the crossing of keepings and arrivals.
"""

import json
import sys
from collections import Counter
from collections.abc import Callable
from functools import partial
from inspect import getdoc
from math import isfinite, log10, sqrt
from pathlib import Path
from subprocess import PIPE, Popen
from typing import NamedTuple

from sigil import Frame, Graphics, kit, on_cleanup, sketch, use_frame
from sigil.elements import Element, box, canvas, row, rule, text
from sigil.signals import Readable, computed, each, signal, untrack, when
from wardnet_live import keeping
from wardnet_live.console import HIGH, WIDE, console
from wardnet_live.doors import Arrived, browser, datagrams, lines
from wardnet_live.keeping import ARRIVALS, KEEPINGS
from wardnet_live.signs import STEEL, clock, mark
from wardnet_live.times import BEGINS, LASTS, delays, three_times
from wardnet_live.wall import (HAPPENINGS, KINDS, STATES, Alarm, Said, Unread, Wall, ack, clear, counted, gauge, numbered, played, shelve,
                               spoken_of, step, wall, wants_a_hand, words)

NETWORK = Path(__file__).with_suffix("") / "network.py"
PLAYED = True
SHOW, UDP_PORT, BROWSER_PORT = 20, 27030, 27031
KEPT = 90
DOORS = "Datagrams", "Lines", "Browser", "File"
OTHER, UNREAD = "any other", "not read"
WIRED = 11                      # how many messages stand beside their answers
RED, INK, GREY = kit.PALETTE.warm, kit.PALETTE.foreground, kit.PALETTE.ash


class Tape:
    """Every message with its times, and the wall as it stood twice a second, from which any moment between is made."""

    def __init__(self) -> None:
        self.heard: list[Said] = []
        self.stood = [(0.0, 0, Wall())]

    def keep(self, now: Wall) -> None:
        if now.now >= self.stood[-1][0] + 0.5:
            self.stood.append((now.now, len(self.heard), now))
        if self.stood[-1][0] - self.stood[0][0] > 2 * KEPT:
            self.stood = [each for each in self.stood if each[0] > now.now - KEPT]
            gone = self.stood[0][1]
            self.heard, self.stood = self.heard[gone:], [(at, count - gone, stood) for at, count, stood in self.stood]

    def at(self, moment: float) -> Wall:
        begins, count, stood = next((each for each in reversed(self.stood) if each[0] <= moment), self.stood[0])
        return played(self.heard[count:], max(moment, begins), stood)


class Passed(NamedTuple):
    """One message and its answer, each as it went over the wire."""

    number: int
    made: float
    arrived: float
    heard: float
    door: str
    raw: str
    answer: str
    was_told: bool


def answered(said: Said, before: Wall, after: Wall) -> dict:
    """What a sender is told: whether it was understood, as what, and what it led to."""
    if after.unread_count > before.unread_count:
        _, _, why = after.unread[0]
        return {"understood": None, "why": why.why}
    kind, sender, seq = said.data["kind"], said.data.get("from") or "somebody", said.data.get("seq")
    answer = {"to": " ".join(str(part) for part in (sender, kind, seq) if part is not None), "understood": kind}
    if counted(after)["twice"] > counted(before)["twice"]:
        answer["again"] = True
    if kind in ("alarm", "clear", "ack", "shelve"):
        name = said.data.get("of") or f"{sender} {said.data.get('name')}"
        standing = {" ".join(key): one.state for key, one in after.alarms.standing.items()}
        answer["state"] = standing.get(name, "normal")
    if kind in ("beat", "ack", "shelve"):
        answer["wants"] = [" ".join(key) for key in spoken_of(after.alarms) if after.alarms.standing[key].state in ("unacknowledged", "returned")]
    return answer


def written(data) -> str:
    """What went over the wire, without the times of it, which the table has beside it."""
    if isinstance(data, Unread):
        return data.shown
    told = {name: value for name, value in data.items() if name not in ("made", "left")}
    return words(json.dumps(told, ensure_ascii=False, default=str, separators=(",", ":")))


def start_network(**doors: str) -> tuple[dict, Callable[[float], dict | None]]:
    """Starts the program that plays the network. It says where it can be called, and then answers each time it is told."""
    given = [f"--{name}={address}" for name, address in doors.items()]
    network = Popen([sys.executable, NETWORK, "--told", "--lines=0", *given], stdin=PIPE, stdout=PIPE, text=True, bufsize=1, encoding="utf-8")
    on_cleanup(network.communicate)
    where = json.loads(network.stdout.readline())

    def tell(time: float) -> dict | None:
        """What it has sent by then, or None once it is gone."""
        try:
            network.stdin.write(f"{time}\n")
            return json.loads(network.stdout.readline())
        except (OSError, ValueError):
            return None

    return where, tell


SHEET = [
    kit.STYLESHEET,
    rule(".said", font_size=10.5, line_height="16px"),
    rule(".newest", color=RED, font_weight=700),
    rule(".listing", font_size=10.5, line_height=1.5),
    rule(".crossing", display="grid", column_gap=16, row_gap=14, align_items="center"),
    rule(".state", padding=(10, 12), gap=8, align_items="flex-start", color=STEEL),
    rule(".press", padding=(3, 9), background=INK, color=kit.PALETTE.background, font_size=11, font_weight=500),
    rule(".press.off", background=kit.PALETTE.cell, color=INK),
]


def code(content, **declared):
    return text(content, **{"classes": ["code", "said"], "max_lines": 1, "text_overflow": "ellipsis", "word_break": "break-all", **declared})


def leaves(value) -> list:
    """Every number and word that a value is made of."""
    if isinstance(value, dict):
        return [leaf for key, each in value.items() for leaf in (*leaves(key), *leaves(each))]
    if isinstance(value, tuple | list):
        return [leaf for each in value for leaf in leaves(each)]
    return [value]


# The tape, under the wall.

def tape_drawn(pen: Graphics, bins: list[int], now: float, view: float | None) -> None:
    """How much came in each quarter of a second that is over, with the moment that is seen in red."""
    span = max(20, now)
    pen.no_stroke()
    across = lambda at: pen.width * at / span
    most = max(bins, default=1)
    for place, count in enumerate(bins[:int(now * 4)]):
        high = (pen.height - 16) * sqrt(count / most)
        pen.fill(kit.PALETTE.figure)
        pen.rect(across(place / 4), pen.height - 14 - high, max(1, across(0.25) - 1), high)
    pen.fill(kit.PALETTE.rule)
    pen.rect(0, pen.height - 14, pen.width, 1)
    pen.text_style(kit.SANS, 10)
    pen.fill(GREY)
    for second in range(0, int(span) + 1, 5 if span < 60 else 30):
        pen.text_align("right" if second == span else "left")
        pen.text(clock(second)[:-2], across(second), pen.height - 1)
    pen.fill(RED)
    pen.rect(across(now if view is None else view) - 1.5, 0, 3, pen.height - 12)


# The sheet.

def other_doors(inbox) -> Element:
    """Two doors for whoever else is on this machine, for as long as this stands."""
    try:
        opened = [datagrams(partial(inbox, "Datagrams"), f"udp://127.0.0.1:{UDP_PORT}"), browser(partial(inbox, "Browser"), BROWSER_PORT)]
    except OSError as problem:
        return text(f"{problem.strerror}: {UDP_PORT} or {BROWSER_PORT}", classes="code", color=RED)
    return text(computed(lambda: " · ".join(door.feed.error() or door.address for door in opened)), classes="code", color=INK)


def state_tile(state: str, note: str, now: Readable[float]) -> Element:
    one = Alarm("ward/07", "", 1, state, 0)
    return kit.figure(kit.well(lambda pen: mark(pen, one, pen.width / 2, pen.height / 2 + 2, 46, now()), dark=True, height=104),
                      label=state.capitalize(), caption=note)


def priorities(pen: Graphics) -> None:
    for priority in (1, 2, 3):
        mark(pen, Alarm("ward/07", "", priority, "acknowledged", 0), pen.width * (2 * priority - 1) / 6, pen.height / 2 + 1, 34, 0)


TILES = {
    "unacknowledged": "Its cause stands and nobody has seen it. Solid, and flashes.",
    "acknowledged": "Seen by somebody. In outline, for as long as its cause stands.",
    "returned": "Its cause left before anybody saw. Half of it, and it still flashes.",
    "shelved": "Put off by a hand, for a time. It comes back by itself.",
}

VERSIONS = {
    lambda tape: played(tape, at=2.0): "A quiet wall is grey. There is nothing on it to look at.",
    lambda tape: played(tape, at=9.2): "141 alarms and 2,600 rows later: one line says what, where and for how long.",
    lambda tape: played(tape, at=10.6, order="arrived"): "By when it came: six old rows stand in the log at 00:10.0, as if they were news.",
    lambda tape: played(tape, at=9.2, first_out=False): "Newest first: the intrusion is the 140th of the list, and the wall speaks of a door.",
}
MOMENTS = 2.0, 9.2, 10.6, 9.2


@sketch(size=(1440, 4780), pixel_ratio=2, capture_at=17.0)
def wardnet_live():
    tape, waiting, skews = Tape(), [], {}
    live, view = signal(Wall()), signal(None)                   # the moment that is seen, or None for now
    came, came_when, delayed, bins = Counter(), {}, {}, []      # what the sheet counts, brought up twice a second
    replies, answers, sent = Counter(), signal({}), signal({})
    wire, kept = signal(()), {}

    def inbox(door: str, arrived: Arrived, is_told: bool = False):
        """What came through a door, and whether its sender is told our time."""
        waiting.append((door, arrived, is_told))

    told = partial(partial, inbox, is_told=True)

    doors = {}
    if PLAYED:
        doors["Datagrams"] = datagrams(told("Datagrams"), "udp://127.0.0.1:0")
        doors["Browser"] = browser(told("Browser"))
        where, tell = start_network(datagrams=doors["Datagrams"].address,
                                    browser=doors["Browser"].address.replace("http", "ws", 1) + "wardnet")
        doors["Lines"] = lines(told("Lines"), where["lines"])
        doors["File"] = lines(told("File"), where["file"])

    def timed(door: str, arrived: Arrived, is_told: bool, now: float) -> Said:
        """A message with its three times. Whoever is not told our time has a clock of its own, and what it says is moved by
        how far that one is from ours, by the message that was the quickest so far; or none, and its message was made when
        it is heard."""
        fields = arrived.data if isinstance(arrived.data, dict) else {}
        made, left = (value if isinstance(value, int | float) and not isinstance(value, bool) and isfinite(value) else None
                      for value in (fields.get("made"), fields.get("left")))
        first = made if left is None else left
        skew = 0
        if not is_told and first is not None:
            skew = skews[arrived.origin] = min(now - first, skews.get(arrived.origin, now - first))
        left = now if left is None else min(left + skew, now)
        return Said(door, arrived.data, left if made is None else min(left, made + skew), left, now, len(tape.heard))

    @use_frame
    def hear(frame: Frame):
        now, state = frame.time, wall(live(), None, frame.time)
        batch = sorted(((timed(door, arrived, is_told, now), arrived) for door, arrived, is_told in waiting), key=lambda pair: pair[0].arrived)
        waiting.clear()
        wired = []
        for said, arrived in batch:
            before, state = state, wall(state, said, now)
            tape.heard.append(said)
            answer = written(answered(said, before, state))
            was_told = False
            if arrived.tell:
                try:
                    arrived.tell(answer)
                    was_told = True
                except OSError:
                    pass                # whoever asked is gone
            replies[said.door] += was_told
            is_read = state.unread_count == before.unread_count
            kind = said.data.get("kind") if isinstance(said.data, dict) else None
            named = kind if is_read else OTHER if isinstance(kind, str) and kind not in KINDS else UNREAD
            came[named, said.door] += 1
            came_when.setdefault((named, said.door), Counter())[int(said.heard * 2)] += 1
            delayed.setdefault(said.door, []).append(said.arrived - said.made)
            bins.extend([0] * (int(now * 4) + 1 - len(bins)))
            bins[int(now * 4)] += 1
            is_grave = kind == "alarm" and said.data.get("priority") == 1
            if not is_read or '"again"' in answer or is_grave or kind in ("ack", "shelve") or kind == "row" and "seq" not in said.data \
                    or kind == "beat" and said.arrived - said.made > 1:
                wired.append(Passed(said.number, said.made, said.arrived, now, said.door, written(said.data), answer, was_told))
        if wired:
            wire.set((*reversed(wired), *wire())[:WIRED])
        state = wall(state, None, now)
        live.set(state)
        tape.keep(state)
        for moment in {*MOMENTS}:
            if now >= moment and moment not in kept:
                kept[moment] = state
        if PLAYED and (said := tell(now)):
            sent.set(said["sent"])
            answers.set(said["answered"])
        if view() is not None and view()[1]:
            moment, speed = view()
            view.set((moment + frame.delta * speed, speed) if moment < now else None)

    shown = computed(lambda: live() if view() is None else tape.at(view()[0]))
    mode = computed(lambda: "LIVE" if view() is None else f"REPLAY ×{view()[1]}" if view()[1] else "STOPPED")
    halves = computed(lambda: int(live().now * 2))

    def press(message: dict):
        inbox("Hand", Arrived(message, "hand", 0, None))

    def go(event):
        x, _ = event.current_target.to_local(event.x, event.y)
        view.set((max(0, x / event.current_target.place.width * max(20, live().now)), 0))

    def button(label: str, does: Callable, is_on: Readable[bool]) -> Element:
        return text(label, classes=["press", {"off": computed(lambda: not is_on())}], on_click=does)

    is_fast = computed(lambda: view() is not None and view()[1] == 4)

    # Any kind, through any door.
    def crossing(kind: str):
        blank = {"any other": "{\"kind\": \"weather\", …}", "not read": "half a message, NaN, bytes, a word for a number"}

        def count(door: str):
            is_last = computed(lambda: bool(tape.heard) and halves() - 4 < max(came_when.get((kind, door), {-9: 0})))
            many = computed(lambda: halves() and came[kind, door])

            def marks():
                now, when_ = halves(), came_when.get((kind, door), {})
                most = max([3, *when_.values()])
                return [(RED if place == max(when_, default=0) and is_last() else INK, 0.15 + 0.85 * log10(1 + when_[place]) / log10(1 + most))
                        if when_.get(place) else (kit.PALETTE.rule, 0.06) for place in range(now - 39, now + 1)]

            return row(kit.strip(computed(marks), height=14, flex_grow=1),
                       text(computed(lambda: f"{many():,}"), width=40, text_align="right", classes={"newest": is_last},
                            color=computed(lambda: None if is_last() else INK if many() else kit.PALETTE.rule)), gap=6, align_items="center")

        fields = kit.source(KINDS[kind][0]).split("/, ")[1].split("):")[0] if kind in KINDS else blank[kind]
        return (text(kind, font_weight=700), (getdoc(KINDS[kind][0]) if kind in KINDS else "Nothing: its sender is told why"),
                code(fields), *map(count, DOORS))

    def of_door(name: str, call: Callable, down: str):
        door = doors.get(name)
        many = computed(lambda: halves() and sum(count for (_, at), count in came.items() if at == name))
        ways = computed(lambda: halves() and sorted(delayed.get(name, [0])))
        return (text(name, font_weight=700), code(kit.source(call)),
                code(computed(lambda: door.feed.error() or "open") if door else "shut"),
                computed(lambda: f"{sent().get(name, 0):,}"), computed(lambda: f"{many():,}"),
                computed(lambda: f"{1000 * ways()[len(ways()) // 2]:.0f} ms" if halves() else ""),
                computed(lambda: f"{halves() and replies[name]:,}" if door and door.can_answer else "it cannot"),
                computed(lambda: f"{answers().get(name, 0):,}" if door and door.can_answer else ""), down)

    # An alarm, state by state.
    def stepped(state: str):
        def cell(happening: str):
            after = [step(state, happening, holds) for holds in (True, False)]
            led = after[0] if after[0] == after[1] else f"{after[0]}, or normal"
            stays = led == state
            many = computed(lambda: live().alarms.taken[state, happening])
            is_last = computed(lambda: live().alarms.newest == (state, happening))
            said = "the next is told" if (state, happening) == ("unacknowledged", "time") else "" if stays else led
            return row(text(said, color=computed(lambda: RED if is_last() else INK)),
                       text(computed(lambda: f"{many()}" if many() else ""), color=computed(lambda: RED if is_last() else GREY), margin_left="auto"),
                       gap=6)
        return (text(state, font_weight=700), *map(cell, HAPPENINGS))

    def version(call: Callable, moment: float, caption: str):
        is_past = computed(lambda: live().now >= moment)
        stands = computed(lambda: call(tape.heard) if is_past() else Wall())
        return kit.figure(kit.thumbnail(console(stands, mode=f"AT {clock(moment)}"), size=(WIDE, HIGH), width=325),
                          code=kit.source(call).replace("tape, ", ""), caption=caption)

    is_by = computed(lambda: live().now >= 9.3)

    @computed
    def compared() -> str:
        if not is_by():
            return ""
        stood = kept[9.2]
        one, other = leaves(stood), leaves(played(tape.heard, stood.now))
        differ = sum(a != b for a, b in zip(one, other)) + abs(len(one) - len(other))
        return f"{len(one):,} numbers and words, and {differ or 'none'} of them differ"

    def exchange(one: Passed):
        is_last = {"newest": computed(lambda: wire()[0].number == one.number)}
        return [box(cell, classes="cell") for cell in (
            text(f"{one.made:.2f}", classes=is_last), f"{one.arrived:.2f}", f"{one.heard:.2f}", text(one.door, classes=is_last),
            code(one.raw, color=INK, margin_right=8), code(one.answer, color=INK if one.was_told else kit.PALETTE.sky))]

    sums = computed(lambda: halves() and counted(untrack(live)))
    figures = {
        "sent, as the network counts": lambda: sum(sent().values()),
        "heard": lambda: halves() and came.total(),
        "never came, as the gaps tell": lambda: halves() and sums()["never came"],
        "neither, so far": lambda: halves() and max(0, sum(sent().values()) - came.total() - sums()["never came"]),
        "heard out of order": lambda: halves() and sums()["out of order"],
        "heard half a second late, or more": lambda: halves() and sums()["late"],
        "heard twice": lambda: halves() and sums()["twice"],
        "heard, and not to be read": lambda: halves() and live().unread_count,
    }

    return kit.stage(
        console(shown, mode, press),
        row(button("LIVE", lambda: view.set(None), computed(lambda: view() is None)),
            button("×4", lambda: view.set((view()[0] if view() else max(0, live().now - 12), 4)), is_fast),
            canvas(lambda pen: tape_drawn(pen, bins, halves() / 2 if view() is None else live().now, view() and view()[0]),
                   height=46, flex_grow=1, on_click=go),
            text("Press the tape to stand in that moment.", classes="caption", width=120), gap=14, align_items="center", margin_top=-10),
        kit.columns(
            kit.section("When", canvas(lambda pen: three_times(pen, tape.heard, min(halves() / 2, BEGINS + LASTS + 1)), height=262),
                        canvas(lambda pen: delays(pen, tape.heard[:halves() and None]), height=150),
                        note="A line for each message, from when it was made to when it arrived, as the last relay wrote down, "
                             "and the frame it was heard in. Under it, how long they were on their way."),
            kit.section("What it comes to", kit.numeral(
                computed(lambda: wants_a_hand(live().alarms)), caption="alarms want a hand"),
                kit.table([(name, computed(lambda tell=tell: f"{tell():,}")) for name, tell in figures.items()], heads=("messages", "")),
                text("What is lost is known by the number after it, so the last of a sender is not missed until another comes.", classes="caption")),
            spans=(9, 3)),
        kit.section(
            "Any arrival, any keeping",
            box(text(""), *(text(name, classes="label") for name in ARRIVALS), text("right for", classes="caption"),
                *(part for keep, use in KEEPINGS.items() for part in (
                    text(keep.__name__, classes="code", color=INK), *(keeping.cell(keep, name) for name in ARRIVALS), text(use, classes="caption"))),
                classes="crossing", grid_template_columns=f"112px repeat({len(ARRIVALS)}, minmax(0px, 1fr)) 84px"),
            note="Four seconds of one signal. Grey is what was so, ink what the wall shows, and red where it is wrong. "
                 "The spike lasts a few thousandths of a second, and is one message.",
            code="keep(heard, now)"),
        kit.section(
            "Any kind, through any door",
            kit.table(map(crossing, [*KINDS, OTHER, UNREAD]), heads=("Kind", "What it does", "What it reads", *DOORS), left=(1, 2),
                      grid_template_columns=f"74px 262px minmax(0px, 1fr) repeat({len(DOORS)}, 178px)"),
            kit.table([of_door(*one) for one in (
                ("Datagrams", lambda heard: datagrams(heard, "udp://127.0.0.1:0"), "nobody says so"),
                ("Lines", lambda heard: lines(heard, "tcp://127.0.0.1:…"), "the door says so, and calls again"),
                ("Browser", lambda heard: browser(heard), "the page is told, and the wall is not"),
                ("File", lambda heard: lines(heard, "file:…/wardnet.log"), "nobody says so"))],
                heads=("Door", "How it is opened", "stands", "sent", "heard", "on the way", "answered", "answers came", "if the other end dies"),
                left=(1, 2, 8), margin_top=8, grid_template_columns="74px minmax(0px, 1fr) 70px 60px 60px 80px 80px 90px 262px"),
            note="The last twenty seconds of each kind at each door, and how many came. Neither is told of the other. "
                 "All that was lost, the network dropped on purpose.",
            code="KINDS × DOORS"),
        kit.section(
            "An alarm, until it is let go of",
            kit.columns(
                box(kit.comparison((state_tile(state, note, computed(lambda: live().now)) for state, note in TILES.items()), columns=2),
                    kit.figure(kit.well(priorities, dark=True, height=74),
                               caption="Priority 1, 2 and 3. The shape says it, and the colour says it again."), gap=16),
                box(kit.table(map(stepped, STATES), heads=("It is", *HAPPENINGS),
                              left=(1, 2, 3, 4, 5), grid_template_columns="104px repeat(4, minmax(0px, 1fr)) 176px"),
                    text("What each state becomes, and how often tonight. Empty where nothing changes. The names of the states are those of the standards "
                         "for alarms; this table is the sketch's own, and shorter than theirs. That the first of many is what led to the others is a guess, "
                         "by when they were made.", classes="caption"),
                    kit.listing(kit.source(step), marked="is_active", font_size=10), gap=14),
                spans=(4, 8)),
            note="It has a life apart from its cause. Three things move it: the cause, a hand, and time.",
            code="step(state, happening, is_active)"),
        kit.section(
            "The same night, one word changed",
            kit.comparison(version(call, moment, caption) for (call, caption), moment in zip(VERSIONS.items(), MOMENTS)),
            row(text("Lived through to 9.2 s, and made anew from the tape to 9.2 s:", classes="caption"),
                text(compared, classes="caption", color=INK, font_weight=700), gap=6),
            note="The console again, given what the same messages come to by another word.",
            code="played(tape, at)"),
        kit.section(
            "The wire",
            box((box(text(head), classes=["cell", "heads"]) for head in ("made", "arrived", "heard", "door", "what was said", "what was answered")),
                each(wire, exchange, fallback=lambda: text("nothing has arrived at any door", classes="cell", color=GREY, grid_column="1 / -1")),
                classes="table", height=22 + 27 * WIRED, grid_template_columns="52px 58px 52px 84px minmax(0px, 1fr) 520px"),
            note="The messages that asked for more than to be read, the newest first. An answer in grey could go nowhere.",
            code="answered(said, before, after)"),
        kit.columns(
            kit.section("Four kinds, as they are written", kit.listing("\n\n".join(map(kit.source, (gauge, clear, ack, shelve))), marked="at"),
                        note="In red, who said it, and when it was made."),
            kit.section("A door, and what the numbers tell", kit.listing(kit.source(datagrams), marked="heard"),
                        kit.listing(kit.source(numbered), marked="missing"),
                        note="In red, what a door calls, and what is known to be lost.")),
        row(text("For others on this machine:", classes="caption"),
            when(computed(lambda: not PLAYED or live().now >= SHOW), partial(other_doors, inbox),
                 fallback=lambda: text(f"udp://127.0.0.1:{UDP_PORT} and http://localhost:{BROWSER_PORT}/ open at {clock(SHOW)}", classes="code")), gap=8),
        title="Any message, any door",
        subtitle="A wall that nothing inside it drives. What it is sent comes late, twice, out of order, by the thousand, or not at all, "
                 "and it has to say which.",
        footer="python3 wardnet_live/network.py plays the network by itself · a real alarm has a horn as well, and a sketch has no sound "
               "· the names of wards and people are made up",
        stylesheet=SHEET,
    )
