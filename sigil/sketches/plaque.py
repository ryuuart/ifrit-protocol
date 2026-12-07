"""A page as the face of a body: a copper title on a stone plaque, lit in a scene.

The face is an ordinary page, laid out and typeset at its own size. The
world wears it on the front of a slab, and wears a second drawing as the
map of where the face gives off light, so the rule under the title glows.

EDIT THESE FIRST
  face() — the page the plaque wears.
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


def grain(pen) -> None:
    """Flecks in the stone, the same ones every frame."""
    flecks = random.Random(4)
    pen.no_stroke()
    for _ in range(900):
        pen.fill((0.17, 0.2, 0.18, flecks.uniform(0.03, 0.12)))
        pen.circle(flecks.uniform(0, pen.width), flecks.uniform(0, pen.height), flecks.uniform(1, 4))


def face() -> Element:
    return div(
        canvas(grain, position="absolute", inset=0),
        column(
            text("PLAQUE", font_size=150, font_weight=700, letter_spacing=14, line_height=1, color=COPPER),
            div(class_="rule", width=540, height=6, border_radius=3, background=COPPER),
            text("a page paints the face · the world lights it", font_size=26, color=INK),
            position="absolute", inset=0, gap=22, justify_content="center", align_items="center",
        ),
        position="relative", width=PAGE[0], height=PAGE[1], background=STONE, font_family=kit.SANS,
    )


@sketch(size=(WIDTH, HEIGHT), background=GROUND, capture_at=2.0)
class Plaque:
    def setup(self, ctx):
        # The plaque's own page, at its own size, beside the frame's.
        self.page = Page(*PAGE, fonts=ctx.fonts)

    def world(self, ctx):
        painted = self.page.picture(face(), ctx.time)
        # Where the face gives off light: black everywhere but the rule.
        glow = ctx.pen(*PAGE)
        glow.background("#000000")
        glow.no_stroke()
        glow.fill(COPPER)
        glow.rect(*self.page.bounds(".rule"), 3)

        breath = 0.5 + 0.5 * sin(ctx.time * 2 * pi / 3)
        swing = radians(-60 + 120 * (0.5 + 0.5 * sin(ctx.time * 2 * pi / 8)))
        arrival = motion.tween(ctx.time, radians(-90), 0.0, 1.6, easing="cubic-out")
        width, height, depth = PLATE
        plaque = group(
            box(width, height, depth, color=STONE, roughness=0.85, key="slab"),
            sheet(width, height, at=(0, 0, depth / 2 + 0.001), texture=texture(painted, *PAGE, density=2),
                  roughness=0.8, emissive_texture=texture(glow, density=2), emissive_strength=4 + 5 * breath,
                  key="face"),
            rotate=(radians(-12), arrival, 0), key="plaque",
        )
        return scene(
            plaque,
            sun((sin(swing), -0.7, -0.5), illuminance=7000 + 2500 * breath, shadows=True),
            sun((0.4, 0.1, -1.0), color="#9fb3c8", illuminance=1800),
            camera((0, 1.5, 3.3), fov=radians(36)),
            ambient=120, bloom=0.2,
        )
