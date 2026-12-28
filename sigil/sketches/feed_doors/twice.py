"""One flight that two masts hear: the reports of two feeds put together, of which the newest is shown."""

from math import hypot
from urllib.parse import urlsplit

from sigil import Graphics, kit
from sigil.elements import Element, canvas, text
from sigil.feed import Feed, Message
from sigil.signals import computed

from feed_doors.country import mapped
from feed_doors.drawing import ASH, FAINT, INK, RED, clock, filled, stroked, words
from feed_doors.flights import LAP
from feed_doors.frames import Position
from feed_doors.sender import LATE, TWICE

SPAN = 240.0                            # the seconds that are seen
MASTS = "The roof", "Across the hills"


class Newest:
    """What each mast said last of the flight, and which of the two is newer by the time that is in the message."""

    def __init__(self, sky, port: Feed, second: Feed) -> None:
        self.sky, self.said = sky, {}               # for each mast (when it was so, when it came, where from, east, north)
        self.history: list[tuple[float, float, str]] = []       # when each came, when it was so, and from which mast

        def by_air(message: Message) -> None:
            _, _, said = message.data
            one = sky.aircraft.get(TWICE)
            if one and isinstance(said, Position) and said.address == TWICE and one.times.get("place") == sky.now:
                self.take(MASTS[0], sky.now, message.origin, one.x, one.y)

        def by_wire(message: Message) -> None:
            report = message.data
            self.take(MASTS[1], report.at, message.origin, *mapped(report.lat, report.lon))

        port.listen(by_air)
        second.listen(by_wire)

    def take(self, mast: str, at: float, origin: str, x: float, y: float) -> None:
        came = at + (LATE if mast == MASTS[1] else 0)
        if self.history and came < self.history[-1][0] - LAP / 2:       # the sky began again
            self.history.clear()
            self.said.clear()
        self.said[mast] = at, came, origin, x, y
        self.history.append((came, at, mast))

    def newest(self) -> str | None:
        return max(self.said, key=lambda mast: self.said[mast][0], default=None)


def section(sky, port: Feed, second: Feed, now) -> Element:
    both = Newest(sky, port, second)

    def asked(say):
        return computed(lambda: (now(), say())[1])

    def of(mast: str, say) -> Element:
        return text(asked(lambda: say(*both.said[mast]) if mast in both.said else "–"), color=asked(lambda: RED if both.newest() == mast else INK))

    def draw(pen: Graphics) -> None:
        now()
        left, end = 104, sky.now
        across = lambda at: pen.width - (end - at) * (pen.width - left) / SPAN
        mark = 30 * (int(end) // 30)
        while mark >= max(0, end - SPAN):
            stroked(pen, FAINT, 0.8)
            pen.line(across(mark), 0, across(mark), pen.height - 16)
            if across(mark) < pen.width - 50:
                words(pen, clock(mark), across(mark) + 4, pen.height - 3, 9.5, ASH)
            mark -= 30
        for lane, name in enumerate((*MASTS, "Shown")):
            words(pen, name, 0, 25 * lane + 14, 10.5, INK, 700)
        best, since = (-1.0, ""), 0.0
        events = sorted(both.history)
        for (came, at, mast), after in zip(events, [*(came for came, _, _ in events[1:]), end]):
            y = 25 * MASTS.index(mast) + 5
            if came > end - SPAN:
                filled(pen, INK)
                pen.rect(across(came) - 0.6, y, 1.2 if mast == MASTS[0] else 3, 11)
            best = max(best, (at, mast))
            if after > end - SPAN:
                filled(pen, RED if best[1] == MASTS[1] else INK)
                begun = max(left, across(came))
                pen.rect(begun, 55, across(after) - begun + 0.3, 11)

    def between() -> str:
        if len(both.said) < 2 or both.newest() == MASTS[0]:
            return "The roof hears it itself, twice a second, so what comes from across the hills is always older."
        one = sky.aircraft[TWICE]
        (x, y), (_, _, _, east, north) = one.carried(sky.now), both.said[MASTS[1]]
        return f"By the roof alone it would be drawn {hypot(x - east, y - north):.1f} miles from where the other mast last had it."

    rows = [(name, of(name, lambda at, came, origin, x, y: urlsplit(origin)._replace(netloc="127.0.0.1").geturl()), how,
             of(name, lambda at, *_: clock(at)), of(name, lambda at, came, *_: f"{came - at:.0f} s"), of(name, lambda at, *_: f"{sky.now - at:.1f} s"),
             of(name, lambda at, came, origin, x, y: f"{x:.2f} E, {y:.2f} N"), of(name, lambda *said: "shown" if both.said[both.newest()] == said else ""))
            for name, how in zip(MASTS, ("frames, 2 a second", "JSON, 1 in 8 s"))]
    return kit.columns(
        kit.figure(kit.table(rows, heads=("Mast", "message.origin", "sends", "as of", "delay", "its age", "miles from the field", ""), left=(1, 2, 3, 4, 5, 6, 7),
                             grid_template_columns="94px 100px 132px 66px 60px 50px 1fr 60px"),
                   label="LQA551 by two doors, and the newest is shown", code="max(said, key=lambda mast: said[mast].at)",
                   caption="Two feeds, one of them a server: Feed(\"tcp://127.0.0.1:…\"). The newest is by the time in the message. message.time_stamp says when it arrived, and one that was long on its way would win by it."),
        kit.figure(canvas(draw, height=92, width="100%"), label="Which of the two it is, over the time", caption=asked(between)),
        spans=(7, 5))
