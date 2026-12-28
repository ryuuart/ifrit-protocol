"""Cards of the crew of a show that state who each calls and with how many cues, and six drawings that read it off them.

A drawing is a step in the paint of whatever holds the cards. It runs once they
are laid out and finds each where it stands, with what it states.
"""

from collections.abc import Callable, Iterator, Mapping
from itertools import groupby
from typing import NamedTuple

from sigil import Frame, Graphics, arrange, kit, route, use_frame
from sigil.elements import PAINT, Element, Kind, Placed, box, paint, rule, text
from sigil.signals import computed, signal

from arrangements.pen import CELL, INK, MID, PAPER, WARM, arrow, filled, stroked, tagged, words

WIDE, HIGH = 440, 256
CARD = (104, 32)
WEIGHT = 0.22                                   # units of a wire to a cue


class Hand(NamedTuple):
    """Somebody who runs the show: the tier of the drawing, and how many cues go to whom."""

    name: str
    tier: int
    calls: Mapping[str, int] = {}


CREW = [
    Hand("Deputy", 0, {"Lights": 64, "Sound": 31, "Flies": 18}),
    Hand("Lights", 1, {"Stage": 6}),
    Hand("Sound", 1, {"Front of house": 3}),
    Hand("Flies", 1, {"Stage": 12}),
    Hand("Stage", 2),
    Hand("Front of house", 2),
]


class Card(Kind):
    """A box that states who it calls, for whatever holds it to read."""

    name = "crew"
    layout = {"display": "flex", "align_items": "center", "justify_content": "center"}
    declares = PAINT | {"calls"}


STYLESHEET = [
    rule("crew", position="absolute", background=PAPER, font_weight=600),
    rule(".crews", position="absolute", inset=0, font_size=12),
    rule(".district", position="absolute", left=186, top=34, width=230, height=200, stroke=INK, font_size=11),
    rule(".half", position="relative", width=WIDE / 2, align_self="stretch"),
    rule(".lamp", position="absolute", left=14, top=15, width=10, height=10, border_radius=5),
    rule(".count", position="absolute", left=13, bottom=24, font_size=26, font_weight=700, line_height=1, font_variant_numeric="tabular-nums"),
]


def card(hand: Hand, x: float, y: float, size: tuple[float, float] = CARD) -> Element:
    width, height = size
    return Element(Card(), text(hand.name), key=hand.name, calls=hand.calls, left=x - width / 2, top=y - height / 2, width=width, height=height)


def tiers(wide: float = WIDE, first: float = 32, step: float = 84, size: tuple[float, float] = CARD) -> Iterator[Element]:
    """Every card in the row of its tier, each row spread evenly."""
    for tier, hands in groupby(CREW, key=lambda hand: hand.tier):
        row = [*hands]
        for hand, part in zip(row, arrange.cells(0, first + step * tier, wide, 0, columns=len(row))):
            yield card(hand, *part.center[:2], size)


# What the drawings read.


def standing(panel: Placed) -> dict[str, tuple[float, float, float, float]]:
    """The rectangle of each thing that a panel holds, from the corner of the panel, by its key."""
    return {each.element.key: tuple(each.place[:4]) for each in panel.children}


def calls(panel: Placed) -> Iterator[tuple[int, tuple, tuple]]:
    """For every call that a card of the panel states, its cues and the rectangles of the two it joins."""
    stands = standing(panel)
    for each in panel.children:
        for name, cues in each.own["calls"].items():
            yield cues, stands[each.element.key], stands[name]


def by_calls(pen: Graphics, panel: Placed) -> None:
    """A line for each call: down from its caller, along a level that no other caller of the row has, and into the top of the one that is called.

    ``route.wire`` turns half way between two cards whoever else does, so the callers of a row would all share one level.
    """
    stands = standing(panel)
    into: dict[str, list[str]] = {}
    for each in panel.children:
        for name in each.own["calls"]:
            into.setdefault(name, []).append(each.element.key)
    callers = [each for each in panel.children if each.own["calls"]]
    for _, row in groupby(callers, key=lambda each: each.place[1]):
        # The one that goes the furthest aside has the highest level, and the least is crossed.
        row = sorted(row, key=lambda each: -max(abs(middle(stands[name])[0] - middle(each.place[:4])[0]) for name in each.own["calls"]))
        for level, each in enumerate(row, 1):
            x, bottom = middle(each.place[:4])[0], each.place[1] + each.place[3]
            lines = []
            for name in each.own["calls"]:
                # Two that call one card come in side by side, in the order they stand.
                left, top, width, _ = stands[name]
                sides = sorted(into[name], key=lambda key: stands[key][0])
                end = left + width * (sides.index(each.element.key) + 1) / (len(sides) + 1)
                turn = bottom + (top - bottom) * level / (len(row) + 1)
                lines.append(route.through([(x, bottom), (x, turn), (end, turn), (end, top)], corner_radius=min(8, (top - bottom) / 6)))
            # Where a line of this caller goes over one of another, that one is broken.
            for line in lines:
                stroked(pen, CELL, 6, (max(0.01, line.length() - 10), line.length()))
                pen.path(line)
            for line in lines:
                arrow(pen, line, size=9)


def by_cues(pen: Graphics, panel: Placed) -> None:
    # A straight one runs from middle to middle, under the cards, and its figure stands two thirds of the way, clear of where two cross.
    for cues, caller, called in calls(panel):
        stroked(pen, WARM if cues == most() else INK, max(1, cues * WEIGHT))
        pen.path(route.through([middle(caller), middle(called)]))
    for cues, caller, called in calls(panel):
        between = route.wire(caller, called, kind="straight")
        x, y, _ = between.point_at_length(between.length() * 0.68)
        tagged(pen, cues, x, y, WARM if cues == most() else INK, 11)


def by_hand(pen: Graphics, panel: Placed) -> None:
    stands = standing(panel)
    arrow(pen, route.wire(stands["Deputy"], stands["Front of house"], kind="arc", bend=0.1), WARM, 2, size=11)


def by_bars(pen: Graphics, panel: Placed) -> None:
    """A bar under each card for the cues it gives: as long as the card is the most that anybody gives."""
    busiest = max(sum(hand.calls.values()) for hand in CREW)
    for each in panel.children:
        x, y, width, height = each.place[:4]
        cues = sum(each.own["calls"].values())
        filled(pen, "#cdc7b8")
        pen.rect(x, y + height + 5, width, 4)
        filled(pen, WARM if cues == busiest else INK)
        pen.rect(x, y + height + 5, width * cues / busiest, 4)
        words(pen, cues, x + width, y + height + 22, 11, WARM if cues == busiest else INK, 700, "right")


def straight(pen: Graphics, panel: Placed) -> None:
    for _, caller, called in calls(panel):
        arrow(pen, route.wire(caller, called, kind="straight"), size=9)


def trunk(pen: Graphics, panel: Placed) -> None:
    """One line to the edge of the district. Which of those in it are meant is no business of the drawing outside."""
    stands = standing(panel)
    arrow(pen, route.wire(stands["Deputy"], stands["district"], source_side="right", target_side="left", corner_radius=10), WARM, 3, size=13)


def middle(place: tuple) -> tuple[float, float]:
    x, y, width, height = place
    return x + width / 2, y + height / 2


def most() -> int:
    return max(cues for hand in CREW for cues in hand.calls.values())


def drawn(*cards: object, by: Callable[[Graphics, Placed], None], **declared: object) -> Element:
    """A box of cards over a drawing that reads them."""
    return box(*cards, paint=[paint.box, by], **{"classes": "crews", **declared})


def district() -> Element:
    ring = arrange.ring(115, 98, (66, 66), 4)
    crew = [hand for hand in CREW if hand.name in ("Lights", "Sound", "Flies", "Stage")]
    inside = {hand.name for hand in crew}
    return drawn([card(hand._replace(calls={name: cues for name, cues in hand.calls.items() if name in inside}), place.x, place.y, (74, 28)) for hand, place in zip(crew, ring)],
                 by=straight, key="district", classes="district")


# A drawing that is run for every picture, and one that is kept.


class Net(Kind):
    """A panel that draws the net of its cards itself, and so again only when something in it changes."""

    name = "net"

    def __init__(self, draw: Callable[[Graphics, Placed], None]) -> None:
        self.draw = draw

    def paint(self, graphics: Graphics, placed: Placed) -> None:
        self.draw(graphics, placed)


def kept(time: Callable[[], float]) -> Element:
    drawn_so_far = [0, 0]
    said = signal((0, 0))

    def counting(which: int) -> Callable[[Graphics, Placed], None]:
        def draw(pen: Graphics, panel: Placed) -> None:
            drawn_so_far[which] += 1
            by_calls(pen, panel)

        return draw

    @use_frame
    def read(frame: Frame) -> None:
        said.set(tuple(drawn_so_far))

    half = WIDE / 2
    small = dict(wide=half, first=66, step=62, size=(62, 24))
    lamp = computed(lambda: WARM if time() % 1 < 0.5 else MID)

    def side(which: int, name: str, panel: Element) -> Element:
        return box(
            box(classes="lamp", background=lamp), text(name, classes="caption", position="absolute", left=30, top=14),
            panel, text(computed(lambda: f"{said()[which]:,}"), classes="count", color=WARM if which == 0 else INK),
            text("times painted", classes="caption", position="absolute", left=14, bottom=10), classes="half")

    return kit.well(side(0, "a step in the paint", drawn(tiers(**small), by=counting(0), font_size=8.5)), side(1, "a kind of element", Element(Net(counting(1)), tiers(**small), classes="crews", font_size=8.5)),
                    height=HIGH, flex_direction="row", position="relative", gap=0)


def wells(time: Callable[[], float]) -> list[Element]:
    def well(label: str, code: str, caption: str, shown: Element) -> Element:
        return kit.figure(kit.well(shown, position="relative", height=HIGH), label=label, code=code, caption=caption)

    return [
        kit.comparison(
            well("Wired by what they state", 'for name in card.own["calls"]', "A line for each call. A wire has no lanes, so each caller is given a level of its own, and a line that is crossed is broken.", drawn(tiers(), by=by_calls)),
            well("As wide as it carries", 'stroke_width(card.own["calls"][name] * 0.22)', "The same calls. Of all that the deputy gives, more than half goes to one desk.", drawn(tiers(), by=by_cues)),
            well("Another reading", 'width * sum(card.own["calls"].values()) / most', "The same cards again, by what each of them gives in all.", drawn(tiers(), by=by_bars))),
        kit.comparison(
            well("One pair, stated by hand", 'route.wire(deputy, front, kind="arc", bend=0.1)', "What the cards state is not asked. Clearance is given over the heads of the others.", drawn(tiers(), by=by_hand)),
            well("A district of its own", "route.wire(deputy, district)", "Those in it wire themselves. The line from outside ends at its edge.",
                 drawn(card(CREW[0], 72, 66), district(), by=trunk)),
            kit.figure(kept(time), label="Drawn again, and kept", code="Element(Net(draw), cards)", caption="A lamp blinks beside each. The step runs for every picture, the kind when a thing in it changes.")),
    ]
