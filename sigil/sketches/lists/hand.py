"""A row that is dragged up its list and into another, in three ways, and the row that lies under a pointer that rests."""

from collections.abc import Callable
from functools import cache
from typing import NamedTuple

from sigil import Frame, Graphics, kit, use_frame
from sigil.elements import Element, box, canvas, row, rule, text
from sigil.events import PointerEvent
from sigil.motion import lerp, smoothstep
from sigil.signals import Readable, computed, each, signal
from sigil.testing import mount

from lists.drawing import ASH, INK, PAPER, RULE, WARM, dot, filled, ring, stroked, through, words
from lists.race import ENTRIES

HEIGHT, LANE, CARD = 22, 138, 126                 # of a row, from one list to the other, and how wide a card is
RUNNING, WATCHED = ["64", "91", "46", "33"], ["12", "7"]
HELD = "46"
SHEET = [
    rule(".held_row", position="absolute", left=0, top=0, width=CARD, height=HEIGHT - 3, padding=(0, 6), gap=0, align_items="center", font_size=11, background=PAPER,
         font_variant_numeric="tabular-nums", border=(1, "solid", RULE),
         transition="translate 200ms ease-out, opacity 250ms", starting_style=dict(opacity=0), ending_style=dict(opacity=0)),
    rule(".held_row.held", transition="opacity 250ms", z_index=2, border_color=WARM, color=WARM),
]

Lists = tuple[signal, signal]


def put(lists: Lists, name: str, x: float, y: float) -> None:
    """Has a name stand in the list and at the place that a point is over."""
    to = lists[1 if x > LANE else 0]
    others = [[other for other in names() if other != name] for names in lists]
    place = min(max(int(y // HEIGHT), 0), len(others[to is lists[1]]))
    others[to is lists[1]].insert(place, name)
    for names, now in zip(lists, others):
        if names() != now:
            names.set(now)


class Card(NamedTuple):
    """One row that may be held: what it has of its own is how long it has been there, and the hand on it."""

    thing: Element
    seconds: signal
    held: signal                                # where it is held, and None where it is not


def card(name: str, lists: Lists, heard: list[str]) -> Card:
    seconds, held = signal(0.0), signal(None)

    def place() -> tuple[float, float]:
        for lane, names in enumerate(lists):
            if name in names():
                return LANE * lane, HEIGHT * names().index(name)
        return 0.0, 0.0

    stands = computed(place)

    @use_frame
    def live(frame: Frame) -> None:
        seconds.set(seconds() + frame.delta)

    def down(event: PointerEvent) -> None:
        event.set_pointer_capture()
        held.set(stands.peek())
        heard.append("down")

    def drag(event: PointerEvent) -> None:
        if event.has_pointer_capture() and held() is not None:
            heard.append("move")
            held.set((held()[0] + event.movement_x, held()[1] + event.movement_y))
            put(lists, name, held()[0] + CARD / 2, held()[1] + HEIGHT / 2)

    def let_go() -> None:
        heard.append("up")
        held.set(None)

    shown = computed(lambda: held() or stands())
    thing = row(text(name, width=20, font_weight=700), text(ENTRIES[name].name), text(computed(lambda: f"{seconds():.0f} s"), margin_left="auto"),
                classes=["held_row", {"held": computed(lambda: held() is not None)}],
                translate_x=computed(lambda: shown()[0]), translate_y=computed(lambda: shown()[1]), on_pointer_down=down, on_pointer_move=drag, on_pointer_up=let_go)
    return Card(thing, seconds, held)


def the_name(lists: Lists, make: Callable[[str], Card]) -> Element:
    """A list has names, and makes a row for one that comes to it."""
    return box(*(each(names, lambda name: make(name).thing) for names in lists), position="absolute", inset=0)


def the_thing(lists: Lists, make: Callable[[str], Card]) -> Element:
    """The body has made one thing for each name, and the lists show it."""
    things = {name: make(name).thing for name in (*RUNNING, *WATCHED)}
    return box(*(each(names, things.__getitem__) for names in lists), position="absolute", inset=0)


def one_list(lists: Lists, make: Callable[[str], Card]) -> Element:
    """There is one list of all of them, and which column a row is in is a value."""
    return box(each([*RUNNING, *WATCHED], lambda name: make(name).thing), position="absolute", inset=0)


class Way(NamedTuple):
    said: str
    code: str
    component: Callable[[Lists, Callable[[str], Card]], Element]


WAYS = [
    Way("The name goes over", "each(running, car), each(watched, car)", the_name),
    Way("The thing goes over", "each(running, things.get), each(watched, things.get)", the_thing),
    Way("Only a value goes over", "each(everyone, car), column[name]", one_list),
]

#: Where the pointer is in each picture from when it is pressed: up its list, across, and let go.
PATH = [(50, 54), (50, 48), (50, 40), (51, 30), (54, 20), (62, 14), (74, 12), (88, 12), (104, 13), (120, 15), (138, 18), (154, 21), (168, 25), (178, 29), (184, 32), (186, 33)]
STAYS = 8                                       # pictures after it is let go


class Drag(NamedTuple):
    made: int                                   # the rows that 46 has had
    seconds: float                              # what the one at the end has counted
    heard: list[str]
    shown: list[list[tuple[int, float, float, float]]]      # in each picture: which row, where it is, and how plainly it is seen
    lists: tuple[list[str], list[str]]


@cache
def dragged(way: int) -> Drag:
    lists = signal(RUNNING), signal(WATCHED)
    heard: list[str] = []
    cards: list[Card] = []

    def make(name: str) -> Card:
        made = card(name, lists, heard if name == HELD else [])
        if name == HELD:
            cards.append(made)
        return made

    shown = []
    with mount(lambda: box(WAYS[way].component(lists, make), stylesheet=SHEET), size=(2 * LANE, 6 * HEIGHT), fps=15, target="cpu") as page:
        page.advance(20)
        page.pointer(*PATH[0])
        page.advance()
        for picture in range(len(PATH) + STAYS):
            page.pointer(*PATH[min(picture, len(PATH) - 1)], picture < len(PATH))
            page.advance()
            shown.append([(number, made.thing.bounds.x, made.thing.bounds.y, float(made.thing.computed_style.opacity)) for number, made in enumerate(cards, 1) if made.thing.parent])
        return Drag(len(cards), cards[-1].seconds.peek(), heard, shown, (lists[0].peek(), lists[1].peek()))


def ghosts(way: int) -> Element:
    """Where the dragged row was taken up, the way of the pointer, and what the lists came to."""
    found = dragged(way)

    def draw(pen: Graphics) -> None:
        off = 16
        for lane, said in enumerate(("Running", "To watch")):
            words(pen, said, LANE * lane, 9, 10.5, ASH)
            for place in range(5):
                stroked(pen, RULE, 1)
                pen.line(LANE * lane, off + HEIGHT * place - 1.5, LANE * lane + CARD, off + HEIGHT * place - 1.5)
            for place, name in enumerate(found.lists[lane]):
                if name != HELD:
                    words(pen, f"{name}  {ENTRIES[name].name}", LANE * lane + 4, off + HEIGHT * place + 13.5, 11, INK)
        _, x, y, _ = found.shown[0][0]
        stroked(pen, ASH, 1, (3, 2))
        pen.rect(x + 0.5, y + off + 0.5, CARD - 1, HEIGHT - 5)
        number, x, y, plain = found.shown[-1][-1]
        filled(pen, WARM if number > 1 else INK)
        pen.rect(x, y + off, CARD, HEIGHT - 4)
        words(pen, f"{HELD}  {ENTRIES[HELD].name}", x + 4, y + off + 13.5, 11, PAPER, 700)
        stroked(pen, WARM, 1.2)
        through(pen, [(x, y + off) for x, y in PATH])
        dot(pen, PATH[0][0], PATH[0][1] + off, WARM, 2.5)
        moves = found.heard.count("move")
        if "up" not in found.heard:
            ring(pen, PATH[min(moves, len(PATH) - 1)][0], PATH[min(moves, len(PATH) - 1)][1] + off, WARM, 3.5)

    return canvas(draw, height=16 + 5 * HEIGHT)


def three_ways(time: Readable[float]) -> list[Element]:
    figures, rows = [kit.figure(live(time), label="Drag any of them", caption="The third way at work, by a hand of its own until there is another.")], []
    for way, how in enumerate(WAYS):
        found = dragged(way)
        moves = len(PATH) - 1
        figures.append(kit.figure(ghosts(way), label=how.said, code=how.code))
        # Whether it was put in anew is read off how plainly it was seen as it came to the other list.
        plain = min(row[3] for rows_ in found.shown for row in rows_[-1:])
        rows.append((how.said, "same" if found.made == 1 else "new", f"{found.seconds:.1f} s", f"{found.heard.count('move')} of {moves}", "heard" if "up" in found.heard else "not heard", "yes" if plain < 0.9 else "no"))
    counted = kit.table(rows, heads=("46 is dragged over", "its row", "it has counted", "moves it hears", "letting go", "fades in again"))
    resting = kit.figure(rests(), label="A pointer that rests, and rows that go by under it", code=".car:hover", caption=hovers())
    return [kit.comparison(*figures), kit.columns(counted, resting, spans=(7, 5))]


# A pointer that rests, and rows that go by beneath it.

PASSES, RATE, PICTURES, REST = {3: [*"acbde"], 14: [*"adcbe"], 25: [*"cadbe"]}, 15, 36, (40, 47)


@cache
def under() -> list[tuple[dict[str, float], set[str]]]:
    """Where each row was in every picture, and which had ``:hover`` in it."""
    order, things, film = signal([*"abcde"]), {}, []

    def one(name: str, place: Readable[int]) -> Element:
        things[name] = box(classes="under", key=name, translate_y=computed(lambda: 20 * place()))
        return things[name]

    sheet = [rule(".under", position="absolute", left=0, top=0, width=80, height=17, transition="translate 300ms linear"), rule(".under:hover", background=WARM)]
    with mount(lambda: box(each(order, one), stylesheet=sheet), size=(90, 110), fps=RATE, target="cpu") as page:
        page.pointer(*REST)
        page.advance(8)
        for picture in range(PICTURES):
            if picture in PASSES:
                order.set(PASSES[picture])
            page.advance()
            film.append(({name: thing.bounds.y for name, thing in things.items()}, {thing.key for thing in page.find_all(selector=".under:hover")}))
    return film


def rests() -> Element:
    film = under()

    def draw(pen: Graphics) -> None:
        wide = pen.width / len(film)
        for picture, (tops, lit) in enumerate(film):
            for name, top in sorted(tops.items(), key=lambda pair: pair[0] in lit):
                filled(pen, WARM if name in lit else "#dedacf")
                pen.rect(wide * picture, top, wide - 1.5, 17)
            count = len(lit)
            if count != 1:
                words(pen, "none" if count == 0 else str(count), wide * (picture + 0.5), 112, 9, WARM, 600, "center")
        stroked(pen, INK, 1)
        pen.line(0, REST[1], pen.width, REST[1])

    return canvas(draw, height=116)


def hovers() -> str:
    counts = [len(lit) for _, lit in under()]
    return f"In {len(counts)} pictures one row is lit in {counts.count(1)}, two in {counts.count(2)} and none in {counts.count(0)}."


# The same by a hand of the sheet's own, and by the reader's.

ROUTE = [(0.0, (50, 54)), (0.8, (50, 54)), (1.6, (56, 12)), (2.6, (186, 33)), (4.2, (186, 33)), (5.0, (180, 54)), (5.9, (50, 54)), (8.0, (50, 54))]
HOLDS, PERIOD = ((0.6, 3.2), (4.0, 6.2)), 8.0   # from when until when that hand holds the row, and the seconds of a round


def live(time: Readable[float]) -> Element:
    """The third way at work. A hand of its own goes to and fro until a reader takes hold of a row."""
    lists = signal(RUNNING), signal(WATCHED)
    cards: dict[str, Card] = {}
    heard: list[str] = []
    came = time.peek()

    def make(name: str) -> Card:
        cards[name] = card(name, lists, heard)
        return cards[name]

    def hand(seconds: float) -> tuple[float, float]:
        into = (seconds - came) % PERIOD
        for (start, one), (stop, other) in zip(ROUTE, ROUTE[1:]):
            if into < stop:
                share = smoothstep(start, stop, into)
                return lerp(one[0], other[0], share), lerp(one[1], other[1], share)
        return ROUTE[-1][1]

    @use_frame
    def go(frame: Frame) -> None:
        if heard:                               # somebody is there
            return
        x, y = hand(frame.time)
        holds = any(start <= (frame.time - came) % PERIOD < stop for start, stop in HOLDS)
        cards[HELD].held.set((x - 50, y - 11) if holds else None)
        if holds:
            put(lists, HELD, x - 50 + CARD / 2, y)

    def pointer(pen: Graphics) -> None:
        if not heard:
            x, y = hand(time())
            filled(pen, WARM)
            pen.polygon([(x, y), (x + 10, y + 9), (x + 4.5, y + 9.5), (x + 1.5, y + 14)])

    heads = [text(said, position="absolute", left=LANE * lane, top=0, font_size=10.5, color=ASH) for lane, said in enumerate(("Running", "To watch"))]
    return box(*heads, box(one_list(lists, make), canvas(pointer, position="absolute", inset=0, pointer_events="none"), position="absolute", left=0, right=0, top=16, bottom=0),
               position="relative", height=16 + 5 * HEIGHT)
