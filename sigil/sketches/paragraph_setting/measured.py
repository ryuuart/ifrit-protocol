"""What a setting did with the white its lines had to spare, read off the glyphs of the setting itself, and drawn where it went."""

from collections.abc import Callable
from functools import cache
from itertools import groupby
from statistics import pstdev
from typing import NamedTuple

from paragraph_setting.words import FACE, INK, PAPER, RED
from sigil import Graphics, color
from sigil.elements import Element, canvas
from sigil.filters import blur, color_matrix
from sigil.text import TextLayout, layout

SPACES = " \u00a0"
LOOSE, WIDE, OVERLAP = 2.0, 1.5, 0.4        # of a space: a loose line, a gap of a river, and how far two of those lie under one another
RIVER = 3                                   # lines
SMALL = 0.48                                # how tall the small letters of the face are, of its size
SMEAR = 2.0, 0.2                            # ems: how far what is seen half shut runs along a line, and down it
PALE, STEEP = 1.15, 9.0                     # how much ink still reads as none, and how fast more of it darkens
SEEN = 8.0                                  # units: type larger than this is drawn as small as this before it is spread out


@cache
def space(size: float, family: str = FACE, weight: int = 400) -> float:
    """How wide the space of a face is by itself."""
    return layout("n n", font_family=family, font_size=size, font_weight=weight).glyphs[1].advance


class Line(NamedTuple):
    """A line as it was set: where it stands, its gaps from side to side, whether it ends in a broken word, and whether it ends a paragraph."""

    baseline: float
    left: float
    right: float
    gaps: list[tuple[float, float]]
    is_broken: bool
    is_last: bool


class Reading(NamedTuple):
    """The lines of a setting, by the space of its face."""

    lines: list[Line]
    natural: float
    size: float

    def widest_of(self, line: Line) -> float:
        """The widest gap of a line, as so many spaces of the face."""
        return max((end - start for start, end in line.gaps), default=self.natural) / self.natural

    @property
    def full(self) -> list[Line]:
        """The lines that had to come to an edge."""
        return [line for line in self.lines if not line.is_last]

    @property
    def widest(self) -> float:
        return max(map(self.widest_of, self.lines))

    @property
    def loose(self) -> int:
        return sum(self.widest_of(line) >= LOOSE for line in self.lines)

    @property
    def hyphens(self) -> int:
        return sum(line.is_broken for line in self.lines)

    @property
    def ladder(self) -> list[int]:
        """The longest run of lines that each end in a broken word."""
        runs = [[at for at, _ in run] for is_broken, run in groupby(enumerate(self.lines), lambda pair: pair[1].is_broken) if is_broken]
        return max(runs, key=len, default=[])

    @property
    def rag(self) -> float:
        """How far the lines are from being of one length, in ems: the standard deviation of their lengths."""
        lengths = [line.right - line.left for line in self.full]
        return pstdev(lengths) / self.size if len(lengths) > 1 else 0

    @property
    def river(self) -> list[tuple[float, float]]:
        """The longest run of wide gaps under one another, as the middle of each."""
        best, above = [], []
        for line in self.lines:
            here = []
            for start, end in line.gaps:
                if end - start < WIDE * self.natural:
                    continue
                fed = [run for (from_, to), run in above if min(end, to) - max(start, from_) >= OVERLAP * self.natural]
                here.append(((start, end), [*max(fed, key=len, default=[]), ((start + end) / 2, line.baseline)]))
            best = max([best, *(run for _, run in here)], key=len)
            above = here
        return best


def read(made: TextLayout, size: float, family: str = FACE, weight: int = 400) -> Reading:
    """Reads a setting."""
    gaps = [[] for _ in made.lines]
    for glyph in made.glyphs:
        if made.text[glyph.character] in SPACES:
            line = made.lines[glyph.line]
            # A space that a line was broken at hangs past its last letter and parts nothing.
            if line.left < glyph.x + 0.01 and glyph.x + glyph.advance < line.left + line.width - 0.5:
                gaps[glyph.line].append((glyph.x, glyph.x + glyph.advance))
    ends = len(made.text)
    return Reading([Line(line.baseline, line.left, line.left + line.width, gaps[at], made.text[line.end - 1:line.end] == "\u00ad",
                         line.end >= ends or made.text[line.end - 1] == "\n") for at, line in enumerate(made.lines)], space(size, family, weight), size)


def whites(pen: Graphics, reading: Reading, measure: float | None = None, color: str = RED):
    """The white each line had to spare, as tall as the small letters: in the gaps it opened, and with a ``measure`` at the ends it left."""
    tall = SMALL * reading.size
    pen.no_stroke()
    pen.fill(color)
    for line in reading.lines:
        for start, end in line.gaps:
            spare = end - start - reading.natural
            if spare > 0.12:
                pen.rect(start + reading.natural / 2, line.baseline - tall, spare, tall)
        if measure is not None and not line.is_last:
            for start, end in ((0, line.left), (line.right, measure)):
                if end - start > 0.5:
                    pen.rect(start, line.baseline - tall, end - start, tall)


def setting(words: str, measure: float, size: float, over: Callable[[Graphics, TextLayout, Reading], None] | None = None,
            ends: bool = True, room: float = 0, **style) -> tuple[Element, Reading]:
    """Words set in a measure over the white their lines had to spare, and what was read of it. ``over`` draws on the lines what else there is to mark."""
    made = layout(words, width=measure, font_size=size, **{"font_family": FACE} | style)
    reading = read(made, size, style.get("font_family", FACE), style.get("font_weight", 400))

    def draw(pen: Graphics):
        whites(pen, reading, measure if ends else None)
        pen.fill(INK)
        pen.text(made, 0, made.baseline)
        if over:
            over(pen, made, reading)
    return canvas(draw, width=measure + room, height=made.height), reading


def half_shut(pen: Graphics, words: Callable[[Graphics], None], wide: float, high: float, size: float, smear: tuple[float, float] = SMEAR):
    """What ``words`` draws, of type of a size, as eyes half shut have it: a line is one bar, as dark near each place as it is full of letters."""
    # workaround: a blur reads at most 64 places a side, so one that reaches far steps over thin strokes and comes out combed.
    share = min(1.0, SEEN / size)
    sheet = Graphics(wide * share, high * share)
    sheet.scale(share)
    sheet.fill(INK)
    words(sheet)
    red, green, blue, _ = color.rgba(INK)
    across, down = (size * share * ems for ems in smear)
    # The colour stays that of ink, and how much of it there is is spread out between none and all.
    pen.scale(1 / share)
    pen.image(color_matrix(blur(sheet, (across, down)), (0, 0, 0, 0, red, 0, 0, 0, 0, green, 0, 0, 0, 0, blue, 0, 0, 0, STEEP, -PALE)),
              0, 0, wide * share, high * share)


def small_and_shut(words: str, measure: float, size: float, share: float, **style) -> Element:
    """Words in a measure on a piece of paper, at a share of their size and seen with the eyes half shut."""
    made, room = layout(words, width=measure, font_size=size, **{"font_family": FACE} | style), 5
    wide, high = measure * share + 2 * room, made.height * share + 2 * room

    def small(pen: Graphics):
        pen.translate(room, room)
        pen.scale(share)
        pen.text(made, 0, made.baseline)

    def draw(pen: Graphics):
        pen.no_stroke()
        pen.fill(PAPER)
        pen.rect(0, 0, wide, high)
        half_shut(pen, small, wide, high, size * share)
    return canvas(draw, width=wide, height=high)


def ledger(reading: Reading) -> dict[str, float]:
    """What is counted of a setting, each a number that is better small."""
    return {"rag": reading.rag, "widest": reading.widest, "river": len(reading.river), "ladder": len(reading.ladder), "hyphens": reading.hyphens}

