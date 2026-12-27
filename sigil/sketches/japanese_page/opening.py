"""The spread: two pages of a literary magazine, set as one text through four tiers, and what became of every square on them."""

from collections import Counter
from collections.abc import Iterator
from functools import cache
from itertools import groupby
from math import ceil, floor
from typing import NamedTuple

from japanese_page.figure import cat
from japanese_page.inner import warichu
from japanese_page.passage import NOTES, SIDELINED, passage
from japanese_page.squares import CLOSING, DOWN, FACE, GREY, HAIR, INK, OPENING, RED, ROSE, placed, tall
from sigil import Graphics, Path, kit
from sigil.motion import tween
from sigil.text import Flow, InlineBox, TextLayout


# An A5 opening, in millimetres and points, at so many units to the millimetre.
UNIT = 4.6
POINT = UNIT * 25.4 / 72
PAGE, TALL = 148 * UNIT, 210 * UNIT
EM, PITCH = 9 * POINT, 16 * POINT             # the size of the type, and from one column to the next
DEPTH, COLUMNS, BETWEEN = 25, 21, 2           # characters to a column, columns to a tier, ems between two tiers
HEADED = 8                                    # columns of the right page that the headline takes over both tiers
WIDE, HIGH = COLUMNS * PITCH, (2 * DEPTH + BETWEEN) * EM
INNER, TOP = 15.5 * UNIT, 25 * UNIT           # the margin at the gutter, and the one at the head
LEFT, RIGHT = PAGE - INNER - WIDE, PAGE + INNER          # where the type of either page starts

FIGURE, STANDOFF = cat(24.5 * EM, LEFT + 4.3 * PITCH, 14.7 * EM), 0.5 * EM
# What no column may open with besides what the language bars. It is set by the looser of its rules, line_break="normal",
# by which a small kana may, and so may the mark of a long vowel.
HOUSE = "ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶー"
SETTLE, LOOP = 5.0, 16.0                      # seconds until the last character has landed, and of a round
LAID, LIFTED, OVER = (6.5, 9.5), (12.5, 14.5), (15.3, 15.9)          # when the grid comes, when it goes, and when the page is wiped


class Grid:
    """A flow whose stretches start and end on a whole em of the column.

    ``line_height_step`` holds the columns to a grid, and no word holds the characters to one along them, so the
    stretches are cut to it here. One of fewer than ``least`` ems is left empty.
    """

    def __init__(self, flow: Flow, em: float, least: int = 3):
        self.flow, self.em, self.least, self.width = flow, em, least, flow.width

    def page_top(self, top: float) -> float:
        return self.flow.page_top(top)

    def band(self, top: float, height: float):
        found = self.flow.band(top, height)
        if found is None:
            return None
        whole = [(ceil(start / self.em - 1e-3), floor((start + long) / self.em + 1e-3)) for start, long in found]
        return [(start * self.em, (end - start) * self.em) for start, end in whole if end - start >= self.least]


class Part(NamedTuple):
    """Something set, how large, where it stands on the spread, and the room each of its characters has there, its reading's among it."""

    made: TextLayout
    size: float
    x: float
    y: float
    rooms: list[tuple[int, tuple[float, float, float, float]]]


def rooms_of(made: TextLayout) -> Iterator[tuple[int, tuple[float, float, float, float]]]:
    for line, character, start, long in placed(made):
        yield character, (made.lines[line].left, start, made.lines[line].width * 1.12, long)


def part(made: TextLayout, size: float, x: float, y: float) -> Part:
    return Part(made, size, x, y, list(rooms_of(made)))


@cache
def tiers() -> Grid:
    """Four tiers one after another, and the figure cut out of the two on the left page."""
    # Each is a hair wider than its columns at the left, or the last of them would be refused for a rounding.
    beside, whole = ((Flow(columns * PITCH + 0.1, DEPTH * EM, writing_mode=DOWN), x - 0.1)
                     for columns, x in ((COLUMNS - HEADED, RIGHT), (COLUMNS, LEFT)))
    return Grid(Flow.frames([(*beside, 0), (*beside, (DEPTH + BETWEEN) * EM), (*whole, 0), (*whole, (DEPTH + BETWEEN) * EM)])
                .exclude(FIGURE, STANDOFF), EM)


@cache
def notes() -> list[TextLayout]:
    return [warichu(note, EM) for note in NOTES]


@cache
def story(**style) -> TextLayout:
    """The passage through the four tiers, each column filled from its head to its foot."""
    words, readings, stressed = passage()
    sideline = words.index(SIDELINED)
    return tall(words, EM, line_height=PITCH / EM, flow=tiers(), ruby=readings, inline_boxes=[InlineBox(note.width, note.height) for note in notes()],
                spans=[*((start, end, {"text_emphasis": "sesame"}) for start, end in stressed),
                       (sideline, sideline + len(SIDELINED), {"text_decoration": f"underline {RED} 1.2px"})],
                line_break="normal", no_line_start=HOUSE, hanging_punctuation="allow-end", text_combine_upright="digits 2", text_overflow="（つづく）",
                **{"text_align": "justify"} | style)


@cache
def parts() -> list[Part]:
    """All that is set on the spread, in the order it is read."""
    edge = RIGHT + WIDE
    head, name, about, small = 4.4 * EM, 1.7 * EM, 1.15 * EM, 0.85 * EM
    title = tall("吾輩は猫である", head, font_weight=600, letter_spacing="0.1em", line_height=1)
    author = tall("夏目漱石", name, ruby=[(0, 2, "なつめ"), (2, 4, "そうせき")], letter_spacing="0.12em", line_height=1.5)
    lead = tall("名前のない猫が、書生と主人とを観察する。\n長い小説の、その書き出しから。", about, line_height=1.8)
    source = tall("初出「ホトトギス」明治38年1月号\n傍線と割注は編集部による", small, text_combine_upright="digits 2", line_height=1.7)
    return [part(title, head, edge - 5.2 * EM, 0), part(lead, about, edge - 9.2 * EM, 14 * EM),
            part(author, name, edge - 9.0 * EM, HIGH - author.height), part(source, small, edge - 13.1 * EM, HIGH - source.height),
            part(story(), EM, across(story()), 0)]


def across(made: TextLayout) -> float:
    """Where the passage starts on the spread: what is set in a flow of one's own is measured from the last column it reached."""
    return RIGHT + (COLUMNS - HEADED - 1) * PITCH - made.lines[0].left


@cache
def order() -> list[tuple[float, float, float, float]]:
    """The room of every character on the spread, in the order they are read."""
    found = []
    for made, _, across, down, rooms in parts():
        boxes = [(made.text.index("\ufffc", made.lines[box.line].start), (box.x, box.y, box.width, box.height)) for box in made.inline_boxes]
        found += [(across + x, down + y, wide, long) for _, (x, y, wide, long) in sorted(rooms + boxes)]
    return found


def written(pen: Graphics):
    """All that is set, and the figure's place left clear."""
    for made, _, x, y, _ in parts():
        pen.text(made, x, y)
    for place, note in zip(story().inline_boxes, notes()):
        pen.text(note, across(story()) + place.x, place.y)


def settling(pen: Graphics, since: float, flight: float = 0.5, steps: int = 8):
    """The page so long after it began. A character comes with its reading, its mark and its line.

    ``move=`` takes no text with readings, so all of it is drawn under a clip of what has landed, and once more for
    each of a few bands of characters that are still on their way.
    """
    rooms = order()
    rate = len(rooms) / (SETTLE - flight)
    landed = [(since - flight) * rate, *((since - flight + flight * step / steps) * rate for step in range(1, steps + 1))]
    ends = [min(max(int(count), 0), len(rooms)) for count in landed]
    if ends[0]:
        shown(pen, rooms[:ends[0]])
    for step, (start, end) in enumerate(zip(ends, ends[1:])):
        if end > start:
            there = tween(1 - (step + 0.5) / steps, 0, 1, 1, easing="cubic-out")
            with pen.state():
                pen.translate(0, -9 * (1 - there))
                shown(pen, rooms[start:end], there)


def shown(pen: Graphics, rooms: list, opacity: float = 1):
    clip = Path()
    for left, head, wide, long in rooms:
        # A reading may lean over the character before by nearly half an em.
        clip.extend(Path.rect(left, head - 0.45 * EM, wide, long + 0.45 * EM))
    with pen.layer(clip=clip, opacity=opacity):
        written(pen)


# The squares. A square is one em of one column.

def frames() -> Iterator[tuple[float, float, int]]:
    """The left edge, the head and the number of squares of every column of the four tiers, those of the headline among them."""
    for left in (RIGHT, LEFT):
        for tier in range(2):
            for column in range(COLUMNS):
                yield left + (COLUMNS - 1 - column) * PITCH, tier * (DEPTH + BETWEEN) * EM, DEPTH


@cache
def open_squares() -> list[tuple[float, float, int]]:
    """Every stretch the passage may use: the left edge of its column, its head, and how many squares it is."""
    found, flow = [], tiers()
    counts = (COLUMNS - HEADED, RIGHT), (COLUMNS - HEADED, RIGHT), (COLUMNS, LEFT), (COLUMNS, LEFT)
    lefts = [left + (columns - 1 - at) * PITCH for columns, left in counts for at in range(columns)]
    for place, left in enumerate(lefts):
        # A hair within the band, which is refused where it reaches past the last one.
        found += [(left, start, round(long / EM)) for start, long in flow.band(place * PITCH + 0.01, PITCH - 0.02)]
    return found


class Account(NamedTuple):
    """What the squares of the spread came to, in ems."""

    squares: float
    headline: float
    figure: float
    uneven: float
    characters: float
    noted: float
    indents: float
    ends: float
    barred: float
    house: float
    kept: float
    parts: float
    readings: float
    brackets: float
    hung: float

    @property
    def balance(self) -> float:
        return self.squares - sum(self[1:])


class Stretch(NamedTuple):
    """One run of squares down a column: how many it has, how many are left at its foot, why, and what stands there and after it."""

    squares: int
    lack: float
    cause: str
    foot: str
    after: str


def why_left(made: TextLayout, end: int) -> str:
    """Why a column that had a whole square left ends where it does, by the two characters after it.

    The first of them had the room. Either the second may not open a column, and the first went along with it, or the
    first begins a word that its one reading holds together.
    """
    second = made.text[end + 1]
    return "house" if second in HOUSE else "barred" if second in CLOSING + "・々" else "kept"


@cache
def told() -> tuple[Account, list[Stretch]]:
    """Read from the passage as it was set before its columns were spread, where each lack is still at the foot of its column."""
    made, stretches = story(text_align="start"), open_squares()
    start = across(made)
    found, noted, used = Counter(), Counter(), {}
    held = {line: list(glyphs) for line, glyphs in groupby(made.glyphs, lambda glyph: glyph.line)}
    for box in made.inline_boxes:
        noted[box.line] += box.height / EM
    for number, line in enumerate(made.lines):
        place = next(at for at, (left, head, squares) in enumerate(stretches)
                     if abs(left - start - line.left) < 1 and head - 1 < line.top < head + squares * EM)
        glyphs = held.get(number, [])
        blank = sum(made.text[glyph.character] == "\u3000" for glyph in glyphs)
        gaps = [glyph.advance / EM - 1 for glyph in glyphs]
        # A bracket, or the stop before one, is half as long: nothing else is so short.
        brackets = sum(gap for gap, glyph in zip(gaps, glyphs) if gap < -0.4 and made.text[glyph.character] in OPENING + CLOSING)
        found["characters"] += len(glyphs) - blank
        found["indents"] += blank
        found["noted"] += noted[number]
        found["brackets"] += brackets
        found["readings"] += sum(gaps) - brackets
        lack = stretches[place][2] - (line.bottom - line.top) / EM
        if lack < -0.01:
            cause = "hung"
        elif made.text[line.end - 1] == "\n" or line is made.lines[-1]:
            cause = "ends"
        else:
            whole = int(lack + 0.01)
            cause = why_left(made, line.end) if whole else "parts"
            found[cause] += whole
            found["parts"] += lack - whole
        if cause in ("hung", "ends"):
            found[cause] += lack
        used[place] = Stretch(stretches[place][2], lack, cause, made.text[line.end - 3:line.end], made.text[line.end:line.end + 3])
    # What is not open is the figure's. What is open and no character could use was cut to whole squares, or was too short.
    room, flow = 2 * (2 * COLUMNS - HEADED), tiers().flow
    raw = sum(long for place in range(room) for _, long in flow.band(place * PITCH + 0.01, PITCH - 0.02)) / EM
    found["figure"] = room * DEPTH - raw
    found["uneven"] = raw - sum(stretch.squares for stretch in used.values())
    return Account(4 * COLUMNS * DEPTH, 2 * HEADED * DEPTH, **{name: found[name] for name in Account._fields[2:]}), [used[at] for at in sorted(used)]


def gridded(pen: Graphics, edge: float):
    """The squares right of an edge: pale red where no character stands, and a short grey dash, as on a ruler, at the head of each that is off its square."""
    if edge >= 2 * PAGE:
        return
    with pen.layer(clip=Path.rect(edge, -TOP, 2 * PAGE - edge, TALL)):
        inset = (PITCH - EM) / 2
        pen.no_stroke()
        pen.fill(ROSE)
        pen.path(empty_squares())
        pen.no_fill()
        pen.stroke("#b9b3a5")
        pen.stroke_width(0.6)
        for left, head, squares in frames():
            pen.path(ladder().transformed((1, 0, 0, 1, left + inset, head)))
        pen.no_stroke()
        pen.fill(GREY)
        for made, _, x, _, rooms in parts()[-1:]:
            for _, (left, top, _, _) in rooms:
                off = top / EM - round(top / EM)
                if abs(off) > 0.02:
                    pen.rect(x + left + inset - 4.5, top - 0.4, 4, 0.9)
    if edge > 0:
        pen.no_stroke()
        pen.fill(RED)
        pen.rect(edge - 0.6, -TOP, 1.2, TALL)


@cache
def ladder() -> Path:
    """The squares of one column."""
    rungs = [(0, at * EM, EM, at * EM) for at in range(DEPTH + 1)]
    return Path.lines([*rungs, (0, 0, 0, DEPTH * EM), (EM, 0, EM, DEPTH * EM)])


@cache
def empty_squares() -> Path:
    """All that is left of the columns of the passage beside its characters and its notes."""
    made, start, held = story(), across(story()), {}
    taken = [(start + left, top, top + min(long, EM)) for _, (left, top, _, long) in parts()[-1].rooms]
    taken += [(start + made.lines[box.line].left, box.y, box.y + box.height) for box in made.inline_boxes]
    for left, head, foot in taken:
        held.setdefault(round(left), []).append((head, foot))
    found = Path()
    for left, head, squares in frames():
        if left < RIGHT + (COLUMNS - HEADED - 0.5) * PITCH:
            foot = head + squares * EM
            for start, end in sorted(each for each in held.get(round(left), []) if head - 1 < each[0] < foot - 1) + [(foot, foot)]:
                if start - head > 0.02 * EM:
                    found.extend(Path.rect(left + (PITCH - EM) / 2, head, EM, start - head))
                head = max(head, end)
    return found


# Where on the spread each cause is met: the section it is told in, the characters it is seen at and how many they are, and
# where its number stands: in the margin over or under the column of the first of them, or in the gap between the tiers.
MET = [
    (3, "38年", 2, "foot"), (4, "た。何を買って", 2, "gap"), (4, "ずる」これ", 3, "gap"), (4, "こりゃ", 3, "foot"), (5, "、「そう", 2, "head"),
    (6, "吾輩は猫である。", 2, "head"), (8, "\ufffcへ投書", 1, "gap"),
]


@cache
def spots() -> list[tuple[int, float, str, list[tuple[float, float, float, float]]]]:
    """Each cause: its section, the middle of its column, where its number stands, and the room of the characters it is seen at."""
    found = []
    for section, words, count, margin in MET:
        made, size, x, y, rooms = next(each for each in parts() if words in each.made.text)
        start = made.text.index(words)
        held = [(x + left, y + top, long) for character, (left, top, _, long) in rooms if start <= character < start + count]
        if words[0] == "\ufffc":
            box = next(box for box in made.inline_boxes if made.lines[box.line].start <= start < made.lines[box.line].end)
            held = [(x + made.lines[box.line].left, box.y, box.height)]
        if not held:
            # Of a shorter spread the passage may end before it.
            continue
        wide = made.lines[0].width
        found.append((section, held[0][0] + wide / 2, margin, [(left + (wide - size) / 2, top, size, long) for left, top, long in held]))
    return found


def washed(pen: Graphics):
    """Grey behind the characters each cause is seen at, under all that is set."""
    with pen.state():
        pen.no_stroke()
        pen.fill("#cfc8b8")
        for *_, rooms in spots():
            for left, top, wide, long in rooms:
                pen.rect(left - 1.5, top, wide + 3, long)


def met(pen: Graphics):
    """The number of its section over or under the column of each, so that nothing runs down beside a character."""
    margins = {"head": -18, "foot": HIGH + 16, "gap": (DEPTH + BETWEEN / 2) * EM}
    for section, across, margin, _ in spots():
        disc(pen, section, across, margins[margin])
    disc(pen, 7, LEFT + 9.5 * PITCH, 30.5 * EM)


def disc(pen: Graphics, section: int, x: float, y: float):
    pen.no_stroke()
    pen.fill(RED)
    pen.circle(x, y, 8.5)
    pen.fill(kit.PALETTE.background)
    pen.text_style(kit.SANS, 11, font_weight=700)
    pen.text_align("center", "middle")
    pen.text(f"{section}", x, y + 0.5)


def furniture(pen: Graphics):
    """The gutter, the running heads and the numbers of the pages."""
    pen.no_stroke()
    pen.fill(HAIR)
    pen.rect(PAGE - 0.5, -TOP, 1, TALL)
    pen.fill(INK)
    pen.text_style(FACE, 0.8 * EM)
    pen.text_align("left", "alphabetic")
    pen.text("29", LEFT, HIGH + 3.4 * EM)
    pen.text("第一章", LEFT + 2.2 * EM, HIGH + 3.4 * EM)
    pen.text_align("right", "alphabetic")
    pen.text("28", RIGHT + WIDE, HIGH + 3.4 * EM)
    pen.text("吾輩は猫である", RIGHT + WIDE - 2.2 * EM, HIGH + 3.4 * EM)


def edge_at(moment: float) -> float:
    """How far from the left the edge of the grid stands: it comes from the right, is held at the left, and goes back."""
    return tween(moment, 2 * PAGE, 0, LAID[1] - LAID[0], LAID[0], easing="cubic-in-out") + tween(
        moment, 0, 2 * PAGE, LIFTED[1] - LIFTED[0], LIFTED[0], easing="cubic-in-out")
