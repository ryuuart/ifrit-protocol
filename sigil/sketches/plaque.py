"""A page as the face of a body: a copper title raised on a stone plaque, lit in a scene.

The face is an ordinary page, laid out and typeset at its own size, and it
is painted three times under three looks: once in its colours, once as a
drawing of how high each part stands, once as a drawing of where it is
metal. The world wears all three on the front of a slab, so the lettering
is lit as raised copper, and wears one more drawing as the map of where
the face gives off light, so the rule under the title glows.

EDIT THESE FIRST
  face() — the page the plaque wears, and the looks it is painted under.
  PAGE, PLATE — the page's size in its own units and the slab's in the scene's.
  world() — the lights and how the plaque arrives.
"""

import random
from math import pi, radians, sin

from sigil import kit, motion, sketch
from sigil.compose import Element, Page, canvas, column, div, text
from sigil.world import box, camera, group, scene, sheet, sun, texture

WIDTH, HEIGHT = 960, 540
PAGE = (768, 384)
PLATE = (3.2, 1.6, 0.14)
GROUND, STONE, INK, COPPER = "#0f1216", "#d9d0b8", "#2b3a33", "#b16d46"

# What each part of the face is painted with under each look: the stone,
# the title, the rule and the caption. In a drawing of heights white is
# raised; in a drawing of metal white is metal.
LOOKS = {
    "colour": (STONE, COPPER, COPPER, INK),
    "height": ("#000000", "#ffffff", "#ffffff", "#000000"),
    "metal": ("#000000", "#ffffff", "#ffffff", "#000000"),
}


def grain(pen) -> None:
    """Flecks in the stone, the same ones every frame."""
    flecks = random.Random(4)
    pen.no_stroke()
    for _ in range(900):
        pen.fill((0.17, 0.2, 0.18, flecks.uniform(0.03, 0.12)))
        pen.circle(flecks.uniform(0, pen.width), flecks.uniform(0, pen.height), flecks.uniform(1, 4))


def face(look: str) -> Element:
    stone, title, rule, caption = LOOKS[look]
    return div(
        canvas(grain, position="absolute", inset=0) if look == "colour" else None,
        column(
            text("PLAQUE", font_size=150, font_weight=700, letter_spacing=14, line_height=1, color=title),
            div(class_="rule", width=540, height=6, border_radius=3, background=rule),
            text("a page paints the face · the world lights it", font_size=26, color=caption),
            position="absolute", inset=0, gap=22, justify_content="center", align_items="center",
        ),
        position="relative", width=PAGE[0], height=PAGE[1], background=stone, font_family=kit.SANS,
    )


@sketch(size=(WIDTH, HEIGHT), background=GROUND, capture_at=2.0)
class Plaque:
    def setup(self, ctx):
        # A page for each look, at the plaque's own size, beside the frame's.
        self.pages = {look: Page(*PAGE, fonts=ctx.fonts) for look in LOOKS}

    def world(self, ctx):
        painted = {look: texture(page.picture(face(look), ctx.time), *PAGE, density=2)
                   for look, page in self.pages.items()}
        # Where the face gives off light: black everywhere but the rule.
        glow = ctx.pen(*PAGE)
        glow.background("#000000")
        glow.no_stroke()
        glow.fill(COPPER)
        glow.rect(*self.pages["colour"].bounds(".rule"), 3)

        breath = 0.5 + 0.5 * sin(ctx.time * 2 * pi / 3)
        swing = radians(-60 + 120 * (0.5 + 0.5 * sin(ctx.time * 2 * pi / 8)))
        arrival = motion.tween(ctx.time, radians(-90), 0.0, 1.6, easing="cubic-out")
        width, height, depth = PLATE
        plaque = group(
            box(width, height, depth, color=STONE, roughness=0.85, key="slab"),
            sheet(width, height, at=(0, 0, depth / 2 + 0.001), key="face",
                  texture=painted["colour"],
                  relief=painted["height"], relief_depth=5, relief_shoulder=5,
                  metallic_texture=painted["metal"], roughness=0.7,
                  emissive_texture=texture(glow, density=2), emissive_strength=4 + 5 * breath),
            rotate=(radians(-12), arrival, 0), key="plaque",
        )
        return scene(
            plaque,
            sun((sin(swing), -0.7, -0.5), illuminance=7000 + 2500 * breath, shadows=True),
            sun((0.4, 0.1, -1.0), color="#9fb3c8", illuminance=1800),
            camera((0, 1.5, 3.3), fov=radians(36)),
            ambient=120, bloom=0.2,
        )
