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
from sigil.elements import Tree, box, rule
from sigil.fills import stripes, tile

TEAL, GOLD, WINE, MIST = "#21333d", "#dbc270", "#5c2429", "#a8b8b3"
SETT = [(TEAL, 26), (GOLD, 7), (WINE, 14), (MIST, 5)]
PHASE, PAN = 17, 21

SLATE, STRAW = (41, 48, 61, 255), (204, 184, 117, 255)
CHECKER = Image.from_rgba8(8, 8, [channel for y in range(8) for x in range(8)
                                  for channel in (SLATE if x // 4 == y // 4 else STRAW)])

STYLESHEET = [
    kit.PLAIN_STYLESHEET,
    rule(":root", font_family="'SF Pro Text', system-ui", line_height="normal"),
    rule(".header", gap=8),
    rule(".title", letter_spacing=-0.4),
    rule(".content", gap=22),
    rule(".section", gap=22),
    rule(".hairline", display="none"),
    rule(".comparison", gap=16),
    rule(".well", height=190, background=None),
]


def across(*runs, x=0):
    """Runs of colour laid from left to right."""
    return stripes(*runs, angle="90deg", x=x)


def swatch(label, code, caption, *content, **declared):
    return kit.figure(kit.well(*content, **declared), label=label, code=code, caption=caption)


@sketch(size=(1200, 810))
class PatternSequence:
    def setup(self):
        self.tree = Tree(*self.context.size, stylesheet=STYLESHEET)

    def draw(self):
        self.tree.render(kit.stage(
            kit.section("01 / CHANGE THE RUNS · EACH A COLOUR AND ITS WIDTH", kit.comparison(
                swatch("FOUR RUNS", "stripes · 26 + 7 + 14 + 5 px",
                       "The reference sett. Each run carries its own width and colour.",
                       background=across(*SETT)),
                swatch("SHIFT THE PHASE", f"stripes · x=-{PHASE}",
                       f"The same four runs, begun {PHASE} px further into the repeat.",
                       background=across(*SETT, x=-PHASE)),
                swatch("SIMPLIFY THE SETT", "stripes · 18 + 6 px",
                       "Two colours describe an awning instead of a four-colour sett.",
                       background=across((TEAL, 18), (GOLD, 6))),
                swatch("LEAVE A GAP", "stripes · 6 px ink / 12 px gap",
                       "A transparent run leaves the ground showing between the gold.",
                       background=across((GOLD, 6), ("transparent", 12))),
            )),
            kit.section("02 / CHANGE HOW THEY ARE LAID · KEEP THE RUNS", kit.comparison(
                swatch("PAN", f"stripes · x={PAN}",
                       f"The reference sett, moved {PAN} px along to the right.",
                       background=across(*SETT, x=PAN)),
                swatch("TURN + SCALE", "stripes · scale=1.4",
                       "The runs laid downward and enlarged. The repeat stays unbroken.",
                       background=stripes(*SETT, scale=1.4)),
                swatch("CROSS THE SAME SETT", "90° + 180° · upper opacity 55%",
                       "Two layings of one sett make a tartan-like intersection.",
                       box(background=stripes(*SETT), opacity=0.55, flex_grow=1), background=across(*SETT)),
                swatch("CHOOSE THE FILTER", "pixelated / auto · both scale 5",
                       "A checker isolates the difference: hard pixels on the left, interpolation on the right.",
                       *(box(background=tile(CHECKER, size=40, image_rendering=way), flex_grow=1)
                         for way in ("pixelated", "auto")), flex_direction="row", gap=0),
            )),
            title="Change the runs, move the pattern",
            subtitle=f"Four coloured runs make one {sum(width for _, width in SETT)} px repeat · "
                     "the upper row edits the runs, the lower how they are laid",
            footer="Stripes are worked out pixel by pixel where they land, so moving, turning or enlarging them "
                   "leaves every edge as sharp.",
            ruled=True,
        ))
        return self.tree
