"""The white between letters: how much of it there is, who says so, and where measuring the letters does harm.

A face spaces its letters so that the areas between them are alike, and lists the pairs for which that comes out wrong. The
library's ``font_kerning="optical"`` takes the place of that list: it stands every pair as far apart, at the narrowest place
between the two, as an n stands from an n. So one of them keeps the area even and the other the distance, and the sheet
draws both.
"""

from functools import cache
from string import ascii_lowercase, ascii_uppercase
from typing import NamedTuple

import numpy
from sigil import Graphics, Image, io, kit
from sigil.elements import Element, box, canvas, row, text
from sigil.events import PointerEvent
from sigil.signals import Readable, computed, signal
from sigil.text import layout

from .faces import FLEX, at
from .pen import ASH, INK, PAPER, RED, ROSE, drawn, filled, measured, outline, stroked, words

TEXT = dict(font_family=FLEX, **at(opsz=14))        # the drawing for small sizes, however large it is shown
X_HEIGHT, CAPITALS = 514, 711                       # of that drawing, in thousandths of its size
WAYS = {"none": "no kerning", "auto": "by the face", "optical": "optical"}
SLICES = 48


# -- The white, measured -----------------------------------------------

@cache
def edges(letter: str, height: float) -> tuple[list[float], list[float]]:
    """The leftmost and the rightmost place of a letter's ink in each slice from the line up, in thousandths of its size."""
    line = layout(letter, font_size=1000, **TEXT)
    runs, here = [], (0.0, 0.0)
    for command, *rest in line.outline(line.glyphs[0]).segments():
        if command == "M":
            here = first = rest[0]
        elif command == "Z":
            runs.append((here, first))
        elif command == "Q":
            x, y, to_x, to_y = rest[0]
            bent = [((1 - t) ** 2 * here[0] + 2 * t * (1 - t) * x + t * t * to_x, (1 - t) ** 2 * here[1] + 2 * t * (1 - t) * y + t * t * to_y)
                    for t in (step / 12 for step in range(13))]
            runs += zip(bent, bent[1:])
            here = (to_x, to_y)
        else:
            runs.append((here, rest[0]))
            here = rest[0]
    left, right = [], []
    for slice_ in range(SLICES):
        level = -height * (slice_ + 0.5) / SLICES
        crossed = [a + (b - a) * (level - c) / (d - c) for (a, c), (b, d) in runs if (c <= level) != (d <= level)]
        left.append(min(crossed, default=line.width))
        right.append(max(crossed, default=0.0))
    return left, right


class Gap(NamedTuple):
    """The white between two letters: its edges slice by slice from the line up, its area and its narrowest place."""

    left: list[float]
    right: list[float]
    height: float

    @property
    def area(self) -> float:
        """In thousandths of the square of the size."""
        return sum(b - a for a, b in zip(self.left, self.right)) / SLICES * self.height / 1000

    @property
    def narrowest(self) -> tuple[float, float, float]:
        """Where it is narrowest, from one letter to the next and how high. Of a stretch that is narrow all along, its middle."""
        widths = [b - a for a, b in zip(self.left, self.right)]
        least = min(widths)
        places = [index for index, width in enumerate(widths) if width < least + 0.5]
        place = places[len(places) // 2]
        return self.left[place], self.right[place], self.height * (place + 0.5) / SLICES


@cache
def gaps(said: str, height: float, kerning: str) -> list[Gap]:
    line = layout(said, font_size=1000, font_kerning=kerning, **TEXT)
    places = [glyph.x for glyph in line.glyphs]
    return [Gap([here + edge for edge in edges(one, height)[1]], [there + edge for edge in edges(other, height)[0]], height)
            for one, other, here, there in zip(said, said[1:], places, places[1:])]


def spaced(kerning: str) -> Element:
    """Strings of n and o, the white in them filled in and measured by its area and at its narrowest."""
    strings = [("nnn", 138, X_HEIGHT), ("non", 138, X_HEIGHT), ("ono", 138, X_HEIGHT), ("ooo", 138, X_HEIGHT), ("HOOH", 106, CAPITALS)]

    def ranges(*of: tuple[str, int, float]) -> str:
        """From the least to the most of the white, and of the distance, in some of the strings."""
        found = [gap for said, _, height in of for gap in gaps(said, height, kerning)]
        areas, distances = ({round(least), round(most)} for least, most in (
            (min(each), max(each)) for each in ([gap.area for gap in found], [gap.narrowest[1] - gap.narrowest[0] for gap in found])))
        return f"white {' to '.join(map(str, sorted(areas)))}, distance {' to '.join(map(str, sorted(distances)))}"

    def draw(pen: Graphics) -> None:
        x, foot = 0.0, 86.0
        ways = [layout(said, font_size=size, font_kerning=kerning, **TEXT).width for said, size, _ in strings]
        between = (pen.width - sum(ways)) / (len(strings) - 1)
        for (said, size, height), wide in zip(strings, ways):
            unit = size / 1000
            for gap in gaps(said, height, kerning):
                filled(pen, ROSE)
                up = [foot - height * unit * (index + 0.5) / SLICES for index in range(SLICES)]
                pen.polygon([*((x + edge * unit, y) for edge, y in zip(gap.left, up)), *((x + edge * unit, y) for edge, y in reversed([*zip(gap.right, up)]))])
            filled(pen, INK)
            drawn(pen, outline(said, font_size=size, font_kerning=kerning, **TEXT), x, foot)
            for gap in gaps(said, height, kerning):
                here, there, high = gap.narrowest
                measured(pen, x + here * unit, x + there * unit, foot - high * unit, RED, 3)
                middle = x + (sum(gap.left) + sum(gap.right)) / 2 / SLICES * unit
                words(pen, f"{gap.area:.0f}", middle, foot + 20, 15, INK, 700, "center")
                words(pen, f"{there - here:.0f}", middle, foot + 34, 11, RED, 600, "center")
            x += wide + between

    return kit.figure(canvas(draw, width=1360, height=124),
                      label=f"{'By the face' if kerning == 'auto' else 'Optical'}. Among n and o: {ranges(*strings[:4])}. In {strings[4][0]}: {ranges(strings[4])}.",
                      code=f'font_kerning="{kerning}"')


# -- Pairs, one setting over another -----------------------------------

def one_over_another(pen: Graphics, said: str, size: float, x: float, foot: float) -> None:
    """A pair set three ways from one place: filled as the face has it, outlined in grey without, in red as it is measured."""
    filled(pen, "#c9c4b8")
    drawn(pen, outline(said, font_size=size, font_kerning="auto", **TEXT), x, foot)
    stroked(pen, INK, 1)
    drawn(pen, outline(said, font_size=size, font_kerning="none", **TEXT), x, foot)
    stroked(pen, RED, 1.6)
    drawn(pen, outline(said, font_size=size, font_kerning="optical", **TEXT), x, foot)


@cache
def moved(pair: str, kerning: str) -> float:
    """How much nearer or farther a pair stands than with no kerning, in thousandths of the size."""
    ways = [layout(pair, font_size=1000, font_kerning=each, **TEXT).width for each in (kerning, "none")]
    return ways[0] - ways[1]


def signed(value: float) -> str:
    return "0" if abs(value) < 0.5 else f"{value:+.0f}".replace("-", "\u2212")


HEADLINE = "WAVY. To AVA"


def headline() -> Element:
    """One line by the face's table, and over it the same line as it is measured."""
    size = 1356 / layout(HEADLINE, font_size=1, **TEXT).width

    def draw(pen: Graphics) -> None:
        by_table, measured_line = (layout(HEADLINE, font_size=size, font_kerning=kerning, **TEXT) for kerning in ("auto", "optical"))
        foot = 0.76 * size
        filled(pen, INK)
        drawn(pen, outline(HEADLINE, font_size=size, font_kerning="auto", **TEXT), 0, foot)
        stroked(pen, RED, 1.7)
        drawn(pen, outline(HEADLINE, font_size=size, font_kerning="optical", **TEXT), 0, foot)
        last = 0.0
        for place, (one, other) in enumerate(zip(by_table.glyphs, measured_line.glyphs)):
            if not place or HEADLINE[place].isspace():
                continue
            change = (other.x - one.x) / size * 1000
            words(pen, signed(change - last), max(one.x, 14), foot + 24, 12, RED if abs(change - last) >= 0.5 else ASH, 600, "center")
            last = change

    whole = [layout(HEADLINE, font_size=1000, font_kerning=kerning, **TEXT).width for kerning in ("none", "auto", "optical")]
    return kit.figure(canvas(draw, width=1360, height=0.76 * size + 30), caption=f"The line is {whole[0]:,.0f} thousandths of its size long with no kerning, {whole[1]:,.0f} by the face and {whole[2]:,.0f} measured.")


PAIRS = ["To", "AV", "LT", "P.", "Yo", "11"]


def pairs() -> Element:
    def one(pair: str) -> Element:
        size = 128

        def draw(pen: Graphics) -> None:
            wide = layout(pair, font_size=size, font_kerning="none", **TEXT).width
            one_over_another(pen, pair, size, (pen.width - wide) / 2, 104)

        return kit.figure(canvas(draw, height=116), kit.output({WAYS[way]: signed(moved(pair, way)) for way in ("auto", "optical")}))

    return kit.comparison(map(one, PAIRS))


# -- Every pair there is -----------------------------------------------

LETTERS = ascii_uppercase + ascii_lowercase
SIDE = 8                                # units of the page to a pair
SHOWN = ["To", "Yo", "AV", "Ty", "PA", "LV", "rv", "FJ"]
EACH = 2.4


@cache
def every(kerning: str) -> numpy.ndarray:
    """How far each letter of the alphabet moves after each other one, by the first of the two and then the second."""
    return numpy.array([[moved(one + other, kerning) for other in LETTERS] for one in LETTERS])


def field(kerning: str) -> Image:
    """Every pair as a cell: ink where it is closed, red where it is opened, and the paper where it is left alone."""
    moves = every(kerning)
    paper, ink, red = (numpy.array([int(color[place:place + 2], 16) for place in (1, 3, 5)]) for color in ("#eae6dc", INK, RED))
    # What the least of the moves is already seen by, and 90 thousandths are as dark as it gets.
    depth = numpy.where(abs(moves) < 0.5, 0, 0.16 + 0.84 * numpy.clip(abs(moves) / 90, 0, 1))[..., None]
    colors = paper + (numpy.where((moves < 0)[..., None], ink, red) - paper) * depth
    return io.image(numpy.dstack([colors, numpy.full(moves.shape, 255)]).round().astype(numpy.uint8))


def fields(time: Readable[float]) -> Element:
    """The two fields, and the pair that is spoken of large beside them: one the pointer is on, or one of a few in turn."""
    pointed = signal("")
    pair = computed(lambda: pointed() or SHOWN[int(time() / EACH) % len(SHOWN)])

    def one(kerning: str) -> Element:
        picture, moves = field(kerning), every(kerning)
        margin = 16

        def draw(pen: Graphics) -> None:
            first, second = map(LETTERS.index, pair())
            pen.image(picture, margin, margin, 52 * SIDE, 52 * SIDE, image_rendering="pixelated")
            stroked(pen, PAPER, 1)
            pen.line(margin + 26 * SIDE, margin, margin + 26 * SIDE, margin + 52 * SIDE)
            pen.line(margin, margin + 26 * SIDE, margin + 52 * SIDE, margin + 26 * SIDE)
            for place, letter in enumerate(LETTERS):
                if place % 26 % 5 == 0 and place % 26 < 25:
                    words(pen, letter, margin + (place + 0.5) * SIDE, 11, 10.5, ASH, align="center")
                    words(pen, letter, 5, margin + (place + 0.5) * SIDE + 4, 10.5, ASH, align="center")
            stroked(pen, RED, 1)
            pen.line(margin, margin + (first + 0.5) * SIDE, margin + second * SIDE - 3, margin + (first + 0.5) * SIDE)
            pen.line(margin + (second + 0.5) * SIDE, margin, margin + (second + 0.5) * SIDE, margin + first * SIDE - 3)
            stroked(pen, RED, 2)
            pen.rect(margin + second * SIDE - 3, margin + first * SIDE - 3, SIDE + 6, SIDE + 6)

        drawing = canvas(draw, width=margin + 52 * SIDE, height=margin + 52 * SIDE)

        def point(event: PointerEvent) -> None:
            x, y = drawing.to_local(event.x, event.y)
            place = int((y - margin) // SIDE), int((x - margin) // SIDE)
            pointed.set(LETTERS[place[0]] + LETTERS[place[1]] if all(0 <= each < 52 for each in place) else "")

        drawing.on_pointer_move = point
        drawing.on_pointer_leave = lambda: pointed.set("")
        count = int((abs(moves) >= 0.5).sum())
        return kit.figure(drawing, label=f"{'By the face' if kerning == 'auto' else 'Optical'}: {count:,} of {moves.size:,} pairs moved", code=f'font_kerning="{kerning}"')

    def large(pen: Graphics) -> None:
        size = 214
        wide = layout(pair(), font_size=size, font_kerning="none", **TEXT).width
        one_over_another(pen, pair(), size, (pen.width - wide) / 2, 168)

    count = int((abs(every("auto")) >= 0.5).sum())
    said = kit.output({"no kerning": "0", **{WAYS[way]: computed(lambda way=way: signed(moved(pair(), way))) for way in ("auto", "optical")}})
    beside = box(
        kit.numeral(f"{count}", caption="pairs of letters are all that the face’s own table moves. It is a list of exceptions. Measuring is a rule for every pair."),
        kit.figure(canvas(large, height=216), said, label=computed(lambda: f"The pair {pair()}, in thousandths of the size"),
                   caption="Grey, by the face. Black line, with no kerning. Red line, optical. A pointer on either field chooses the pair."), gap=22)
    return kit.columns(one("auto"), one("optical"), beside, spans=(4, 4, 4))


# -- Where it does harm ------------------------------------------------

BAR = 0.066             # how thick the bar of the Devanagari that stands in is, in shares of its size


def broken(said: str, size: float, style: dict, kerning: str) -> tuple[Element, int]:
    """A word in one of the ways, with a red mark in every gap that opened between its letters."""
    line = layout(said, font_size=size, font_kerning=kerning, **style)
    # The bar of the writing is what the letter ka has at its top, from there down to where the stem begins.
    top = outline("क", font_size=size, **style).bounds()[1] if style.get("lang") == "hi" else 0.0
    boxes = sorted((glyph.x + bounds[0], glyph.x + bounds[0] + bounds[2]) for glyph in line.glyphs if (bounds := line.outline(glyph).bounds())[2] > 0)
    opened = [(one[1], other[0]) for one, other in zip(boxes, boxes[1:]) if other[0] - one[1] > 1] if style.get("lang") == "hi" else []

    def draw(pen: Graphics) -> None:
        foot = size * 0.86
        filled(pen, INK)
        drawn(pen, outline(said, font_size=size, font_kerning=kerning, **style), 0, foot)
        filled(pen, RED)
        for start, end in opened:
            pen.rect(start, foot + top, end - start, size * BAR)

    return canvas(draw, width=line.width, height=size * 1.24), len(line.glyphs)


def harmed() -> Element:
    prices = ["1,117.10", "980.00", "11.71", "2,711.11"]

    def bill(kerning: str) -> Element:
        return text("\n".join(prices), font_size=25, line_height=1.16, text_align="right", font_kerning=kerning, **TEXT)

    def both(first: Element, second: Element) -> Element:
        return kit.well(*(box(each, text(WAYS[way], classes="caption"), gap=2) for each, way in ((first, "auto"), (second, "optical"))),
                        place="start", height=246, justify_content="space-between")

    plain, hindi, arabic = TEXT, dict(font_family=FLEX, lang="hi"), dict(font_family=FLEX, lang="ar")
    office, bar, joined = ([broken(said, size, style, way) for way in ("auto", "optical")] for said, size, style in (("office", 74, plain), ("कमल", 74, hindi), ("عربي", 74, arabic)))
    return kit.comparison(
        kit.figure(kit.well(row(*(box(bill(way), text(WAYS[way], classes="caption"), gap=6, align_items="flex-end") for way in ("auto", "optical")), gap=30), height=246),
                   label="Figures in a column", caption="Every figure of the face is as wide as the next, so that sums line up. Measured, a 1 comes near its neighbour and the column is gone."),
        kit.figure(both(office[0][0], office[1][0]), label="Letters that are one", caption=f"The face has one drawing for ffi, and the word is {office[0][1]} of them. Measured, it is {office[1][1]}: the three are taken apart."),
        kit.figure(both(bar[0][0], bar[1][0]), label="Letters that hang from a bar", caption="In Hindi the bar runs through the word. Measured, the letters stand off, and it is broken where the red is."),
        kit.figure(both(joined[0][0], joined[1][0]), label="Letters that join", caption="Arabic is left as it is, for its letters touch. Whatever saves it does not save the bar of Hindi."))


def parts(time: Readable[float]) -> list[Element]:
    return [
        kit.section("The white between them", spaced("auto"), spaced("optical"),
                    note="The rose is the white from the line to the top of the letters. Its area is in black, in thousandths of the square of the size; its narrowest place is in red. "
                         "Johnston, above, has the white vary slightly and the distances considerably. So does the face; what is called optical has it the other way about."),
        kit.section("What is left to pairs", headline(), pairs(),
                    note="Black, by the face. Red line, optical. Under each letter is how much farther from the one before it the red one stands, in thousandths of the size. "
                         "In the six below, grey is by the face and the thin black line has no kerning."),
        kit.section("Every pair", fields(time), note="The first letter is down, the second across. Ink is a pair brought together, red one moved apart; the deeper, the farther."),
        kit.section("Where measuring does harm", harmed(), note="No system of measurement, Johnston said, gives evenness to a hand that is still uncertain. This one spaces everything it is given, and not only what stands badly."),
    ]
