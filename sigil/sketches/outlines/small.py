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
OFF = 30                                        # a thing no longer is what was asked for when it is off by more than one part in so many


class Rule(NamedTuple):
    """A thing in a box, the one number that it was asked for, what that comes to there, and what it does when it cannot be."""

    name: str
    shape: Callable | None
    asked: float
    read: Callable[[float, float], float]
    does: str


def _rules() -> list[Rule]:
    stamp, ticket, tag, balloon = Stamp(), Ticket(), Tag(), Balloon(root=6, corner=5)
    bite = partial(shapes.inset, corner_radius=("min(9px, 45%)",) * 4, corner_shape="notch")

    def side(width: float, height: float) -> float:
        return min(9, 0.45 * height)

    def pitch(width: float, height: float) -> float:
        return max((side / count for side, count in zip((width, height), stamp.teeth(width, height))), key=lambda each: abs(each - 20 / 14))

    def root(width: float, height: float) -> float:
        (x, y), (to_x, to_y) = replace(balloon, to=(-3, height + 7)).rooted(width, height)
        return abs(x - to_x) + abs(y - to_y)

    def card(width: float, height: float) -> float:
        return max(0, min(tag.stands, width - tag.stands, height / 2) - tag.eyelet / 2)
    return [
        Rule("A radius of 9", partial(shapes.inset, corner_radius=9), 9, lambda width, height: min(9, height / 2),
             "All four shrink by one share until two of them fit a side. It ends as a pill, and never as less."),
        Rule('A notch of "min(9px, 45%)"', bite, 9, side,
             "It takes what it was told or a share of the side, whichever is less. A tenth of every side is left standing."),
        Rule("rounded(notch, 4)", shapes.rounded(bite, 4), 4, lambda width, height: min(4, side(width, height) / 2, (height - 2 * side(width, height)) / 2),
             "No corner takes more than half of the edge that it shares with the next."),
        Rule("A gilt frame, corners 12", None, gilt.CORNER, lambda width, height: shared(gilt.CORNER, width, height),
             "Its corners shrink by one share, and take the rope with them. The picture is what goes last."),
        Rule("Stamp(gauge=14)", stamp, 20 / 14, pitch,
             "There is always a whole tooth, so the pitch is what goes. It is written in mm, and of the two sides it is the one that is further off."),
        Rule("Ticket(stub=16)", ticket, 16, lambda width, height: width - ticket.tears(width),
             "A stub is never more than half of the card. The bites stay, until they meet."),
        Rule("Tag(eyelet=4.8)", tag, tag.stands - tag.eyelet / 2, card,
             "The eyelet stays, since the string does. What goes is the card round it, which is written here."),
        Rule("Balloon(root=6)", lambda width, height: replace(balloon, to=(-3, height + 7))(width, height), 6, root,
             "Its corners give way before the root of the tail does. A balloon narrower than the root is all tail."),
    ]


def shrinking() -> Element:
    """Every rule in six boxes, one scale for all of them, over what its number comes to."""
    def one(rule: Rule) -> Element:
        shown = []
        for height in HEIGHTS:
            width = height * LONG
            size = {"width": width * UNIT, "height": height * UNIT}
            thing = hung(width, height, UNIT) if rule.shape is None else box(**size, background=CARD, border_shape=At(rule.shape, UNIT), stroke=INK, stroke_width=1.25)
            read = rule.read(width, height)
            holds = abs(read - rule.asked) <= rule.asked / OFF
            shown.append(column(thing, text(f"{read:.2f}" if rule.asked < 2 else f"{read:.3g}", font_size=12, font_weight=700, color=INK if holds else RED, white_space="nowrap"), gap=24 if rule.name.startswith("Balloon") else 8, align_items="center"))
        return kit.figure(kit.well(row(*shown, align_items="flex-end", gap=22), height=160), label=rule.name, caption=rule.does)
    return kit.comparison(*map(one, _rules()), columns=2)
