"""The hero of the sheet with its labels, and what stands right under it: how many are up there, and what was heard to know it."""

from collections import Counter
from math import ceil

from sigil import Frame, Graphics, kit, use_frame
from sigil.elements import Element, box, canvas, text
from sigil.feed import Feed
from sigil.signals import computed, signal

from feed_doors import stage
from feed_doors.drawing import ASH, FAINT, INK, RED, clock, filled, stroked, words
from feed_doors.hall import Hall
from feed_doors.hearing import Sky, checked
from feed_doors.reading import unstamped

LABELS = {                              # the flights that are named on the stage, and how far the words stand from each
    0x4B17F2: (-152, 58), 0x4B1A03: (34, -34), 0x4CC2B6: (44, 26), 0xA3E1F0: (42, -10)}
BIN = 10                                # seconds of the sky to a bar


def hero(sky: Sky, now, hall: Hall, red: int) -> Element:
    """The stage, and beside four of the aircraft what is known of each and for how long."""
    space = stage.scene(sky, now, hall.drums, hall.moved, hall.lamps, red)

    def known(address: int) -> list[str]:
        now()
        one = sky.aircraft.get(address)
        if one is None or one.feet is None:
            return ["", ""]
        return [one.name or f"{address:06X}", f"{one.feet:,.0f} ft  {one.knots:.0f} kt  " + (f"{one.age('place', sky.now):.1f} s ago" if one.believed(sky.now) else f"silent {one.age('place', sky.now):.0f} s")]

    labels = {address: box(text(computed(lambda address=address: known(address)[0]), font_weight=700), text(computed(lambda address=address: known(address)[1]), white_space="pre"),
                           classes="on_air" + (" red" if address == red else "")) for address in LABELS}
    places = signal({})

    @use_frame
    def follow(frame: Frame) -> None:
        found = {}
        for address, label in labels.items():
            one = sky.aircraft.get(address)
            seen = one is not None and one.feet is not None and "place" in one.times and not one.landed and stage.within(*one.carried(sky.now))
            label.opacity = 1 if seen else 0
            if seen:
                x, y = space.to_local(*space.project(stage.placed(*one.carried(sky.now), one.feet))[:2])
                right, down = LABELS[address]
                label.translate_x, label.translate_y = x + right, y + down
                found[address] = x, y, right, down
        places.set(found)

    def leads(pen: Graphics) -> None:
        for address, (x, y, right, down) in places().items():
            stroked(pen, "#f6efdc", 1)
            pen.line(x, y, x + (right if right > 0 else -14), y + down + (0 if down > 20 else 18))

    return box(space, canvas(leads, position="absolute", inset=0), *labels.values(), position="relative", height=820, overflow="hidden")


class Tally:
    """How many frames were heard and how many refused, for every few seconds of the sky."""

    def __init__(self, sky: Sky) -> None:
        self.sky, self.heard, self.refused = sky, Counter(), Counter()

    def checked(self, raw: bytes) -> tuple:
        """What a frame says. One that is refused is noted by the time it was heard at, since a feed counts it and keeps nothing of it."""
        try:
            return checked(raw)
        except ValueError:
            count(self.refused, unstamped(raw)[0])
            raise

    def hear(self) -> None:
        count(self.heard, self.sky.now)


def count(counter: Counter, time: float) -> None:
    """Counts one more at a time of the sky. Each counter is emptied by itself as the sky begins again, since all that
    came for a frame is read before any of it is heard."""
    if time < BIN * (max(counter, default=0) - 6):
        counter.clear()
    counter[int(time // BIN)] += 1


def tallied(tally: Tally, now) -> Element:
    def draw(pen: Graphics) -> None:
        now()
        shown = 40
        last = int(tally.sky.now // BIN)
        bins, most = range(last - shown + 1, last + 1), max([*tally.heard.values(), 1])
        most = 200 * ceil(most / 200)
        left = 30
        wide, foot = (pen.width - left) / shown, pen.height - 16
        for level in range(200, most + 1, 200):
            y = foot - (foot - 12) * level / most
            stroked(pen, FAINT, 0.8)
            pen.line(left, y, pen.width, y)
            words(pen, f"{level}", 0, y + 3.5, 9.5, ASH)
        for place, at in enumerate(bins):
            if at < 0:
                continue
            high, bad = ((foot - 12) * counts[at] / most for counts in (tally.heard, tally.refused))
            filled(pen, INK)
            pen.rect(left + place * wide + 1, foot - high, wide - 2, high)
            filled(pen, RED)
            pen.rect(left + place * wide + 1, foot - high - bad, wide - 2, bad)
            if at % 6 == 0:
                words(pen, clock(at * BIN)[:5], left + place * wide + 1, pen.height - 3, 9.5, ASH)

    return canvas(draw, height=150, width="100%")


def summary(port: Feed, sky: Sky, hall: Hall, tally: Tally, now, code: str) -> Element:
    """How many are believed to be there, by how much that came, and the call that hears it."""
    def believed() -> int:
        now()
        return sum(one.believed(sky.now) and not one.landed for one in sky.aircraft.values())

    def oldest() -> str:
        now()
        ages = [one.age("place", sky.now) for one in sky.aircraft.values() if one.believed(sky.now) and not one.landed]
        return f"{max(ages, default=0):.1f} s"

    lost = computed(lambda: (now(), ", ".join(one.name for one in sky.seen() if not one.believed(sky.now)) or "none")[1])
    return kit.columns(
        kit.numeral(computed(lambda: f"{believed()}"), label="Aircraft believed to be there", font_size=132, caption=computed(lambda: f"No longer: {lost()}")),
        kit.output({
            "frames heard": computed(lambda: f"{port.received():,}"),
            "thrown away by their parity": computed(lambda: f"{port.undecodable():,}"),
            "of a kind that nobody reads": computed(lambda: (now(), f"{sky.unread:,}")[1]),
            "the oldest place still believed": computed(oldest),
            "cards that fell on the board": computed(lambda: (now(), f"{hall.drums.turned:,}")[1]),
        }),
        kit.figure(tallied(tally, now), label="Frames in every ten seconds, and in red those refused"),
        kit.figure(kit.listing(code, font_size=11, line_height=1.45, marked=("decode=tally.checked", "on_message=hear")), label="All of it by one call"),
        spans=(2, 3, 4, 3))
