"""One feed and three who hear it, one of whom goes and comes back, and what an absence costs by how long a row takes to leave."""

from math import floor

from sigil import Frame, Graphics, kit, use_frame
from sigil.elements import Element, box, canvas, row, text
from sigil.feed import Feed, Message
from sigil.signals import Readable, computed, each, signal

from feed_doors.drawing import ASH, FAINT, INK, RED, filled, stroked, words
from feed_doors.frames import Position

LISTENERS = {                           # what each makes of what it had and of what it hears
    "Last heard": lambda before, now: now,
    "Highest": max,
    "Lowest": min,
}
ROUND = 10.0                            # seconds after which the absences come again
AWAY = ("Highest", 5.0, 7.5)            # who goes, and from when to when
SHORT = (6.0, 6.5)                      # an absence that is half a second long
LANE, SPAN, TALLEST = 46, 15.0, 26000


def heights(feed: Feed, names: Readable, keep: dict, rows: int, moves: dict[str, str] | None = None) -> Element:
    """A row for each who listens: what it kept, how many it heard, and when it heard them."""
    times: dict[str, list[float]] = {name: [] for name in keep}
    clock = signal(0.0)

    @use_frame
    def tick(frame: Frame) -> None:
        clock.set(frame.time)

    def listener(name: str, place: Readable[int]) -> Element:
        height, count = signal(None), signal(0)

        def hear(message: Message) -> None:
            _, _, said = message.data
            if isinstance(said, Position) and said.altitude is not None:
                height.set(said.altitude if height() is None else keep[name](height(), said.altitude))
                count.set(count() + 1)
                if not times[name] or clock() > times[name][-1]:
                    times[name].append(clock())

        feed.listen(hear)
        return row(text(name, classes="who"), box(box(width=computed(lambda: f"{100 * (height() or 0) / TALLEST:.1f}%"), classes="level"), classes="scale"), text(computed(lambda: f"{height() or 0:,.0f} ft"), classes="feet"),
                   text(computed(lambda: f"{count():,} heard"), classes="count"), classes=f"listener {(moves or {}).get(name, '')}", translate_y=computed(lambda: LANE * place()))

    def draw(pen: Graphics) -> None:
        now = clock()
        across = lambda at: pen.width - (now - at) * pen.width / SPAN
        for second in range(max(0, floor(now - SPAN) + 1), floor(now) + 1):
            if second % 5 == 0:
                stroked(pen, FAINT)
                pen.line(across(second), 0, across(second), pen.height)
                if across(second) < pen.width - 24:
                    words(pen, f"{second} s", across(second) + 4, pen.height - 2, 9.5, ASH)
        for lane, heard in enumerate(times.values()):
            y = LANE * lane + 14
            filled(pen, INK)
            for at in heard:
                if across(at) > 0:
                    pen.rect(across(at) - 2, y, 2.1, 10)
            for before, after in zip(heard, heard[1:]):
                if after - before > 0.12 and across(after) > 0:
                    stroked(pen, RED, 1.2)
                    pen.rect(max(1, across(before)), y + 0.5, across(after) - 2 - max(1, across(before)), 9)

    return box(box(each(names, listener), position="relative", height=rows * LANE), canvas(draw, height=rows * LANE + 14, width="100%"),
               display="grid", grid_template_columns="1.3fr 1fr", column_gap=20)


def section(feed: Feed) -> list[Element]:
    """All of them hear the messages of the roof, the same feed that the whole sky is by."""
    names, two = signal([*LISTENERS]), signal(["Goes slowly", "Goes at once"])

    @use_frame
    def leave(frame: Frame) -> None:
        who, leaves, returns = AWAY
        phase = frame.time % ROUND
        now = [name for name in LISTENERS if name != who or not leaves <= phase < returns]
        if now != names():
            names.set(now)
        now = [] if SHORT[0] <= phase < SHORT[1] else ["Goes slowly", "Goes at once"]
        if now != two():
            two.set(now)

    keep = {name: LISTENERS["Last heard"] for name in ("Goes slowly", "Goes at once")}
    return [kit.columns(
        kit.figure(heights(feed, names, LISTENERS, 3), label=computed(lambda: f"Listening: {len(names())}"), code="feed.listen(hear)",
                   caption="Each is a row of each(names, listener) and hears for as long as it is there. The one who comes back is another: it counts from none, "
                           "and what was said while it was away, in red, is made up for by nobody."),
        kit.figure(heights(feed, two, keep, 2, {"Goes slowly": "slow", "Goes at once": "quick"}), label="Gone for half a second, both",
                   code="ending_style and transition",
                   caption="One that is called back while it is still on its way out is the same row, and goes on counting. So the length of a transition, which is a "
                           "thing of the look, decides whether what a listener knew is kept."),
        spans=(7, 5))]
