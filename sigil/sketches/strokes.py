"""Borders, outlines and strokes: every line an element draws round itself, each over the call that made it.

The first two rows are CSS: a border in each style, then sides that differ
in width, colour and style, and outlines, which take no room. The rest are
strokes in SVG's words: where a line lies on the outline, its caps, joins
and dashes, its corners alone, the part of the way round it is drawn, several on one element,
and strokes round a shape. On the last row the dashes march and the lines
draw themselves.

EDIT THESE FIRST
  STILL — the calls, shown as they are written.
  moving() — the calls that change with the time, given it in seconds.
"""

from sigil import Path, kit, sketch
from sigil.elements import Stroke, Tree, box, grid, linear_gradient, text

PALETTE = kit.PALETTE
WARM, COOL, ROSE, SKY, INK = PALETTE.warm, PALETTE.cool, PALETTE.rose, PALETTE.sky, PALETTE.foreground
STAR = Path.polygon([(50, 0), (61, 35), (98, 35), (68, 57), (79, 91), (50, 70), (21, 91), (32, 57), (2, 35), (39, 35)])

STILL = [
    lambda: box(border="4px solid", border_radius=12),
    lambda: box(border=(4, "dashed", COOL), border_radius=12),
    lambda: box(border=(4, "dotted", COOL)),
    lambda: box(border=(6, "double", WARM), border_radius=12),
    lambda: box(border_bottom=(1, "solid", SKY)),

    lambda: box(border_width=8, border_color=(WARM, COOL, ROSE, SKY)),
    lambda: box(border_width=(2, 14), border_color=(WARM, COOL), border_radius=24),
    lambda: box(border=(4, "solid", SKY), border_style="solid dashed dotted double", border_radius=6),
    lambda: box(border=(1, "solid", SKY), outline=(2, "dashed", ROSE), outline_offset=4),
    lambda: box(outline=(3, "solid", ROSE), outline_offset=-10, border_radius=16),

    lambda: box(stroke=WARM, stroke_width=8, stroke_alignment="inside", border_radius=10),
    lambda: box(stroke=WARM, stroke_width=8, border_radius=10),
    lambda: box(stroke=WARM, stroke_width=8, stroke_alignment="outside", border_radius=10),
    lambda: box(stroke=linear_gradient("to right", WARM, COOL), stroke_width=8, stroke_linejoin="round"),
    lambda: box(border=(1, "solid", SKY), stroke=WARM, stroke_corners=10, stroke_width=4, border_radius=10),

    lambda: box(stroke=COOL, stroke_width=5, stroke_dasharray=(10, 6)),
    lambda: box(stroke=COOL, stroke_width=5, stroke_dasharray="0 10", stroke_linecap="round"),
    lambda: box(stroke=COOL, stroke_width=3, stroke_corners=16),
    lambda: box(stroke=[Stroke(INK, 1), Stroke(COOL, 3, alignment="outside"), Stroke(ROSE, 7, alignment="inside")]),
    lambda: box(stroke=[Stroke(INK, 2, end=0.25), Stroke(ROSE, 6, start=0.5, end=0.75)], stroke_linecap="square"),

    lambda: box(border_shape=STAR, border=(4, "solid", SKY)),
    lambda: box(border_shape=STAR, stroke=SKY, stroke_width=6, stroke_alignment="outside", stroke_linejoin="round"),
    lambda: box(border_shape=STAR, outline=(2, "solid", ROSE), outline_offset=4, stroke=SKY),
    lambda: box(border_shape=STAR, stroke=SKY, stroke_width=3, stroke_dasharray=(1, 6), stroke_linecap="round"),
    lambda: box(border_shape=STAR, stroke=SKY, stroke_width=4, stroke_start=0.1, stroke_end=0.7),
]


def moving(seconds: float) -> list:
    along = seconds / 4.0
    return [
        lambda: box(stroke=WARM, stroke_width=2, stroke_dasharray=(8, 6), stroke_dashoffset=-20 * seconds),
        lambda: box(stroke=WARM, stroke_width=3, stroke_end=along % 1, border_radius=16),
        lambda: box(stroke=WARM, stroke_width=3, stroke_start=along, stroke_end=along + 0.25),
        lambda: box(border_shape=STAR, stroke=[Stroke(WARM, 3, end=along % 1), Stroke(PALETTE.rule, 1)]),
        lambda: box(border_shape=Path.circle(0, 0, 1), stroke=WARM, stroke_width=3, stroke_start=along,
                    stroke_end=along + 0.5, stroke_linecap="round"),
    ]


def figure(call):
    return box(grid(call(), padding=(18, 40), height=116, background=PALETTE.cell),
               text(kit.source(call), font_size=8.5, color=PALETTE.ash, font_family=kit.MONO), gap=7, min_width=0)


@sketch(size=(1240, 1090), capture_at=2.6)
class Strokes:
    def setup(self):
        self.tree = Tree(*self.context.size, padding=24, gap=16, background=PALETTE.background,
                         color=PALETTE.foreground, font_family=kit.SANS)

    def draw(self):
        self.tree.render([
            text("Borders, outlines and strokes", font_size=18, font_weight=600),
            grid([figure(call) for call in (*STILL, *moving(self.context.clock.time))],
                 grid_template_columns="repeat(5, 1fr)", gap=(16, 20)),
        ])
        return self.tree
