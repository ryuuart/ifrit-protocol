"""Every generated fill, each over the call that made it.

The first row is runs of colour that repeat and the second is dots and
grain. The third is SVG's turbulence, and the fourth colours laid by how
far a star's outline is. The last row is a fill where a colour would be:
in a line of text, and on a stroke. Nothing moves.

EDIT THESE FIRST
  FILLS — the calls, shown as they are written.
"""

from sigil import fills, kit, shapes, sketch
from sigil.elements import Tree, box, canvas, grid, text

PALETTE = kit.PALETTE

# What the calls are written with: the palette's names, and a star in the middle of a swatch.
WORDS = {
    **vars(fills), **vars(PALETTE), "clear": "transparent",
    "star": shapes.star(radius=34, x=131, y=60),
}

FILLS = [
    "stripes(cool, cell, size=6, angle='45deg')",
    "stripes((rose, 2), (clear, 4), (sky, 10), (clear, 4))",
    "rings(figure, cell, size=7, x=131, y=60)",
    "rays(warm, cell, count=16, x=131, y=60)",

    "checker(ink, rule, size=12)",
    "dots(cool, spacing=12, radius=3.5, angle='45deg')",
    "dots(warm, rose, sky, radius=(0.5, 5), jitter=1)",
    "grain(rule, amount=0.12)",

    "turbulence(base_frequency=0.03, num_octaves=3)",
    "turbulence(cell, cool, num_octaves=4)",
    "turbulence(cell, sky, type='fractalNoise', num_octaves=4)",
    "turbulence((cell, 0.5), (warm, 0.5), type='fractalNoise')",

    "distance(star, (cool, -20), (clear, 12))",
    "distance(star, (rule, -3), (warm, -3), (warm, 0), (clear, 16))",
    "distance(star, (figure, 0), (cell, 7), repeat=True)",
    "grain(distance(star, (rose, 0), (clear, 40)), size=2)",
]


def made(call: str):
    """The fill a call answers, read as if every fill had been imported by name."""
    return eval(call, dict(WORDS))


def label(call: str):
    return text(call, size=10.5, ink=PALETTE.ash, family=kit.MONO)


def swatch(call: str):
    return box(box(height=120, fill=made(call), border_radius=10), label(call), gap=8, min_width=0)


def stroked(graphics):
    graphics.no_fill()
    graphics.stroke(fills.stripes(PALETTE.cool, PALETTE.rule, size=5, angle="45deg"))
    graphics.stroke_weight(22)
    graphics.path(Path.from_svg("M 20 100 C 150 -60 300 210 520 30"))


@sketch(size=(1160, 900))
class GeneratedFills:
    def setup(self):
        self.tree = Tree(*self.context.size, padding=24, gap=16, fill=PALETTE.ground, ink=PALETTE.ink,
                         family=kit.SANS)

    def draw(self):
        speckled = fills.dots(PALETTE.rose, PALETTE.sky, ground=PALETTE.figure, spacing=7, radius=(1, 3), jitter=1)
        self.tree.render([
            text("Generated fills", size=18, weight=600),
            grid([swatch(call) for call in FILLS], grid_template_columns="repeat(4, 1fr)", gap=(16, 20)),
            grid(box(text("Speckled", size=112, weight=800, line_height=1.1, ink=speckled),
                     label("text('Speckled', ink=dots(rose, sky, ground=figure, …))"), gap=8),
                 box(canvas(stroked, height=123), label("graphics.stroke(stripes(cool, rule, size=5, angle='45deg'))"),
                     gap=8),
                 grid_template_columns="1fr 1fr", gap=20),
        ])
        return self.tree
