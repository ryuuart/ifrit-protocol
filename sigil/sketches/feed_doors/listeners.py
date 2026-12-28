"""One feed and three who hear it, one of whom goes and comes back, and what an absence costs by how long a row takes to leave."""

from collections.abc import Callable
from math import floor

from sigil import Frame, Graphics, kit, on_cleanup, use_frame
from sigil.elements import Element, box, canvas, row, text
from sigil.feed import Feed, Message
from sigil.signals import Readable, computed, each, signal

from feed_doors.drawing import ASH, CELL, FAINT, INK, RED, filled, line, stroked, words
from feed_doors.flights import LAP
from feed_doors.frames import Name, Position
from feed_doors.sender import PACE

LISTENERS = {                           # what each keeps of what it had and of what it hears, and what for
    "Last heard": (lambda before, now: now, "Is anything still coming in?"),
    "Highest": (max, "The record of the day"),
    "Lowest": (min, "Who came nearest to the ground?"),
}
AWAY = ("Highest", 14.2, 17.5)          # who goes, and from when to when: just as one goes by that is higher than all the others
AGAIN, SHORT = 10.0, (6.0, 6.5)         # an absence of half a second, and after how many seconds there is another
LANE, SPAN, TALLEST = 58, 15.0, 45000

Held = tuple[int, int]                  # a height in feet and the address of the aircraft that is so high


def said(message: Message) -> Held | None:
    """The height a message gives and whose it is, where it gives one."""
    _, _, frame = message.data
    return (frame.altitude, frame.address) if isinstance(frame, Position) and frame.altitude is not None else None


def desk(feed: Feed, called: dict[int, str], names: Readable, keep: dict[str, Callable], rows: int, chart: Callable, *, reasons: dict[str, str], moves: dict[str, str] | None = None) -> Element:
    """A row for each who listens, with what it holds and how many it heard, and beside them a picture of that over the time."""
    now_held: dict[str, tuple[Held, int]] = {}                  # for each that listens what it holds and how many messages it heard
    history: list[tuple[float, dict]] = []

    @use_frame
    def note(frame: Frame) -> None:
        history.append((frame.time, dict(now_held)))
        while history[0][0] < frame.time - SPAN:
            history.pop(0)
        drawn.set(frame.time)

    drawn = signal(0.0)

    def listener(name: str) -> Element:
        held, count = signal(None), signal(0)

        def hear(message: Message) -> None:
            if one := said(message):
                held.set(one if held() is None else keep[name](held(), one))
                count.set(count() + 1)
                now_held[name] = held(), count()

        feed.listen(hear)
        on_cleanup(lambda: now_held.pop(name, None))

        def whose() -> str:
            drawn()
            return called.get(held()[1], f"{held()[1]:06X}") if held() else "–"

        return row(box(text(name, classes="who"), text(reasons[name], classes="tiny", white_space="nowrap"), gap=2),
                   box(text(computed(whose), font_weight=700), text(computed(lambda: f"{held()[0]:,} ft" if held() else "–")), classes="feet", gap=2),
                   text(computed(lambda: f"{count():,} heard"), classes="count"), classes=f"listener {(moves or {}).get(name, '')}", translate_y=LANE * [*keep].index(name))

    def draw(pen: Graphics) -> None:
        now = drawn()
        across = lambda at: pen.width - (now - at) * pen.width / SPAN
        for lane in range(rows):
            filled(pen, CELL)
            pen.rect(0, LANE * lane, pen.width, LANE - 6)
        for second in range(max(0, floor(now - SPAN) + 1), floor(now) + 1):
            if second % 5 == 0:
                stroked(pen, FAINT)
                pen.line(across(second), 0, across(second), pen.height)
                if across(second) < pen.width - 24:
                    words(pen, f"{second} s", across(second) + 4, pen.height - 2, 9.5, ASH)
        for lane, name in enumerate(keep):
            chart(pen, name, history, across, LANE * lane + LANE - 10, LANE - 16)

    return box(box(each(names, listener), position="relative", height=rows * LANE), canvas(draw, height=rows * LANE + 12, width="100%"),
               display="grid", grid_template_columns="minmax(0, 1fr) minmax(0, 1.15fr)", column_gap=20)


def stepped(pen: Graphics, history: list, across: Callable, value: Callable[[dict], float | None]) -> None:
    """A line through a value over the time, with a gap where there is none."""
    run: list[tuple[float, float]] = []
    for at, now_held in [*history, (0, {})]:
        y = value(now_held)
        if y is not None:
            run.append((across(at), y))
            continue
        if len(run) > 1:
            line(pen, run)
        run = []


def section(feed: Feed) -> list[Element]:
    """All of them hear the messages of the roof, the same feed that the whole sky is by."""
    names, two = signal([*LISTENERS]), signal(["Leaves slowly", "Leaves at once"])
    keep = {name: keeps for name, (keeps, _) in LISTENERS.items()}
    called: dict[int, str] = {}                                 # the name of each aircraft that ever said one
    stayed: dict[str, Held] = {}                                # what each would hold if it had never been away
    before: list[tuple[float, dict]] = []

    def stays(message: Message) -> None:
        if isinstance(message.data[2], Name):
            called[message.data[2].address] = message.data[2].name
        if one := said(message):
            for name, keeps in keep.items():
                stayed[name] = keeps(stayed[name], one) if name in stayed else one

    feed.listen(stays)

    @use_frame
    def leave(frame: Frame) -> None:
        before.append((frame.time, dict(stayed)))
        while before[0][0] < frame.time - SPAN:
            before.pop(0)
        who, leaves, returns = AWAY
        now = [name for name in LISTENERS if name != who or not leaves <= frame.time % (LAP / PACE) < returns]
        if now != names():
            names.set(now)
        now = [] if SHORT[0] <= frame.time % AGAIN < SHORT[1] else ["Leaves slowly", "Leaves at once"]
        if now != two():
            two.set(now)

    def heights(pen: Graphics, name: str, history: list, across: Callable, foot: float, high: float) -> None:
        up = lambda feet: foot - high * feet / TALLEST
        stroked(pen, "#aaa594", 3)
        stepped(pen, before, across, lambda held: up(held[name][0]) if name in held else None)
        stroked(pen, INK, 1.6)
        stepped(pen, history, across, lambda held: up(held[name][0][0]) if name in held else None)
        if name in stayed and (name not in history[-1][1] or history[-1][1][name][0] != stayed[name]):
            feet, address = stayed[name]
            words(pen, f"missed {called.get(address, f'{address:06X}')}, {feet:,} ft", pen.width - 4, up(feet) + 13, 10, RED, 700, "right")

    def counts(pen: Graphics, name: str, history: list, across: Callable, foot: float, high: float) -> None:
        most = max((count for _, held in history for _, count in held.values()), default=1)
        stroked(pen, INK if name == "Leaves slowly" else RED, 1.6)
        stepped(pen, history, across, lambda held: foot - high * held[name][1] / most if name in held else None)

    pair = {name: keep["Last heard"] for name in ("Leaves slowly", "Leaves at once")}
    return [kit.columns(
        kit.figure(desk(feed, called, names, keep, 3, heights, reasons={name: why for name, (_, why) in LISTENERS.items()}), label=computed(lambda: f"Listening: {len(names())} of 3"), code="feed.listen(hear)",
                   caption="The height each holds, over the last fifteen seconds; in grey what it would hold if it had never been away. Each is a row of each(names, listener) and hears while it is there. "
                           "“Highest” was away while QEL9 went over at 41,000 ft. The one that came back is a new one: it knows nothing of before, and the feed does not repeat what was said."),
        kit.figure(desk(feed, called, two, pair, 2, counts, reasons={"Leaves slowly": "fades for 0.8 s", "Leaves at once": "fades for 0.1 s"}, moves={"Leaves slowly": "slow", "Leaves at once": "quick"}), label="Both away for half a second",
                   code="ending_style and transition",
                   caption="How many each has heard. A row that is called back while it is still fading is the same row and goes on counting. One that is gone starts from none. "
                           "So the length of a fade, which is a matter of looks, decides whether a listener keeps what it knew."),
        spans=(7, 5))]
