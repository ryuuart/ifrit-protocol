"""How a letter is made: three letters of the face on the squares of their own units, and one of a face that is nothing but bars.

The plate is after those the engravers of the Romain du Roi cut in Paris from 1695 on, each letter on numbered squares.
"""

from functools import cache
from math import dist
from statistics import median
from string import ascii_uppercase, digits
from typing import NamedTuple

from sigil import Graphics, Path, kit, motion
from sigil.elements import Element, box, canvas, row, text
from sigil.plot import dimension, label, path, plot
from sigil.signals import Readable, computed
from sigil.text import layout

from .faces import FLEX, FLEX_FILE, MACHINE, at
from .pen import ASH, INK, PAPER, RED, ROSE, RULE, filled, measured, stroked, words

WORD = "Rag"
UNITS = FLEX_FILE.units
SQUARE = UNITS // 16
HEIGHTS = {"capitals": 1456, "small letters": 1052, "the line": 0, "tails": -416}
TOP, FOOT = SQUARE * 13, -SQUARE * 4


class Glyph(NamedTuple):
    """One letter in the units of its file, about its own place on the line, y down."""

    letter: str
    outline: Path
    advance: float

    @property
    def left(self) -> float:
        return self.outline.bounds()[0]

    @property
    def right(self) -> float:
        left, _, wide, _ = self.outline.bounds()
        return self.advance - left - wide


@cache
def glyph(letter: str, **axes: float) -> Glyph:
    # Set as large as the file has units to the em, a unit of the page is a unit of the letter.
    line = layout(letter, font_family=FLEX, font_size=UNITS, **at(**{"opsz": 14, **axes}))
    return Glyph(letter, line.outline(line.glyphs[0]), line.glyphs[0].advance)


def plate() -> Element:
    """The letters with their points, and the room of each: where its ink starts and ends in the way it takes along the line."""
    letters = [glyph(each) for each in WORD]
    whole = sum(each.advance for each in letters)
    wide, side, foot = 900, 88, 82
    unit = (wide - side - 26) / whole
    high = (TOP - FOOT) * unit

    def draw(pen: Graphics) -> None:
        def down(units: float) -> float:
            return 26 + (TOP - units) * unit

        def across(units: float) -> float:
            return side + units * unit

        begin = 0.0
        for each in letters:
            filled(pen, ROSE)
            pen.rect(across(begin), 26, each.left * unit, high)
            pen.rect(across(begin + each.advance - each.right), 26, each.right * unit, high)
            begin += each.advance
        for place in range(int(whole / SQUARE) + 1):
            stroked(pen, RULE if place % 4 else ASH, 0.6)
            pen.line(across(place * SQUARE), 26, across(place * SQUARE), 26 + high)
            if place % 2 == 0:
                words(pen, place, across(place * SQUARE), 18, 9.5, ASH, align="center")
        for place in range(FOOT // SQUARE, TOP // SQUARE + 1):
            stroked(pen, RULE if place % 4 else ASH, 0.6)
            pen.line(across(0), down(place * SQUARE), wide - 26, down(place * SQUARE))
            if place % 2 == 0:
                words(pen, str(place).replace("-", "\u2212"), wide - 18, down(place * SQUARE) + 3.5, 9.5, ASH)
        begin = 0.0
        for each in letters:
            placed = each.outline.transformed((unit, 0, 0, unit, across(begin), down(0)))
            with pen.layer(clip=placed):
                stroked(pen, INK, 0.7)
                for step in range(int(high / 3)):
                    pen.line(across(begin), 26 + step * 3, across(begin + each.advance), 26 + step * 3)
            points(pen, placed)
            begin += each.advance
        for name, height in HEIGHTS.items():
            stroked(pen, RED if name == "the line" else INK, 1)
            pen.line(across(0) - 6, down(height), wide - 26, down(height))
            words(pen, name, across(0) - 10, down(height) - 1, 10.5, INK, 600, "right")
            words(pen, str(height).replace("-", "\u2212"), across(0) - 10, down(height) + 11, 10, ASH, align="right")
        begin, under = 0.0, 26 + high
        for each in letters:
            start, end = across(begin), across(begin + each.advance)
            stroked(pen, INK, 1.2)
            for edge in (start, end):
                pen.line(edge, 26, edge, under + 58)
            measured(pen, start, end, under + 46, INK)
            words(pen, f"{each.advance:.0f}, the whole room of {each.letter}", (start + end) / 2, under + 62, 11, INK, 600, "center")
            for x0, x1, said, align in ((begin, begin + each.left, each.left, "left"), (begin + each.advance - each.right, begin + each.advance, each.right, "right")):
                measured(pen, across(x0), across(x1), under + 12, RED, 3)
                words(pen, f"{said:.0f}", across(x0) + 5 if align == "left" else across(x1) - 5, under + 28, 10.5, RED, 600, align)
            words(pen, f"{each.advance - each.left - each.right:.0f} of ink", (start + end) / 2, under + 28, 10.5, INK, 400, "center")
            begin += each.advance

    return canvas(draw, width=wide, height=26 + high + foot)


def points(pen: Graphics, placed: Path) -> None:
    """An outline with the points it is stated by: a square where it goes through one, a ring where one only draws it out."""
    stroked(pen, INK, 1.4)
    pen.path(placed)
    here = (0.0, 0.0)
    on, off = [], []
    for command, *rest in placed.segments():
        if not rest or not rest[0]:
            continue
        ends = rest[0]
        if command == "Q":
            handle, there = ends[:2], ends[2:]
            stroked(pen, RED, 0.7)
            pen.line(*here, *handle)
            pen.line(*handle, *there)
            off.append(handle)
        else:
            there = ends[-2:]
        on.append(there)
        here = there
    for x, y in on:
        filled(pen, INK)
        pen.rect(x - 2.1, y - 2.1, 4.2, 4.2)
    pen.fill(PAPER)
    pen.stroke(RED)
    pen.stroke_width(1.1)
    for x, y in off:
        pen.circle(x, y, 2.1)


# -- The other extreme: a letter as bars -------------------------------

SPELT = "SIGNAL 42"
CHARACTERS = ascii_uppercase + digits + "/-.:>?_"
EACH, HOLD = 0.14, 2.4


class Bar(NamedTuple):
    """One of the straight bars a letter is made of, by its corners: the first two are one end of it."""

    corners: list[tuple[float, float]]

    @property
    def thickness(self) -> float:
        return dist(*self.corners[:2])

    @property
    def length(self) -> float:
        return dist(*self.corners[1:3])

    @property
    def middle(self) -> tuple[float, float]:
        return sum(x for x, _ in self.corners) / 4, sum(y for _, y in self.corners) / 4

    def laid(self, share: float) -> "Bar":
        """The bar as far as it has come from its first end."""
        a, b, c, d = self.corners
        return Bar([a, b, motion.lerp(b, c, share), motion.lerp(a, d, share)])


class Barred(NamedTuple):
    character: str
    width: float
    bars: list[Bar]


def barred(character: str) -> Barred:
    """A character of the face of bars, in the units it is drawn in: a thousand of them are the size of the type."""
    line = layout(character, font_family=MACHINE, font_size=1000)
    bars = []
    for outline in line.outline(line.glyphs[0]).subpaths():
        a, b, c, d = outline.points()[:4]
        bars.append(Bar([a, b, c, d] if dist(a, b) < dist(b, c) else [b, c, d, a]))
    return Barred(character, line.width, bars)


BARRED = {character: barred(character) for character in CHARACTERS}
SQUARES = [Path.line(x, -650, x, 50) for x in range(0, 701, 50)] + [Path.line(0, y, 700, y) for y in range(-650, 51, 50)]


def machine(time: Readable[float]) -> tuple[Element, Element]:
    """A letter laid bar by bar in the order the file has the bars, and every character of the face with the number it takes."""
    spelt = [BARRED[character] for character in SPELT if character in BARRED]
    shown = computed(lambda: spelt[int(time() / HOLD) % len(spelt)])
    laid = computed(lambda: min(int(time() % HOLD / EACH) + 1, len(shown().bars)))

    def bars() -> list:
        """The bars laid so far with their numbers, the last of them in the accent and on its way."""
        *stand, last = shown().bars[:laid()]
        last = last.laid(motion.clamp(time() % HOLD / EACH - len(stand)))
        return [*(path(Path.polygon(bar.corners), fill=RED if bar is last else INK) for bar in (*stand, last)),
                *(label(f"{number}", *bar.middle, color=PAPER, font_size=11, font_weight=700) for number, bar in enumerate((*stand, last), 1))]

    drawing = plot(
        [path(line, stroke=RULE) for line in SQUARES],
        [path(Path.line(0, y, 700, y), stroke=ASH) for y in (-600, 0)],
        computed(bars),
        computed(lambda: dimension(f"{shown().width:g}", (0, 50), (shown().width, 50), anchor="bottom", offset=10)),
        dimension("600", (700, -600), (700, 0), anchor="right", offset=10),
        view_box=(-10, -660, 810, 780), font_size=11, height=478)
    readings = {
        "Bars laid": computed(lambda: f"{laid()} of {len(shown().bars)}"),
        "Each is wide": computed(lambda: f"{median(bar.thickness for bar in shown().bars):.0f} thousandths"),
        "End to end": computed(lambda: f"{sum(bar.length for bar in shown().bars[:laid()]):,.0f} thousandths"),
    }

    def character(each: Barred) -> Element:
        lit = computed(lambda: RED if shown() is each else INK)
        return box(text(each.character, font_family=MACHINE, font_size=30, line_height=1, color=lit), text(f"{len(each.bars)}", classes="caption"), align_items="center", gap=3)

    return box(drawing, kit.output(readings), gap=10), row(map(character, BARRED.values()), justify_content="space-between")


def parts(time: Readable[float]) -> list[Element]:
    letter, characters = machine(time)
    count = sum(len(each.bars) for each in BARRED.values())
    pieces = len([*glyph("R").outline.subpaths()])
    return [
        kit.columns(
            kit.section("Three letters on the squares of their units", plate(), code="line.outline(glyph).segments()",
                        note=f"The file draws in units, of which {UNITS:,} are the size. A square is {SQUARE} of them. Red is white that belongs to a letter: more beside a straight side, less beside a round one."),
            kit.section("A letter that is only bars", letter, code="outline.subpaths()", note=f"{MACHINE}, the other face beside this sketch, in thousandths of the size."),
            spans=(8, 4)),
        kit.figure(characters, caption=f"All {len(BARRED)} characters of the face of bars, each with how many it takes: {count} together. It has no small letters, "
                                       f"one weight and no slant. The R of Roboto Flex over it is in {pieces} pieces that lie over one another, so that each may move by itself."),
    ]
