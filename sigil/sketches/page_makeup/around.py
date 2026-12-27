"""Round a picture: its box against its outline, one side of it against both, how far off the type stands, and a gutter in place of a jump."""

from itertools import groupby
from operator import eq

from page_makeup.chain import flukes
from page_makeup.passages import PASSAGES
from page_makeup.spread import FACE, GROUND, INK, RED, ROSE
from sigil import Frame, Graphics, kit, paths, use_frame
from sigil.elements import Element, box, canvas, rule, text
from sigil.signals import computed, signal
from sigil.text import hyphenate

MEASURE, LEADING, LINES, WIDE = 292, 16, 11, 116       # the room, and how wide the flukes in it are
STANDOFF = 8
STORY = hyphenate(" ".join(PASSAGES["tail"][:3]))
SIDES = {"both": "Either side, and the eye jumps the picture in every line.", "start": "The side the line starts at. The other is left empty.",
         "end": "The side it ends at.", "clear": "Neither. The type stops above it, whatever its shape is."}
STYLESHEET = [rule(".around", font_family=FACE, font_size=12.5, line_height=f"{LEADING}px", lang="en-US", text_align="justify",
                   justification_limits=dict(word_spacing=(0.75, 1.5), letter_spacing=(-0.01, 0.03)))]


def tail(width: float, **said) -> Element:
    (outline, cuts), wide, high = flukes(width)

    def cut(pen: Graphics):
        pen.no_stroke()
        pen.fill(GROUND)
        pen.path(cuts)
    return box(canvas(cut, position="absolute", inset=0), position="absolute", width=wide, height=high, background=INK, border_shape=lambda w, h: outline, **said)


def room(*pictures: Element, columns: int = 1, width: float = MEASURE, lines: int = LINES, band: float = 0, jumps: bool = False):
    """The passage in a room with a picture in it, and what came of it: how much of the room it filled, the jumps over the picture, and the lines that have one."""
    words = text(STORY, classes="around", width=width, height=lines * LEADING, column_count=columns, column_gap=20, column_fill="auto", text_overflow="ellipsis")
    leaps, filled = signal([], equals=eq), signal((0.0, 0, 0))

    @use_frame
    def look(_: Frame):
        found, used, jumped = [], 0, 0
        for _, row in groupby(words.text.lines, lambda line: (round(line.left > width / 2 and columns > 1), round(line.top))):
            row = list(row)
            used += sum(line.width for line in row)
            jumped += len(row) > 1
            found += [(before.left + before.width, after.left, before.baseline - 4) for before, after in zip(row, row[1:])]
        leaps.set(found)
        filled.set((used * LEADING, len(found), jumped))

    def under(pen: Graphics):
        if band:
            (outline, _), _, _ = flukes(WIDE)
            pen.translate(*pictures_at(width))
            pen.no_stroke()
            pen.fill(ROSE)
            pen.path(paths.offset(outline, band, linejoin="round"))

    def over(pen: Graphics):
        if jumps:
            pen.no_stroke()
            pen.fill(RED)
            for start, end, y in leaps():
                pen.rect(start + 2, y, end - start - 4, 1)
    field = box(canvas(under, position="absolute", inset=0), *pictures, words, canvas(over, position="absolute", inset=0, pointer_events="none"),
                position="relative", width=width, height=lines * LEADING)
    return field, filled


def pictures_at(width: float) -> tuple[float, float]:
    return (width - WIDE) / 2, 2.4 * LEADING


def section() -> Element:
    (outline, _), _, _ = flukes(WIDE)
    whole = MEASURE * LINES * LEADING - outline.area()

    def one(code: str, caption, *, band=0.0, margin=0, **said) -> Element:
        # A margin moves what it is round, and here the flukes are to stand in one place in every room.
        left, top = pictures_at(MEASURE)
        field, filled = room(tail(WIDE, left=left - margin, top=top - margin, margin=margin, **said), band=band)
        share = computed(lambda: f"{filled()[0] / whole:.0%}")
        return kit.figure(kit.well(field, height=LINES * LEADING + 28, padding=14, place="start center"), code=code,
                          caption=computed(lambda: f"{share()} of the room is filled. {caption}"))
    boxed = [one(f'wrap_flow="{side}", margin={STANDOFF}', "", wrap_flow=side, margin=STANDOFF) for side in SIDES]
    outlined = [one(f'wrap_flow="{side}", margin={STANDOFF}, shape_outside="border-box", shape_margin={STANDOFF}', caption, wrap_flow=side, margin=STANDOFF,
                    shape_outside="border-box", shape_margin=STANDOFF) for side, caption in SIDES.items()]
    offs = {0: "The type touches the ink.", 6: "As close as a caption would stand.", 12: "One em. The outline still reads.", 24: "The outline is lost, and a box would do."}
    stood = [one(f'shape_margin={margin}', caption, band=margin, wrap_flow="both", shape_outside="border-box", shape_margin=margin) for margin, caption in offs.items()]

    wide, lines = 640, 13
    (_, _), broad, _ = flukes(210)
    halves = []
    for columns in (1, 2):
        field, filled = room(tail(210, left=(wide - broad) / 2, top=2 * LEADING, wrap_flow="both", shape_outside="border-box", shape_margin=STANDOFF),
                             columns=columns, width=wide, lines=lines, jumps=True)
        jumped = filled
        halves.append(kit.figure(
            kit.well(field, height=lines * LEADING + 28, padding=14, place="start center"), label=("Within one measure", "Across the gutter of two")[columns - 1],
            code=f"text(…, column_count={columns})",
            caption=computed(lambda jumped=jumped: "{1} jumps in {2} lines. Each is read with a hole in it, and a word may be broken over it.".format(*jumped()) if jumped()[1]
                             else "No line jumps the picture. Each column has one side of it, and is read as a column.")))
    return kit.section(
        "Round a picture",
        kit.section("By its box", kit.comparison(*boxed), minor=True, gap=8, note=f"Its room is the rectangle it stands in, and {STANDOFF} px round that"),
        kit.section("By its outline", kit.comparison(*outlined), minor=True, gap=8, note=f"The same, and shape_outside. The {STANDOFF} px are now round the ink. To one side of it, shape_margin reaches no further than margin"),
        kit.section("How far off", kit.comparison(*stood), minor=True, gap=8, note="Said with both sides and the outline. In rose, the band that is kept white round it"),
        kit.section("Over a gutter", kit.comparison(*halves), minor=True, gap=8, note="A red line is a jump the eye makes in the middle of a line"),
        index=4, note="The flukes have a slope, a notch and a stem, and a box round them wastes all three", code='box(…, wrap_flow="both", shape_outside="border-box", shape_margin=8)')
