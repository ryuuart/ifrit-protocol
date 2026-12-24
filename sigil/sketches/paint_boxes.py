"""Which box a paint is stretched over: one ramp, read against every box it may be laid on.

The ramp runs from the left of a box to its right and is the same
everywhere, so what changes from cell to cell is the box alone. Over three
words it is laid on each word, on the row they stand in and on the whole
surface; over one passage it is laid once, then begun again on every
glyph, word and line; and cards are filled with it as windows on the
surface or each with a ramp of its own. Nothing moves.

EDIT THESE FIRST
  RAMP    — the one paint every cell reads.
  PASSAGE — the two lines the second row inks.
"""

from sigil import Gradient, glyphs, kit, sketch
from sigil.elements import Tree, box, linear_gradient, paint, row, rule, text

RAMP = ("#f54a3d", "#fac230", "#2973ed")
PASSAGE = "EMBER GLASS\nSALT WATER"
SIZE = 1100, 990

PALETTE = kit.Palette(background="#121216", cell="#1b1c20", foreground="#e6e6eb", ash="#a6abb8", rule="#333640")
STYLESHEET = [
    kit.stylesheet(PALETTE, plain=True),
    rule(".header", gap=8),
    rule(".title", letter_spacing=-0.4),
    rule(".content", gap=30),
    rule(".comparison", gap=18),
    rule(".code", font_size=10.5),
    rule(".display", font_family="'Avenir Next', 'Helvetica Neue', 'Arial Black', sans-serif", font_weight=800,
         letter_spacing="0.02em", line_height=1.366),
]


def ramp(left, width):
    return Gradient.linear(left, 0, left + width, 0, [(0, RAMP[0]), (0.5, RAMP[1]), (1, RAMP[2])])


# A box is where it begins and how wide it is, from the left of the element painted.


def element(placed):
    return 0, placed.bounds[2]


def subtree(placed):
    left, _, width, _ = placed.parent.bounds
    return left - placed.bounds[0], width


def surface(placed):
    return -placed.bounds[0], SIZE[0]


def over(within):
    """Paints a text, or an element's outline, in the ramp laid over a box."""
    def step(graphics, placed):
        graphics.no_stroke()
        graphics.fill(ramp(*within(placed)))
        if placed.text:
            graphics.text_align("left", "top")
            graphics.text(placed.text, 0, 0)
        else:
            graphics.path(placed.outline)
    return step


def each(unit):
    """Paints a text in the ramp begun again on every one of its glyphs, words or lines."""
    def step(graphics, placed):
        for piece in glyphs.split(placed.text, unit):
            for glyph in piece.glyphs:
                graphics.glyph(placed.text, glyph, fill=ramp(piece.bounds.x, piece.bounds.width))
    return step


def words(step):
    return row((text(word, classes="display", font_size=42, paint=step) for word in ("ONE", "TWO", "SIX")), gap=14)


def passage(step):
    return text(PASSAGE, classes="display", font_size=26, paint=step)


def cards(step):
    return row((box(width=96, height=96, border_radius=10, paint=step) for _ in range(3)), gap=12)


def pair(step):
    return row((box(width=150, height=96, border_radius=10, paint=step) for _ in range(2)), gap=12)


def specimens(height, *cases):
    """Pictures side by side, each under its name and the paint it is drawn with, as that is written here."""
    return kit.comparison(
        kit.figure(kit.well(picture(step()), place="center", height=height), label=label, code=kit.source(step),
                   caption=caption)
        for label, picture, step, caption in cases)


@sketch(size=SIZE)
class PaintBoxes:
    def setup(self):
        self.tree = Tree(*SIZE, stylesheet=STYLESHEET)
        self.tree.render(kit.stage(
            kit.section("INK OVER A BOX", specimens(
                120,
                ("ELEMENT", words, lambda: over(element), "Each word maps the ramp onto its own metrics."),
                ("SUBTREE", words, lambda: over(subtree), "One ramp across the row; each word its own slice."),
                ("CANVAS", words, lambda: over(surface), "The field belongs to the canvas, not to the row."),
            ), note="text(word, paint=over(…)) on three words"),
            kit.section("INK RESTARTED ON EACH UNIT", specimens(
                130,
                ("THE PASSAGE", passage, lambda: over(element), "Laid once across the whole of it."),
                ("EACH GLYPH", passage, lambda: each("characters"), "Afresh on every letter."),
                ("EACH WORD", passage, lambda: each("words"), "Afresh on every word."),
                ("EACH LINE", passage, lambda: each("lines"), "Afresh on every line."),
            ), note="text(PASSAGE, paint=each(…)) on one passage"),
            kit.section("THE ROOT'S COORDINATES", specimens(
                130,
                ("FILL · CANVAS BOX", cards, lambda: over(surface),
                 "Three cards, one paint: windows cut in a single gradient."),
                ("MATERIAL · EACH NODE", pair, lambda: paint.fill(linear_gradient("to right", *RAMP)),
                 "Each node repeats the whole ramp in its own box."),
                ("MATERIAL · THE ROOT", pair, lambda: over(surface),
                 "Both nodes sample one field anchored to the page."),
            ), note="A fill over the canvas box, and the material anchored to the root, read the same field"),
            title="The box a paint is stretched over",
            subtitle="One unit-square ramp read against every paint box · only the box changes from cell to cell",
            footer="A text leaf's element box is its text-metric box, which is why the element row repeats the whole "
                   "ramp per word.",
            ruled=True,
        ))

    def draw(self):
        return self.tree
