"""A stack of covers in both orders: what lies over what, on one toned sheet, and what a wash does where wax was first."""

from collections.abc import Callable
from dataclasses import replace

import numpy as np

from sigil import Graphics, Path, brush, kit, shapes
from sigil.elements import Element, box, image, text

from brushes import paper
from brushes.covers import fitted
from brushes.paper import CREAM, TONED, Sheet
from brushes.pears import EDGE, FORM, ONE, SHADOW, STEPS, UPRIGHT, darkest_below, stalk
from brushes.tools import CHALK, OCHRE, PETROL, SOOT, STICK, VERMILION, darker, drawn, lighter

WIDE, HIGH, FIRST = 150, 118, 108
PEAR, _ = fitted(ONE.outline("pear"), HIGH - 6, HIGH - 6, 4)
LEFT, RIGHT = PEAR.transformed((1, 0, 0, 1, -3, 3)), PEAR.transformed((1, 0, 0, 1, 40, 3))


def rubbed(tool, ink: str) -> Callable:
    def lay(sheet: Sheet, region: Path) -> None:
        sheet.passage("dry", ink).lay(lambda pen: brush.fill(pen, region, tool, color="white", angle="-35deg"))
    return lay


def crayon(sheet: Sheet, region: Path) -> None:
    rubbed(replace(brush.crayon, size=12, flow=0.75), VERMILION)(sheet, region)
    sheet.wax = np.maximum(getattr(sheet, "wax", 0), sheet.share())


def wash(sheet: Sheet, region: Path) -> None:
    """A wash, which runs off wax. A paint has no word for what it cannot wet, so the cover is taken from it here."""
    sheet.passage("wet", PETROL, multiply=True).lay(lambda pen: brush.fill(pen, region, brush.watercolor, color="white", edge=0.8))
    sheet.cover = sheet.cover * (1 - 0.95 * getattr(sheet, "wax", 0))
    sheet.show(np.s_[:, :])


def ink(sheet: Sheet, region: Path) -> None:
    lines = brush.hatch(region, 5, angle="60deg")
    sheet.passage("ink", SOOT, 1).lay(lambda pen: brush.paint(pen, lines, brush.ink, color="white", size=2.6, pressure=(0.4, 1, 0.4)))


COVERS = {
    "Charcoal": rubbed(replace(STICK, size=15, flow=0.35), SOOT), "White chalk": rubbed(replace(STICK, size=15, flow=0.35), CHALK),
    "Crayon": crayon, "Wash": wash, "Ink": ink,
}


def laid(*covers: tuple[Callable, Path], x: float = 0, y: float = 0) -> Sheet:
    sheet = Sheet(WIDE, HIGH, TONED, x=x, y=y)
    for cover, region in covers:
        cover(sheet, region)
    return sheet


def crossing() -> tuple[Element, dict]:
    """The pear at the left is laid first and the one at the right over it, in every pair."""
    both = paper.inside(LEFT, WIDE, HIGH) * paper.inside(RIGHT, WIDE, HIGH) > 0.5
    sides, notes, sheets, told = [], [], [], {}
    for row, (first, under) in enumerate(COVERS.items()):
        sheets.append([])
        sides.append(box(text(first, classes="label"), text("first", classes="caption"), gap=2, height=HIGH, padding=(6, 8, 0, 0)))
        for column, (then, over) in enumerate(COVERS.items()):
            place = dict(x=column * WIDE, y=row * HIGH)
            sheet, other = laid((under, LEFT), (over, RIGHT), **place), laid((over, RIGHT), (under, LEFT), **place)
            told[first, then] = apart = float(np.abs(sheet.pixels - other.pixels)[both].mean())
            sheets[-1].append(sheet)
            notes.append(text("" if first == then else f"{apart:.2f}", classes="caption", text_align="right", height=HIGH, padding=(HIGH - 18, 5, 0, 0),
                              color=kit.PALETTE.warm if apart > 0.2 else kit.PALETTE.foreground))
    heads = [text(name + " over", classes="label", padding=(0, 0, 6, 4)) for name in COVERS]
    return box(
        box(box(), *heads, display="grid", grid_template_columns=f"{FIRST}px repeat({len(COVERS)}, {WIDE}px)"),
        box(box(sides, width=FIRST),
            box(image(paper.uncut(sheets), width=WIDE * len(COVERS), height=HIGH * len(COVERS), position="absolute", left=0, top=0),
                box(notes, display="grid", grid_template_columns=f"repeat({len(COVERS)}, {WIDE}px)"), position="relative"), flex_direction="row")), told


# One pear under five covers, a cover at a time, and the same five from the last to the first.

BROAD, TALL = 145, 158
AT = (62, 138)


def moved(line):
    return line.moved(*AT, 0.76)


SHORT = [part for line in SHADOW for part in line.where(line.at[:, 0] < 96)]     # the shadow as far as the sheet goes


def first_wash(sheet: Sheet) -> None:
    for level in STEPS[:3]:
        region = darkest_below(FORM, level).transformed((0.76, 0, 0, 0.76, *AT))
        sheet.passage("wet", OCHRE, 0.8, multiply=True).lay(lambda pen: brush.fill(pen, region, brush.watercolor, color="white", edge=0.6))
        sheet.cover = sheet.cover * (1 - 0.95 * getattr(sheet, "wax", 0))
        sheet.show(np.s_[:, :])


def waxed(sheet: Sheet) -> None:
    sheet.passage("dry", VERMILION).lay(lambda pen: drawn(pen, [moved(line) for line in FORM], replace(brush.crayon, size=7), lambda light: 0.6 * np.exp(-((light - 0.45) / 0.15) ** 2)))
    sheet.wax = np.maximum(getattr(sheet, "wax", 0), sheet.share())


def darks(sheet: Sheet) -> None:
    sheet.passage("dry", SOOT).lay(lambda pen: drawn(pen, [moved(line) for line in SHORT + FORM], replace(STICK, size=8), lambda light: darker(light, 0.42)))


def lights(sheet: Sheet) -> None:
    sheet.passage("dry", CHALK).lay(lambda pen: drawn(pen, [moved(line) for line in FORM], replace(STICK, size=8), lighter))


def lines(sheet: Sheet) -> None:
    def draw(pen: Graphics):
        drawn(pen, [moved(line) for line in UPRIGHT[::4]], replace(brush.ink, size=2.2), lambda light: np.clip((0.3 - light) / 0.3, 0, 1))
        for line, press in ((stalk(), 0.8), (EDGE, 0.35)):
            brush.paint(pen, moved(line).path(), brush.ink, color="white", size=3, pressure=press)
    sheet.passage("ink", SOOT, 1).lay(draw)


STACK = {"Wash": first_wash, "Wax": waxed, "Charcoal": darks, "Chalk": lights, "Ink": lines}


def taken_apart() -> Element:
    sheet, back = (Sheet(BROAD, TALL, TONED) for _ in range(2))
    states = []
    for cover in STACK.values():
        cover(sheet)
        states.append(sheet.copy())
    for cover in reversed(STACK.values()):
        cover(back)
    states.append(back)
    names = ["Wash", *(f"+ {name}" for name in list(STACK)[1:]), "Last to first"]
    apart = float((np.abs(sheet.pixels - back.pixels).max(-1) > 0.1).mean())
    return box(*(box(box([text(name, classes="label", width=BROAD) for name in names[row:row + 3]], flex_direction="row"),
                     image(paper.uncut([states[row:row + 3]]), width=3 * BROAD, height=TALL), gap=6) for row in (0, 3)),
               text(f"One pear under five covers, a cover at a time, and the same five from the last to the first: {apart:.0%} of the sheet is another colour.", classes="caption"), gap=10)


def resisted() -> Element:
    """A pear in white wax on white paper, which nobody sees until a wash has gone over it."""
    sheet = Sheet(436, 124, CREAM)
    pears = [[line.moved(x, 112, 0.62) for line in FORM[::2] + [EDGE, stalk()]] for x in (76, 200, 324)]
    for pear in pears:
        sheet.passage("dry", "#faf6ea").lay(lambda pen: [brush.paint(pen, line.path(), brush.crayon, color="white", size=4, pressure=0.7) for line in pear])
        sheet.wax = np.maximum(getattr(sheet, "wax", 0), sheet.share())
    pool = shapes.blob(3, lobes=5, amplitude=0.06, radius=1).transformed((150, 0, 0, 56, 290, 62))
    sheet.passage("wet", PETROL, multiply=True).lay(lambda pen: brush.fill(pen, pool, brush.watercolor, color="white", edge=1))
    sheet.cover = sheet.cover * (1 - 0.95 * sheet.wax)
    sheet.show(np.s_[:, :])
    return kit.figure(image(sheet.image(), width="100%", height=124), label="Three pears in white wax", code="sheet.cover = sheet.cover * (1 - wax)",
                      caption="Two of them have had a wash over them.")


def part(_) -> Element:
    table, told = crossing()
    most = max(told, key=told.get)
    least = min((pair for pair in told if pair[0] != pair[1]), key=told.get)
    return kit.columns(
        table,
        box(taken_apart(), text(f"The number is how far a pair is from the same pair laid the other way about, from 0 to 1, where the two pears cross. {most[0]} and {most[1].lower()} mind most, "
                                f"{least[0].lower()} and {least[1].lower()} least.", classes="caption"), resisted(), gap=16), spans=(8, 4))
