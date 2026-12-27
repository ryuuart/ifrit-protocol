"""How a message is taken: what of it is a share of a whole, and what a value makes of that.

A `Source` is one control as a wire says it: a fader, a knob, an encoder that
only says steps, two controls that are one number, a pad, a dimmer. A way is
what a value makes of what a source says: `state`, `event`, `gate`, `level`,
`latched`. Any way takes any source, or several, of which the last that was
moved has the value.

`Ears` hears every wire of a sketch in the order in which things happened, and
hands each message to those alone that asked for its address. It is told as
well where a motor has put a control, since a rule for two hands goes by where
the control stands and not by what the hand said last.
"""

from collections import defaultdict
from collections.abc import Callable, Iterable
from itertools import chain
from math import inf
from typing import Literal, NamedTuple

from sigil import Frame, use_frame, use_time
from sigil.feed import Feed
from sigil.motion import Spring, clamp, tween
from sigil.signals import Readable, computed, signal
from control_surfaces.wires import Said

Reader = Callable[[Said, float], float | None]
LONG_AGO = -1e6
COUNTED = 10                        # seconds for which a console that says nothing more still counts
NEAR = 1 / 127                      # a control that is as near as this stands where the value does: seven bits tell no more


class Ears:
    """Every wire of a sketch. A feed is heard to its end before the next is, so that of two hands in one frame the last word
    would be that of the wire opened last: here all are read together and put in the order they came."""

    def __init__(self, *feeds: Feed):
        self.feeds, self.asked, self.standing = feeds, defaultdict(list), defaultdict(list)
        if feeds:
            use_frame(self.hear)

    def hear(self, frame: Frame):
        for message in sorted(chain(*(feed.read() for feed in self.feeds)), key=lambda message: message.time_stamp):
            self.tell(message.data)

    def tell(self, said: Said):
        for function in [*self.asked[said.address], *self.asked["*"]]:
            function(said)

    def listen(self, address: str, function: Callable[[Said], None]):
        self.asked[address].append(function)

    def brought(self, address: str, by: str, place: float):
        """Says where a control stands that no hand moved: whoever tells a motor its place says so here too."""
        for function in self.standing[address]:
            function(by, place)


class Source(NamedTuple):
    """The addresses a control speaks by, and what makes the function that reads its messages, given where the value stands.

    A control with a place of its own may stand elsewhere than the value. A blow has no place, and a step neither
    place nor force.
    """
    addresses: tuple[str, ...]
    reader: Callable[[], Reader]
    kind: Literal["place", "blow", "step"] = "place"


def placed(address: str, high: float, at: int = 0, kind: Literal["place", "blow"] = "place") -> Source:
    def read(said: Said, value: float) -> float | None:
        return clamp(said.arguments[at] / high) if len(said.arguments) > at else None
    return Source((address,), lambda: read, kind)


def fader(number: int, page: int = 1) -> Source:
    return placed(f"/{page}/fader{number}", 1)


def control(number: int) -> Source:
    return placed(f"/control/{number}", 127)


def note(number: int) -> Source:
    return placed(f"/note/{number}", 127, kind="blow")


def dimmer(channel: int, universe: int = 0) -> Source:
    return placed(f"/universe/{universe}/{channel}", 255)


def turned(number: int, steps: int = 100) -> Source:
    """An encoder with no end, as many `steps` for the whole way. 1 to 63 is so many up, and 127 down to 65 so many down."""
    def read(said: Said, value: float) -> float:
        step = said.arguments[0]
        return clamp(value + (step if step < 64 else step - 128) / steps)
    return Source((f"/control/{number}",), lambda: read, "step")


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
    return place if before is not None and (abs(before - value) <= NEAR or (before - value) * (place - value) <= 0) else None


def scaled(value: float, before: float | None, place: float) -> float | None:
    """As much of the way that is left to the value as it goes of its own, so that both reach the end together."""
    if before is None:
        return None
    room, left = (1 - before, 1 - value) if place > before else (before, value)
    return clamp(value + (place - before) * left / room) if room else value


TAKEN = {"jump": jump, "pickup": pickup, "scaled": scaled}


class Value(NamedTuple):
    """A share of a whole, and who moved it last."""
    share: Readable[float]
    by: Readable[str]

    def __call__(self) -> float:
        return self.share()


def several(sources: Source | Iterable[Source]) -> tuple[Source, ...]:
    return (sources,) if isinstance(sources, Source) else tuple(sources)


def forceful(sources: Source | Iterable[Source]) -> tuple[Source, ...]:
    """Those of some sources that can strike or be held. A step of an encoder is no blow."""
    return tuple(source for source in several(sources) if source.kind != "step")


def hear(ears: Ears, sources: Source | Iterable[Source], function: Callable[[float, Said], None], value: Callable[[], float] = lambda: 0,
         taken: str = "jump") -> Readable[str]:
    """Has a function called with every share that some sources say, and answers who said the last."""
    by = signal("")

    def heard_by(source: Source) -> tuple[Callable, Callable]:
        read, before = source.reader(), {}

        def heard(said: Said):
            place = read(said, value())
            if place is None:
                return
            stood, before[said.by] = before.get(said.by), place
            share = TAKEN[taken](value(), stood, place) if source.kind == "place" else place
            if share is not None:
                by.set(said.by)
                function(share, said)
        return heard, before.__setitem__

    for source in several(sources):
        heard, stands = heard_by(source)
        for address in source.addresses:
            ears.listen(address, heard)
            ears.standing[address].append(stands)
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

    return Value(value, hear(ears, forceful(sources), throw))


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

    return Value(value, hear(ears, forceful(sources), struck))


def level(ears: Ears, sources) -> Value:
    """Taken as it comes."""
    value = signal(0.0)
    return Value(value, hear(ears, sources, lambda share, said: value.set(share), value))


def latched(ears: Ears, sources) -> Value:
    """On at one strike and off at the next. What has a place strikes as it leaves nothing, and not at every place it goes through."""
    value, struck = signal(0.0), {}
    blows = {address for source in several(sources) if source.kind == "blow" for address in source.addresses}

    def turn(share: float, said: Said):
        came_from, struck[said.address] = struck.get(said.address, 0), share
        if share and (said.address in blows or not came_from):
            value.set(1 - value())

    return Value(value, hear(ears, forceful(sources), turn))


def merged(ears: Ears, universe: int, held: float = COUNTED):
    """One universe out of what every console says of it: each dimmer as high as the highest has it, and said by that one. The
    first dimmer is heard as `/universe/0/1`, whenever its level or its holder is another.

    A console that falls silent is counted for `held` seconds more, and the last of all for ever. A packet that is behind the last
    of its own sequence came late, and is thrown away.
    """
    time, said_last, holders = use_time(), {}, {}

    def packet(said: Said):
        sequence, *levels = said.arguments
        if said.by in said_last and (sequence - said_last[said.by][0]) % 256 > 128:
            return
        said_last[said.by] = sequence, time(), levels
        live = {by: levels for by, (_, at, levels) in said_last.items() if by == said.by or time() - at < held}
        for channel in range(max(map(len, live.values()))):
            high = {by: levels[channel] for by, levels in live.items() if channel < len(levels)}
            holder, _ = holders.get(channel, (None, 0))
            level = max(high.values())
            if high.get(holder) != level:       # of two that are as high, the one that had it keeps it
                holder = max(high, key=high.get)
            if (holder, level) != holders.get(channel):
                holders[channel] = holder, level
                ears.tell(Said(f"/universe/{universe}/{channel + 1}", (level,), holder))

    ears.listen(f"/artnet/{universe}", packet)
