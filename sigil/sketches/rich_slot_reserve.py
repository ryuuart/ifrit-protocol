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
from sigil.text import InlineBox, layout

MEASURE = 288
INK, CHIP, BAND = "#d9dee6", "#e08757", "#263340"
# Spaced as the interface face asks at this size.
TYPE = {"font_family": "system-ui", "font_size": 14, "letter_spacing": 0.15}

SLOT = "\ufffc"
PLACE = f"Place {SLOT} into the line. It moves with the words and keeps its full width when the paragraph wraps."
RESERVE = ("The same words occupy the same measure. Reserve room before a line for a reading, "
           "or after it for an annotation.")

# How far the type itself reaches over its baseline and under it.
LINE = layout("x", **TYPE)
ASCENT, DESCENT = LINE.baseline, LINE.height - LINE.baseline

STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family="system-ui"),
    rule(".header", gap=8),
    rule(".title", letter_spacing=-0.4, font_variation_settings="'opsz' 20"),
    rule(".content, .section", gap=26),
    rule(".heading", font_size=9.5, letter_spacing=1.6),
    rule(".heading, .code", font_family="Menlo, monospace"),
    rule(".hairline", display="none"),
    rule(".comparison", gap=18),
    rule(".well", padding=20),
]


def slotted(width, height, drop):
    """The paragraph with a box in its line, the box's foot ``drop`` below the baseline."""
    above, below = max(ASCENT, height - drop), max(DESCENT, drop)
    # The slot has no height, so that its line opens no further than the others, and the letter spacing ends it.
    setting = layout(PLACE, width=MEASURE, line_height=(above + below) / TYPE["font_size"],
                     inline_boxes=[InlineBox(width - TYPE["letter_spacing"], 0)], **TYPE)
    [slot] = setting.inline_boxes

    def draw(graphics):
        graphics.no_stroke()
        graphics.fill(CHIP)
        graphics.rect(slot.x, above + slot.y - setting.baseline + drop - height, width, height)
        graphics.fill(INK)
        graphics.text(setting, 0, above)

    return canvas(draw, width=MEASURE, height=ceil(setting.height))


def reserved(before, after):
    """The paragraph on its tint, with room ``before`` and ``after`` every line; none is left under the last."""
    setting = layout(RESERVE, width=MEASURE, line_margin=(before, after), **TYPE)
    return canvas(lambda graphics: graphics.text(setting, 0, setting.baseline), width=MEASURE,
                  height=ceil(setting.height), background=BAND, color=INK)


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
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)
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
            footer="Each slot is an InlineBox in the text's layout. "
                   "The depths stated come from the laid-out paragraphs.",
            ruled=True,
        ))

    def draw(self):
        return self.tree
