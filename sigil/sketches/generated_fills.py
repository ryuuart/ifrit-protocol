"""Every generated fill, each over the call that made it.

The first row is runs of colour that repeat and the second is dots and
grain. The third is SVG's turbulence, and the fourth colours laid by how
far a star's outline is. The last row is a fill where a colour would be:
in a line of text, and on a stroke. Nothing moves.

EDIT THESE FIRST
  FILLS — the calls, shown as they are written.
"""

from sigil import Path, kit, shapes, sketch
from sigil.elements import Tree, box, canvas, grid, text
from sigil.fills import checker, distance, dots, grain, rays, rings, stripes, turbulence

PALETTE = kit.PALETTE

# What the calls are written with: the palette's names, and a star in the middle of a swatch.
cell, ink, rule, figure = PALETTE.cell, PALETTE.foreground, PALETTE.rule, PALETTE.figure
warm, cool, rose, sky = PALETTE.warm, PALETTE.cool, PALETTE.rose, PALETTE.sky
clear = "transparent"
star = shapes.star(radius=34, x=131, y=60)

FILLS = [
    lambda: stripes(cool, cell, size=6, angle="45deg"),
    lambda: stripes((rose, 2), (clear, 4), (sky, 10), (clear, 4)),
    lambda: rings(figure, cell, size=7, x=131, y=60),
    lambda: rays(warm, cell, count=16, x=131, y=60),

    lambda: checker(ink, rule, size=12),
    lambda: dots(cool, spacing=12, radius=3.5, angle="45deg"),
    lambda: dots(warm, rose, sky, radius=(0.5, 5), jitter=1),
    lambda: grain(rule, amount=0.12),

    lambda: turbulence(base_frequency=0.03, num_octaves=3),
    lambda: turbulence(cell, cool, num_octaves=4),
    lambda: turbulence(cell, sky, type="fractalNoise", num_octaves=4),
    lambda: turbulence((cell, 0.5), (warm, 0.5), type="fractalNoise"),

    lambda: distance(star, (cool, -20), (clear, 12)),
    lambda: distance(star, (rule, -3), (warm, -3), (warm, 0), (clear, 16)),
    lambda: distance(star, (figure, 0), (cell, 7), repeat=True),
    lambda: grain(distance(star, (rose, 0), (clear, 40)), size=2),
]


def label(call):
    return text(kit.source(call), font_size=10.5, color=PALETTE.ash, font_family=kit.MONO)


def swatch(call):
    return box(box(height=120, background=call(), border_radius=10), label(call), gap=8, min_width=0)


# The fills that stand where a colour would: the ink of a word, and a stroke.
SPECKLED = lambda: dots(rose, sky, background=figure, spacing=7, radius=(1, 3), jitter=1)
SLANTED = lambda: stripes(cool, rule, size=5, angle="45deg")


def stroked(graphics):
    graphics.no_fill()
    graphics.stroke(SLANTED())
    graphics.stroke_weight(22)
    graphics.path(Path.from_svg("M 20 100 C 150 -60 300 210 520 30"))


@sketch(size=(1160, 900))
class GeneratedFills:
    def setup(self):
        self.tree = Tree(*self.context.size, padding=24, gap=16, background=PALETTE.background,
                         color=PALETTE.foreground, font_family=kit.SANS)

    def draw(self):
        self.tree.render([
            text("Generated fills", font_size=18, font_weight=600),
            grid([swatch(call) for call in FILLS], grid_template_columns="repeat(4, 1fr)", gap=(16, 20)),
            grid(box(text("Speckled", font_size=112, font_weight=800, line_height=1.1, color=SPECKLED()),
                     label(SPECKLED), gap=8),
                 box(canvas(stroked, height=123), label(SLANTED), gap=8),
                 grid_template_columns="1fr 1fr", gap=20),
        ])
        return self.tree
