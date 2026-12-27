"""Boxes that are too small for what a thing is made with, and what each does about it."""

from collections.abc import Callable
from dataclasses import replace
from functools import partial
from typing import NamedTuple

from outlines import gilt
from outlines.drawn import CARD, INK, RED
from outlines.nine import shared
from outlines.sizes import hung
from outlines.things import At, Balloon, Stamp, Tag, Ticket
from sigil import kit, shapes
from sigil.elements import Element, box, column, row, text

UNIT = 2.5                                      # of the page to a millimetre
HEIGHTS = (40, 28, 20, 14, 9, 6)
LONG = 1.45                                     # how many times as wide as it is high a box is


class Rule(NamedTuple):
    """A thing in a box, what is read of it there, whether it is still what it was, and what it does when it cannot be."""

    name: str
    shape: Callable | None
    read: Callable[[float, float], str]
    holds: Callable[[float, float], bool]
    does: str


def _rules() -> list[Rule]:
    stamp, ticket, tag, balloon = Stamp(), Ticket(), Tag(), Balloon(root=6, corner=5)
    bite = partial(shapes.inset, corner_radius=("min(9px, 45%)",) * 4, corner_shape="notch")

    def side(width: float, height: float) -> float:
        return min(9, 0.45 * height)

    def root(width: float, height: float) -> float:
        (x, y), (to_x, to_y) = replace(balloon, to=(-3, height + 7)).rooted(width, height)
        return abs(x - to_x) + abs(y - to_y)

    def card(width: float, height: float) -> float:
        return max(0, min(tag.stands, width - tag.stands, height / 2) - tag.eyelet / 2)
    return [
        Rule("A radius of 9", partial(shapes.inset, corner_radius=9), lambda width, height: f"{min(9, height / 2):.3g}", lambda width, height: height >= 18,
             "All four shrink by one share until two of them fit a side. It ends as a pill, and never as less."),
        Rule('A notch of "min(9px, 45%)"', bite, lambda width, height: f"{side(width, height):.3g}", lambda width, height: side(width, height) == 9,
             "It takes what it was told or a share of the side, whichever is less. A tenth of every side is left standing."),
        Rule("rounded(notch, 4)", shapes.rounded(bite, 4), lambda width, height: f"{min(4, side(width, height) / 2, (height - 2 * side(width, height)) / 2):.2g}",
             lambda width, height: (height - 2 * side(width, height)) / 2 >= 4, "No corner takes more than half of the edge that it shares with the next."),
        Rule("A gilt frame, corners 12", None, lambda width, height: f"{shared(gilt.CORNER, width, height):.3g}", lambda width, height: height >= 2 * gilt.CORNER,
             "Its corners shrink by one share, and take the rope with them. The picture is what goes last."),
        Rule("Stamp(gauge=14)", stamp, lambda width, height: "{} × {}".format(*stamp.teeth(width, height)), lambda width, height: abs(height / stamp.teeth(width, height)[1] - 20 / 14) < 0.06,
             "There is always a whole tooth, so the pitch is what goes. A side of less than a pin has none."),
        Rule("Ticket(stub=16)", ticket, lambda width, height: f"{width - ticket.tears(width):.3g}", lambda width, height: width - ticket.tears(width) == 16,
             "A stub is never more than half of the card. The bites stay, until they meet."),
        Rule("Tag(eyelet=4.8)", tag, lambda width, height: f"{card(width, height):.2g}", lambda width, height: card(width, height) >= 4,
             "The eyelet stays, since the string does. What goes is the card round it, and with less than 4 it tears out."),
        Rule("Balloon(root=6)", lambda width, height: replace(balloon, to=(-3, height + 7))(width, height), lambda width, height: f"{root(width, height):.2g}", lambda width, height: root(width, height) >= 6,
             "Its corners give way before the root of the tail does. A balloon narrower than the root is all tail."),
    ]


def shrinking() -> Element:
    """Every rule in six boxes, one scale for all of them. Black is as it was asked for, and red is less."""
    def one(rule: Rule) -> Element:
        shown = []
        for height in HEIGHTS:
            width = height * LONG
            size = {"width": width * UNIT, "height": height * UNIT}
            thing = hung(width, height, UNIT) if rule.shape is None else box(**size, background=CARD, border_shape=At(rule.shape, UNIT), stroke=INK, stroke_width=1.25)
            holds = rule.holds(width, height)
            shown.append(column(thing, text(rule.read(width, height), font_size=12, font_weight=700, color=INK if holds else RED, white_space="nowrap"), gap=24 if rule.name.startswith("Balloon") else 8, align_items="center"))
        return kit.figure(kit.well(row(*shown, align_items="flex-end", gap=22), height=160), label=rule.name, caption=rule.does)
    return kit.comparison(*map(one, _rules()), columns=2)
