"""Two pages of the same words in the same measure, one filled line by line and one weighed, with a map of both at every measure."""

from collections.abc import Callable
from functools import cache
from math import hypot, sin
from typing import NamedTuple

import numpy as np

from paragraph_setting.measured import LOOSE, RIVER, SMALL, Reading, half_shut, read, whites
from paragraph_setting.words import FACE, FIELD, GREY, INK, PAGE, PAPER, RED, ROSE, broken, ended_whole
from sigil import Graphics, Image, color, kit
from sigil.elements import Element, box, canvas, row
from sigil.events import PointerEvent
from sigil.signals import Signal, signal
from sigil.text import Paragraph, TextLayout

SIZE, PITCH, LINES = 17, 22, 30
LEAST, MOST = 280, 420
HELD = 312, 344, 402, 376, 288                  # the measures the page rests at, one after another
REST, PACE = 4.0, 26.0                          # seconds at each, and how many units a second the measure moves between them
INNER, RULE = 88, 1.2                           # the inner margin, and Morris's rule: each is a fifth more than the last, on to the head, the outside and the foot
HEAD, OUTER, FOOT = (INNER * RULE ** step for step in (1, 2, 3))
LEAF, TALL = INNER + MOST + OUTER, HEAD + LINES * PITCH + FOOT

PLAIN = dict(font_family=FACE, font_size=SIZE, line_height=f"{PITCH}px", text_align="justify", text_indent="1.5em each-line", max_lines=LINES)
LIMITS = dict(word_spacing=(0.8, 1.35), letter_spacing=(-0.01, 0.025), horizontal_scale=(0.98, 1.02))
CARE = dict(text_wrap="pretty", justification_limits=LIMITS, hyphenate_limit_lines=2, hyphenate_limit_chars="6 3 3",
            hanging_marks={"-": (0, 0.6), ",.": (0, 0.5), "‘’": 0.5})
PROOF, REVISE = Paragraph(PAGE, **PLAIN), Paragraph(ended_whole(broken(PAGE)), **PLAIN, **CARE)


class Page(NamedTuple):
    """A page at one measure: its setting, and what was read of it."""

    made: TextLayout
    read: Reading

    @property
    def held(self) -> int:
        """How many characters of the words are on it."""
        return len(self.made.text[:self.made.lines[-1].end].replace("\u00ad", ""))

    @property
    def last(self) -> str:
        """The last word on it, with a hyphen where the page ends within one."""
        line = self.made.lines[-1]
        words = self.made.text[line.start:line.end]
        return (words.rstrip("\u00ad ") + "-" * words.endswith("\u00ad")).replace("\u00ad", "").split()[-1]


def paged(paragraph: Paragraph, measure: int) -> Page:
    made = paragraph.layout(measure)
    return Page(made, read(made, SIZE))


@cache
def every() -> dict[str, list[Page]]:
    """Both pages at every measure of the map."""
    return {name: [paged(paragraph, at) for at in range(LEAST, MOST + 1)] for name, paragraph in (("proof", PROOF), ("revise", REVISE))}


def measure_at(time: float) -> int:
    """The measure at a time: at rest at each of those it is held at, and between two of them on its way."""
    legs = [(here, there, REST + abs(there - here) / PACE) for here, there in zip(HELD, (*HELD[1:], HELD[0]))]
    left = time % sum(long for *_, long in legs)
    for here, there, long in legs:
        if left < long:
            return round(here + (there - here) * max(0.0, left - REST) / (long - REST))
        left -= long
    return HELD[0]


def winding(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """A waved line from gap to gap, as a corrector draws one down a river."""
    (left, top), (right, foot) = points[0], points[-1]
    along = []
    for (x, y), (next_x, next_y) in zip([(left, top - PITCH * 0.6), *points], [*points, (right, foot + PITCH * 0.6)]):
        steps = max(1, round(hypot(next_x - x, next_y - y) / 1.5))
        along += [(x + (next_x - x) * at / steps, y + (next_y - y) * at / steps) for at in range(steps)]
    return [(x + 2.6 * sin(y * 0.7), y - SMALL * SIZE / 2) for x, y in along]


def corrected(pen: Graphics, sheet: Page, edge: float, outward: int):
    """What a corrector writes in the fore margin.

    There is a mark at each loose line, heavy at the widest, one at a paragraph that ends in a word alone and at a page
    that ends within a word, and how long the longest river is.
    """
    page, made = sheet.read, sheet.made
    widest = max(page.lines, key=page.widest_of)

    def written(words: str, off: float, y: float, **style):
        pen.no_stroke()
        pen.fill(RED)
        pen.text_style(FACE, 14.5, font_style="italic", **style)
        pen.text_align("right" if outward < 0 else "left", "alphabetic")
        pen.text(words, edge + outward * off, y)
    for line in page.lines:
        if page.widest_of(line) >= LOOSE:
            written("less #", 14, line.baseline, font_weight=700 if line is widest else 400)
    for line, of_text in zip(page.lines, made.lines):
        if line.is_last and " " not in made.text[of_text.start:of_text.end].strip():
            written("one word", 14, line.baseline)
    if page.lines[-1].is_broken:
        written("word cut", 14, page.lines[-1].baseline)
    if len(points := page.river) >= RIVER:
        pen.no_fill()
        pen.stroke([(RED, 1.4), (PAPER, 4)])
        pen.begin_shape()
        for x, y in winding(points):
            pen.vertex(x, y)
        pen.end_shape()
        pen.stroke(RED)
        pen.stroke_width(1.2)
        top, foot, x = points[0][1] - SMALL * SIZE - 3, points[-1][1] + 3, edge + outward * 72
        pen.lines(np.array([(x, top, x, foot), (x, top, x - outward * 4, top), (x, foot, x - outward * 4, foot)]))
        written("river", 78, (top + foot) / 2 + 1)
        written(f"of {len(points)}", 78, (top + foot) / 2 + 17)


def leaf(paragraph: Paragraph, measure: Callable[[], int], outward: int, folio: int, name: str) -> Element:
    """A page of the opening, whose leaf is as wide as its measure and its margins ask. Held down, it is seen with the eyes half shut."""
    shut = signal(False)

    def draw(pen: Graphics):
        wide = measure()
        page = paged(paragraph, wide)
        leaf_wide = INNER + wide + OUTER
        edge, away = (0, "left") if outward < 0 else (wide, "right")
        pen.no_stroke()
        pen.fill(PAPER)
        pen.rect(LEAF - leaf_wide if outward < 0 else 0, 0, leaf_wide, TALL)

        def words(on: Graphics):
            on.translate(LEAF - wide - INNER if outward < 0 else INNER, HEAD)
            on.text(page.made, 0, page.made.baseline)
        if shut():
            half_shut(pen, words, LEAF, TALL, SIZE)
            return
        pen.fill(INK)
        words(pen)
        pen.text_align(away, "alphabetic")
        pen.fill(GREY)
        pen.text_style(FACE, 13, font_style="italic")
        pen.text(name, edge, -24)
        pen.text_style(FACE, 14.5, font_variant_numeric="oldstyle-nums")
        pen.text(f"{folio}", edge, LINES * PITCH + 36)
        whites(pen, page.read)
        corrected(pen, page, edge, outward)
    return box(canvas(draw, width=LEAF, height=TALL),
               on_pointer_down=lambda: shut.set(True), on_pointer_up=lambda: shut.set(False), on_pointer_leave=lambda: shut.set(False))


def shade(ratio: float) -> list[int]:
    """How a line is coloured on the map by its widest gap: as the field where it is even, and red from four spaces on."""
    share = min(1, max(0, (ratio - 1.35) / 2.65))
    mixed = color.mix(FIELD, ROSE, share / 0.35) if share < 0.35 else color.mix(ROSE, RED, (share - 0.35) / 0.65)
    return [round(255 * part) for part in mixed]


def chart(measure: Callable[[], int], taken: Signal) -> Element:
    """Every measure of both pages, a column of the map for each: its lines from the head to the foot, by how wide the widest gap of each is."""
    measures = range(LEAST, MOST + 1)
    pages = every().values()
    images = [Image.from_rgba8(len(measures), LINES, np.array(
                  [[shade(page.read.widest_of(page.read.lines[line])) for page in kind] for line in range(LINES)], dtype=np.uint8).tobytes())
              for kind in pages]
    left, high, gap = 76, 3 * LINES, 26

    def draw(pen: Graphics):
        wide = pen.width - left
        pitch = wide / len(measures)
        pen.no_stroke()
        for at, (name, image, kind) in enumerate(zip(("Proof", "Revise"), images, pages)):
            top = 22 + at * (high + gap)
            pen.image(image, left, top, wide, high, image_rendering="pixelated")
            pen.fill(INK)
            pen.text_align("left", "alphabetic")
            pen.text_style(kit.SANS, 13, font_weight=700)
            pen.text(name, 0, top + 11)
            pen.fill(GREY)
            pen.text_style(kit.SANS, 11, font_weight=400)
            for words, down in (("first line", 28), ("last line", high)):
                pen.text(words, 0, top + down)
            for place, page in enumerate(kind):
                if len(page.read.river) >= RIVER:
                    pen.fill(RED)
                    pen.rect(left + place * pitch, top - 6, pitch - 1, 3)
                if page.read.lines[-1].is_broken:
                    pen.fill(INK)
                    pen.rect(left + place * pitch, top + high + 3, pitch - 1, 3)
        pen.text_align("center", "alphabetic")
        pen.fill(GREY)
        for mark in range(LEAST, MOST + 1, 20):
            if abs(mark - measure()) > 5:
                pen.text(f"{mark}", left + (mark - LEAST + 0.5) * pitch, 11)
        at = left + (measure() - LEAST + 0.5) * pitch
        pen.fill(INK)
        pen.rect(at - 0.75, 16, 1.5, pen.height - 16)
        pen.text_style(kit.SANS, 13, font_weight=700, font_variant_numeric="tabular-nums")
        pen.text(f"{measure()}", at, 11)

    def take(event: PointerEvent):
        x, _ = map_.to_local(event.x, event.y)
        taken.set(min(MOST, max(LEAST, LEAST + int((x - left) / (map_.place.width - left) * len(measures)))))
    map_ = canvas(draw, width="100%", height=2 * high + gap + 34, on_pointer_move=take, on_pointer_leave=lambda: taken.set(None))
    return map_


def section(measure: Callable[[], int], taken: Signal) -> Element:
    pages = row(leaf(PROOF, measure, -1, 2, "The aims of the Kelmscott Press"), leaf(REVISE, measure, 1, 3, "A note by William Morris"),
                gap=2, background=FIELD, padding=(28, 0), justify_content="center")
    said = kit.columns(
        kit.figure(label="Proof", code='text_wrap="wrap", text_align="justify"',
                   caption="Each line takes all the words it can hold, and its spaces alone make up what is left."),
        kit.figure(label="Revise", code='text_wrap="pretty", justification_limits=LIMITS, hyphenate_limit_lines=2, hanging_marks=…',
                   caption="Each paragraph is weighed whole. A line may be drawn together, a word may be broken but a paragraph’s last, and the letters give a little."),
        spans=(6, 6))
    return kit.section(
        "Proof and revise", pages, said,
        kit.section("The same two pages at every measure", chart(measure, taken), minor=True,
                    note="A column is a page, in units of measure from 280 to 420, and a cell is a line of it: red where its widest gap is four spaces or more. "
                         "Over a page a red tick is a river, and under one a black tick is a last line that ends within a word."),
        index=1, note="William Morris on spacing, 1895, his margins kept: each a fifth more than the last. Red is the white that a line had to spare, "
                      "in the gaps where it was put, and what a corrector would say of it.")
