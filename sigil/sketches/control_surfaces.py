"""An OSC desk, a MIDI pad controller and two lighting consoles steer one stage, and the desk, the pads and the lamps are told what became of it.

A control surface is a second place where a value stands. A fader, a ring of
lights, a pad and a lamp each hold what they were last told, so what is hard
about them is that one value has two holders, or five.

The stage is a lighting designer's model box: six silks in a wind, a wash with
a strobe, eight footlights, a spot that follows whoever stands there. What each
of these is moved by is one word of `steered`: the box is given values, and
never knows by which wire they came. Before the box stand the devices, drawn as
they say they stand, and beside it three lamps that hold what they were
answered. The consoles have plain faders, which nothing can move, so they are
told nothing.

Below are the ways a message is taken, what becomes of a value that two hands
move, each wire with all that came on it and what goes back, one pad on four
wires of which three fail, any value by any control, and the box again with one
word of `steered` changed.

The devices are another program, `control_surfaces/devices.py`, which the
sketch starts. It has no clock of its own: every frame tells it the time and
waits until what it sent has come, and the next frame hears it.

EDIT THESE FIRST
  steered: what moves each value, `wind=control(74)`, and how it is taken: state, event, gate, level or latched, and how fast.
  DESK, PADS, LIGHTS, LAMPS, STAND_INS: for a device of your own, take its name out of STAND_INS and say where it is:
    "udp://:27070" for a desk, "midi:Launchpad" for a controller, which takes `mido` and `python-rtmidi`, "udp://:6454" for
    consoles and LAMPS for the lamps they light.
  PAGES: which values the eight faders of a desk have, page by page.
  LIT_AT, TINTS: when a pad is told that its footlight is lit, and the number of its colour.
  TOLD, MOST, TOLD_AGAIN: how often in a second a motor and the lamps are told, and when the lamps are told again what they hold.
"""

import json
import sys
from collections import defaultdict, deque
from collections.abc import Callable
from functools import partial
from importlib.util import find_spec
from inspect import signature
from itertools import cycle
from pathlib import Path
from subprocess import PIPE, Popen
from typing import NamedTuple

from sigil import Frame, kit, on_cleanup, on_mount, sketch, use_frame, use_time
from sigil.color import rgba
from sigil.elements import Element, box, rule, text
from sigil.feed import Feed, osc
from sigil.motion import clamp, remap
from sigil.signals import Readable, computed, signal, untrack, when
from sigil.world import camera, group
from control_surfaces import rig, takeover
from control_surfaces.failing import FAILS, trial
from control_surfaces.lanes import INK, SPAN, Lane, lanes, trace
from control_surfaces.taking import (
    COUNTED, Ears, Source, Value, control, dimmer, event, fader, gate, latched, level, merged, note, paired, placed, state, turned,
)
from control_surfaces.ways import Way, way
from control_surfaces.wires import (
    BAUD, PULSING, STEADY, Controller, Said, artnet, artnet_packet, control_packet, light_packet, midi, osc_packet, port, said_by,
)

DESK = PADS = LIGHTS = "udp://127.0.0.1:0"      # port 0 is one that the system picks, and the stand-ins are told which
LAMPS = ""                                      # where the lamps listen; the stand-in's say so themselves
STAND_INS = ["desk", "pads", "lighting", "trials"]

NOTES = range(36, 44)
SPOT = 44                           # the pad that lights the follow spot
GUST, PALETTE = placed("/gust", 1, kind="blow"), [placed("/palette", 1, at=part) for part in range(3)]
CHASE = [dimmer(6), dimmer(7), dimmer(8)] * 3
PAGE_1, PAGE_2 = (Source(("/1", "/2"), lambda page=page: lambda said, value: float(said.address == page)) for page in ("/1", "/2"))
PAGES = {
    1: ["wind", "gust", "red", "green", "blue", "strobe", "follow", "master"],
    2: [f"foot {place + 1}" for place in range(len(NOTES))],
}

LIT_AT = 0.35
TINTS = [9, 37, 45]                 # the numbers a pad knows its colours by, one after another, as the footlights have theirs
DARK, WHITE = rig.IDLE, 3
OPEN, FLASHES = 0.36, (2, 14)       # the part of a round that the strobe is open, and the rounds a second from its foot to its top
WARM = 0.0, 0.18, 0.74              # the wash until somebody says one, as light
TOLD = 30                           # times a second that a motor or a ring is told where to stand, where that is another
MOST, TOLD_AGAIN = 40, 0.8          # packets a second to the lamps: DMX behind them takes 44, and what stands still is said again
DRAWN = 12                          # times a second that the lanes are drawn


class Show(NamedTuple):
    """Every value of the stage, each with who moved it last."""
    wind: Value
    gust: Value
    wash: list[Value]
    strobe: Value
    feet: list[Value]
    follow: Value
    followed: Value
    master: Value

    def named(self, name: str) -> Value:
        if name.startswith("foot "):
            return self.feet[int(name[5:]) - 1]
        return dict(zip(("red", "green", "blue"), self.wash)).get(name) or getattr(self, name)


def steered(
    ears,
    wind=(fader(1), turned(16)),
    gust=GUST,
    wash=[dimmer(1), dimmer(2), dimmer(3)],
    strobe=dimmer(5),
    feet=[note(number) for number in NOTES],
    follow=paired(1),
    followed=note(SPOT),
    master=turned(23),
):
    return Show(
        state(ears, wind, 0.5, ease=0.3),
        event(ears, gust, rise=0.15, fall=1.2),
        [state(ears, *part, ease=0.1) for part in zip(wash, WARM)],
        level(ears, strobe),
        [gate(ears, foot, rise=0.05, fall=0.35) for foot in feet],
        state(ears, follow, 0.22, ease=0.04),
        latched(ears, followed),
        state(ears, master, 0.8, ease=0.1),
    )


WIRED = {name: given.default for name, given in signature(steered).parameters.items() if name != "ears"}


def moving(show: Show) -> rig.Stage:
    """The values as the box takes them. The wave in the silks and the round of the strobe are added up frame by frame, so
    that another speed leaves alone how far they have come."""
    gone, turns = signal(0.0), signal(0.0)

    def wind() -> float:
        return remap(show.wind(), 0, 1, -1, 1)

    @use_frame
    def carry(frame: Frame):
        gone.set(gone() + 5 * abs(rig.blown(wind(), show.gust())) * frame.delta)
        turns.set(turns() + remap(show.strobe(), 0, 1, *FLASHES) * frame.delta if show.strobe() else 0.0)

    return rig.Stage(wind, show.gust, gone, show.wash, lambda: turns() % 1 < OPEN, show.feet, show.follow, show.followed, show.master)


class Wire:
    """A port, the feed that hears it, and what every device that called it holds by now.

    What a device was told outlives the frame it was told in. So that is kept here by who it is and by what, and
    a packet goes only where it would be news.
    """

    def __init__(self, address: str, read: Callable):
        self.time, self.raw = use_time(), b""
        self.port = port(address)
        self.feed = Feed(self.port.open, decode=said_by(read, self.keep), capacity=4096)
        self.lanes = defaultdict(lambda: deque(maxlen=1500))
        self.told, self.ever, self.answers, self.last, self.count = {}, {}, deque(maxlen=8000), (b"", ""), 0

    def keep(self, raw: bytes):
        self.raw = raw

    def remember(self, said: Said):
        for place, number in enumerate(said.arguments or (1,)):
            if isinstance(number, int | float):
                self.lanes[said.address, place].append((self.time(), number))

    def hold(self, to: str, what: object, said: object, packet: Callable[[], bytes], again: float = 1e9) -> bool:
        """Tells a device something it does not hold yet, or that it was told so many seconds ago, and answers whether it did."""
        before, at = self.told.get((to, what), (None, -1e9))
        if not to or before == said and self.time() - at < again:
            return False
        raw = packet()
        self.port.send(raw, to)
        self.told[to, what], self.ever[to, what] = (said, self.time()), said
        self.answers.append((self.time(), to, what))
        self.last, self.count = (raw, to), self.count + 1
        return True

    def forget(self, to: str):
        self.told = {key: said for key, said in self.told.items() if key[0] != to}


# The devices, and what they hold.

def stand_ins(wires: dict[str, Wire]) -> Callable[[float], dict]:
    """Starts the program that plays the devices, and answers what tells it the time, waits for what it sent, and is told what each holds."""
    if not STAND_INS:
        return lambda time: {}
    given = [f"--{name}={wire.port.url}" for name, wire in wires.items() if name in STAND_INS]
    lamps = [f"--lamps={LAMPS}"] if LAMPS and "lighting" in STAND_INS else []
    devices = Popen([sys.executable, Path(__file__).with_suffix("") / "devices.py", "--told", *given, *lamps],
                    stdin=PIPE, stdout=PIPE, text=True, bufsize=1, encoding="utf-8")
    on_cleanup(devices.communicate)

    def tell(time: float) -> dict:
        devices.stdin.write(f"{time}\n")
        said = json.loads(devices.stdout.readline())
        for wire in wires.values():
            wire.port.wait(said["sent"].get(wire.port.url, 0))
        return said["holds"]

    return tell


def tagged(stage: Element, tags: list[tuple[tuple, str, Readable[str]]]) -> list[Element]:
    """A name over what stands at a place of the scene, with a word that is live."""
    made = [box(text(name, classes="named"), text(said, classes="said"), classes="over") for _, name, said in tags]

    @on_mount
    def put():
        for (place, *_), tag in zip(tags, made):
            x, y, _ = stage.project(place)
            tag.left, tag.top = x - stage.bounds.x, y - stage.bounds.y         # a place on the page, and a name is put in the room
    return made


class Trip:
    """How long the last word of a ride takes until the motor stands, from the moment at which the desk says it sent it; and
    how far the first fader of the desk is from its value, while a finger holds it and a second after it was let go."""

    def __init__(self, show: Show, ears: Ears, held: Readable[dict], answers: Wire):
        self.show, self.held, self.time, self.answers = show, held, use_time(), answers
        self.legs, self.going, self.under, self.after = signal({}), None, signal(0.0), signal(0.0)
        self.lifted = None
        ears.listen("/1/fader1", self.hear)
        ears.listen("/1/fader1/z", self.touched)
        use_frame(self.follow)

    def hear(self, said: Said):
        self.going = {"from": self.show.wind(), "to": said.arguments[0], "sent": self.held()["desk"]["said_at"], "heard": self.time()}

    def touched(self, said: Said):
        self.lifted = None if said.arguments[0] else self.time()
        if said.arguments[0]:
            self.under.set(0.0)

    def follow(self, frame: Frame):
        device, going = self.held().get("desk"), self.going
        if not device:
            return
        value = self.show.wind()
        off = abs(device["places"][0] - value)
        if device["finger"] is not None:
            self.under.set(max(self.under(), off))
        elif self.lifted is not None and frame.time - self.lifted >= 1:
            self.after.set(off)
            self.lifted = None
        if going is None:
            return
        if "near" not in going and abs(value - going["to"]) <= 0.1 * abs(going["to"] - going["from"]):
            going["near"] = frame.time
        if "rest" not in going and value == going["to"]:
            going["rest"] = frame.time
        said, at = self.answers.told.get((device["at"], "/1/fader1"), (None, 0))
        if "told" not in going and "rest" in going and said == round(value, 3):
            going["told"] = at
        if "told" in going and device["finger"] is None and off < 6e-4:
            self.legs.set({name: going[name] - going["sent"] for name in ("heard", "near", "rest", "told")} | {"motor": frame.time - going["sent"]})
            self.going = None


@sketch(size=(1440, 5205), capture_at=11.9333, pixel_ratio=2)
def control_surfaces():
    now, held, tick = use_time(), signal({}), signal(0.0)
    desk, pads, lighting, trials = Wire(DESK, osc), Wire(PADS, midi), Wire(LIGHTS, artnet), Wire("udp://127.0.0.1:0", osc)
    ears = Ears(desk.feed, pads.feed, lighting.feed, trials.feed)
    merged(ears, 0)

    show = steered(ears)
    stage = moving(show)
    values = {page: [show.named(name) for name in names] for page, names in PAGES.items()}

    # Who is there, and what of theirs is not to be moved: what a finger is on.
    pages, touched, controllers, turnings = {}, set(), {}, deque(maxlen=60)
    if isinstance(pads.port, Controller):
        controllers[pads.port.url] = None           # one that is opened by name is there before it is touched

    def turned_to(page: int, said: Said):
        pages[said.by] = page
        desk.forget(said.by)
        turnings.append((now(), page, said.by))

    def fingered(place: int, said: Said):
        (touched.add if said.arguments[0] else touched.discard)((said.by, place))
        desk.told.pop((said.by, f"/1/fader{place}"), None)

    for page in PAGES:
        ears.listen(f"/{page}", partial(turned_to, page))
        for place in range(1, 9):
            ears.listen(f"/{page}/fader{place}/z", partial(fingered, place))

    @use_frame(time_step=1 / TOLD)
    def motors(frame: Frame):
        for who, page in pages.items():
            for place, value in enumerate(values[page], 1):
                name, stands = PAGES[page][place - 1], round(value(), 3)
                label, fader = f"/{page}/label{place}", f"/{page}/fader{place}"
                desk.hold(who, label, name, lambda: osc_packet(label, name))
                if (who, place) not in touched:
                    if desk.hold(who, fader, stands, lambda: osc_packet(fader, stands)):
                        ears.brought(fader, who, stands)

    ears.listen("*", lambda said: controllers.setdefault(said.by) if said.address.startswith(("/note", "/control")) else None)
    ears.listen("/exclusive", lambda said: pads.forget(said.by))

    @use_frame(time_step=1 / TOLD)
    def lights(frame: Frame):
        told = {pad: (tint if foot() >= LIT_AT else DARK, STEADY)
                for pad, tint, foot in zip(NOTES, cycle(TINTS), show.feet)}
        told[SPOT] = (WHITE, PULSING) if show.followed() else (DARK, STEADY)
        rings = {place: round(127 * value()) for place, value in enumerate(values[1], 48)}
        for who in controllers:
            for pad, color in told.items():
                pads.hold(who, pad, color, lambda: light_packet(pad, *color))
            for ring, share in rings.items():
                pads.hold(who, f"ring {ring}", share, lambda: control_packet(ring, share))

    def levels() -> list[int]:
        """Three lamps, each with what a third of the stage gives: the wash of its head, and the footlights under it."""
        wash = [part() * stage.open() for part in show.wash]
        feet = [[foot() * part ** 2.2 for part in rgba(rig.GEL[place % 3])[:3]] for place, foot in enumerate(show.feet)]
        thirds = (feet[:3], feet[3:5], feet[5:])
        return [round(255 * min(1, show.master() * (share * wash[part] + 0.6 * sum(foot[part] for foot in under))))
                for share, under in zip((1, 0.8, 1), thirds) for part in range(3)]

    sequence = cycle(range(1, 256))

    @use_frame(time_step=1 / MOST)
    def lamps(frame: Frame):
        to, told = LAMPS or held().get("lamps", {}).get("at"), levels()
        packet = partial(artnet_packet, 1, next(sequence), told)
        lighting.hold(to, 1, told, packet, again=TOLD_AGAIN)

    for wire, starts in ((desk, ("/1", "/2", "/gust", "/palette")), (pads, ("/note", "/control", "/exclusive")),
                         (lighting, ("/universe", "/artnet"))):
        ears.listen("*", lambda said, wire=wire, starts=starts: wire.remember(said) if said.address.startswith(starts) else None)
    consoles = defaultdict(lambda: deque(maxlen=1500))
    ears.listen("/artnet/0", lambda said: consoles[said.by].append((now(), said.arguments)))

    trip = Trip(show, ears, held, desk)
    failing = {name: trial(tick, ears, trials, name, held) for name in FAILS}
    tell = stand_ins({"desk": desk, "pads": pads, "lighting": lighting, "trials": trials})

    holding, gone = deque(maxlen=SPAN * 70), deque(maxlen=8)

    @use_frame
    def play(frame: Frame):
        held.set(tell(frame.time))
        device = held().get("pads", {"lights": {}, "rings": {}, "plugged": True})
        holding.append((frame.time, len(device["lights"]) + len(device["rings"])))
        if not device["plugged"]:
            if gone and gone[-1][1] >= frame.time - 2 * frame.delta:
                gone[-1] = gone[-1][0], frame.time
            else:
                gone.append((frame.time, frame.time))

    @use_frame
    def drawn(frame: Frame):
        """The lanes and every count beside them are of one moment, which the tick is, after the last answer of
        a frame has gone."""
        if int(DRAWN * frame.time) != int(DRAWN * (frame.time - frame.delta)):
            tick.set(frame.time)

    def of(name: str) -> Readable[dict]:
        return computed(lambda: held().get(name, {}))

    def told(function: Callable[[], object]) -> Readable:
        """What is worked out as often as the lanes are drawn."""
        def ask():
            tick()
            return untrack(function)
        return computed(ask)

    def who(by: str) -> str:
        """What the page calls whoever sends from an address, and whether it still does."""
        name = next((name for name, device in held().items() if device.get("at") == by), by or "nobody yet")
        return name if held().get(name, {}).get("on", True) else f"{name}, silent"

    def said_of(name: str) -> str:
        """What is to be said of a console by now."""
        device, last = of(name)(), consoles[of(name)().get("at")]
        if device.get("on") or not last:
            return f"{name[0].upper()}{name[1:]} says its levels." if last else f"{name[0].upper()}{name[1:]} has said nothing yet."
        counted = COUNTED - (now() - last[-1][0])
        return f"{name[0].upper()}{name[1:]} is silent, and what it said last is counted for {max(0, counted):.0f} seconds more."

    def answered(made: Wire, to: str, only: str = "", but: str = "") -> Callable[[], list[tuple[float, float]]]:
        """When a device was answered: of one thing only, or of all but that."""
        return lambda: [(at, 1) for at, whom, what in made.answers if whom == held().get(to, {}).get("at")
                        and (what == only if only else what != but)]

    def told_at_turn() -> list[tuple[float, str]]:
        """How many things a desk was told as it turned a page."""
        return [(at, f"{len({what for when, whom, what in desk.answers if whom == by and at <= when < at + 2 / TOLD})} told")
                for at, _, by in turnings if by == of("desk")().get("at")]

    def heard_on(made: Wire, address: str, place: int = 0, share: Callable[[float], float] | None = None) -> Callable:
        return lambda: [(at, share(number) if share else number) for at, number in made.lanes[address, place]]

    def of_console(name: str, channel: int) -> Callable:
        return lambda: [(at, said[channel]) for at, said in consoles[held().get(name, {}).get("at")]]

    def moved_by(value: Value) -> Readable[str]:
        return told(lambda: who(value.by()))

    shutter = deque(maxlen=SPAN * 70)
    use_frame(lambda frame: shutter.append((frame.time, float(stage.open() and show.strobe() > 0 or not show.strobe()))))

    hero = rig.studio(
        *rig.box_of(stage), *rig.tubes(computed(lambda: of("lamps")().get("levels", [0] * 9))),
        group(*rig.motor_desk(of("desk")), position=(-1.75, 0, 1.18), rotation=(0, 0.06, 0)),
        group(*rig.pad_controller(of("pads"), now), position=(0.12, 0, 1.18)),
        group(*rig.lighting_desk(of("console 2")), position=(1.85, 0, 1.18), rotation=(0, -0.06, 0)),
        camera(rig.EYE, rig.SEEN, fov=rig.FOV), position="absolute", inset=0)

    def percent(value: Callable[[], float]) -> str:
        return f"{100 * value():.0f}"

    def burning(other: Show, seen: rig.Stage) -> str:
        return " ".join(str(place) for place, foot in enumerate(other.feet, 1) if foot() > LIT_AT) or "none"

    def lamp_of(place: int) -> Readable[str]:
        return computed(lambda: " ".join(map(str, of("lamps")().get("levels", [0] * 9)[3 * place:3 * place + 3])))

    over = tagged(hero, [
        (rig.TAGS["wind"], "wind", computed(lambda: signed(100 * stage.wind()))),
        (rig.TAGS["wash"], "wash", computed(lambda: " ".join(percent(part) for part in show.wash))),
        (rig.TAGS["strobe"], "strobe", computed(lambda: f"{remap(show.strobe(), 0, 1, *FLASHES):.1f} a second" if show.strobe() else "open")),
        (rig.TAGS["follow"], "follow", computed(lambda: f"{100 * show.follow():.2f}")),
        (rig.TAGS["footlights"], "footlights", computed(partial(burning, show, stage))),
        *((rig.TAGS[f"lamp {place + 1}"], f"lamp {place + 1} is told", lamp_of(place)) for place in range(3)),
    ])

    def bar(value: Callable[[], float]) -> Element:
        return kit.meter(told(lambda: clamp(value())), bar=INK, width=90, padding_top=5)

    def row_of(name: str, word: str, value: Value, place: int | None = None, reading: Callable[[], str] | None = None) -> tuple:
        wired = WIRED[word] if place is None else WIRED[word][place]
        heard = " ".join(address for source in ((wired,) if isinstance(wired, Source) else wired) for address in source.addresses)
        return name, text(heard, classes="code"), bar(value), told(reading or (lambda: percent(value))), moved_by(value)

    values_now = kit.table([
        row_of("wind", "wind", show.wind, reading=lambda: signed(100 * stage.wind())), row_of("gust", "gust", show.gust),
        *(row_of(f"wash, {name}", "wash", part, place) for place, (name, part) in enumerate(zip(("red", "green", "blue"), show.wash))),
        row_of("strobe", "strobe", show.strobe),
        row_of("footlight 3", "feet", show.feet[2], 2), row_of("footlight 7", "feet", show.feet[6], 6),
        row_of("follow", "follow", show.follow, reading=lambda: f"{100 * show.follow():.2f}"), row_of("master", "master", show.master),
    ], heads=("", "hears", "", "now", "whose it is"), left=(1, 2, 4), grid_template_columns="82px minmax(0px, 1fr) auto 44px 112px")

    def leg(name: str) -> Callable[[], float]:
        return lambda: trip.legs().get(name, 0)

    longest = 0.9
    journey = kit.timeline([
        (0, "hand"), computed(lambda: leg("heard")() / longest), (computed(lambda: leg("near")() / longest), "nine tenths"),
        (computed(lambda: leg("rest")() / longest), "at rest"), computed(lambda: leg("told")() / longest), (1, f"{1000 * longest:.0f} ms"),
    ], at=computed(lambda: leg("motor")() / longest))

    def after(name: str) -> Readable[str]:
        return computed(lambda: f"{1000 * leg(name)():.0f} ms")

    wind = WIRED["wind"][0]
    ways = [
        Way("A state", lambda: state(ears, wind, 0.5, ease=0.3), wind, (0, 3.6),
            "It holds until another is said. On the way it keeps the speed it has, so that a message does not start it anew."),
        Way("An event", lambda: event(ears, GUST, rise=0.15, fall=1.2), GUST, (2.8, 5.2),
            "One message, and nothing has to come for it to end. This one says its own length, 1.6 s. fall=1.2 is for one that says none."),
        Way("A gate", lambda: gate(ears, note(40), rise=0.05, fall=0.35), note(40), (3.9, 5.9),
            "Up while it is held: the finger is in grey. The first was let go after 8 ms, both within one frame, and it rises all the same.",
            ghost=lambda: gate(ears, note(40), rise=0.001, fall=0.001)),
        Way("A level", lambda: level(ears, dimmer(5)), dimmer(5), (10.2, 12.0),
            "Taken as it comes. A rate of flashing that is eased, in grey, goes through every rate between the two.",
            ghost=lambda: state(ears, dimmer(5), 0, ease=0.12)),
        Way("Latched", lambda: latched(ears, note(SPOT)), note(SPOT), (6.6, 8.6),
            "On at one strike, off at the next. The finger, in grey, has long gone.",
            ghost=lambda: gate(ears, note(SPOT), rise=0.01, fall=0.01)),
        Way("Turned", lambda: state(ears, turned(23), 0.8, ease=0.1), turned(23), (0.8, 3.0),
            "It says steps and no place. In red, those past the end: they are not saved up, so the first step back is seen.", between=(0.7, 1.02)),
        Way("In two parts", lambda: state(ears, paired(1), 0.22, ease=0.04), paired(1), (8.88, 9.6),
            "Two messages are one number, so that a spot does not climb stairs. In grey the first alone, in red what stands between the two.",
            ghost=lambda: state(ears, control(1), 0.22, ease=0.001), between=(0.375, 0.425), torn=True),
        Way("One of several", lambda: level(ears, PAGE_2), PAGE_2, (5.6, 11.4),
            "One button of two is on. No message puts out page 1: it goes as page 2 comes.", ghost=lambda: level(ears, PAGE_1),
            named=(("page 1", 5.65, 0.85, "#7d7a72"), ("page 2", 6.65, 0.85, INK), ("page 1", 9.75, 0.85, "#7d7a72"))),
    ]

    def close(*bodies, fov: str = "34deg", height: int = 330) -> Element:
        return rig.studio(*bodies, camera((0, 2.55, 1.18 + 1.5), (0, 0.06, 1.2), fov=fov), height=height)

    def signs(step: float) -> float:
        return 1 if step < 64 else -1

    def aside(name: str) -> Callable[[float], str]:
        return lambda number: name

    fader_1 = "/1/fader1"
    lane_sets = {
        "desk": lanes(tick, [
            Lane(fader_1, heard_on(desk, fader_1), "wind", said="{:.3f}".format),
            Lane(f"{fader_1}/z", heard_on(desk, f"{fader_1}/z"), "touch"),
            Lane("fader 1, desk", answered(desk, "desk", fader_1), "told", drawn="answer"),
            Lane("and the tablet", answered(desk, "tablet", fader_1), "told", drawn="answer"),
            Lane("/1  /2", lambda: [(at, page) for at, page, by in turnings if by == of("desk")().get("at")], "page", drawn="number",
                 noted=told_at_turn),
            Lane("the rest, desk", answered(desk, "desk", but=fader_1), "told", drawn="answer"),
            Lane("/gust", heard_on(desk, "/gust"), "gust", said="{:.2f}".format, drawn="event"),
            Lane("/palette", heard_on(desk, "/palette", 2), said="{:.2f}".format, drawn="event"),
        ], height=29),
        "pads": lanes(tick, [
            *(Lane(f"/note/{number}", heard_on(pads, f"/note/{number}"), f"foot {place + 1}", high=127) for place, number in enumerate(NOTES)),
            Lane(f"/note/{SPOT}", heard_on(pads, f"/note/{SPOT}"), "spot", high=127),
            Lane("/control/16", heard_on(pads, "/control/16", share=signs), "wind", drawn="step", said=aside("steps")),
            Lane("/control/23", heard_on(pads, "/control/23", share=signs), "master", drawn="step", said=aside("steps")),
            Lane("/control/1", heard_on(pads, "/control/1"), "follow", high=127),
            Lane("/control/33", heard_on(pads, "/control/33"), "follow", high=127),
            Lane("/exclusive", heard_on(pads, "/exclusive"), "back", drawn="event", said=aside("")),
            Lane("answered", answered(pads, "pads"), "told", drawn="answer"),
            Lane("it holds", lambda: list(holding), "lights", high=len(NOTES) + 1 + len(values[1]), drawn="level"),
        ], height=20, shaded=lambda: list(gone), shade="unplugged"),
        "lighting": lanes(tick, [
            *(Lane(f"/universe/0/{channel}", heard_on(lighting, f"/universe/0/{channel}"), moves, high=255, drawn="level",
                   under=((of_console("console 1", channel), "#c9c4b8"), (of_console("console 2", channel), "rgb(143 137 123 / 0.75)")))
              for channel, moves in enumerate(("red", "green", "blue", "", "strobe", "", "", ""), 1)),
            Lane("the shutter", lambda: shutter, "strobe", drawn="level", said=lambda is_open: "open" if is_open else "shut"),
            Lane("the lamps", answered(lighting, "lamps"), "told", drawn="answer"),
        ], height=28),
    }

    def door(index: int, heading: str, note: str, made: Wire, opened: Callable, name: str, answer: Callable, seen: Element, caption,
             said: dict[str, Readable], *beside) -> Element:
        """A wire: how it was opened and what it says of itself, all that came on it, and what goes back."""
        feed = made.feed
        return kit.section(heading, kit.columns(
            box(
                kit.listing(kit.source(opened), font_size=11, line_height=1.4),
                kit.output({
                    "listens at": made.port.url, "came": told(feed.received), "could not be read": told(feed.undecodable),
                    "let go of unheard": told(feed.dropped), **said,
                }),
                when(feed.error, lambda: text(feed.error, classes="caption", color=kit.PALETTE.warm)),
                *beside,
                box(text("the last that came", classes="caption"), text(told(lambda: made.raw[:44].hex(" ")), classes="code"), gap=3), gap=16,
            ),
            box(lane_sets[name], kit.listing(kit.source(answer), font_size=10.5, line_height=1.4, marked=("hold", "brought")), gap=16),
            box(
                kit.figure(seen, caption=caption),
                box(text(told(lambda: f"{made.count} went back in all, the last to {who(made.last[1])}"), classes="caption"),
                    text(told(lambda: made.last[0][:44].hex(" ")), classes="code"), gap=3), gap=14,
            ),
            spans=(3, 5, 4),
        ), index=index, note=note)

    def in_100(share: Callable[[], float]) -> Readable[str]:
        return told(lambda: f"{100 * share():.1f} in 100")

    def on_page(page: int, place: int) -> Readable[str]:
        """What the desk was told last of a fader of a page, be it turned to that or not."""
        def said() -> str:
            stands = desk.ever.get((of("desk")().get("at"), f"/{page}/fader{place}"))
            return "" if stands is None else f"{100 * stands:.0f}"
        return told(said)

    pages_now = kit.table([(f"{place}", PAGES[1][place - 1], on_page(1, place), PAGES[2][place - 1], on_page(2, place)) for place in range(1, 9)],
                          heads=("", "page 1", "told last", "page 2", "told last"), left=(1, 3), grid_template_columns="18px 1fr 56px 1fr 56px")

    def holds_most(channel: int) -> tuple:
        """What each console says of a dimmer, and which of them has it."""
        def level_of(name: str) -> Readable[str]:
            return told(lambda: f"{(of_console(name, channel)() or [(0, 0)])[-1][1]:.0f}")
        return level_of("console 1"), level_of("console 2")

    dimmers = kit.table(
        [(name, *holds_most(channel), moved_by(value)) for name, channel, value in
         (("red", 1, show.wash[0]), ("green", 2, show.wash[1]), ("blue", 3, show.wash[2]), ("strobe", 5, show.strobe))],
        heads=("dimmer", "1 says", "2 says", "whose it is"), left=(3,), grid_template_columns="1fr 50px 50px 112px")

    example = bytes((0x90, 36, 104, 0xF8, 38, 120, 36, 0))

    def both(told_to: list[int]) -> str:
        """Three levels as they are sent, and the numbers a screen has for as much light."""
        shown = rgba(rig.light(*(each / 255 for each in told_to)))[:3]
        return "   ".join(" ".join(f"{number:3.0f}" for number in row) for row in (told_to, [255 * part for part in shown]))

    numbers = text(computed(lambda: "\n".join(both(of("lamps")().get("levels", [0] * 9)[place:place + 3]) for place in (0, 3, 6))),
                   classes="code", white_space="pre")

    def leaning(other: Show, seen: rig.Stage) -> str:
        turn = rig.lean(seen)
        return f"{abs(turn):.0f}\N{DEGREE SIGN} to the {'right' if turn > 0 else 'left'}"

    def washing(other: Show, seen: rig.Stage) -> str:
        return " ".join(percent(part) for part in other.wash)

    others = [
        ("The wind by a console", lambda ears: steered(ears, wind=dimmer(4)), "The first silk leans", leaning),
        ("The wash by the desk", lambda ears: steered(ears, wash=PALETTE), "Red, green and blue are", washing),
        ("The wash by three pads", lambda ears: steered(ears, wash=[note(42), note(38), note(39)]), "Red, green and blue are", washing),
        ("The footlights by a chase", lambda ears: steered(ears, feet=CHASE), "The footlights that are lit are", burning),
    ]

    def changed(label: str, call: Callable, words: str, figure: Callable[[Show, rig.Stage], str]) -> Element:
        made = call(ears)
        other = moving(made)
        seen = rig.studio(*rig.box_of(other), camera((0, 2.5, 7.4), (0, 1.38, 0), fov="23deg"), height=196)
        return kit.figure(seen, label=label, code=kit.source(call), caption=told(
            lambda: f"{words} {figure(made, other)}, and above {figure(show, stage)}."))

    controls = "a fader", "an encoder", "a pad", "a dimmer"
    calls = {"fader(1)": fader(1), "turned(23, steps=40)": turned(23, steps=40), "note(41)": note(41), "dimmer(4)": dimmer(4)}
    asked = [
        ("wind", "a state", lambda source: {"wind": source}, lambda other: other.wind, "wind={}"),
        ("gust", "an event", lambda source: {"gust": source}, lambda other: other.gust, "gust={}"),
        ("wash", "a state, quicker", lambda source: {"wash": [source] * 3}, lambda other: other.wash[0], "wash=[{}] * 3"),
        ("strobe", "a level", lambda source: {"strobe": source}, lambda other: other.strobe, "strobe={}"),
        ("footlights", "a gate", lambda source: {"feet": [source] * 8}, lambda other: other.feet[0], "feet=[{}] * 8"),
        ("follow, lit", "latched", lambda source: {"followed": source}, lambda other: other.followed, "followed={}"),
    ]
    crossing = box(
        text(""), *(text(name, classes="label") for name in controls),
        *(part for name, how, words, picked, call in asked for part in (
            box(text(name, classes="label"), text(how, classes="caption"), gap=2),
            *(box(trace(tick, picked(steered(ears, **words(source))), 44), text(call.format(spelled), classes="code"), gap=3)
              for spelled, source in calls.items()))),
        classes="crossing", grid_template_columns="110px repeat(4, minmax(0px, 1fr))")

    taking = box(
        text(""), *(box(text(kind, classes="label"), text(said, classes="caption"), gap=2) for kind, said in takeover.KINDS.items()),
        *takeover.crossing(), classes="crossing", grid_template_columns="150px repeat(4, minmax(0px, 1fr))")

    figures, away = {name: made[0] for name, made in failing.items()}, {name: made[1] for name, made in failing.items()}

    return kit.stage(
        box(hero, *over, classes="room", height=700),
        kit.columns(
            kit.listing(kit.source(steered), font_size=10.5, line_height=1.45, marked=("state", "event", "gate", "level", "latched")),
            values_now,
            box(text("From the hand to the motor", classes="label"), journey,
                kit.output({"heard": after("heard"), "nine tenths of the way": after("near"), "at rest": after("rest"),
                            "the motor is told of that": after("told"), "the motor stands there": after("motor")}),
                text("The last word of a ride on the wind's fader, from when the desk says it sent it. The motor, in red, is told of every step on the way.",
                     classes="caption"), gap=10),
            spans=(4, 5, 3)),
        kit.section("Eight ways to take a message", kit.comparison(*(way(tick, ears, each) for each in ways), columns=4, row_gap=24),
                    index=1, note="A dot for each message, and the line that the value made of them. Each is a piece of what the devices play."),
        kit.section("Two hands on one value", taking, index=2,
                    note="In black the value, dashed where the control stands. An encoder turns the value down. Then a hand comes back to the fader, "
                         "goes up, down and up."),
        door(3, "Answered to everybody but the hand",
             "Open Sound Control. Each desk is told where every value of its page stands until that rests, but not the fader a finger is on.",
             desk, lambda: Wire(DESK, osc), "desk", motors, close(group(*rig.motor_desk(of("desk")), position=(0, 0, 1.18))),
             "A cap stands where its motor says it stands. Framed in red, the one that a finger is on.",
             {"the desk's page": told(lambda: of("desk")().get("page", 1)), "fader 1 from its value, under a finger": in_100(trip.under),
              "a second after it was let go": in_100(trip.after)}, pages_now),
        door(4, "Answered to the device",
             "MIDI. A pad is told its colour by the force of a note and by its channel whether it pulses. What was unplugged is told all of it again.",
             pads, lambda: Wire(PADS, midi), "pads", lights, close(group(*rig.pad_controller(of("pads"), now), position=(0, 0, 1.18))),
             "The lights the pads say they have. Nine are told of, and glow while they wait. A finger is on those that are pressed in.",
             {"told anew, at a cable's pace": f"{(len(NOTES) + 1 + 8) * 30000 / BAUD:.0f} ms",
              "sent while nobody was there": told(lambda: sum(start <= at < until for at, *_ in pads.answers for start, until in gone))},
             box(text("a status is said once, a clock stands anywhere", classes="caption"), text(example.hex(" "), classes="code"),
                 text("\n".join(f"{each.address} {each.arguments[0] if each.arguments else ''}" for each in midi(example)), classes="code"), gap=3),
             text("Nothing on a MIDI wire says that it was cut. The page goes on sending, in grey, until the controller calls again and is told everything.",
                  classes="caption")),
        door(5, "Answered to an address",
             "Art-Net. Two consoles say one universe, and each dimmer is as high as the higher has it. The lamps are told what the stage gives, as light.",
             lighting, lambda: Wire(LIGHTS, artnet), "lighting", lamps,
             close(group(*rig.lighting_desk(of("console 1")), position=(-0.89, 0, 1.18)),
                   group(*rig.lighting_desk(of("console 2")), position=(0.89, 0, 1.18)), fov="46deg", height=250),
             told(lambda: " ".join((said_of("console 1"), said_of("console 2"),
                                    "Its faders have no motors, so a console is told nothing. The rules of section 2 are for such a fader."))),
             {name: told(lambda name=name: "says its levels" if of(name)().get("on") else "silent") for name in ("console 1", "console 2")},
             dimmers, box(text("each lamp, as light and as a screen has it", classes="caption"), numbers, gap=3)),
        kit.section("When the wire fails", kit.columns(
            box(kit.numeral(told(lambda: f"{away['lost']():.1f}"), "s", caption="of six in which the light in the pad was not what the finger did, on a wire "
                            "that loses one message in five and one answer in five."),
                kit.output({FAILS[name][0].split(",")[0]: told(lambda name=name: f"{away[name]():.2f} s") for name in ("sent", "late")}
                           | {"lost, and said again": told(lambda: f"{away['again']():.2f} s")}), gap=16),
            kit.comparison(*(figures[name] for name in FAILS), columns=2, row_gap=20), spans=(3, 9)),
            index=6, note="The same six seconds four times, over four wires of this machine. What is lost is drawn from a seed."),
        kit.section("Any value by any control", crossing, index=7,
                    note="Each control is read for each value, from the same twelve seconds. A step of an encoder has no force, so it strikes nothing "
                         "and holds nothing. A fader latches as it leaves nothing."),
        kit.section("One word changed", kit.comparison(*(changed(*each) for each in others)), index=8,
                    note="The same messages at the same time. The box is not told."),
        title="Three doors that answer back",
        subtitle="An OSC desk, a pad controller and two lighting consoles steer one stage. The desk, the pads and the lamps are told what became of it.",
        footer="A program that the sketch starts plays the devices, and what is drawn of each is what it says it holds. Its pads send their MIDI over UDP. "
               "For a controller of your own: pip install mido python-rtmidi, take \"pads\" out of STAND_INS, and say PADS = \"midi:\" and a part of its name."
               + ("" if find_spec("mido") else " mido is not installed on this machine."),
        stylesheet=[
            kit.STYLESHEET,
            rule(".room", position="relative", flex_shrink=0, overflow="hidden"),
            rule(".crossing", display="grid", gap=(14, 20)),
            rule(".code", font_size=10),
            rule(".over", position="absolute", gap=1),
            rule(".named", font_size=11, font_weight=700, color="#f4f2ed"),
            rule(".said", font_size=11, color="#b5b1a6", font_variant_numeric="tabular-nums"),
        ],
    )


def signed(number: float) -> str:
    return f"{number:+.0f}".replace("-", "\N{MINUS SIGN}")
