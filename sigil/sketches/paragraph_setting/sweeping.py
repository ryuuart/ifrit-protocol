"""One passage at every measure of a range: how many ways it breaks, and how many measures each of them serves."""

from bisect import bisect_right
from functools import cache
from itertools import groupby
from typing import NamedTuple

from paragraph_setting.measured import read
from paragraph_setting.words import FACE, GREY, HAIR, INK, RIVERS
from sigil import Graphics, kit
from sigil.elements import Element, canvas, column
from sigil.text import Paragraph, TextLayout, layout

SIZE = 15
NARROW, WIDE = 150, 520
SHOWN = 8


class Way(NamedTuple):
    """One way the passage breaks: the measures that break it so, and its setting at the narrowest of them."""

    measures: list[int]
    made: TextLayout


@cache
def ways(text_wrap: str) -> list[Way]:
    kept = Paragraph(RIVERS, font_family=FACE, font_size=SIZE, text_wrap=text_wrap)
    settings = {measure: kept.layout(measure) for measure in range(NARROW, WIDE + 1)}
    alike = groupby(settings, key=lambda measure: [line.end for line in settings[measure].lines])
    return [Way(run, settings[run[0]]) for run in (list(measures) for _, measures in alike)]


def longest(text_wrap: str) -> list[Way]:
    """Those that serve the most measures, from the narrowest on."""
    return sorted(sorted(ways(text_wrap), key=lambda way: -len(way.measures))[:SHOWN], key=lambda way: way.measures[0])


def strip(text_wrap: str) -> Element:
    """Every way as wide as the measures it serves, the longest of them in ink, over how many lines there are."""
    dark = {way.measures[0] for way in longest(text_wrap)}

    def draw(pen: Graphics):
        unit, high, reached, lines = pen.width / (WIDE - NARROW + 1), 30, -99.0, None
        pen.no_stroke()
        for way in ways(text_wrap):
            left, wide = (way.measures[0] - NARROW) * unit, len(way.measures) * unit
            pen.fill(INK if way.measures[0] in dark else HAIR)
            pen.rect(left, 0, max(0.8, wide - 1), high)
            if len(way.made.lines) != lines:
                lines = len(way.made.lines)
                pen.fill(INK)
                pen.rect(left, high + 3, 1, 5)
                if left - reached > 19:
                    pen.fill(GREY)
                    pen.text_style(kit.SANS, 11, font_variant_numeric="tabular-nums")
                    pen.text(f"{lines}", left, high + 19)
                    reached = left
    return canvas(draw, width="100%", height=50)


def blocks(way: Way, widest: int) -> Element:
    """A way as a block for each word, and the measures it serves in rose at the right."""
    def draw(pen: Graphics):
        pen.scale(pen.width / widest)
        pen.no_stroke()
        first, last = way.measures[0], way.measures[-1]
        pen.fill(kit.PALETTE.rose)
        pen.rect(first, -9, last - first + 1, 2000)
        pen.fill(INK)
        for word in way.made.words:
            inked = [glyph for glyph in word if RIVERS[glyph.character] != " "]
            pen.rect(inked[0].x, inked[0].y - 9, inked[-1].x + inked[-1].advance - inked[0].x, 9)
    reading = read(way.made, SIZE)
    return kit.figure(kit.well(draw, height=132, padding=12, overflow="hidden"), label=f"{way.measures[0]} to {way.measures[-1]}",
                      caption=f"{len(way.made.lines)} lines, rag {reading.rag:.2f} em")


@cache
def to_choose_from(measure: int) -> int:
    """How many lines the passage could be made of at a measure: every run of its words that fits."""
    spans = word_places()
    ends = [end for _, end in spans]
    return sum(bisect_right(ends, start + measure) - at for at, (start, _) in enumerate(spans))


@cache
def word_places() -> list[tuple[float, float]]:
    """Where each word starts and ends when the passage is one long line."""
    whole = layout(RIVERS, font_family=FACE, font_size=SIZE)
    inked = ([glyph for glyph in word if RIVERS[glyph.character] != " "] for word in whole.words)
    return [(word[0].x, word[-1].x + word[-1].advance) for word in inked]


def section() -> Element:
    counted = {name: ways(name) for name in ("wrap", "pretty", "balance")}
    ruler = [((mark - NARROW) / (WIDE - NARROW), f"{mark}") for mark in range(NARROW, WIDE + 1, 50)] + [(1, f"{WIDE}")]
    shown = longest("pretty")
    served = {name: [len(way.measures) for way in found] for name, found in counted.items()}
    strips = [kit.section(name, strip(name), minor=True, note=f"{len(each)} ways. The longest serves {max(each)} measures. Serving one alone: {each.count(1)}.")
              for name, each in served.items()]
    return kit.section(
        "The measure swept", column(kit.timeline(ruler), *strips, gap=12),
        kit.section(f"The {SHOWN} longest of pretty", kit.comparison((blocks(way, WIDE) for way in shown), columns=SHOWN, column_gap=12), minor=True,
                    note="A block is a word, and rose is the measures that break the passage so. Pretty chooses among every line that fits: "
                         f"{to_choose_from(NARROW)} of them at {NARROW}, {to_choose_from(WIDE):,} at {WIDE}."),
        index=6, code="Paragraph(words, text_wrap=…).layout(measure)",
        note=f"Every measure from {NARROW} to {WIDE}. A bar is one way the passage breaks, as wide as the measures that break it so.")
