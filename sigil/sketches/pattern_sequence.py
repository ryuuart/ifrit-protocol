"""One coloured sett, changed as a pattern and then as it is laid.

A sett is runs of colour, each as wide as it says, repeated along a line.
The upper row changes the runs: all four, the four begun further on, two
of them, and one with nothing beside it. The lower row keeps the four and
changes how they are laid: moved along, turned and enlarged, and crossed
with themselves at a right angle, which is a tartan. Its last cell is a
checker of a few pixels enlarged two ways. Nothing moves.

EDIT THESE FIRST
  SETT  — the runs, each a colour and its width. The repeat is their sum.
  PHASE — how far into the sett the shifted one begins.
  PAN   — how far the laid sett is moved along.
"""

from sigil import Image, kit, sketch
from sigil.elements import Tree, box, canvas, rule
from sigil.fills import stripes

TEAL, GOLD, WINE, MIST = "#21333d", "#dbc270", "#5c2429", "#a8b8b3"
SETT = [(TEAL, 26), (GOLD, 7), (WINE, 14), (MIST, 5)]
PHASE, PAN = 17, 21

SLATE, STRAW = (41, 48, 61, 255), (204, 184, 117, 255)
CHECKER = Image.from_rgba8(8, 8, [channel for y in range(8) for x in range(8)
                                  for channel in (SLATE if x // 4 == y // 4 else STRAW)])

SHEET = [
    kit.PLAIN_SHEET,
    rule(":root", family="'SF Pro Text', system-ui", line_height="normal"),
    rule(".header", gap=8),
    rule(".title", letter_spacing=-0.4),
    rule(".content", gap=22),
    rule(".section", gap=22),
    rule(".hairline", display="none"),
    rule(".comparison", gap=16),
    rule(".well", height=190, fill=None),
]


def across(*runs, x=0):
    """Runs of colour laid from left to right."""
    return stripes(*runs, angle="90deg", x=x)


def enlarged(image_rendering):
    """The checker at five times its size, its pixels shown or mixed as ``image_rendering`` says."""
    def draw(graphics):
        graphics.no_stroke()
        graphics.scale(5)
        graphics.fill(CHECKER.pattern(image_rendering=image_rendering))
        graphics.rect(0, 0, graphics.width / 5, graphics.height / 5)
    return canvas(draw, flex_grow=1)


def swatch(label, code, caption, *content, **declared):
    return kit.figure(kit.well(*content, **declared), label=label, code=code, caption=caption)


@sketch(size=(1200, 810))
class PatternSequence:
    def setup(self):
        self.tree = Tree(*self.context.size, sheet=SHEET)

    def draw(self):
        self.tree.render(kit.stage(
            kit.section("01 / CHANGE THE PROGRAM · A DISTINCT BAKE FOR EACH CASE", kit.comparison(
                swatch("FOUR RUNS", "sequence · 26 + 7 + 14 + 5 px",
                       "The reference sett. Each run carries its own width and colour.",
                       fill=across(*SETT)),
                swatch("SHIFT THE PHASE", f"sequence · phase +{PHASE} px",
                       "Phase is part of the program, so the shifted repeat gets its own bake.",
                       fill=across(*SETT, x=-PHASE)),
                swatch("SIMPLIFY THE SETT", "sequence · 18 + 6 px",
                       "Two colours describe an awning instead of a four-colour sett.",
                       fill=across((TEAL, 18), (GOLD, 6))),
                swatch("LEAVE A GAP", "stripes · 6 px ink / 12 px gap",
                       "A single colour over transparency has a simpler spelling.",
                       fill=across((GOLD, 6), ("transparent", 12))),
            )),
            kit.section("02 / CHANGE THE SAMPLING · REUSE THE EXISTING BAKE", kit.comparison(
                swatch("PAN", f"offset({{{PAN}, 0}})",
                       "Move the reference tile through sampled space, without repainting it.",
                       fill=across(*SETT, x=PAN)),
                swatch("TURN + SCALE", "rotate(90°) · scale(1.4)",
                       "A continuous repeat after rotation. The baked image never turned.",
                       fill=stripes(*((color, width * 1.4) for color, width in SETT))),
                swatch("CROSS THE SAME TILE", "0° + 90° · upper opacity 55%",
                       "Two mappings of one sett make a tartan-like intersection.",
                       box(fill=stripes(*SETT), opacity=0.55, flex_grow=1), fill=across(*SETT)),
                swatch("CHOOSE THE FILTER", "nearest / linear · both scale 5",
                       "A checker isolates the difference: hard pixels on the left, interpolation on the right.",
                       enlarged("pixelated"), enlarged("auto"), flex_direction="row", gap=0),
            )),
            title="Bake the pattern, move the sampling",
            subtitle=f"Four coloured runs make one {sum(width for _, width in SETT)} px repeat · "
                     "program edits and sampling edits have different costs",
            footer="Keep the Tile with your assets. Copies share its bake; scale, rotation, offset and filtering "
                   "alter how that bake is sampled.",
            ruled=True,
        ))
        return self.tree
