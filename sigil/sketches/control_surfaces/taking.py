"""How a message is taken: what of it is a share of a whole, and what a value makes of that.

A `Source` is one control as a wire says it: a fader, a knob, an encoder that
only says steps, two controls that are one number, a pad, a dimmer. A way is
what a value makes of what a source says: `state`, `event`, `gate`, `level`,
`latched`. Any way takes any source, or several, of which the last that was
moved has the value.

`Ears` hears every wire of a sketch in the order in which things happened, and
hands each message to those alone that asked for its address.
"""

from collections import defaultdict
from collections.abc import Callable
from itertools import chain
from math import inf
from typing import NamedTuple

from sigil import Frame, use_frame, use_time
from sigil.feed import Feed
from sigil.motion import Spring, clamp, tween
from sigil.signals import Readable, computed, signal
from control_surfaces.wires import Said

Reader = Callable[[Said, float], float | None]
LONG_AGO = -1e6


class Ears:
    """Every wire of a sketch. A feed is heard to its end before the next is, so that of two hands in one frame the last word
    would be that of the wire opened last: here all are read together and put in the order they came."""

    def __init__(self, *feeds: Feed):
        self.feeds, self.asked = feeds, defaultdict(list)
        use_frame(self.hear)

    def hear(self, frame: Frame):
        for message in sorted(chain(*(feed.read() for feed in self.feeds)), key=lambda message: message.time_stamp):
            self.tell(message.data)

    def tell(self, said: Said):
        for function in [*self.asked[said.address], *self.asked["*"]]:
            function(said)

    def listen(self, address: str, function: Callable[[Said], None]):
        self.asked[address].append(function)


class Source(NamedTuple):
    """The addresses a control speaks by, and what makes the function that reads its messages, given where the value stands."""
    addresses: tuple[str, ...]
    reader: Callable[[], Reader]
    placed: bool = True             # it has a place of its own, which may be another than the value's


def placed(address: str, high: float, at: int = 0) -> Source:
    def read(said: Said, value: float) -> float | None:
        return clamp(said.arguments[at] / high) if len(said.arguments) > at else None
    return Source((address,), lambda: read)


def fader(number: int, page: int = 1) -> Source:
    return placed(f"/{page}/fader{number}", 1)


def control(number: int) -> Source:
    return placed(f"/control/{number}", 127)


def note(number: int) -> Source:
    return placed(f"/note/{number}", 127)


def dimmer(channel: int, universe: int = 0) -> Source:
    return placed(f"/universe/{universe}", 255, at=channel - 1)


def turned(number: int, steps: int = 100) -> Source:
    """An encoder with no end, as many `steps` for the whole way. 1 to 63 is so many up, and 127 down to 65 so many down."""
    def read(said: Said, value: float) -> float:
        step = said.arguments[0]
        return clamp(value + (step if step < 64 else step - 128) / steps)
    return Source((f"/control/{number}",), lambda: read, placed=False)


def paired(number: int) -> Source:
    """Two controls of seven bits that are one of fourteen, the fine one 32 above the coarse. The fine one completes it."""
    def reader() -> Reader:
        coarse = 0

        def read(said: Said, value: float) -> float | None:
            nonlocal coarse
            if said.address == f"/control/{number}":
                coarse = said.arguments[0]
                return None
            return (128 * coarse + said.arguments[0]) / 16383
        return read
    return Source((f"/control/{number}", f"/control/{number + 32}"), reader)


# What a control does that stands elsewhere than its value, from where it was and where it is now.

def jump(value: float, before: float | None, place: float) -> float | None:
    return place


def pickup(value: float, before: float | None, place: float) -> float | None:
    """Nothing, until it has been where the value stands."""
    return place if before is not None and (before - value) * (place - value) <= 1e-6 else None


def scaled(value: float, before: float | None, place: float) -> float | None:
    """As much of the way that is left to the value as it goes of its own, so that both reach the end together."""
    if before is None:
        return None
    room, left = (1 - before, 1 - value) if place > before else (before, value)
    return clamp(value + (place - before) * left / room) if room else value


TAKEN = {"jump": jump, "pickup": pickup, "scaled": scaled}


class Value(NamedTuple):
    """A share of a whole, who moved it last, and what is told to it."""
    share: Readable[float]
    by: Readable[str]

    def __call__(self) -> float:
        return self.share()


def hear(ears: Ears, sources: Source | tuple[Source, ...], function: Callable[[float, Said], None], value: Callable[[], float] = lambda: 0,
         taken: str = "jump") -> Readable[str]:
    """Has a function called with every share that some sources say, and answers who said the last."""
    by = signal("")

    def heard_by(source: Source) -> Callable[[Said], None]:
        read, before = source.reader(), {}

        def heard(said: Said):
            place = read(said, value())
            if place is None:
                return
            stood, before[said.by] = before.get(said.by), place
            share = TAKEN[taken](value(), stood, place) if source.placed else place
            if share is not None:
                by.set(said.by)
                function(share, said)
        return heard

    for source in (sources,) if isinstance(sources, Source) else sources:
        heard = heard_by(source)
        for address in source.addresses:
            ears.listen(address, heard)
    return by


def state(ears: Ears, sources, start: float, ease: float, taken: str = "jump") -> Value:
    """What was said last holds until another is said, and the value goes after it, keeping the speed it has."""
    target, value = signal(start), signal(start)
    going = Spring(start, period=2.2 * ease, damping_ratio=1)

    @use_frame
    def follow(frame: Frame):
        nonlocal going
        if value() != target():
            going = going.step(target(), frame.delta)
            value.set(going.value)
            if abs(going.value - target()) < 5e-4 and abs(going.velocity) < 5e-3:
                going = Spring(target(), period=2.2 * ease, damping_ratio=1)
                value.set(target())

    return Value(value, hear(ears, sources, lambda share, said: target.set(share), target, taken))


def event(ears: Ears, sources, rise: float, fall: float) -> Value:
    """It rises and dies by itself, and nothing has to come for it to end. A second number of the message is how long it lasts."""
    time, thrown = use_time(), signal((0.0, 0.0, LONG_AGO, fall))

    @computed
    def value() -> float:
        start, strength, since, falling = thrown()
        up = tween(time(), start, strength, rise, delay=since, easing="quad-out")
        return up * tween(time(), 1, 0, falling, delay=since + rise, easing="quad-in")

    def throw(share: float, said: Said):
        if share:
            seconds = said.arguments[1] if said.address == "/gust" and len(said.arguments) > 1 else fall
            thrown.set((value(), share, time(), seconds))

    return Value(value, hear(ears, sources, throw))


def gate(ears: Ears, sources, rise: float, fall: float) -> Value:
    """Up while it is held, as high as it was struck. It is let go no sooner than it has risen, so that a strike that is over
    within one frame is seen."""
    time, held = use_time(), signal((0.0, 0.0, LONG_AGO, LONG_AGO))

    @computed
    def value() -> float:
        start, force, since, until = held()
        up = tween(time(), start, force, rise, delay=since, easing="quad-out")
        return up * tween(time(), 1, 0, fall, delay=max(until, since + rise), easing="quad-in")

    def struck(share: float, said: Said):
        start, force, since, until = held()
        if share and (until < inf or share != force):
            held.set((value(), share, time(), inf))
        elif not share and until == inf:
            held.set((start, force, since, time()))

    return Value(value, hear(ears, sources, struck))


def level(ears: Ears, sources) -> Value:
    """Taken as it comes."""
    value = signal(0.0)
    return Value(value, hear(ears, sources, lambda share, said: value.set(share), value))


def latched(ears: Ears, sources) -> Value:
    """On at one strike and off at the next."""
    value = signal(0.0)
    return Value(value, hear(ears, sources, lambda share, said: value.set(1 - value()) if share else None))


def merged(ears: Ears, universe: int, held: float = 10) -> Callable[[], dict[str, tuple]]:
    """One universe out of what every console says of it: each dimmer as high as the highest has it. It is heard as `/universe/0`.

    A console that falls silent is counted for ten seconds more, and the last of all for ever. A packet that is behind the last
    of its own sequence came late, and is thrown away.
    """
    time, said_last = use_time(), {}

    def packet(said: Said):
        sequence, *levels = said.arguments
        if said.by in said_last and (sequence - said_last[said.by][0]) % 256 > 128:
            return
        said_last[said.by] = sequence, time(), levels
        live = [levels for _, at, levels in said_last.values() if time() - at < held] or [levels]
        ears.tell(Said(f"/universe/{universe}", tuple(map(max, *live)) if len(live) > 1 else tuple(live[0]), said.by))

    ears.listen(f"/artnet/{universe}", packet)
    return said_last
