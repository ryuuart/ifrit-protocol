"""A long note set small inside the line it interrupts: cut into short lines, in room the sentence keeps open for it.

Two parts meet in every figure. ``warichu`` sets a note on so many lines, as
narrow as they can be made, and ``sentence`` keeps room of that size in a line
of its own, across the page or down it. Red is the note and pale red its room.
First is one sentence with its note on one line and then on two, and what the
second gives back; then the places where that note may be cut, with the one that
is chosen in red; and then the same call with one word of it changed, and the same
two calls for another language and another way of writing.

Nothing moves, and every number is read from what was set.

EDIT THESE FIRST
  NOTE, BASE: the words of the note, and of the sentence with SLOT where a note stands in it.
  LINES: how many lines the note is cut into where the sheet speaks of the cut.
  SMALL, LARGE: the note's size, face and leading, and those of the sentence.
  LENGTH, WIDE, DEPTH: how far the sentence runs before it is broken, in the small figures, in the first two and down the page.
  BASE_INK, NOTE_INK, ROOM: the colours; a ROOM of "transparent" is the page as it would be printed.
  CHANGES, COLUMNS: the calls that are shown. Any word of a text's style goes in either half of one.
"""

from bisect import bisect_left
from math import ceil
from typing import NamedTuple

from sigil import Graphics, kit, sketch
from sigil.elements import canvas, column, row, rule, text
from sigil.plot import dimension, plot
from sigil.text import InlineBox, Paragraph, TextLayout, layout

SLOT = "\ufffc"
NOTE, BASE = "a small interruption that stays within the line", f"An aside {SLOT} can interrupt a sentence without leaving the line."
LINES = 2
LENGTH, WIDE, DEPTH = 332, 453, 190
OTHER, TWICE = "or a reading, a date, a doubt", f"An aside {SLOT} or two {SLOT} can interrupt a sentence."
CHU, HON = "小さな文字で二行に組む", f"割注は{SLOT}本文の途中に置く。"

INK, RED, ROSE, GREY, PAPER = (getattr(kit.PALETTE, name) for name in ("figure", "warm", "rose", "ash", "background"))
BASE_INK, NOTE_INK, ROOM = INK, RED, ROSE
FACE = "'Hoefler Text', Baskerville, 'Hiragino Mincho ProN', 'Yu Mincho', 'Noto Serif CJK JP', serif"
# A full-width mark that ends a line of the note gives up its blank half, which would be room for nothing.
SMALL = dict(font_family=FACE, font_size=13, line_height=1, text_spacing_trim="trim-end")
LARGE = dict(font_family=FACE, font_size=23, line_height=1.3)
DOWN = "vertical-rl"


class Sentence(NamedTuple):
    """A sentence as it was set, the notes that stand in its rooms, in turn, and the page it is broken on."""
    setting: TextLayout
    notes: tuple[TextLayout, ...]
    width: float
    height: float


def warichu(note, lines=LINES, writing_mode="horizontal-tb", **style):
    """A note on so many lines, or fewer where it has fewer places to break, as narrow as they can hold it."""
    words = Paragraph(note, writing_mode=writing_mode, **SMALL | style)
    along = "height" if writing_mode == DOWN else "width"
    # The narrower the measure the more lines there are, so the first that comes to no more than asked is the narrowest.
    measures = range(ceil(getattr(words.layout(), along)) + 1)
    narrowest = bisect_left(measures, -lines, key=lambda measure: -len(words.layout(**{along: measure}).lines))
    return words.layout(**{along: narrowest})


def sentence(base, *notes, length=LENGTH, vertical_align="middle", **style):
    """A sentence that keeps a room in its line for each note, and is written the way they are."""
    way = dict(height=length, writing_mode=DOWN) if notes[0].vertical else dict(width=length)
    rooms = [InlineBox(note.width, note.height, vertical_align) for note in notes]
    setting = layout(base, inline_boxes=rooms, **way, **LARGE | style)
    return Sentence(setting, notes, *((setting.width, length) if setting.vertical else (length, setting.height)))


def drawn(pen: Graphics, said: Sentence):
    """The page, the rooms, each note in its own, and the sentence round them."""
    pen.no_stroke()
    pen.fill(PAPER)
    pen.rect(0, 0, said.width, said.height)
    pen.fill(ROOM)
    for place in said.setting.inline_boxes:
        pen.rect(place.x, place.y, place.width, place.height)
    pen.fill(NOTE_INK)
    for place, note in zip(said.setting.inline_boxes, said.notes):
        written(pen, note, place.x, place.y)
    pen.fill(BASE_INK)
    written(pen, said.setting)


def written(pen: Graphics, setting: TextLayout, x=0, y=0):
    """What was set, its corner at a place."""
    pen.text(setting, x, y if setting.vertical else y + setting.baseline)


def follows(said: Sentence):
    """What of the sentence still stands on the line of its first note, after it."""
    words, line = said.setting.text, said.setting.lines[said.setting.inline_boxes[0].line]
    return words[words.index(SLOT) + 1:line.end].strip()


def size(note: TextLayout):
    return f"{note.width:.1f} × {note.height:.1f}"


# One note on one line, and on more.

def interrupted(lines, scale=1.52, length=WIDE):
    """The sentence enlarged, with how much of the note's line the note takes, and what is left for the rest."""
    said = sentence(BASE, warichu(NOTE, lines), length=length)
    [place] = said.setting.inline_boxes
    end = place.x + place.width
    return kit.figure(
        kit.well(plot(
            lambda pen, field: (pen.translate(field.x(0), field.y(0)), pen.scale(scale), drawn(pen, said)),
            dimension(f"{place.width:.1f}", (place.x, 0), (end, 0), offset=9, color=RED, font_size=13, font_weight=700),
            [dimension(f"{length - end:.1f}", (end, 0), (length, 0), offset=9, color=GREY, font_size=13)] if end < length else [],
            origin=(8, 34), unit=scale), height=round(said.setting.height * scale) + 62, padding=14, place="stretch"),
        index=lines, label="One long interruption" if lines == 1 else "The same note, cut",
        code=f"sentence(BASE, warichu(NOTE, lines={lines}), length={length})")


def by_lines(most=max(6, LINES)):
    """What the note takes for each number of lines, and what still stands after it on its line."""
    settings = [sentence(BASE, warichu(NOTE, lines), length=WIDE) for lines in range(1, most + 1)]
    return kit.table([(f"{len(said.notes[0].lines)}", follows(said), f"{said.notes[0].width:.1f}", f"{said.notes[0].height:.1f}")
                      for said in settings],
                     heads=("lines", "after it, on its line", "along", "across"), left=[1], marked=LINES - 1,
                     grid_template_columns="40px minmax(0px, 1fr) 48px 50px")


# Every place the note may be cut in two.

def every_cut():
    """The note cut in two at each place it may break, or after its last letter where it has none."""
    # With no room at all a line ends wherever one may.
    starts = [line.start for line in Paragraph(NOTE, **SMALL).layout(0).lines][1:] or [len(NOTE)]
    return [layout(f"{NOTE[:start].rstrip()}\n{NOTE[start:]}", **SMALL) for start in starts]


def weighed(cuts, chosen, most=7):
    """The cuts nearest the chosen one as they would be set, with how long the two lines are and how far apart that is."""
    first = max(min(chosen - most // 2, len(cuts) - most), 0)
    near = cuts[first:first + most]

    def pair(cut, spoken):
        def draw(pen: Graphics):
            pen.no_stroke()
            pen.fill(ROOM if spoken else kit.PALETTE.cell)
            pen.rect(0, 0, cut.width, cut.height)
            pen.fill(NOTE_INK if spoken else INK)
            written(pen, cut)
        return canvas(draw, width=cut.width, height=cut.height)

    return kit.table(
        [(f"{index + 1}", pair(cut, index == chosen), *(f"{line.width:.1f}" for line in cut.lines),
          f"{abs(cut.lines[0].width - cut.lines[1].width):.1f}", f"{cut.width:.1f}") for index, cut in enumerate(near, first)],
        heads=("cut", "as it would stand", "first, px", "second, px", "apart, px", "room, px"), left=[1], marked=chosen - first,
        grid_template_columns="40px minmax(0px, 1fr) 84px 84px 84px 84px")


def closest(cuts, chosen):
    """How long the two lines are for each cut: where they cross, the longer of them is shortest."""
    def lengths(measured):
        return {index: measured(cut) for index, cut in enumerate(cuts, 1)}

    return kit.chart(
        {"first line": lengths(lambda cut: cut.lines[0].width), "second line": lengths(lambda cut: cut.lines[1].width),
         "room": lengths(lambda cut: cut.width)},
        marked="room", at=chosen + 1, x_ticks=range(1, len(cuts) + 1, ceil(len(cuts) / 10)), height=250)


# The same call with one word changed, each shown over the words it is written in.

CHANGES = [
    ("One line more", lambda: sentence(BASE, warichu(NOTE, lines=3)), "Deeper than the line, so the line it stands in opens."),
    ("A smaller note", lambda: sentence(BASE, warichu(NOTE, font_size=9)), "The cut is weighed again at the new size."),
    ("Other words", lambda: sentence(HON, warichu(CHU)), "Another language breaks between its characters."),
    ("Another face", lambda: sentence(BASE, warichu(NOTE, font_family=kit.SANS)), "Measured in the face it is set in."),
    ("The lines centred", lambda: sentence(BASE, warichu(NOTE, text_align="center")), "The shorter line stands under the middle."),
    ("On the baseline", lambda: sentence(BASE, warichu(NOTE), vertical_align=0), "The room stands where the letters stand, and rises."),
    ("No leading stated", lambda: sentence(BASE, warichu(NOTE), line_height="normal"), "Only the line with the note in it opens."),
    ("A larger sentence", lambda: sentence(BASE, warichu(NOTE), font_size=26), "The note keeps its own size."),
    ("Two notes", lambda: sentence(TWICE, warichu(NOTE), warichu(OTHER)), "Each has a room of its own."),
]
COLUMNS = [
    ("On one line", lambda: sentence(HON, warichu(CHU, lines=1, writing_mode=DOWN), length=DEPTH),
     "Too long for what is left: it goes over whole."),
    ("On two", lambda: sentence(HON, warichu(CHU, lines=2, writing_mode=DOWN), length=DEPTH), "The first line is the one at the right."),
    ("On three", lambda: sentence(HON, warichu(CHU, lines=3, writing_mode=DOWN), length=DEPTH), "Wider than its column, which opens for it."),
    ("The first note again", lambda: sentence(BASE, warichu(NOTE, writing_mode=DOWN), length=DEPTH), "Latin letters lie on their side."),
]


def specimens(calls, **arranged):
    """Each sentence as large as it is set, under its name and the size of its room and over the call that made it."""
    settings = [call() for _, call, _ in calls]
    deepest = max(said.height for said in settings)

    def specimen(label, call, caption, said):
        return column(
            row(text(label, classes="label"), text(" + ".join(map(size, said.notes)), classes="room"), justify_content="space-between"),
            kit.figure(kit.well(canvas(lambda pen: drawn(pen, said), width=said.width, height=said.height), height=ceil(deepest) + 28, padding=14),
                       code=kit.source(call), caption=caption),
            gap=8)

    return kit.comparison(*(specimen(*each, said) for each, said in zip(calls, settings)), **arranged)


@sketch(size=(1200, 2046), capture_at=0.05)
def warichu_placeholder():
    once, cut, cuts = warichu(NOTE, lines=1), warichu(NOTE), every_cut()
    chosen = min(range(len(cuts)), key=lambda index: cuts[index].width)
    return kit.stage(
        kit.columns(
            kit.section("One sentence, one note", interrupted(1), interrupted(LINES),
                        note="Over each, what the note takes of its line, and what it leaves.", gap=20),
            kit.section("What the cut gives back", kit.numeral(
                f"{once.width - cut.width:.0f}", "px", caption=f"of the line. The note is {once.width:.1f} px long, and cut {cut.width:.1f}."),
                        by_lines(), gap=16),
            spans=(8, 4)),
        kit.columns(
            kit.section("Where it may be cut in two", weighed(cuts, chosen), note="The two lines that come closest need the least room."),
            kit.section("Where the two lines meet", closest(cuts, chosen), note="The longer of them is the room."),
            spans=(8, 4)),
        kit.section("One word changed", specimens(CHANGES, columns=3),
                    note="The cut, the room and the breaks of the sentence follow. Beside each name is the room, in px."),
        kit.section("Down the page", specimens(COLUMNS),
                    note="The note is told which way it is written, and the sentence follows it.", code='writing_mode="vertical-rl"'),
        title="An aside inside the line",
        subtitle="Warichu: a note is set small and cut in two, in room the sentence keeps open. Red is the note, pale red its room.",
        footer="The room is one unbreakable word of its sentence. A note too long for what is left of a line goes to the next one whole.",
        stylesheet=[kit.STYLESHEET, rule(".room", color=RED, font_size=11, font_variant_numeric="tabular-nums")],
    )
