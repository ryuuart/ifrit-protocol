"""A line meeting a silhouette, and an ornamented initial opening a paragraph.

The left passage crosses a star in the middle of its measure: each line is
parted by the star's own outline, runs on at its other side, and is whole
again below it. The right passage opens with an ornament that holds its
first letter, and runs round that outline by the same rule.

EDIT THESE FIRST
  STAR — how much of the left passage the star interrupts.
  INITIAL — how wide and how tall the ornament is.
  MARGIN — the room between either silhouette and the type.
"""

from sigil import shapes, sketch
from sigil.elements import Tree, box, column, rule, text

STAR = 152
INITIAL = (96, 118)
MARGIN = 9
MEASURE = 430

PAPER, PANEL, INK, QUIET = "#f0e8d6", "#f9f4e8", "#1f1c1a", "#6b5e4f"
CINNABAR, GOLD = "#ab291c", "#c78c29"
SANS = "'Avenir Next', 'Helvetica Neue', 'DejaVu Sans', sans-serif"
BOOK = "'Iowan Old Style', Georgia, 'Times New Roman', serif"

STYLESHEET = (
    rule(".title", font_family=SANS, font_size=24, letter_spacing=3.2, position="absolute", left=42, top=34),
    rule(".subtitle", font_family=SANS, font_size=13, letter_spacing=0.5, color=QUIET, position="absolute", left=43,
         top=76),
    rule(".panel", background=PANEL, width=476, height=438, padding=22, position="absolute", top=126),
    rule(".label", font_family=SANS, font_size=11, letter_spacing=1.8),
    rule(".note", font_family=SANS, font_size=11, color=QUIET, margin=(5, 0, 18, 0)),
    rule(".passage", width=MEASURE),
    rule(".ornament", position="absolute", align_items="center", justify_content="center",
         wrap_flow="both", shape_outside="border-box", shape_margin=MARGIN),
)

ACROSS = (
    "A horizontal line begins at the left edge of its measure. When it reaches the ornament, the available band "
    "becomes two intervals: words fill the room on the left and continue in the room on the right. Near each point "
    "the interval changes with the silhouette instead of following its box. Once the shape has passed, the paragraph "
    "recovers its full measure and continues without a special text mode."
)
OPENED = (
    "orizontal setting needs no drop-cap mechanism when the initial is an ornament. The ornament is an element with "
    "a box and a silhouette, while this paragraph is an ordinary passage flowing around its edge. The opening "
    "lines take the changing room beside the points; the later lines return to the whole measure. A photograph, "
    "seal, flourish, or illustrated letter uses exactly the same relationship."
)

MEDALLION = shapes.inscribed(shapes.star(10, inner_radius=0.62, waist=0.032))
SEAL = shapes.star(8, inner_radius=0.58, waist=0.047)


def panel(left, label, note, passage, ornament):
    return column(text(label, classes="label"), text(note, classes="note"),
                  box(ornament, text(passage, classes="passage"), position="relative"),
                  classes="panel", left=left)


@sketch(size=(1080, 620))
class HorizontalFlow:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET, background=PAPER, color=INK, font_family=BOOK,
                         font_size=15)
        self.tree.render(box(
            text("HORIZONTAL TEXT FLOW", classes="title"),
            text("one exclusion rule · a shape in the measure · an ornament at the opening", classes="subtitle"),
            panel(42, "FLOW AROUND A SHAPE", "the line divides left and right, then becomes whole", ACROSS,
                  box(text("FLOW", font_family=SANS, font_size=14, letter_spacing=1.2), classes="ornament",
                      border_shape=MEDALLION, background=GOLD, left=139, top=74, width=STAR, height=STAR)),
            panel(562, "ORNAMENTED DROP CAP", "a caller-built element supplies the painted outline", OPENED,
                  box(text("H", font_size=50, color=PAPER), classes="ornament", border_shape=SEAL,
                      background=CINNABAR, left=0, top=0, width=INITIAL[0], height=INITIAL[1])),
        ))

    def draw(self):
        return self.tree
