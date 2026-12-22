"""Every filter over one badge, each above the call that made it.

The first two rows are CSS's filter functions, the third reads CSS's own
text and blurs along a line, and the last is what CSS's list has no word
for. Nothing moves.

EDIT THESE FIRST
  badge() — the drawing under every filter.
  FILTERS — the calls, shown as they are written.
"""

from sigil import Graphics, fills, filters, kit, sketch
from sigil.elements import Tree, box, grid, image, text

PALETTE = kit.PALETTE
WIDTH, HEIGHT = 262, 118

FILTERS = [
    "badge",
    "blur(badge, 3)",
    "brightness(badge, 1.4)",
    "contrast(badge, 1.8)",
    "drop_shadow(badge, x=5, y=7, blur=4)",

    "grayscale(badge)",
    "hue_rotate(badge, '140deg')",
    "invert(badge)",
    "opacity(badge, 0.4)",
    "saturate(badge, 2.5)",

    "sepia(badge)",
    "css(badge, 'invert() blur(2px)')",
    "blur(badge, (12, 0))",
    "blur(badge, (8, 0), angle='45deg')",
    "displacement_map(badge, ripple, scale=26)",

    "morphology(badge, 'dilate', radius=2)",
    "morphology(badge, 'erode', radius=1.5)",
    "outline(badge, ink, width=3)",
    "bevel(badge, size=8)",
    "glow(badge, radius=24)",

    "glow(badge, radius=24, color=sky)",
    "glow(outline(badge, ink), color=rose)",
    "bevel(badge, size=8, specular_exponent=60)",
    "glow(invert(badge), radius=16, color=cool)",
    "drop_shadow(bevel(badge), y=5, blur=3)",
]


def badge() -> Graphics:
    """A plate with a word on it, in the middle of the room a filter may spread into."""
    graphics = Graphics(WIDTH, HEIGHT)
    graphics.no_stroke()
    graphics.fill(PALETTE.warm)
    graphics.rect(61, 29, 140, 60, 16)
    graphics.fill("#24505a")
    graphics.text_align("center", "center")
    graphics.text_style(family=kit.SANS, size=30, weight=700)
    graphics.text("SIGIL", WIDTH / 2, HEIGHT / 2)
    return graphics


@sketch(size=(1500, 860))
class Filters:
    def setup(self):
        self.tree = Tree(*self.context.size, padding=24, gap=16, fill=PALETTE.ground, ink=PALETTE.ink,
                         family=kit.SANS)
        ripple = fills.turbulence(type="fractalNoise", base_frequency=0.04, num_octaves=2)
        # What the calls are written with: the filters, the palette's names, a badge and a noise.
        self.words = {**vars(filters), **vars(PALETTE), "badge": badge(), "ripple": ripple}

    def specimen(self, call: str):
        return box(box(image(eval(call, dict(self.words)), width=WIDTH, height=HEIGHT), fill=PALETTE.cell,
                       border_radius=10, align_items="center"),
                   text(call, size=10.5, ink=PALETTE.ash, family=kit.MONO), gap=8, min_width=0)

    def draw(self):
        self.tree.render([
            text("Filters", size=18, weight=600),
            grid([self.specimen(call) for call in FILTERS], grid_template_columns="repeat(5, 1fr)", gap=(16, 20)),
        ])
        return self.tree
