"""When a reading is too old: four kinds of it by their age, how far wrong an old place comes, and why an aircraft is not heard.

What is shown is of whichever flight is silent now, or of the one that was last, so all that is said of it is asked of it in every frame.
"""

from functools import cache
from math import cos, hypot, radians, sin, sqrt

from sigil import Frame, Graphics, kit, use_frame
from sigil.elements import Element, canvas, text
from sigil.signals import Readable, computed, signal

from feed_doors.country import MAST, ground, heard, horizon
from feed_doors.drawing import ASH, CELL, FAINT, INK, PAPER, RED, clock, filled, stroked, words
from feed_doors.flights import state
from feed_doors.hearing import BELIEVED, FARTHEST, Aircraft, silent

SPAN = 240.0                            # the seconds that are seen
LANE = 44
HOLDS, STRAIGHT = 0x4CC2B6, 0xA3E1F0     # a flight that goes round and round, and one that never turns
KINDS = {
    "name": ("Name", "It does not change in flight."),
    "place": ("Place", "It is carried on by the last speed. After 45 s an aircraft in a hold is up to {drift:.1f} miles from there, and two must stay 3 apart."),
    "height": ("Height", "At 3,000 ft a minute it is 1,000 ft wrong by then, and two must stay 1,000 apart."),
    "speed": ("Speed", "An aircraft that slows down to land loses 30 knots in that time."),
}


def reason(one: Aircraft, now: float) -> str:
    """What stands between the mast and where a flight is by now, if anything does."""
    x, y = one.carried(now)
    if hypot(x - MAST[0], y - MAST[1]) > horizon(one.feet):
        return "below the horizon"
    return "in plain view" if heard(x, y, one.feet) else "behind a hill"


def lanes(sky, now, address: Readable[int]) -> Element:
    """A tick for each reading of a flight, solid as long as it is believed and dashed from then on."""
    def draw(pen: Graphics) -> None:
        now()
        one, left = sky.aircraft.get(address()), 0
        across = lambda at: pen.width - (sky.now - at) * (pen.width - left) / SPAN
        mark = 30 * (int(sky.now) // 30)
        while mark >= max(0, sky.now - SPAN):
            stroked(pen, FAINT, 0.8)
            pen.line(across(mark), 0, across(mark), pen.height - 16)
            if across(mark) < pen.width - 50:
                words(pen, clock(mark), across(mark) + 4, pen.height - 3, 9.5, ASH)
            mark -= 30
        for lane, (kind, limit) in enumerate((kind, BELIEVED[kind]) for kind in KINDS):
            y = LANE * lane + 26
            words(pen, KINDS[kind][0], 0, y - 10, 10.5, INK, 700)
            times = [at for at, heard in one.heard if heard == kind] if one else []
            for at, after in zip(times, [*times[1:], sky.now]):
                good = min(after, at + limit)
                if good > sky.now - SPAN:
                    filled(pen, INK)
                    pen.rect(max(0, across(at)), y - 5, max(across(good) - max(0, across(at)), 1), 10)
                if after > good and after > sky.now - SPAN:
                    stroked(pen, RED, 1.8, (4, 3))
                    pen.line(max(0, across(good)), y, across(after), y)
            filled(pen, PAPER)
            for at in times:
                if at > sky.now - SPAN:
                    pen.rect(across(at) - 0.3, y - 5, 0.6, 10)

    return kit.well(canvas(draw, height=LANE * len(KINDS) + 18, width="100%"), padding=(4, 10), place="start stretch")


@cache
def drift(address: int, first: int, last: int, longest: int = 90) -> list[tuple[float, float]]:
    """How far a place that is carried on comes from the flight itself, after so many seconds and at the worst of the way."""
    found = []
    for later in range(0, longest + 1, 3):
        worst = 0.0
        for start in range(first, last, 7):
            then, there = state(address, start), state(address, start + later)
            if then and there:
                on = then.knots / 3600 * later
                worst = max(worst, hypot(then.x + on * sin(radians(then.heading)) - there.x, then.y + on * cos(radians(then.heading)) - there.y))
        found.append((later, worst))
    return found


def drifted() -> Element:
    limit = BELIEVED["place"]

    def ruled(pen: Graphics, field) -> None:
        stroked(pen, RED, 1.2)
        pen.line(field.left, field.y(3), field.right, field.y(3))
        pen.line(field.x(limit), field.y(0), field.x(limit), field.y(3))
        words(pen, "3 miles: no two may be nearer", field.left + 4, field.y(3) - 5, 10, RED)
        words(pen, f"{limit:.0f} s", field.x(limit) + 5, field.y(0.35), 10, RED, 700)

    return kit.figure(kit.chart({"straight on": drift(STRAIGHT, 0, 600), "in a hold": drift(HOLDS, 100, 600)}, ruled, x=(0, 90), y=(0, 7), marked="in a hold",
                                x_ticks=(0, 15, 30, 45, 60, 75, 90), y_ticks=(0, 3, 6), height=186),
                      label="How far wrong an old place is", code="x + knots × seconds",
                      caption="Miles between where it is drawn and where it really is, by the seconds since it was last heard. The worst case along its way.")


def section_through(sky, now, address: Readable[int], why: Readable[str]) -> Element:
    """The sky on edge, from the mast toward a flight: the hills, and what is below the straight way past them or below the horizon."""
    def draw(pen: Graphics) -> None:
        now()
        one, floor_, far, deep = sky.aircraft.get(address()), pen.height - 26, FARTHEST, 13000.0
        if one is None or one.feet is None or "place" not in one.times:
            words(pen, "It has not been heard yet", 12, 24, 11.5, ASH)
            return
        x, y = one.carried(sky.now)
        east, north, foot = MAST[0], MAST[1], MAST[2] + ground(*MAST[:2])
        away = hypot(x - east, y - north)
        across = lambda miles: pen.width * miles / far
        up = lambda feet: floor_ - (floor_ - 8) * feet / deep
        steps = [far * step / 240 for step in range(241)]
        hills = [ground(east + (x - east) * mile / away, north + (y - north) * mile / away) for mile in steps]
        # What is hidden: below the steepest way past every hill so far, or below the edge of the world.
        steepest, hidden = -1e9, []
        for mile, feet in zip(steps, hills):
            if mile > 0.5:
                steepest = max(steepest, (feet - foot) / mile)
            edge = max(0.0, mile / 1.23 - sqrt(foot)) ** 2
            hidden.append(max(feet, foot + steepest * mile if steepest > -1e8 else 0, edge))
        filled(pen, "#c9c4b6")
        pen.polygon([(across(mile), max(0, up(feet))) for mile, feet in zip(steps, hidden)] + [(pen.width, floor_), (0, floor_)])
        filled(pen, INK)
        pen.polygon([(across(mile), up(feet)) for mile, feet in zip(steps, hills)] + [(pen.width, floor_), (0, floor_)])
        pen.rect(0, floor_, pen.width, 2)
        stroked(pen, INK, 1.6)
        pen.line(1, floor_, 1, up(foot))
        for mile in range(0, int(far) + 1, 10):
            words(pen, f"{mile} mi" if mile else "the mast", across(mile) + (0 if mile else 2), pen.height - 6, 9.5, ASH, align="center" if mile else "left")
        for feet in (5000, 10000):
            stroked(pen, FAINT, 0.8)
            pen.line(0, up(feet), pen.width, up(feet))
            words(pen, f"{feet:,} ft", pen.width - 3, up(feet) - 4, 9.5, ASH, align="right")
        lost = not one.believed("height", sky.now)
        stroked(pen, RED if lost else INK, 1, (4, 3))
        pen.line(1, up(foot), across(away), up(one.feet))
        filled(pen, RED if lost else INK)
        pen.circle(across(away), up(one.feet), 4.5)
        words(pen, f"{one.name or '?'}, {one.age('place', sky.now):.0f} s old", across(away) + 8, up(max(one.feet, 5200)) + 4, 11.5, RED if lost else INK, 700)
        words(pen, "hidden from the mast", across(38), up(700), 10.5, INK, align="center")

    return kit.figure(kit.well(canvas(draw, height=186, width="100%"), padding=0, place="start stretch", background=CELL), label=why,
                      caption=f"A cut from the mast to the aircraft. Whatever is in the grey is hidden, by a hill or by the curve of the earth. With no hill between, an aircraft at 3,000 ft is lost "
                              f"at {horizon(3000):.0f} miles, and one at 23,000 ft at {horizon(23000):.0f}.")


def section(sky, now, first: int) -> Element:
    """The ages of the flight that is silent, and what they are worth. Until one is, and once none is any more, the last of them, which is ``first`` at first."""
    address = signal(first)

    @use_frame
    def follow(frame: Frame) -> None:
        asked = [one for one in sky.seen() if silent(one, sky.now)]
        if asked and address() not in {one.address for one in asked}:
            address.set(min(asked, key=lambda one: one.age("height", sky.now)).address)

    def said(say, otherwise: str):
        """What there is to say of the flight now."""
        return computed(lambda: (now(), say(one) if (one := sky.aircraft.get(address())) and one.feet is not None and "place" in one.times else otherwise)[1])

    def status(one: Aircraft) -> str:
        if one.landed:
            return f"{one.name} has landed."
        if not silent(one, sky.now):
            return f"Every flight within {FARTHEST:.0f} miles is heard now. {one.name} was the last that was not."
        return f"{one.name} is {reason(one, sky.now)} and was last heard {one.age('place', sky.now):.0f} s ago. Nothing announces that: the frames only stop."

    def old(kind: str) -> Readable[bool]:
        return computed(lambda: (now(), bool(one := sky.aircraft.get(address())) and kind in one.times and not one.believed(kind, sky.now))[1])

    def reading(kind: str) -> Element:
        late = old(kind)
        return text(said(lambda one: f"{one.age(kind, sky.now):.1f} s" if kind in one.times else "–", "–"), color=computed(lambda: RED if late() else INK), font_weight=computed(lambda: 700 if late() else 400))

    drifted_by = dict(drift(HOLDS, 100, 600))[45]
    table = kit.table([(name, reading(kind), "all of its flight" if kind == "name" else f"{BELIEVED[kind]:.0f} s", why.format(drift=drifted_by)) for kind, (name, why) in KINDS.items()],
                      heads=(said(lambda one: one.name, "–"), "last heard", "good for", "because"), left=(3,), grid_template_columns="70px 74px 96px 1fr")
    why = said(lambda one: f"{one.name} is {reason(one, sky.now)}" if not one.landed else f"{one.name} has landed", "Nothing is silent yet")
    return kit.section("When a reading is too old", kit.columns(table, lanes(sky, now, address), spans=(5, 7)), kit.columns(section_through(sky, now, address, why), drifted(), spans=(7, 5)),
                       index=5, note=said(status, "Nothing is silent yet."))
