"""The inner note: a short text at half the size, in two lines within one column of another, which reads on past it."""

from japanese_page.passage import NOTES
from japanese_page.squares import DOWN, FACE, GREY, HAIR, INK, RED, ROSE, squares, tall
from sigil import Graphics, kit
from sigil.elements import canvas, column
from sigil.text import InlineBox, Paragraph, TextLayout, layout

SLOT = "\ufffc"
NOTE = NOTES[0]
SHORT = "詩歌雑誌。明治三十三年創刊"                  # cut in two, one of its lines is a character the longer
# The note stands inside a column in the first; the second begins earlier, and has too little left at the foot for it.
BASE = f"ほととぎす{SLOT}へ投書をしたり、新体詩を"
LATE = f"出したがる。俳句をやってほととぎす{SLOT}へ投書"
ASIDE, SENTENCE = "a small interruption that stays within the line", f"An aside {SLOT} can interrupt a sentence without leaving the line."
OWN = 12.5                                        # the size of the note where every cut of it is shown
SMALL = dict(font_family=FACE, lang="ja", writing_mode=DOWN, line_height=1, text_spacing_trim="trim-end")
EM, DEEP = 17.5, 19


def warichu(note: str, size: float, lines: int = 2, **style) -> TextLayout:
    """A note at half the size of the type in so many lines, in as little of the column as they can be held in."""
    words = Paragraph(note, **SMALL | {"font_size": size / 2} | style)
    along = "height" if style.get("writing_mode", DOWN) == DOWN else "width"
    return next(made for quarter in range(1, 999) if len((made := words.layout(**{along: quarter * size / 8})).lines) <= lines)


def noted(base: str, *notes: TextLayout, em: float = EM, depth: float = DEEP, align=None, **style):
    """A text in columns with a room in it for each of its notes, and each in its own."""
    rooms = [InlineBox(note.width, note.height, *(() if align is None else (align,))) for note in notes]
    return squares(base, em, depth, inside=notes, said=1.5, inline_boxes=rooms, **style)


def well(body, height: float = DEEP * EM + 34):
    return kit.well(body, height=height, padding=(16, 0), place="start center")


# One note on more and more lines.

def by_lines():
    figures = []
    for lines, label in enumerate(("One line", "Two", "Three"), 1):
        note = warichu(NOTE, EM, lines)
        made = tall(BASE, EM, height=DEEP * EM, inline_boxes=[InlineBox(note.width, note.height)])
        box = made.inline_boxes[0]
        after = made.text[made.text.index(SLOT) + 1:made.lines[box.line].end]
        figures.append(kit.figure(well(noted(BASE, note)), label=label, code=f"lines={lines}",
                                  caption=f"{note.height / EM:.3g} em, then {len(after)} characters."))
    return kit.section("On one line, and on more", kit.comparison(figures), minor=True)


# Every place it may be cut in two.

def cuts() -> list[TextLayout]:
    """The note cut in two at each place a line of it may end: with no room at all a line ends wherever one may."""
    starts = [line.start for line in Paragraph(NOTE, **SMALL, font_size=EM / 2).layout(height=0).lines][1:]
    return [layout(f"{NOTE[:start]}\n{NOTE[start:]}", **SMALL, font_size=OWN) for start in starts]


def every_cut():
    """The cuts side by side with their lengths under them: the feet of the longer line come nearest the head at the best."""
    pairs = cuts()
    lengths = [[(line.bottom - line.top) / OWN for line in pair.lines] for pair in pairs]
    chosen = min(range(len(pairs)), key=lambda place: max(lengths[place]))
    longest = max(map(max, lengths)) * OWN
    step, left = 54.0, 80.0

    def draw(pen: Graphics):
        rows = [("first", lambda pair: pair[0]), ("second", lambda pair: pair[1]), ("apart", lambda pair: abs(pair[0] - pair[1])), ("room", max)]
        pen.no_stroke()
        for row, (name, _) in enumerate(rows):
            pen.fill(GREY)
            pen.text_style(kit.SANS, 12)
            pen.text_align("left", "alphabetic")
            pen.text(name, 0, longest + 40 + 21 * row)
        for place, (pair, length) in enumerate(zip(pairs, lengths)):
            x, red = left + place * step, place == chosen
            pen.fill(ROSE if red else kit.PALETTE.cell)
            pen.rect(x, 12, pair.width, max(length) * OWN)
            pen.fill(RED if red else INK)
            pen.text_align("left", "alphabetic")
            pen.text(pair, x, 12)
            pen.text_style(kit.SANS, 12, font_weight=700 if red else 400)
            pen.text_align("center", "alphabetic")
            for row, (_, value) in enumerate(rows):
                pen.text(f"{value(length):.3g}", x + pair.width / 2, longest + 40 + 21 * row)
        pen.fill(RED)
        pen.rect(left - 8, 12 + max(lengths[chosen]) * OWN, step * len(pairs) - 4, 1)
        pen.fill(HAIR)
        pen.rect(0, longest + 22, step * len(pairs) + left, 1)
    curves = {name: {place: pair[line] for place, pair in enumerate(lengths, 1)} for line, name in enumerate(("first", "second"))}
    return kit.columns(
        kit.section("Every place it may be cut in two", canvas(draw, width=left + step * len(pairs), height=longest + 112),
                    note="In ems of its own. The best cut takes the least room.", minor=True),
        column(kit.section("Where the two lengths cross", kit.chart(curves | {"room": {place: max(pair) for place, pair in enumerate(lengths, 1)}},
                                                             marked="room", at=chosen + 1, height=104), minor=True), across(), gap=16),
        spans=(8, 4))


# A note that meets the foot of the column.

def run_on(note: str, room: float, em: float) -> list[TextLayout]:
    """A note in two pieces, each in two lines: as much as the room holds, and what is left of it.

    A text goes round a box and never breaks one, so the note is cut here and is two boxes.
    """
    first = layout(note, **SMALL, font_size=em / 2, height=room, max_lines=2)
    at = first.overflow_start
    if at is None:
        return [warichu(note, em)]
    return [layout(note[:at], **SMALL, font_size=em / 2, height=room), warichu(note[at:], em)]


def at_the_foot():
    note = warichu(NOTE, EM)
    empty = tall(LATE, EM, height=DEEP * EM, inline_boxes=[InlineBox(EM, 0.01)])
    pieces = run_on(NOTE, DEEP * EM - empty.inline_boxes[0].y, EM)
    base = LATE.replace(SLOT, SLOT * len(pieces))

    def numbered_lines(piece: TextLayout, first: int) -> TextLayout:
        """The piece again with where each of its lines comes in the reading, before it."""
        marks = "①②③④"
        words = "\n".join(marks[first + index] + piece.text[line.start:line.end].rstrip("\n") for index, line in enumerate(piece.lines))
        return layout(words, **SMALL, font_size=EM / 2)
    # A numeral takes one of the note's own ems at the head of each line.
    order = [numbered_lines(piece, 2 * place) for place, piece in enumerate(run_on(NOTE, DEEP * EM - empty.inline_boxes[0].y - EM / 2, EM))]
    return kit.section(
        "Where it meets the foot",
        kit.comparison(
            kit.figure(well(noted(LATE, note)), label="As it is set", code="one box", caption="It goes over whole."),
            kit.figure(well(noted(base, *pieces)), label="Run on", code="two boxes", caption="Cut by hand at the foot."),
            kit.figure(well(noted(base, *order)), label="How it reads", code="①② then ③④", caption="Both here, then both there.")),
        minor=True)


# One thing changed, of one text and one note.

def changed():
    base = f"新体詩を明星{SLOT}へ出したり、間違いだらけの"

    def case(label: str, code: str, note: TextLayout, base: str = base, caption: str | None = None):
        return kit.figure(well(noted(base, note)), label=label, code=code, caption=caption)
    return kit.section("One thing changed", kit.comparison([
        case("As it is", "lines=2", warichu(SHORT, EM)),
        case("Smaller", "font_size=7.5", warichu(SHORT, EM, font_size=7.5)),
        case("Another face", "font_family=…", warichu(SHORT, EM, font_family="'Hiragino Sans', sans-serif")),
        case("Centred", '"center"', warichu(SHORT, EM, text_align="center"), caption="The shorter line starts lower, by half of its em."),
        case("In brackets", "（…）", warichu(SHORT, EM), base.replace(SLOT, f"（{SLOT}）")),
    ]), minor=True)


def across():
    """The same in lines: the call knows no language, and a room in a line is as good as one in a column."""
    em, wide = 18, 330
    style = dict(font_family="'Hoefler Text', Baskerville, serif", lang="en", writing_mode="horizontal-tb")
    notes = [warichu(ASIDE, em, lines, **style, font_size=10.5) for lines in (2, 3)]
    figures = []
    for note in notes:
        made = layout(SENTENCE, **style, font_size=em, line_height=1.35, width=wide, inline_boxes=[InlineBox(note.width, note.height, "middle")])

        def draw(pen: Graphics, made=made, note=note):
            box, = made.inline_boxes
            pen.no_stroke()
            pen.fill(ROSE)
            pen.rect(box.x, box.y, box.width, box.height)
            pen.fill(RED)
            pen.text(note, box.x, box.y + note.baseline)
            pen.fill(INK)
            pen.text(made, 0, made.baseline)
        figures.append(kit.figure(kit.well(canvas(draw, width=made.width, height=made.height), height=66, padding=0),
                                  code=f"lines={len(note.lines)}, {note.width:.0f} × {note.height:.0f}"))
    return kit.section("And in a line", *figures, code='writing_mode="horizontal-tb"', minor=True)


def section():
    return kit.section(
        "The inner note",
        kit.columns(by_lines(), at_the_foot(), changed(), spans=(3, 3, 6)), every_cut(),
        index=8, note="割注, warichu. The first line is the one at the right, and then the one at the left.")
