"""Five service cards that state who they call and how much they carry, and six drawings that read it off them.

The first row wires the cards: a wire for every call, turned twice on its
way; one pairing stated by hand and bowed as an arc; and a district with
four cards of its own on a ring, which wires itself while a trunk from the
gateway runs to the middle of it. The second draws the load: wires as wide
as what they carry, with the figure beside them, painted by a step and then
by a kind of element, and last a bar under every card. The wires lie behind
the cards, between the places layout gave them. Nothing moves.

EDIT THESE FIRST
  SERVICES: the cards, the tier each stands in, who it calls and the load its calls carry.
  ROW_HEIGHT: how far apart the tiers stand.
  WEIGHT: how wide a wire is for each unit of load.
"""

from itertools import groupby
from math import dist
from typing import NamedTuple

from sigil import arrange, kit, route, sketch
from sigil.elements import PAINT, Element, Kind, box, paint, rule, text

CELL, PICTURE = 328, 300
CARD_WIDTH, CARD_HEIGHT = 84, 34
ROW_HEIGHT = 92
WEIGHT = 0.9


class Service(NamedTuple):
    name: str
    tier: int
    calls: tuple[str, ...]
    load: int


SERVICES = [
    Service("gateway", 0, ("auth", "ledger"), 6),
    Service("auth", 1, ("cache",), 2),
    Service("ledger", 1, ("cache", "store"), 4),
    Service("cache", 2, (), 1),
    Service("store", 2, (), 3),
]
HEAVIEST = max(service.load for service in SERVICES)

PALETTE = kit.PALETTE
STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family="SF Pro Text, system-ui"),
    rule(".title", letter_spacing=-0.4, line_height="37px"),
    rule(".header", gap=7),
    rule(".header.ruled", padding_bottom=13, margin_bottom=12),
    rule(".footer.ruled", padding_top=12),
    rule(".label, .code, .note, .footer, .caption", line_height="13px"),
    rule(".content", gap=26),
    rule(".comparison", gap=18),
    rule(".well", height=PICTURE, position="relative"),
    rule(".map", position="absolute", inset=0),
    rule("card", position="absolute", width=CARD_WIDTH, height=CARD_HEIGHT, background=PALETTE.cell,
         stroke=PALETTE.rule, border_radius=6, font_size=11),
    rule(".district", position="absolute", left=96, top=84, width=212, height=200, stroke=PALETTE.rule,
         border_radius=8),
]


class Card(Kind):
    """A box that states who it calls and the load its calls carry, for whatever holds it to read."""

    name = "card"
    layout = {"display": "flex", "align_items": "center", "justify_content": "center"}
    declares = PAINT | {"calls", "load"}


CARD = Card()


def card_of(service, x, y):
    """The card of a service, its middle at a place."""
    return Element(CARD, text(service.name), key=service.name, calls=service.calls, load=service.load,
                   left=x - CARD_WIDTH / 2, top=y - CARD_HEIGHT / 2)


def tiers():
    """Every card, in the row of its tier, each row spread evenly across the cell."""
    for tier, row in groupby(SERVICES, key=lambda service: service.tier):
        row = list(row)
        for place, service in enumerate(row, 1):
            yield card_of(service, CELL * place / (len(row) + 1), ROW_HEIGHT * (tier + 0.5))


# What the drawings read: the elements in the one they are painted on, where layout put them.

def middles(panel):
    """The middle of each element a panel holds, by its key, from the panel's corner."""
    left, top, *_ = panel.bounds
    return {each.element.key: (x + width / 2 - left, y + height / 2 - top)
            for each in panel.children for x, y, width, height in [each.bounds]}


def calls(panel):
    """For every call a card of the panel states, the load it carries and the middles of the two cards it joins."""
    stands = middles(panel)
    for card in panel.children:
        for name in card.own["calls"]:
            yield card.own["load"], stands[card.element.key], stands[name]


def draw_wire(graphics, line):
    graphics.no_fill()
    graphics.stroke(PALETTE.figure)
    graphics.stroke_weight(1.6)
    graphics.path(line)


def by_calls(graphics, panel):
    for _, (x0, y0), (x1, y1) in calls(panel):
        between = (x0 + x1) / 2
        draw_wire(graphics, route.through([(x0, y0), (between, y0), (between, y1), (x1, y1)], corner_radius=8))


def by_hand(graphics, panel):
    stands = middles(panel)
    draw_wire(graphics, route.wire((*stands["gateway"], 0, 0), (*stands["store"], 0, 0), kind="arc", bend=0.35))


def straight(graphics, panel):
    for _, start, end in calls(panel):
        draw_wire(graphics, route.through([start, end]))


def trunk(graphics, panel):
    stands = middles(panel)
    (x0, y0), (x1, y1) = stands["gateway"], stands["district"]
    draw_wire(graphics, route.through([(x0, y0), (x1, y0), (x1, y1)], corner_radius=8))


def traffic(graphics, panel):
    """A wire for each call as wide as its load, and the load beside the middle of it."""
    for load, (x0, y0), (x1, y1) in calls(panel):
        graphics.stroke(PALETTE.figure)
        graphics.stroke_weight(max(1, load * WEIGHT))
        graphics.line(x0, y0, x1, y1)
        graphics.no_stroke()
        graphics.fill(PALETTE.figure)
        aside = 12 / dist((x0, y0), (x1, y1))
        graphics.text(str(load), (x0 + x1) / 2 + (y1 - y0) * aside, (y0 + y1) / 2 - (x1 - x0) * aside, font_size=10)


def load_bars(graphics, panel):
    """A bar under each card, as long as the card where the load is the heaviest."""
    left, top, *_ = panel.bounds
    graphics.no_stroke()
    graphics.fill(PALETTE.figure)
    for card in panel.children:
        x, y, width, height = card.bounds
        graphics.rect(x - left, y - top + height + 4, width * card.own["load"] / HEAVIEST, 3)


class Traffic(Kind):
    """A panel that draws the traffic of its cards itself, and so again only when something in it changes."""

    name = "traffic"

    def paint(self, graphics, placed):
        traffic(graphics, placed)


def drawn(*cards, by, **declared):
    """A box of cards over a drawing that reads them."""
    return box(*cards, paint=[paint.box, by], **declared)


def district():
    ring = arrange.ring(106, 100, (63.6, 60), 4)
    return drawn((card_of(service, place.x, place.y) for service, place in zip(SERVICES[1:], ring)),
                 by=straight, key="district", classes="district")


WIRED = [
    ("BY THE CALLS", 'for name in card.own["calls"]',
     "One wire per call each card states, routed orthogonally, behind the cards.",
     drawn(tiers(), by=by_calls, classes="map")),
    ("STATED BY HAND", 'wire(gateway, store, kind="arc")',
     "The calls are ignored; one pairing is stated in the drawing and bowed as an arc.",
     drawn(tiers(), by=by_hand, classes="map")),
    ("A CLOSED SCOPE", "through([gateway, turn, district])",
     "The district wires itself; the trunk from outside runs to the middle of the district, and to no card in it.",
     drawn(card_of(SERVICES[0], 62, 37), district(), by=trunk, classes="map")),
]
WEIGHED = [
    ("WEIGHTED WIRES", "paint=[paint.box, traffic]",
     "Each wire as wide as the load its card states, labelled at its midpoint, behind the cards.",
     drawn(tiers(), by=traffic, classes="map")),
    ("THE SAME, KEPT", "Element(Traffic(), cards)",
     "What a kind of element paints is kept, and drawn again only when something in it changes. "
     "The picture is the same.",
     Element(Traffic(), tiers(), classes="map")),
    ("ANOTHER READING", "paint=[paint.box, load_bars]",
     "The same load read as a bar under each card, as long as the card at the heaviest.",
     drawn(tiers(), by=load_bars, classes="map")),
]


def compared(cases):
    return kit.comparison(kit.figure(kit.well(shown), label=label, code=code, caption=caption)
                          for label, code, caption, shown in cases)


@sketch(size=(1100, 1070))
class ServiceMap:
    def setup(self):
        return kit.stage(
            kit.section("01  WIRED BY WHAT THE CARDS STATE", compared(WIRED),
                        note="Read off the cards · stated by hand · closed at a nested panel"),
            kit.section("02  DRAWN BY WHAT THEY CARRY", compared(WEIGHED),
                        note="Weighted wires · the same, kept · the load as a bar"),
            title="Wired by a fact",
            subtitle="Five services state their tier, their calls and their load. "
                     "What places and wires their cards reads them.",
            footer="A drawing is a step in the paint of the element that holds the cards: "
                   "it runs once they are laid out, and finds each where it stands.",
            ruled=True, stylesheet=STYLESHEET,
        )
