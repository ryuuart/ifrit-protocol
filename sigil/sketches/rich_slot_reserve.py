"""Room made in running text before it is broken: a box that stands in the line, and a band beside every line.

Above, an orange box is one unbreakable word of the paragraph, and its drop
is how far its foot hangs below the baseline. Every line of the paragraph is
as deep as the box or the type asks, whichever is more, so a tall box opens
the lines it does not stand in too. Below, the same words have room reserved
over each line or under it, and the tint is the block they come to.

EDIT THESE FIRST
  MEASURE — the width every paragraph is set in.
  slotted(width, height, drop) — the box in the line.
  reserved(before, after) — the room beside every line.
"""

from math import ceil

from sigil import kit, sketch
from sigil.elements import Tree, canvas, rule
from sigil.text import layout

MEASURE = 288
INK, CHIP, BAND = "#d9dee6", "#e08757", "#263340"
# The interface face in its cut for small sizes, spaced as the face asks at this one.
FACE = {"family": "system-ui", "variations": "'opsz' 17"}
TYPE = {**FACE, "size": 14, "letter_spacing": 0.15}

SLOT = "\u00a0"
PLACE = f"Place {SLOT} into the line. It moves with the words and keeps its full width when the paragraph wraps."
RESERVE = ("The same words occupy the same measure. Reserve room before a line for a reading, "
           "or after it for an annotation.")

# How far the type itself reaches over its baseline and under it.
LINE = layout("x", **TYPE)
ASCENT, DESCENT = LINE.baseline, LINE.height - LINE.baseline

SHEET = [
    kit.PLAIN_SHEET,
    rule(":root", **FACE),
    rule(".header", gap=8),
    rule(".title", letter_spacing=-0.4, variations="'opsz' 20"),
    rule(".content, .section", gap=26),
    rule(".heading", size=9.5, letter_spacing=1.6),
    rule(".heading, .code", family="Menlo, monospace"),
    rule(".hairline", display="none"),
    rule(".comparison", gap=18),
    rule(".well", padding=20),
]


def opened(words, above, below, spans=()):
    """The words set in lines that reach ``above`` over their baseline and ``below`` under it."""
    return layout(words, width=MEASURE, line_height=(above + below) / TYPE["size"], spans=spans, **TYPE)


def slotted(width, height, drop):
    """The paragraph with a box in its line, the box's foot ``drop`` below the baseline."""
    at, above = PLACE.index(SLOT), max(ASCENT, height - drop)
    # The slot is a space of no size of its own, spaced out to the box's width.
    setting = opened(PLACE, above, max(DESCENT, drop), [(at, at + 1, {"size": 0, "letter_spacing": width})])
    slot = next(glyph for glyph in setting.glyphs if glyph.character == at)

    def draw(graphics):
        graphics.no_stroke()
        graphics.fill(CHIP)
        graphics.rect(slot.x, above + slot.y - setting.baseline + drop - height, width, height)
        graphics.fill(INK)
        graphics.text(setting, 0, above)

    return canvas(draw, width=MEASURE, height=ceil(setting.height))


def reserved(before, after):
    """The paragraph on its tint, with room ``before`` and ``after`` every line; none is left under the last."""
    setting = opened(RESERVE, ASCENT + before, DESCENT + after)

    def draw(graphics):
        graphics.fill(INK)
        graphics.text(setting, 0, ASCENT + before)

    return canvas(draw, width=MEASURE, height=ceil(setting.height - after), fill=BAND)


def object_case(title, note, width, height, drop):
    return kit.figure(kit.well(slotted(width, height, drop), height=164),
                      label=title, code=f"{width} × {height} px · drop {drop}", caption=note)


def band_case(title, before=0, after=0):
    paragraph = reserved(before, after)
    return kit.figure(kit.well(paragraph, height=188),
                      label=title, code=f"before {before} · after {after}",
                      caption=f"Measured block depth: {paragraph.settings['height']:.1f} px")


@sketch(size=(1100, 800), capture_at=0.05)
class RichSlotReserve:
    def setup(self):
        self.tree = Tree(*self.context.size, sheet=SHEET)
        self.tree.render(kit.stage(
            kit.section("01 · AN OBJECT IN THE LINE", kit.comparison(
                object_case("ON THE BASELINE", "The box's bottom sits on the text baseline.", 34, 16, 0),
                object_case("LOWERED INTO THE LINE", "The same box extends four pixels below the baseline.",
                            34, 16, 4),
                object_case("TALLER THAN THE TYPE",
                            "Every line opens to the taller strut, including lines without the box.", 40, 32, 4),
            )),
            kit.section("02 · ROOM BESIDE EVERY LINE", kit.comparison(
                band_case("NO RESERVED BAND"),
                band_case("ROOM ABOVE", before=14),
                band_case("ROOM BELOW", after=14),
            )),
            title="Making room in running text",
            subtitle="A 288 px measure at 14 px · the orange object moves inside the line; "
                     "the blue band belongs to every line",
            footer="Slots match this text leaf's keyed children. "
                   "The measurements below come from the laid-out paragraphs.",
            ruled=True,
        ))

    def draw(self):
        return self.tree
