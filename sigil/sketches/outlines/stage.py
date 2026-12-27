"""One sheet of labels on a cutting mat, and everything on it. The lines that divide the sheet move, and nothing else is told to.

Every element here wears its thing as its ``border_shape`` and has the size that the layout gives it. A colour is printed past the cut, so
that a knife that is a little off leaves no white.
"""

from collections.abc import Callable
from math import sin, tau
from typing import NamedTuple

import numpy as np

from outlines.drawn import RED
from outlines.printed import (
    CARD, CRIMSON, GOTHIC, GRID, LIPS, MANILA, MAT, NAVY, PETROL, PRINT, SEAL, SEPIA, SERIF, STICKER, STOCK, UNIT, fragile_print, frame_print, label_print, paper, porter_print,
    seal_print, stamp_print, stub_print, tag_print, ticket_print,
)
from outlines.things import At, Balloon, Plate, Stamp, Tag, Ticket, Torn
from sigil import Graphics, Path, arrange, kit, shapes, use_bounds, use_time
from sigil.elements import Element, Shadow, box, canvas, column, row, text
from sigil.signals import computed

GUTTER, EDGE = 3, 4                             # mm between two things, and from the outermost to the edge of the sheet
WIDE, HIGH = 246, 136                           # mm, the sheet
LEFT, TOP = 5.4, 5.6                            # mm, where it lies on the mat
MAT_HIGH = 722
BLEED = 1.5                                     # mm that a colour is printed past its cut

LYING = [Shadow(1.5, 2, 2, color="#00000080"), Shadow(7, 10, 14, color="#00000073")]        # of what is not in the sheet any more


class Cut(NamedTuple):
    """Something that is cut out of the sheet: where it is seen, and the thing that it wears, in millimetres."""

    at: Callable
    thing: Callable

    def outline(self) -> Path:
        at = self.at()
        return self.thing(at.width / UNIT, at.height / UNIT)


class Sheet:
    """The mat with the sheet on it, and what may be asked of it while it moves."""

    def __init__(self, loop: float, gauge: float, eye: float, stub: float):
        self.time, self.loop = use_time(), loop
        self.stamp, self.ticket = Stamp(gauge), Ticket(stub)
        self.large, self.little = Tag(eye, right=True), Tag(eye, stands=9, cut=7)
        self.cuts: list[Cut] = []
        sheet = self.laid_out()
        self.strung_on = self.cuts[-2:]         # the two tags
        self.element = box(canvas(mat, position="absolute", inset=0), sheet, *self.torn_off(), canvas(self.string, position="absolute", inset=0),
                           height=MAT_HIGH, position="relative", overflow="hidden", background=MAT, flex_shrink=0)
        self.page = use_bounds(self.element)

    # What is on it.

    def swung(self, middle: float, by: float, late: float) -> Callable[[], float]:
        """A length that goes to and fro by so many millimetres."""
        return computed(lambda: (middle + by * sin(tau * (self.time() / self.loop + late))) * UNIT)

    def cut(self, thing, *held, color: str, worn=None, **said) -> Element:
        """A box that wears a thing. A hairline is where the knife went, and past that is its colour again."""
        made = box(*held, **{"position": "relative", "border_shape": At(thing, UNIT) if worn is None else worn, "background": paper(color), "min_width": 0, "min_height": 0,
                             "stroke": MAT, "stroke_width": 1.4, "outline": (BLEED * UNIT, "solid", color), "overflow": "hidden"} | said)
        self.cuts.append(Cut(use_bounds(made), thing))
        return made

    def stamps(self) -> Element:
        """Four that share their holes, on a ground that shows through those. The last has been torn off."""
        def one(torn: bool = False) -> Element:
            return self.cut(self.stamp, *([] if torn else stamp_print()), color=STOCK, stroke=None, outline=None, flex="1 1 0", **{"background": MAT} if torn else {})

        def pins(pen: Graphics):
            across, down = pen.width / 2, pen.height / 2
            pen.no_stroke()
            pen.fill(MAT)
            pen.instances(Path.circle(0, 0, self.stamp.pin / 2 * UNIT), [
                (x * UNIT + column * across, y * UNIT + line * down)
                for column in (0, 1) for line in (0, 1) for x, y in self.stamp.holes(across / UNIT, down / UNIT)])
        return column(canvas(pins, position="absolute", inset=0), row(one(), one(), flex="1 1 0", min_height=0), row(one(), one(torn=True), flex="1 1 0", min_height=0),
                      position="relative", width=self.swung(49, 5, 0.03), height="100%", flex_shrink=0)

    def talk(self) -> Element:
        """A porter, who is held to his proportions, and what he says, which points at his mouth wherever the two of them are. Round them lie a
        strip that takes the width there is and a seal as large as the lesser side of what is left."""
        gap = GUTTER * UNIT
        man = self.cut(shapes.contain(STICKER), *porter_print(), color="#ffffff", outline=None, width=25.4 * UNIT, height="100%", flex_shrink=0)
        his, points = use_bounds(man), computed(lambda: pointed())
        said = self.cut(lambda width, height: points()(width, height), text("Any size, sir.\nThe string is\nthe same.", white_space="pre-line", font_family=SERIF, font_size=18, font_weight=700,
                                                                            line_height=1.12, color=NAVY, text_align="center"),
                        color="#ffffff", outline=None, worn=computed(lambda: At(points(), UNIT)),
                        flex="1 1 0", align_items="center", justify_content="center", padding=(6, 8))
        its = use_bounds(said)

        def pointed() -> Balloon:
            """The balloon whose tip stops before the line that he is cut along: two knives never cross, and both pieces come out whole."""
            left, top, wide, high = STICKER.bounds()
            share = min(his().width / wide, his().height / high)
            x = his().x + (his().width - wide * share) / 2 + (LIPS[0] - left) * share - its().x
            y = his().y + (his().height - high * share) / 2 + (LIPS[1] - top) * share - its().y
            return Balloon((round(x / UNIT - 1, 2), round(y / UNIT, 2)), root=5, corner=6)
        fragile = self.cut(Plate(5, "scoop"), *fragile_print(), color=CRIMSON, height=self.swung(13, 1.2, 0.7), flex_shrink=0)
        seal = self.cut(shapes.inscribed(SEAL), *seal_print(), color=PETROL, outline=None, height=self.swung(26, 1.6, 0.4), flex_shrink=0)
        return column(fragile, row(column(said, seal, gap=gap, flex="1 1 0", min_width=0), man, gap=gap, flex="1 1 0", min_height=0), gap=gap, flex="1 1 0", height="100%", min_width=0)

    def ticket_of(self, number: str, to: str, late: float, torn: bool = False) -> Element:
        words = {"color": CARD, "height": self.swung(29, 2, late), "flex_shrink": 0}
        if not torn:
            return self.cut(self.ticket, ticket_print(self.ticket, number, to), canvas(self.tear, position="absolute", inset=0), **words)
        card = box(ticket_print(self.ticket, number, to, stub=False), overflow="hidden", position="absolute", inset=0, border_shape=At(Torn(self.ticket), UNIT), background=paper(CARD))
        return self.cut(self.ticket, card, **words, background=MAT)

    def tear(self, pen: Graphics) -> None:
        """The cuts of a tear line. They take nothing away, so they are no part of the outline."""
        pen.stroke(MAT)
        pen.stroke_width(1.2)
        pen.lines(np.array(self.ticket.cuts(pen.width / UNIT, pen.height / UNIT)).reshape(-1, 4) * UNIT)

    def laid_out(self) -> Element:
        gap, rest = GUTTER * UNIT, {"flex": "1 1 0", "min_width": 0, "min_height": 0}
        upper = row(self.stamps(), self.cut(Plate(0), *frame_print(), color=STOCK, outline=None, flex="0.98 1 0"), self.talk(), gap=gap, height=self.swung(71, 4, 0.2),
                    flex_shrink=0)
        tickets = [self.ticket_of("2471", "Orme Quay", 0.1), self.ticket_of("2472", "Orme Quay", 0.45, torn=True), self.ticket_of("2473", "Tarn Halt", 0.8)]
        label = self.cut(Plate(9, "bevel"), *label_print(), color=NAVY, flex="1 1 0")
        large = self.cut(self.large, *tag_print("PIECE 1 OF 3", self.large, ("FROM", "TO", "VIA")), color=MANILA, overflow="visible", width=self.swung(88, 9, 0.62), flex_shrink=0)
        little = self.cut(self.little, *tag_print("3 OF 3", self.little, ("TO", "VIA"), small=True), color=MANILA, overflow="visible", flex="1 1 0")
        return row(column(upper, row(label, large, gap=gap, **rest), gap=gap, **rest),
                   column(*tickets, little, gap=gap, width=self.swung(60, 4, 0.33), flex_shrink=0),
                   gap=gap, position="absolute", left=LEFT * UNIT, top=TOP * UNIT, width=WIDE * UNIT, height=HIGH * UNIT, padding=EDGE * UNIT, background=paper(STOCK),
                   box_shadow=[Shadow(2, 3, 4, color="#00000066"), Shadow(8, 12, 26, color="#00000059")], color=SEPIA, font_family=GOTHIC)

    def torn_off(self) -> list[Element]:
        """What has been taken out of the sheet, and lies on it."""
        inks = {"font_family": GOTHIC, "color": PRINT, "box_shadow": LYING, "position": "absolute"}
        return [box(*stamp_print(), left=1228, top=196, width=24.3 * UNIT, height=35.7 * UNIT, border_shape=At(self.stamp, UNIT), background=paper(STOCK), rotate="8deg", **inks),
                box(stub_print("2472", position="absolute", inset=0), left=1252, top=430, width=self.ticket.stub * UNIT, height=29 * UNIT,
                    border_shape=At(Torn(self.ticket, stub=True), UNIT), background=paper(CARD), rotate="-13deg", **inks)]

    def string(self, pen: Graphics) -> None:
        """One string through both eyelets. It comes up out of each, and is knotted between them."""
        ends = []
        for tag, cut in zip((self.large, self.little), self.strung_on):
            at = cut.at()
            x, y = tag.eye(at.width / UNIT, at.height / UNIT)
            ends.append((at.x - self.page().x + x * UNIT, at.y - self.page().y + y * UNIT))
        (x0, y0), (x1, y1) = ends
        x, y = (x0 + x1) / 2 - 6, min(y0, y1) - 62
        ways = [shapes.curve([(x0 - 2, y0 + 3), (x0 + 3, y0 - 8), ((x0 + x) / 2 - 20, (y0 + y) / 2 - 8), (x, y), ((x + x1) / 2 + 22, (y + y1) / 2 - 12), (x1 - 2, y1 - 8), (x1 + 1, y1 + 3)]),
                shapes.curve([(x - 3, y), (x - 18, y - 20), (x - 40, y - 22), (x - 56, y - 40)]), shapes.curve([(x + 2, y), (x + 7, y - 22), (x - 6, y - 44), (x + 2, y - 72)])]
        with pen.layer(shadow=(5, 9, 7, "#0000008c")):
            for way in ways:
                twine(pen, way)
            for turn, across in ((-0.5, -3.5), (0.35, 3.5)):    # the knot, which is two turns of it
                twine(pen, Path.line(x + across - 8 * sin(turn), y - 8, x + across + 8 * sin(turn), y + 8))

    # What is asked of it.

    def teeth(self) -> tuple[int, int]:
        """How many teeth the first stamp has, across and down."""
        at = self.cuts[0].at()
        return self.stamp.teeth(at.width / UNIT, at.height / UNIT)

    def wide(self) -> float:
        return self.cuts[0].at().width / UNIT

    def used(self) -> float:
        """The share of the sheet that is cut out of it."""
        return sum(cut.outline().area() for cut in self.cuts if cut.at().width) / (WIDE * HIGH)

    def rule(self) -> float:
        """How many metres of steel rule stand in the die: the line that each thing is cut out along, and the toothed ones that tickets are
        torn along. An eyelet is punched by a tube, and a stamp by pins."""
        long = 0.0
        for cut in self.cuts:
            if (at := cut.at()).width and cut.thing is not self.stamp:
                long += max(line.length() for line in Path.subpaths(cut.outline()))
                if cut.thing is self.ticket:
                    long += at.height / UNIT - 2 * self.ticket.bite
        return long / 1000

    def waste(self, pen: Graphics) -> None:
        """What is left of the sheet, small and in red."""
        unit = min(pen.width / WIDE, pen.height / HIGH)
        left, top = self.page().x + LEFT * UNIT, self.page().y + TOP * UNIT
        whole = Path.rect(0, 0, WIDE * unit, HIGH * unit)
        for cut in self.cuts:
            if (at := cut.at()).width:
                whole.extend(cut.outline().transformed((unit, 0, 0, unit, (at.x - left) / UNIT * unit, (at.y - top) / UNIT * unit)))
        pen.no_stroke()
        pen.fill(RED)
        pen.fill_rule("evenodd")
        pen.path(whole)


def mat(pen: Graphics) -> None:
    """A line every five millimetres, a stronger one every ten and the strongest every fifty."""
    pen.stroke(GRID)
    for at in range(0, 300, 5):
        pen.stroke_width(1.2 if at % 50 == 0 else 0.7 if at % 10 == 0 else 0.3)
        pen.line(at * UNIT, 0, at * UNIT, pen.height)
        pen.line(0, at * UNIT, pen.width, at * UNIT)


def twine(pen: Graphics, way: Path, width: float = 7.6) -> None:
    """Three strands laid round one another: a cord with a dark edge, and across it a stroke for each turn of a strand."""
    pen.no_fill()
    pen.stroke_linecap("round")
    pen.stroke([("#d9c39a", width - 1.6), ("#6b5230", width)])
    pen.path(way)
    turns = arrange.along(way, spacing=4.6)
    pen.stroke("#8d7147")
    pen.stroke_width(1.3)
    pen.lines([(*place.transform.apply(-2.6, width / 2 - 1.4), *place.transform.apply(2.6, 1.4 - width / 2)) for place in turns])


def account(sheet: Sheet) -> Element:
    """What a sheet comes to as it stands now. The one figure in red is the one that jumps."""
    number = {"minor": True, "font_size": 44}
    return kit.columns(
        kit.numeral(computed(lambda: f"{sheet.teeth()[0]}"), "teeth", font_size=88, caption=computed(
            lambda: f"along the top of a stamp {sheet.wide():.1f} mm wide, {sheet.wide() / sheet.teeth()[0]:.3f} mm from one to the next. The gauge says {20 / sheet.stamp.gauge:.3f}.")),
        kit.numeral(f"{sheet.large.eyelet}", "mm", caption="the eyelet of both tags, whatever they come to. It is as large as the string, and that is one string.", **number),
        kit.numeral(computed(lambda: f"{sheet.used():.1%}"[:-1]), "%", caption="of the sheet is used. What is left of it is the skeleton at the right.", **number),
        kit.numeral(computed(lambda: f"{sheet.rule():.2f}"), "m", caption="of steel rule in the die that cuts it, three toothed ones to tear along among them. Pins and tubes make the holes, and are not counted.", **number),
        canvas(sheet.waste, width="100%", height=132),
        spans=(3, 2, 2, 2, 3))
