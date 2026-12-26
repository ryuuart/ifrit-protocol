"""A sky on the wall that whoever has a phone can colour and blow about: one address hands out the page and hears what it says.

Open the address of the sheet in a phone's browser. The page it is handed
comes out of a folder beside this file, and speaks to the address it came from.
Twenty times a second every page is told the sky, one message to them all, and
draws it. What a hand does comes back as one of two shapes: a palette is state,
and stays until the next; a gust is an event, over as it is heard, and what it
leaves behind is a wind that dies away by itself.

On the sheet the phone is that very page, with the sky drawn from the text it was
told. Its buttons can be pressed here too. For the first six seconds a recording
of a hand plays by the sketch's clock, and then the address opens, so a still
within them opens no port. `python sketches/phone_sky/phone.py` is a phone that is
not there, which presses the buttons of the page by turns.

EDIT THESE FIRST
  PORT, PATH, BIND: where a phone reaches it. BIND = "127.0.0.1" is for this machine alone.
  PAGES: the folder that is handed out. A page that is saved there is what the next reload has.
  RECORDING, RECORDED: what is played first and for how long. RECORDED = 0 opens the address at once.
  DRAWN: what the wall makes of the sky: bands, rain or lamps, or a function of your own. A phone draws by the script of its page.
  BANDS: a row more is a band more, on the wall, in the message and on every phone.
  SPACING, BASE_WIND, GUST_STRETCH: how far apart they stand, what always blows, how hard a gust doubles a piece.
  GUST_STRENGTH, GUST_FALL, DYING: what a gust is that does not say, and the easing by which one dies.
  TELL_EVERY: seconds from one telling to the next.
  OPENING: the colours until somebody sends others, as many as there are to be taken in turn.
  reads: what each kind of message does. Another kind is a line there and a button on the page.
"""

import json
from collections import deque
from collections.abc import Callable
from itertools import zip_longest
from math import sin
from pathlib import Path as File
from typing import Any

from sigil import Frame, Graphics, Path, kit, sketch, use_frame, use_time
from sigil.color import with_alpha
from sigil.elements import Element, box, canvas, row, rule, text
from sigil.events import PointerEvent
from sigil.feed import Feed
from sigil.motion import clamp, tween
from sigil.page import Page
from sigil.signals import computed, signal, when
from phone_sky.door import Door, Said
from phone_sky.phone import buttons

HERE = File(__file__).with_suffix("")
PORT, PATH, BIND = 8848, "/sky", ""
PAGES = HERE / "pages"
RECORDING, RECORDED = HERE / "recording.jsonl", 6

# The wall's own units, in which everything that is told is said.
WIDTH, HEIGHT = 1280, 720
GROUND = (0.04, 0.04, 0.09)
TOP, SPACING = 72, 84
LENGTH, GAP = 260, 70       # of the pieces a band is made of
BANDS = [(50, -16, 15), (32, 22, 10), (62, -10, 19), (38, 17, 12), (54, -24, 17), (28, 12, 8)]  # height, speed, bob
OPENING = [(0.44, 0.60, 0.90, 0.82), (0.54, 0.50, 0.86, 0.82), (0.38, 0.72, 0.84, 0.82)]
ALPHA = 0.82                # of a colour that is given none
BASE_WIND = 24
GUST_STRENGTH, GUST_FALL, GUST_STRETCH, DYING = 140, 1.6, 400, "quad-out"
TELL_EVERY = 1 / 20

OTHERS, UNREAD = "others that are read", "others that are not"
WINDOW, KEPT = 6, 60        # seconds, and how many of each thing that was heard, that the record goes back
PHONE = 375, 433            # as much of a phone's screen as stands level with the wall
SHOWN = 416

SHEET = [
    kit.STYLESHEET,
    rule(".address", font_family=kit.SANS, font_size=17, font_weight=700, letter_spacing=-0.3),
    rule(".swatch", width=12, height=12),
]


# What is made of a sky: any function of a pen and the message.

def bands(pen: Graphics, sky: dict) -> None:
    """Each band a run of rounded pieces. They are one outline, so where a gust runs them together none shows through another."""
    for index, band in enumerate(sky["bands"]):
        pieces, middle = Path(), band["at"] - sky["period"]
        while middle < sky["width"] + sky["length"]:
            pieces.extend(Path.rounded_rect(middle - sky["length"] / 2, band["y"], sky["length"], band["height"], band["height"] / 2))
            middle += sky["period"]
        pen.fill(tint(sky, index))
        pen.path(pieces)


def rain(pen: Graphics, sky: dict) -> None:
    """Each band eight columns of drops, which fall as far as it has gone."""
    count = len(sky["bands"])
    for index, band in enumerate(sky["bands"]):
        pen.fill(tint(sky, index))
        for column in range(8):
            x, y = sky["width"] * (column + (index + 0.5) / count) / 8, (band["at"] + 137 * column) % sky["period"] - sky["period"]
            while y < sky["height"]:
                pen.rect(x, y, band["height"] / 5, sky["length"] / 2, band["height"] / 10)
                y += sky["period"]


def lamps(pen: Graphics, sky: dict) -> None:
    """Each band a lamp, lit while a piece of it goes by the middle of the wall."""
    count, period = len(sky["bands"]), sky["period"]
    for index, band in enumerate(sky["bands"]):
        off = abs((band["at"] - sky["width"] / 2 + period / 2) % period - period / 2)
        pen.fill(with_alpha(tint(sky, index), 0.12 + 0.88 * clamp((sky["length"] / 2 - off) / 60)))
        pen.circle(sky["width"] * (index + 0.5) / count, sky["height"] / 2, 40 + band["height"])


DRAWN = bands


def tint(sky: dict, index: int) -> tuple:
    return tuple(sky["colors"][index % len(sky["colors"])])


def show(pen: Graphics, sky: dict, drawn: Callable[[Graphics, dict], None]) -> None:
    """A sky over all the width there is, in its own units."""
    with pen.state():
        pen.scale(pen.width / sky["width"])
        with pen.layer(clip=Path.rect(0, 0, sky["width"], sky["height"])):
            pen.no_stroke()
            pen.fill(tuple(sky["ground"]))
            pen.rect(0, 0, sky["width"], sky["height"])
            drawn(pen, sky)


# What is heard is what a stranger said, and may hold anything in the place of anything.

def read(said: Said) -> tuple[str, dict]:
    message = json.loads(said.raw)
    if not isinstance(message, dict):
        raise ValueError("what is said has a kind, and this is no object")
    return said.who, message


def number(written: Any, otherwise: float) -> float:
    return written if isinstance(written, int | float) and abs(written) < 1e4 else otherwise


def color(written: Any) -> tuple:
    parts = written[:4] if isinstance(written, list) else ()
    return tuple(clamp(number(part, otherwise)) for part, otherwise in zip_longest(parts, (1, 1, 1, ALPHA)))


def written(sky: dict) -> str:
    """The sky as it is told: a hundredth of a unit is finer than any screen, and of a colour than any eye."""
    exact = json.dumps(sky)
    return json.dumps(json.loads(exact, parse_float=lambda digits: round(float(digits), 2)), separators=(",", ":"))


def latest(rows: tuple, time: float) -> tuple:
    """Of rows that begin with a time, the one that held then."""
    return next((each for each in reversed(rows) if each[0] <= time), rows[0])


def code(*functions: Callable) -> str:
    return "\n\n".join(kit.source(each) for each in functions)


@sketch(size=(1200, 1830), capture_at=4.5)
def phone_sky() -> Element:
    time, drift = use_time(), signal(0.0)
    colors = signal(((0, OPENING),))        # each with the time it was heard
    gusts = signal(((0, 0, 1),))            # and its strength and its seconds
    heard, counts = signal(()), signal({})
    names = [(name, json.loads(says)) for name, says in buttons(PAGES / "index.html")]

    # What a hand does.

    def turn(said: dict):
        sent = said.get("colors")
        if isinstance(sent, list) and sent:
            palette = [color(each) for each in sent[:12]]
            colors.set((*colors(), (time(), palette))[-KEPT:])

    def blow(said: dict):
        strength = number(said.get("strength"), GUST_STRENGTH)
        seconds = max(number(said.get("seconds"), GUST_FALL), 0.1)
        gusts.set((*gusts(), (time(), strength, seconds))[-KEPT:])

    reads = {"Palette": turn, "Gust": blow}

    def hear(who: str, said: dict):
        kind = said.get("kind") if isinstance(said.get("kind"), str) else "no kind"
        does = reads.get(kind)
        button = next((name for name, says in names if says == said), None)
        heard.set((*heard(), (time(), button or kind[:16], who))[-KEPT:])
        name = button or (OTHERS if does else UNREAD)
        counts.set({**counts(), name: counts().get(name, 0) + 1})
        if does:
            does(said)

    # The sky, and the telling of it.

    def gust(at: float) -> float:
        since, strength, seconds = latest(gusts(), at)
        return tween(at, strength, 0, seconds, delay=since, easing=DYING)

    @computed
    def sky() -> dict:
        period = LENGTH + GAP
        return {
            "kind": "Sky", "width": WIDTH, "height": HEIGHT, "ground": GROUND,
            "wind": BASE_WIND + gust(time()), "length": LENGTH * (1 + abs(gust(time())) / GUST_STRETCH), "period": period,
            "colors": colors()[-1][1],
            "bands": [{"y": TOP + SPACING * index + bob * sin(0.7 * time() + index), "height": height,
                       "at": (drift() + speed * time()) % period} for index, (height, speed, bob) in enumerate(BANDS)],
        }

    door, told, tellings = Door(PORT, PATH, PAGES, BIND), signal(written(sky.peek())), deque(maxlen=round(WINDOW / TELL_EVERY))
    phone_has = computed(lambda: json.loads(told()))
    address, trouble, phones = signal(None), signal(None), signal(0)
    recording = deque(json.loads(line) for line in RECORDING.read_text(encoding="utf-8").splitlines())

    @use_frame
    def go(frame: Frame):
        while recording and recording[0]["time"] <= min(frame.time, RECORDED):
            hear("the recording", recording.popleft()["message"])
        drift.set(drift() + (BASE_WIND + gust(frame.time)) * frame.delta)
        address.set(door.address)
        trouble.set(door.error)
        phones.set(door.phones)

    @use_frame(time_step=TELL_EVERY)
    def tell(frame: Frame):
        told.set(written(sky()))
        door.tell(told())
        tellings.append(frame.time)

    def opened() -> Element:
        feed = Feed(door.open, decode=read,
                    on_message=lambda message: hear(*message.data))
        return kit.output({
            "said by phones": feed.received,
            "could not be read": feed.undecodable,
        })

    # The sheet.

    least = min(PAGES.glob("*.html"), key=lambda file: file.stat().st_size)

    def wall(pen: Graphics):
        show(pen, sky(), DRAWN)
        if all(who == "the recording" for _, _, who in heard()):
            pen.no_stroke()
            pen.fill(GROUND)
            pen.rect(0, pen.height - 46, pen.width, 28)
            pen.fill(kit.DARK.ash)
            pen.text_style(kit.SANS, 15)
            pen.text_align("center")
            pen.text(f"Open {address()} in a phone's browser" if address() else
                     trouble() or f"A recording plays. Phones are heard from {RECORDED} seconds on.",
                     pen.width / 2, pen.height - 27)

    page = Page.from_html(PAGES / "index.html", *PHONE)
    keys = [page.bounds(f"button:nth-of-type({place + 1})") for place in range(len(names))]

    def phone(pen: Graphics):
        pen.scale(pen.width / page.width)
        pen.image(page, 0, 0)
        if screen := page.bounds("#sky"):
            with pen.state():
                pen.translate(*screen[:2])
                pen.scale(screen[2] / pen.width)
                show(pen, phone_has(), bands)
        pen.no_fill()
        for (name, _), (x, y, across, down) in zip(names, keys):
            since = next((time() - at for at, each, _ in reversed(heard()) if each == name), 9)
            pen.stroke(with_alpha(kit.DARK.warm, clamp(1.4 - since)))
            pen.stroke_width(3)
            pen.rect(x, y, across, down, 4)

    def press(event: PointerEvent):
        x, y = (each * page.width / hand.bounds[2] for each in hand.to_local(event.x, event.y))
        for (_, says), (left, top, across, down) in zip(names, keys):
            if left <= x < left + across and top <= y < top + down:
                hear("this sheet", says)

    hand = kit.well(phone, height=SHOWN, padding=0, on_click=press)

    def record(pen: Graphics):
        """What was heard, the colours it left, the wind it left, and each telling, over one line of time."""
        left, start = 150, max(0, time() - WINDOW)
        scale = (pen.width - left) / WINDOW

        def across(at: float) -> float:
            return left + scale * (max(at, start) - start)

        def words(said: str, x: float, y: float, ink: Any = kit.PALETTE.ash):
            pen.no_stroke()
            pen.fill(ink)
            pen.text(said, x, y)

        pen.text_style(kit.SANS, 12)
        for said, y in (("Heard", 14), ("Colours, which stay", 54), ("Wind, which dies away", 100), ("Told to every phone", 196)):
            words(said, 0, y, kit.PALETTE.foreground)
        pen.no_stroke()
        for (at, tints), (until, _) in zip(colors(), (*colors()[1:], (time(), None))):
            if until > start:
                for place, each in enumerate(tints):
                    pen.fill(with_alpha(each, 1))
                    pen.rect(across(at), 34 + 30 * place / len(tints), across(until) - across(at), 30 / len(tints))
        times = [start + step * (time() - start) / 400 for step in range(401)]
        winds = [BASE_WIND + gust(at) for at in times]
        low, high = min(0, *winds), max(180, *winds)

        def level(wind: float) -> float:
            return 168 - 80 * (wind - low) / (high - low)

        pen.fill(kit.PALETTE.cell)
        pen.polygon([(across(times[0]), level(0)), *zip(map(across, times), map(level, winds)), (across(times[-1]), level(0))])
        pen.no_fill()
        pen.stroke(kit.PALETTE.figure)
        pen.stroke_width(1.5)
        for one, other in zip(range(400), range(1, 401)):
            pen.line(across(times[one]), level(winds[one]), across(times[other]), level(winds[other]))
        pen.stroke_width(1)
        for at in tellings:
            if at >= start:
                pen.line(across(at), 186, across(at), 198)
        pen.stroke(kit.PALETTE.rule)
        pen.line(left, 208, pen.width, 208)
        for second in range(int(start) + (start > int(start)), int(start) + WINDOW + 1):
            words(f"{second} s", min(across(second), pen.width - 18), 224)
        words(f"always {BASE_WIND}", 0, 116)
        words(f"now {winds[-1]:.0f}", 0, 132)
        words(f"every {1000 * TELL_EVERY:.0f} ms", 0, 212)
        free = pen.width
        for at, name, _ in reversed(heard()):
            if at >= start:
                pen.fill(kit.PALETTE.warm)
                pen.rect(across(at) - 1, 2, 2, 166)
                if across(at) + 60 < free:      # of many at once the last is named
                    words(name, across(at) + 6, 14, kit.PALETTE.warm)
                    free = across(at)

    def says(said: dict) -> Any:
        """The words of a button beside its kind: colours as they are, and anything else as it is written."""
        if isinstance(said.get("colors"), list):
            return row([box(classes="swatch", background=with_alpha(color(each), 1)) for each in said["colors"]], gap=2)
        return ", ".join(f"{name} {value}" for name, value in said.items() if name != "kind")

    def count(name: str) -> Any:
        return computed(lambda: counts().get(name, 0))

    def last(place: int, words: str) -> Any:
        return computed(lambda: words.format(*heard()[-1 - place]) if place < len(heard()) else "\N{NO-BREAK SPACE}")

    def told_of(index: int, name: str) -> Any:
        return computed(lambda: f"{phone_has()['bands'][index][name]:.1f}")

    def drawing(drawn: Callable) -> Element:
        return kit.figure(kit.well(lambda pen: show(pen, phone_has(), drawn), height=113, padding=0), code=drawn.__name__,
                          caption=(drawn.__doc__ or "").split(". ")[0].rstrip(".") + ".")

    return kit.stage(
        kit.columns(
            kit.section("The wall", kit.well(wall, height=SHOWN, padding=0), index=1,
                        note="What the room sees, drawn in every frame."),
            kit.section("A phone", hand, index=2, note="The page, and what it was told."),
            spans=(8, 4),
        ),
        kit.section("What a hand leaves", canvas(record, height=228), index=3,
                    note="A palette stays until the next. A gust is over as it is heard, and its wind dies away by itself."),
        kit.columns(
            kit.section(
                "The address",
                kit.numeral(PORT, font_size=600 // len(str(PORT)), letter_spacing=0, caption="is the port, on this machine's address."),
                text(computed(lambda: address() or "Not open yet"), classes="address"),
                box(kit.output({
                    "listens at": f"{BIND or 'every address'}, {PATH}",
                    "hands out": f"{PAGES.parent.name}/{PAGES.name}",
                    "pages that listen": phones,
                    "trouble": computed(lambda: trouble() or "none"),
                }), when(computed(lambda: time() >= RECORDED), opened,
                         fallback=lambda: kit.output({"said by phones": 0, "could not be read": 0})), gap=5),
                index=4),
            kit.section(
                "What the page can say",
                kit.table([
                    *((name, said["kind"], says(said), count(name)) for name, said in names),
                    *((name, "", "", count(name)) for name in (OTHERS, UNREAD)),
                ], heads=("button", "kind", "", "heard"), left=[1, 2]),
                text("Read from the page. On this sheet its buttons can be pressed too.", classes="caption"),
                kit.table([(last(place, "{1}"), last(place, "{2}"), last(place, "{0:.2f} s")) for place in range(3)],
                          heads=("last heard", "from", "at"), left=[1]),
                index=5),
            kit.section(
                "What every phone is told",
                kit.table([(kit.tag(index + 1, ""), *(told_of(index, name) for name in ("y", "height", "at")))
                           for index in range(len(BANDS))], heads=("band", "y", "height", "at")),
                kit.output({
                    "wind": computed(lambda: f"{phone_has()['wind']:.1f}"),
                    "length of a piece": computed(lambda: f"{phone_has()['length']:.1f}"),
                    "one message": computed(lambda: f"{len(told())} bytes"),
                }),
                text("At is the middle of one piece. The others stand a period apart to both sides of it.", classes="caption"),
                index=6),
        ),
        kit.columns(
            kit.section("One message, any drawing", kit.comparison(drawing(each) for each in (bands, rain, lamps)), index=7,
                        note=f"DRAWN = {DRAWN.__name__}"),
            kit.section("One address, any page", kit.listing(least.read_text(encoding="utf-8")[:500],
                                                              font_size=11, line_height=1.4, white_space="pre-wrap",
                                                              marked=("fetch", "data-says")),
                        text(f"The shortest of the folder, at {PATH.rstrip('/')}/{least.name}. "
                             "A file that is saved there is there to be opened.", classes="caption"),
                        kit.table([("a page is told by", text('new EventSource(".")', classes="code")),
                                   ("and says by", text('fetch(".", {method: "POST", body})', classes="code"))]),
                        index=8),
            spans=(7, 5),
        ),
        kit.columns(
            kit.section("What each kind does", kit.listing(code(turn, blow), font_size=11, line_height=1.4,
                                                           marked=("colors.set", "gusts.set")), index=9),
            kit.section("Heard and told", kit.listing(code(opened, tell), font_size=11, line_height=1.4,
                                                      marked=("Feed", "door.open", "door.tell")), index=10),
        ),
        title="Your phone is the control",
        subtitle="One address hands out a page and hears what is said on it. Nothing is installed.",
        footer=f"A recording of a hand plays for {RECORDED} seconds and then the address opens, so a still before that opens none.",
        stylesheet=SHEET,
    )
