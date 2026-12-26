"""Every filter over one badge, each above the call that made it.

The first two rows are CSS's filter functions, the third reads CSS's own
text and blurs along a line, and the rest are what CSS's list has no word
for. Nothing moves.

EDIT THESE FIRST
  draw_badge() — the drawing under every filter.
  FILTERS — the calls, shown as they are written.
"""

from sigil import Graphics, kit, sketch
from sigil.elements import Tree, box, grid, image, text
from sigil.fills import turbulence
from sigil.filters import (
    bevel, bloom, blur, bright_pass, brightness, color_matrix, contrast, css, displacement_map, drop_shadow, glow,
    grayscale, hue_rotate, invert, morphology, opacity, outline, saturate, sepia,
)

PALETTE = kit.PALETTE
WIDTH, HEIGHT = 262, 118


def draw_badge() -> Graphics:
    """A plate with a word on it, in the middle of the room a filter may spread into."""
    graphics = Graphics(WIDTH, HEIGHT)
    graphics.no_stroke()
    graphics.fill(PALETTE.warm)
    graphics.rect(61, 29, 140, 60, 16)
    graphics.fill("#24505a")
    graphics.text_align("center", "middle")
    graphics.text_style(font_family=kit.SANS, font_size=30, font_weight=700)
    graphics.text("SIGIL", WIDTH / 2, HEIGHT / 2)
    return graphics


# What the calls are written with.
badge = draw_badge()
ripple = turbulence(type="fractalNoise", base_frequency=0.04, num_octaves=2)
ink, sky = PALETTE.foreground, PALETTE.sky
SWAPPED = [0, 0, 1, 0, 0,
           0, 1, 0, 0, 0,
           1, 0, 0, 0, 0,
           0, 0, 0, 1, 0]

FILTERS = [
    lambda: badge,
    lambda: blur(badge, 3),
    lambda: brightness(badge, 1.4),
    lambda: contrast(badge, 1.8),
    lambda: drop_shadow(badge, x=5, y=7, std_deviation=4),

    lambda: grayscale(badge),
    lambda: hue_rotate(badge, "140deg"),
    lambda: invert(badge),
    lambda: opacity(badge, 0.4),
    lambda: saturate(badge, 2.5),

    lambda: sepia(badge),
    lambda: css(badge, "invert() blur(2px)"),
    lambda: blur(badge, (8, 0), angle="45deg"),
    lambda: bright_pass(badge, threshold=0.5),
    lambda: displacement_map(badge, ripple, scale=26),

    lambda: morphology(badge, "dilate", radius=2),
    lambda: morphology(badge, "erode", radius=1.5),
    lambda: outline(badge, ink, width=3),
    lambda: bevel(badge, size=8),
    lambda: glow(badge, radius=24),

    lambda: glow(outline(badge, ink), radius=24, color=sky),
    lambda: bloom(badge, radius=24, threshold=0.5),
    lambda: bevel(badge, size=8, specular_exponent=60),
    lambda: color_matrix(badge, SWAPPED),
    lambda: drop_shadow(bevel(badge), y=5, std_deviation=3),
]


@sketch(size=(1500, 860))
class Filters:
    def setup(self):
        self.tree = Tree(*self.context.size, padding=24, gap=16, background=PALETTE.background,
                         color=PALETTE.foreground, font_family=kit.SANS)

    def specimen(self, call):
        return box(box(image(call(), width=WIDTH, height=HEIGHT), background=PALETTE.cell, border_radius=10,
                       align_items="center"),
                   text(kit.source(call), font_size=9.75, color=PALETTE.ash, font_family=kit.MONO), gap=8, min_width=0)

    def draw(self):
        self.tree.render([
            text("Filters", font_size=18, font_weight=600),
            grid([self.specimen(call) for call in FILTERS], grid_template_columns="repeat(5, 1fr)", gap=16),
        ])
        return self.tree
